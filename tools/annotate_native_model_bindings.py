"""Apply verified model/Var corrections to the authoritative IDB, preserving comments.

Run apply(db) inside the owned IDA MCP session, then save_database and verify
the returned path. This changes names/comments only, never bytes or host state.
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MARKER = 'MODEL-RE 2026-10-23 build131585:'
RECORDS = {
    0x140F360E0: ('DynamicObject_registerNativeMethod',
        'Former LuaUserdataFactory_alloc64 name disproved. Allocates native64B callable holder '
        '(inline56B,target pointer+38), clones target, wraps METHOD Var1415C0DD0, '
        'inserts throughF43900. No Lua allocation. Evidence functions/0x140f360e0.json.'),
    0x140F43900: ('DynamicObject_setPropertyAndNotify',
        'Arguments DynamicObject*,interned key*,Var*. F2DC40 inserts/copies into header+10; '
        'then own Var copy passed to virtualslot3 notification and cleaned. '
        'PropertyEntry24B is key0,Var.tag8,Var.value10, not a direct closure table.'),
    0x140F2DC40: ('NativeProperties_setKeyVar',
        'Header(data0,capacity8,countC),24B entries {retained key0,Var8}. '
        'Interned key pointer equality; native tag+60 copies value,tag+58 cleans replaced value. '
        'Previous BindingVector name did not describe stored Var representation.'),
    0x140B831A0: ('Lua_pushOwnedVarUserdata',
        'E56B00(lua_State,16) allocates Lua userdata payload16B, moves input Var '
        'and makes sourceVOID, installs __gc=B82B00. Distinct from native64B callable holder.'),
    0x140B82B00: ('Lua_ownedVarUserdata_gc',
        'Retrieves userdata payload and invokes Var.tag+58 on payload+8. '
        'Caller Lua owns payload; native owned Var cleanup releases its nested value.'),
    0x14075F380: ('NativeModelHandle_construct',
        '48B handle refs8,shared firstcell10/18,weak secondcell20/28. '
        'If raw+18 isNULL, allocates two8B cells containing raw adjusted pointer, '
        'each installed through75F8E0 as strong raw owners at+8/+18. '
        'Handle increments first strong+8,second weak+C. Secondcell is not byte marker.'),
    0x140BCE860: ('ScriptEnvironment_wrapNativeModel',
        'Env virtualslot1: builds32B DynamicObject,48B handle,owned __ptr__ OBJECT '
        'property and RTTI-selected method registration. No observer setter role.'),
    0x1407A51C0: (None,
        'ScriptDataUndoAction112B undo oldVar+50; re-resolves path+8 and casts to '
        'ScriptDataOwner TD1418E2620. tag+1 means NULL1415C0ED0 erase sentinel, '
        'not VOID1415C0CC0 (flag0). Last removed key frees optional32B store.'),
    0x140761330: ('NativeScriptError_destroyFields',
        'Former PlacementCtor_dispatch name is incorrect. Resets native error base '
        'vptr141597390, releases owned messageString+10 and methodString+8; '
        'does not allocate/construct a model or free outer error storage.'),
    0x140761C70: ('ScriptSourceLocation_assign',
        '24B source location has int32 line0,int32 secondaryIndex4,owned String8 '
        'and String10. Copies two DWORD indices, retains/replaces both Strings. '
        'First QWORD is not one int64 line number.'),
    0x140BD0CD0: ('ScriptEnvironment_prepareTranslations',
        'Builds72B translation table owned atenv+20 from envslot12 getTranslations '
        'using current interfaceLanguage. TableString0,String arrays8/18/28, '
        'comparisonbyte38,owned fallback40. Not document/engine wiring.'),
    0x140BB2B40: ('Register_NoteGroup_methods',
        'BCE860 RTTI branch fGcHbSR5e (NoteGroup) calls this registrar. '
        'Former mixed PitchCtrlCurve_Point_Retakes name was not concrete class identity.'),
    0x140BA7DD0: ('Register_TrackMixer_methods',
        'BCE860 RTTI branch MMA46GeUC9 (TrackMixer) calls this registrar. '
        'Former mixed TrackMixer_Track_NGR name obscured concrete binding identity.'),
    0x140A1705C: ('CrtFile_enterLock',
        'Full instructions ADD RCX,30h before tail-jump through1411FB4B0 '
        '(RtlEnterCriticalSection, prior import-abi-v3). Receiver is FILE+48, '
        'not FILE itself. 40B Windows criticalsection occupies FILE48..87. '
        'Hex-Rays JUMPOUT omits the crucial pointer adjustment.'),
    0x140A17068: ('CrtFile_leaveLock',
        'Full instructions ADD RCX,30h before tail-jump through1411FB4F8 '
        '(RtlLeaveCriticalSection). Same embedded40B FILE lock asA1705C.'),
    0x140A3F2E8: ('CrtDescriptor_enterLock',
        'Input signed32 fd inECX; computes table141916F30[fd>>6]+72*(fd&63), '
        'then tail-jumps through1411FB4B0. Descriptor begins with40B '
        'Windows CRITICAL_SECTION. Hex-Rays JUMPOUT omits fd-to-pointer setup.'),
    0x140A3F3D0: ('CrtDescriptor_leaveLock',
        'Input signed32 fd; computes same72B record address asA3F2E8, '
        'then tail-jumps through1411FB4F8 to release embedded40B lock.'),
    0x140A3F148: ('CrtDescriptor_allocateBucket64',
        'Allocates64*72=4608B, initializes each40B lock withspin4000, '
        'HANDLE40=-1,savedposition48=0,flags56=0,textmode57=0, '
        'lookahead58..60=LF, encoding61 low3bits0,pending62..66=0. '
        'A3F240/A3F3F8 install allocation in128-slot staticregistry141916F30.'),
    0x140D9A2E0: ('NativeObjectPath_resolveRootAndConsume',
        'Consumes by-value56B path: removes final root-id/index-selector pair, '
        'resolves root through global borrowed registry, copies remainder forD9A0E0, '
        'then frees both original vector buffers. Registry gate ends before child '
        'traversal; no model lifetime lease. Owning undo actions must pass a copy. '
        'Missing root is not universally safe with nonempty child remainder.'),
    0x140D9A0E0: ('NativeObjectPath_resolveChildrenAndConsume',
        'Consumes path vectors fromback via currentmodel vslot6(index,selector). '
        'Empty indices return currentmodel. If child returnsNULL, returns current '
        'ancestor rather thanNULL. No test of path.invalid+31 and no NULL current '
        'check before virtual dereference when indices nonempty. Recurses using '
        'deep-copied remainder, frees both input vectors before normal return.'),
    0x140B32830: (None,
        'ComputedNoteCache byte+11 is even_syllable_duration: instructionB328D4 '
        'loads Note byte+B0, B328DB stores cache+11. Note.muted is+B1 and is '
        'distinct; earlier cache muted annotation was incorrect.'),
    0x140703F20: (None,
        'Settings descriptor24B is borrowed sectionUTF8*0,keyUTF8*8,ownedfallback '
        'JuceString+10. Lookup obtains General/interfaceLanguage via F4A950 '
        'get-or-create section and F4AD20 copied Var then owned Stringconversion. '
        'Missing section creates80B ValueTreeNode; not universally read-only. '
        'Local48B ValueTreeHandle owns node plus40B listener state.'),
    0x140703A40: (None,
        'Borrowed HostPreferences singleton14191CBF8. If absent, enter global '
        '40B WindowsCriticalSection14191CBC8, recheck and inspect initializing '
        'byte141930011. Reentry with guardset and singletonabsent returnsNULL. '
        'Normal initialization allocates696B/A95F10, publishes pointer then clears '
        'guard; application owns singleton. No SDK ownership or unconditional '
        'nonnull result guarantee.'),
    0x1407008F0: ('NativeStdoutFileBuffer_initialize',
        'Initializer pointer1411FCBB8 precedes ostream initializer7008C0 at '
        '1411FCBC0. A16FA4(1) selects CRT FILEindex1,76FAB0 constructs152B '
        'staticfilebuf141915F60, vptr141331AC8,98ADF0 attachesFILE withmode0 '
        '(borrowed,close_owned124=0). Registers exit1411FAA84 through9E5974. '
        'Function recovered from original RuntimeFunction142E5CE9C; no PEbyte change.'),
    0x1411FAA84: ('NativeStdoutFileBuffer_finalize',
        'Exact12B leaf: LEA RCX,141915F60; JMP988EF0. Registered by7008F0. '
        'Staticfilebuf normal attachment has close_owned124=0, so cleanup '
        'releaseslocale/cursors without closing borrowed CRT FILE. No .pdata '
        'entry asserted; boundary proved by referenced two-instruction tail thunk.'),
    0x14098ADF0: ('NativeFileBuffer_attachFile',
        'Inputs filebuf*,FILE*,mode. Resets cursors/conversionstate; sets '
        'close_owned+7C=(mode==1). WithFILE, A17014 supplies addresses of '
        'FILE.base+8,current+0,remaining+10, installed into get/put aliases. '
        'StoresFILE at+80, clearscodec+68 andwrote+71. Staticstdout usesmode0.'),
    0x140A17014: ('CrtFile_getCursorSlots',
        'Inputs FILE*,optional baseSlot**,currentSlot**,remainingSlot**. '
        'For nonNULLFILE returns addresses FILE+8,FILE+0,FILE+10 respectively; '
        'these are pointer-to-member aliases, not copied character pointers. '
        'NULLFILE setsEINVAL22 and invokes invalid-parameter path.'),
}


def apply(db, output_name='binding-annotations.json', addresses=None):
    import ida_bytes
    import ida_funcs
    import ida_loader
    import ida_name
    import ida_nalt
    idb = Path(ida_loader.get_path(ida_loader.PATH_TYPE_IDB)).resolve()
    assert idb == (ROOT/'captures/synthv-unpacked-fixed.exe.i64').resolve()
    original = (ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
    digest = hashlib.sha256(original).hexdigest()
    assert db.sha256 == digest and ida_nalt.get_imagebase() == 0x140000000
    rows = []
    for address, (name, note) in RECORDS.items():
        if addresses is not None and address not in addresses:
            continue
        evidence = ROOT/f'captures/model-inventory-20261023/functions/{address:#x}.json'
        data = json.loads(evidence.read_text(encoding='utf-8'))
        assert data['input_sha256'] == digest
        for chunk in data['chunks']:
            start, end = int(chunk['start'],16), int(chunk['end'],16)
            assert bytes.fromhex(chunk['bytes_hex']) == original[start-0x140000000:end-0x140000000]
            assert ida_bytes.get_bytes(start,end-start) == bytes.fromhex(chunk['bytes_hex'])
        fn = ida_funcs.get_func(address)
        assert fn and fn.start_ea == address
        old_name = ida_name.get_name(address)
        old_comment = ida_funcs.get_func_cmt(fn,True) or ''
        addition = MARKER+' '+note+' Evidence: captures/model-inventory-20261023/functions/.'
        if addition not in old_comment:
            joined = old_comment+'\n'+addition if old_comment else addition
            assert ida_funcs.set_func_cmt(fn,joined,True)
        if name and name != old_name:
            assert ida_name.set_name(address,name,ida_name.SN_CHECK)
        current_comment = ida_funcs.get_func_cmt(fn,True) or ''
        assert addition in current_comment and old_comment in current_comment
        rows.append(dict(va=hex(address),old_name=old_name,name=ida_name.get_name(address),
                         old_comment=old_comment,comment=current_comment,
                         evidence=evidence.relative_to(ROOT).as_posix()))
    result = dict(status='annotations_applied_save_required',idb_path=str(idb),
                  input_sha256=digest,records=rows,host_calls=False,byte_changes=False)
    if Path(output_name).name != output_name:
        raise ValueError('output_name must be a filename inside the evidence directory')
    out = ROOT/'captures/model-inventory-20261023'/output_name
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    return result
