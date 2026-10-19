"""Actual C/official Track removal on an ownership-proven sample copy.

Reuses the byte-checked creation harness's GUI snapshots. Adds full Note
snapshots, removal/notification observations and independent file projections.
No raw model write, native host call, input simulation or save.
"""
import argparse
import copy
import json
from pathlib import Path
import re

import frida
import probe_object_factory as factory
import revalidate_sample_reads as reads
from probe_model_text_reads import Audit
from probe_var_lifetimes import window_threads
from revalidate_live_readonly import snapshot

ROOT = reads.ROOT
BATCH = ROOT / 'captures/revalidation-20261018/track-removal-v1'
SOURCE = ROOT / 'Synthesizer V Studio 2 Pro - Sample Project.svp'
Process = factory.Process

EXTRA_JS = r"""
function numericArgument(p){const tag=p.readPointer().toString();return tag==='0x1415c1000'?p.add(8).readDouble().toString():tag==='0x1415c0f80'?p.add(8).readS32().toString():p.add(8).readS64().toString();}
function readNotes(group){
 const out=[],n=api.notes(group);if(n<0||n>8192)throw Error('Note count');
 for(let i=0;i<n;i++){const p=api.note(group,i);if(p.isNull())throw Error('Missing Note');
 out.push({pitch:api.notePitch(p),onset:api.onset(p).toString(),duration:api.duration(p).toString(),lyrics:api.lyrics(p).readUtf8String(),phonemes:api.phonemes(p).readUtf8String(),detune:api.detune(p),language:api.language(p).readUtf8String()});}
 return out;
}
Interceptor.attach(adapter.getExportByName('sv_project_remove_track'),{
 onEnter(a){this.capture=Boolean(phase);if(this.capture)emit({kind:'C.remove.enter',project:a[0].toString(),index:a[1].toInt32()});},
 onLeave(v){if(this.capture)emit({kind:'C.remove.leave',value:v.toInt32()});}
});
for(const key of ['removeBody','removeCore'])Interceptor.attach(ptr(evidence[key].va),{
 onEnter(a){this.capture=Boolean(phase);if(!this.capture)return;this.out=a[1];
 emit({kind:key+'.enter',receiver:a[0].toString(),...(key==='removeCore'?{index:a[1].toInt32(),history:a[2].toInt32()&255}:{argc:a[2].add(16).readS32(),argumentTag:a[2].add(8).readPointer().readPointer().toString(),index:numericArgument(a[2].add(8).readPointer())})});},
 onLeave(){if(this.capture)emit({kind:key+'.leave',...(key==='removeBody'?{tag:this.out.readPointer().toString()}:{})});}
});
Interceptor.attach(ptr(evidence.trackDtor.va),{
 onEnter(a){this.capture=Boolean(phase);if(this.capture){this.raw=a[0].toString();emit({kind:'track.delete.enter',raw:this.raw,flags:a[1].toInt32()&255});}},
 onLeave(){if(this.capture)emit({kind:'track.delete.leave',raw:this.raw});}
});
Interceptor.attach(ptr(evidence.notify.va),{
 onEnter(a){this.capture=Boolean(phase)&&a[1].readPointer().equals(ptr(fields.removeOp));if(this.capture){this.receiver=a[0].toString();emit({kind:'remove.notify.enter',receiver:this.receiver,index:a[1].add(24).readS32(),oldTrack:a[1].add(40).readPointer().toString(),async:a[2].toInt32()&255});}},
 onLeave(){if(this.capture)emit({kind:'remove.notify.leave',receiver:this.receiver});}
});
"""


def build_js(evidence, fields, gui, adapter, allow_empty=False):
    js = factory.JS
    replacements = [
        ("if(C_MODE)Object.assign(sig,{", "if(C_MODE)Object.assign(sig,{removeTrack:['sv_project_remove_track','int',['pointer','int']],note:['sv_note_group_get_note','pointer',['pointer','int']],notePitch:['sv_note_get_pitch','double',['pointer']],onset:['sv_note_get_onset','int64',['pointer']],duration:['sv_note_get_duration','int64',['pointer']],lyrics:['sv_note_get_lyrics','pointer',['pointer']],phonemes:['sv_note_get_phonemes','pointer',['pointer']],detune:['sv_note_get_detune','int',['pointer']],language:['sv_note_get_language_override','pointer',['pointer']],"),
        ("pitch:api.pitch(ref)}", "pitch:api.pitch(ref),name:api.groupName(target).readUtf8String(),notes:readNotes(target)}"),
        (" else if(r.action==='read')status=0;", " else if(r.action==='remove')status=api.removeTrack(r.argument==='null'?ptr(0):r.argument==='track'?api.track(project,0):project,r.index);\n else if(r.action==='read')status=0;"),
        ('rpc.exports={identity()', EXTRA_JS + '\nrpc.exports={identity()'),
    ]
    if allow_empty: replacements.append(('if(count<1||count>64)', 'if(count<0||count>64)'))
    for old, new in replacements:
        if js.count(old) != 1:
            raise ValueError('Creation harness changed: ' + old)
        js = js.replace(old, new)
    for name, value in [('EVIDENCE', evidence), ('FIELDS', fields), ('GUI', gui), ('ADAPTER', adapter), ('C_MODE', True)]:
        js = js.replace(name, json.dumps(value))
    return js


