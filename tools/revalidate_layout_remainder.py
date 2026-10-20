"""Reconcile remaining private declarations with complete original IDA evidence.

No host invocation, audio initialization, inventory refresh or credential/cache
access. Function-entry identity does not authorize a new direct native call.
"""
import hashlib
import json
from pathlib import Path
import re

from annotate_lock_imports_ida import identity
from audit_c_abi_ida import capture_functions,without_comments
from revalidate_playback_dependencies import PHASES as PLAYBACK_PHASES

ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261020/layout-remainder'
REVIEWED_NAMES=frozenset((
    "SvHostAutomationAddFn",
    "SV_DIAG_FX_SETTER_CLOSURE_TABLE",
    "SV_VAR_TAG_TO_STRING_OFFSET",
    "SV_VA_DB_ROAMING_FOLDER_SLOT",
    "SV_VA_EMPTY_STRING_SINGLETON",
    "SV_VA_JUCE_STRING_CTOR",
    "SV_NOTE_SIZE",
    "SV_NOTE_TIME_SLOT_END",
    "SV_VA_GROUP_ADD_NOTE",
    "SV_VA_GROUP_GET_NOTE",
    "SV_VA_GROUP_GET_NUM_NOTES",
    "SV_VA_GROUP_REMOVE_NOTE",
    "SV_VA_NOTE_MARK_DIRTY",
    "SV_VA_NOTE_TIME_END",
    "SV_VA_SELECTION_COMMIT_POINTS",
    "SV_VA_SELECTION_SELECT_POINTS",
    "SV_VA_SELECTION_STAGE_POINTS",
    "SV_THUNK_TBL_SV_GET_COMPUTED_PITCH",
    "SV_PLAYBACK_AUDIO_WRAPPER_FIELD_CHANNELS",
    "SV_PLAYBACK_AUDIO_WRAPPER_FIELD_RATIO",
    "SV_PLAYBACK_POSITION_RESET_FIELD_POSITION",
    "SV_PLAYBACK_SOURCE_RESET_FIELD_INIT_RATE",
    "SV_PLAYBACK_SOURCE_RESET_FIELD_POSITION",
    "SV_PLAYBACK_STREAM_FIELD_POSITION",
    "SV_PLAYBACK_STREAM_SLOT_SET_POSITION",
    "SV_TIME_DISPLAY_FIELD_PLAYBACK",
    "SV_VA_PLAYBACK_SAMPLE_GET_POSITION",
    "SvHostPlaybackAudioCtorFn",
    "SvHostPlaybackAudioInitFn",
    "SvHostPlaybackAudioRatioFn",
    "SV_THUNK_TBL_SV_GET_PROJECT",
    "SV_VA_MAIN_EDITOR_SET_TG",
    "SV_VA_PROJECT_NEW_UNDO_RECORD",
    "SV_APP_FIELD_CATALOGUE",
    "SV_APP_FIELD_PRODUCTS",
    "SV_DB_ENTRY_FIELD_DOWNLOAD",
    "SV_DB_ENTRY_FIELD_KEY",
    "SV_DB_ENTRY_FIELD_NAME",
    "SV_DB_ENTRY_FIELD_PATH",
    "SV_DB_ENTRY_FIELD_PRODUCT_ID",
    "SV_DB_ENTRY_FIELD_TRIALABLE",
    "SV_DB_VERSION_FIELD_DNNI_A",
    "SV_DB_VERSION_FIELD_DNNI_B",
    "SV_DB_VERSION_FIELD_PATH",
    "SV_DIAG_PTR_CEILING",
    "SV_DIAG_PTR_FLOOR",
    "SV_DOC_FIELD_LAST_SEEK_BLICK",
    "SV_DOC_FIELD_SAVED_TRANSACTION_STAMP",
    "SV_DOC_FIELD_UNDO_STORAGE",
    "SV_NOTIFY_LISTENER_SLOT_CALLBACK",
    "SV_NOTIFY_UI_FIELD_TIME_DISPLAY",
    "SV_PRODUCT_RECORD_BYTES",
    "SV_TAG_PRODUCT_REGISTRY",
    "SV_TA_FIELD_START_SECONDS",
    "SV_TD_VAR_ARRAY",
    "SV_THUNK_HANDLE_FIELD_CELL",
    "SV_THUNK_HANDLE_FIELD_TOKEN",
    "SV_THUNK_HANDLE_FIELD_WORD8",
    "SV_TIME_DISPLAY_CACHE_BYTES",
    "SV_TIME_DISPLAY_FIELD_CACHE",
    "SV_UNDO_FIELD_CURSOR",
    "SV_UNDO_FIELD_NEXT_TRANSACTION",
    "SV_UNDO_FIELD_TRANSACTIONS",
    "SV_UNDO_FIELD_TRANSACTION_COUNT",
    "SV_UNDO_TRANSACTION_FIELD_STAMP",
    "SV_VAR_TAG_METADATA_0A_OFFSET",
    "SV_VAR_TAG_TO_ARRAY_OFFSET",
    "SV_VAR_TAG_TO_BOOL_OFFSET",
    "SV_VAR_TAG_TO_DOUBLE_OFFSET",
    "SV_VA_APPLICATION",
    "SV_VA_BLICK_ARRAY_SET_CAPACITY",
    "SV_VA_DB_LOCK_ENTER_SLOT",
    "SV_VA_DB_LOCK_INIT_SLOT",
    "SV_VA_DB_LOCK_LEAVE_SLOT",
    "SV_VA_DESC_RELEASE_ALL",
    "SV_VA_HOST_FREE",
    "SV_VA_NESTED_ROOT_LOOKUP",
    "SV_VA_NOTIFY_LIST_EARLY",
    "SV_VA_NOTIFY_LIST_LATE",
    "SV_VA_NOTIFY_LIST_NORMAL",
    "SV_VA_NOTIFY_MAIN_CALLBACK",
    "SV_VA_NOTIFY_MAIN_LISTENER_TABLE",
    "SV_VA_NOTIFY_UI_CALLBACK",
    "SV_VA_NOTIFY_UI_LISTENER_TABLE",
    "SV_VA_PRODUCT_REGISTRY_TIMER",
    "SV_VA_PRODUCT_SESSION_DATE",
    "SV_VA_PRODUCT_SESSION_RESTORE",
    "SV_VA_VAR_ARRAY_VTABLE",
    "SvHostRttiLocator",
    "SvHostBlickFromSecondsFn",
    "SvHostNestedRootLookupFn",
    "SvHostVarArrayAccessFn",
    "SvHostVarBoolFn",
    "SvHostVarDoubleFn",
    "SvHostVarStringFn",
    "SV_VA_TIMEAXIS_BLICK_FROM_SECONDS_NATIVE",
    "SV_NGR_SIZE",
    "SV_THUNK_TBL_PROJECT_GET_TRACK",
    "SV_THUNK_TBL_TRACK_GET_GROUP_REFERENCE",
    "SV_TRACK_FIELD_INDEX",
    "SV_VA_NGR_CTOR",
    "SV_VA_READER_NORMALIZE_TRACK",
    "SV_VA_REF_EFFECTIVE_END",
    "SV_VA_REF_INSERTION_SEARCH",
    "SV_VA_REF_RANGE_BEGIN",
    "SV_VA_REF_RANGE_DURATION",
    "SV_VA_REF_SORTED_INSERT",
    "SV_VA_REF_TIME_COMPARE",
    "SV_APP_FIELD_NUM_USED_VOICES",
    "SV_VA_VOICE_DB_LOOKUP_DESC",
    "SV_VA_VOICE_DB_LOOKUP_VERSION",
    "SV_VA_VOICE_DB_MANAGER_GET",
    "SV_VA_VOICE_DB_MANAGER_REFRESH",
    "SV_VA_VOICE_DB_MERGED_RECORDS",
    "SV_VA_VOICE_DB_REFRESH_NOTIFY",
    "SV_VA_VOICE_SELECTED_REFS",
))
# Original whole-function owners for the field/ownership interpretations.
PHASES=tuple('revalidation-20261018/playback-v1/'+p for p in PLAYBACK_PHASES)+(
    'revalidation-20261018/object-creation-v1/factory-static-v1',
    'revalidation-20261018/object-creation-v1/factory-dispatch-static-v1',
    'revalidation-20261018/object-creation-v1/constructors-static-v1',
    'revalidation-20261018/object-creation-v1/sorted-ref-static-v5',
    'revalidation-20261018/object-creation-v1/handles-static-v4',
    'revalidation-20261018/notification-chain-v1/static-v1',
    'revalidation-20261018/notification-chain-v1/dispatch-static-v1',
    'revalidation-20261018/notification-chain-v1/listeners-static-v1',
    'revalidation-20261018/voice-inventory-v1/manager-static-v2',
    'revalidation-20261018/voice-inventory-v1/records-static-v1',
    'revalidation-20261018/voice-inventory-v1/picker-static-v1',
    'revalidation-20261018/voice-registry-source-v1/source-static-v1',
    'revalidation-20261018/automation-setters-v1/static-v6',
    'revalidation-20261018/scale-coercions-v1/static-v1',
    'revalidation-20261019/binding-wrapper/static',
)
DATA_SLOTS=frozenset(('SV_VA_APPLICATION','SV_VA_DB_ROAMING_FOLDER_SLOT',
    'SV_VA_DB_LOCK_ENTER_SLOT','SV_VA_DB_LOCK_INIT_SLOT','SV_VA_DB_LOCK_LEAVE_SLOT',
    'SV_VA_NOTIFY_LIST_EARLY','SV_VA_NOTIFY_LIST_LATE','SV_VA_NOTIFY_LIST_NORMAL'))
