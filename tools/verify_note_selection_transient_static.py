"""Replay original Note-selection instructions and effective call signatures."""
import argparse,json,shutil,struct,re
from pathlib import Path
from extract_note_selection_transient_ida import ROOT,BATCH
from revalidate_sample_reads import sha as _sha

def sha(p):return _sha(Path(p))

RESIZE_MANIFESTS = (
    'note-selection-resize-v1/static-v1',
    'note-selection-resize-v1/grid-static-v1',
    'note-selection-resize-v1/edge-static-v1',
    'note-move-boundaries-v1/static-v1',
    'note-prepare-clear-v1/static-v1',
)

def compare_current_ida(db, output, include_resize=False, additional_manifests=()):
    """Compare complete retained bodies/tables without duplicating dumps."""
    from annotate_lock_imports_ida import identity
    image,idb=identity(db);raw=image.read_bytes();out=Path(output).resolve()
    assert out.is_relative_to(ROOT/'captures') and not out.exists();out.mkdir(parents=True)
    manifests=[BATCH/'static-v2/functions/index.json']
    if include_resize:manifests.extend(BATCH.parent/rel/'functions/index.json' for rel in RESIZE_MANIFESTS)
    manifests.extend(Path(p).resolve() for p in additional_manifests)
    rows=[];tables=[]
    for manifest_path in manifests:
        manifest=json.loads(manifest_path.read_bytes())
        for row in manifest['functions']:
            path=manifest_path.parent/(row['label']+'.json');body=json.loads(path.read_bytes())
            a,b=int(body['va'],16),int(body['end_va'],16);f=db.functions.get_at(a)
            assert f and f.start_ea==a and f.end_ea==b
            assert db.bytes.get_bytes_at(a,b-a)==raw[a-0x140000000:b-0x140000000]==bytes.fromhex(body['bytes_hex'])
            rows.append(dict(label=row['label'],input=str(path),sha256=sha(path),va=hex(a),end_va=hex(b)))
        for table in manifest.get('tables',[]):
            a=int(table['va'],16);code=bytes.fromhex(table['bytes_hex'])
            assert db.bytes.get_bytes_at(a,len(code))==raw[a-0x140000000:a-0x140000000+len(code)]==code
            tables.append(table)
    report=dict(status='passed_current_note_selection_ida',image_sha256=sha(image),idb=str(idb),
                manifests=[dict(path=str(p),sha256=sha(p)) for p in manifests],functions=rows,tables=tables)
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    (out/'verifier.py').write_bytes(Path(__file__).read_bytes())
    return dict(status=report['status'],functions=len(rows))


