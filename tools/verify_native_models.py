"""Independent, offline structural/evidence audit of the native model inventory.

Does not import the generator or execute host code. Structural validity is not
semantic completeness. Run with Python -X utf8 from any working directory.
"""
import argparse
from collections import Counter
import hashlib
import importlib
import json
from pathlib import Path
import re

from report_bridge_coverage import catalogue, UI_CLASSES, UI_GLOBALS

ROOT = Path(__file__).resolve().parents[1]
MODULES = tuple(sorted(path.stem for path in (ROOT/'tools/model_inventory').glob('*.py')
                       if path.stem.isidentifier() and not path.stem.startswith('_')))
BASE = 0x140000000


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def refs(value):
    """Collect evidence independently, including scalar *_evidence properties."""
    if isinstance(value, dict):
        for key, child in value.items():
            if key == 'evidence' or isinstance(key, str) and key.endswith('_evidence'):
                if isinstance(child, str):
                    yield child
                elif isinstance(child, list):
                    yield from (v for v in child if isinstance(v, str))
            yield from refs(child)
    elif isinstance(value, list):
        for child in value:
            yield from refs(child)


def byte_records(value):
    """Accept full chunk captures, old flat functions, and nested label maps.

    Never treat a recorded equality boolean or disassembly text as byte proof.
    A chunk-bearing function is handled once, not again by recursive traversal.
    """
    if isinstance(value, dict):
        if isinstance(value.get('chunks'), list):
            for chunk in value['chunks']:
                if isinstance(chunk, dict) and 'bytes_hex' in chunk:
                    yield chunk.get('start', chunk.get('va')), chunk.get('end'), chunk['bytes_hex']
            return
        if 'bytes_hex' in value:
            address = next((value[key] for key in ('va', 'start', 'descriptor_va', 'closure_table', 'target', 'vtable') if key in value), None)
            yield address, value.get('end_va', value.get('end')), value['bytes_hex']
            if 'col_bytes_hex' in value:
                yield value.get('col'), None, value['col_bytes_hex']
            return
        for child in value.values():
            yield from byte_records(child)
    elif isinstance(value, list):
        for child in value:
            yield from byte_records(child)


def number(value):
    return int(value, 0) if isinstance(value, str) else int(value)


def concrete_size(item):
    """Use explicit extents in either maintained annotation shape."""
    identity = item.get('native_identity', {})
    identity = identity if isinstance(identity, dict) else {}
    for key in ('allocation_bytes', 'size_bytes', 'storage_extent_bytes'):
        value = item.get(key, identity.get(key))
        if isinstance(value, int) and not isinstance(value, bool) and value > 0:
            return value
    return None


def coordinate(value):
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    if isinstance(value, str) and re.fullmatch(r'-?(?:0[xX][0-9a-fA-F]+|[0-9]+)', value.strip()):
        text = value.strip()
        return int(text, 16 if 'x' in text.lower() else 10)
    return None


def width(type_name, model_sizes=None):
    """Declared scalar/pointer/array extents; never infer unknown class sizes."""
    value = type_name.strip()
    # A signature describes a callable's ABI, not a scalar field of its return
    # type. Actual vtable entries below use their explicit code-pointer role.
    if re.match(r'^\w+(?:\s*\*)?\(', value):
        return None
    array = re.fullmatch(r'([^\[\]]+)((?:\[\d+\])+)(.*)', value)
    if array:
        element = width(array[1].strip(), model_sizes)
        if element is None:
            return None
        for count in re.findall(r'\[(\d+)\]', array[2]):
            element *= int(count)
        return element
    depth = 0
    for char in value:
        if char == '<':
            depth += 1
        elif char == '>':
            depth -= 1
        elif char == '*' and depth == 0:
            return 8
        elif char in '({[;=' and depth == 0:
            break
    if model_sizes and value in model_sizes:
        return model_sizes[value]
    match = re.match(r'^(?:atomic\s+)?(?:u?int)(8|16|32|64)\b', value)
    if match:
        return int(match[1]) // 8
    if re.match(r'^(?:float32|float)\b', value):
        return 4
    if re.match(r'^(?:float64|double)\b', value):
        return 8
    if re.match(r'^(?:bool|boolean|uint8_t)\b', value):
        return 1
    if re.match(r'^(?:byte|char)\b', value):
        return 1
    if re.match(r'^JUCE String\b', value):
        return 8
    return None


