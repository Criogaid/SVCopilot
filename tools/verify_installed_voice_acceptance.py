"""Replay retained installed-inventory or real F0 acceptance; never call the host.

The physical metadata is an independent test oracle, never a product fallback.
Historical F0 uses its retained DLL and unchanged sampler sources, not a newer
installed DLL. Native requests, full loaded bytes, buffers and history are read
directly rather than trusting the controller's check list.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import struct

from probe_factory_arities import file_projection

ROOT=Path(__file__).resolve().parents[1]


def load(path):return json.loads(Path(path).read_bytes().rstrip(b'\0'))
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--live',type=Path,required=True)
    p.add_argument('--deployed-artifact',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--build-report',type=Path,help='Explicit frozen product build for this run')
    a=p.parse_args();out=a.out.resolve()
    assert out.is_relative_to(ROOT/'captures') and not out.exists()
    out.mkdir(parents=True);(out/'tool.py').write_bytes(Path(__file__).read_bytes())
    report={'status':'incomplete','checks':[],'inputs':[]}
    def check(label,value):
        report['checks'].append({'label':label,'passed':bool(value)})
        if not value:raise AssertionError(label)
    def read(path):
        report['inputs'].append({'path':str(Path(path).resolve()),'sha256':sha(path)})
        return load(path)
    def input_with_status(run,status):
        matches=[Path(row['path']) for row in run['inputs'] if Path(row['path']).suffix.lower()=='.json'
                 and isinstance((value:=load(row['path'])),dict) and value.get('status')==status]
        check('one retained '+status+' input',len(matches)==1)
        return read(matches[0])
    def content(snapshot):
        result=copy.deepcopy(snapshot)
        # Curve address can change when the native project loader restores it.
        result.get('automation',{}).pop('raw',None)
        return result
    try:
        run=read(a.live/'report.json')
        check('completed and restored',run['restored'] and not run['pending_remote_completion'])
        for row in run['inputs']:check('retained producer input '+row['path'],sha(row['path'])==row['sha256'])
        owner=input_with_status(run,'deployed_and_open_readback_passed')
        check('exact detached ownership',owner['creation_flags']=='DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP' and owner['after']==run['identity'] and owner['new_pid']==run['pid'])
        check('retained actual DLL',sha(a.deployed_artifact)==owner['installed_after_sha256'])
        for key in ('source','copy'):check('fixture bytes '+key,sha(owner['fixture'][key])==owner['fixture']['sha256'])
        fixture=read(owner['fixture']['source'])
        image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
        check('authoritative image',hashlib.sha256(image).hexdigest()=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        steps={}
        for row in run['steps']:
            check('request/output hashes '+row['label'],sha(row['request'])==row['request_sha256'] and sha(row['output'])==row['output_sha256'])
            q,v=read(row['request']),read(row['output']);steps[row['label']]=(q,v)
            check('terminal native '+row['label'],row['driver_exit']==0 and 'run terminal 0\n' in row['driver_stdout'] and row['driver_stdout'].endswith('unload terminal 1\n'))
            check('GUI and native status '+row['label'],v['snapshotValid'] and v['pid']==run['pid'] and v['guiBefore']==v['guiAfter']!=v['worker'] and all(v[k]==0 for k in ('setupStatus','status','cleanupStatus')))
            check('loaded ranges count '+row['label'],len(q['ranges'])==len(v['loadedByteChecks'])>0)
            for want,got in zip(q['ranges'],v['loadedByteChecks']):
                start=want['address']-0x140000000;body=bytes.fromhex(want['hex'])
                check('complete loaded bytes '+want['label'],got['match'] and got['actualHex']==want['hex'] and image[start:start+len(body)]==body)
        if run['status']=='passed_computed_pitch_with_installed_voice':
            for relative in ('sdk/backend/live/sv_live.c','sdk/core/sv_f0_contract.h','sdk/backend/live/sv_thunk.c','sdk/backend/live/sv_scalar_setters.cpp'):
                check('unchanged real F0 consumer '+relative,sha(ROOT/relative)==run['sources'][relative])
            baseline=steps['baseline'][1]['after'];bound=steps['f0-bind-installed'][1]
            file_projection(baseline,fixture,check)
            changed=copy.deepcopy(baseline['tracks'])
            descriptor=dict(changed[6]['refs'][1]['database'],name='Mai 2')
            changed[6]['refs'][1].update(database=descriptor,localDatabase=descriptor)
            check('only native descriptor binding changed',bound['after']['tracks']==changed and bound['databaseWrite']['afterSdk']==descriptor)
            check('caller bytes independent and implicit finish',bound['databaseWrite']['callerAfterHex']=='dd'*256 and not bound['databaseWrite']['activeAfterCall'])
            for label,voiced in (('f0-normal',True),('f0-unvoiced',False)):
                q,v=steps[label];query=q['f0'];samples=v['f0']['samples']
                official=[json.loads(c['response'])['result'] for c in run['calls'] if c['request']['method']=='bridge.call' and c['request']['params'].get('method')=='getComputedPitchForGroup' and c['request']['params']['args'][1:]==[query['begin'],query['step'],query['capacity']]][-1]
                expected=[dict(blick=query['begin']+i*query['step'],pitch=struct.unpack('<f',struct.pack('<f',x))[0] if x is not None else 0.0,hasVoice=x is not None) for i,x in enumerate(official)]
                check('real semitone/VOID/count/coordinates '+label,v['f0']['status']==0 and v['f0']['count']==len(samples)==query['capacity'] and samples==expected)
                check('real voiced/unvoiced data '+label,len(samples)>0 and all(x['hasVoice']==voiced for x in samples))
                check('sample read preserves model/history '+label,v['before']==v['after'])
            for i,redo in enumerate((False,True,False)):
                v=steps['f0-binding-history-'+str(i)][1]['after']
                check('native binding undo/redo '+str(i),v['tracks']==(changed if redo else baseline['tracks']) and [v['history'][k] for k in ('count','cursor','stampMismatch')]==[1,int(redo),redo])
            check('full captured restoration',content(steps['f0-final'][1]['after'])==content(baseline))
            report['status']='passed_real_installed_voice_f0_replay'
        elif run['status']=='passed_installed_singers_c_and_rpc':
            physical=input_with_status(run,'physical_metadata_decoded')
            expected=[]
            for x in physical['voices']:
                properties=dict(language='',pitchRange='')
                if run.get('voice_properties'):
                    check('one independent metadata record',len(x['catalogue_matches'])==1)
                    meta=x['catalogue_matches'][0];check('independent description bytes',sha(meta['path'])==meta['sha256'])
                    description=read(meta['path']);properties=dict(language=','.join(description['languages']),pitchRange=description['pitchRange'])
                expected.append(dict(name=x['name'],vendor=x['vendor'],version=x['version'],vdbUri=x['name'],**properties))
            for row in physical['voices']:check('independent metadata bytes '+row['name'],sha(row['metadata_path'])==row['sha256'])
            q,v=steps['installed-read'];baseline=v['before'];result=v['workerInstalledSingers']
            file_projection(baseline,fixture,check)
            check('read only and inactive',q['action']=='read' and q['installedSingers'] and v['before']==v['after'] and not baseline['sessionActive'])
            check('real C count and errors',result['count']==len(expected)>0 and [result[k] for k in ('nullStatus','zeroStatus','negativeStatus')]==[-2,-3,-3] and result['invalidBufferHex']=='a5'*480)
            for scan in result['scans']:
                capacity=scan['capacity'];count=len(expected)
                if capacity<count:
                    check('insufficient capacity preserves output',scan['status']==-7 and scan['bufferHex']=='a5'*(480*capacity))
                else:
                    check('actual C vs physical metadata',scan['status']==count and sorted(scan['items'],key=lambda x:x['name'])==sorted(expected,key=lambda x:x['name']))
                    encoded=b''.join(b''.join(item[k].encode('utf8').ljust(n,b'\0') for k,n in zip(('name','vendor','version','language','pitchRange','vdbUri'),(64,64,32,32,32,256))) for item in scan['items'])
                    check('all C bytes and unused capacity',bytes.fromhex(scan['bufferHex'])==encoded+b'\xa5'*(480*(capacity-count)))
            wire=next(json.loads(x['response'])['result'] for x in run['calls'] if x['request']['method']=='sv_list_installed_singers')
            expected_wire=[{('lang' if k=='language' else k):v for k,v in x.items()} for x in expected]
            check('real RPC matches independent metadata',wire['count']==len(expected) and sorted(wire['singers'],key=lambda x:x['name'])==sorted(expected_wire,key=lambda x:x['name']))
            check('full readonly model/history restoration',steps['installed-final'][1]['after']==baseline)
            if a.build_report:
                build=read(a.build_report);check('product build passed',build['status']=='passed_sdk_and_adapter_builds_sources_frozen' and all(x['exit']==0 for x in build['commands']))
                for row in build['sources']:
                    check('retained compiled source '+row['path'],sha(a.build_report.parent/'sources'/row['path'])==row['sha256'])
                check('actual deployed artifact from this build',any(row['path']=='adapter/dwmapi.dll' and row['sha256']==sha(a.deployed_artifact) for row in build['outputs']))
            else:
                for row in load(a.live.parent/'build-v1/sources.json'):
                    check('retained product source '+row['path'],sha(row['snapshot'])==row['sha256'])
            report['status']='passed_installed_singers_c_rpc_replay'
        else:raise ValueError('Not a supported completed positive run')
    except Exception as exc:
        report.update(status='failed',failure=repr(exc));raise
    finally:(out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(report['status'])


if __name__=='__main__':main()