def verify_current_consumers(load,check):
    from revalidate_binding_string_current import tokens
    from verify_track_removal_native import function_tokens
    from audit_c_abi_ida import without_comments
    helper=load(BATCH/'helper-v3/report.json')
    check('retained native helper build',helper['status']=='passed')
    for row in helper['sources']+helper['outputs']:
        path=Path(row.get('snapshot',row['path']));check('retained native helper '+str(path),sha(path)==row['sha256'])
    for relative in ('adapter/tests/probe_selection_reads.h','adapter/tests/probe_note_selection_transient.h'):
        row=next(x for x in helper['sources'] if x['path']==relative)
        check('entire current selection caller '+relative,tokens(Path(row['snapshot']).read_text(encoding='utf8'))==tokens((ROOT/relative).read_text(encoding='utf8')))
    old_header=Path(next(x for x in helper['sources'] if x['path']=='sdk/backend/live/sv_layout.h')['snapshot'])
    current_header=ROOT/'sdk/backend/live/sv_layout.h'
    def macros(path):return dict(re.findall(r'^#define[ \t]+(SV_\w+)[ \t]+([^\r\n]+)',without_comments(path.read_text(encoding='utf8')),re.M))
    old,new=macros(old_header),macros(current_header);used=set()
    for relative in ('adapter/tests/probe_selection_reads.h','adapter/tests/probe_note_selection_transient.h'):
        used.update(re.findall(r'\bSV_\w+\b',without_comments((ROOT/relative).read_text(encoding='utf8'))))
    check('no unreviewed new host constants in callers',not ((used & new.keys())-old.keys()))
    for name in used & old.keys():check('selection used constant '+name,old[name].strip()==new.get(name,'').strip())
    for name in ('SvHostNoteSelectionPrepareFn','SvHostNoteSelectionCommitFn','SvHostNoteSelectionMoveFn'):
        def declaration(path):
            text=without_comments(path.read_text(encoding='utf8'))
            return re.search(r'typedef\s+void\s*\(\*'+name+r'\)\([^;]+;',text)[0]
        check('current direct signature '+name,tokens(declaration(old_header))==tokens(declaration(current_header)))
    base=ROOT/'captures/revalidation-20261018/factory-arity-v1/build-v2'
    build=load(base/'report.json')
    live=load(BATCH/'live-v1/report.json');owner=load(live['inputs'][0]['path'])
    check('C getter build matches actual producer DLL',next(x['sha256'] for x in build['outputs'] if x['path']=='adapter/dwmapi.dll')==owner['installed_after_sha256'])
    relative='sdk/backend/live/sv_access.c';frozen=base/'sources'/relative
    check('compiled C read source',sha(frozen)==next(x['sha256'] for x in build['sources'] if x['path']==relative))
    for name in ('sv_note_get_pitch','sv_note_get_onset','sv_note_get_duration','note_read_scalar','note_read_main'):
        check('complete current C getter '+name,function_tokens(frozen,name)==function_tokens(ROOT/relative,name))
        used.update(t for t in function_tokens(frozen,name) if t.startswith('SV_'))
    for name in used & old.keys():check('C getter used constant '+name,old[name].strip()==new.get(name,'').strip())
    old_public=Path(next(x for x in helper['sources'] if x['path']=='sdk/include/sv_sdk.h')['snapshot'])
    for name in ('sv_note_get_pitch','sv_note_get_onset','sv_note_get_duration'):
        pattern=r'\b(?:double|int64_t)\s+'+name+r'\([^;]+;'
        check('C getter public return/arguments '+name,tokens(re.search(pattern,without_comments(old_public.read_text(encoding='utf8')))[0])==tokens(re.search(pattern,without_comments((ROOT/'sdk/include/sv_sdk.h').read_text(encoding='utf8')))[0]))
    for name in ('NoteReadOperation','NoteRead'):
        def aggregate(path):return re.search(r'typedef\s+(?:enum|struct)\s*\{[^}]*\}\s*'+name+r'\s*;',without_comments(path.read_text(encoding='utf8')))[0]
        check('C getter aggregate '+name,tokens(aggregate(frozen))==tokens(aggregate(ROOT/relative)))