def audit():
    errors, observations = [], []
    models, methods, sources = {}, {}, []
    for module_name in MODULES:
        module = importlib.import_module('model_inventory.' + module_name)
        path = Path(module.__file__)
        sources.append({'path': path.relative_to(ROOT).as_posix(), 'sha256': sha(path)})
        for dest, entries, kind in ((models, [(x.get('id'), x) for x in module.MODELS], 'model'),
                                    (methods, module.METHODS.items(), 'method')):
            for key, item in entries:
                if not isinstance(key, str) or key in dest:
                    errors.append({'kind': 'duplicate_or_invalid_id', 'category': kind, 'id': key})
                dest[key] = item
    inventory_path = ROOT / 'docs/NATIVE_DATA_MODELS.json'
    inventory = json.loads(inventory_path.read_text(encoding='utf-8'))
    for kind, source_items in (('models', models), ('methods', methods)):
        generated_items = inventory.get(kind, {})
        if set(source_items) != set(generated_items):
            errors.append({'kind': 'generated_source_id_drift', 'category': kind})
        for name, item in source_items.items():
            generated = generated_items.get(name, {})
            # The generator adds catalogue/native_path/call_boundary_models;
            # compare every source claim without assuming those extra keys.
            changed = [key for key, value in item.items()
                       if generated.get(key) != json.loads(json.dumps(value, ensure_ascii=False))]
            if changed:
                errors.append({'kind': 'generated_source_annotation_drift', 'category': kind, 'id': name, 'keys': changed})
    expected = {r['method'] for r in catalogue()
                if r['method'].split('.')[0] not in UI_CLASSES and r['method'] not in UI_GLOBALS}
    if len(expected) != 275 or set(methods) != expected:
        errors.append({'kind': 'method_scope', 'expected_count': len(expected),
                       'missing': sorted(expected - methods.keys()), 'extra': sorted(methods.keys() - expected)})
    unresolved = []
    model_sizes = {name: size for name, item in models.items()
                   if (size := concrete_size(item)) is not None}
    numeric_fields = bounded_fields = sized_fields = 0
    for kind, items in (('model', models), ('method', methods)):
        required = ('kind', 'native_identity', 'fields', 'relationships', 'lifetime', 'evidence', 'unresolved') if kind == 'model' else ('receiver', 'arguments', 'result', 'models', 'evidence', 'unresolved')
        for name, item in items.items():
            for key in required:
                if key not in item:
                    errors.append({'kind': 'missing_schema_key', 'category': kind, 'id': name, 'key': key})
            for question in item.get('unresolved', []):
                unresolved.append({'kind': kind, 'id': name, 'question': question})
            targets = item.get('models', []) if kind == 'method' else [x.get('target') for x in item.get('relationships', [])]
            for target in targets:
                if target not in models:
                    errors.append({'kind': 'missing_model_reference', 'id': name, 'target': target})
            if kind == 'method':
                if not isinstance(item.get('result'), dict) or 'type' not in item['result']:
                    errors.append({'kind': 'invalid_result', 'id': name})
                continue
            size = concrete_size(item)
            names = Counter(f.get('name') for f in item.get('fields', []))
            for field in item.get('fields', []):
                for key in ('name', 'offset', 'type', 'ownership', 'evidence'):
                    if key not in field:
                        errors.append({'kind': 'missing_field_key', 'id': name, 'field': field.get('name'), 'key': key})
                if names[field.get('name')] > 1:
                    errors.append({'kind': 'duplicate_field_name', 'id': name, 'field': field.get('name')})
                offset = coordinate(field.get('offset'))
                if offset is None:
                    continue
                numeric_fields += 1
                code_pointer = field.get('ownership') == 'static code pointer'
                scalar_width = 8 if code_pointer else width(field.get('type', ''), model_sizes)
                sized_fields += scalar_width is not None
                # Negative String-header offsets are explicitly relative to text,
                # not complete-object fields. Do not fold them into object bounds.
                if offset < 0:
                    observations.append({'kind': 'relative_header_coordinate', 'id': name, 'field': field['name'], 'offset': offset})
                    continue
                if size is not None:
                    bounded_fields += 1
                    if offset >= size or scalar_width is not None and offset + scalar_width > size:
                        errors.append({'kind': 'concrete_allocation_bounds', 'id': name, 'field': field['name'], 'offset': offset, 'width': scalar_width, 'allocation_bytes': size})
                element_type = field.get('type', '').split('[', 1)[0].strip()
                primitive_alignment = 8 if code_pointer else width(element_type)
                if primitive_alignment and offset % primitive_alignment:
                    observations.append({'kind': 'alignment_requires_coordinate_review', 'id': name, 'field': field['name'], 'offset': offset, 'width': primitive_alignment})
    paths_file = ROOT / 'captures/model-inventory-20261023/method-paths.json'
    paths = json.loads(paths_file.read_text(encoding='utf-8'))['methods']
    path_names = [r['method'] for r in paths]
    if set(path_names) != expected or len(path_names) != 275:
        errors.append({'kind': 'native_path_scope'})
    review_reports = {}
    for row in inventory.get('method_reviews', []):
        path = ROOT / row['path']
        if not path.is_file() or sha(path) != row['sha256']:
            errors.append({'kind': 'review_report_drift', 'path': row['path']})
            continue
        review_reports[row['path']] = json.loads(path.read_text(encoding='utf-8'))
        for source, expected_hash in row['applicable_source_sha256'].items():
            if sha(ROOT / source) != expected_hash:
                errors.append({'kind': 'review_source_drift', 'path': row['path'], 'source': source})
    for path in paths:
        name = path['method']
        binding = inventory['methods'].get(name, {}).get('reviewed_native_binding', {})
        if binding.get('status') != 'affirmative_static_review' or binding.get('invoker') != path['invoker_va']:
            errors.append({'kind': 'missing_or_mismatched_reviewed_binding', 'method': name})
            continue
        function = json.loads((ROOT / path['invoker_evidence']).read_text(encoding='utf-8'))
        body = binding.get('body')
        if binding.get('inline'):
            matched = body == binding['invoker']
        else:
            matched = body in {call['target'] for call in function['direct_callees']}
        if not matched:
            errors.append({'kind': 'reviewed_body_transfer_mismatch', 'method': name, 'body': body})
        if not binding.get('reviews'):
            errors.append({'kind': 'missing_binding_review_report', 'method': name})
        for review in binding.get('reviews', []):
            report = review_reports.get(review['report'], {})
            rows = report.get('methods', {})
            reviewed_names = set(rows) if isinstance(rows, dict) else {row['method'] for row in rows}
            if name not in reviewed_names:
                errors.append({'kind': 'method_absent_from_review_report', 'method': name,
                               'report': review['report']})
    references = set(refs(list(models.values()))) | set(refs(list(methods.values())))
    references.update(row['invoker_evidence'] for row in paths)
    pe_path = ROOT / 'captures/synthv-unpacked-fixed.exe'
    pe = pe_path.read_bytes()
    evidence, verified_chunks, verified_bytes = [], 0, 0
    for reference in sorted(references):
        relative = re.sub(r'(?::\d+|#.*)$', '', reference)
        path = ROOT / relative
        if not path.is_file():
            errors.append({'kind': 'missing_evidence', 'reference': reference})
            continue
        row = {'reference': reference, 'path': relative, 'sha256': sha(path), 'byte_records': 0}
        if path.suffix.lower() == '.json':
            try:
                capture = json.loads(path.read_text(encoding='utf-8-sig'))
                for start, end, hex_bytes in byte_records(capture):
                    try:
                        data = bytes.fromhex(hex_bytes)
                        va = number(start)
                        offset = va - BASE
                        if not data or offset < 0 or pe[offset:offset + len(data)] != data:
                            errors.append({'kind': 'original_pe_byte_mismatch', 'reference': reference, 'start': start})
                        if end is not None and number(end) - va != len(data):
                            errors.append({'kind': 'byte_extent_mismatch', 'reference': reference, 'start': start})
                        row['byte_records'] += 1
                        verified_chunks += 1
                        verified_bytes += len(data)
                    except (ValueError, TypeError) as exc:
                        errors.append({'kind': 'invalid_byte_record', 'reference': reference, 'detail': str(exc)})
            except (ValueError, UnicodeError) as exc:
                errors.append({'kind': 'invalid_json_evidence', 'reference': reference, 'detail': str(exc)})
        evidence.append(row)
    # Explicitly require each fresh invoker capture to supply PE-backed bytes.
    by_path = {row['path']: row for row in evidence}
    for path in paths:
        if not by_path.get(path['invoker_evidence'], {}).get('byte_records'):
            errors.append({'kind': 'invoker_missing_byte_proof', 'method': path['method']})
    return {'validation_passed': not errors, 'semantic_completion_proven': False,
            'host_calls': False, 'build': 131585, 'sources': sources,
            'verifier_sha256': sha(Path(__file__)),
            'scope_source_sha256': sha(ROOT / 'tools/report_bridge_coverage.py'),
            'generated_inventory': {'path': inventory_path.relative_to(ROOT).as_posix(), 'sha256': sha(inventory_path)},
            'original_pe': {'path': pe_path.relative_to(ROOT).as_posix(), 'sha256': sha(pe_path)},
            'native_paths_sha256': sha(paths_file),
            'counts': {'methods': len(methods), 'models': len(models), 'numeric_coordinate_fields': numeric_fields,
                       'fields_with_conservative_width': sized_fields, 'fields_checked_against_concrete_size': bounded_fields,
                       'evidence_references': len(evidence), 'verified_byte_records': verified_chunks,
                       'verified_bytes': verified_bytes, 'unresolved_annotations': len(unresolved)},
            'errors': errors, 'observations': observations, 'unresolved_annotations': unresolved, 'evidence': evidence,
            'invariants': ['Exact275 non-UI catalogue scope and unique source IDs; all method and relationship model targets exist.',
                           'Generated JSON model/method IDs and every source annotation property agree with maintained sources.',
                           'Required annotation keys, duplicate field names, explicit numeric complete-object allocation bounds.',
                           'Independent byte comparison for every available fresh chunk/older flat/nested function byte record.',
                           'All275 method invoker paths have actual original-PE byte evidence, not merely equality flags.',
                           'Affirmative binding reports match their source domains and method names; reviewed bodies match actual direct transfers or inline invokers.'],
            'limitations': ['Annotations are claims; this validates structure and byte provenance, not field semantics or exhaustive graph coverage.',
                            'No decompiler-name, static byte match, or absence of unresolved annotations proves runtime acceptance or completeness.',
                            'Decimal/hex coordinates and explicitly sized nested models/fixed arrays are checked; expressions and ambiguous widths are not inferred.',
                            'Alignment findings are observations because packing and coordinate bases are not machine-declared.',
                            'Older evidence without original bytes is hashed and reported with zero byte records, not called PE-verified.',
                            'Byte-record totals include repeated evidence references/ranges and bounded data records, not unique code bytes or a function count.',
                            'No host calls, process management, input automation, or evidence artifact mutation.']}


