"""Independent file/input/raw/getter/history replay of scale setter evidence."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import shutil
from verify_detached_attributes_live import model,attrs

ROOT=Path(__file__).resolve().parents[1];BATCH=ROOT/'captures/revalidation-20261018/group-scale-setters-v1'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def check_fixture_baseline(fixture,base,names,roots,check):
    library={g['uuid']:g for g in fixture['library']};groups={}
    check('file track count',len(base)==len(fixture['tracks']))
    for ti,(actual,tr) in enumerate(zip(base,fixture['tracks'])):
        check('file track '+str(ti),actual['name']==tr.get('name','') and actual['index']==ti and len(actual['refs'])==1+len(tr['groups']))
        for ri,(ref,source) in enumerate(zip(actual['refs'],[tr['mainRef']]+tr['groups'])):
            group=tr['mainGroup'] if ri==0 else library[source['groupID']];groups[ti,ri]=group
            wanted=[{'pitch':n['pitch'],'onset':n['onset'],'duration':n['duration'],'lyrics':n.get('lyrics',''),'phonemes':n.get('phonemes',''),'detune':n.get('detune',0),'language':n.get('attributes',{}).get('languageOverride','')} for n in group['notes']]
            check(f'file ref/notes {ti}/{ri}',ref['uuid']==group['uuid'] and ref['name']==group.get('name','') and ref['offset']==source.get('blickOffset',0) and ref['pitchOffset']==source.get('pitchOffset',0) and ref['notes']==wanted)
            scale=group.get('musicalScale',{'type':'Major','root':'C'});check(f'file scale {ti}/{ri}',[ref['musicalScaleRaw']['type'],ref['musicalScaleRaw']['root']]==[names.index(scale['type']),roots.index(scale['root'])])
    return groups
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--live',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve()
    assert any(out.is_relative_to(b) for b in (BATCH,ROOT/'captures/revalidation-20261018/scale-coercions-v1')) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','checks':[],'inputs':[],'counts':{'setter':0,'canonical':0,'native_getter':0,'admission_graph':0,'admission_string':0,'Note_setter':0,'C_history':0},
       'limits':['One library Group and one main-reference target on build131585; captured transaction/stamp/whole-model states, not action entries,observer callbacks/render/audio or arbitrary invalid native pointees.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def read(p,digest=None):
        p=Path(p).resolve()
        if digest:check('retained '+str(p),sha(p)==digest)
        r['inputs'].append({'path':str(p),'sha256':sha(p)});return json.loads(p.read_bytes().rstrip(b'\0'))
    def decode(node):
        if node['tag']==0x1415C3A50:return node['text']
        check('owned getter object tag',node['tag']==0x1415C38B0);es=node['entries'];check('exact two getter keys',sorted(e['key'] for e in es)==['root','type']);return {e['key']:decode(e['value']) for e in es}
    try:
        live=read(a.live);readonly=live['mode']=='read-only';check('closed matrix',live['status']==('passed_scale_input_read_admission' if readonly else 'passed_scale_setters_matrix') and live['restored'] and not live['pending_remote_completion'] and all(v['passed'] for v in live['checks']))
        sources=[read(v['path'],v['sha256']) for v in live['inputs']];static=next(v for v in sources if v.get('status')=='passed_scale_setter_static')
        names=static['type_names'];roots=static['root_names'];fixture=next(v for v in sources if 'library' in v and 'tracks' in v);library={g['uuid']:g for g in fixture['library']};base=live['baseline'];original=live['original']
        groups=check_fixture_baseline(fixture,base,names,roots,check)
        target=live['target'];selected=groups[target['track'],target['ref']];check('original target identity',selected['uuid']==live['uuid'] and original==[base[target['track']]['refs'][target['ref']]['musicalScaleRaw'][k] for k in ('type','root')])
        def wanted(pair,delta):
            result=copy.deepcopy(base)
            for tr in result:
                for ref in tr['refs']:
                    if ref['uuid']==live['uuid']:ref['musicalScaleRaw'].update(type=pair[0],root=pair[1]);ref['notes'][0]['pitch']+=delta
            return result
        image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes();check('image identity',hashlib.sha256(image).hexdigest()=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        labels=[v['label'] for v in live['steps']]
        if readonly:check('read step order',labels in (['baseline','admit','final'],['baseline','admit','main-admit','final']))
        else:check('write step order',labels==['baseline','matrix','main-matrix','pending','seed','undo','undo-inspect','redo','redo-inspect','undo-again','undo-again-inspect','final-restored'])
        state_pair=original;state_delta=0;baseline_history=None;original_attrs=None
        for step in live['steps']:
            label=step['label'];q=read(step['request'],step['request_sha256']);v=read(step['output'],step['output_sha256'])
            check(label+' native terminal',step['driver_exit']==0 and 'run terminal 0\n' in step['driver_stdout'] and step['driver_stdout'].endswith('unload terminal 1\n'))
            check(label+' native GUI/status',v['snapshotValid'] and v['pid']==live['pid'] and v['guiBefore']==v['guiAfter']!=v['worker'] and all(v[k]==0 for k in ('setupStatus','status','cleanupStatus')))
            check(label+' loaded count',len(q['ranges'])==len(v['loadedByteChecks']))
            for e,actual in zip(q['ranges'],v['loadedByteChecks']):
                b=bytes.fromhex(e['hex']);off=e['address']-0x140000000;check(label+' loaded original '+e['label'],image[off:off+len(b)]==b and actual['match'] and actual['actualHex']==e['hex'])
            if baseline_history is None:baseline_history=v['before']['history'];original_attrs=attrs(v['before']['noteAttributes'])
            if label=='final-restored':state_pair=original;state_delta=0
            check(label+' entire model before',model(v['before']['tracks'])==model(wanted(state_pair,state_delta)))
            if label=='seed':state_pair=[8,6];state_delta=1;r['counts']['Note_setter']+=1
            if label in ('undo','undo-again'):state_delta=0;r['counts']['C_history']+=1
            if label=='redo':state_delta=1;r['counts']['C_history']+=1
            if label=='final-restored':state_pair=original;state_delta=0
            # Native open happens before the final snapshot, so that step's
            # before state already belongs to the freshly loaded sample.
            if label=='final-restored':
                check(label+' reopened before',model(v['before']['tracks'])==model(base))
            check(label+' entire model after',model(v['after']['tracks'])==model(wanted(state_pair,state_delta)))
            for side in ('before','after'):check(label+side+' attributes retained',attrs(v[side]['noteAttributes'])==original_attrs)
            if label in ('baseline','admit','main-admit','final','matrix','main-matrix','pending'):check(label+' whole snapshot retained',v['before']==v['after'])
            if 'scaleProbe' not in v:continue
            info=v['scaleProbe'];mode=info['mode'];group=groups[q['scaleTarget']['track'],q['scaleTarget']['ref']];main=not group['notes']
            check(label+' probe completion',info['status']==info['finishStatus']==0 and info['gui']==v['guiBefore'] and info['implicitSessionOwned'] and not info['activeAfter'])
            check(label+' SDK bookkeeping',info['commitsAfter']-info['commitsBefore']==(2 if mode=='seed' else 1))
            records=[]
            def record(s,pair,pending=0,pitch=None):
                check(label+' record type/root',s['group']==s['typed']!=0 and [s['type'],s['root']]==pair and s['pending']==pending and s['uuid']==group['uuid'])
                check(label+' owned getter match',s['getterStatus']==s['getterCleanup']==0 and decode(s['official'])=={'type':names[pair[0]],'root':roots[pair[1]]});r['counts']['native_getter']+=1
                if not main:check(label+' Note snapshot state',(s['clone']!=0)==bool(pending) and s['timeActive']==pending and s['notePitch']==pitch)
                records.append(s)
            before_pair=[info['before'][k] for k in ('type','root')];before_pitch=info['before'].get('notePitch')
            check(label+' native before scale matches snapshot',before_pair==[v['before']['tracks'][q['scaleTarget']['track']]['refs'][q['scaleTarget']['ref']]['musicalScaleRaw'][k] for k in ('type','root')]);record(info['before'],before_pair,pitch=before_pitch)
            calls=info['calls'];plan=[]
            if mode=='admit':
                check(label+' no setter',not calls);masks=[3,3,1,2,0];check(label+' five graphs',[row['mask'] for row in info['admission']]==masks)
                for n,row in enumerate(info['admission']):
                    count=masks[n].bit_count();r['counts']['admission_graph']+=1;r['counts']['admission_string']+=count
                    check(label+' admitted borrowed object',row['status']==0 and row['object']==row['typed']!=0 and row['inputUnchanged'] and row['inputPoisoned'])
                    check(label+' independent owners',[row[k] for k in ('keysCreated','keysReleased','stringsCreated','stringsReleased')]==[count]*4)
                    values={'type':'HarmonicMinor' if n==1 else 'Major','root':'A#' if n==1 else 'C'};keys=[k for i,k in enumerate(('type','root')) if masks[n]&(1<<i)]
                    check(label+' admitted keys',[f['key'] for f in row['fields']]==keys)
                    for f in row['fields']:check(label+' actual native String conversion',f['tag']==0x1415C3A50 and f['text']==values[f['key']] and f['returnIsOutput'] and f['sameTextPointer'] and f['copyReleased'])
            if mode=='matrix':
                plan=[('canonical',3,names[t],roots[root],[t,root],0) for t in range(15) for root in range(12)]+[('seed',3,'Dorian','F#',[8,6],0)]+[('missing-key',mask,'Major','C',[8,6],0) for mask in range(3)]+[
                     ('unknown-type',3,'not-a-scale','G',[0,7],0),('unknown-root',3,'NaturalMinor','not-a-root',[1,0],0),('empty-strings',3,'','',[0,0],0),('restore',3,names[before_pair[0]],roots[before_pair[1]],before_pair,0)]
            if mode=='pending':
                check(label+' actual brackets',info['prepareCalled'] and info['commitCalled']);plan=[('during-pending',3,'HarmonicMinor','A',[2,9],1),('restore',3,names[before_pair[0]],roots[before_pair[1]],before_pair,0)]
                record(info['committed'],[2,9],pitch=before_pitch)
            if mode=='seed':check('actual Note C setter',info['noteSeedStatus']==0);plan=[('seed',3,'Dorian','F#',[8,6],0)]
            check(label+' fixed call count',len(calls)==len(plan))
            for call,expected in zip(calls,plan):
                name,mask,type_name,root_name,pair,pending=expected;check(label+' fixed input',[call[k] for k in ('label','mask','inputType','inputRoot')]==[name,mask,type_name,root_name])
                r['counts']['setter']+=1;r['counts']['canonical']+=int(name=='canonical');count=mask.bit_count()
                check(label+' VOID and input cleanup',call['status']==call['resultCleanup']==0 and call['resultTag']==0x1415C0CC0 and call['inputUnchanged'] and call['inputPoisoned'] and [call[k] for k in ('keysCreated','keysReleased','stringsCreated','stringsReleased')]==[count]*4)
                record(call['after'],pair,pending,pitch=None if main else before_pitch+(mode=='seed'))
            after_pair=plan[-1][4] if plan else before_pair;record(info['after'],after_pair,pitch=None if main else before_pitch+(mode=='seed'))
            if mode in ('admit','matrix','pending'):check(label+' actual history unchanged',all(s['history']==info['before']['history']==baseline_history for s in records))
            if mode=='seed':check('one recorded undo transaction after Note setter',info['after']['history']['count']==info['after']['history']['cursor']==1)
        calls=live['calls'];getters=0;frees=0
        for row in calls:
            frame=json.loads(row['response']);q=row['request'];check('raw RPC frame',row['http_status']==200 and frame['id']==q['id'] and 'error' not in frame)
            if q['method']=='bridge.call' and q['params']['method']=='getScale':
                pair=original if getters==0 else [8,6];check('raw bridge getter',frame['result']=={'type':names[pair[0]],'root':roots[pair[1]]});getters+=1
            if q['method']=='bridge.free':check('actual free',frame['result']['freed']);frees+=1
        check('bridge reads and frees',getters==(1 if readonly else 5) and frees==4*getters)
        expected={'setter':0,'canonical':0,'native_getter':4 if 'main-admit' in labels else 2,'admission_graph':10 if 'main-admit' in labels else 5,'admission_string':12 if 'main-admit' in labels else 6,'Note_setter':0,'C_history':0} if readonly else {'setter':379,'canonical':360,'native_getter':394,'admission_graph':0,'admission_string':0,'Note_setter':1,'C_history':3}
        check('actual operation counts',r['counts']==expected)
        r['status']='passed_raw_scale_input_reads' if readonly else 'passed_raw_scale_setters_and_history'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'counts':r['counts']}))
if __name__=='__main__':main()
