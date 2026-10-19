"""Reject invalid project paths on an owned host; observe C/native load entry.

No model mutations or loads are requested. A missing .svp reaches SDK path
validation; invalid JSON params must not reach even that entry point. Existing
Project handles and loaded content must remain valid through all rejections.
"""
import argparse
import json
from pathlib import Path
import re
import sys
import frida
import revalidate_sample_reads as reads
from probe_model_text_reads import Audit
from revalidate_live_readonly import snapshot

ROOT,sha=reads.ROOT,reads.sha
sys.path.insert(0,str(ROOT/'sdk/tests'))
from test_bridge_live import Process

JS=r"""
const adapter=Process.enumerateModules().find(m=>m.path.toLowerCase()===ADAPTER.toLowerCase());
if(!adapter)throw Error('Wrong adapter');
const open=adapter.getExportByName('sv_open_project');
const native=ptr(OPEN_NATIVE),expected=HEX;
const actual=Array.from(new Uint8Array(native.readByteArray(expected.length/2))).map(b=>b.toString(16).padStart(2,'0')).join('');
if(actual!==expected)throw Error('Native load bytes differ');
let events=[];
Interceptor.attach(open,{onEnter(args){events.push({kind:'SDK',path:args[0].readUtf8String(),tid:Process.getCurrentThreadId()});}});
Interceptor.attach(native,{onEnter(){events.push({kind:'host',tid:Process.getCurrentThreadId()});}});
rpc.exports={take(){const result=events;events=[];return result;}};
"""

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--pid',type=int,required=True);p.add_argument('--owned-report',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    args=p.parse_args();out=args.out.resolve()
    if out.exists() or not out.is_relative_to(ROOT/'captures'):raise SystemExit('Use NEW captures output')
    out.mkdir(parents=True);audit=Audit(out);report,must=audit.report,audit.must
    report.update(tool_sha256=sha(Path(__file__)),python=sys.version,frida=frida.__version__,cases=[])
    (out/'tool.py').write_bytes(Path(__file__).read_bytes());(out/'revalidate_sample_reads.py').write_bytes(Path(reads.__file__).read_bytes())
    reads.RPC_READS|={'ui.open_project'};process=session=script=None;messages=[]
    try:
        before=snapshot();op=args.owned_report.resolve();owned=json.loads(op.read_text(encoding='utf-8'))
        must('ownership',[before,args.pid,owned['status'],owned['creation_flags']],[owned['after'],owned['new_pid'],'deployed_and_open_readback_passed','DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP'])
        source=ROOT/'Synthesizer V Studio 2 Pro - Sample Project.svp';copy=Path(owned['fixture']['copy']);must('fixture',sha(copy),sha(source))
        process=Process(args.pid);must('DLLs',[sha(ROOT/'adapter/dwmapi.dll'),sha(process.path.with_name('dwmapi.dll'))],[owned['installed_after_sha256']]*2)
        report['ownership']={'path':str(op),'sha256':sha(op)};reads.FIXTURE=copy;audit.run(False)
        header=(ROOT/'sdk/backend/live/sv_layout.h').read_text(encoding='utf-8');va=int(re.search(r'^#define\s+SV_VA_HOST_OPEN_PROJECT_PATH\s+(0x[0-9a-fA-F]+)',header,re.M)[1],16)
        image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes();expected=image[va-0x140000000:va-0x140000000+32].hex()
        js=JS.replace('ADAPTER',json.dumps(str(process.path.with_name('dwmapi.dll')))).replace('OPEN_NATIVE',json.dumps(hex(va))).replace('HEX',json.dumps(expected))
        (out/'probe.js').write_text(js,encoding='utf-8');session=frida.attach(args.pid);script=session.create_script(js);script.on('message',lambda m,d:messages.append(m));script.load()
        project=audit.obj('getProject');before_name=audit.call('getFileName',project);report['loaded_before']=before_name
        invalid=[{},[],{'path':None},{'path':True},{'path':123},{'path':{}},{'path':[]},{'path':''},{'path':'x'*512},{'path':'工'*171},{'path':str(copy)+'\0other'},{'nested':{'path':str(copy)}}]
        for params in invalid+[{'path':str(out/'missing.svp')}]:
            missing=params=={'path':str(out/'missing.svp')}
            must('no stale hook events',script.exports_sync.take(),[])
            try:
                result=audit.request('ui.open_project',params);raise RuntimeError('Unexpected success '+repr(result))
            except reads.RpcError as exc:
                row={'params':params,'error':exc.frame['error'],'events':script.exports_sync.take()};report['cases'].append(row);audit.save()
                must('error '+str(len(report['cases'])),row['error']['code'],-32000 if missing else -32602)
                must('host never called',any(e['kind']=='host' for e in row['events']),False)
                must('SDK call count',len([e for e in row['events'] if e['kind']=='SDK']),1 if missing else 0)
        report['loaded_after']=audit.call('getFileName',project);must('existing handle survives',report['loaded_after'],before_name);audit.free(project)
        must('messages',messages,[]);report['status']='project_open_rejections_passed'
    except Exception as exc:report.update(status='failed',failure=repr(exc));raise
    finally:
        for h in list(audit.handles):
            try:audit.free(h)
            except Exception as exc:report.update(status='cleanup_failed',cleanup_failure=repr(exc))
        if script:script.unload()
        if session:session.detach()
        if process:
            try:must('survival10s',list(process.state(10000)),[True,None])
            finally:process.close()
        report.update(after=snapshot(),instrumentation_messages=messages)
        if report.get('before')!=report['after']:report['status']='identity_changed'
        audit.save();audit.log.close();print(json.dumps(dict(status=report['status'],RPC=report['calls'],checks=len(report['checks']),cases=len(report['cases']))))
    return 0 if report['status']=='project_open_rejections_passed' else 1

if __name__=='__main__':raise SystemExit(main())