def verify_resize_reuse(load,check):
    """Reuse frozen independent oracles, keeping older resize callers distinct."""
    from revalidate_binding_string_current import tokens
    from audit_c_abi_ida import without_comments
    helper=load(BATCH.parent/'note-move-boundaries-v1/helper-v2/report.json')
    check('latest compiled resize/move helper',helper['status']=='passed')
    for row in helper['sources']+helper['outputs']:
        path=Path(row.get('snapshot',row['path']));check('resize helper '+str(path),sha(path)==row['sha256'])
    used=set()
    for relative in ('adapter/tests/probe_selection_reads.h','adapter/tests/probe_note_resize.h','adapter/tests/probe_note_resize_write.h'):
        row=next(x for x in helper['sources'] if x['path']==relative)
        text=(ROOT/relative).read_text(encoding='utf8')
        check('entire latest resize caller '+relative,tokens(Path(row['snapshot']).read_text(encoding='utf8'))==tokens(text))
        used.update(re.findall(r'\bSV_\w+\b',without_comments(text)))
    old_header=Path(next(x for x in helper['sources'] if x['path']=='sdk/backend/live/sv_layout.h')['snapshot'])
    current_header=ROOT/'sdk/backend/live/sv_layout.h'
    def macros(path):return dict(re.findall(r'^#define[ \t]+(SV_\w+)[ \t]+([^\r\n]+)',without_comments(path.read_text(encoding='utf8')),re.M))
    old,new=macros(old_header),macros(current_header)
    check('no new resize runtime constants',not ((used & new.keys())-old.keys()))
    for name in used & old.keys():check('resize used constant '+name,old[name].strip()==new.get(name,'').strip())
    for name in ('Prepare','Commit','Move','Resize'):
        pattern=r'typedef\s+void\s*\(\*SvHostNoteSelection'+name+r'Fn\)\([^;]+;'
        check('resize direct signature '+name,tokens(re.search(pattern,without_comments(old_header.read_text(encoding='utf8')))[0])==tokens(re.search(pattern,without_comments(current_header.read_text(encoding='utf8')))[0]))
    for relative,verifier in (
        ('note-selection-resize-v1/write-replay-v1','verify_note_resize_live.py'),
        ('note-selection-resize-v1/write-left-limit-replay-v1','verify_note_resize_live.py'),
        ('note-selection-resize-v1/write-right-limit-replay-v1','verify_note_resize_live.py'),
        ('note-prepare-clear-v1/replay-v1','verify_note_prepare_clear_live.py'),
        ('note-move-boundaries-v1/replay-v1','verify_note_move_boundaries_live.py'),
        ('note-resize-reference-v1/replay-v1','verify_note_resize_reference_live.py'),
    ):
        path=BATCH.parent/relative/'report.json';report=load(path)
        check('retained independent oracle '+relative,report['status'].startswith('passed_raw_note_') and all(x['passed'] for x in report['checks']))
        check('unchanged independent verifier '+relative,sha(path.parent/'tool.py')==sha(ROOT/'tools'/verifier))
        for row in report['inputs']:check('immutable raw oracle input '+str(row['path']),sha(row['path'])==row['sha256'])
        live_path=next(Path(x['path']) for x in report['inputs'] if Path(x['path']).name=='report.json' and 'steps' in json.loads(Path(x['path']).read_bytes()))
        live=load(live_path)
        for row in live['inputs']:
            path=Path(row['path'])
            if path.name=='report.json' and 'helper' in path.parent.name:
                producer=load(path)
                check('retained compiled producer '+str(path),producer['status']=='passed')
                for item in producer['sources']+producer['outputs']:
                    frozen=Path(item.get('snapshot',item['path']))
                    check('producer source/output '+str(frozen),sha(frozen)==item['sha256'])
        for step in live['steps']:
            query=load(step['request'])
            if query['action']=='note-resize':
                check('older resize request excludes later move mode','moveDeltas' not in query['automationWrite'])


def annotate_current_ida(db, evidence, output):
    """Apply effective ignored-return call types, preserving prior annotations."""
    import ida_funcs,idc
    evidence=Path(evidence).resolve();report=json.loads(evidence.read_bytes())
    assert report['status']=='passed_note_selection_transient_static' and all(x['passed'] for x in report['checks'])
    assert any('Resize extension reuses' in x for x in report['limits'])
    for row in report['inputs']:assert sha(row['path'])==row['sha256']
    rows=[]
    for va,args,note in (
        (0x140BFAE90,'void *selection, unsigned char flag','Snapshots selected Notes via C109B0 before optional flag1 duration=0; rebuilds separate by-value originals at +38/count+44/stride138. Originals are not getter clones or pending state.'),
        (0x140BFAD20,'void *selection','Commits selected and optional adjacent Notes through C104F0(group,index,-1,1), then clears +48/+50. Originals may remain cached after commit/history.'),
        (0x140BFA7F0,'void *selection, __int64 delta, int pitch_delta, unsigned __int64 reserved, void *reference','R9 home is overwritten before semantic read; keep fourth placeholder so actual Ref is fifth. Original-relative delta clamped to global origin using Ref+58; no pitch clamp. Optional adjacent trim uses fixed44100000 floor.'),
        (0x140BFA2C0,'void *selection, unsigned char left, int pixels, void *grid, void *reference','Signed int32 pixels divided by grid double+48, truncate to int64; selected minimum from quarter/division+5C/2. Snap global time using fifth Ref+58, then subtract offset. Optional adjacent snapshots/trim are distinct from selection originals.'),
    ):
        f=ida_funcs.get_func(va);assert f and f.start_ea==va
        before=str(db.types.get_at(va));decl='void __fastcall '+idc.get_name(va)+'('+args+');'
        db.types.apply_declaration_at(va,decl)
        text='RV20261020 build131585 note-selection-current: effective Win64 ignored-return contract (not a floating result/status API). '+note+' Complete retained bodies match current IDA/original PE in ida-complete; reuse-complete retains independent file/actual C/official/history/restore oracles. Latest compiled helper unchanged; older resize-only requests exclude later move mode. No new host run, full UI, arbitrary grid/settings/pitch or exception/lifetime proof.'
        old=ida_funcs.get_func_cmt(f,True) or ''
        if text not in old:assert ida_funcs.set_func_cmt(f,old+('\n' if old else '')+text,True)
        assert text in (ida_funcs.get_func_cmt(f,True) or '')
        rows.append(dict(va=hex(va),declaration=decl,before=before,after=str(db.types.get_at(va)),comment=text))
    out=Path(output).resolve();assert out.is_relative_to(ROOT/'captures') and not out.exists()
    out.write_text(json.dumps(dict(status='annotated',evidence=str(evidence),evidence_sha256=sha(evidence),functions=rows),indent=2)+'\n',encoding='utf8')
    return dict(status='annotated',functions=len(rows))


