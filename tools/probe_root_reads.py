"""Seven actual C root/editor/project reads on an owned warm-session host.

Default captures the inherited baseline. --fixed requires GUI/type boundaries
and adds NULL/known-wrong-type rejection. --retention loads a Unicode exact
copy and restores the owned original; --literal-utf8 isolates wire escaping.
Frida observes host functions and calls SDK exports only. Saved-file duration
oracle follows independently reviewed clip/last-note/audio+tempo semantics.
"""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import re
import sys
import frida
import revalidate_sample_reads as reads
from probe_scalar_boundaries import BLICK
from probe_model_text_reads import Audit
from probe_var_lifetimes import window_threads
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
const defs={projectRoot:['sv_get_current_project','pointer',false],editorRoot:['sv_get_main_editor','pointer',false],playbackRoot:['sv_get_playback_control','pointer',false],currentTrack:['sv_editor_get_current_track','pointer',true],currentGroup:['sv_editor_get_current_group','pointer',true],fileName:['sv_project_get_file_name','pointer',true],duration:['sv_project_get_duration','int64',true]};
const api=Object.fromEntries(Object.entries(defs).map(([k,[name,ret,arg]])=>[k,new NativeFunction(adapter.getExportByName(name),ret,arg?['pointer']:[],{exceptions:'propagate',scheduling:'cooperative'})]));
let armed=null,raw=null,window=null,phase=null,events=[],rows=[],dropped=0;
function inside(p,e){return p.compare(ptr(e.va))>=0&&p.compare(ptr(e.end))<0;}
function emit(e){if(events.length<128)events.push(e);else dropped++;}
function call(key,receiver){const ret=defs[key][2]?api[key](ptr(receiver)):api[key]();return key==='fileName'?{pointer:ret.toString(),text:ret.readUtf8String()}:ret.toString();}
Interceptor.attach(ptr(evidence.dynamicCast.va),{
 onEnter(args){this.capture=armed&&inside(this.returnAddress,evidence[armed])&&args[2].equals(ptr(fields.sourceTD))&&args[3].equals(ptr(armed==='currentTrack'||armed==='currentGroup'?fields.editorTD:fields.projectTD));this.event=null;
 if(phase&&inside(this.returnAddress,{va:adapter.base.toString(),end:adapter.base.add(adapter.size).toString()})){
  this.event={kind:'cast',tid:Process.getCurrentThreadId(),raw:args[0].toString(),target:args[3].toString(),source:args[2].toString(),delta:args[1].toInt32(),flags:args[4].toInt32()};emit(this.event);
 }},onLeave(result){if(this.capture&&!result.isNull())raw=result.toString();if(this.event)this.event.typed=result.toString();}
});
Interceptor.attach(ptr(evidence.activeWindow.va),{
 onEnter(){this.official=armed==='editorRoot'&&!phase;this.event=phase?{kind:'activeWindow',tid:Process.getCurrentThreadId()}:null;},
 onLeave(result){if(this.official)window=result.toString();if(this.event){this.event.value=result.toString();emit(this.event);}}
});
Interceptor.attach(ptr(evidence.durationCore.va),{
 onEnter(args){this.event=phase?{kind:'duration',tid:Process.getCurrentThreadId(),receiver:args[0].toString()}:null;},
 onLeave(result){if(this.event){this.event.value=result.toString();emit(this.event);}}
});
if(evidence.referenceEnd)Interceptor.attach(ptr(evidence.referenceEnd.va),{
 onEnter(args){this.event=phase&&inside(this.returnAddress,evidence.durationCore)?{kind:'referenceEnd',tid:Process.getCurrentThreadId(),raw:args[0].sub(0x38).toString()}:null;},
 onLeave(result){if(this.event){this.event.value=new Int64(result.toString()).toString();emit(this.event);}}
});
for(const key of Object.keys(defs))Interceptor.attach(ptr(evidence[key].va),{
 onEnter(args){this.active=armed===key;if(!this.active)return;
  if(key.endsWith('Root')){const env=args[0].add(8).readPointer(),doc=env.add(8).readPointer();this.doc=doc.toString();
   if(key==='projectRoot')raw=doc.add(fields.docProject).readPointer().toString();
   else if(key==='playbackRoot')raw=doc.add(fields.docPlayback).toString();}
 },
 onLeave(){if(!this.active)return;
  if(key==='editorRoot'){if(!window)throw Error('No official window');raw=ptr(window).add(fields.windowEditor).readPointer().toString();}
  if(!raw)throw Error('No typed receiver');const row={key,raw,tid:Process.getCurrentThreadId(),document:this.doc};
  if(key==='currentTrack'||key==='currentGroup')row.child=ptr(raw).add(fields[key]).readPointer().toString();
  if(key==='fileName')row.nativeText=ptr(raw).add(fields.fileName).readPointer().toString();
  if(key==='duration'){
   const project=ptr(raw),count=project.add(fields.trackCount).readS32();if(count<0||count>64)throw Error('Uncertain track count');
   const array=project.add(fields.tracks).readPointer();row.referenceEndSlots=[];
   for(let i=0;i<count;i++){const track=array.add(i*8).readPointer(),extras=track.add(fields.refCount).readS32();if(extras<0||extras>128)throw Error('Uncertain refs');
    const refs=track.add(fields.refs).readPointer();for(let j=0;j<=extras;j++){const ref=j===0?track.add(fields.mainRef):refs.add((j-1)*8).readPointer(),secondary=ref.add(0x38),vt=secondary.readPointer();row.referenceEndSlots.push({track:i,ref:j,raw:ref.toString(),secondary:secondary.toString(),vtable:vt.toString(),end:vt.add(3*8).readPointer().toString()});}}
  }
  phase='gui';try{row.C=call(key,raw);}finally{phase=null;}rows.push(row);
 }
});
rpc.exports={identity(){return {host:host.path,adapter:adapter.path,gui};},arm(key){armed=key;raw=null;window=null;rows=[];events=[];dropped=0;},
 take(){armed=null;return {rows,events,dropped};},worker(key,receiver){events=[];dropped=0;phase='worker';try{return {key,receiver,tid:Process.getCurrentThreadId(),C:call(key,receiver),events,dropped};}finally{phase=null;}},retained(pointer){return ptr(pointer).readUtf8String();}};