BODY_ALIASES=frozenset(('SV_VA_GROUP_ADD_NOTE','SV_VA_GROUP_GET_NOTE',
    'SV_VA_GROUP_GET_NUM_NOTES','SV_VA_GROUP_REMOVE_NOTE','SV_VA_PROJECT_NEW_UNDO_RECORD'))
FUNCTION_TARGETS={
    'automationAddCore':0x140BE40C0,'audioCtor':0x140E6BCA0,
    'audioRatio':0x140E6BC20,'audioInit':0x140E5EE60,
    'factoryDispatcher':0x140BCA680,'noteTimeEnd':0x140766650,
    'unwrapHandle':0x140BC2FA0,'notifyOperation':0x140D9B120,
    'emptyStringRelease':0x140709960,'narrowStringCtor':0x140805450,
    'roamingFolderCaller':0x140A8E0A0,
}


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def definitions(text):
    return {m[1]:m[2].strip() for m in re.finditer(r'^#define\s+(SV_\w+)\s+([^\n]+)',without_comments(text),re.M)}


def capture(db,output):
    import ida_bytes
    image,idb=identity(db);raw=image.read_bytes();base=0x140000000
    out=Path(output).resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True)
    result={'status':'incomplete','input_sha256':sha(image),'idb':str(idb),
            'tool_sha256':sha(__file__),'original_inputs':{},'functions':{},'tables':{},
            'address_roles':{},'boundary_changes':[],'limits':[
                'Static roles/complete original bodies and unchanged declarations, not new standalone invocation acceptance.',
                'Mutable globals/import pointer values are static locations; never admitted as immutable loaded-code bytes.',
                'No license/session restore, refresh, callbacks, audio init or historical unsafe diagnostic run.']}
    def retain(path):
        result['original_inputs'][str(path.resolve())]=sha(path)
        return json.loads(path.read_bytes())
    targets=dict(FUNCTION_TARGETS);tables={}
    try:
        # Reuse old complete semantic evidence once per unique function.
        for phase in PHASES:
            directory=ROOT/'captures'/phase;index=retain(directory/'index.json')
            for entry in index['functions']:
                body=retain(directory/(entry['label']+'.json'))
                va,end=int(body['va'],16),int(body['end_va'],16)
                assert bytes.fromhex(body['bytes_hex'])==raw[va-base:end-base]
                f=db.functions.get_at(va);assert f and f.start_ea==va,(phase,entry['label'])
                if f.end_ea!=end:result['boundary_changes'].append({'path':str(directory),'label':entry['label'],'before_end':hex(end),'current_end':hex(f.end_ea)})
                targets.setdefault('native_'+format(va,'x'),va)
                result['functions'].setdefault(hex(va),{'original_path':str(directory/(entry['label']+'.json')),'original_end':hex(end)})
            for row in index.get('tables',[]):
                a=int(row['va'],16);code=bytes.fromhex(row['bytes_hex'])
                assert ida_bytes.get_bytes(a,len(code))==code==raw[a-base:a-base+len(code)]
                tables[a]=max(tables.get(a,0),len(code)//8);result['tables'][hex(a)]=row
        layout=(ROOT/'sdk/backend/live/sv_layout.h').read_text(encoding='utf8');defs=definitions(layout)
        result['definitions']={name:defs[name] for name in REVIEWED_NAMES if name in defs}
        data=[]
        for name in sorted(REVIEWED_NAMES):
            if name not in defs:continue
            literal=re.fullmatch(r'(0x[0-9a-fA-F]+|\d+)(?:ULL|UL|U|LL|L)?',defs[name])
            if not literal:continue
            va=int(literal[1],0)
            if not base<=va<base+len(raw):continue
            f=db.functions.get_at(va)
            if name in DATA_SLOTS:
                role='import pointer slot' if '_SLOT' in name else 'mutable global/container location'
            elif f and f.start_ea==va:
                role='script BODY alias, not raw model core' if name in BODY_ALIASES else 'native function entry; direct ABI acceptance separate'
                targets.setdefault(name,va)
            else:
                assert not name.startswith('SV_VA_') or name in ('SV_VA_EMPTY_STRING_SINGLETON','SV_VA_NOTIFY_MAIN_LISTENER_TABLE','SV_VA_NOTIFY_UI_LISTENER_TABLE','SV_VA_VAR_ARRAY_VTABLE'),(name,hex(va))
                role='empty String text' if name=='SV_VA_EMPTY_STRING_SINGLETON' else 'typed data/table prefix'
                if 'TABLE' in name or name.startswith(('SV_THUNK_TBL_','SV_TAG_')):tables[va]=max(tables.get(va,0),3)
            result['address_roles'][name]={'va':hex(va),'role':role}
            data.append({'name':name,'va':hex(va),'bytes_hex':ida_bytes.get_bytes(va,8).hex()})
            assert ida_bytes.get_bytes(va,8)==raw[va-base:va-base+8]
        capture_functions(db,out/'functions',targets,tables)
        result['data_locations']=data
        result['status']='captured_remaining_layout_current_originals'
    finally:
        (out/'report.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
        (out/'tool.py').write_bytes(Path(__file__).read_bytes())
    return {'status':result['status'],'functions':len(targets),'address_roles':len(result['address_roles']),'boundary_changes':result['boundary_changes']}


if __name__=='__main__':
    raise SystemExit('Run capture(db, NEW_directory) through authoritative IDA MCP; offline verification is separate.')