def self_test():
    assert width('float32[3][4]') == 48
    assert width('NativeObject* [2]') == 16
    assert width('NativeSharedPtr<NativeObject*>') is None
    assert width('int32(value_slot*)') is None
    assert width('uint32; later description mentions pointer*') == 4
    assert coordinate('0x1f0') == 496
    assert coordinate('-0x10') == -16
    assert coordinate('parent+8') is None
    assert concrete_size({'native_identity': 'Request', 'allocation_bytes': 856}) == 856
    assert concrete_size({'native_identity': {'size_bytes': 24}}) == 24
    assert width('Known[2]', {'Known': 24}) == 48
    # Both malformed declarations exceeded the size yet escaped the former
    # scalar-prefix/string-coordinate checks. These remain negative controls.
    assert coordinate('0x0c') + width('uint64[2]') > 24
    assert coordinate('0x10') + width('Known[2]', {'Known': 24}) > 48
    print('native model verifier self-test passed')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=ROOT / 'captures/model-inventory-20261023/independent-model-audit.json')
    parser.add_argument('--self-test', action='store_true')
    args = parser.parse_args()
    if args.self_test:
        self_test()
        return 0
    report = audit()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'validation_passed': report['validation_passed'], 'semantic_completion_proven': False,
                      'counts': report['counts'], 'errors': report['errors'], 'report': str(args.out)}, ensure_ascii=False))
    return 0 if report['validation_passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