def main():
    from capstone import Cs,CS_ARCH_X86,CS_MODE_64
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--current-ida',type=Path,help='Require fresh complete IDA comparison and current consumer compatibility')
    p.add_argument('--with-resize',action='store_true',help='Include resize/flag1/boundary evidence; requires extended current IDA comparison')
    a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(ROOT/'captures') and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','inputs':[],'checks':[],'ranges':[],'limits':['Static non-resize Note selection; move returns ignored with reserved fourth argument and actual Ref fifth. No direct admission of UI parent controllers or arbitrary overlap/clamp inputs.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def load(p):p=Path(p).resolve();r['inputs'].append({'path':str(p),'sha256':sha(p)});return json.loads(p.read_bytes())
    try:
        index=load(BATCH/'static-v2/index.json');manifest=load(BATCH/'static-v2/functions/index.json');methods=load(BATCH/'static-v2/methods.json');image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes();check('authoritative original image',sha(ROOT/'captures/synthv-unpacked-fixed.exe')==index['input_sha256']=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3');check('current extractor',sha(ROOT/'tools/extract_note_selection_transient_ida.py')==index['tool_sha256'])
        catalogue=load(methods['catalogue'])
        check('selected catalogue entries preserved',all(catalogue.get(name)==row['table'] for name,row in methods['methods'].items()))
        fs={};tables={};md=Cs(CS_ARCH_X86,CS_MODE_64)
        for row in manifest['functions']:
            f=load(BATCH/'static-v2/functions'/(row['label']+'.json'));va=int(f['va'],16);b=bytes.fromhex(f['bytes_hex']);check('full original '+row['label'],b==image[va-0x140000000:va-0x140000000+len(b)] and va+len(b)==int(f['end_va'],16));fs[row['label']]=list(md.disasm(b,va));r['ranges'].append({'label':row['label'],'address':va,'hex':b.hex()})
        for t in manifest['tables']:
            va=int(t['va'],16);b=bytes.fromhex(t['bytes_hex']);check('original table '+hex(va),b==image[va-0x140000000:va-0x140000000+len(b)]);tables[va]=struct.unpack('<'+'Q'*(len(b)//8),b);r['ranges'].append({'label':'table '+hex(va),'address':va,'hex':b.hex()})
        def op(n,m,s):return any(i.mnemonic==m and i.op_str==s for i in fs[n])
        def has(n,s):return any(s in i.op_str for i in fs[n])
        for name,row in methods['methods'].items():
            n=name.replace('.','_');check(name+' slot2 closure/env8/BODY',tables[int(row['table'],16)][2]==int(row['entry'],16) and op(n+'_closure','add','rcx, 8') and op(n+'_closure','call',row['body']))
        check('prepare caller selection+38 and flag0',op('prepareCaller','lea','rcx, [rbx + 0x38]') and op('prepareCaller','xor','edx, edx') and op('prepareCaller','call','0x140bfae90'))
        check('prepare per Note typed group snapshot',op('prepare','call','0x140c109b0') and op('prepare','call','0x140a0b4f0'))
        check('nonzero flag changes duration78',op('prepare','xor','r15d, r15d') and op('prepare','mov','qword ptr [rdi + 0x78], r15'))
        check('separate original array38/count44/stride138',has('prepare','[rbp + 0x38]') and has('prepare','[rbp + 0x44]') and op('prepare','imul','rcx, rax, 0x138') and op('prepare','call','0x140be9440'))
        check('original array owns complete Note copies',op('prepare','call','0x14070fbe0') and op('prepare','call','0x140770c60') and op('originalAppend','imul','rcx, rcx, 0x138'))
        check('move RDX int64 and R8D int32',op('move','mov','rsi, rdx') and op('move','mov','r15d, r8d'))
        check('fifth Ref stack and ref time offset58',op('moveCaller','mov','qword ptr [rsp + 0x20], r9') and op('moveCaller','call','0x140bfa7f0') and op('move','mov','rax, qword ptr [rsp + 0x80]') and has('move','+ 0x58]'))
        entry=fs['move'][0];check('entry fourth argument home only then overwritten before reads',entry.mnemonic=='mov' and entry.op_str=='qword ptr [rsp + 0x20], r9' and next(i for i in fs['move'] if '[rsp + 0x78]' in i.op_str).op_str.startswith('qword ptr [rsp + 0x78],'))
        check('move original relative onset/pitch stores',op('move','mov','qword ptr [rdi + 0x70], rcx') and op('move','mov','dword ptr [rdi + 0x64], edx') and has('move','[rdx + rax + 0x70]') and has('move','[rdx + rax + 0x64]'))
        check('move sends host descriptor',op('move','call','0x140d9b120'))
        check('move contains optional adjacent48/50 state',has('move','[rbp + 0x48]') and has('move','[rbp + 0x50]'))
        check('commit calls actual group commit target-1/record1',op('commit','call','0x140c104f0') and has('commit','0xffffffff') and has('commit','r9b, 1'))
        check('commit optional adjacent48/50',has('commit','[rsi + 0x48]') and has('commit','[rsi + 0x50]'))
        check('pitch getter uses clone130 or canonical64',op('notePitch','mov','rax, qword ptr [rcx + 0x130]') and op('notePitch','mov','eax, dword ptr [rax + 0x64]') and op('notePitch','mov','eax, dword ptr [rcx + 0x64]'))
        for n,saved,raw in [('noteOnset','0xe8','0x38'),('noteDuration','0xf0','0x40')]:check(n+' secondary flagE0/saved/canonical',op(n,'cmp','byte ptr [rcx + 0xe0], 0') and has(n,'[rcx + '+saved+']') and has(n,'[rcx + '+raw+']'))
        check('group prepare owns Note130/time118 and pending counter2C0',has('notePrepare','+ 0x130]') and has('notePrepare','+ 0x118]') and has('notePrepare','+ 0x2c0]'))
        check('group commit closes clone/time/counter',has('noteCommit','+ 0x130]') and has('noteCommit','+ 0x118]') and has('noteCommit','+ 0x2c0]'))
        check('official unfinished selected Note flag',has('unfinished','+ 0x118]'))
        check('bounded loaded ranges',0<len(r['ranges'])<=64 and len({x['address'] for x in r['ranges']})==len(r['ranges']))
        if a.current_ida:
            current=load(a.current_ida)
            check('fresh authoritative IDA comparison',current['status']=='passed_current_note_selection_ida' and current['image_sha256']==index['input_sha256'] and Path(current['idb'])==ROOT/'captures/synthv-unpacked-fixed.exe.i64')
            paths=[BATCH/'static-v2/functions/index.json']
            if a.with_resize:paths.extend(BATCH.parent/rel/'functions/index.json' for rel in RESIZE_MANIFESTS)
            check('original manifest set',{Path(x['path']) for x in current['manifests']}==set(paths))
            for row in current['manifests']:check('original manifest identity',sha(row['path'])==row['sha256'])
            expected={str(path.parent/(row['label']+'.json')) for path in paths for row in load(path)['functions']}
            check('complete original function set',{row['input'] for row in current['functions']}==expected and len(current['functions'])==len(expected))
            for row in current['functions']:check('current whole function '+row['label'],sha(row['input'])==row['sha256'])
            verify_current_consumers(load,check)
            if a.with_resize:
                verify_resize_reuse(load,check)
                r['limits'].append('Resize extension reuses original fixed-grid/flag0/flag1/ref-offset/move-boundary raw oracles. Latest entire helper matches; earlier resize-only helper differs by later move mode, with its original requests excluding that mode. No full UI, arbitrary grid/settings/invalid pitch or new C API claim.')
            r['limits'].append('Current complete callers/read getters and selected ABI match retained compiled sources. Existing shared thunk protection/NULL fixes remain separate evidence; no new native run.')
        check('resize extension has current IDA evidence',not a.with_resize or a.current_ida is not None)
        r['status']='passed_note_selection_transient_static'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'ranges':len(r['ranges'])}))
if __name__=='__main__':main()
