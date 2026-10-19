"""Replay real C/official math comparisons, original failures and byte gates."""
import argparse
import hashlib
import json
from pathlib import Path
from generate_thunk_catalogue import render

ROOT=Path(__file__).resolve().parents[1]
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('before','after','out'):p.add_argument('--'+key,type=Path,required=True)
    a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(ROOT/'captures') and not out.exists()
    out.mkdir(parents=True);r={'status':'incomplete','checks':[],'inputs':[],
        'limits':['Actual C versus official numeric closures, not Lua parsing, every CRT rounding boundary or floating exception flags.',
                  'Signed nonzero units; SDK zero-unit fallback and nonfinite casts have offline regressions.']}
    def check(label,condition):
        r['checks'].append(dict(label=label,passed=bool(condition)))
        if not condition:raise AssertionError(label)
    def load(path):
        path=Path(path);r['inputs'].append(dict(path=str(path.resolve()),sha256=sha(path)))
        return json.loads(path.read_bytes().rstrip(b'\0'))
    try:
        image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes();runs=[]
        for directory,status in ((a.before,'confirmed_original_math_discrepancies'),(a.after,'passed_deployed_math')):
            flow=load(directory/'report.json')
            check('closed math run '+str(directory),flow['status']==status and flow['restored'] and not flow['pending_remote_completion'])
            for row in flow['inputs']:check('retained input '+row['path'],sha(row['path'])==row['sha256'])
            helpers=[load(row['path']) for row in flow['inputs'] if Path(row['path']).parent.name.startswith('helpers')]
            helper,=[entry for entry in helpers if 'math' in entry.get('features',[])]
            check('strict frozen math helper',helper['status']=='passed' and 'math' in helper['features'] and all(c['exit']==0 for c in helper['commands']))
            for row in helper['sources']+helper['outputs']:check('compiled math source/output '+row['path'],sha(row.get('snapshot',row['path']))==row['sha256'])
            owner=load(flow['inputs'][0]['path'])
            check('owned detached process',owner['after']==flow['identity'] and owner['new_pid']==flow['pid'] and owner['creation_flags']=='DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP')
            check('source/copy unchanged',sha(owner['fixture']['copy'])==sha(owner['fixture']['source'])==owner['fixture']['sha256'])
            step,=flow['steps'];request=load(step['request']);raw=load(step['output'])
            check('raw request/output identity',sha(step['request'])==step['request_sha256'] and sha(step['output'])==step['output_sha256'])
            check('driver terminal run/unload',step['driver_exit']==0 and 'run terminal 0\n' in step['driver_stdout'] and step['driver_stdout'].endswith('unload terminal 1\n'))
            check('GUI typed call',raw['snapshotValid'] and raw['guiBefore']==raw['guiAfter']!=raw['worker'] and raw['pid']==flow['pid'])
            check('raw setup/call/cleanup',[raw[k] for k in ('setupStatus','status','cleanupStatus')]==[0,0,0])
            check('complete captured model/history unchanged',raw['before']==raw['after'])
            for gate,actual in zip(request['ranges'],raw['loadedByteChecks'],strict=True):
                start=gate['address']-0x140000000
                check('whole loaded/original gate '+gate['label'],gate['hex']==actual['actualHex']==image[start:start+len(gate['hex'])//2].hex())
            for row in raw['math']:
                equal=row['sdkBits']==row['officialBits'] if 'sdkBits' in row else row['sdk']==row['official']
                check('independent result equality flag '+row['method'],row['match']==equal)
            runs.append(raw['math'])
        old,new=runs
        key=lambda row:tuple(row[k] for k in ('method','input','bpm','blick','unit'))
        check('same independent original scenarios',list(map(key,old))==list(map(key,new[:len(old)])) and len(old)==20)
        for before,after in zip(old,new[:len(old)],strict=True):
            fields=('officialBits',) if 'officialBits' in after else ('official',)
            check('same official result '+after['method'],all(before[k]==after[k] for k in fields))
            check('repaired exported C '+after['method'],after['match'])
        check('signed unit additions',[(x['blick'],x['unit'],x['sdk'],x['official']) for x in new[len(old):]]==
              [(17,-2,-8,-8),(-9223372036854775808,-1,9223372036854775807,9223372036854775807)])
        check('original quotient defect retained',any(x['method']=='SV.blickRoundDiv' and x['blick']==15 and x['unit']==10 and x['sdk']==20 and x['official']==2 for x in old))
        check('original one-blick defect retained',any(x['method']=='SV.seconds2Blick' and x['input']==.3 and x['sdk']==328929551 and x['official']==328929552 for x in old))
        maps={k:load(ROOT/('captures/thunk-'+k+'.json')) for k in ('tables','arities','returns')}
        check('current generated catalogue exact',render(maps['tables'],maps['arities'],maps['returns'])==(ROOT/'sdk/backend/live/sv_thunk_tables.c').read_text(encoding='utf-8'))
        registration=load(ROOT/'captures/revalidation-20261019/math/registration-selected/registrations.json')
        for name,entry in registration['methods'].items():
            check('correct registered table/arity '+name,int(maps['tables'][name],16)==int(entry['table'],16) and maps['arities'][name]==entry['arity']==1)
            start=int(entry['table'],16)-0x140000000
            check('original registered closure '+name,image[start:start+24].hex()==entry['table_hex'])
        r['sources']=[dict(path=p,sha256=sha(ROOT/p)) for p in ('sdk/core/sv_math_contract.h','sdk/backend/live/sv_live.c','sdk/backend/mock/sv_mock.c','sdk/tests/test_math.c')]
        r['status']='passed_real_C_math_and_catalogue_repairs'
    finally:
        (out/'tool.py').write_bytes(Path(__file__).read_bytes())
        (out/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(r['status'])

if __name__=='__main__':main()
