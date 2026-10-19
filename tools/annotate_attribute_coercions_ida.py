"""Append fixed coercion evidence; save via MCP then read back all notes."""
import json
from pathlib import Path
from annotate_lock_imports_ida import identity, sha
from annotate_note_attributes_live_ida import checkpoint

ROOT=Path(__file__).resolve().parents[1];BATCH=ROOT/'captures/revalidation-20261018/note-attributes-v1'


def annotate(db,output):
    image,_=identity(db);raw=image.read_bytes();out=Path(output).resolve()
    assert out.is_relative_to(BATCH) and not out.exists()
    gate_path=BATCH/'coercions-replay-v1/report.json';gate=json.loads(gate_path.read_bytes())
    assert gate['status']=='passed_raw_attribute_coercion_matrix' and len(gate['checks'])==958 and all(v['passed'] for v in gate['checks'])
    for row in gate['inputs']:assert sha(Path(row['path']))==row['sha256']
    notes={'setter':'SCOPED LIVE5 official setters/10 C history/16 getter reads. Fixed typed fields '
           'convert top8 to[-7,1,-.625,0,9,0,2.75,.5],String yes->muted1,NUMBER0->even0,NUMBER42 '
           '->language owned String42,VOID->empty phoneset. Strings persist after own input release/poison. '
           'Nonarray BOOL phonemes preserves2 and full history; mixed NUMBER+object yields1 record '
           '(NaN,NaN,NaN,1;word4=0); NUMBER+VOID array clears2->0. Changes undo/redo/undo,seed undo '
           'and final native sample reopen restore file baseline/clean history.',
           'numberDouble':'double(const value-slot*),RCX; signed int32 load->double XMM0. Fixed -7,9,-2,2 '
           'admission plus actual attributes setter/history match; not arbitrary integer boundary proof.',
           'boolDouble':'double(const value-slot*),RCX; tests low byte, yields0/1 in XMM0. Both fixed true/false '
           'conversion and attributes setter/history observed; not arbitrary noncanonical bool-byte proof.',
           'stringDouble':'double(const value-slot*),RCX; copies native String pointer into local cell then '
           'calls804DE0 parser; borrowed input String unchanged. Fixed -.625,2.75,.25,.375 admitted '
           'and actual setter/history match; no universal parser grammar/locale/overflow proof.',
           'voidDouble':'double(const value-slot*) returns0 in XMM0. Fixed VOID fields convert0 in '
           'admission and actual scalar/phoneme setter/history. This does not legitimize malformed tags.',
           'numberBool':'uint8(const value-slot*),RCX; dword nonzero->AL. Fixed NUMBER0 ->false admitted '
           'and actual evenSyllableDuration setter/history verified; other values not newly live-proven.',
           'stringBool':'uint8(const value-slot*),RCX. Original true/yes keyword bytes and compare calls '
           'captured; fixed native String yes ->true in admission and actual muted setter/history. '
           'No universal numeric/text/language conversion claim.',
           'numberString':'String*out(String*out,const value-slot*),RCX/RDX. Reads signed32; F0D3F0 '
           'formats and7FCED0 owns span allocation via9E5C38->9E5710. Fixed42 ->owned42 in admission; '
           'actual setter owns stored String after borrowed graph release/poison and across undo/redo. '
           'No per-atomic/free or allocation-failure trace.',
           'voidString':'String*out(String*out,const value-slot*): stores empty singleton1418AD780 '
           'and returns output RCX/RAX. Fixed VOID ->empty in admission and actual phoneset setter/history; '
           'output cleanup follows verified String release, no arbitrary zero-pointer input claim.',
           'nullObject':'STATIC exact XOR EAX,EAX;RET, used by NUMBER/BOOL/VOID tags object slot38. '
           'INDIRECT LIVE mixed/filtered phoneme arrays skip nonobject elements and preserve/change '
           'counts as expected, not an entry/register trace or arbitrary cast compatibility proof.'}
    rows=[]
    for label,note in notes.items():
        fdata=json.loads((BATCH/'coercions-static-v2'/(label+'.json')).read_bytes());va,end=int(fdata['va'],16),int(fdata['end_va'],16)
        assert db.bytes.get_bytes_at(va,end-va)==bytes.fromhex(fdata['bytes_hex'])==raw[va-0x140000000:end-0x140000000]
        f=db.functions.get_at(va);before=db.functions.get_comment(f,True) or ''
        addition='RV20261019 build131585 note-attributes-v1/coercions-static-replay-v3(75),admission-replay-v1(376),coercions-replay-v1(958): '+note+' PID66412/FILETIME134368673029754368. Fixed attached Note only; pending/temporary,per-observer callbacks and audio unverified.'
        after=before if addition in before else (before+'\n'+addition).strip();rows.append({'va':hex(va),'before':before,'after':after})
    out.mkdir(parents=True);(out/'annotations.json').write_text(json.dumps({'rows':rows,'gate':str(gate_path),'gate_sha256':sha(gate_path),'tool_sha256':sha(Path(__file__))},indent=2)+'\n',encoding='utf-8')
    for row in rows:
        f=db.functions.get_at(int(row['va'],16));assert db.functions.set_comment(f,row['after'],True);assert db.functions.get_comment(f,True)==row['after']
    return {'appended':len(rows),'save_required':True}
