"""Offline replay of independent native cores or owned bridge/callback paths."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
from probe_factory_arities import file_projection
from verify_write_scenarios import verify_native_steps

ROOT=Path(__file__).resolve().parents[1]


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--live',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(ROOT/'captures') and not out.exists();out.mkdir(parents=True)
    (out/'tool.py').write_bytes(Path(__file__).read_bytes());(out/'native-verifier.py').write_bytes((ROOT/'tools/verify_write_scenarios.py').read_bytes())
    report={'status':'incomplete','checks':[],'inputs':{}}
    def load(path):
        path=Path(path);raw=path.read_bytes();report['inputs'][str(path.resolve())]=hashlib.sha256(raw).hexdigest();return json.loads(raw.rstrip(b'\0'))
    def check(label,value):report['checks'].append({'label':label,'passed':bool(value)});assert value,label
    try:
        run=load(a.live/'report.json');cores=run['status']=='passed_independent_native_audio_and_detached_cores'
        check('completed owned acceptance',run['status'] in ('passed_independent_native_audio_and_detached_cores','passed_owned_structured_bridge_and_native_callbacks') and run['restored'] and not run['pending_remote_completion'] and all(x['passed'] for x in run['checks']))
        steps=verify_native_steps(run,load,check,(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes())
        prefix='cores' if cores else 'bridge';baseline=steps[prefix+'-initial']['after'];final=steps[prefix+'-final']['after']
        fixture=load(baseline['path']);file_projection(baseline,fixture,check);file_projection(final,fixture,check)
        check('complete captured model restored',baseline['tracks']==final['tracks'])
        check('history clean',[final['history'][k] for k in ('count','cursor','stampMismatch')]==[0,0,False])
        if cores:
            value=steps['cores-independent']['nativeCores']
            check('native audio effective ABI',value['gui']==value['sourceThread'] and value['initializeCalls']==1 and value['sourceFrames']==480 and value['sourceRate']==(48000/44100)*44100)
            check('native audio borrowed-source cleanup',value['negativeRatio']==0 and value['releaseCalls']==1 and value['sourceDestroyCalls']==0)
            check('raw root ownership',value['root']==value['project'])
            time=fixture['time'];tempos=time['tempo']
            check('independent sample constant tempo',len(tempos)==1 and tempos[0]['position']==0 and time.get('startTimeSeconds',0)==0)
            check('raw int64 time from independent file',value['blickAt1_25']==int(1.25*tempos[0]['bpm']/60*705600000))
            check('raw detached add value',value['detachedAdd'] is True and value['detachedCount']==1 and value['detachedBlick']==123456789 and value['detachedValue']==0.25)
            check('native core calls preserve model/history',steps['cores-independent']['after']==baseline)
            report['status']='passed_independent_audio_and_native_cores_replay'
        else:
            reads=[];polls=[]
            for call in run['calls']:
                q=call['request'];response=json.loads(call['response'])
                if q['method']=='bridge.call' and q['params']['method']=='getScriptData' and 'result' in response:reads.append(response['result'])
                if q['method']=='bridge.callback.poll' and 'result' in response:polls.append(response['result'])
            expected={'title':'结构验证','ok':True,'none':None,'items':[1,None,{'voice':'日本語','enabled':False}],'emptyDict':{},'emptyArray':[]}
            check('actual JSON nested ownership and redo',len(reads)==2 and all(x==expected and type(x['ok']) is bool and type(x['items'][2]['enabled']) is bool for x in reads))
            for label in ('structured-official-written','structured-official-1'):
                check('independent official Lua assertions '+label,'v.ok==true' in steps[label]['structuredLuaSource'] and steps[label]['status']==0)
            check('mixed callback native source',"q.callback(42,true,'回调',nil)" in steps['callback-mixed-arguments']['structuredLuaSource'])
            boundary=steps['callback-c-history-boundary']
            check('actual C undo boundary keeps callback live',boundary['commitsAfter']==boundary['commitsBefore']+1)
            end=steps['callback-end-with-pending-timer']
            check('pending timer scheduled then C end on one GUI call',end['callbackEnvironmentEnded'] and end['callbackEndThread']==end['guiAfter'] and 'SV:setTimeout(150,q.callback)' in end['callbackEndSource'])
            events=[event for poll in polls for event in poll['events']]
            check('real timer and mixed values',{'argc':0} in events and {'argc':4,'arg1':42,'arg2':True,'arg3':'回调'} in events)
            check('callback capacity boundary',sum(x['dropped'] for x in polls)==8 and [x for x in events if x['argc']==1]==[{'argc':1,'arg1':i} for i in range(1,33)])
            check('finish/end stale callbacks rejected',sum(q['request']['method']=='bridge.callback.poll' and json.loads(q['response']).get('error',{}).get('code')==-32004 for q in run['calls'])==2)
            # The only generated catalogue delta is the two original registered
            # methods that were deliberately left out of the prior scope.
            registered=load(ROOT/'captures/revalidation-20261020/remaining-catalogue/static-v1/registrations.json')['methods']
            for kind in ('tables','arities','returns'):
                current=load(ROOT/('captures/thunk-'+kind+'.json'))
                old=json.loads(subprocess.check_output(['git','show','3c038af:captures/thunk-'+kind+'.json'],cwd=ROOT))
                additions={'NoteGroup.setScale','PitchControlPoint.isTemporary'} if kind!='returns' else set()
                check('only registered '+kind+' additions',set(current)-set(old)==additions and all(current[k]==v for k,v in old.items()))
                if kind=='tables':check('all reviewed direct registrations covered',set(registered)<=set(current) and all(current[k]==registered[k]['table'] for k in additions))
            report['status']='passed_owned_bridge_and_callback_lifetime_replay'
    except Exception as exc:report.update(status='failed',failure=repr(exc));raise
    finally:(out/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print(report['status'])


if __name__=='__main__':main()
