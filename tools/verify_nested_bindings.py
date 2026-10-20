"""Replay nested-registration corrections and their read-only native/Lua proof.

capture_types(db, NEW_output) runs in authoritative IDA. main is offline: it
does not launch the host, invoke Lua, change history, or edit generated inputs.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess

from annotate_lock_imports_ida import identity
from extract_nested_bindings_ida import FIX_INDEX, NO_INDEX, REGISTRARS, SHARED_TABLES, verify_absence
from generate_thunk_catalogue import render
from audit_c_abi_ida import without_comments

ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261020/nested-bindings'
SCRIPTABLE_CLASSES=frozenset(('Note','NoteGroup','NoteGroupReference','Automation',
    'PitchControlPoint','PitchControlCurve','Track','TrackMixer','RetakeList','TimeAxis','Project'))


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def capture_types(db,output):
    import ida_bytes
    import idautils
    import idc
    image,idb=identity(db);raw=image.read_bytes();base=0x140000000
    out=Path(output).resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True)
    ranges={}
    def take(va,n):
        code=ida_bytes.get_bytes(va,n);assert code==raw[va-base:va-base+n]
        ranges[hex(va)]={'va':hex(va),'bytes_hex':code.hex()};return code
    # Link the concrete RTTI target to its following registrar call, using the
    # complete wrapper already captured in static-v1, rather than IDA names.
    targets={};last=None
    for a in idautils.FuncItems(0x140BCE860):
        if idc.print_insn_mnem(a)=='lea' and idc.print_operand(a,0)=='r9':last=idc.get_operand_value(a,1)
        if idc.print_insn_mnem(a)=='call':
            for cls in SCRIPTABLE_CLASSES:
                if idc.get_operand_value(a,0)==REGISTRARS[cls]:targets[cls]={'td':last,'call':a}
    assert targets.keys()==SCRIPTABLE_CLASSES
    types={}
    for cls,target in sorted(targets.items()):
        td=target['td'];needle=struct.pack('<I',td-base);pos=0;locators=[]
        while True:
            pos=raw.find(needle,pos)
            if pos<0:break
            start=pos-12;pos+=1
            if start<0 or start+24>len(raw):continue
            cv=struct.unpack_from('<6I',raw,start)
            if cv[0]==1 and cv[1]==cv[2]==0 and cv[5]==start:locators.append(start+base)
        assert len(locators)==1,(cls,locators)
        col=locators[0];cv=struct.unpack('<6I',take(col,24));chd=base+cv[4]
        ch=struct.unpack('<4I',take(chd,16));assert 0<ch[2]<64
        ba=base+ch[3];array=take(ba,ch[2]*4);bases=[]
        for i in range(ch[2]):
            va=base+struct.unpack_from('<I',array,4*i)[0]
            r=struct.unpack('<IIiiiII',take(va,28));btd=base+r[0]
            name=ida_bytes.get_strlit_contents(btd+16,-1,0);assert name
            take(btd,16+len(name)+1)
            bases.append({'type_descriptor':hex(btd),'name':name.decode(),'mdisp':r[2],'pdisp':r[3],'vdisp':r[4]})
        expected='.?AVyuUMGm0q6X4Q4eCmhC3XxsdU@@' if cls=='Project' else '.?AVtQmD8C4p5Z6MV5LEJNx53e@@'
        match=[b for b in bases if b['name']==expected];assert len(match)==1
        adjustment=8 if cls in ('PitchControlPoint','PitchControlCurve') else 0
        assert (match[0]['mdisp'],match[0]['pdisp'],match[0]['vdisp'])==(adjustment,-1,0)
        types[cls]={'target_type':hex(td),'wrapper_register_call':hex(target['call']),
                    'col':hex(col),'bases':bases,'scriptable_base_adjustment':adjustment,
                    'metadata_from_scriptable_base':0x40 if cls=='Project' else 0x30}
    report={'status':'passed_nested_scriptable_hierarchies','input_sha256':sha(image),
            'idb_path':str(idb),'tool_sha256':sha(__file__),'types':types,'ranges':list(ranges.values()),
            'limits':['Static RTTI membership/adjustment, not lifetime, live metadata/history or callable raw core acceptance.']}
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    (out/'tool.py').write_bytes(Path(__file__).read_bytes())
    return {'status':report['status'],'types':len(types),'ranges':len(ranges)}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True)
    (out/'tool.py').write_bytes(Path(__file__).read_bytes())
    result={'status':'incomplete','inputs':{},'checks':[],'limits':[
        'Only Mixer/Retake concrete index dispatch and eight official method absences newly live-verified.',
        'Shared metadata methods have static validation/ownership/registration evidence; no new live write/history acceptance.',
        'Abstract class names are catalogue aliases, not separately registered concrete classes.']}
    def check(label,value):
        result['checks'].append({'label':label,'passed':bool(value)});assert value,label
    def load(path):
        path=Path(path);result['inputs'][str(path.resolve())]=sha(path)
        return json.loads(path.read_bytes().rstrip(b'\0'))
    def original(va,code):
        a=int(va,16)-0x140000000;return image[a:a+len(code)//2].hex()==code
    try:
        image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
        check('target image',hashlib.sha256(image).hexdigest()=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        static=load(BATCH/'static-v1/functions/index.json')
        for row in static['functions']:
            body=load(BATCH/'static-v1/functions'/(row['label']+'.json'))
            check('complete function '+row['label'],original(body['va'],body['bytes_hex']) and int(body['end_va'],16)-int(body['va'],16)==len(body['bytes_hex'])//2)
        for row in static['tables']:check('closure table '+row['va'],original(row['va'],row['bytes_hex']))
        extracted=load(BATCH/'static-v1/registrations.json')
        for name in extracted['absent_methods']:verify_absence(extracted,name,ROOT/'captures/synthv-unpacked-fixed.exe')
        # A corrupted proof must never authorize silently deleting an entry.
        corrupt=json.loads(json.dumps(extracted));name=next(iter(corrupt['absent_methods']))
        corrupt['absent_methods'][name]['functions'][0]['bytes_hex']='00'
        rejected=False
        try:verify_absence(corrupt,name,ROOT/'captures/synthv-unpacked-fixed.exe')
        except AssertionError:rejected=True
        check('negative proof byte mismatch rejected',rejected)
        types=load(BATCH/'types-v1/report.json')
        check('eleven concrete scriptable classes',types['status']=='passed_nested_scriptable_hierarchies' and types['types'].keys()==SCRIPTABLE_CLASSES)
        for row in types['ranges']:check('RTTI bytes '+row['va'],original(row['va'],row['bytes_hex']))
        maps={k:load(ROOT/'captures'/('thunk-'+k+'.json')) for k in ('tables','arities','returns')}
        check('generated C exact',render(maps['tables'],maps['arities'],maps['returns'])==(ROOT/'sdk/backend/live/sv_thunk_tables.c').read_text(encoding='utf8'))
        for cls in NO_INDEX:check('absent catalogue '+cls,cls+'.getIndexInParent' not in maps['tables'])
        for cls in FIX_INDEX:check('correct generic closure '+cls,int(maps['tables'][cls+'.getIndexInParent'],16)==SHARED_TABLES['getIndexInParent'])
        check('Ref override preserved',int(maps['tables']['NoteGroupReference.getIndexInParent'],16)==SHARED_TABLES['refIndex'])
        for name,table in maps['tables'].items():
            cls,method=name.split('.')
            if method not in SHARED_TABLES:continue
            expected=SHARED_TABLES['refIndex'] if name=='NoteGroupReference.getIndexInParent' else SHARED_TABLES[method]
            check('shared alias table '+name,int(table,16)==expected)
            check('shared alias arity '+name,maps['arities'][name]==(2 if method=='setScriptData' else 1 if method in ('getScriptData','removeScriptData','hasScriptData') else 0))
            if method.endswith('ScriptData') or method=='getScriptDataKeys':
                check('scriptable receiver '+name,cls in SCRIPTABLE_CLASSES or cls=='ScriptableNestedObject')
        # Exhaustively compare the three generated inputs against the actual
        # pre-fix commit, retaining removed aliases as disproved evidence.
        delta=load(BATCH/'catalogue-v1/report.json')
        milestone={k:load(BATCH/'catalogue-v1'/('thunk-'+k+'.json')) for k in maps}
        for kind,data in maps.items():
            old=json.loads(subprocess.check_output(['git','show','717bf14:captures/thunk-'+kind+'.json'],cwd=ROOT))
            for name in delta['removals']:old.pop(name,None)
            if kind=='tables':
                for name,row in delta['table_corrections'].items():old[name]=row['after']
            check('only reviewed original '+kind+' changes',old==milestone[kind])
            # Later independent catalogue repairs do not invalidate these
            # consumed shared closures, arities or returned handle classes.
            names={n for n in milestone['tables'] if n.rsplit('.',1)[1] in SHARED_TABLES}
            check('current shared '+kind+' projection preserved',all(data.get(n)==milestone[kind].get(n) for n in names))
        for folder,wanted in (('live-before-verified','observed_old_inherited_index_errors'),('live-after','passed_nested_index_catalogue_and_official_lua')):
            live=load(BATCH/folder/'report.json')
            check(folder+' completed/restored',live['status']==wanted and live['restored'] and not live['pending_remote_completion'] and all(x['passed'] for x in live['checks']))
            baseline=load(BATCH/folder/'nested-baseline-native.json')['after']
            final=load(BATCH/folder/'nested-final-native.json')['after']
            check(folder+' full read-only snapshot',baseline==final and not final['sessionActive'])
            check(folder+' clean history',final['history']['count']==final['history']['cursor']==0 and not final['history']['stampMismatch'])
            oracle=load(BATCH/folder/'nested-official-oracle-native.json')
            check(folder+' actual native eval status',oracle['status']==oracle['cleanupStatus']==oracle['setupStatus']==0)
            check(folder+' independent official Lua',(BATCH/folder/'official-lua.txt').read_text(encoding='utf8')=='m=1\nr=1\nok')
            for step in live['steps']:
                request=load(step['request']);actual=load(step['output'])
                check(folder+' native terminal',step['driver_exit']==0 and 'run terminal 0\n' in step['driver_stdout'] and step['driver_stdout'].endswith('unload terminal 1\n'))
                check(folder+' loaded code',all(r['match'] for r in actual['loadedByteChecks']) and [r['actualHex'] for r in actual['loadedByteChecks']]==[r['hex'] for r in request['ranges']])
            for row in live['inputs']:check(folder+' retained input',sha(row['path'])==row['sha256'])
        build=load(BATCH/'build-v1/report.json')
        check('SDK/adapter builds and offline regressions',build['status']=='passed_sdk_and_adapter_builds_sources_frozen' and all(x['exit']==0 for x in build['commands']))
        for row in build['outputs']:check('built artifact '+row['path'],sha(BATCH/'build-v1/outputs'/row['path'])==row['sha256'])
        for row in build['sources']:
            name=row['path']
            if not name.startswith('sdk/') or '/tests/' in name or name.endswith('sv_thunk_tables.c'):continue
            frozen=BATCH/'build-v1/sources'/name
            check('original compiled source '+name,sha(frozen)==row['sha256'])
            check('current shared compiled code '+name,without_comments((ROOT/name).read_text(encoding='utf8')).split()==without_comments(frozen.read_text(encoding='utf8')).split())
        result['status']='passed_nested_registration_and_readonly_lua_replay'
    except Exception as exc:result.update(status='failed',failure=repr(exc));raise
    finally:(out/'report.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    print(json.dumps({'status':result['status'],'checks':len(result['checks'])}))


if __name__=='__main__':main()
