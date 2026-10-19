"""Independently replay selected-point controller records and restored getters.

Does not mutate the model, attach Frida, or modify IDA. --check-live obtains
new bridge owners and checks restored file content/selection on the owned host.
"""
import argparse
import json
from pathlib import Path
import re
import shutil
import struct

import revalidate_sample_reads as reads
from audit_c_abi_ida import without_comments
from revalidate_live_readonly import snapshot

ROOT=reads.ROOT
BATCH=ROOT/'captures/revalidation-20261018/selected-points-controller-v1'


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--check-live',action='store_true')
    parser.add_argument('--checkpoint',action='store_true')
    args=parser.parse_args();run=args.run.resolve();out=args.out.resolve()
    if out.exists() or not out.is_relative_to(BATCH) or not run.is_relative_to(BATCH):raise SystemExit('Use new batch output')
    report={'status':'incomplete','checks':[],'evidence':[],'limits':['Native curve-only controller; no full GUI drag, Note pipeline or parent counters.',
            'No successful official selectPoints BODY invocation: bridge array input rejected; native BFE400 used with transferred host-owned keys.',
            'Independent replay does not prove unrecorded validation/collisions/value boundaries or general lifetime safety.']}
    def save():out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    def check(path,value):report['checks'].append({'path':path,'passed':bool(value)})
    def load(path):
        report['evidence'].append({'path':str(path),'sha256':reads.sha(path)})
        return json.loads(path.read_text(encoding='utf-8'))
    def points(label,actual,expected):
        check(label+'.length',len(actual)==len(expected))
        for i,(a,b) in enumerate(zip(actual,expected)):
            check(f'{label}.{i}.blick',str(a[0])==str(b[0]));check(f'{label}.{i}.value',abs(a[1]-b[1])<1e-6)
    def point_events(label,events,snap):
        relevant=[e for e in events if e['phase']==snap['stage'] and e['kind'] in {'points','ownedPoints','arrayRelease'}]
        check(label+'.getter_GUI',bool(relevant) and len({e['tid'] for e in relevant})==1 and all(e['tid'] in live['gui'] for e in relevant))
        # The global array-destructor observer also sees unrelated background
        # work. Match ordering within the actual getter execution thread.
        events=[e for e in events if e['tid'] in live['gui']]
        entries=[(i,e) for i,e in enumerate(events) if e['kind']=='ownedPoints' and e['phase']==snap['stage']]
        check(label+'.nonempty_getter_events',len(entries)==snap['count']+2)
        for j,(i,e) in enumerate(entries):
            points(f'{label}.owned{j}',e['points'],snap['points'])
            check(f'{label}.body{j}',i>0 and events[i-1]['kind']=='points' and events[i-1]['count']==snap['count'])
            check(f'{label}.cleanup{j}',i+2<len(events) and events[i+1]['kind']=='arrayRelease' and events[i+2]['kind']=='ownedRelease' and events[i+2]['owner']==e['owner'])
        return len(entries)
    try:
        live=load(run/'report.json');source=ROOT/'Synthesizer V Studio 2 Pro - Sample Project.svp'
        fixture=json.loads(source.read_bytes().rstrip(b'\0'));group=next(g for g in fixture['library'] if g['uuid']==live['target']['uuid'])
        flat=group['parameters']['mouthOpening']['points'];expected=[[str(flat[i]),flat[i+1]] for i in range(0,len(flat),2)]
        owned=load(Path(live['ownership']));copy=Path(owned['fixture']['copy']);image=ROOT/'captures/synthv-unpacked-fixed.exe';raw=image.read_bytes()
        check('source/copy/record hashes',reads.sha(source)==reads.sha(copy)==live['source_sha256']==owned['fixture']['sha256'])
        check('live status',live['status']=='passed_with_official_read_limit' and not live.get('failure') and not live.get('messages') and not live.get('cleanup_failures'))
        check('identity restored',live['before']==live['after']==owned['after'])
        check('fixture reference',fixture['tracks'][live['target']['ti']]['groups'][live['target']['ri']-1]['groupID']==group['uuid'])
        check('two ordered cases',[c['label'] for c in live['cases']]==['partial','all']);report['C_curve_calls']=0;report['C_history_calls']=0
        for relative in ('selection-static-v1','selection-static-v2','selection-static-v3','argument-static-v1'):
            index=load(BATCH/relative/'index.json');check(relative+'.input_hash',index['input_sha256']==reads.sha(image))
            for item in index['functions']:
                item=load(BATCH/relative/(item['label']+'.json'));a,b=int(item['va'],16),int(item['end_va'],16)
                check(relative+'.'+item['label']+'.bytes',bytes.fromhex(item['bytes_hex'])==raw[a-0x140000000:b-0x140000000])
        col=0x1617960;sig,offset,cd,td,chd,self_rva=struct.unpack_from('<6I',raw,col)
        check('primary COL',sig==1 and offset==0 and td==0x18AF768 and self_rva==col)
        check('primary vtable locator',struct.unpack_from('<Q',raw,0x159D2A8-8)[0]==0x140000000+col)
        check('primary vtable tail',list(struct.unpack_from('<3Q',raw,0x159D2A8+9*8))==[0x140BF93A0,0x140BF9410,0x140BF5460])
        before=(BATCH/'before-v1/sdk/backend/live/sv_layout.h').read_text(encoding='utf-8')
        current=(ROOT/'sdk/backend/live/sv_layout.h').read_text(encoding='utf-8')
        def macros(text):return dict(re.findall(r'^#define[ \t]+(SV_\w+)[ \t]+([^\r\n]+)',without_comments(text),re.M))
        old,new=macros(before),macros(current);check('original macros preserved',all(new.get(k)==v for k,v in old.items()))
        check('old nonmacro code preserved',re.sub(r'^#define[ \t]+SV_\w+[^\n]*','',without_comments(before),flags=re.M).split()==re.sub(r'^#define[ \t]+SV_\w+[^\n]*','',without_comments(current),flags=re.M).split())
        report.update(original_layout_macros=len(old),added_layout_macros=len(new)-len(old))
        raw_results=[]
        for i,row in enumerate(live['calls']):
            frame=json.loads(row['response']);check(f'rpc.{i}.frame',row['http_status']==200 and 'failure' not in row and 'error' not in frame and frame.get('id')==row['request']['id']);raw_results.append((row['request'],frame.get('result')))
        for method,expected_calls in [('getSelectedPoints',6),('hasUnfinishedEdits',4)]:
            matching=[v for q,v in raw_results if q['method']=='bridge.call' and q['params']['method']==method]
            check(method+'.observed',len(matching)==expected_calls)
        selected=[v for q,v in raw_results if q['method']=='bridge.call' and q['params']['method']=='getSelectedPoints']
        check('raw official selected keys',[[str(k) for k in v] for v in selected]==[[],[p[0] for p in expected[1:3]],[str(int(p[0])+16) for p in expected[1:3]],[],[p[0] for p in expected],[str(int(p[0])+16) for p in expected]] if len(selected)==6 else False)
        for case in live['cases']:
            label=case['label'];keys=[p[0] for p in (expected[1:3] if label=='partial' else expected)]
            shifted=sorted([[str(int(k)+16) if k in keys else k,v] for k,v in expected],key=lambda p:int(p[0]))
            response=case['response'];selection=case['selection_response'];events=response['events']
            check(label+'.responses',not response.get('failure') and not selection.get('failure') and response['dropped']==selection['dropped']==0)
            check(label+'.argument_consumed',selection['consumedCount']==0)
            frees=[e for e in selection['events'] if e['kind']=='hostFree' and e['phase']=='selectNative' and e['buffer']==selection['argument']['buffer']]
            check(label+'.exact_transferred_free',len(frees)==1 and frees[0]['tid'] in live['gui'])
            selects=[e for e in selection['events'] if e['kind']=='selection.select']
            check(label+'.native_select_input',len(selects)==1 and selects[0]['self']==selection['before']['self'] and selects[0]['count']==len(keys) and selects[0]['type']==8 and selects[0]['buffer']==selection['argument']['buffer'] and selects[0]['suffix']==live['selection_layout']['empty'])
            for r in [selection,response]:
                state=r['before'];check(label+'.identity',int(state['self'],16)==int(state['editor'],16)+live['selection_layout']['embedded'] and state['tid'] in live['gui'] and state['bound']!='0x0')
                for snap in r['snapshots']:
                    report['C_curve_calls']+=point_events(label+'.'+r['request']['mode']+'.'+snap['stage'],r['events'],snap)
            check(label+'.four_states',[s['stage'] for s in response['snapshots']]==['before','staged','shifted','committed'])
            for snap in response['snapshots']:
                state=snap['stage'];transient=state in ('staged','shifted');moved=state in ('shifted','committed');prefix=label+'.'+state
                logical=shifted if moved else expected;remaining=[p for p in expected if p[0] not in keys];chosen=[p for p in expected if p[0] in keys]
                wanted={'base':remaining,'selected':[[str(int(k)+16) if moved else k,v] for k,v in chosen], 'original':chosen,'working':logical} if transient else {'base':logical,'selected':[],'original':[],'working':[]}
                for name in wanted:points(prefix+'.tree.'+name,snap['trees'][name],wanted[name])
                points(prefix+'.C',snap['points'],[] if transient and label=='all' else logical)
                check(prefix+'.unfinished',snap['selection']['unfinished']==int(transient))
                wanted_keys=[] if transient else [str(int(k)+16) for k in keys] if moved else keys
                actual_keys=[k for s in snap['selection']['sets'] for k in s['keys']]
                check(prefix+'.selected_list',actual_keys==wanted_keys)
                check(prefix+'.bounds_thread',snap['onePast']==-7 and snap['untouched'] and snap['tid'] in live['gui'])
            for kind,phase in [('prepare','prepareController'),('commit','commitController')]:
                found=[e for e in events if e['kind']=='selection.'+kind];check(label+'.controller.'+kind,len(found)==1 and found[0]['self']==response['before']['self'] and found[0]['phase']==phase and found[0]['tid'] in live['gui'])
            for kind,phase in [('stage','prepareController'),('shift','shiftNative'),('commit','commitController')]:
                found=[e for e in events if e['kind']=='native.'+kind and e['curve']==response['curve']]
                check(label+'.curve.'+kind,len(found)==1 and found[0]['phase']==phase and found[0]['tid'] in live['gui'])
            for phase in ['shiftNative','commitController']:
                found=[e for e in events if e['kind']=='notify' and e['source']==response['curve'] and e['phase']==phase]
                check(label+'.sync_notify.'+phase,bool(found) and all(e['async']==0 and e['tid'] in live['gui'] for e in found))
            check(label+'.history_sequence',[r['kind'] for r in case['history']]==['undo','redo','undo'])
            for i,row in enumerate(case['history']):
                reference=shifted if i==1 else expected;check(label+f'.history{i}.return',bool(row['value']))
                check(label+f'.history{i}.trace_not_dropped',row['read']['dropped']==0)
                points(label+f'.history{i}.C',row['read']['snapshot']['points'],reference);points(label+f'.history{i}.official',row['official'],reference)
                report['C_curve_calls']+=point_events(label+f'.history{i}',row['read']['events'],row['read']['snapshot']);report['C_history_calls']+=1
        if args.check_live:
            check('current identity',snapshot()==live['after']);check('current DLLs',reads.sha(ROOT/'adapter/dwmapi.dll')==reads.sha(Path(live['after']['path']).with_name('dwmapi.dll'))==live['adapter_sha256'])
            restored=out.with_suffix('');restored.mkdir();audit=reads.Audit(restored);reads.FIXTURE=copy;reads.GETTERS|={'getParameter','getType','getAllPoints','getMainEditor','getSelection','hasUnfinishedEdits','getSelectedPoints'}
            handles=[]
            def obj(*a):h=audit.obj(*a);handles.append(h);return h
            try:
                audit.require_adapter_match=True;audit.run(False)
                p=obj('getProject');g=obj('getNoteGroup',p,[next(i for i,g in enumerate(fixture['library']) if g['uuid']==group['uuid'])+1]);c=obj('getParameter',g,['mouthOpening'])
                check('restored target UUID',audit.call('getUUID',g)==group['uuid']);points('restored target file',audit.call('getAllPoints',c),expected)
                e=obj('getMainEditor');s=obj('getSelection',e)
                check('restored no unfinished',audit.call('hasUnfinishedEdits',s) is False);check('restored selected keys empty',audit.call('getSelectedPoints',s,['mouthOpening'])==[])
            finally:
                for h in reversed(handles):audit.free(h)
                audit.report['status']='passed' if all(r['passed'] for r in audit.report['checks']) else 'failed';audit.save();audit.log.close()
            check('current identity after',snapshot()==live['after'])
        if args.checkpoint:
            notes=load(BATCH/'ida-checkpoint-v1.json')
            check('IDA saved identity',notes['status']=='saved_and_readback_passed' and notes['readback_count']==13 and reads.sha(Path(notes['idb_path']))==notes['idb_sha256'])
            check('IDA note bytes',reads.sha(Path(notes['notes_path']))==notes['notes_sha256'])
            baseline=load(BATCH/'before-v1/manifest.json')
            for entry in baseline:
                if entry['path'] in {'sdk/backend/live/sv_automation.c','sdk/include/sv_sdk.h'}:
                    check('unchanged product '+entry['path'],reads.sha(ROOT/entry['path'])==entry['sha256'])
            added=set(new)-set(old)
            for path in [*(ROOT/'sdk/backend/live').glob('*'),*(ROOT/'adapter/src').glob('*')]:
                if path.suffix in {'.h','.c','.cpp'} and path.name!='sv_layout.h':
                    check('new macros unused '+path.name,not (set(re.findall(r'\bSV_\w+\b',without_comments(path.read_text(encoding='utf-8-sig'))))&added))
            check('live probe source retained',reads.sha(ROOT/'tools/probe_selected_points_controller.py')==reads.sha(run/'tool.py'))
            sources=out.with_suffix('').with_name(out.stem+'-sources');sources.mkdir()
            files=['sdk/backend/live/sv_layout.h','sdk/backend/live/sv_automation.c','sdk/include/sv_sdk.h',
                   'docs/C_ABI_REVALIDATION.md','docs/REVALIDATION.md','docs/SESSION_STATE.md',
                   'tools/probe_selected_points_controller.py','tools/verify_selected_points_controller.py','tools/annotate_selected_points_ida.py',
                   'tools/probe_automation_overlay.py','tools/revalidate_sdk_curves.py','tools/audit_c_abi_ida.py']
            manifest=[]
            for relative in files:
                dest=sources/relative;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/relative,dest)
                manifest.append({'path':relative,'sha256':reads.sha(dest)})
            (sources/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
            report['source_snapshot']=str(sources)
        report['status']='passed' if all(c['passed'] for c in report['checks']) else 'failed'
    except Exception as exc:report.update(status='error',failure=repr(exc));raise
    finally:save()
    print(json.dumps({'status':report['status'],'checks':len(report['checks']),'failed':[c for c in report['checks'] if not c['passed']],
                      'C_curve_calls':report['C_curve_calls'],'C_history_calls':report['C_history_calls']}),flush=True)
    return 0 if report['status']=='passed' else 1


if __name__=='__main__':raise SystemExit(main())
