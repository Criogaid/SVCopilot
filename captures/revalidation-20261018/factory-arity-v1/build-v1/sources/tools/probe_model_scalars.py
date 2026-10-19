"""Read-only seven actual SDK scalar exports vs official getters and sample.

No host NativeFunction, setters, reload or lifecycle actions. Only known live
objects held by bridge wrappers are passed to SDK exports. --baseline records
the old boundary; default additionally requires GUI RTTI and wrong-type rejection.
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
from revalidate_live_readonly import snapshot

ROOT, sha = reads.ROOT, reads.sha
sys.path.insert(0, str(ROOT / "sdk/tests"))
from test_bridge_live import Process

DEFS = {
    "refTime": ("sv_group_ref_get_time_offset", "int64", "getTimeOffset", "ref"),
    "refPitch": ("sv_group_ref_get_pitch_offset", "double", "getPitchOffset", "ref"),
    "mixerGain": ("sv_mixer_get_gain_db", "double", "getGainDecibel", "mixer"),
    "mixerPan": ("sv_mixer_get_pan", "double", "getPan", "mixer"),
    "mixerMute": ("sv_track_is_muted", "bool", "isMuted", "mixer"),
    "mixerSolo": ("sv_track_is_solo", "bool", "isSolo", "mixer"),
    "trackBounced": ("sv_track_is_bounced", "bool", "isBounced", "track"),
}
JS = r"""
const evidence=EVIDENCE, fields=FIELDS, gui=GUI, defs=DEFS;
const adapter=Process.enumerateModules().find(m=>m.path.toLowerCase()===ADAPTER.toLowerCase());
const host=Process.enumerateModules().find(m=>m.name.toLowerCase()==='synthv-studio.exe');
if(!adapter||!host||host.base.toString()!=='0x140000000')throw Error('Wrong modules');
for(const e of Object.values(evidence)){
 const hex=Array.from(new Uint8Array(ptr(e.va).readByteArray(e.hex.length/2))).map(v=>v.toString(16).padStart(2,'0')).join('');
 if(hex!==e.hex)throw Error('Loaded bytes differ '+e.va);
}
const sdk=Object.fromEntries(Object.entries(defs).map(([k,v])=>[k,new NativeFunction(adapter.getExportByName(v[0]),v[1],['pointer'],{exceptions:'propagate',scheduling:'cooperative'})]));
let armed=null,raw=null,phase=null,rows=[],events=[],dropped=0;
function inside(p,e){return p.compare(ptr(e.va))>=0&&p.compare(ptr(e.end))<0;}
function invoke(key,receiver){const value=sdk[key](ptr(receiver));return defs[key][1]==='int64'?value.toString():defs[key][1]==='bool'?Boolean(value):value;}
Interceptor.attach(ptr(evidence.dynamicCast.va),{
 onEnter(args){this.capture=armed&&inside(this.returnAddress,evidence[armed.key])&&args[2].equals(ptr(fields.sourceTD))&&args[3].equals(ptr(fields[defs[armed.key][3]+'TD']));this.event=null;
 if(phase&&this.returnAddress.compare(adapter.base)>=0&&this.returnAddress.compare(adapter.base.add(adapter.size))<0){
  this.event={phase,tid:Process.getCurrentThreadId(),raw:args[0].toString(),target:args[3].toString(),source:args[2].toString(),delta:args[1].toInt32(),flags:args[4].toInt32()};
  if(events.length<128)events.push(this.event);else dropped++;
 }},
 onLeave(result){if(this.capture&&!result.isNull())raw=result.toString();if(this.event)this.event.typed=result.toString();}
});
for(const key of Object.keys(defs))Interceptor.attach(ptr(evidence[key].va),{
 onEnter(){this.active=armed&&armed.key===key;},
 onLeave(){if(!this.active)return;if(!raw)throw Error('No typed receiver');const receiver=armed.receiver||raw;
  phase='gui';try{rows.push({key,raw,receiver,tid:Process.getCurrentThreadId(),C:invoke(key,receiver)});}finally{phase=null;}}
});
rpc.exports={identity(){return {gui,host:host.path,adapter:adapter.path};},arm(key,receiver){armed={key,receiver};raw=null;events=[];rows=[];dropped=0;},
 take(){armed=null;return {rows,events,dropped};},worker(key,receiver){events=[];dropped=0;phase='worker';try{return {key,receiver,tid:Process.getCurrentThreadId(),C:invoke(key,receiver),events,dropped};}finally{phase=null;}}};
