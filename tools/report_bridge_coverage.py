"""Generate a source-derived non-UI bridge inventory without invoking a host.

Optional retained reports establish only successful recorded bridge RPCs, not
universal method parity or applicability to a newly built/deployed product.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]
UI_CLASSES = {
    'ArrangementSelectionState', 'ArrangementView', 'CoordinateSystem',
    'GroupSelection', 'MainEditorView', 'SelectionStateBase',
    'TrackInnerSelectionState', 'WidgetValue',
}
UI_GLOBALS = {
    'SV.getArrangement', 'SV.getMainEditor', 'SV.refreshSidePanel',
    'SV.getHostClipboard', 'SV.setHostClipboard',
    'SV.showCustomDialog', 'SV.showCustomDialogAsync',
    'SV.showInputBox', 'SV.showInputBoxAsync',
    'SV.showMessageBox', 'SV.showMessageBoxAsync',
    'SV.showOkCancelBox', 'SV.showOkCancelBoxAsync',
    'SV.showYesNoCancelBox', 'SV.showYesNoCancelBoxAsync',
}
SOURCES = (
    'sdk/backend/live/sv_thunk_tables.c', 'sdk/backend/live/bridge.c',
    'sdk/backend/live/sv_bridge_results.h',
    'sdk/core/sv_bridge_json.c', 'sdk/core/sv_bridge_json.h',
)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def relative(path):
    return path.resolve().relative_to(ROOT).as_posix()


def catalogue():
    source = (ROOT / SOURCES[0]).read_text(encoding='utf-8')
    pattern = r'\{ "([^"]+)", (0x[0-9a-fA-F]+)ULL, (-?\d+), (-?\d+), (NULL|"[^"]+") \}'
    rows = [dict(method=name, closure_table=address, arity_min=int(low),
                 arity_max=int(high), declared_model_result=None if result == 'NULL' else result[1:-1])
            for name, address, low, high, result in re.findall(pattern, source)]
    declared = re.search(r'const int sv_thunk_table_count = (\d+);', source)
    if declared is None or len(rows) != int(declared.group(1)) or len({row['method'] for row in rows}) != len(rows):
        raise ValueError('Generated catalogue count/uniqueness mismatch')
    return rows


def retained_observations(paths, names):
    observed, reports = {}, []
    for path in paths:
        path = path.resolve()
        value = json.loads(path.read_text(encoding='utf-8'))
        if not (str(value.get('status', '')).startswith('passed_')
                and value.get('restored') is True and value.get('pending_remote_completion') is False):
            raise ValueError('Evidence must be a completed passed/restored report: ' + str(path))
        changes = [name for name, expected in value.get('sources', {}).items()
                   if not (ROOT / name).is_file() or sha(ROOT / name) != expected]
        report = dict(path=relative(path), sha256=sha(path), status=value['status'],
                      source_applicability='not_revalidated' if changes else 'listed_sources_match',
                      changed_or_missing_listed_sources=changes)
        reports.append(report)
        handles = {}

        def remember(item):
            if isinstance(item, dict):
                if type(item.get('__handle__')) is int and isinstance(item.get('__type__'), str):
                    handles[item['__handle__']] = item['__type__']
                for child in item.values():
                    remember(child)
            elif isinstance(item, list):
                for child in item:
                    remember(child)

        for index, call in enumerate(value['calls']):
            request = call['request']
            response = json.loads(call['response']) if isinstance(call['response'], str) else call['response']
            if call.get('http_status') != 200 or 'result' not in response or 'error' in response:
                continue
            operation, params = request['method'], request.get('params', {})
            if operation == 'ui.open_project':
                handles.clear()
            if operation == 'bridge.call':
                method = params.get('method', '')
                if '.' not in method:
                    receiver = params.get('handle')
                    owner = handles.get(receiver) if receiver is not None else 'SV'
                    method = owner + '.' + method if owner and owner != 'Unknown' else None
                if method in names:
                    observed.setdefault(method, []).append(dict(report=relative(path), call_index=index,
                        request_id=request.get('id'), scope='recorded_successful_rpc_only',
                        source_applicability=report['source_applicability']))
            remember(response['result'])
            if operation == 'bridge.free':
                handles.pop(params.get('handle'), None)
    return observed, reports


def reference(path, needle):
    source = (ROOT / path).read_text(encoding='utf-8')
    if needle not in source:
        raise ValueError('Current capability source marker missing: ' + path + ': ' + needle)
    return dict(path=path, line=source[:source.index(needle)].count('\n') + 1, sha256=sha(ROOT / path))


def generate(out, evidence):
    rows = catalogue()
    names = {row['method'] for row in rows}
    observations, retained = retained_observations(evidence, names)
    included, excluded = [], []
    for row in rows:
        owner = row['method'].split('.', 1)[0]
        reason = 'interactive_view_or_selection_class' if owner in UI_CLASSES else 'SV_dialog_view_clipboard' if row['method'] in UI_GLOBALS else None
        if reason:
            excluded.append(dict(**row, reason=reason))
            continue
        included.append(dict(**row, owner_class=owner,
            generic_route=dict(status='available_through_generated_generic_route',
                receiver='global_SV' if owner == 'SV' else 'valid_native_model_handle',
                qualified_method=row['method'], arity='unknown_in_catalogue' if row['arity_min'] < 0 else 'catalogue_checked',
                parameter_types='generic_JSON_value_transport; method_specific_types_not_derived_from_arity',
                result='declared_model_handle' if row['declared_model_result'] else 'runtime_native_tag_encoder; NULL_catalogue_ret_is_not_VOID_proof'),
            runtime_evidence=dict(status='historical_success_observed' if observations.get(row['method']) else 'not_assessed_by_supplied_reports',
                                  calls=observations.get(row['method'], []),
                                  full_method_behavior_accepted=False)))
    capabilities = [
        dict(name='signed_int64', status='implemented_source_path',
             scope='JSON signed integers outside int32 use INT64 without double; unsigned overflow rejected',
             evidence=reference('sdk/backend/live/bridge.c', 'int64_t integer = yyjson_get_sint(value)')),
        dict(name='nested_values', status='implemented_source_path',
             scope='owned native arrays/dictionaries and nested model handles; finite depth/element/byte budgets apply',
             evidence=reference('sdk/backend/live/bridge.c', 'bridge_owned_value(')),
        dict(name='result_paging', status='implemented_source_path_runtime_acceptance_not_inferred',
             scope='retained owned result cursor read/free without re-invoking method; session/epoch and page limits apply',
             evidence=reference('sdk/backend/live/bridge.c', 'bridge_results_dispatch(')),
    ]
    result = dict(status='generated_source_inventory_not_runtime_acceptance',
        sources=[dict(path=name, sha256=sha(ROOT / name)) for name in SOURCES],
        generator=dict(path=relative(Path(__file__)), sha256=sha(Path(__file__))),
        filter=dict(excluded_classes=sorted(UI_CLASSES), excluded_SV_methods=sorted(UI_GLOBALS),
                    retained_print='SV.print is noninteractive logging; its arity remains unknown'),
        counts=dict(generated=len(rows), non_ui=len(included), excluded=len(excluded),
                    non_ui_classes=len({row['owner_class'] for row in included}),
                    non_ui_methods_with_recorded_success=sum(bool(row['runtime_evidence']['calls']) for row in included)),
        class_counts=dict(sorted(Counter(row['owner_class'] for row in included).items())),
        capabilities=capabilities, evidence_reports=retained, methods=included, excluded=excluded,
        limits=['Availability means a generated generic route exists, not that arguments or host prerequisites succeed.',
                'Catalogue ret names only model classes; absent ret does not distinguish scalar/container/VOID.',
                'Retained reports supply successful raw RPC observations only; no universal validation/undo/lifetime claim.',
                'Source comparisons cover listed files only, not deployed binary identity or complete current applicability.',
                'Methods absent from supplied successful calls remain unassessed; native C or Lua-body calls are not guessed.',
                'No host invocation, synthesis, account operation or UI/clipboard acceptance occurs in this tool.'])
    out = out.resolve()
    if not out.is_relative_to(ROOT / 'captures') or out.exists():
        raise ValueError('Use a new captures output directory')
    out.mkdir(parents=True)
    (out / 'tool.py').write_bytes(Path(__file__).read_bytes())
    (out / 'inventory.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    counts = result['counts']
    text = ('# Non-UI bridge source inventory\n\n'
            f"{counts['generated']} generated methods; {counts['non_ui']} non-UI methods across {counts['non_ui_classes']} classes; "
            f"{counts['excluded']} explicit UI/clipboard exclusions.\n\n"
            f"{counts['non_ui_methods_with_recorded_success']} non-UI methods have at least one successful raw RPC in the supplied historical reports. "
            'This count does not establish complete method acceptance or current deployed applicability.\n\n'
            '| Class | Generic routes |\n| --- | ---: |\n' +
            ''.join(f'| {name} | {count} |\n' for name, count in result['class_counts'].items()) +
            '\nEach method in inventory.json includes arity, closure table, declared model return, route status and exact historical call references. '
            'SV.print is retained as noninteractive logging. Signed INT64, nested values and native result paging are listed as source capabilities. No external Lua execution or coroutine endpoint is claimed.\n')
    (out / 'README.md').write_text(text, encoding='utf-8')
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--evidence-report', type=Path, action='append', default=[])
    args = parser.parse_args()
    print(json.dumps(generate(args.out, args.evidence_report)))


if __name__ == '__main__':
    main()