"""


def file_reference_ends(fixture):
    """Saved-state extent oracle from reviewed Ref helpers, without SDK data."""
    library={g['uuid']:g for g in fixture['library']};time=fixture['time']
    segments=[];seconds=Fraction(str(time.get('startTimeSeconds',0)));previous=None
    for mark in time['tempo']:
        if previous:seconds+=Fraction((mark['position']-previous['position'])*60,BLICK)/Fraction(str(previous['bpm']))
        segments.append((mark['position'],seconds,Fraction(str(mark['bpm']))));previous=mark
    def sec(blick):
        position,start,bpm=next((m for m in reversed(segments) if m[0]<=blick),segments[0])
        return start+Fraction((blick-position)*60,BLICK)/bpm
    def blick(seconds):
        position,start,bpm=next((m for m in reversed(segments) if m[1]<=seconds),segments[0])
        return int(position+(seconds-start)*bpm*BLICK/60)
    rows=[]
    for ti,track in enumerate(fixture['tracks']):
        for ri,ref in enumerate([track['mainRef'],*track['groups']]):
            group=track['mainGroup'] if ri==0 else library[ref['groupID']]
            if [n['onset'] for n in group['notes']]!=sorted(n['onset'] for n in group['notes']):raise ValueError('Unreviewed unsorted notes')
            if ref.get('blickAbsoluteEnd',-1)>=0:end,kind=ref['blickAbsoluteEnd'],'explicit clip end'
            elif ref.get('isInstrumental',False):
                audio_seconds=Fraction(str(ref.get('audio',{}).get('duration',0)))
                start_seconds=sec(ref.get('blickOffset',0))
                end,kind=max(0,blick(start_seconds+audio_seconds)),'audio metadata via tempo'
            else:
                last=group['notes'][-1] if group['notes'] else None
                end=max(0,ref.get('blickOffset',0)+(last['onset']+last['duration'] if last else 0));kind='last sorted note plus offset'
            rows.append(dict(track=ti,ref=ri,end=end,source=kind))
    return rows


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--pid',type=int,required=True);p.add_argument('--owned-report',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--fixed',action='store_true');p.add_argument('--retention',action='store_true')
    p.add_argument('--literal-utf8',action='store_true',help='Send literal UTF-8 JSON, isolating legacy Unicode-escape decoding')
    args=p.parse_args();out=args.out.resolve()
    if args.retention and not args.fixed:p.error('--retention requires --fixed')
    if out.exists() or not out.is_relative_to(ROOT/'captures'):raise SystemExit('Use NEW captures output')
    out.mkdir(parents=True);audit=Audit(out);report,must=audit.report,audit.must
    audit.ensure_ascii=not args.literal_utf8
    report['wire_ensure_ascii']=audit.ensure_ascii
    (out/'revalidate_sample_reads.py').write_bytes(Path(reads.__file__).read_bytes())
    source=ROOT/'Synthesizer V Studio 2 Pro - Sample Project.svp'
    report.update(tool_sha256=sha(Path(__file__)),python=sys.version,frida=frida.__version__,fixed=args.fixed,retention=args.retention,reads=[],bounds=[],limits=['Warm active session, normal saved state only; no cold init, stale/deleted model or concurrent edit proof.','Roots/current selections lack a serialized selection oracle; equality is consistency.','Duration oracle uses saved clip/audio metadata and last sorted note, with one-blick audio conversion tolerance.'])
    (out/'tool.py').write_bytes(Path(__file__).read_bytes());process=session=script=None;messages=[];needs_restore=False;copy=None
    reads.GETTERS|={'getMainEditor','getPlayback','getCurrentTrack','getCurrentGroup','PlaybackControl.getStatus'}
    if args.retention:reads.RPC_READS|={'ui.open_project'}
    try:
        before=snapshot();op=args.owned_report.resolve();must('ownership path',op.is_relative_to(ROOT/'captures'),True);owned=json.loads(op.read_text(encoding='utf-8'));copy=Path(owned['fixture']['copy'])
        must('owned identity',[before,args.pid,owned['status'],owned['creation_flags']],[owned['after'],owned['new_pid'],'deployed_and_open_readback_passed','DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP'])
        must('fixture',copy.is_relative_to(ROOT/'captures') and sha(copy)==sha(source)==owned['fixture']['sha256'],True)
        process=Process(args.pid);must('DLLs',[sha(ROOT/'adapter/dwmapi.dll'),sha(process.path.with_name('dwmapi.dll'))],[owned['installed_after_sha256']]*2)
        report['ownership']={'path':str(op),'sha256':sha(op)};reads.FIXTURE=copy;audit.run(False);must('warm session',audit.request('session.status')['active'],True)
        static=ROOT/'captures/revalidation-20261018/root-reads-v1/static-v1';image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes();evidence={}
        for key in ('projectRoot','editorRoot','playbackRoot','currentTrack','currentGroup','fileName','duration','activeWindow','durationCore','dynamicCast'):
            row=json.loads((static/(key+'.json')).read_text(encoding='utf-8'));lo,hi=int(row['va'],16)-0x140000000,int(row['end_va'],16)-0x140000000
            must(key+'.bytes',row['bytes_hex'],image[lo:hi].hex());evidence[key]={'va':row['va'],'end':row['end_va'],'hex':row['bytes_hex']}
        if args.fixed:
            path=static.parent/'reference-end-static-v1/referenceEnd.json';row=json.loads(path.read_text(encoding='utf-8'));lo,hi=int(row['va'],16)-0x140000000,int(row['end_va'],16)-0x140000000
            must('referenceEnd.bytes',row['bytes_hex'],image[lo:hi].hex());evidence['referenceEnd']={'va':row['va'],'end':row['end_va'],'hex':row['bytes_hex']}
        header=(ROOT/'sdk/backend/live/sv_layout.h').read_text(encoding='utf-8');fields={'editorTD':'0x1418c8da8'}
        names={'sourceTD':'SV_TD_NESTED_OBJECT','projectTD':'SV_TD_PROJECT','docProject':'SV_DOC_FIELD_PROJECT','docPlayback':'SV_DOC_FIELD_PLAYBACK','windowEditor':'SV_WIN_FIELD_MAIN_EDITOR','currentTrack':'SV_EDITOR_FIELD_CURRENT_TRACK','currentGroup':'SV_EDITOR_FIELD_CURRENT_GROUP','trackCount':'SV_PROJECT_FIELD_TRACK_COUNT','tracks':'SV_PROJECT_FIELD_TRACK_ARRAY','refCount':'SV_TRACK_FIELD_REF_COUNT','refs':'SV_TRACK_FIELD_REF_ARRAY','mainRef':'SV_TRACK_FIELD_MAIN_REF','fileName':'SV_PROJECT_FIELD_FILE_NAME'}
        for key,name in names.items():fields[key]=int(re.search(r'^#define[ \t]+'+name+r'[ \t]+(0x[0-9a-fA-F]+)',header,re.M)[1],16)
        for key in ('sourceTD','projectTD'):fields[key]=hex(fields[key])
        js=JS
        for key,value in [('EVIDENCE',evidence),('FIELDS',fields),('GUI',window_threads(args.pid)),('ADAPTER',str(process.path.with_name('dwmapi.dll')))]:js=js.replace(key,json.dumps(value))
        (out/'probe.js').write_text(js,encoding='utf-8');session=frida.attach(args.pid);script=session.create_script(js);script.on('message',lambda m,d:messages.append(m));script.load();report['identity']=script.exports_sync.identity()
        def observe(key,method,handle=None,object_result=False,expected_file=None):
            script.exports_sync.arm(key);official=audit.obj(method,handle) if object_result else audit.call(method,handle);capture=script.exports_sync.take()
            row={'key':key,'official':official,'capture':capture};report['reads'].append(row);audit.save();must(key+'.one event',len(capture['rows']),1)
            event=capture['rows'][0];worker=script.exports_sync.worker(key,event['raw']);row['worker']=worker;audit.save()
            must(key+'.GUI',event['tid'] in report['identity']['gui'],True);must(key+'.worker',worker['tid'] not in report['identity']['gui'],True)
            if key.endswith('Root'):want=event['raw'];must(key+'.GUI C',event['C'],want);must(key+'.worker C',worker['C'],want)
            elif key in ('currentTrack','currentGroup'):must(key+'.C child',[event['C'],worker['C']],[event['child']]*2)
            elif key=='fileName':must(key+'.file',str(Path(official).resolve()),str((expected_file or copy).resolve()));must(key+'.C path',[event['C']['text'],worker['C']['text']],[official]*2)
            else:must(key+'.C value',[int(event['C']),int(worker['C'])],[official]*2)
            if args.fixed:
                targets={'projectRoot':[fields['projectTD']],'editorRoot':[fields['editorTD']],'playbackRoot':['0x1418ae9e0'],'currentTrack':[fields['editorTD'],'0x1418af0d8'],'currentGroup':[fields['editorTD'],'0x1418ae180'],'fileName':[fields['projectTD']],'duration':[fields['projectTD']]}
                casts=[e for e in worker['events'] if e['kind']=='cast'];must(key+'.worker casts',[e['target'] for e in casts],targets[key])
                must(key+'.all worker native on GUI',all(e['tid'] in report['identity']['gui'] for e in worker['events']),True)
                must(key+'.cast ABI',all(e['source']==fields['sourceTD'] and e['delta']==e['flags']==0 for e in casts),True)
                if key=='fileName':must(key+'.SDK owns text',event['C']['pointer']!=event['nativeText'] and worker['C']['pointer']!=event['nativeText'],True)
            return official,event['raw']
        project,pr=observe('projectRoot','getProject',object_result=True);observe('fileName','getFileName',project);duration,_=observe('duration','getDuration',project)
        editor,er=observe('editorRoot','getMainEditor',object_result=True)
        track,_=observe('currentTrack','getCurrentTrack',editor,True);group,_=observe('currentGroup','getCurrentGroup',editor,True)
        playback,pb=observe('playbackRoot','getPlayback',object_result=True)
        report['leaf_readbacks']={'track_name':audit.call('getName',track),'target':None,'status':audit.call('PlaybackControl.getStatus',playback)}
        target=audit.obj('getTarget',group);report['leaf_readbacks']['target']=audit.call('getUUID',target)
        fixture=json.loads(copy.read_bytes().rstrip(b'\0'));library={g['uuid']:g for g in fixture['library']};naive=clipped=0
        for t in fixture['tracks']:
            for i,ref in enumerate([t['mainRef'],*t['groups']]):
                g=t['mainGroup'] if i==0 else library[ref['groupID']];end=max((n['onset']+n['duration'] for n in g['notes']),default=0)+ref.get('blickOffset',0)
                naive=max(naive,end);clipped=max(clipped,ref['blickAbsoluteEnd'] if ref.get('blickAbsoluteEnd',-1)>=0 else end)
        report['duration_candidates']={'official':duration,'note_extent_with_offset':naive,'explicit_clip_end_else_note_extent':clipped}
        report['file_reference_ends']=file_reference_ends(fixture);expected_duration=max([0,*[r['end'] for r in report['file_reference_ends']]])
        must('independent file duration within1blick',abs(duration-expected_duration)<=1,True)
        if args.fixed:
            duration_row=next(r for r in report['reads'] if r['key']=='duration');slots=duration_row['capture']['rows'][0]['referenceEndSlots'];ends=[e for e in duration_row['worker']['events'] if e['kind']=='referenceEnd']
            must('all reference ends observed',len(ends),len(report['file_reference_ends']))
            for slot,event,expected in zip(slots,ends,report['file_reference_ends']):
                must('reference order '+str(expected),[slot['track'],slot['ref'],event['raw']],[expected['track'],expected['ref'],slot['raw']])
                must('reference file end '+str(expected),abs(int(event['value'])-expected['end'])<=(1 if expected['source']=='audio metadata via tempo' else 0),True)
        if args.fixed:
            tr=next(r['capture']['rows'][0]['child'] for r in report['reads'] if r['key']=='currentTrack')
            for key in ('fileName','duration','currentTrack','currentGroup'):
                for receiver in ('0x0',tr if key in ('fileName','duration') else pr):
                    row=script.exports_sync.worker(key,receiver);report['bounds'].append(row);audit.save()
                    must(key+receiver+'.neutral',row['C']['text'] if key=='fileName' else row['C'],'' if key=='fileName' else '0' if key=='duration' else '0x0')
                    must(key+receiver+'.GUI',all(e['tid'] in report['identity']['gui'] for e in row['events']),True)
        for h in (target,playback,group,track,editor,project):audit.free(h)
        if args.retention:
            file_row=next(r for r in report['reads'] if r['key']=='fileName');old=file_row['worker']['C']
            import shutil
            unicode_copy=out/'工程 🎵 copy.svp';shutil.copyfile(source,unicode_copy)
            report['unicode_fixture']={'path':str(unicode_copy),'sha256':sha(unicode_copy)};must('Unicode copy exact',sha(unicode_copy),sha(source))
            needs_restore=True;audit.request('ui.open_project',{'path':str(unicode_copy)})
            report['retained_original']=script.exports_sync.retained(old['pointer']);must('worker original text survived reload',report['retained_original'],old['text'])
            new_project,_=observe('projectRoot','getProject',object_result=True);observe('fileName','getFileName',new_project,expected_file=unicode_copy);observe('duration','getDuration',new_project)
            audit.free(new_project)
        must('messages',messages,[]);report['status']='root_reads_passed' if args.fixed else 'root_baseline_passed'
    except Exception as exc:report.update(status='failed',failure=repr(exc));raise
    finally:
        for h in list(audit.handles):
            try:audit.free(h)
            except Exception as exc:report.update(status='cleanup_failed',cleanup_failure=repr(exc))
        if needs_restore:
            try:
                report['restore_result']=audit.request('ui.open_project',{'path':str(copy)});report['restored_info']=audit.request('sv_get_project_info')
                must('restored path',str(Path(report['restored_info']['fileName']).resolve()),str(copy.resolve()))
                last_file=next(r for r in reversed(report['reads']) if r['key']=='fileName')['worker']['C'];report['retained_unicode']=script.exports_sync.retained(last_file['pointer'])
                must('worker Unicode text survived restore',report['retained_unicode'],last_file['text'])
            except Exception as exc:report.update(status='restore_failed',restore_failure=repr(exc))
        if script:script.unload()
        if session:session.detach()
        if process:
            try:must('survival10s',list(process.state(10000)),[True,None])
            finally:process.close()
        report.update(after=snapshot(),source_after_sha256=sha(source),instrumentation_messages=messages)
        if report.get('before')!=report['after']:report['status']='identity_changed'
        if 'fixture' in report and (sha(source)!=report['fixture']['sha256'] or sha(Path(report['fixture']['path']))!=sha(source)):report['status']='fixture_changed'
        audit.save();audit.log.close();print(json.dumps(dict(status=report['status'],RPC=report['calls'],checks=len(report['checks']),reads=len(report['reads']))),flush=True)
    return 0 if report['status'] in {'root_baseline_passed','root_reads_passed'} else 1


if __name__=='__main__':raise SystemExit(main())
