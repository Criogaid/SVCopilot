"""Correct the evidenced third parameter omitted by the inherited IDA type."""
import json
from pathlib import Path
from annotate_lock_imports_ida import identity,sha
from extract_automation_interpolation_ida import BATCH

def correct(db,output):
    import idc,ida_nalt,ida_typeinf
    image,_=identity(db);out=Path(output).resolve();assert out.is_relative_to(BATCH) and not out.exists()
    gate=BATCH/'static-replay-v2/report.json';r=json.loads(gate.read_bytes());assert r['status']=='passed_automation_interpolation_static' and all(x['passed'] for x in r['checks'])
    proof=BATCH/'replay-v1/report.json';r=json.loads(proof.read_bytes());assert r['status']=='passed_raw_automation_interpolation_reads' and all(x['passed'] for x in r['checks'])
    p=BATCH/'static-v4/functions/evaluateCore.json';f=json.loads(p.read_bytes());va=int(f['va'],16);b=bytes.fromhex(f['bytes_hex']);raw=image.read_bytes()
    assert db.bytes.get_bytes_at(va,len(b))==b==raw[va-0x140000000:va-0x140000000+len(b)]
    assert idc.get_name(va)=='sub_140BE4CD0'
    before=idc.get_type(va);declaration='float __fastcall sub_140BE4CD0(void *curve, __int64 blick, int interpolation_mode);'
    out.mkdir(parents=True)
    report={'status':'prepared','va':hex(va),'before':before,'declaration':declaration,'tool_sha256':sha(Path(__file__)),'static_sha256':sha(gate),'live_sha256':sha(proof),'evidence_sha256':sha(p),
            'limits':['Effective Win64 register inputs/float32 return only; void* does not invent a full Automation struct. Live exercised indirectly through official scalar methods, not standalone core calls.']}
    target=out/'type.json';target.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    assert idc.SetType(va,declaration)
    tif=ida_typeinf.tinfo_t();assert ida_nalt.get_tinfo(tif,va);details=ida_typeinf.func_type_data_t();assert tif.get_func_details(details)
    assert len(details)==3 and [x.type.get_size() for x in details]==[8,8,4] and details.rettype.get_size()==4
    report.update(status='applied_and_readback_passed_save_required',after=idc.get_type(va),argument_sizes=[x.type.get_size() for x in details],return_size=details.rettype.get_size())
    target.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');return report

def checkpoint(db,output):
    import idc
    _,idb=identity(db);out=Path(output).resolve();assert out.is_relative_to(BATCH) and not(out/'checkpoint.json').exists()
    p=out/'type.json';r=json.loads(p.read_bytes());assert idc.get_type(int(r['va'],16))==r['after']
    result={'status':'type_saved_and_readback_passed','idb_path':str(idb),'idb_sha256':sha(idb),'type_sha256':sha(p),'after':r['after']}
    (out/'checkpoint.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');return result
