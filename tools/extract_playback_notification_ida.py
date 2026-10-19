"""Capture seek-event RTTI and its static consumers through authoritative IDA."""
from pathlib import Path
import hashlib
import json
import struct
from audit_c_abi_ida import capture_functions

ROOT=Path(__file__).resolve().parents[1]

def capture_observation_layout(db, output):
    """Read-only table/COL identities supporting bounded GUI snapshots."""
    import ida_bytes
    out=Path(output).resolve()
    assert not out.exists() and out.is_relative_to(ROOT/'captures')
    raw=Path(db.path).read_bytes()
    assert Path(db.path).resolve()==ROOT/'captures/synthv-unpacked-fixed.exe'
    assert hashlib.sha256(raw).hexdigest()==db.sha256
    regions=[];tables=[]
    for label,table in (('main_listener',0x14158DC40),('ui_listener',0x1415B6E78)):
        col=ida_bytes.get_qword(table-8)
        values=struct.unpack('<6I',ida_bytes.get_bytes(col,24))
        assert values[0]==1 and 0x140000000+values[5]==col
        tables.append({'label':label,'table':table,'locator':col,'complete_offset':values[1],
                       'type_descriptor':0x140000000+values[3],
                       'callback':ida_bytes.get_qword(table+8)})
        for kind,va,length in (('table',table-8,24),('locator',col,24)):
            data=ida_bytes.get_bytes(va,length)
            assert data==raw[va-0x140000000:va-0x140000000+length]
            regions.append({'label':label+'_'+kind,'address':va,'hex':data.hex()})
    sources=[]
    for relative in ('notification-static-v3/eventConsumer_140a80b10.json',
                     'notification-static-v3/eventConsumer_140dab1f0.json',
                     'notification-event-fields-v1/seekScrollConsumer.json',
                     'notification-static-v2/consumerUpdateCCDA90.json',
                     'notification-static-v3/dispatchOperation.json'):
        path=out.parent/relative
        sources.append({'path':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
    report={'input_sha256':db.sha256,'tables':tables,'regions':regions,'sources':sources,
            'lists':[0x14191DB58,0x14191DB40,0x14191DB88],
            'fields':{'document_seek_blick':0x2778,'ui_listener_time_display':0x50,
                      'time_display_playback':0x138,'time_display_cache':0x1FA0,'time_display_cache_bytes':56},
            'limits':['STATIC diagnostic fields only; not allocation sizes, standalone calls, stale-pointer or actual event-delivery proof.']}
    out.mkdir(parents=True);(out/'extractor.py').write_bytes(Path(__file__).read_bytes())
    (out/'layout.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    return {'tables':tables,'regions':len(regions)}

def repair_merged_consumer(db, output):
    """Correct one proven IDA merge; runtime/unwind bytes and old state retained."""
    import ida_bytes
    import ida_funcs
    import idautils
    import idc
    out=Path(output).resolve()
    assert not out.exists() and out.is_relative_to(ROOT/'captures')
    raw=Path(db.path).read_bytes()
    assert Path(db.path).resolve()==ROOT/'captures/synthv-unpacked-fixed.exe'
    assert hashlib.sha256(raw).hexdigest()==db.sha256
    nt=struct.unpack_from('<I',raw,0x3c)[0]
    assert raw[nt:nt+4]==b'PE\0\0' and struct.unpack_from('<H',raw,nt+24)[0]==0x20b
    pdata,size=struct.unpack_from('<II',raw,nt+24+112+3*8)
    assert size%12==0
    selected=[]
    for offset in range(pdata,pdata+size,12):
        start,end,unwind=struct.unpack_from('<III',raw,offset)
        if 0xCCDC30<=start<0xCCDF75:
            header=raw[unwind:unwind+4]
            flags=header[0]>>3
            assert header[0]&7==1 and not flags&4 # independent, no CHAININFO
            selected.append({'start':start+0x140000000,'end':end+0x140000000,
                             'pdata_va':hex(offset+0x140000000),'pdata_hex':raw[offset:offset+12].hex(),
                             'unwind_va':hex(unwind+0x140000000),'unwind_header_hex':header.hex(),'flags':flags})
    assert [(r['start'],r['end']) for r in selected]==[
        (0x140CCDC30,0x140CCDC7B),(0x140CCDC90,0x140CCDCF1),
        (0x140CCDD10,0x140CCDD9A),(0x140CCDDA0,0x140CCDED2),(0x140CCDEE0,0x140CCDF75)]
    original=ida_funcs.get_func(0x140CCDDA0)
    assert original and (original.start_ea,original.end_ea)==(selected[0]['start'],selected[-1]['end'])
    before={'start':hex(original.start_ea),'end':hex(original.end_ea),
            'name':idc.get_func_name(original.start_ea),
            'repeatable_comment':ida_funcs.get_func_cmt(original,True) or '',
            'comment':ida_funcs.get_func_cmt(original,False) or '',
            'type':idc.get_type(original.start_ea),
            'bytes_hex':ida_bytes.get_bytes(original.start_ea,original.end_ea-original.start_ea).hex()}
    report={'status':'admitted_before_repair','input_sha256':db.sha256,'before':before,
            'pdata_directory':{'va':hex(pdata+0x140000000),'size':size},'functions':selected,
            'limits':['Analysis boundaries only; no changed code bytes, live calls or caller-facing ABI implementation.']}
    out.mkdir(parents=True)
    (out/'tool.py').write_bytes(Path(__file__).read_bytes())
    def save():(out/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    save()
    assert bytes.fromhex(before['bytes_hex'])==raw[selected[0]['start']-0x140000000:selected[-1]['end']-0x140000000]
    assert ida_funcs.set_func_end(original.start_ea,selected[0]['end'])
    for row in selected[1:]:assert ida_funcs.add_func(row['start'],row['end'])
    for row in selected:
        function=ida_funcs.get_func(row['start'])
        assert function and (function.start_ea,function.end_ea)==(row['start'],row['end'])
        assert all(row['start']<=ea<row['end'] for ea in idautils.FuncItems(function.start_ea))
        row['name']=idc.get_func_name(function.start_ea)
    # Existing comments/type at first function are retained; new fact is appended.
    first=ida_funcs.get_func(selected[0]['start'])
    assert (ida_funcs.get_func_cmt(first,True) or '')==before['repeatable_comment']
    assert (ida_funcs.get_func_cmt(first,False) or '')==before['comment']
    note=('RV20261019 STATIC build131585: corrected former merged range CCDC30..CCDF75 '
          'into five independent runtime-function/unwind roots; seek-event consumer is CCDDA0, '
          'not CCDC30. Evidence playback-v1/notification-boundaries-v1/report.json; '
          'other CHAININFO unwind segments were not split. Code bytes unchanged.')
    ida_funcs.set_func_cmt(first,(before['repeatable_comment']+'\n'+note).strip(),True)
    assert ida_bytes.get_bytes(selected[0]['start'],selected[-1]['end']-selected[0]['start']).hex()==before['bytes_hex']
    report['status']='repaired_analysis_only_save_pending'
    save()
    return {'status':report['status'],'functions':len(selected)}


def checkpoint_repair(db, output):
    import ida_bytes
    import ida_funcs
    import ida_loader
    out=Path(output).resolve()
    assert out.is_relative_to(ROOT/'captures') and not out.exists()
    report=json.loads((out.parent/'notification-boundaries-v1/report.json').read_bytes())
    rows=[]
    for row in report['functions']:
        f=ida_funcs.get_func(row['start'])
        assert f and (f.start_ea,f.end_ea)==(row['start'],row['end'])
        rows.append({'start':hex(f.start_ea),'end':hex(f.end_ea)})
    original=report['before']
    assert ida_bytes.get_bytes(int(original['start'],16),int(original['end'],16)-int(original['start'],16)).hex()==original['bytes_hex']
    idb=Path(ida_loader.get_path(ida_loader.PATH_TYPE_IDB)).resolve()
    assert idb==ROOT/'captures/synthv-unpacked-fixed.exe.i64'
    result={'status':'saved_analysis_boundaries_readback_passed','functions':rows,
            'input_sha256':db.sha256,'idb_path':str(idb),'idb_sha256':hashlib.sha256(idb.read_bytes()).hexdigest()}
    out.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    return result

def capture(db, output):
    import ida_bytes
    import ida_funcs
    import idautils
    import idc
    table=0x14158F898
    locator=ida_bytes.get_qword(table-8)
    col=struct.unpack('<6I',ida_bytes.get_bytes(locator,24))
    assert col[0]==1 and col[1]==col[2]==0 and 0x140000000+col[5]==locator
    descriptor=0x140000000+col[3]
    hierarchy=0x140000000+col[4]
    name=bytes(ida_bytes.get_strlit_contents(descriptor+16,-1,0))
    targets={'seekBody':0x140B94F90,'notifyNested':0x140D9B120,
             'nestedPath':0x140D9A550,'dispatchOperation':0x140D99CE0,
             'seekEventDestroy':ida_bytes.get_qword(table)}
    refs=[]
    for ref in idautils.XrefsTo(descriptor):
        function=ida_funcs.get_func(ref.frm)
        if not function:continue
        assert idc.print_insn_mnem(ref.frm)=='lea' and idc.print_operand(ref.frm,0)=='r9'
        label='eventConsumer_'+format(function.start_ea,'x')
        targets[label]=function.start_ea
        refs.append({'site':hex(ref.frm),'function':hex(function.start_ea),
                     'instruction':idc.generate_disasm_line(ref.frm,0)})
    # Two slots are a bounded event prefix, never a claim of complete vtable extent.
    result=capture_functions(db,output,targets,{table:2})
    out=Path(output).resolve()
    raw=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
    regions=[]
    for label,ea,length in (('table_with_locator',table-8,24),('complete_object_locator',locator,24),
                            ('type_descriptor',descriptor,16+len(name)+1),('hierarchy',hierarchy,16)):
        body=ida_bytes.get_bytes(ea,length)
        assert body==raw[ea-0x140000000:ea-0x140000000+length]
        regions.append({'label':label,'va':hex(ea),'bytes_hex':body.hex()})
    evidence={'table':hex(table),'locator':hex(locator),'descriptor':hex(descriptor),
              'hierarchy':hex(hierarchy),'type_name':name.decode('ascii'),'consumer_references':refs,
              'regions':regions,'input_sha256':db.sha256,
              'limits':['Static event type/consumers only; no callback execution, UI painting, registry completeness or new live seek proof.']}
    nt=struct.unpack_from('<I',raw,0x3c)[0]
    pdata,size=struct.unpack_from('<II',raw,nt+24+112+3*8)
    assert size%12==0
    evidence['runtime_functions']=[]
    for offset in range(pdata,pdata+size,12):
        start,end,unwind=struct.unpack_from('<III',raw,offset)
        if not any(ea<=start+0x140000000<ida_funcs.get_func(ea).end_ea for ea in targets.values()):continue
        header=raw[unwind:unwind+4];flags=header[0]>>3
        length=((4+header[2]*2+3)&~3)+(12 if flags&4 else 4 if flags&3 else 0)
        chain=struct.unpack_from('<III',raw,unwind+length-12) if flags&4 else None
        evidence['runtime_functions'].append({'start':hex(start+0x140000000),'end':hex(end+0x140000000),
            'pdata_va':hex(offset+0x140000000),'pdata_hex':raw[offset:offset+12].hex(),
            'unwind_va':hex(unwind+0x140000000),'unwind_hex':raw[unwind:unwind+length].hex(),
            'flags':flags,'chain':list(chain) if chain else None})
    (out/'event-type.json').write_text(json.dumps(evidence,indent=2)+'\n',encoding='utf-8')
    (out/'extractor.py').write_bytes(Path(__file__).read_bytes())
    (out/'capture-functions.py').write_bytes((ROOT/'tools/audit_c_abi_ida.py').read_bytes())
    return {'functions':len(result['functions']),'references':len(refs),'descriptor':hex(descriptor)}