"""


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--pid',type=int,required=True);p.add_argument('--owned-report',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True);p.add_argument('--baseline',action='store_true')
    args=p.parse_args();out=args.out.resolve()
    if out.exists() or not out.is_relative_to(ROOT/'captures'):raise SystemExit('Use NEW output below captures')
    out.mkdir(parents=True);audit=Audit(out);report,must=audit.report,audit.must
    source=ROOT/'Synthesizer V Studio 2 Pro - Sample Project.svp'
    report.update(tool_sha256=sha(Path(__file__)),baseline=args.baseline,python=sys.version,frida=frida.__version__,reads=[],bounds=[],captures=[],
                  limits=['Normal loaded sample; nonzero limits remain historical scalar-boundary-v1 evidence.',
                          'Bounced is not serialized in this sample: official/C consistency only, no independent file oracle.',
                          'No deletion/concurrent lifetime, transient editing, setter/undo/audio proof.'])
    (out/'tool.py').write_bytes(Path(__file__).read_bytes())
    process=session=script=None;messages=[]
    reads.GETTERS|={'isBounced'}
    try:
        before=snapshot();owned_path=args.owned_report.resolve();must('ownership path',owned_path.is_relative_to(ROOT/'captures'),True)
        owned=json.loads(owned_path.read_text(encoding='utf-8'));copy=Path(owned['fixture']['copy'])
        must('owned identity',[before,args.pid,owned['status'],owned['creation_flags']],
             [owned['after'],owned['new_pid'],'deployed_and_open_readback_passed','DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP'])
        must('fixture',copy.is_relative_to(ROOT/'captures') and sha(copy)==sha(source)==owned['fixture']['sha256'],True)
        process=Process(args.pid);must('DLLs',[sha(ROOT/'adapter/dwmapi.dll'),sha(process.path.with_name('dwmapi.dll'))],[owned['installed_after_sha256']]*2)
        report['ownership']={'path':str(owned_path),'sha256':sha(owned_path)}
        reads.FIXTURE=copy;audit.run(False);must('setup identity',report['before'],before)
        static=ROOT/'captures/revalidation-20261018/model-scalars-v1/static-v1'
        image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes();evidence={}
        for key in [*DEFS,'dynamicCast']:
            row=json.loads((static/(key+'.json')).read_text(encoding='utf-8'))
            lo,hi=int(row['va'],16)-0x140000000,int(row['end_va'],16)-0x140000000
            must(key+'.complete bytes',row['bytes_hex'],image[lo:hi].hex())
            evidence[key]={'va':row['va'],'end':row['end_va'],'hex':row['bytes_hex']}
        layout=(ROOT/'sdk/backend/live/sv_layout.h').read_text(encoding='utf-8')
        fields={k+'TD':hex(int(re.search(r'^#define[ \t]+SV_TD_'+v+r'[ \t]+(0x[0-9a-fA-F]+)',layout,re.M)[1],16))
                for k,v in {'source':'NESTED_OBJECT','track':'TRACK','ref':'GROUP_REF','mixer':'MIXER'}.items()}
        js=JS
        for name,value in [('EVIDENCE',evidence),('FIELDS',fields),('GUI',window_threads(args.pid)),('DEFS',DEFS),('ADAPTER',str(process.path.with_name('dwmapi.dll')))]:js=js.replace(name,json.dumps(value))
        (out/'probe.js').write_text(js,encoding='utf-8');session=frida.attach(args.pid)
        script=session.create_script(js);script.on('message',lambda m,d:messages.append(m));script.load();report['identity']=script.exports_sync.identity()
        fixture=json.loads(copy.read_bytes().rstrip(b'\0'))

        def read(key,handle,label,expected=None,receiver=None,file_oracle=True):
            script.exports_sync.arm(key,receiver);official=audit.call(DEFS[key][2],handle);capture=script.exports_sync.take()
            entry={'label':label,'key':key,'official':official,'expected':expected,'file_oracle':file_oracle,'capture':capture};report['reads'].append(entry);audit.save()
            must(label+'.one event',len(capture['rows']),1);row=capture['rows'][0]
            if file_oracle:must(label+'.file',official,expected)
            worker=script.exports_sync.worker(key,row['receiver']);entry['worker']=worker;audit.save()
            want=str(official) if key=='refTime' else official
            must(label+'.GUI C',row['C'],want);must(label+'.worker C',worker['C'],want)
            must(label+'.GUI caller',row['tid'] in report['identity']['gui'],True);must(label+'.worker caller',worker['tid'] not in report['identity']['gui'],True)
            targets=[fields['trackTD'],fields['mixerTD']] if key in ('mixerMute','mixerSolo') else [fields[DEFS[key][3]+'TD']]
            if args.baseline and key not in ('mixerMute','mixerSolo'):targets=[]
            # Frida suppresses nested hooks in the same-thread NativeFunction
            # callback. Worker dispatch changes thread and supplies cast evidence.
            for phase,observed in [('worker',worker)]:
                must(label+'.'+phase+'.targets',[e['target'] for e in observed['events']],targets)
                must(label+'.'+phase+'.GUI casts',all(e['tid'] in report['identity']['gui'] and e['source']==fields['sourceTD'] and e['delta']==e['flags']==0 for e in observed['events']),True)
                must(label+'.'+phase+'.drops',observed['dropped'],0)
            return row['raw']

        project=audit.obj('getProject');first={}
        for ti,track in enumerate(fixture['tracks']):
            th=audit.obj('getTrack',project,[ti+1]);tr=read('trackBounced',th,f'tracks[{ti}].bounced',file_oracle=False)
            mh=audit.obj('getMixer',th)
            mr=read('mixerGain',mh,f'tracks[{ti}].gain',track['mixer'].get('gainDecibel',0))
            read('mixerPan',mh,f'tracks[{ti}].pan',track['mixer'].get('pan',0))
            read('mixerMute',mh,f'tracks[{ti}].mute',track['mixer'].get('mute',False),tr)
            read('mixerSolo',mh,f'tracks[{ti}].solo',track['mixer'].get('solo',False),tr)
            for ri,ref in enumerate([track['mainRef'],*track['groups']]):
                rh=audit.obj('getGroupReference',th,[ri+1])
                rr=read('refTime',rh,f'tracks[{ti}].refs[{ri}].time',ref.get('blickOffset',0))
                read('refPitch',rh,f'tracks[{ti}].refs[{ri}].pitch',ref.get('pitchOffset',0))
                if ti==ri==0:first={'track':tr,'mixer':mr,'ref':rr}
                audit.free(rh)
            if not args.baseline and ti==0:
                for key in DEFS:
                    wrong=first['mixer'] if DEFS[key][3]=='track' or key in ('mixerMute','mixerSolo') else first['track']
                    for reason,pointer in [('NULL','0x0'),('wrong type',wrong)]:
                        row=script.exports_sync.worker(key,pointer);row['reason']=reason;report['bounds'].append(row);audit.save()
                        must(key+reason+'.zero',row['C'],'0' if key=='refTime' else False if DEFS[key][1]=='bool' else 0)
                        must(key+reason+'.GUI',all(e['tid'] in report['identity']['gui'] for e in row['events']),True)
            audit.free(mh);audit.free(th)
        audit.free(project);must('messages',messages,[]);report['status']='scalar_baseline' if args.baseline else 'scalar_reads_passed'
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
        report.update(after=snapshot(),source_after_sha256=sha(source),instrumentation_messages=messages)
        if report.get('before')!=report['after']:report['status']='identity_changed'
        if 'fixture' in report and (sha(source)!=report['fixture']['sha256'] or sha(Path(report['fixture']['path']))!=sha(source)):report['status']='fixture_changed'
        audit.save();audit.log.close();print(json.dumps({'status':report['status'],'calls':report['calls'],'checks':len(report['checks']),'reads':len(report['reads'])}),flush=True)
    return 0 if report['status'] in {'scalar_baseline','scalar_reads_passed'} else 1


if __name__=='__main__':raise SystemExit(main())
