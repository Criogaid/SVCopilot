"""Replay valid field Var coercions independently from native builder/control."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import struct
from verify_scale_setters_live import check_fixture_baseline
from verify_detached_attributes_live import model,attrs
ROOT=Path(__file__).resolve().parents[1];BATCH=ROOT/'captures/revalidation-20261018/scale-coercions-v1'
KINDS=('STRING','NUMBER','INT64','DOUBLE','BOOL','VOID','OBJECT','ARRAY')
ALIASES=(('type-case','nAtUrAlMiNoR','A#',[1,10]),('type-space','Natural Minor','A#',[0,10]),
         ('type-leading',' NaturalMinor','A#',[0,10]),('type-trailing','NaturalMinor ','A#',[0,10]),('type-unicode','自然小调','A#',[0,10]),
         ('root-case','HarmonicMinor','g#',[2,0]),('root-flat','HarmonicMinor','Db',[2,0]),('root-sharp-unicode','HarmonicMinor','F♯',[2,0]),
         ('root-leading','HarmonicMinor',' G#',[2,0]),('root-trailing','HarmonicMinor','G# ',[2,0]))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--live',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve()
    assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','checks':[],'inputs':[],'counts':{'setter':0,'typed_graph':0,'conversion':0,'native_getter':0},
       'limits':['8 valid field tags and10 fixed normalization/alias cases, two Group contexts. No malformed root/pointee, arbitrary payload/grammar, OOM/refcount trace or callback/render/audio proof.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def read(p,digest=None):
        p=Path(p).resolve()
        if digest:check('retained '+str(p),sha(p)==digest)
        r['inputs'].append({'path':str(p),'sha256':sha(p)});return json.loads(p.read_bytes().rstrip(b'\0'))
    def decode(node):
        if node['tag']==0x1415C3A50:return node['text']
        check('getter object',node['tag']==0x1415C38B0);es=node['entries'];check('two exact getter keys',sorted(v['key'] for v in es)==['root','type']);return {v['key']:decode(v['value']) for v in es}
    try:
        live=read(a.live);readonly=live['mode']=='read-only';check('closed matrix',live['matrix']=='coercions' and live['status']==('passed_scale_coercion_input_reads' if readonly else 'passed_scale_coercion_matrix') and live['restored'] and not live['pending_remote_completion'] and all(v['passed'] for v in live['checks']))
        sources=[read(v['path'],v['sha256']) for v in live['inputs']];static=next(v for v in sources if v.get('status')=='passed_scale_coercion_static');names,roots=static['type_names'],static['root_names']
        index=read(BATCH/'static-v1/index.json');tags={v['label']:(int(v['va'],16),int(v['string_slot'],16)) for v in index['tags']}
        fixture=next(v for v in sources if 'library' in v and 'tracks' in v);base=live['baseline'];groups=check_fixture_baseline(fixture,base,names,roots,check)
        expected_labels=['baseline','admit','main-admit','final'] if readonly else ['baseline','coercions','main-coercions','final-restored'];check('terminal step order',[v['label'] for v in live['steps']]==expected_labels)
        image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes();check('original image identity',hashlib.sha256(image).hexdigest()=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        original_attrs=None
        for step in live['steps']:
            label=step['label'];q=read(step['request'],step['request_sha256']);v=read(step['output'],step['output_sha256'])
            check(label+' terminal driver',step['driver_exit']==0 and 'run terminal 0\n' in step['driver_stdout'] and step['driver_stdout'].endswith('unload terminal 1\n'))
            check(label+' actual GUI/status',v['snapshotValid'] and v['pid']==live['pid'] and v['guiBefore']==v['guiAfter']!=v['worker'] and all(v[k]==0 for k in ('setupStatus','status','cleanupStatus')))
            check(label+' range count',len(q['ranges'])==len(v['loadedByteChecks']))
            for e,actual in zip(q['ranges'],v['loadedByteChecks']):
                b=bytes.fromhex(e['hex']);off=e['address']-0x140000000;check(label+' original loaded '+e['label'],image[off:off+len(b)]==b and actual['match'] and actual['actualHex']==e['hex'])
            if original_attrs is None:original_attrs=attrs(v['before']['noteAttributes'])
            check(label+' entire snapshot retained',v['before']==v['after'])
            for side in ('before','after'):
                s=v[side];check(label+side+' complete model',model(s['tracks'])==model(base));check(label+side+' original Note attributes',attrs(s['noteAttributes'])==original_attrs)
                check(label+side+' clean real history',s['history']['count']==s['history']['cursor']==s['history']['currentStamp']==s['history']['savedStamp']==0 and not s['history']['stampMismatch'])
            if 'scaleProbe' not in v:continue
            info=v['scaleProbe'];target=q['scaleTarget'];group=groups[target['track'],target['ref']];main=not group['notes'];original=[v['before']['tracks'][target['track']]['refs'][target['ref']]['musicalScaleRaw'][k] for k in ('type','root')]
            check(label+' owned session complete',info['status']==info['finishStatus']==0 and info['implicitSessionOwned'] and not info['activeAfter'] and info['commitsAfter']-info['commitsBefore']==1 and info['gui']==v['guiBefore'])
            def record(s,pair):
                check(label+' raw pair',s['group']==s['typed']!=0 and [s['type'],s['root']]==pair and s['pending']==0 and s['uuid']==group['uuid'])
                check(label+' owned native getter',s['getterStatus']==s['getterCleanup']==0 and decode(s['official'])=={'type':names[pair[0]],'root':roots[pair[1]]});r['counts']['native_getter']+=1
                check(label+' transaction fields retained',s['history']==v['before']['history'])
                if not main:check(label+' Note unchanged',s['notePitch']==group['notes'][0]['pitch'] and s['clone']==s['timeActive']==0)
            record(info['before'],original);record(info['after'],original)
            plan=[(kind,variant,None) for i,kind in enumerate(KINDS) for variant in range(1 if readonly or i==0 else 3)]+[('STRING',0,alias) for alias in ALIASES]
            check(label+' typed graph count',len(info['typedCalls'])==len(plan))
            if readonly:check(label+' no setters',not info['calls'])
            else:check(label+' seeds and restore',len(info['calls'])==len(plan)+1)
            for i,(call,(kind,variant,alias)) in enumerate(zip(info['typedCalls'],plan)):
                name=alias[0] if alias else kind;check(name+' actual case',[call['label'],call['variant'],call['order']]==[name,variant,i if readonly else 2*i+1]);r['counts']['typed_graph']+=1
                check(name+' borrowed root and storage',call['typedRoot'] and call['conversionInputUnchanged'] and call['inputPoisoned'] and call['status']==0 and call['keysCreated']==call['keysReleased']==2)
                check(name+' exact property keys',[f['key'] for f in call['fields']]==['type','root'])
                string_count=0
                for field,f in enumerate(call['fields']):
                    field_kind='STRING' if alias or (variant==1 and field==1) or (variant==2 and field==0) else kind
                    tag,function=tags[field_kind];check(name+' actual tag/slot/guard',f['tag']==tag and f['stringFunction']==function and f['metadata0A']==0 and f['returnIsOutput'] and f['copyReleased']);r['counts']['conversion']+=1
                    if field_kind=='STRING':expected=alias[1+field] if alias else ('HarmonicMinor','A#')[field];string_count+=1
                    elif field_kind=='NUMBER':check(name+' NUMBER int32 payload',f['value']==(42 if field==0 else (-7)&0xffffffff));expected=('42','-7')[field]
                    elif field_kind=='INT64':check(name+' INT64 payload',f['value']==((-4294967297 if field==0 else 4294967297)&0xffffffffffffffff));expected=('-4294967297','4294967297')[field]
                    elif field_kind=='DOUBLE':check(name+' DOUBLE payload',f['value']==struct.unpack('<Q',struct.pack('<d',(.5,-.25)[field]))[0]);expected=('0.5','-0.25')[field]
                    elif field_kind=='BOOL':check(name+' BOOL payload',f['value']==(1,0)[field]);expected=('1','0')[field]
                    elif field_kind=='VOID':check(name+' VOID payload',f['value']==0);expected=''
                    elif field_kind=='OBJECT':check(name+' actual typed nested object',f['typedObject']==f['value']!=0);expected='Object 0x'+format(f['value']&0xffffffff,'x')
                    else:check(name+' actual native ARRAY accessor',f['arrayHeader']==f['expectedArrayHeader']==f['value']+16);expected='[Array]'
                    check(name+' native String value',f['converted']==expected)
                check(name+' all own String refs released',call['stringsCreated']==call['stringsReleased']==string_count)
                if readonly:continue
                check(name+' VOID/result/input cleanup',call['resultTag']==0x1415C0CC0 and call['resultCleanup']==0 and call['inputUnchanged']);r['counts']['setter']+=1
                pair=alias[3] if alias else [2,10] if kind=='STRING' else [0,10] if variant==1 else [2,0] if variant==2 else [0,0]
                record(call['after'],pair);seed=info['calls'][i];check(name+' distinct seed precedes case',seed['order']==2*i and seed['label']==('alias-seed' if alias else 'coercion-seed'))
            if not readonly:
                for i,call in enumerate(info['calls']):
                    restore=i==len(plan);check('String seed/restore clean',call['status']==call['resultCleanup']==0 and call['resultTag']==0x1415C0CC0 and call['inputUnchanged'] and call['inputPoisoned'] and call['keysCreated']==call['keysReleased']==call['stringsCreated']==call['stringsReleased']==2)
                    check('restore/seed input values',[call[k] for k in ('inputType','inputRoot')]==([names[original[0]],roots[original[1]]] if restore else ['Dorian','F#']))
                    check('restore/seed order',call['order']==(2*len(plan) if restore else 2*i));record(call['after'],original if restore else [8,6]);r['counts']['setter']+=1
        expected={'setter':0,'typed_graph':36,'conversion':72,'native_getter':4} if readonly else {'setter':130,'typed_graph':64,'conversion':128,'native_getter':134};check('actual operation counts',r['counts']==expected)
        r['status']='passed_raw_scale_coercion_input_reads' if readonly else 'passed_raw_scale_coercion_matrix'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'counts':r['counts']}))
if __name__=='__main__':main()
