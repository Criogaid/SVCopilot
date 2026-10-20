"""Replay raw native/Lua evidence for metadata actions and reducing simplify."""
import argparse
import hashlib
import json
from pathlib import Path
from probe_factory_arities import file_projection

ROOT=Path(__file__).resolve().parents[1]


def verify_native_steps(live,load,check,image):
    steps={}
    for row in live['steps']:
        q=load(row['request']);v=load(row['output']);steps[row['label']]=v
        check('native terminal '+row['label'],row['driver_exit']==0 and 'run terminal 0\n' in row['driver_stdout'] and row['driver_stdout'].endswith('unload terminal 1\n'))
        check('native GUI/status '+row['label'],v['snapshotValid'] and v['pid']==live['pid'] and v['guiBefore']==v['guiAfter']!=v['worker'] and all(v[k]==0 for k in ('setupStatus','status','cleanupStatus')))
        check('complete loaded ranges '+row['label'],len(q['ranges'])==len(v['loadedByteChecks'])>0)
        for want,got in zip(q['ranges'],v['loadedByteChecks']):
            start=want['address']-0x140000000;raw=bytes.fromhex(want['hex'])
            check('original/loaded '+want['label'],got['match'] and got['actualHex']==want['hex'] and image[start:start+len(raw)]==raw)
    return steps


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--live',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(ROOT/'captures') and not out.exists()
    out.mkdir(parents=True);(out/'tool.py').write_bytes(Path(__file__).read_bytes())
    result={'status':'incomplete','inputs':{},'checks':[]}
    def load(path):
        path=Path(path);raw=path.read_bytes();result['inputs'][str(path.resolve())]=hashlib.sha256(raw).hexdigest()
        return json.loads(raw.rstrip(b'\0'))
    def check(label,value):
        result['checks'].append({'label':label,'passed':bool(value)});assert value,label
    try:
        live=load(a.live/'report.json');image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
        check('completed/restored run',live['status']=='passed_attached_metadata_and_reducing_simplify_history' and live['restored'] and not live['pending_remote_completion'] and all(c['passed'] for c in live['checks']))
        steps=verify_native_steps(live,load,check,image)
        baseline=steps['writes-initial']['after'];final=steps['writes-final']['after']
        fixture=load(baseline['path']);file_projection(baseline,fixture,check);file_projection(final,fixture,check)
        check('whole captured model restored',final['tracks']==baseline['tracks'])
        check('clean history',[final['history'][k] for k in ('count','cursor','stampMismatch')]==[0,0,False])
        # Values here come from the defined input fixture, not the run's own
        # expected-data object or its boolean check array.
        for kind,index in (('project','1'),('group','2')):
            def metadata(label):
                wire=(a.live/(label+'-official.txt')).read_text(encoding='utf8').splitlines()
                check('official terminal '+label,wire[-1]=='ok')
                return {x[2]:x[3] for line in wire if (x:=line.split('\t'))[0]=='M' and x[1]==index}
            check(kind+' actual insert',metadata(kind+'-inserted')=={'sv2.revalidation.write':'音乐验证'})
            for n,wanted in ((0,{}),(1,{'sv2.revalidation.write':'音乐验证'}),(2,{})):
                check(kind+' real history '+str(n),metadata(kind+'-after-'+str(n))==wanted)
        for method in ('removeScriptData','clearScriptData'):
            for n in (0,1,2):
                lines=(a.live/(method+'-after-'+str(n)+'-official.txt')).read_text(encoding='utf8').splitlines()
                actual={x[2]:x[3] for line in lines if (x:=line.split('\t'))[0]=='M' and x[1]=='2'}
                wanted=({'sv2.revalidation.second':'second'} if method=='removeScriptData' else {}) if n==1 else {'sv2.revalidation.write':'音乐验证','sv2.revalidation.second':'second'}
                check(method+' actual undo/redo '+str(n),actual==wanted)
        full=[[i*705600000,0.5] for i in range(5)];reduced=[full[0],full[-1]]
        for label,wanted in [('simplify-prepared',full),('simplify-reduced',reduced),('simplify-after-0',full),('simplify-after-1',reduced),('simplify-after-2',full)]:
            lines=(a.live/(label+'-official.txt')).read_text(encoding='utf8').splitlines()
            lua=[[int(x[1]),float(x[2])] for line in lines if (x:=line.split('\t'))[0]=='P']
            check(label+' actual C and official Lua',steps[label]['after']['automation']['points']==wanted and lua==wanted)
        check('original points restored',steps['all-writes-restored']['after']['automation']['points']==baseline['automation']['points'])
        result['status']='passed_metadata_history_and_actual_point_reduction'
    except Exception as exc:result.update(status='failed',failure=repr(exc));raise
    finally:(out/'report.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    print(result['status'])


if __name__=='__main__':main()
