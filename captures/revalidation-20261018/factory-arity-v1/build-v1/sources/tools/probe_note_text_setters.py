"""Actual C text setters, native String ownership and real pending rejection.

Reuses the numeric probe's GUI/model/notification boundary with checked text
substitutions. Only an ownership-proven byte-exact disposable sample is used.
"""
import argparse
from datetime import datetime, timezone
import http.client
import json
from pathlib import Path
import re
import sys

import frida
import probe_note_numeric_setters as numeric_probe
import revalidate_sample_reads as reads
from probe_var_lifetimes import window_threads
from revalidate_live_readonly import snapshot

sys.path.insert(0,str(reads.ROOT/'sdk/tests'))
from test_bridge_live import Process

FIELDS=('pitch','onset','duration','lyrics','phonemes')


def javascript():
    """Keep one shared callback/selection/notification implementation."""
    js=numeric_probe.JS
    def replace(old,new):
        nonlocal js
        if js.count(old)!=1:raise RuntimeError('Shared probe changed; re-review text substitution: '+old[:80])
        js=js.replace(old,new)
    replace("const api=Object.fromEntries", """for(const name of ['lyrics','phonemes']){
 sig[name]=['sv_note_get_'+name,'pointer',['pointer']];
 sig[name+'Bare']=['sv_note_set_'+name,'int',['pointer','pointer']];
 sig[name+'Group']=['sv_note_set_'+name+'_in_group','int',['pointer','pointer','pointer']];
}
function text(p){if(p.isNull())throw Error('NULL text');return p.readUtf8String();}
function refcount(p){return p.equals(ptr(layout.emptyString))?null:p.sub(16).readS32();}
const api=Object.fromEntries""")
    replace("['pitchBody','onsetBody','durationBody']", "['lyricsBody','phonemesBody']")
    replace("this.out=ptr(a[1].toString());const ctx=a[2],v=ctx.add(8).readPointer();emit({kind:key+'.enter',argc:ctx.add(16).readS32(),tag:v.readPointer().toString(),value:v.add(8).readS64().toString(),document:envState().document});",
    "this.out=ptr(a[1].toString());const ctx=a[2],v=ctx.add(8).readPointer();this.input=v.add(8).readPointer();emit({kind:key+'.enter',argc:ctx.add(16).readS32(),tag:v.readPointer().toString(),value:text(this.input),raw:this.input.toString(),refs:refcount(this.input),document:envState().document});")
    replace("onLeave(){if(this.capture)emit({kind:key+'.leave',tag:this.out.readPointer().toString()});}",
    "onLeave(){if(this.capture)emit({kind:key+'.leave',tag:this.out.readPointer().toString(),raw:this.input.toString(),refs:refcount(this.input)});}")
    replace("active:raw.add(layout.active).readU8()", "active:raw.add(layout.active).readU8(),lyrics:text(api.lyrics(raw)),phonemes:text(api.phonemes(raw))")
    replace("const value=r.nonfinite==='nan'?NaN:r.nonfinite==='inf'?Infinity:r.kind.startsWith('pitch')||r.kind==='direct'?r.value:new Int64(r.value);",
    "let value=ptr(0);if(r.invalidUtf8){value=Memory.alloc(3);value.writeByteArray([0xc3,0x28,0]);}else if(!r.nullText)value=Memory.allocUtf8String(r.value);")
    replace("const prepareSelection=new NativeFunction", """function fromAdapter(p){return p.compare(adapter.base)>=0&&p.compare(adapter.base.add(adapter.size))<0;}
Interceptor.attach(ptr(evidence.stringCtor.va),{
 onEnter(a){this.capture=Boolean(phase)&&fromAdapter(this.returnAddress)&&gui.includes(Process.getCurrentThreadId());if(this.capture){this.slot=ptr(a[0].toString());emit({kind:'String.ctor.enter',caller:a[1].toString(),value:text(a[1])});}},
 onLeave(result){if(this.capture){const p=this.slot.readPointer();emit({kind:'String.ctor.leave',slot:this.slot.toString(),returnSlot:result.toString(),raw:p.toString(),refs:refcount(p),value:text(p)});}}
});
let sdkRelease=null;
Interceptor.attach(ptr(evidence.stringRelease.va),{
 onEnter(a){this.capture=Boolean(phase)&&fromAdapter(this.returnAddress)&&gui.includes(Process.getCurrentThreadId());if(this.capture){this.p=a[0].readPointer();sdkRelease=this.p;emit({kind:'String.release.enter',raw:this.p.toString(),refs:refcount(this.p),value:text(this.p)});}},
 onLeave(){if(this.capture){emit({kind:'String.release.leave',raw:this.p.toString(),refs:refcount(this.p)});sdkRelease=null;}}
});
// EAX immediately after LOCK XADD is its atomic old count. Function entry/
// exit counts also include concurrent background owners and are not a delta.
Interceptor.attach(ptr(evidence.stringRelease.atomicAfter),{
 onEnter(){if(sdkRelease&&gui.includes(Process.getCurrentThreadId())&&this.context.rcx.add(16).equals(sdkRelease))emit({kind:'String.release.atomic',raw:sdkRelease.toString(),oldRefs:this.context.rax.toInt32(),delta:-1});}
});
Interceptor.attach(ptr(evidence.stringCopy.va),{
 onEnter(a){this.capture=Boolean(phase)&&gui.includes(Process.getCurrentThreadId())&&['lyricsBody','phonemesBody'].some(k=>this.returnAddress.compare(ptr(evidence[k].va))>=0&&this.returnAddress.compare(ptr(evidence[k].end))<0);if(this.capture){this.slot=ptr(a[0].toString());this.p=a[1].readPointer();emit({kind:'String.copy.enter',raw:this.p.toString(),refs:refcount(this.p)});}},
 onLeave(result){if(this.capture)emit({kind:'String.copy.leave',slot:this.slot.toString(),returnSlot:result.toString(),raw:this.slot.readPointer().toString(),refs:refcount(this.p)});}
});
const prepareSelection=new NativeFunction""")
    replace("status=r.kind.endsWith('Group')?api[r.kind](note,group,value):api[r.kind](note,value);",
    "status=r.kind.endsWith('Group')?api[r.kind](note,group,value):api[r.kind](note,value);if(!value.isNull()){value.writeU8(0);r.callerBufferCleared=true;}")
    return js


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pid',type=int,required=True);parser.add_argument('--owned-report',type=Path,required=True);parser.add_argument('--out',type=Path,required=True)
    a=parser.parse_args();root=reads.ROOT;out=a.out.resolve()
    if out.exists() or not out.is_relative_to(root/'captures'):raise SystemExit('Use new captures directory')
    out.mkdir(parents=True)
    for name,path in [('tool.py',Path(__file__)),('shared-numeric-tool.py',Path(numeric_probe.__file__))]:(out/name).write_bytes(path.read_bytes())
    report={'utc':datetime.now(timezone.utc).isoformat(),'status':'incomplete','checks':[],'calls':[],'steps':[],'cases':[],
      'limits':['Attached sample Notes only; no detached/reentrant/deletion/lifetime or rendering/AI-completion proof.',
                'Live long strings stay below the bridge result cap; 8191-byte arguments have isolated C-owner coverage.']}
    def save():(out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    def check(label,value):
        report['checks'].append({'path':label,'passed':bool(value)});save()
        if not value:raise RuntimeError(label)
    def rpc(method,params=None):
        if method not in {'sv_get_project_info','ui.open_project','bridge.call','bridge.free'}:raise ValueError(method)
        row={'request':{'jsonrpc':'2.0','id':len(report['calls'])+1,'method':method,'params':params or {}}};report['calls'].append(row)
        conn=http.client.HTTPConnection('127.0.0.1',28765,timeout=60 if method=='ui.open_project' else 8)
        try:
            conn.request('POST','/',json.dumps(row['request'],ensure_ascii=False).encode(),{'Content-Type':'application/json'});resp=conn.getresponse();raw=resp.read(65537);row.update(http_status=resp.status,response=raw.decode());frame=json.loads(raw)
            if resp.status!=200 or len(raw)>65536 or frame.get('id')!=row['request']['id'] or 'error' in frame:raise RuntimeError(frame)
            return frame['result']
        except Exception as e:row['failure']=repr(e);raise
        finally:conn.close();save()
    handles=[]
    def call(method,handle=None,args=None):
        if method not in {'getMainEditor','getSelection','getSelectedPoints','getCurrentGroup','getTarget','getNote','getUUID','selectNote','Note.getPitch','Note.getOnset','Note.getDuration','Note.getLyrics','Note.getPhonemes'}:raise ValueError(method)
        params={'method':method,'args':args or []}
        if handle is not None:params['handle']=handle
        return rpc('bridge.call',params)
    def obj(*args):h=call(*args)['__handle__'];handles.append(h);return h
    def values(state):return [{k:n[k] for k in FIELDS} for n in state['notes']]
    process=session=script=None;restore=None;base=None;need_restore=False;initialized=False;messages=[]
    try:
        report['before']=snapshot();owned_path=a.owned_report.resolve();owned=json.loads(owned_path.read_text(encoding='utf-8'))
        check('ownership',owned_path.is_relative_to(root/'captures') and report['before']==owned['after'] and a.pid==owned['new_pid'] and owned['status']=='deployed_and_open_readback_passed' and owned['creation_flags']=='DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP')
        process=Process(a.pid);restore=Path(owned['fixture']['copy']).resolve()
        report.update(ownership=str(owned_path),ownership_sha256=reads.sha(owned_path),source_sha256=reads.sha(reads.FIXTURE),adapter_sha256=reads.sha(root/'adapter/dwmapi.dll'))
        check('DLL identity',report['adapter_sha256']==reads.sha(process.path.with_name('dwmapi.dll'))==owned['installed_after_sha256'])
        check('sample exact',restore.is_relative_to(root/'captures') and reads.sha(restore)==reads.sha(reads.FIXTURE)==owned['fixture']['sha256'])
        check('loaded fixture',Path(rpc('sv_get_project_info')['fileName']).resolve()==restore)
        fixture=json.loads(restore.read_bytes().rstrip(b'\0'));g=next(g for g in fixture['library'] if g['uuid']=='f414bf62-a074-4a67-9d48-041c6cb08bd0')
        refs=[(ti,ri+1) for ti,t in enumerate(fixture['tracks']) for ri,r in enumerate(t['groups']) if r['groupID']==g['uuid']]
        check('unique reference',len(refs)==1);ti,ri=refs[0];targets=[3,11];check('two target Notes',len(g['notes'])>max(targets))
        expected=[{'pitch':n['pitch'],'onset':str(n['onset']),'duration':str(n['duration']),'lyrics':n.get('lyrics',''),'phonemes':n.get('phonemes','')} for n in g['notes']]
        base={'ti':ti,'ri':ri,'count':len(expected),'index':targets[0]};report.update(expected=expected,target={**base,'indices':targets,'uuid':g['uuid']})
        batch=root/'captures/revalidation-20261018';here=batch/'note-text-setters-v1'
        paths={'lyricsBody':here/'static-v1/set_lyrics.json','phonemesBody':here/'static-v1/set_phonemes.json',
          'lyricsInvoker':here/'static-v2/lyrics_invoker.json','phonemesInvoker':here/'static-v2/phonemes_invoker.json',
          'stringCtor':here/'string-static-v1/utf8_ctor.json','stringRelease':here/'string-static-v1/string_release.json','stringCopy':here/'string-static-v1/string_to_string.json'}
        for key,rel in {'prepare':'note-time-v1/static-v1/0x140c109b0.json','commit':'note-time-v1/static-v1/0x140c104f0.json','newUndo':'notification-chain-v1/static-v1/projectNewUndo.json',
          'post':'notification-chain-v1/static-v1/nestedNotify.json','notify':'notification-chain-v1/dispatch-static-v1/dispatchOperation.json','finish':'session-foundation-v1/static-v1/finish.json','luaCtor':'session-foundation-v1/static-v1/luaCtor.json',
          'selectionPrepare':'selection-parent-counters-v1/static-v1/note_selection_prepare.json','selectionCommit':'selection-parent-counters-v1/static-v1/note_selection_commit.json','selectionGetter':'selected-points-controller-v1/selection-static-v3/get_selected_points.json','cast':'curve-sdk-v2/type-guard/dynamic_cast.json'}.items():paths[key]=batch/rel
        for i,name in enumerate(('firstListener','secondListener','scriptListener','thirdListener')):paths['listener'+str(i)]=batch/'notification-chain-v1/listeners-static-v1'/(name+'.json')
        evidence={};report['static_evidence']={}
        for key,path in paths.items():
            row=json.loads(path.read_text(encoding='utf-8'));check('static bytes '+key,row['bytes_equal_flat_rva']);evidence[key]={'va':row['va'],'end':row['end_va'],'hex':row['bytes_hex']};report['static_evidence'][key]={'path':str(path),'sha256':reads.sha(path)}
            if key=='stringRelease':
                points=[i for i,x in enumerate(row['instructions']) if re.search(r'lock\s+xadd',x['text'])];check('one atomic String release',len(points)==1)
                i=points[0];check('atomic release operand and next instruction',row['instructions'][i]['text']=='lock xadd [rcx], eax' and row['instructions'][i+1]['text'].split()==['dec','eax'] and row['instructions'][i-1]['text'].split()==['mov','eax,','0FFFFFFFFh'])
                evidence[key]['atomicAfter']=row['instructions'][i+1]['ea']
        header=(root/'sdk/backend/live/sv_layout.h').read_text(encoding='utf-8')
        names={'document':'SV_ENV_FIELD_DOCUMENT','pending':'SV_GROUP_FIELD_UNFINISHED_EDITS','active':'SV_NOTE_FIELD_TIME_SNAPSHOT_ACTIVE','manager':'SV_PROJECT_FIELD_UNDO_MANAGER','selection':'SV_EDITOR_FIELD_SELECTION','notes':'SV_SELECTION_FIELD_NOTES','selectionData':'SV_NOTE_SELECTION_FIELD_DATA','selectionCount':'SV_NOTE_SELECTION_FIELD_COUNT','selectionTD':'SV_TD_TRACK_SELECTION','emptyString':'SV_VA_EMPTY_STRING_SINGLETON'}
        layout={k:int(re.search(r'^#define[ \t]+'+n+r'[ \t]+(0x[0-9a-fA-F]+)',header,re.M)[1],16) for k,n in names.items()}
        for key in ('selectionTD','emptyString'):layout[key]=hex(layout[key])
        report.update(layout=layout,gui=window_threads(a.pid));js=javascript()
        for key,v in [('EVIDENCE',evidence),('LAYOUT',layout),('GUI',report['gui']),('ADAPTER',str(process.path.with_name('dwmapi.dll')))]:js=js.replace(key,json.dumps(v))
        (out/'probe.js').write_text(js,encoding='utf-8');session=frida.attach(a.pid);script=session.create_script(js);script.on('message',lambda m,d:messages.append(m));script.load();report['module_identity']=script.exports_sync.identity();initialized=True
        def step(action,label,**extra):
            row=script.exports_sync.step({**base,'action':action,'label':label,**extra});report['steps'].append(row);save()
            check(label+' complete',row['dropped']==0 and row['worker'] not in report['gui'] and all(e['tid'] in report['gui'] for e in row['events'] if not e['kind'].startswith('C.')));return row
        def matches(label,state,wanted,pending=False):check(label,values(state)==wanted and state['pending']==int(pending))
        official_notes=[]
        def official():
            if not official_notes:
                editor=obj('getMainEditor');group=obj('getTarget',obj('getCurrentGroup',editor));check('official UUID',call('getUUID',group)==g['uuid']);official_notes.extend(obj('getNote',group,[i+1]) for i in range(len(expected)))
            return [{k:str(call(method,n)) if k in ('onset','duration') else call(method,n) for k,method in zip(FIELDS,('Note.getPitch','Note.getOnset','Note.getDuration','Note.getLyrics','Note.getPhonemes'))} for n in official_notes]
        need_restore=True;row=step('end','cold reset');check('cold end',row['status']==0 and row['after']['session']['env']=='0x0');matches('file baseline',row['after'],expected)
        variants=['lyricsBare','lyricsGroup','phonemesBare','phonemesGroup']
        cases=[{'kind':k,'index':i,'value':'复核歌词 🎵 " \\\n' if k.startswith('lyrics') else 'a i u'} for k in variants for i in targets]
        cases += [{'kind':k,'index':targets[0],'value':''} for k in variants]
        cases += [{'kind':k,'index':targets[1],'value':'','nullText':True} for k in ('lyricsBare','phonemesBare')]
        cases += [{'kind':'lyricsGroup','index':targets[1],'value':'长'*300+' 🎵','explicit':True},{'kind':'phonemesGroup','index':targets[1],'value':'a '*300}]
        def validate_write(row,label,wanted,prop,explicit):
            check(label+' status',row['status']==0);matches(label+' C',row['after'],wanted)
            check(label+' session',row['after']['session']['active']==explicit and sum(e['kind']=='finish.enter' for e in row['events'])==int(not explicit))
            bodies=[e for e in row['events'] if e['kind']==prop+'Body.enter'];check(label+' actual argument',len(bodies)==1 and bodies[0]['value']==wanted[row['request']['index']][prop] and bodies[0]['tag']=='0x1415c3a50' and bodies[0]['document'] not in (None,'0x0'))
            check(label+' bracket',[(e['kind'],e['index']) for e in row['events'] if e['kind'] in ('prepare.enter','commit.enter')]==[('prepare.enter',row['request']['index']),('commit.enter',row['request']['index'])])
            check(label+' counter',[e['count'] for e in row['events'] if e['kind'] in ('prepare.enter','prepare.leave','commit.enter','commit.leave')]==[0,1,1,0])
            notifications=[e for e in row['events'] if e['kind']=='notify.enter' and e['table']=='0x14159cc60'];check(label+' text notification',bool(notifications))
            if notifications:check(label+' listeners',[e['name'] for e in row['events'] if e['kind']=='listener.enter' and e['operation']==notifications[0]['operation']]==['listener0','listener1','listener2','listener3'])
            for kind in ('String.ctor.leave','String.copy.enter','String.copy.leave','String.release.enter','String.release.leave'):check(label+' '+kind,sum(e['kind']==kind for e in row['events'])==1)
            owned={e['kind']:e for e in row['events'] if e['kind'].startswith('String.')};check(label+' native allocation',owned['String.ctor.enter']['caller']!=owned['String.ctor.leave']['raw'])
            check(label+' native return slots',all(owned[k]['returnSlot']==owned[k]['slot'] for k in ('String.ctor.leave','String.copy.leave')))
            check(label+' same native argument',len({e['raw'] for e in owned.values() if 'raw' in e})==1)
            check(label+' caller text not retained',bool(row['request'].get('nullText')) or row['request'].get('callerBufferCleared') is True)
            if wanted[row['request']['index']][prop]:
                check(label+' String owned copy',owned['String.copy.leave']['refs']-owned['String.copy.enter']['refs']==1)
                atomic=[e for e in row['events'] if e['kind']=='String.release.atomic'];check(label+' SDK atomic release once',len(atomic)==1 and atomic[0]['oldRefs']>=1 and atomic[0]['delta']==-1)
        for number,c in enumerate(cases):
            c=dict(c);kind=c['kind'];index=c['index'];prop='lyrics' if kind.startswith('lyrics') else 'phonemes';explicit=c.pop('explicit',False);label=f'case{number}:{kind}:{index}';case={'request':c,'explicit':explicit,'steps':[]};report['cases'].append(case)
            before=[dict(n) for n in expected];value='' if c.get('nullText') else c['value'];seeded=before[index][prop]==value
            if seeded:
                before[index][prop]='seed lyric' if prop=='lyrics' else 'a';seed=step('set',label+':seed',kind=kind,index=index,value=before[index][prop]);validate_write(seed,label+':seed',before,prop,False);case['steps'].append(len(report['steps'])-1)
            if explicit:check(label+' begin',step('begin',label+':begin')['status']==0)
            wanted=[dict(n) for n in before];wanted[index][prop]=value;row=step('set',label+':set',**c);case['steps'].append(len(report['steps'])-1);validate_write(row,label,wanted,prop,explicit)
            if number==0:
                check('cold call',row['before']['session']['env']=='0x0' and [e['document'] for e in row['events'] if e['kind']=='luaCtor.leave']==['0x0']);check('select actual group',script.exports_sync.select_group(base)==0)
            if explicit:check(label+' finish',step('finish',label+':finish')['status']==0)
            case['official_set']=official();check(label+' official',case['official_set']==wanted);step('finish',label+':read finish')
            for j,op in enumerate(('undo','redo','undo')+ (('undo',) if seeded else ())):
                h=step(op,label+':'+op+str(j));case['steps'].append(len(report['steps'])-1);check(label+' history return '+str(j),h['status'] is True);target=expected if seeded and j==3 else wanted if op=='redo' else before;matches(label+' history C '+str(j),h['after'],target)
                observed=official();case.setdefault('official_history',[]).append(observed);check(label+' history official '+str(j),observed==target);step('finish',label+':history read finish'+str(j))
        step('end','rejection cold reset')
        for kind in variants:
            rejects=[{'receiver':'null','error':-2},{'receiver':'wrong','error':-3},{'invalidUtf8':True,'error':-3}]
            if kind.endswith('Group'):rejects += [{'group':'null','error':-2},{'group':'wrongType','error':-3},{'group':'other','error':-3},{'nullText':True,'error':-2}]
            for j,r in enumerate(rejects):
                error=r.pop('error');row=step('set',f'reject:{kind}:{j}',kind=kind,value='a',**r);check(f'reject:{kind}:{j} typed error',row['status']==error);check(f'reject:{kind}:{j} no effects',row['before']==row['after'] and row['events']==[])
        editor=obj('getMainEditor');selection=obj('getSelection',editor);script.exports_sync.arm_selection();check('selection initial points',call('getSelectedPoints',selection,['mouthOpening'])==[]);report['selection_cast']=script.exports_sync.selection_capture()
        group=obj('getTarget',obj('getCurrentGroup',editor));note=obj('getNote',group,[targets[0]+1]);call('selectNote',selection,[{'__handle__':note}]);step('finish','selection read finish')
        row=step('prepare','real pending prepare');check('real pending count',row['after']['pending']==1 and row['pendingSelection'])
        for kind in variants:
            row=step('set','pending:'+kind,kind=kind,value='a');check('pending '+kind+' NOT_READY',row['status']==-5);check('pending '+kind+' no effects',row['before']==row['after'] and row['events']==[])
        row=step('cleanup','real pending cleanup');check('pending cleaned',not row['pendingSelection']);matches('pending cleaned C',row['after'],expected)
        check('Frida messages',messages==[]);report['status']='passed'
    except Exception as e:report.update(status='failed',failure=repr(e));raise
    finally:
        if initialized and base:
            try:report['cleanup']=script.exports_sync.step({**base,'action':'cleanup','label':'finally cleanup'});save()
            except Exception as e:report['cleanup_failure']=repr(e)
        for h in reversed(handles):
            try:rpc('bridge.free',{'handle':h})
            except Exception as e:report.setdefault('cleanup_failures',[]).append(repr(e))
        if script:script.unload()
        if session:session.detach()
        if need_restore:
            try:
                check('identity before restore',snapshot()==report['before'] and process.state()[0]);check('owned path before restore',Path(rpc('sv_get_project_info')['fileName']).resolve()==restore)
                rpc('ui.open_project',{'path':restore.as_posix()});check('restored path',Path(rpc('sv_get_project_info')['fileName']).resolve()==restore)
            except Exception as e:report.update(status='restore_failed',restore_failure=repr(e))
        if process:
            alive,code=process.state(10000);check('survival 10s',alive and code is None);process.close()
        report.update(after=snapshot(),messages=messages);check('identity unchanged',report.get('before')==report['after']);check('source unchanged',report.get('source_sha256')==reads.sha(reads.FIXTURE))
        if restore:check('copy unchanged',reads.sha(restore)==report['source_sha256'])
        check('cleanup successful',not report.get('cleanup_failure') and not report.get('cleanup_failures') and not report.get('cleanup',{}).get('pendingSelection'));save()
    print(json.dumps({'status':report['status'],'checks':len(report['checks']),'calls':len(report['calls']),'steps':len(report['steps'])}),flush=True)


if __name__=='__main__':main()
