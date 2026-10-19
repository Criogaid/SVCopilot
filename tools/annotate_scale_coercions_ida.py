"""Append scoped field coercion evidence; save and readback through IDA MCP."""
import json
from pathlib import Path
from annotate_lock_imports_ida import identity,sha
ROOT=Path(__file__).resolve().parents[1];BATCH=ROOT/'captures/revalidation-20261018/scale-coercions-v1'
def annotate(db,output):
    image,_=identity(db);raw=image.read_bytes();out=Path(output).resolve();assert out.is_relative_to(BATCH) and not out.exists()
    for folder,status,count in (('static-replay-v1','passed_scale_coercion_static',72),('reads-replay-v1','passed_raw_scale_coercion_input_reads',643),('replay-v1','passed_raw_scale_coercion_matrix',1938)):
        gate=json.loads((BATCH/folder/'report.json').read_bytes());assert gate['status']==status and len(gate['checks'])==count and all(v['passed'] for v in gate['checks'])
        for row in gate['inputs']:assert sha(Path(row['path']))==row['sha256']
    facts={
      'setter':'SCOPED LIVE130 VOID calls on library and main-reference targets;64 typed/alias tests each '
               'follow distinct Dorian/F# seed. All8 valid field tags(metadata0A=0) convert through String slot28, '
               'not strict String-only. Fixed NUMBER/INT64/DOUBLE/BOOL/VOID/OBJECT/ARRAY fields become unknown '
               'or empty text and parser enum0; anchor String field remains effective. Case normalization and '
               '10 fixed alias/spacing/Unicode cases checked. 134 owned getters; before/after complete model, '
               'Note attrs and transaction count/cursor/stamps preserved; native clean sample reopen. '
               'No malformed root/pointee,arbitrary grammar/alias/nonfinite,OOM or observer/audio proof.',
      'typeParser':'INDIRECT LIVE nAtUrAlMiNoR->NaturalMinor; Natural Minor,leading/trailing spaces and '
                   'specific CJK type input fall backMajor. NonString fields first stringify via actual '
                   'tag slots then fall back0,not type rejection. Anchored root A# retained. No universal '
                   'Unicode normalization,arbitrary grammar,standalone parser ABI or refcount trace.',
      'rootParser':'INDIRECT LIVE fixed g#,Db,F with Unicode U+266F,leading/trailing G# forms fall backC; '
                   'HarmonicMinor type retained. Valid A# anchor retained when type is coerced. '
                   'No assertion of all root aliases/normalization or standalone parser signature.',
      'normalizer':'INDIRECT LIVE mixed ASCII case nAtUrAlMiNoR recognized; whitespace is not stripped '
                   'for tested leading/interior/trailing forms. Specific CJK input falls backMajor; '
                   'not all Unicode/casefold/locale or standalone entry ABI proof.',
      'rootCompare':'STATIC exact decoded UTF8 scalar compare without normalization. INDIRECT LIVE '
                    'canonical A# accepted; lower g#,flat Db,Unicode sharp and spaced G# do not match '
                    'the canonical root vector. No standalone entry/register tracing.',
      'STRINGString':'DIRECT LIVE116 recorded conversions from fixed controls/anchors/text aliases: '
                     'out/RAX==out,UTF8 text exact,owned output reference released,caller graph unchanged. '
                     'STATIC retains source text except singleton. No per-atomic/free or arbitrary String proof.',
      'NUMBERString':'DIRECT LIVE12 recorded outputs42/-7,source low32 int payload exact,out/RAX==out, '
                     'output ref released. Same fixed tags accepted as setScale fields and parse enum0. '
                     'No arbitrary int boundary/locale or formatter helper standalone signature proof.',
      'INT64String':'DIRECT LIVE12 recorded outputs-4294967297/+4294967297 exact decimal without plus '
                    'character,source full64 payload. STATIC qword read distinguishes NUMBER dword. '
                    'out/RAX==out,output ref released,graph unchanged. No toDouble or arbitrary overflow proof.',
      'DOUBLEString':'DIRECT LIVE12 recorded0.5/-0.25 outputs exact,out/RAX==out; STATIC reads source '
                     'qword toXMM1 then format helper withR8D0. Output ref released. Finite fixed values '
                     'only; no NaN/infinity/rounding/subnormal/locale or direct helper ABI proof.',
      'BOOLString':'DIRECT LIVE12 recorded lowbyte1/0 ->text1/0,out/RAX==out,released. STATIC '
                   'setne byte then add30h. Not texttrue/false; no noncanonical BOOL payload proof.',
      'VOIDString':'DIRECT LIVE12 recorded empty text,out/RAX==out,release call completed. STATIC '
                   'returns empty singleton and ignores value slot. Caller uses common two-input '
                   'String-dispatch contract; no extra argument consumed or heap-free claim.',
      'OBJECTString':'DIRECT LIVE12 recorded valid typed nested empty DynamicObjects ->Object 0x '
                     'plus low32 hex; input objects live below4GiB here. STATIC dword read/hex loop '
                     'establishes truncating implementation; high-bit counterexample NOT live tested. '
                     'Output owns separate String ref/released. No arbitrary object/pointee/lifetime proof.',
      'ARRAYString':'DIRECT LIVE12 recorded real borrowed empty Array objects(accessor RTTI verified) '
                    '->literal[Array],out/RAX==out,release completed. STATIC ignores value slot,does '
                    'not serialize elements. No array copy/cleanup/escape or arbitrary nested contents proof.'}
    rows=[]
    for label,fact in facts.items():
        data=json.loads((BATCH/'static-v1'/(label+'.json')).read_bytes());va,end=int(data['va'],16),int(data['end_va'],16)
        assert db.bytes.get_bytes_at(va,end-va)==bytes.fromhex(data['bytes_hex'])==raw[va-0x140000000:end-0x140000000]
        f=db.functions.get_at(va);before=db.functions.get_comment(f,True) or ''
        note='RV20261019 build131585 scale-coercions-v1 static72/read643/write1938: '+fact+' PID66412/FILETIME134368673029754368 GUI86872. Main Group means main-reference target,not physical Group embedding.'
        after=before if note in before else (before+'\n'+note).strip();rows.append({'va':hex(va),'before':before,'after':after})
    out.mkdir(parents=True);(out/'annotations.json').write_text(json.dumps({'rows':rows,'tool_sha256':sha(Path(__file__))},indent=2)+'\n',encoding='utf-8')
    for row in rows:
        f=db.functions.get_at(int(row['va'],16));assert db.functions.set_comment(f,row['after'],True);assert db.functions.get_comment(f,True)==row['after']
    return {'appended':len(rows),'save_required':True}
def checkpoint(db,output):
    image,idb=identity(db);out=Path(output).resolve();p=out/'annotations.json';assert out.is_relative_to(BATCH) and not (out/'checkpoint.json').exists()
    rows=json.loads(p.read_bytes())['rows']
    for row in rows:assert db.functions.get_comment(db.functions.get_at(int(row['va'],16)),True)==row['after']
    r={'status':'saved_and_readback_passed','readback':len(rows),'idb_path':str(idb),'idb_sha256':sha(idb),'notes_sha256':sha(p),'input_sha256':sha(image)}
    (out/'checkpoint.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');return r
