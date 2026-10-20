"""Reconcile maintained Automation diagnostics with complete static and raw evidence.

Capture runs inside the authoritative IDA database; main is entirely offline.
No host calls, lifecycle changes or mutations. Public API acceptance is separate.
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import re
import shutil

from annotate_lock_imports_ida import identity
from audit_c_abi_ida import without_comments
from verify_track_removal_native import function_tokens

ROOT=Path(__file__).resolve().parents[1]
OLD=ROOT/'captures/revalidation-20261018'
BATCH=ROOT/'captures/revalidation-20261020/automation-diagnostics'
STATIC={
    'automation-interpolation-v1':'static-v4/functions',
    'automation-vectors-v1':'static-v1/functions',
    'automation-transient-v1':'static-v1/functions',
    'automation-modes-v1':'static-v1/functions',
    'automation-clone-v1':'static-v2/functions',
    'automation-setters-v1':'static-v1',
}


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def tokens(text):return re.findall(r'"(?:\\.|[^"\\])*"|\w+|[^\w\s]',without_comments(text))


def capture(db,output):
    image,idb=identity(db);raw=image.read_bytes();out=Path(output).resolve()
    assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True)
    result={'status':'incomplete','image_sha256':sha(image),'idb':str(idb),'tool_sha256':sha(__file__),'inputs':{},'functions':{},'tables':{}}
    try:
        for domain,directory in STATIC.items():
            folder=OLD/domain/directory;manifest=json.loads((folder/'index.json').read_bytes())
            result['inputs'][str(folder/'index.json')]=sha(folder/'index.json')
            for row in manifest['functions']:
                path=folder/(row['label']+'.json');body=json.loads(path.read_bytes())
                a,b=int(body['va'],16),int(body['end_va'],16);f=db.functions.get_at(a)
                assert f and (f.start_ea,f.end_ea)==(a,b),(domain,row['label'])
                code=db.bytes.get_bytes_at(a,b-a)
                assert code==raw[a-0x140000000:b-0x140000000] and code.hex()==body['bytes_hex']
                result['inputs'][str(path)]=sha(path)
                if hex(a) not in result['functions']:
                    result['functions'][hex(a)]={'end':hex(b),'sha256':hashlib.sha256(code).hexdigest(),
                        'disassembly':db.functions.get_disassembly(f),'pseudocode':db.functions.get_pseudocode(f).to_text()}
            for row in manifest.get('tables',[]):
                a=int(row['va'],16);code=bytes.fromhex(row['bytes_hex'])
                assert db.bytes.get_bytes_at(a,len(code))==raw[a-0x140000000:a-0x140000000+len(code)]==code
                result['tables'][hex(a)]=row
        result['status']='passed_complete_automation_diagnostics_current_ida'
    finally:(out/'report.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    return {'status':result['status'],'functions':len(result['functions'])}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True)
    shutil.copyfile(__file__,out/'tool.py')
    result={'status':'incomplete','inputs':{},'consumers':[],'limits':[
        'Reuses original finite valid-key scalar/vector/transient/mode cases; no new host calls.',
        'Direct stages are not a full GUI selection controller. No collision/clamp/OOM/stale or generic concurrent lifetime guarantee.',
        'Mutable definition String pointers are static-dump data, not an immutable loaded-code admission range.',
        'Legacy wrong vector offsets remain explicitly disproved, not supported storage access.']}
    def load(path):
        path=Path(path);result['inputs'][str(path)]=sha(path)
        return json.loads(path.read_bytes().rstrip(b'\0'))
    try:
        static=load(BATCH/'ida-final/report.json')
        assert static['status']=='passed_complete_automation_diagnostics_current_ida'
        captured_tool=BATCH/'ida-final/tool.py'
        assert static['tool_sha256']==sha(captured_tool)
        def capture_ast(path):
            tree=ast.parse(Path(path).read_text(encoding='utf8'))
            return ast.dump(next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='capture'))
        assert capture_ast(captured_tool)==capture_ast(__file__)
        assert static['image_sha256']==sha(ROOT/'captures/synthv-unpacked-fixed.exe')
        for path,digest in static['inputs'].items():assert sha(path)==digest,path
        protected=load(ROOT/'captures/revalidation-20261019/thunk-errors/replay-v2/report.json')
        assert protected['status']=='passed_shared_thunk_replacement_and_raw_terminals'
        protected_build=load(ROOT/'captures/revalidation-20261019/thunk-errors/build-v1/report.json')
        original=ROOT/'captures/revalidation-20261019/thunk-errors/build-v1/sources/sdk/backend/live/sv_thunk.c'
        assert sha(original)==next(x['sha256'] for x in protected_build['sources'] if x['path']=='sdk/backend/live/sv_thunk.c')
        before=tokens(original.read_text(encoding='utf8'))
        after=tokens((ROOT/'sdk/backend/live/sv_thunk.c').read_text(encoding='utf8'))
        # Later NULL result support adds one discriminator; it does not change
        # the non-NULL Automation scalar/array/string invocation owners.
        addition=tokens('if(r->tag==SV_THUNK_TAG_NULL)return SV_THUNK_NULL;')
        positions=[i for i in range(len(after)) if after[i:i+len(addition)]==addition]
        assert len(positions)==1
        i=positions[0];assert before==after[:i]+after[i+len(addition):]
        layout=(ROOT/'sdk/backend/live/sv_layout.h').read_text(encoding='utf8')
        def constant(text,name):
            match=re.search(r'^#define\s+'+re.escape(name)+r'\s+(0x[\da-fA-F]+|\d+)',text,re.M)
            return int(match[1],0) if match else None
        # Exact function tokens exclude comments; compare the diagnostic slice
        # rather than the unrelated features added to the shared transport TU.
        helper=load(OLD/'automation-transient-v1/helper-v1/report.json')
        assert helper['status']=='passed' and all(row['exit']==0 for row in helper['commands'])
        sources={row['path']:Path(row['snapshot']) for row in helper['sources']}
        for row in helper['sources']+helper['outputs']:assert sha(row.get('snapshot',row['path']))==row['sha256']
        for relative in ('adapter/tests/probe_automation_ranges.h','adapter/tests/probe_automation_vectors.h','adapter/tests/probe_automation_transient.h'):
            assert tokens(sources[relative].read_text(encoding='utf8'))==tokens((ROOT/relative).read_text(encoding='utf8')),relative
            result['consumers'].append(relative)
        relative='adapter/tests/probe_automation_interpolation.h'
        for name in ('curve_eval_entry','curve_evaluation_snapshot'):
            assert function_tokens(sources[relative],name)==function_tokens(ROOT/relative,name),name
        result['consumers'].append(relative)
        used=set()
        for relative in result['consumers']:used.update(tokens((ROOT/relative).read_text(encoding='utf8')))
        previous=sources['sdk/backend/live/sv_layout.h'].read_text(encoding='utf8')
        for name in used:
            value=constant(previous,name)
            if value is not None:assert constant(layout,name)==value,name
        for name in ('SvHostAutomationTree','SvHostBlickKeyArray','SvHostAutomationStageFn','SvHostAutomationShiftFn','SvHostAutomationCommitFn'):
            for text in (previous,layout):assert name in text
            old=re.search(r'typedef\s+(?:struct\s*\{[^}]*\}\s*'+name+r'\s*;|void\s*\(\*'+name+r'\)[^;]*;)',without_comments(previous),re.S)
            new=re.search(r'typedef\s+(?:struct\s*\{[^}]*\}\s*'+name+r'\s*;|void\s*\(\*'+name+r'\)[^;]*;)',without_comments(layout),re.S)
            assert old and new and tokens(old[0])==tokens(new[0]),name
        for domain,verifier in (
            ('automation-interpolation-v1','verify_automation_interpolation_live.py'),
            ('automation-vectors-v1','verify_automation_vectors_live.py'),
            ('automation-transient-v1','verify_automation_transient_live.py'),
            ('automation-modes-v1','verify_automation_modes_live.py')):
            replay=load(OLD/domain/'current-replay-20261020/report.json')
            assert replay['status'].startswith('passed_') and all(x['passed'] for x in replay['checks'])
            assert sha(OLD/domain/'current-replay-20261020/tool.py')==sha(ROOT/'tools'/verifier)
            for row in replay['inputs']:assert sha(row['path'])==row['sha256'],row['path']
        # Retain static replay scope: complete BODY/caller/table checks are
        # independent of header spellings and of the live controller status.
        for domain in ('automation-interpolation-v1','automation-vectors-v1','automation-transient-v1','automation-modes-v1','automation-clone-v1'):
            directory='current-static-compatible-20261020' if domain=='automation-clone-v1' else 'current-static-20261020'
            replay=load(OLD/domain/directory/'report.json')
            assert replay['status'].startswith('passed_') and all(x['passed'] for x in replay['checks'])
            for row in replay['inputs']:assert sha(row['path'])==row['sha256']
        result['status']='passed_current_automation_diagnostics_reuse'
    except Exception as exc:
        result.update(status='failed',failure=repr(exc));raise
    finally:(out/'report.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    print(result['status'])


if __name__=='__main__':main()
