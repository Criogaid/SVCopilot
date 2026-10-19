"""Actual SDK TimeAxis count/entry reads vs file/official and GUI RTTI.

Default/baseline are read-only. --markers loads one time-only sample derivative
using the verified GUI open path and always restores the owned byte-exact copy.
No setter, Lua, host NativeFunction, model memory write, input or lifecycle action.
"""
import argparse
import json
from pathlib import Path
import re
import sys
import frida
import revalidate_sample_reads as reads
from probe_model_text_reads import Audit
from probe_var_lifetimes import window_threads
from probe_scalar_boundaries import fixtures, tempo_marks, meter_marks, meter_wire
from revalidate_live_readonly import snapshot

ROOT,sha=reads.ROOT,reads.sha
sys.path.insert(0,str(ROOT/'sdk/tests'))
from test_bridge_live import Process

JS=r"""
const evidence=EVIDENCE,fields=FIELDS,gui=GUI;
const host=Process.enumerateModules().find(m=>m.name.toLowerCase()==='synthv-studio.exe');
const adapter=Process.enumerateModules().find(m=>m.path.toLowerCase()===ADAPTER.toLowerCase());
if(!host||host.base.toString()!=='0x140000000'||!adapter)throw Error('Wrong modules');
for(const e of Object.values(evidence)){
 const hex=Array.from(new Uint8Array(ptr(e.va).readByteArray(e.hex.length/2))).map(v=>v.toString(16).padStart(2,'0')).join('');
 if(hex!==e.hex)throw Error('Loaded bytes differ '+e.va);
}
const opts={exceptions:'propagate',scheduling:'cooperative'},api={};
for(const kind of ['tempo','meter']){
 api[kind+'Count']=new NativeFunction(adapter.getExportByName('sv_timeaxis_get_'+kind+'_count'),'int',['pointer'],opts);
 api[kind]=new NativeFunction(adapter.getExportByName('sv_timeaxis_get_'+kind),'int',['pointer','int','pointer'],opts);
}
let armed=null,raw=null,phase=null,events=[],rows=[],dropped=0;
function inside(p,e){return p.compare(ptr(e.va))>=0&&p.compare(ptr(e.end))<0;}
Interceptor.attach(ptr(evidence.dynamicCast.va),{
 onEnter(args){this.capture=armed&&inside(this.returnAddress,evidence[armed.body])&&args[2].equals(ptr(fields.sourceTD))&&args[3].equals(ptr(armed.body==='project'?fields.projectTD:fields.axisTD));this.event=null;
 if(phase&&inside(this.returnAddress,{va:adapter.base.toString(),end:adapter.base.add(adapter.size).toString()})){
  this.event={tid:Process.getCurrentThreadId(),raw:args[0].toString(),source:args[2].toString(),target:args[3].toString(),delta:args[1].toInt32(),flags:args[4].toInt32()};
  if(events.length<32)events.push(this.event);else dropped++;
 }},
 onLeave(result){if(this.capture&&!result.isNull())raw=result.toString();if(this.event)this.event.typed=result.toString();}
});
function call(req){
 events=[];dropped=0;const receiver=ptr(req.receiver),row={request:req,tid:Process.getCurrentThreadId()};
 if(req.count){row.value=api[req.kind+'Count'](receiver);}
 else{
  const out=Memory.alloc(32);out.writeByteArray(Array(32).fill(0xa5));
  row.rc=api[req.kind](receiver,req.index,req.nullOut?ptr(0):out);
  const bytes=Array.from(new Uint8Array(out.readByteArray(32)));
  row.unchanged=bytes.every(b=>b===0xa5);row.tail=bytes.slice(req.kind==='tempo'?16:24).every(b=>b===0xa5);
  if(row.rc===0)row.value=req.kind==='tempo'?{blick:out.readS64().toString(),bpm:out.add(8).readDouble()}:
   {blick:out.readS64().toString(),measure:out.add(8).readS32(),numerator:out.add(12).readS32(),denominator:out.add(16).readS32()};
 }
 row.events=events;row.dropped=dropped;return row;
}
function normal(kind,receiver,count){return [call({kind,receiver,count:true}),...Array.from({length:count},(_,index)=>call({kind,receiver,index}))];}
for(const body of ['project','tempo','meter'])Interceptor.attach(ptr(evidence[body].va),{
 onEnter(){this.active=armed&&armed.body===body;},
 onLeave(){if(!this.active)return;if(!raw)throw Error('No typed receiver');const row={body,raw,tid:Process.getCurrentThreadId()};
  if(body!=='project'){phase='gui';try{row.sdk=normal(body,raw,armed.count);}finally{phase=null;}}rows.push(row);}
});
rpc.exports={identity(){return {gui,host:host.path,adapter:adapter.path};},arm(body,count){armed={body,count};raw=null;rows=[];},
 take(){armed=null;return rows;},normal(kind,receiver,count){phase='worker';try{return normal(kind,receiver,count);}finally{phase=null;}},
 bound(req){phase='worker';try{return call(req);}finally{phase=null;}}};
"""


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--pid',type=int,required=True);p.add_argument('--owned-report',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True);p.add_argument('--baseline',action='store_true');p.add_argument('--markers',action='store_true')
    args=p.parse_args();out=args.out.resolve()
    if out.exists() or not out.is_relative_to(ROOT/'captures'):raise SystemExit('Use NEW output below captures')
    if args.baseline and args.markers:raise SystemExit('Baseline uses the unchanged sample only')
    out.mkdir(parents=True);audit=Audit(out);report,must=audit.report,audit.must
    source=ROOT/'Synthesizer V Studio 2 Pro - Sample Project.svp'
    report.update(tool_sha256=sha(Path(__file__)),python=sys.version,frida=frida.__version__,baseline=args.baseline,markers=args.markers,cases=[],bounds=[],
                  limits=['Normal saved state only; no concurrent edits/deletion/undo or maximum real-host project size proof.','Guard pages, INT_MAX counts and malformed arrays are isolated tests only.'])
    (out/'tool.py').write_bytes(Path(__file__).read_bytes())
    if args.markers:reads.RPC_READS|={'ui.open_project'}
    process=session=script=None;messages=[];restore=None;needs_restore=False
    try:
        before=snapshot();op=args.owned_report.resolve();owned=json.loads(op.read_text(encoding='utf-8'));restore=Path(owned['fixture']['copy'])
        must('ownership path',op.is_relative_to(ROOT/'captures'),True)
        must('ownership identity',[before,args.pid,owned['status'],owned['creation_flags']],[owned['after'],owned['new_pid'],'deployed_and_open_readback_passed','DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP'])
        must('fixture',restore.is_relative_to(ROOT/'captures') and sha(restore)==sha(source)==owned['fixture']['sha256'],True)
        process=Process(args.pid);must('DLLs',[sha(ROOT/'adapter/dwmapi.dll'),sha(process.path.with_name('dwmapi.dll'))],[owned['installed_after_sha256']]*2)
        report['ownership']={'path':str(op),'sha256':sha(op)};reads.FIXTURE=restore;audit.run(False);must('setup identity',report['before'],before)
        static=ROOT/'captures/revalidation-20261018/model-scalars-v1/static-v1'
        files={'tempo':static/'allTempos.json','meter':static/'allMeters.json','dynamicCast':static/'dynamicCast.json','project':ROOT/'captures/revalidation-20261018/navigation-v1/static-v2/trackCount.json'}
        if not args.baseline:files.update(tempoBuilder=static/'tempoBuilder.json',meterBuilder=static/'meterBuilder.json')
        image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes();evidence={};report['static']=[]
        must('fixed input',sha(ROOT/'captures/synthv-unpacked-fixed.exe'),'a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        for key,path in files.items():
            row=json.loads(path.read_text(encoding='utf-8'));lo,hi=int(row['va'],16)-0x140000000,int(row['end_va'],16)-0x140000000
            must(key+'.complete bytes',row['bytes_hex'],image[lo:hi].hex());evidence[key]={'va':row['va'],'end':row['end_va'],'hex':row['bytes_hex']};report['static'].append({'path':str(path),'sha256':sha(path)})
        layout=(ROOT/'sdk/backend/live/sv_layout.h').read_text(encoding='utf-8')
        fields={key:hex(int(re.search(r'^#define[ \t]+'+name+r'[ \t]+(0x[0-9a-fA-F]+)',layout,re.M)[1],16)) for key,name in {'sourceTD':'SV_TD_NESTED_OBJECT','projectTD':'SV_TD_PROJECT','axisTD':'SV_TD_TIMEAXIS'}.items()}
        js=JS
        for name,value in [('EVIDENCE',evidence),('FIELDS',fields),('GUI',window_threads(args.pid)),('ADAPTER',str(process.path.with_name('dwmapi.dll')))]:js=js.replace(name,json.dumps(value))
        (out/'probe.js').write_text(js,encoding='utf-8');session=frida.attach(args.pid);script=session.create_script(js);script.on('message',lambda m,d:messages.append(m));script.load();report['identity']=script.exports_sync.identity()

        def observe(body,method,handle,count=0):
            script.exports_sync.arm(body,count);official=audit.call(method,handle);rows=script.exports_sync.take()
            must(body+'.one event',len(rows),1);must(body+'.GUI',rows[0]['tid'] in report['identity']['gui'],True)
            return official,rows[0]

        def read_case(name,data):
            project=audit.obj('getProject');tracks,pr=observe('project','getNumTracks',project);must(name+'.tracks',tracks,len(data['tracks']))
            axis=audit.obj('getTimeAxis',project);case={'name':name,'time':data['time'],'reads':[]};report['cases'].append(case)
            for kind,method,expected in [('tempo','getAllTempoMarks',tempo_marks(data['time'])),('meter','getAllMeasureMarks',[meter_wire(m) for m in meter_marks(data['time'])])]:
                official,row=observe(kind,method,axis,len(expected));entry={'kind':kind,'official':official,'gui':row};case['reads'].append(entry);audit.save()
                must(name+kind+'.official count',len(official),len(expected))
                for i,(value,wanted) in enumerate(zip(official,expected)):
                    for key,v in wanted.items():
                        if key=='positionSeconds':must(name+kind+str(i)+key,abs(value[key]-v)<1e-8,True)
                        else:must(name+kind+str(i)+key,value[key],v)
                worker=script.exports_sync.normal(kind,row['raw'],len(expected));entry['worker']=worker;audit.save()
                c_expected=[{'blick':str(m['position']),'bpm':m['bpm']} for m in expected] if kind=='tempo' else [{'blick':str(m['positionBlick']),'measure':m['position'],'numerator':m['numerator'],'denominator':m['denominator']} for m in expected]
                for phase,calls in [('GUI',row['sdk']),('worker',worker)]:
                    must(name+kind+phase+'.count',calls[0]['value'],len(expected))
                    must(name+kind+phase+'.entries',[c['value'] for c in calls[1:]],c_expected)
                    for index,c in enumerate(calls):
                        must(name+kind+phase+str(index)+'.caller',c['tid'] in report['identity']['gui'],phase=='GUI')
                        if 'rc' in c:must(name+kind+phase+str(index)+'.success',[c['rc'],c['tail']],[0,True])
                        if phase=='worker':
                            must(name+kind+str(index)+'.RTTI',[e['target'] for e in c['events']],[] if args.baseline else [fields['axisTD']])
                            must(name+kind+str(index)+'.GUI casts',all(e['tid'] in report['identity']['gui'] and e['raw']==e['typed']==row['raw'] and e['source']==fields['sourceTD'] and e['delta']==e['flags']==0 for e in c['events']),True)
                requests=[({'kind':kind,'receiver':'0x0','count':True},0)]
                requests += [({'kind':kind,'receiver':row['raw'],'index':index},-3 if index<0 else -7) for index in (-1,len(expected),2147483647)]
                requests += [({'kind':kind,'receiver':'0x0','index':0},-3),({'kind':kind,'receiver':row['raw'],'index':0,'nullOut':True},-3)]
                if not args.baseline:requests += [({'kind':kind,'receiver':pr['raw'],'count':True},0),({'kind':kind,'receiver':pr['raw'],'index':0},-3)]
                for req,want in requests:
                    c=script.exports_sync.bound(req);c.update(case=name,expected=want);report['bounds'].append(c);audit.save()
                    must(name+str(req)+'.error',c['value'] if req.get('count') else c['rc'],want)
                    if not req.get('count'):must(name+str(req)+'.unchanged',c['unchanged'],True)
                    must(name+str(req)+'.GUI casts',all(e['tid'] in report['identity']['gui'] for e in c['events']),True)
            audit.free(axis);audit.free(project)

        data=json.loads(source.read_bytes().rstrip(b'\0'));read_case('sample',data)
        if args.markers:
            marker=fixtures(data)[0][1];must('only time changed',{k:v for k,v in marker.items() if k!='time'},{k:v for k,v in data.items() if k!='time'})
            path=out/'timing-markers.svp';path.write_bytes(json.dumps(marker,ensure_ascii=False,separators=(',',':')).encode('utf-8')+b'\0')
            report['marker_fixture']={'path':str(path),'sha256':sha(path)};needs_restore=True
            audit.request('ui.open_project',{'path':str(path)});info=audit.request('sv_get_project_info');must('marker path',str(Path(info['fileName']).resolve()),str(path))
            read_case('timing-markers',marker)
        must('messages',messages,[]);report['status']='timeaxis_baseline' if args.baseline else 'timeaxis_reads_passed'
    except Exception as exc:report.update(status='failed',failure=repr(exc));raise
    finally:
        for h in list(audit.handles):
            try:audit.free(h)
            except Exception as exc:report.update(status='cleanup_failed',cleanup_failure=repr(exc))
        if script:script.unload()
        if session:session.detach()
        if needs_restore:
            try:
                report['restore_result']=audit.request('ui.open_project',{'path':str(restore)});report['restored_info']=audit.request('sv_get_project_info')
                must('restored path',str(Path(report['restored_info']['fileName']).resolve()),str(restore.resolve()))
            except Exception as exc:report.update(status='restore_failed',restore_failure=repr(exc))
        if process:
            try:must('survival10s',list(process.state(10000)),[True,None])
            finally:process.close()
        report.update(after=snapshot(),source_after_sha256=sha(source),instrumentation_messages=messages)
        if report.get('before')!=report['after']:report['status']='identity_changed'
        if restore and (sha(source)!=owned['fixture']['sha256'] or sha(restore)!=sha(source)):report['status']='fixture_changed'
        audit.save();audit.log.close();print(json.dumps({'status':report['status'],'RPC':report['calls'],'checks':len(report['checks']),'cases':len(report['cases'])}),flush=True)
    return 0 if report['status'] in {'timeaxis_baseline','timeaxis_reads_passed'} else 1


if __name__=='__main__':raise SystemExit(main())
