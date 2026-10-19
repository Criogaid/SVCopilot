"""Freeze verified registration/signature changes and remaining lexical gaps.

No host calls, builds or IDB changes. Companion to verify_fx_contract_gap.py.
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import re
import shutil

from audit_c_abi_ida import without_comments

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT/'captures/revalidation-20261018/fx-setters-v1'


def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def load(path): return json.loads(Path(path).read_bytes().rstrip(b'\0'))
def tokens(path): return re.findall(r'\w+|[^\w\s]', without_comments(Path(path).read_text(encoding='utf-8-sig')))


def main():
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--out', type=Path, required=True)
    a = p.parse_args(); out = a.out.resolve()
    assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True); shutil.copyfile(__file__, out/'tool.py')
    result = {'status': 'incomplete', 'checks': [], 'inputs': [], 'sources': [], 'remaining_inline_sites': [],
              'limits': ['Lexical inventory is not a C parser, ABI proof or complete semantic offset audit.',
                         'This source checkpoint adds no host execution or public writer support.']}
    seen = set()
    def check(label, value):
        result['checks'].append({'label': label, 'passed': bool(value)})
        assert value, label
    def retain(path):
        path = Path(path).resolve()
        if path not in seen:
            result['inputs'].append({'path': str(path), 'sha256': sha(path)}); seen.add(path)
        return path
    def read(path): return load(retain(path))
    try:
        proof_path = BATCH/'contract-gap-replay-v1'; proof = read(proof_path/'report.json')
        check('closed337 check replay', proof['status'] == 'passed_fx_registration_and_private_contract_gap' and
              len(proof['checks']) == 337 and all(c['passed'] for c in proof['checks']))
        for item in proof['inputs']: check('retained proof input '+item['path'], sha(retain(item['path'])) == item['sha256'])
        for command in proof['commands']: check('terminal command '+command['argv'][0], command['exit'] == 0)
        for name in ('sdk/backend/live/sv_layout.h', 'sdk/backend/live/sv_thunk.c'):
            check('compiled token identity '+name, tokens(ROOT/name) == tokens(proof_path/'sources'/name))
        previous = BATCH/'tree-final-checkpoint-v1/sources'
        for name in ('sdk/include/sv_sdk.h', 'sdk/backend/live/sv_live.c', 'sdk/backend/live/sv_rpc_legacy.c'):
            check('comment-only '+name, tokens(ROOT/name) == tokens(previous/name))
        layout = (ROOT/'sdk/backend/live/sv_layout.h').read_text(encoding='utf-8')
        thunk = without_comments((ROOT/'sdk/backend/live/sv_thunk.c').read_text(encoding='utf-8'))
        check('closure signature is layout-owned', 'typedef SvThunkVar* (*SvHostClosureInvokeFn)(SvThunkClosure* closure,' in layout and
              'SvThunkVar* out,' in layout and 'SvThunkContext* context);' in layout and
              'SvHostClosureInvokeFn fn = (SvHostClosureInvokeFn)' in thunk and 'sv_thunk_invoke_fn' not in thunk)
        inventory = read(BATCH/'layout-inventory-v2/inventory.json')
        check('fresh source inventory shape', len(inventory['source_files']) == 17 and len(inventory['layout_definitions']) == 458 and
              len(inventory['va_classifications']) == 163 and inventory['extracted_bodies_requested'] is False and not inventory['extracted_functions'])
        for source in inventory['source_files']: check('inventory current '+source['path'], sha(ROOT/source['path']) == source['sha256'])
        classes = [row['classification'] for row in inventory['va_classifications']]
        check('address classification counts', classes.count('function_entry') == 144 and classes.count('data_or_unclassified') == 19 and 'inside_function' not in classes)
        check('retained IDA byte guards', all(row.get('bytes_equal_flat_rva', True) for row in inventory['va_classifications']))
        check('no raw VA outside layout/catalogue lexical scope', not inventory['numeric_host_addresses_outside_owner'])
        sites = inventory['function_pointer_sites_lexical']
        check('50 lexical pointer sites', len(sites) == 50)
        remaining = [row for row in sites if not row['path'].endswith('/sv_layout.h') and row['path'] != 'adapter/src/main.c']
        check('seven remaining inline host/import declarations', len(remaining) == 7)
        result['remaining_inline_sites'] = remaining
        host = read(BATCH/'contract-gap-host-v1.json')
        check('terminal read-only owned audit', host['status'] == 'read_only_transport_passed' and host['before'] == host['after'] and
              host['creation_filetime'] == 134368610581586621 and host['after']['pid'] == 60736)
        check('inactive host session', json.loads(next(c['body'] for c in host['calls'] if c['method'] == 'session.status'))['result']['active'] is False)
        for item in host['fixture_files']+host['disk_files']: check('unchanged host audited file '+item['path'], sha(retain(item['path'])) == item['sha256'])
        cp = read(BATCH/'ida-contract-gap-v1/checkpoint.json')
        check('saved3/prior34 IDA notes', cp['saved'] is True and cp['readback'] == 3 and cp['prior_preserved'] == 34 and sha(retain(cp['idb'])) == cp['sha256'])
        check('saved annotation hash', sha(retain(BATCH/'ida-contract-gap-v1/annotations.json')) == cp['annotation_sha256'])
        paths = {item['path'] for item in read(BATCH/'tree-final-checkpoint-v1/manifest.json')}
        paths.update(('tools/extract_structured_bindings_ida.py', 'tools/generate_thunk_catalogue.py',
                      'tools/audit_c_abi_ida.py', 'tools/verify_fx_contract_gap.py', 'tools/checkpoint_fx_contract_gap.py'))
        for relative in sorted(paths):
            source = ROOT/relative; target = out/'sources'/relative
            if source.suffix == '.py': ast.parse(source.read_text(encoding='utf-8-sig'), filename=str(source))
            target.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(source, target)
            check('source snapshot '+relative, sha(source) == sha(target))
            result['sources'].append({'path': relative, 'sha256': sha(target)})
        (out/'manifest.json').write_text(json.dumps(result['sources'], indent=2)+'\n', encoding='utf-8')
        result['status'] = 'passed_fx_contract_gap_checkpoint'
    except Exception as exc: result.update(status='failed', failure=repr(exc)); raise
    finally:
        (out/'report.json').write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
        print(json.dumps({'status': result['status'], 'checks': len(result['checks']), 'sources': len(result['sources']), 'remaining_inline_sites': len(result['remaining_inline_sites'])}))


if __name__ == '__main__': main()