def projection(check, label, state, expected):
    """File/request oracle, shared by probe and independent raw replay."""
    check(label+' count', len(state['tracks']), len(expected))
    library = {g['uuid']: g for g in projection.source['library']}
    for i, (actual, saved) in enumerate(zip(state['tracks'], expected)):
        prefix = label+f'/track{i}'
        check(prefix+' fields', [actual['name'], actual['index'], actual['groups'], actual['mainUUID'], actual['mainParent'], actual['parent']],
              [saved.get('name', ''), i, 1+len(saved['groups']), saved['mainGroup']['uuid'], actual['raw'], state['project']])
        groups = [(saved['mainGroup'], saved['mainRef'])]+[(library[r['groupID']], r) for r in saved['groups']]
        for j, (ref, (group, saved_ref)) in enumerate(zip(actual['refs'], groups)):
            check(prefix+f'/ref{j}', {k: ref[k] for k in ('uuid','name','time','pitch')},
                  {'uuid':group['uuid'], 'name':group['name'], 'time':str(saved_ref.get('blickOffset',0)), 'pitch':saved_ref.get('pitchOffset',0)})
            notes = [{'pitch':n['pitch'],'onset':str(n['onset']),'duration':str(n['duration']),
                      'lyrics':n.get('lyrics',''),'phonemes':n.get('phonemes',''),'detune':n.get('detune',0),
                      'language':n.get('attributes',{}).get('languageOverride','')} for n in group['notes']]
            check(prefix+f'/ref{j}/notes', ref['notes'], notes)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--pid',type=int,required=True);p.add_argument('--owned-report',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--last-track',action='store_true',help='Generated one-track derivative for last-remaining/zero-track boundary')
    args=p.parse_args();out=args.out.resolve()
    if out.exists() or not out.is_relative_to(BATCH): raise SystemExit('Use NEW output below track-removal batch')
    out.mkdir(parents=True)
    for name,path in [('tool.py',Path(__file__)),('creation_harness.py',Path(factory.__file__))]: (out/name).write_bytes(path.read_bytes())
    audit=Audit(out);report,must=audit.report,audit.must
    report.update(status='incomplete',steps=[],cases=[],last_track=args.last_track,
                  tool_sha256=reads.sha(Path(__file__)),creation_harness_sha256=reads.sha(Path(factory.__file__)),
                  limits=['Recorded sample/one-track scenarios only; no arbitrary pending edits/clone/stale/multi-project/dirty-indicator/FX/database or audio/render proof.'])
    process=session=script=None;restore=None;need_restore=False;messages=[];event_log=None;allowed_paths=set()
    try:
        owned_path=args.owned_report.resolve();owned=json.loads(owned_path.read_text(encoding='utf-8'))
        must('exact ownership',owned_path.is_relative_to(ROOT/'captures') and snapshot()==owned['after'] and args.pid==owned['new_pid'] and owned['status']=='deployed_and_open_readback_passed' and owned['creation_flags']=='DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP',True)
        process=Process(args.pid);restore=Path(owned['fixture']['copy']).resolve()
        must('source/copy',reads.sha(SOURCE)==owned['fixture']['sha256']==reads.sha(restore),True)
        must('DLL identity',reads.sha(ROOT/'adapter/dwmapi.dll')==reads.sha(process.path.with_name('dwmapi.dll'))==owned['installed_after_sha256'],True)
        reads.FIXTURE=restore;reads.RPC_READS|={'ui.open_project'};allowed_paths.add(restore)
        source=json.loads(SOURCE.read_bytes().rstrip(b'\0'))
        if args.last_track:
            report['before']=snapshot()
            must('original owned loaded path',str(Path(audit.request('sv_get_project_info')['fileName']).resolve()),str(restore))
            source=copy.deepcopy(source);source['tracks']=source['tracks'][:1]
            derivative=out/'single-track.svp';derivative.write_bytes(json.dumps(source,ensure_ascii=False,allow_nan=False).encode('utf-8'))
            report['derivative']={'path':str(derivative),'sha256':reads.sha(derivative),'purpose':'Last remaining Track/zero-track boundary absent from the eleven-track sample'}
            allowed_paths.add(derivative);need_restore=True;audit.save()
            audit.request('ui.open_project',{'path':derivative.as_posix()});reads.FIXTURE=derivative
        audit.run(False)
        report.update(ownership=str(owned_path),ownership_sha256=reads.sha(owned_path),gui=window_threads(args.pid))
        projection.source=source
        expected=copy.deepcopy(source['tracks'])
        old=json.loads((factory.BATCH/'c-live-v4/report.json').read_text(encoding='utf-8'))
        paths={k:Path(v['path']) for k,v in old['static_evidence'].items()}
        paths.update({key:BATCH/'static-v1'/(key+'.json') for key in ('removeBody','removeCore','removeInvoker','actionRemove')})
        paths['notify']=ROOT/'captures/revalidation-20261018/notification-chain-v1/static-v1/nestedNotify.json'
        if args.last_track: paths['trackChangeUpdate']=BATCH/'empty-static-v1/trackChangeUpdate.json'
        must('fixed input identity',reads.sha(ROOT/'captures/synthv-unpacked-fixed.exe'),'a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes();evidence={};report['static_evidence']={}
        for key,path in paths.items():
            row=json.loads(path.read_text(encoding='utf-8'));lo,hi=int(row['va'],16)-0x140000000,int(row['end_va'],16)-0x140000000
            must('input bytes '+key,row['bytes_hex'],image[lo:hi].hex())
            evidence[key]={'va':row['va'],'hex':row['bytes_hex']};report['static_evidence'][key]={'path':str(path),'sha256':reads.sha(path)}
        fields={'parent':40,'target':512,'removeOp':'0x14159d010'} # diagnostic snapshots from static-v1/Ref evidence, not production definitions
        js=build_js(evidence,fields,report['gui'],str(process.path.with_name('dwmapi.dll')),args.last_track)
        (out/'probe.js').write_text(js,encoding='utf-8')
        session=frida.attach(args.pid);script=session.create_script(js)
        event_log=(out/'native-events.jsonl').open('x',encoding='utf-8')
        def message(m,data):
            if m.get('type')=='send' and 'native_event' in m.get('payload',{}):
                event_log.write(json.dumps(m['payload'],ensure_ascii=False)+'\n');event_log.flush()
            else: messages.append(m)
        script.on('message',message);script.load();report['module_identity']=script.exports_sync.identity();need_restore=True
        def step(action,label,expected_status=0,drop=None,restore_track=None,**kw):
            report['pending_step']={'action':action,'label':label,**kw};audit.save()
            row=script.exports_sync.step(report['pending_step']);report.pop('pending_step',None);report['steps'].append(row);audit.save()
            projection(must,label+' before',row['before'],expected)
            must(label+' result',row['status'],expected_status)
            must(label+' thread/loss',row['worker'] not in report['gui'] and row['dropped']==0 and all(e['tid'] in report['gui'] or e['kind'].startswith('C.') for e in row['events']),True)
            if drop is not None: expected.pop(drop)
            if restore_track is not None:
                index,saved=restore_track;fresh=row['after']['tracks'][index]['mainUUID'];previous=saved['mainGroup']['uuid']
                must(label+' reconstructed main UUID',fresh!=previous and bool(re.fullmatch(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}',fresh)),True)
                saved=copy.deepcopy(saved);saved['mainGroup']['uuid']=fresh;expected.insert(index,saved)
            projection(must,label+' after',row['after'],expected)
            return row
        step('end','cold C session reset')
        for index,argument,code in [(0,'null',-3),(-1,None,-3),(len(expected),None,-7),(2147483647,None,-7),(0,'track',-3)]:
            row=step('remove','C rejection '+str((index,argument)),code,index=index,argument=argument)
            must('rejection before BODY/core',[e for e in row['events'] if e['kind'] in ('removeBody.enter','removeCore.enter')],[])
        scenarios=[(0,False,True),(0,False,False),(0,True,False)] if args.last_track else [(0,False,True),(0,False,False),(6,True,False),(10,False,False)]
        for index,explicit,official in scenarios:
            label=('official' if official else 'C')+f' remove{index}'+(' explicit' if explicit else ' implicit')
            if explicit: step('begin',label+' begin')
            elif official: step('boundary',label+' boundary')
            saved=copy.deepcopy(expected[index]);raw=None
            if official:
                row=step('eval',label,drop=index,source=f'SV:getProject():removeTrack({index+1}); SV:finish()')
            else: row=step('remove',label,drop=index,index=index)
            raw=row['before']['tracks'][index]['raw']
            must(label+' removed model destroyed',sum(e['kind']=='track.delete.enter' and e['raw']==raw for e in row['events']),1)
            must(label+' session ownership',row['after']['session']['active'],bool(explicit))
            if args.last_track:
                must(label+' zero tracks',row['after']['tracks'],[])
                rejected=step('remove',label+' rejects zero-track index',-7,index=0)
                must('zero-track rejection before BODY/core',[e for e in rejected['events'] if e['kind'] in ('removeBody.enter','removeCore.enter')],[])
            if explicit: step('finish',label+' finish')
            step('end',label+' end')
            step('undo',label+' undo',True,restore_track=(index,saved))
            saved=copy.deepcopy(expected[index]);step('redo',label+' redo',True,drop=index)
            step('undo',label+' restore',True,restore_track=(index,saved))
            report['cases'].append({'index':index,'explicit':explicit,'official':official});audit.save()
        # Read every library Note through official getters BEFORE reloading,
        # including groups whose only Track reference was removed/recreated.
        ph=audit.obj('getProject');must('library count after undo',audit.call('getNumNoteGroupsInLibrary',ph),len(source['library']))
        for i,group in enumerate(source['library']):
            gh=audit.obj('getNoteGroup',ph,[i+1]);audit.group(gh,group,f'preReload.library{i}',True);audit.free(gh)
        audit.free(ph)
        must('no instrumentation errors',messages,[]);report['status']='checks_passed_cleanup_pending'
    except Exception as exc:
        report.update(status='failed',failure=repr(exc));raise
    finally:
        if script:
            try: script.unload()
            except frida.InvalidOperationError as exc: report['unload_failure']=repr(exc)
        if session:
            try: session.detach()
            except frida.InvalidOperationError as exc: report['detach_failure']=repr(exc)
        alive,code=process.state() if process else (False,None);report['host_after_probe']={'alive':alive,'exit_code':code}
        if need_restore and alive:
            try:
                must('restore identity',snapshot(),report['before'])
                must('owned current path',Path(audit.request('sv_get_project_info')['fileName']).resolve() in allowed_paths,True)
                audit.request('ui.open_project',{'path':restore.as_posix()})
                must('restored path',str(Path(audit.request('sv_get_project_info')['fileName']).resolve()),str(restore))
                alive,code=process.state(10000);must('survival10s',[alive,code],[True,None])
            except Exception as exc: report.update(status='restore_failed',restore_failure=repr(exc))
        elif need_restore: report.update(status='host_exited_restore_unavailable')
        report['messages']=messages
        try: report['after']=snapshot();must('same final identity',report['after'],report['before'])
        except Exception as exc: report['identity_failure']=repr(exc)
        # Keep the exact original handle through restore and final identity
        # checks. A destroyed instrumentation script/TCP failure is not exit.
        # Preserve the initial state separately and wait boundedly on this same
        # handle after cleanup failure, instead of reopening/restarting by name.
        if process:
            try:
                alive,code=process.state(10000 if report.get('restore_failure') or report.get('identity_failure') else 0)
                report['host_after_cleanup']={'alive':alive,'exit_code':code}
            except Exception as exc: report['final_process_observation_failure']=repr(exc)
            finally: process.close()
        if restore: must('source/copy retained',[reads.sha(SOURCE),reads.sha(restore)],[owned['fixture']['sha256']]*2)
        if args.last_track and 'derivative' in report: must('derivative retained',reads.sha(Path(report['derivative']['path'])),report['derivative']['sha256'])
        if report['status']=='checks_passed_cleanup_pending':report['status']='passed'
        audit.save();audit.log.close()
        if event_log:event_log.close()
    print(json.dumps({'status':report['status'],'steps':len(report['steps']),'checks':len(report['checks']),'calls':report['calls']}))


if __name__=='__main__':main()
