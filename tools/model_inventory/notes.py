"""Build 131585 Note-family model evidence; static facts, never host calls.

Raw models, embedded structures and native Var projections are distinct.
Offsets below are byte offsets, not proposed public C layouts. Unresolved
entries deliberately prevent catalogue coverage from implying ABI completion.
"""

LAYOUT = "sdk/backend/live/sv_layout.h"
STATIC = "captures/revalidation-20261020/remaining-catalogue/static-v1"
RETAKE = "captures/revalidation-20261020/retake-core"
ATTR = "captures/revalidation-20261018/note-attributes-v1"


def field(name, offset, type_, ownership, evidence, symbol=None):
    result = dict(name=name, offset=offset, type=type_, ownership=ownership,
                  evidence=[evidence] if isinstance(evidence, str) else evidence)
    if symbol:
        result["layout_symbol"] = symbol
    return result


def model(id_, kind, identity, fields, relationships, lifetime, evidence, unresolved=()):
    return dict(id=id_, kind=kind, native_identity=identity, fields=fields,
                relationships=relationships, lifetime=lifetime, evidence=evidence,
                unresolved=list(unresolved))


def rel(target, relation, evidence):
    return dict(target=target, relation=relation, evidence=[evidence])


def lifetime(construct, release, invalidation, evidence, retain="Raw model pointer is borrowed; a native OBJECT Var owns its separate binding wrapper."):
    return dict(construct=construct, retain=retain, release=release,
                invalidation=invalidation, evidence=[evidence])


MODELS = [
    model("Note", "native_cpp_model", "RTTI TD 0x1418B0878; Note primary table 0x14159CCD0; secondary time table 0x14159CCA8", [
        field("index_provider", "0x28", "polymorphic ParentObject/index-provider*", "borrowed", LAYOUT+":2258", "SV_NESTED_FIELD_INDEX_PROVIDER"),
        field("time_interface", "0x38", "secondary polymorphic time subobject", "embedded", LAYOUT+":2200", "SV_NOTE_FIELD_TIME_INTERFACE"),
        field("lyrics", "0x48", "JUCE String UTF-8 text pointer", "owned_string", LAYOUT+":1392", "SV_NOTE_FIELD_LYRICS"),
        field("phonemes", "0x50", "JUCE String UTF-8 text pointer", "owned_string", LAYOUT+":1393", "SV_NOTE_FIELD_PHONEMES"),
        field("rap_accent", "0x58", "JUCE String UTF-8 text pointer", "owned_string", STATIC+"/functions/Note_getRapAccent_body.json"),
        field("musical_type", "0x60", "int32 enum (0 projects to sing; nonzero to rap)", "value", STATIC+"/functions/Note_getMusicalType_body.json"),
        field("pitch", "0x64", "int32 MIDI", "value", LAYOUT+":2157", "SV_NOTE_FIELD_PITCH"),
        field("detune", "0x68", "int32 cents", "value", LAYOUT+":2243", "SV_NOTE_FIELD_DETUNE"),
        field("onset", "0x70", "int64 group-local blick", "value", LAYOUT+":2182", "SV_NOTE_FIELD_ONSET"),
        field("duration", "0x78", "int64 blick", "value", LAYOUT+":2183", "SV_NOTE_FIELD_DURATION"),
        field("attributes", "0x80", "NoteAttributes", "embedded", LAYOUT+":2289", "SV_NOTE_FIELD_ATTRIBUTES"),
        field("language", "0xB8", "JUCE String UTF-8 text pointer; aliases attributes.language", "owned_string", LAYOUT+":2272", "SV_NOTE_FIELD_LANGUAGE"),
        field("retakes", "0xC8", "RetakeList", "embedded", STATIC+"/functions/Note_getRetakes_body.json", "SV_NOTE_PROBE_FIELD_RETAKES"),
        field("time_snapshot_active", "0x118", "uint8", "value", LAYOUT+":2235", "SV_NOTE_FIELD_TIME_SNAPSHOT_ACTIVE"),
        field("saved_onset", "0x120", "int64 blick", "value", LAYOUT+":2236", "SV_NOTE_FIELD_SNAPSHOT_ONSET"),
        field("saved_duration", "0x128", "int64 blick", "value", LAYOUT+":2237", "SV_NOTE_FIELD_SNAPSHOT_DURATION"),
        field("edit_clone", "0x130", "Note*", "group_transaction_owned", LAYOUT+":2180", "SV_NOTE_FIELD_PITCH_SNAPSHOT"),
    ], [rel("NoteGroup", "attached through polymorphic index provider; not a direct typed group pointer", LAYOUT+":2244"),
        rel("Note", "pending transaction clone supplies effective pitch; effective times use saved fields", LAYOUT+":2158"),
        rel("RetakeList", "embedded at +0xC8, returned through independent OBJECT binding wrapper", STATIC+"/functions/Note_getRetakes_body.json")],
        lifetime("0x138-byte allocation/ctor 0x140BEACD0; SDK uses official factory owner", "Detached SDK factory owner releases on discard; ownership transfers to group on add; history redo may replace instance", "Removal, project replacement, session-discard for untransferred factory values; re-resolve after redo", LAYOUT+":2300"),
        [LAYOUT+":2156", LAYOUT+":2298"], ["Full C++ base-class graph and unexposed fields require RTTI hierarchy reconstruction."]),
    model("NoteAttributes", "embedded_native_structure", "SvHostNoteAttributes; 72-byte diagnostic read shape, Note+0x80", [
        field("overrides", "0x00", "float32[8] in order rTone,rIntonation,dF0VbrMod,expValueX,expValueY,cTimeDispersion,cPhraseTailDispersion,cPitchDispersion; NaN means unset override", "value", [LAYOUT+":2291", ATTR+"/bounds-static-v1/attributeBuilder.json"]),
        field("phoneme_data", "0x20", "PhonemeAttributes* contiguous allocation", "owned_array", LAYOUT+":2293"),
        field("phoneme_capacity", "0x28", "int32", "value", LAYOUT+":2294"),
        field("phoneme_count", "0x2C", "int32", "value", LAYOUT+":2294"),
        field("even_syllable_duration", "0x30", "uint8 boolean", "value", LAYOUT+":2295"),
        field("muted", "0x31", "uint8 boolean", "value", LAYOUT+":2295"),
        field("language", "0x38", "JUCE String UTF-8 text pointer", "owned_string", LAYOUT+":2297"),
        field("phoneset", "0x40", "JUCE String UTF-8 text pointer", "owned_string", LAYOUT+":2297"),
    ], [rel("Note", "embedded canonical values; clone may hold an independent copy", LAYOUT+":2285"),
        rel("PhonemeAttributes", "owns contiguous 20-byte records", LAYOUT+":2298")],
        lifetime("Note ctor supplies eight qNaN overrides, even=1, muted=0 and empty strings/phonemes", "Destroyed/copied with owning Note", "Owning Note destruction; internal array/string replacement", LAYOUT+":2307", "No independent native binding model owner"),
        [LAYOUT+":2273", ATTR+"/bounds-static-v1/attributeBuilder.json"], ["Complete type-coercion and malformed container bounds are outside this layout inventory; native block is not JSON."]),
    model("PhonemeAttributes", "native_array_record", "SvHostNotePhoneme; 20-byte stride", [
        field("left_offset", "0x00", "float32", "value", LAYOUT+":2298"),
        field("position", "0x04", "float32", "value", LAYOUT+":2298"),
        field("activity", "0x08", "float32", "value", LAYOUT+":2298"),
        field("strength", "0x0C", "float32", "value", LAYOUT+":2298"),
        field("word4", "0x10", "int32, semantic meaning unresolved", "value", LAYOUT+":2298"),
    ], [rel("NoteAttributes", "contiguous owned array element", LAYOUT+":2293")],
        lifetime("Allocated/copied as NoteAttributes phoneme array", "Released with owning array", "Array replacement/Note destruction", LAYOUT+":2273", "No independent retain"),
        [LAYOUT+":2298"], ["Fifth word meaning and complete accepted dictionary schema."]),
    model("NoteGroup", "native_cpp_model", "RTTI TD 0x1418AFDF0; primary table 0x14159DCC0", [
        field("name", "0x38", "JUCE String UTF-8 text pointer", "owned_string", LAYOUT+":2358", "SV_GROUP_FIELD_NAME"),
        field("uuid", "0x40", "JUCE String UTF-8 text pointer", "owned_string", LAYOUT+":2359", "SV_GROUP_FIELD_UUID"),
        field("note_collection", "0x58", "locked Note collection subobject", "embedded", LAYOUT+":1439", "SV_GROUP_FIELD_NOTE_COLLECTION"),
        field("note_data", "0x88", "Note**", "owned_children", LAYOUT+":1453", "SV_GROUP_FIELD_NOTE_ARRAY"),
        field("note_count", "0x94", "int32", "value", LAYOUT+":1462", "SV_GROUP_FIELD_NOTE_COUNT"),
        field("pitch_control_data", "0x1B0", "PitchControl**", "owned_children", LAYOUT+":1115", "SV_GROUP_FIELD_PITCH_CONTROL_DATA"),
        field("pitch_control_capacity", "0x1B8", "int32", "value", LAYOUT+":1121", "SV_GROUP_FIELD_PITCH_CONTROL_CAPACITY"),
        field("pitch_control_count", "0x1BC", "int32", "value", LAYOUT+":1122", "SV_GROUP_FIELD_PITCH_CONTROL_COUNT"),
        field("scale", "0x298", "ScaleDefinition", "embedded", LAYOUT+":2376", "SV_GROUP_FIELD_SCALE_TYPE"),
        field("deferred_control_data", "0x2B0", "native control pointer array", "transaction_owned", LAYOUT+":1231", "SV_GROUP_FIELD_DEFERRED_CONTROL_DATA"),
        field("unfinished_note_edits", "0x2C0", "int32 counter", "value", LAYOUT+":1403", "SV_GROUP_FIELD_UNFINISHED_EDITS"),
        field("child_snapshot_count", "0x2C4", "int32 counter (distinct control/child snapshot path)", "value", LAYOUT+":1419", "SV_GROUP_FIELD_CHILD_SNAPSHOTS"),
        field("child_snapshot_active", "0x2C9", "uint8 commit-internal flag", "value", LAYOUT+":1187", "SV_GROUP_FIELD_CHILD_SNAPSHOT_ACTIVE"),
    ], [rel("Note", "owns sorted child collection; getter returns borrowed raw child before binding-wrapper creation", LAYOUT+":2319"),
        rel("PitchControl", "owns pitch controls and deferred edit snapshots", LAYOUT+":1115"),
        rel("Automation", "getParameter returns model wrapper; per-parameter internal container unresolved here", "sdk/backend/live/sv_thunk_tables.c:116")],
        lifetime("Official factory/clone; project library or track inline main group owns attached models", "Owner removal/destruction; undo action retains copies/snapshots", "Project replacement/removal; child redo can replace instances", LAYOUT+":2320"),
        [LAYOUT+":1430", LAYOUT+":2358"], ["Full inheritance, allocation size, all automation parameter/container fields and clone implementation."]),
    model("ScaleDefinition", "embedded_scalar_pair_and_dictionary_projection", "NoteGroup+0x298 two signed int32 values", [
        field("type", "0x00", "int32 enum 0..14", "value", LAYOUT+":2360", "SV_GROUP_FIELD_SCALE_TYPE"),
        field("root", "0x04", "int32 enum 0..11 (C..B)", "value", LAYOUT+":2360", "SV_GROUP_FIELD_SCALE_ROOT"),
    ], [rel("NoteGroup", "embedded at +0x298; getter builds native dictionary projection", LAYOUT+":2360")],
        lifetime("Initialized/loaded with Group", "No independent release", "Group destruction", LAYOUT+":2360", "Value pair, no independent retain"),
        [LAYOUT+":2360"], ["Full enum spelling mapping requires builder jump-table record."]),
    model("NoteGroupReference", "native_cpp_model", "RTTI TD 0x1418AE180", [
        field("time_interface", "0x38", "secondary polymorphic time subobject (onset slot1,duration slot2,end slot3)", "embedded", STATIC+"/functions/NoteGroupReference_getDuration_body.json"),
        field("target_uuid", "0x48", "JUCE String UTF-8 text pointer", "owned_string", LAYOUT+":1017", "SV_REF_FIELD_TARGET_UUID"),
        field("main", "0x50", "uint8 boolean", "value", STATIC+"/functions/NoteGroupReference_isMain_body.json"),
        field("instrumental", "0x51", "uint8 boolean", "value", "captures/model-inventory-20261023/functions/0x140baebc0.json"),
        field("time_offset", "0x58", "int64 blick", "value", LAYOUT+":1032", "SV_REF_FIELD_TIME_OFFSET"),
        field("pitch_offset", "0x60", "int32 semitones", "value", LAYOUT+":1033", "SV_REF_FIELD_PITCH_OFFSET"),
        field("range_begin", "0x68", "int64 blick", "value", STATIC+"/functions/NoteGroupReference_setTimeRange_body.json", "SV_REF_PROBE_FIELD_RANGE_BEGIN"),
        field("range_end", "0x70", "int64 blick; setTimeRange stores onset+duration", "value", STATIC+"/functions/NoteGroupReference_setTimeRange_body.json", "SV_REF_PROBE_FIELD_RANGE_END"),
        field("muted", "0x78", "uint8 boolean", "value", STATIC+"/functions/NoteGroupReference_isMuted_body.json"),
        field("voice", "0xC0", "VoiceParameters", "embedded", LAYOUT+":954"),
        field("target", "0x200", "NoteGroup* or NULL", "borrowed_resolved_target", LAYOUT+":1003", "SV_REF_FIELD_GROUP"),
        field("undo_snapshot_chain", "0x210", "native snapshot-chain pointer; payload type not yet reconstructed", "track_reference_transaction_owned", LAYOUT+":917"),
    ], [rel("NoteGroup", "stored UUID differs from resolved borrowed raw target", LAYOUT+":1004"),
        rel("Track", "attached reference has track parent; reference transactions differ from NoteGroup note transactions", LAYOUT+":928"),
        rel("VoiceParameters", "local acoustic block at +0xC0, not installed database descriptor", LAYOUT+":954")],
        lifetime("Ctor 0x140C11930; detached official factory owner or Track attachment", "Owning Track/removal/discard; history may recreate", "Track/project destruction and undo/redo replacement", LAYOUT+":1004"),
        [LAYOUT+":966", LAYOUT+":1003"], ["Full base graph, effective range/overlay storage not yet reconstructed."]),
    model("VoiceParameters", "embedded_native_structure_and_dictionary_projection", "Reference+0xC0 canonical local acoustic block", [
        field("loudness", "0x30", "float32", "value", LAYOUT+":966", "SV_REF_VOICE_LOUDNESS"),
        field("tension", "0x34", "float32", "value", LAYOUT+":967", "SV_REF_VOICE_TENSION"),
        field("breathiness", "0x38", "float32", "value", LAYOUT+":968", "SV_REF_VOICE_BREATHINESS"),
        field("gender", "0x3C", "float32", "value", LAYOUT+":969", "SV_REF_VOICE_GENDER"),
        field("tone_shift", "0x40", "float32", "value", LAYOUT+":970", "SV_REF_VOICE_TONE_SHIFT"),
        field("consonant_strength", "0x4C", "float32", "value", LAYOUT+":971", "SV_REF_VOICE_CONSONANT"),
        field("vocal_mode_inherited", "0x60", "uint8", "value", LAYOUT+":985", "SV_REF_VOICE_INHERITED"),
        field("vocal_mode_preset", "0x68", "JUCE String UTF-8 text pointer", "owned_string", LAYOUT+":986", "SV_REF_VOICE_PRESET"),
        field("vocal_mode_parameters", "0x70", "native tree subobject (root/header pointer at+0x78)", "embedded_owned_tree", [LAYOUT+":954", "captures/model-inventory-20261023/functions/0x140c18ee0.json"]),
        field("singers", "0xB0", "int32", "value", LAYOUT+":972", "SV_REF_VOICE_SINGERS"),
        field("spacing", "0xCC", "float32", "value", LAYOUT+":973", "SV_REF_VOICE_SPACING"),
    ], [rel("NoteGroupReference", "embedded local override data; NaN float omits dictionary key; getter does not expose inherited/preset", LAYOUT+":954")],
        lifetime("Ctor 0x140C18EE0; default six qNaN floats, inherited=1, empty preset, singers=1, spacing=0.7", "Owning reference cleanup; native copy helper C18D60", "Reference destruction/tree or String replacement", LAYOUT+":974", "Embedded values; owned strings/tree copied by host"),
        [LAYOUT+":954"], ["Tree node/key/value layout and full voice parser schema."]),
    model("RetakeList", "embedded_native_cpp_model", "RTTI m0wnnzNjbr; Note+0xC8", [
        field("take_data", "0x38", "RetakeRecord**", "owned_individually_allocated_records", LAYOUT+":3801", "SV_RETAKES_PROBE_FIELD_COLLECTION"),
        field("take_capacity", "0x40", "int32", "value", LAYOUT+":3807"),
        field("take_count", "0x44", "int32", "value", STATIC+"/functions/RetakeList_getNumTakes_body.json"),
        field("active_take", "0x48", "int32 signed ID", "value", LAYOUT+":3802", "SV_RETAKES_PROBE_FIELD_ACTIVE"),
    ], [rel("Note", "embedded raw object; Note.getRetakes manufactures owned OBJECT wrapper", STATIC+"/functions/Note_getRetakes_body.json"),
        rel("RetakeRecord", "pointer array, each record allocated/copied independently with 24-byte payload", RETAKE+"/static-v2/insertTakeCore.json")],
        lifetime("Embedded Note ctor; generated records via BF40D0", "Records removed/freed by native list and undo action machinery", "Owning Note destruction; take deletion/history replacement", RETAKE+"/static-v2/insertTakeCore.json"),
        [STATIC+"/functions/RetakeList_getNumTakes_body.json", RETAKE+"/static-v3/serializeTakeList.json"], ["Complete base graph, list constructor/destructor and auxiliary record word semantics."]),
    model("RetakeRecord", "native_heap_record", "24-byte take record; not a model handle", [
        field("id", "0x00", "int32", "value", RETAKE+"/static-v3/serializeTakeList.json"),
        field("liked", "0x04", "uint8 boolean", "value", RETAKE+"/static-v3/serializeTakeList.json"),
        field("seed_duration", "0x08", "uint32", "value", RETAKE+"/static-v3/serializeTakeList.json"),
        field("seed_pitch", "0x0C", "uint32", "value", RETAKE+"/static-v3/serializeTakeList.json"),
        field("seed_timbre", "0x10", "uint32", "value", RETAKE+"/static-v3/serializeTakeList.json"),
        field("auxiliary", "0x14", "int32, not serialized", "value", LAYOUT+":3784"),
    ], [rel("RetakeList", "owned pointer-array element; action snapshots copy record", RETAKE+"/static-v2/insertDeleteActionCtor.json")],
        lifetime("Allocated/copied by take insertion", "Native list/action record cleanup", "Deletion, owner teardown, undo/redo replacement", RETAKE+"/static-v2/insertTakeCore.json", "No public independent retain"),
        [RETAKE+"/static-v2/insertTakeCore.json", RETAKE+"/static-v3/serializeTakeList.json"], ["Auxiliary+0x14 meaning and complete mutation policy."]),
]

# Per-method records follow; arity and registrations are distinct from semantic
# argument types. NULL catalogue result class is deliberately not a void claim.
METHODS = {}

NESTED = "captures/revalidation-20261020/nested-bindings/static-v1/functions"


def _signature(owner, method, argc, declared):
    """Explicit semantic records; unsupported facts remain marked unknown."""
    args = [("arg"+str(i+1), "unresolved_native_Var") for i in range(argc)]
    result = declared or "unresolved_native_Var"
    extra = []
    inherited = method in ("getParent", "getIndexInParent", "isMemoryManaged", "clearScriptData",
                           "getScriptData", "getScriptDataKeys", "hasScriptData", "removeScriptData", "setScriptData")
    if inherited:
        if method in ("getScriptData", "hasScriptData", "removeScriptData"):
            args = [("key", "JUCE_String")]
        if method == "setScriptData":
            args = [("key", "JUCE_String"), ("value", "native_Var")]
        result = {"getParent": "NestedObject_or_null", "getIndexInParent": "int32_env_index_base_adjusted",
                  "isMemoryManaged": "bool", "getScriptData": "native_Var_or_NULL_tag1415C0ED0_or_rare_VOID_tag1415C0CC0",
                  "getScriptDataKeys": "native_ARRAY_of_STRING", "hasScriptData": "bool",
                  "setScriptData": "void", "removeScriptData": "void", "clearScriptData": "void"}[method]
        extra.append("NestedObject")
        if "ScriptData" in method:
            extra.append("ScriptDataStore")
        return args, result, extra, inherited
    if method == "clone":
        return [], owner, [owner], inherited
    if owner == "Note":
        scalar = {"Pitch": "int32_MIDI", "Detune": "int32_cents", "Onset": "int64_blick",
                  "Duration": "int64_blick", "End": "int64_blick", "Lyrics": "JUCE_String",
                  "Phonemes": "JUCE_String", "LanguageOverride": "JUCE_String",
                  "RapAccent": "JUCE_String", "MusicalType": "JUCE_String_sing_or_rap"}
        if method.startswith("get") and method[3:] in scalar:
            result = scalar[method[3:]]
        if method.startswith("set") and method[3:] in scalar:
            args = [(method[3:].lower(), scalar[method[3:]])]; result = "void"
        if method in ("getAttributes", "setAttributes"):
            extra += ["NoteAttributes", "PhonemeAttributes"]
            if method == "getAttributes": result = "native_OBJECT_dictionary_NoteAttributes_projection"
            else: args = [("attributes", "native_OBJECT_dictionary_NoteAttributes_patch")]; result = "void"
        if method == "getRetakes": extra.append("RetakeList")
        if method == "getPitchAutoMode": result = "bool_constant_true_after_Note_RTTI"
        if method == "setTimeRange":
            args = [("onset", "int64_blick"), ("duration", "int64_blick")]; result = "void"
    elif owner == "NoteGroup":
        signatures = {
            "getName": ([], "JUCE_String", []), "getUUID": ([], "JUCE_String", []),
            "setName": ([("name", "JUCE_String")], "void", []),
            "getNumNotes": ([], "int32", ["Note"]),
            "getNote": ([("index", "int32_env_index_base_adjusted")], "Note", ["Note"]),
            "addNote": ([("note", "detached_Note_binding")], "int32_env_index_base_adjusted", ["Note"]),
            "removeNote": ([("index", "int32_env_index_base_adjusted")], "void", ["Note"]),
            "getScale": ([], "native_OBJECT_dictionary_ScaleDefinition", ["ScaleDefinition"]),
            "setScale": ([("scale", "native_OBJECT_dictionary_ScaleDefinition")], "void", ["ScaleDefinition"]),
            "getParameter": ([("parameter", "JUCE_String")], "Automation", ["Automation"]),
            "getNumPitchControls": ([], "int32", ["PitchControl"]),
            "getPitchControl": ([("index", "int32_env_index_base_adjusted")], "PitchControl", ["PitchControl"]),
            "addPitchControl": ([("control", "detached_PitchControl_binding")], "int32_env_index_base_adjusted", ["PitchControl"]),
            "removePitchControl": ([("index", "int32_env_index_base_adjusted")], "void", ["PitchControl"]),
        }
        if method in signatures: args, result, extra = signatures[method]
    elif owner == "NoteGroupReference":
        signatures = {
            "getTimeOffset": ([], "int64_blick", []), "getPitchOffset": ([], "int32_semitones", []),
            "setTimeOffset": ([("offset", "int64_blick")], "void", ["Track"]),
            "setPitchOffset": ([("offset", "int64_Var_conversion_truncated_to_int32_semitones")], "void", ["Track"]),
            "getOnset": ([], "int64_blick", ["NoteGroup"]),
            "getDuration": ([], "int64_blick", ["NoteGroup"]),
            "getEnd": ([], "int64_blick", ["NoteGroup"]),
            "getTarget": ([], "NoteGroup_or_native_VOID_when_no_target", ["NoteGroup"]),
            "setTarget": ([("target", "NoteGroup_binding")], "void", ["NoteGroup"]),
            "isMain": ([], "bool", []), "isMuted": ([], "bool", []),
            "isInstrumental": ([], "bool", []),
            "setMuted": ([("muted", "bool")], "void", ["Track"]),
            "getVoice": ([], "native_OBJECT_dictionary_VoiceParameters_projection", ["VoiceParameters"]),
            "setVoice": ([("voice", "native_OBJECT_dictionary_VoiceParameters_patch")], "void", ["VoiceParameters", "Track"]),
            "setTimeRange": ([("onset", "int64_blick"), ("duration", "int64_blick")], "void", ["Track"]),
        }
        if method in signatures: args, result, extra = signatures[method]
    elif owner == "RetakeList":
        signatures = {
            "getNumTakes": ([], "int32", ["RetakeRecord"]),
            "generateTake": ([("regenerate_duration", "bool"), ("regenerate_pitch", "bool"), ("regenerate_timbre", "bool")], "int32_take_ID", ["RetakeRecord"]),
            "setActiveTake": ([("take_ID", "int32")], "void", ["RetakeRecord"]),
            "deleteTake": ([("take_ID", "int32")], "void", ["RetakeRecord"]),
        }
        if method in signatures: args, result, extra = signatures[method]
    return args, result, extra, inherited

_SCOPE = [
    ('Note.clearScriptData', 0, 0, None),
    ('Note.clone', 0, 0, 'Note'),
    ('Note.getAttributes', 0, 0, None),
    ('Note.getDetune', 0, 0, None),
    ('Note.getDuration', 0, 0, None),
    ('Note.getEnd', 0, 0, None),
    ('Note.getIndexInParent', 0, 0, None),
    ('Note.getLanguageOverride', 0, 0, None),
    ('Note.getLyrics', 0, 0, None),
    ('Note.getMusicalType', 0, 0, None),
    ('Note.getOnset', 0, 0, None),
    ('Note.getParent', 0, 0, 'NestedObject'),
    ('Note.getPhonemes', 0, 0, None),
    ('Note.getPitch', 0, 0, None),
    ('Note.getPitchAutoMode', 0, 0, None),
    ('Note.getRapAccent', 0, 0, None),
    ('Note.getRetakes', 0, 0, 'RetakeList'),
    ('Note.getScriptData', 1, 1, None),
    ('Note.getScriptDataKeys', 0, 0, None),
    ('Note.hasScriptData', 1, 1, None),
    ('Note.isMemoryManaged', 0, 0, None),
    ('Note.removeScriptData', 1, 1, None),
    ('Note.setAttributes', 1, 1, None),
    ('Note.setDetune', 1, 1, None),
    ('Note.setDuration', 1, 1, None),
    ('Note.setLanguageOverride', 1, 1, None),
    ('Note.setLyrics', 1, 1, None),
    ('Note.setMusicalType', 1, 1, None),
    ('Note.setOnset', 1, 1, None),
    ('Note.setPhonemes', 1, 1, None),
    ('Note.setPitch', 1, 1, None),
    ('Note.setRapAccent', 1, 1, None),
    ('Note.setScriptData', 2, 2, None),
    ('Note.setTimeRange', 2, 2, None),
    ('NoteGroup.addNote', 1, 1, None),
    ('NoteGroup.addPitchControl', 1, 1, None),
    ('NoteGroup.clearScriptData', 0, 0, None),
    ('NoteGroup.clone', 0, 0, 'NoteGroup'),
    ('NoteGroup.getIndexInParent', 0, 0, None),
    ('NoteGroup.getName', 0, 0, None),
    ('NoteGroup.getNote', 1, 1, 'Note'),
    ('NoteGroup.getNumNotes', 0, 0, None),
    ('NoteGroup.getNumPitchControls', 0, 0, None),
    ('NoteGroup.getParameter', 1, 1, 'Automation'),
    ('NoteGroup.getParent', 0, 0, 'NestedObject'),
    ('NoteGroup.getPitchControl', 1, 1, 'PitchControl'),
    ('NoteGroup.getScale', 0, 0, None),
    ('NoteGroup.getScriptData', 1, 1, None),
    ('NoteGroup.getScriptDataKeys', 0, 0, None),
    ('NoteGroup.getUUID', 0, 0, None),
    ('NoteGroup.hasScriptData', 1, 1, None),
    ('NoteGroup.isMemoryManaged', 0, 0, None),
    ('NoteGroup.removeNote', 1, 1, None),
    ('NoteGroup.removePitchControl', 1, 1, None),
    ('NoteGroup.removeScriptData', 1, 1, None),
    ('NoteGroup.setName', 1, 1, None),
    ('NoteGroup.setScale', 1, 1, None),
    ('NoteGroup.setScriptData', 2, 2, None),
    ('NoteGroupReference.clearScriptData', 0, 0, None),
    ('NoteGroupReference.clone', 0, 0, 'NoteGroupReference'),
    ('NoteGroupReference.getDuration', 0, 0, None),
    ('NoteGroupReference.getEnd', 0, 0, None),
    ('NoteGroupReference.getIndexInParent', 0, 0, None),
    ('NoteGroupReference.getOnset', 0, 0, None),
    ('NoteGroupReference.getParent', 0, 0, 'NestedObject'),
    ('NoteGroupReference.getPitchOffset', 0, 0, None),
    ('NoteGroupReference.getScriptData', 1, 1, None),
    ('NoteGroupReference.getScriptDataKeys', 0, 0, None),
    ('NoteGroupReference.getTarget', 0, 0, 'NoteGroup'),
    ('NoteGroupReference.getTimeOffset', 0, 0, None),
    ('NoteGroupReference.getVoice', 0, 0, None),
    ('NoteGroupReference.hasScriptData', 1, 1, None),
    ('NoteGroupReference.isInstrumental', 0, 0, None),
    ('NoteGroupReference.isMain', 0, 0, None),
    ('NoteGroupReference.isMemoryManaged', 0, 0, None),
    ('NoteGroupReference.isMuted', 0, 0, None),
    ('NoteGroupReference.removeScriptData', 1, 1, None),
    ('NoteGroupReference.setMuted', 1, 1, None),
    ('NoteGroupReference.setPitchOffset', 1, 1, None),
    ('NoteGroupReference.setScriptData', 2, 2, None),
    ('NoteGroupReference.setTarget', 1, 1, None),
    ('NoteGroupReference.setTimeOffset', 1, 1, None),
    ('NoteGroupReference.setTimeRange', 2, 2, None),
    ('NoteGroupReference.setVoice', 1, 1, None),
    ('RetakeList.clearScriptData', 0, 0, None),
    ('RetakeList.deleteTake', 1, 1, None),
    ('RetakeList.generateTake', 3, 3, None),
    ('RetakeList.getIndexInParent', 0, 0, None),
    ('RetakeList.getNumTakes', 0, 0, None),
    ('RetakeList.getParent', 0, 0, 'NestedObject'),
    ('RetakeList.getScriptData', 1, 1, None),
    ('RetakeList.getScriptDataKeys', 0, 0, None),
    ('RetakeList.hasScriptData', 1, 1, None),
    ('RetakeList.isMemoryManaged', 0, 0, None),
    ('RetakeList.removeScriptData', 1, 1, None),
    ('RetakeList.setActiveTake', 1, 1, None),
    ('RetakeList.setScriptData', 2, 2, None),
]

_BODY_EVIDENCE = {
    'Note.clone': 'captures/revalidation-20261020/remaining-catalogue/static-v1/functions/Note_clone_body.json',
    'Note.getEnd': 'captures/revalidation-20261020/remaining-catalogue/static-v1/functions/Note_getEnd_body.json',
    'Note.getMusicalType': 'captures/revalidation-20261020/remaining-catalogue/static-v1/functions/Note_getMusicalType_body.json',
    'Note.getRapAccent': 'captures/revalidation-20261020/remaining-catalogue/static-v1/functions/Note_getRapAccent_body.json',
    'Note.getRetakes': 'captures/revalidation-20261020/remaining-catalogue/static-v1/functions/Note_getRetakes_body.json',
    'Note.setDetune': 'captures/revalidation-20261020/remaining-catalogue/static-v1/functions/Note_setDetune_body.json',
    'Note.setLanguageOverride': 'captures/revalidation-20261020/remaining-catalogue/static-v1/functions/Note_setLanguageOverride_body.json',
    'Note.setMusicalType': 'captures/revalidation-20261020/remaining-catalogue/static-v1/functions/Note_setMusicalType_body.json',
    'Note.setRapAccent': 'captures/revalidation-20261020/remaining-catalogue/static-v1/functions/Note_setRapAccent_body.json',
    'Note.setTimeRange': 'captures/revalidation-20261020/remaining-catalogue/static-v1/functions/Note_setTimeRange_body.json',
    'NoteGroup.clone': 'captures/revalidation-20261020/remaining-catalogue/static-v1/functions/NoteGroup_clone_body.json',
    'NoteGroup.getParameter': 'captures/revalidation-20261020/remaining-catalogue/static-v1/functions/NoteGroup_getParameter_body.json',
    'NoteGroupReference.clone': 'captures/revalidation-20261020/remaining-catalogue/static-v1/functions/NoteGroupReference_clone_body.json',
    'NoteGroupReference.getDuration': 'captures/revalidation-20261020/remaining-catalogue/static-v1/functions/NoteGroupReference_getDuration_body.json',
    'NoteGroupReference.getEnd': 'captures/revalidation-20261020/remaining-catalogue/static-v1/functions/NoteGroupReference_getEnd_body.json',
    'NoteGroupReference.getOnset': 'captures/revalidation-20261020/remaining-catalogue/static-v1/functions/NoteGroupReference_getOnset_body.json',
    'NoteGroupReference.isMain': 'captures/revalidation-20261020/remaining-catalogue/static-v1/functions/NoteGroupReference_isMain_body.json',
    'NoteGroupReference.isMuted': 'captures/revalidation-20261020/remaining-catalogue/static-v1/functions/NoteGroupReference_isMuted_body.json',
    'NoteGroupReference.setMuted': 'captures/revalidation-20261020/remaining-catalogue/static-v1/functions/NoteGroupReference_setMuted_body.json',
    'NoteGroupReference.setTarget': 'captures/revalidation-20261020/remaining-catalogue/static-v1/functions/NoteGroupReference_setTarget_body.json',
    'NoteGroupReference.setTimeRange': 'captures/revalidation-20261020/remaining-catalogue/static-v1/functions/NoteGroupReference_setTimeRange_body.json',
    'RetakeList.deleteTake': 'captures/revalidation-20261020/remaining-catalogue/static-v1/functions/RetakeList_deleteTake_body.json',
    'RetakeList.generateTake': 'captures/revalidation-20261020/remaining-catalogue/static-v1/functions/RetakeList_generateTake_body.json',
    'RetakeList.getNumTakes': 'captures/revalidation-20261020/remaining-catalogue/static-v1/functions/RetakeList_getNumTakes_body.json',
    'RetakeList.setActiveTake': 'captures/revalidation-20261020/remaining-catalogue/static-v1/functions/RetakeList_setActiveTake_body.json',
}


def _build_methods():
    for qualified, minimum, maximum, declared in _SCOPE:
        owner, method = qualified.split(".")
        args, result, models, inherited = _signature(owner, method, minimum, declared)
        evidence = ["sdk/backend/live/sv_thunk_tables.c", LAYOUT]
        unresolved = []
        if inherited:
            evidence += [NESTED+"/"+method+"_body.json", NESTED+"/register_"+owner+".json"]
        if qualified in _BODY_EVIDENCE:
            evidence += [_BODY_EVIDENCE[qualified], STATIC+"/registrations.json"]
        if "unresolved" in result or any("unresolved" in t for _, t in args):
            unresolved.append("Method-specific native conversion/storage/result remains unresolved; arity is not type proof.")
        if method in ("getAttributes", "setAttributes"):
            evidence += [ATTR+"/bounds-static-v1/attributeBuilder.json", ATTR+"/bounds-static-v1/setAttributes.json"]
        if qualified == "Note.getPitchAutoMode":
            evidence += ["captures/model-inventory-20261023/functions/0x140bbf2e0.json"]
        if qualified == "NoteGroupReference.isInstrumental":
            evidence += ["captures/model-inventory-20261023/functions/0x140baebc0.json"]
        if method in ("getVoice", "setVoice"):
            unresolved += ["Nested vocalModeParams tree representation/accepted keys still unresolved."]
        if owner == "RetakeList" and not inherited:
            evidence += [RETAKE+"/static-v3/serializeTakeList.json"]
        if method == "clone":
            unresolved += ["Complete clone construction/copy/ownership and embedded-container lifetime chain not yet reconstructed."]
        ownership = "value"
        if result == "JUCE_String" or result == "JUCE_String_sing_or_rap":
            ownership = "owned_native_STRING_Var; retain text header at text-0x10; release Var after encoding"
        elif "native_OBJECT" in result or "native_ARRAY" in result:
            ownership = "owned_native_Var_container; recursive children owned by container; encode then native_release"
        elif result in (owner, "Note", "NoteGroup", "RetakeList", "PitchControl", "Automation", "NestedObject_or_null", "NoteGroup_or_native_VOID_when_no_target"):
            ownership = "owned_OBJECT_binding_wrapper_Var; represented raw model has independent owner; release result after handle resolution"
        elif result == "native_Var_or_NULL_tag1415C0ED0_or_rare_VOID_tag1415C0CC0":
            ownership = "owned_native_Var; dynamic tag controls cleanup; ordinary absent key/store returns nativeNULL, second-lookup-missing fallback returns nativeVOID"
        elif result == "void":
            ownership = "no_model_owner; VOID native result"
        METHODS[qualified] = dict(
            receiver=owner,
            arguments=[dict(name=n, type=t, ownership=(
                "borrowed_argument_Var; host native conversion/copy controls storage lifetime")) for n,t in args],
            result=dict(type=result, ownership=ownership),
            models=list(dict.fromkeys([owner]+models)), evidence=list(dict.fromkeys(evidence)),
            unresolved=unresolved,
            arity=dict(min=minimum,max=maximum),
        )


_build_methods()

# Projection schemas are native OBJECT/ARRAY Var values, not raw model fields
# or promises that JSON can encode every accepted native value (notably NaN).
_by_id = {m["id"]: m for m in MODELS}
_by_id["NoteAttributes"]["projection"] = {
    "container": "owned native OBJECT dictionary",
    "scalar_keys": ["rTone", "rIntonation", "dF0VbrMod", "expValueX", "expValueY",
                    "cTimeDispersion", "cPhraseTailDispersion", "cPitchDispersion"],
    "scalar_presence": "Each float32 converts to DOUBLE and is emitted only if not NaN.",
    "always_keys": ["phonemes", "muted", "evenSyllableDuration", "languageOverride", "phonesetOverride"],
    "phonemes": "owned native ARRAY of OBJECT dictionaries; first three record floats omitted when NaN; strength always emitted, including NaN",
    "patch": "Missing fields preserve canonical value. Missing phonemes preserves array; present array clears/rebuilds 20-byte records. No alt field in getter.",
    "evidence": [ATTR+"/bounds-static-v1/attributeBuilder.json", ATTR+"/bounds-static-v1/setAttributes.json", LAYOUT+":179"],
}
_by_id["PhonemeAttributes"]["projection"] = {
    "keys": {"leftOffset": "float32@0", "position": "float32@4", "activity": "float32@8", "strength": "float32@12"},
    "validation": "Setter finite position/activity clamp0..1 and strength -1..1; leftOffset directly converts; raw word4 is not a getter key.",
    "evidence": [ATTR+"/bounds-static-v1/attributeBuilder.json", ATTR+"/bounds-static-v1/setAttributes.json", LAYOUT+":192"],
}
_by_id["ScaleDefinition"]["projection"] = {
    "container": "owned native OBJECT dictionary {type:STRING,root:STRING}",
    "setter": "Requires both keys to write paired fields; key values convert through String operation; unknown names independently fall back enum0.",
    "undo": "Official scale setter does not create undo; must not infer Note transaction semantics.",
    "evidence": [LAYOUT+":299", LAYOUT+":348"],
}
_by_id["VoiceParameters"]["projection"] = {
    "container": "owned native OBJECT dictionary",
    "keys": ["paramLoudness", "paramTension", "paramBreathiness", "paramGender", "paramToneShift",
             "consonantStrength", "vocalModeParams", "singers", "spacing"],
    "presence": "NaN scalar overrides omitted. vocalModePreset and vocalModeInherited are not exposed by getVoice.",
    "evidence": [LAYOUT+":954"],
}

for _owner, _allocation, _copy in (("Note", "0x138", "0x140BEAAD0"),
                                  ("NoteGroup", "0x2D0", "0x140C12F20"),
                                  ("NoteGroupReference", "0x218", "0x140C0D4B0")):
    _evidence = STATIC+"/functions/"+_owner+"_clone_body.json"
    _by_id[_owner]["clone"] = {
        "allocation_bytes": _allocation, "copy_constructor": _copy,
        "wrap": "env vtable+8 maps new raw model to independent binding wrapper; OBJECT result retains wrapper at+8",
        "evidence": [_evidence],
    }

_NOTE_CRUD = "captures/revalidation-20261018/note-collection-setters-v1"
MODELS.extend([
    model("NoteCollectionUndoAction", "native_undo_action", "ctor 0x140773750; vtable 0x14159DAF0; native add allocates392 bytes", [
        field("target_path", "0x08", "native model-resolution path constructed by D9A550", "owned_path", _NOTE_CRUD+"/static-v2/pointCollectionActionCtor.json"),
        field("first_perform", "0x40", "uint8", "value", _NOTE_CRUD+"/static-v2/pointCollectionActionCtor.json"),
        field("index", "0x48", "int32", "value", _NOTE_CRUD+"/static-v2/pointCollectionActionCtor.json"),
        field("operation_direction", "0x4C", "uint8", "value", _NOTE_CRUD+"/static-v2/pointCollectionActionCtor.json"),
        field("note_snapshot", "0x50", "Note (ctor BEACD0 then payload copy BE9440)", "embedded_owned_snapshot", _NOTE_CRUD+"/static-v2/pointCollectionActionCtor.json"),
    ], [rel("Note", "contains embedded payload snapshot; redo insertion allocates/copies a NEW Note", _NOTE_CRUD+"/static-v4/actionInsert.json"),
        rel("NoteGroup", "resolves target path+RTTI before applying insertion/removal with history0", _NOTE_CRUD+"/static-v4/actionInsert.json")],
        lifetime("Ctor copies Note under collection lock; shared target resolver path", "UndoManager action destruction; full destructor pending", "Action history discard; inserted child lifetime independent of embedded snapshot", _NOTE_CRUD+"/static-v2/pointCollectionActionCtor.json", "UndoManager owns action; no public retain"),
        [_NOTE_CRUD+"/static-v2/pointCollectionActionCtor.json", _NOTE_CRUD+"/static-v4/actionInsert.json", LAYOUT+":2322"],
        ["Complete base path fields, vtable destructor and all snapshot copy member dependencies."]),
    model("RetakeInsertDeleteUndoAction", "native_undo_action", "ctor0x1407701E0; vtable0x14159D258", [
        field("target_path", "0x08", "native model-resolution path constructed by D9A550", "owned_path", RETAKE+"/static-v2/insertDeleteActionCtor.json"),
        field("first_perform", "0x40", "uint8", "value", RETAKE+"/static-v2/insertDeleteActionCtor.json"),
        field("take_ID", "0x48", "int32", "value", RETAKE+"/static-v2/insertDeleteActionCtor.json"),
        field("operation_direction", "0x4C", "uint8", "value", RETAKE+"/static-v2/insertDeleteActionCtor.json"),
        field("take_snapshot", "0x50", "RetakeRecord 24-byte inline copy (all six words, including auxiliary)", "embedded_value", RETAKE+"/static-v2/insertDeleteActionCtor.json"),
    ], [rel("RetakeList", "resolve target model through path and RTTI, then insert/delete without new history", RETAKE+"/static-v2/insertDeleteUndo.json"),
        rel("RetakeRecord", "copies ID, liked, all three seeds and auxiliary from selected take", RETAKE+"/static-v2/insertDeleteActionCtor.json")],
        lifetime("Constructed with selected take ID and direction; snapshots complete record", "UndoManager action destruction", "Action history disposal", RETAKE+"/static-v2/insertDeleteActionCtor.json", "UndoManager owns action"),
        [RETAKE+"/static-v2/insertDeleteActionCtor.json"], ["Complete action destructor/base model-path structure."]),
    model("RetakeActiveUndoAction", "native_undo_action", "undo0x140C16A80; redo0x140C169D0", [
        field("target_path", "0x08", "native model-resolution path", "owned_path", RETAKE+"/static-v2/activeUndo.json"),
        field("old_take_ID", "0x48", "int32", "value", RETAKE+"/static-v2/activeUndo.json"),
        field("new_take_ID", "0x4C", "int32", "value", RETAKE+"/static-v2/activeRedo.json"),
    ], [rel("RetakeList", "resolves RTTI target then BF3DC0(old/new ID,history0)", RETAKE+"/static-v2/activeRedo.json")],
        lifetime("Native setActiveTake history path", "UndoManager action destruction", "Action history disposal", RETAKE+"/static-v2/activeUndo.json", "UndoManager owns action"),
        [RETAKE+"/static-v2/activeUndo.json", RETAKE+"/static-v2/activeRedo.json"], ["Complete constructor/base path/destructor and allocation size."]),
])
for _method in ("NoteGroup.addNote", "NoteGroup.removeNote"):
    METHODS[_method]["models"].append("NoteCollectionUndoAction")
    METHODS[_method]["evidence"].append(_NOTE_CRUD+"/static-v2/pointCollectionActionCtor.json")
for _method in ("RetakeList.generateTake", "RetakeList.deleteTake"):
    METHODS[_method]["models"].append("RetakeInsertDeleteUndoAction")
    METHODS[_method]["evidence"].append(RETAKE+"/static-v2/insertDeleteActionCtor.json")
METHODS["RetakeList.setActiveTake"]["models"].append("RetakeActiveUndoAction")
METHODS["RetakeList.setActiveTake"]["evidence"].extend([RETAKE+"/static-v2/activeUndo.json", RETAKE+"/static-v2/activeRedo.json"])

# Every Note setter uses the Group transaction owner when attached, while
# detached setter paths skip that Group history. Reference setters use Track's
# distinct Ref bracket; the two must not be represented as one raw write API.
for _qualified, _record in METHODS.items():
    _owner, _method = _qualified.split(".")
    if _owner == "Note" and _method.startswith("set") and _method != "setScriptData":
        _record["models"] = list(dict.fromkeys(_record["models"]+["NoteGroup"]))
        _record["evidence"].append(LAYOUT+":1772")
    if _owner == "NoteGroupReference" and _method.startswith("set") and _method != "setScriptData":
        _record["models"] = list(dict.fromkeys(_record["models"]+["Track"]))
        _record["evidence"].append(LAYOUT+":917")

FRESH = "captures/model-inventory-20261023/functions/"
_by_id["Note"]["fields"].append(field("own_identity", "0x40", "JUCE String generated from fresh identifier", "owned_string", FRESH+"0x140beacd0.json"))
_by_id["Note"]["lifetime"]["release"] += "; deleting destructor76B9B0 invokes BE99A0, then frees only when flags&1"
_by_id["Note"]["lifetime"]["evidence"].append(FRESH+"0x14076b9b0.json")
_by_id["Note"]["clone"]["copy_chain"] = "BEAAD0 -> default ctorBEACD0 -> payload copierBE9440"
_by_id["Note"]["clone"]["evidence"].append(FRESH+"0x140beaad0.json")
_by_id["NoteGroup"]["clone"]["copy_chain"] = "fresh NestedObject links/provider0 and own UUID40 -> content copyC09E90 (fresh UUID preserved)"
_by_id["NoteGroup"]["clone"]["evidence"].append(FRESH+"0x140c12f20.json")
_by_id["NoteGroupReference"]["clone"]["copy_chain"] = "fresh links/provider0,own UUID40/main0 -> contentC092B0, retain/copy targetUUID48 and borrowed targetGroup200; does not clone target Group"
_by_id["NoteGroupReference"]["clone"]["evidence"].append(FRESH+"0x140c0d4b0.json")
_by_id["NoteGroupReference"]["fields"].extend([
    field("own_identity", "0x40", "JUCE String generated from fresh identifier", "owned_string", FRESH+"0x140c0d4b0.json"),
    field("local_database_descriptor", "0x80", "native descriptor String fields, distinct from acoustic+C0", "embedded_owned_strings", FRESH+"0x140c0d4b0.json"),
    field("retakes", "0x198", "RetakeList", "embedded_owned_model", FRESH+"0x140c0d4b0.json"),
])
_by_id["NoteGroupReference"]["relationships"].append(rel("RetakeList", "owns embedded reference retakes at+198, cloned records/metadata independently", FRESH+"0x140c0d4b0.json"))
_by_id["RetakeList"]["native_identity"] = "RTTI m0wnnzNjbr; primary vtable0x14159D1C8; embedded Note+C8 or Ref+198"
_by_id["RetakeList"]["lifetime"]["construct"] = "BF3B40 initializes links/provider0,collection data0/cap0/count0,activeID0; allocates24B default record ID0,liked0,seeds0,aux=-1 and inserts pointer"
_by_id["RetakeList"]["lifetime"]["evidence"].append(FRESH+"0x140bf3b40.json")
_by_id["RetakeList"]["relationships"].append(rel("NoteGroupReference", "also embedded at Ref+198; provider set to owning Ref", FRESH+"0x140c0d4b0.json"))
_by_id["RetakeList"]["unresolved"] = ["Complete base graph and list destructor; record auxiliary word semantics."]
_by_id["VoiceParameters"]["offset_basis"] = "Relative to acoustic subobject at Ref+0xC0; SV_REF_VOICE_* constants are Ref-absolute (field offset+0xC0)."
_by_id["ScaleDefinition"]["offset_basis"] = "Relative to embedded pair at Group+0x298; SV_GROUP_FIELD_SCALE_* constants are Group-absolute (field offset+0x298)."
_by_id["NoteAttributes"]["offset_basis"] = "Relative to embedded attrs at Note+0x80; language field aliases Note+0xB8."
_by_id["PhonemeAttributes"]["offset_basis"] = "Relative to a 20-byte contiguous phoneme record."
_by_id["RetakeRecord"]["offset_basis"] = "Relative to each independent 24-byte take allocation or equivalent inline snapshot."
# The seven descriptor String slots belong to the shared descriptor model;
# retaining their flattened aliases here would duplicate its offset ownership.
_by_id["NoteGroupReference"]["fields"].append(field("string_B8", "0xB8", "JUCE String; semantics unresolved; outside seven-slot database descriptor", "owned_string", FRESH+"0x140c0d4b0.json"))
_by_id["VoiceParameters"]["native_identity"] = "Polymorphic acoustic model subobject at Reference+0xC0; primary table0x14158F188; ctor0x140C18EE0"
_by_id["VoiceParameters"]["fields"].extend([
    field("index_provider", "0x28", "polymorphic parent/provider pointer (bound to owning Ref)", "borrowed", FRESH+"0x140c0d4b0.json"),
    field("unresolved_44", "0x44", "uint32 storage initialized0x7FC00000; semantic field unresolved", "value", FRESH+"0x140c18ee0.json"),
    field("unresolved_48", "0x48", "uint32 storage initialized0x7FC00000; semantic field unresolved", "value", FRESH+"0x140c18ee0.json"),
    field("unresolved_50", "0x50", "uint64 storage initialized0x000000007FC00000; semantic fields unresolved", "value", FRESH+"0x140c18ee0.json"),
    field("unresolved_58", "0x58", "uint32 storage initialized2", "value", FRESH+"0x140c18ee0.json"),
    field("unresolved_5C", "0x5C", "uint32 storage initialized2", "value", FRESH+"0x140c18ee0.json"),
    field("unresolved_B8", "0xB8", "JUCE String initializedempty; semantic field unresolved", "owned_string", FRESH+"0x140c18ee0.json"),
    field("unresolved_C0", "0xC0", "pointer-width storage initialized0; semantic type unresolved", "unresolved", FRESH+"0x140c18ee0.json"),
    field("unresolved_C8", "0xC8", "uint32 storage initialized0", "value", FRESH+"0x140c18ee0.json"),
])
_by_id["NoteGroup"]["fields"].extend([
    field("automation_data", "0x48", "Automation**", "owned_children", FRESH+"0x140c09e90.json"),
    field("automation_capacity", "0x50", "int32", "value", FRESH+"0x140c09e90.json"),
    field("automation_count", "0x54", "int32", "value", FRESH+"0x140c09e90.json"),
    field("secondary_automation_data", "0x170", "Automation** (distinct array)", "owned_children", FRESH+"0x140c09e90.json"),
    field("secondary_automation_capacity", "0x178", "int32", "value", FRESH+"0x140c09e90.json"),
    field("secondary_automation_count", "0x17C", "int32", "value", FRESH+"0x140c09e90.json"),
])
_by_id["NoteGroup"]["clone"]["children"] = "C09E90 separately allocates/copies144B Automation children in48/170 arrays;312B Notes in locked58 collection preserve source Note UUID40 and rebind parent; PitchControl+180 clones through primary slot11 and binds NestedObject+8 parent. Native Var metadata30 uses generic7A48F0, not blanket recursive deep-copy proof."
_by_id["NoteGroup"]["clone"]["evidence"].append(FRESH+"0x140c09e90.json")
_by_id["NoteGroupReference"]["clone"]["content_copy"] = "C092B0 copies instrumental/local seven-String descriptor/acoustic block/offset/range/muted/retakes/metadata; optional owned144B Automation curve at208 is separately cloned and rebound; targetGroup remains borrowed."
_by_id["NoteGroupReference"]["clone"]["evidence"].append(FRESH+"0x140c092b0.json")
_by_id["NoteGroupReference"]["fields"].append(field("optional_curve", "0x208", "Automation* orNULL; cloned viaBE8C20", "owned_child", FRESH+"0x140c092b0.json"))
_by_id["Note"]["clone"]["payload_copy"] = "BE9440 retains lyrics48/phonemes50/accent58, copies scalar60..78,attrs80 viaBEA410,retake active110/records100 and metadataF8,provider rebinding; generic metadata30 uses Var copy; clone130 recursively copied when present. Standalone Note own UUID40 remains constructor-generated; Group clone explicitly replaces child UUID with source UUID."
_by_id["Note"]["clone"]["evidence"].append(FRESH+"0x140be9440.json")
_by_id["Note"]["lifetime"]["evidence"].append(FRESH+"0x140be99a0.json")

MODELS.append(model(
    "VoiceDatabaseDescriptor", "native_seven_String_descriptor", "seven consecutive8-byte JUCE String slots; Ref-local at+0x80, resolver returns independent owned slots", [
        field(name, hex(8*i), "JUCE String UTF-8 text pointer", "independent_owned_string",
              ["sdk/backend/live/sv_voice.c:58", LAYOUT+":1905", LAYOUT+":1960"])
        for i,name in enumerate(("name", "language", "phoneset", "language_override", "phoneset_override", "backend", "version"))
    ], [rel("NoteGroupReference", "canonical local descriptor at+80; effective getter may inherit typed parent Track mainRef descriptor", LAYOUT+":1905"),
        rel("VoiceParameters", "distinct adjacent acoustic model at Ref+C0; descriptor identity is not acoustic overrides", LAYOUT+":1931")],
    lifetime("Local constructor initializes empty strings with version -2; C13070 effective resolver returns7 fresh owned String references",
             "709AF0 releases slots6..0 without nulling; all7 must be initialized/nonNULL. Ref setterC0F490 consumes seven caller-owned inputs even on equal/noop path",
             "Local slots overwritten/ref destroyed; independent resolved copies survive source overwrite until released",
             LAYOUT+":1938", "Each of7 owned String text buffers has atomic refcount at text-0x10; copy retains each independently"),
    [LAYOUT+":1905", LAYOUT+":1931", LAYOUT+":1960", "sdk/backend/live/sv_voice.c:58"],
    ["A descriptor proves local/effective project binding only; installed/activated manager inventory is a separate model."]
))
_by_id["NoteGroupReference"]["relationships"].append(rel("VoiceDatabaseDescriptor", "embeds local seven-String descriptor at80", LAYOUT+":1931"))
_by_id["NoteGroupReference"]["fields"] = [dict(f,type="VoiceDatabaseDescriptor") if f["name"]=="local_database_descriptor" else f for f in _by_id["NoteGroupReference"]["fields"]]
_by_id["VoiceParameters"]["relationships"].append(rel("NestedObject", "polymorphic native acoustic subobject with vptr0/provider28; host binds parent using vtable slot2 at adjusted Ref+C0", FRESH+"0x140c0d4b0.json"))
METHODS["NoteGroupReference.clone"]["models"].extend(["VoiceDatabaseDescriptor", "RetakeList", "Automation", "VoiceParameters"])
METHODS["NoteGroup.clone"]["models"].extend(["Note", "Automation", "PitchControl"])
METHODS["Note.clone"]["models"].extend(["NoteAttributes", "PhonemeAttributes", "RetakeList"])
METHODS["RetakeList.generateTake"]["evidence"].append(RETAKE+"/static-v1/generateTakeCore.json")
METHODS["RetakeList.generateTake"]["behavior"] = "Native boolean arguments independently select new duration/pitch/timbre seed maxima+1; false copies active take seed. New ID=lastID+1,liked0,aux=maxaux+1. This is seed data generation, not an audio synthesis completion guarantee."
for _qualified in ("NoteGroup.addPitchControl", "NoteGroup.removePitchControl"):
    METHODS[_qualified]["evidence"].append("captures/revalidation-20261018/pitch-control-mutations-v1/static-v1/functions/"+_qualified.replace(".", "_")+".json")

_by_id["NoteAttributes"]["lifetime"]["retain"] = "BEA410 independently allocates/copies20-byte phoneme records with raw memcpy (including fifth word), copies float bits/booleans, atomically retains language/phoneset String buffers; no separate attrs model retain"
_by_id["NoteAttributes"]["lifetime"]["release"] = "728290 decrements phoneset+40/language+38 String refs (free at-1), resets phoneme count+2C, frees array+20 throughA16150"
_by_id["NoteAttributes"]["lifetime"]["evidence"].extend([FRESH+"0x140bea410.json", FRESH+"0x140728290.json"])
_by_id["PhonemeAttributes"]["lifetime"]["construct"] = "BEA410 copies entire20-byte record into independent contiguous allocation, including unresolved fifth word"
_by_id["PhonemeAttributes"]["lifetime"]["evidence"].append(FRESH+"0x140bea410.json")
_by_id["RetakeList"]["lifetime"]["release"] = "76B570 clears owned record collection through70FCA0, resets count44, frees pointer array38 viaA16150, disposes generic metadata30 via710EE0/free, then NestedObject base709990"
_by_id["RetakeList"]["lifetime"]["retain"] = "770310 allocates separate24-byte records and copies all six storage words incl liked byte/aux; generic metadata uses Var copy independently"
_by_id["RetakeList"]["lifetime"]["evidence"].extend([FRESH+"0x14076b570.json", FRESH+"0x140770310.json"])
_by_id["RetakeList"]["unresolved"] = ["Auxiliary record word semantics; shared generic Var metadata does not imply recursive arbitrary-value deep copy."]
_by_id["Note"]["lifetime"]["release"] = "Deleting76B9B0->BE99A0 deletes clone130 by virtual slot0(flags1), destroys embeddedRetakesC8 via76B570 and attrs80 via728290, releases own identity40/lyrics48/phonemes50/accent58 String refs, disposes generic metadata30 and NestedObject base709990; flags&1 then frees raw Note"
_by_id["Note"]["lifetime"]["evidence"].extend([FRESH+"0x140be99a0.json", FRESH+"0x14076b570.json", FRESH+"0x140728290.json"])
METHODS["Note.clone"]["unresolved"] = ["Generic metadata Var copy can share refcounted payload; arbitrary script-data recursive deep-copy semantics are not established by raw model clone."]
METHODS["Note.clone"]["evidence"].extend([FRESH+"0x140be9440.json", FRESH+"0x140bea410.json", FRESH+"0x140770310.json", FRESH+"0x140be99a0.json"])

_scale = _by_id["ScaleDefinition"]
_scale["enum_values"] = {
    "type": dict(enumerate(("Major", "NaturalMinor", "HarmonicMinor", "MelodicMinor", "MajorPentatonic",
                             "MinorPentatonic", "MajorBlues", "MinorBlues", "Dorian", "Phrygian", "Lydian",
                             "Mixolydian", "Locrian", "WholeTone", "Octatonic"))),
    "root": dict(enumerate(("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"))),
    "fallback": "Type-to-String default Major; invalid root index projects C. Setter unknown type/root each normalize to enum0.",
    "evidence": ["captures/revalidation-20261018/group-scale-v1/dependencies-v2/scaleTypeToString.json",
                 "captures/revalidation-20261018/group-roots-v1/static-v1/rootsInit.json",
                 "captures/revalidation-20261018/group-roots-v1/static-v1/rootToString.json",
                 "captures/revalidation-20261018/group-scale-setters-v1/static-v1/typeParser.json",
                 "captures/revalidation-20261018/group-scale-setters-v1/static-v1/rootParser.json"],
}
_scale["unresolved"] = []
_by_id["NoteAttributes"]["limits"] = ["Malformed container/type-coercion testing is outside this layout inventory; native structure is not its JSON projection."]
_by_id["NoteAttributes"]["unresolved"] = []
for _model in MODELS:
    if _model["id"] == "VoiceDatabaseDescriptor":
        _model["limits"] = _model["unresolved"]
        _model["unresolved"] = []

MODELS.append(model("VocalModeParameterNode", "native_sentinel_linked_container_node",
    "Vocal-mode collection node traversed by BCBF20; exact container C++ identity pending ctor/copy closure", [
        field("next", "0x00", "VocalModeParameterNode* or sentinel", "container_link", FRESH+"0x140bcbf20.json"),
        field("name", "0x10", "JUCE String mode name", "owned_string", FRESH+"0x140bcbf20.json"),
        field("pitch", "0x18", "float32", "value", FRESH+"0x140bcbf20.json"),
        field("timbre", "0x1C", "float32", "value", FRESH+"0x140bcbf20.json"),
        field("pronunciation", "0x20", "float32", "value", FRESH+"0x140bcbf20.json"),
    ], [rel("VoiceParameters", "sentinel at acoustic+78; getter follows node.next until sentinel, dictionary uses mode String key and pitch/timbre/pronunciation DOUBLE values", FRESH+"0x140bcbf20.json")],
    lifetime("Native collection ctor/copy allocators pending reconstruction", "Owning acoustic collection destructor pending reconstruction",
             "Acoustic destruction or collection replacement", FRESH+"0x140bcbf20.json", "Raw node borrowed while collection lives; projected native dictionary independently owns String/Var copies"),
    [FRESH+"0x140bcbf20.json", FRESH+"0x140c18d60.json"],
    ["Node+8 linkage, allocation size, exact native container identity, insertion/erase/destructor ownership closure."]
))
_by_id["VoiceParameters"]["relationships"].append(rel("VocalModeParameterNode", "owns sentinel-linked mode nodes with mode String and three float32 dimensions", FRESH+"0x140bcbf20.json"))
_by_id["VoiceParameters"]["projection"]["vocalModeParams"] = "OBJECT dictionary {modeName: OBJECT {pitch:DOUBLE,timbre:DOUBLE,pronunciation:DOUBLE}}; all three float fields always emitted, including nonfinite values; node-name String is interned for key"
_by_id["VoiceParameters"]["projection"]["evidence"].append(FRESH+"0x140bcbf20.json")
_by_id["VoiceParameters"]["lifetime"]["retain"] = "C18D60 copies scalar storage bits, retains preset68/other StringB8, independently copies node collection via76FED0 and transfers staged nodes via721820/7115B0; raw acoustic subobject has no separate wrapper retain"
_by_id["VoiceParameters"]["lifetime"]["evidence"].append(FRESH+"0x140c18d60.json")
for _qualified in ("NoteGroupReference.getVoice", "NoteGroupReference.setVoice"):
    METHODS[_qualified]["models"].append("VocalModeParameterNode")
    METHODS[_qualified]["evidence"].append(FRESH+"0x140bcbf20.json")
    METHODS[_qualified]["unresolved"] = ["Complete native mode-node construction/destruction and setVoice nested patch/coercion parser still unresolved; getter keys/types/ownership now reconstructed."]
for _model in MODELS:
    if _model["id"] in ("RetakeInsertDeleteUndoAction", "NoteCollectionUndoAction"):
        _model["fields"].append(field("secondary_path", "0x20", "NativeObjectPath", "owned_path", FRESH+("0x140770280.json" if _model["id"]=="RetakeInsertDeleteUndoAction" else "0x140773810.json")))
        _model["lifetime"]["release"] = ("773810 destroys embedded Note snapshot50 viaBE99A0, then" if _model["id"]=="NoteCollectionUndoAction" else "770280 destroys inline value action:")+" NativeObjectPath20 and08 via7035C0; flags&1 frees action allocation"
        _model["lifetime"]["evidence"].append(FRESH+("0x140770280.json" if _model["id"]=="RetakeInsertDeleteUndoAction" else "0x140773810.json"))
        _model["relationships"].append(rel("NativeObjectPath", "two independently owned native target/context paths at08 and20", _model["lifetime"]["evidence"][-1]))

_by_id["VoiceParameters"]["projection"]["setter_mode_patch"] = {
    "absent": "Missing vocalModeParams preserves native collection.",
    "present_object": "Present DynamicObject clears existing collectionRef130 (=acoustic70), iterates mode-name dictionary keys, skips values not castable to DynamicObject.",
    "dimensions": "Each nested pitch/timbre/pronunciation defaults0, present convertible field uses Var slot20 DOUBLE -> float32 clamp0..150 (NaN/negative falls to0), stores node18/1C/20.",
    "insertion": "loc140763BE0(collection,temporary,keyString) resolves/inserts native node; getter later projects all3 dimensions.",
    "evidence": [FRESH+"0x140bab510.json"],
}
_by_id["VoiceParameters"]["projection"]["setter_singers"] = {
    "conversion": "Present singers converts Var slot10 to integer then clamps1..16.",
    "database_constraint": "Resolves effective seven-String descriptor, host manager lookup; if returned database virtualslot6(+30) returns true, forces singers1. This is host capability gating, not inventory proof.",
    "ownership": "Lookup shared pair control block released with strong counter+8 and weak counter+C; all7 resolved Strings released.",
    "evidence": [FRESH+"0x140bab510.json"],
}
METHODS["NoteGroupReference.setVoice"]["models"].append("VoiceDatabaseDescriptor")
METHODS["NoteGroupReference.setVoice"]["evidence"].append(FRESH+"0x140bab510.json")
for _model in MODELS:
    if _model["id"]=="RetakeActiveUndoAction":
        _model["native_identity"] = "80-byte action; vtable0x14159D218; inline ctor in BF3DC0; undoC16A80/redoC169D0"
        _model["fields"].append(field("first_perform", "0x40", "uint8 initialized1", "value", RETAKE+"/static-v1/setActiveTakeCore.json"))
        _model["lifetime"]["construct"] = "BF3DC0 changed/validID/history1 allocates80B, constructs NativeObjectPath+8 viaD9A550, initializes first-perform40=1,oldID48,newID4C, transfers action to model vtable+38"
        _model["lifetime"]["evidence"].append(RETAKE+"/static-v1/setActiveTakeCore.json")
        _model["unresolved"] = ["Deleting destructor slot0 and shared action base path cleanup dependency."]

MODELS.append(model("VocalModeParameterMap", "native_hash_container",
    "775B40 constructs MSVC unordered-map-shaped layout:float max load,circular list,size,bucket vector,mask,bucket count; JUCE String -> three float32 values", [
        field("max_load_factor", "0x00", "float32 initialized1.0", "value", FRESH+"0x140775b40.json"),
        field("sentinel", "0x08", "40-byte circular-list sentinel pointer", "owned_allocation", FRESH+"0x140775b40.json"),
        field("size", "0x10", "uint64 node count", "value", FRESH+"0x14076fed0.json"),
        field("buckets_begin", "0x18", "VocalModeParameterNode**", "owned_bucket_vector", FRESH+"0x140775b40.json"),
        field("buckets_end", "0x20", "VocalModeParameterNode**", "allocation_end_pointer", FRESH+"0x140775b40.json"),
        field("buckets_capacity_end", "0x28", "VocalModeParameterNode**", "allocation_capacity_pointer", FRESH+"0x140775b40.json"),
        field("mask", "0x30", "uint64 initialized7", "value", FRESH+"0x140775b40.json"),
        field("bucket_count", "0x38", "uint64 initialized8", "value", FRESH+"0x140775b40.json"),
    ], [rel("VoiceParameters", "embedded at acoustic70 (Ref130); native map includes list and hash-bucket index", FRESH+"0x140c18ee0.json"),
        rel("VocalModeParameterNode", "owns40B nodes and40B sentinel; initial bucket vector128B has16 pointers all sentinel", FRESH+"0x140775b40.json")],
    lifetime("775B40 allocates40B sentinel,128B bucket vector and initializes empty8-bucket state",
             "Acoustic70A790 destroys bucket vector via701120(map18),list via710A50(sentinel),frees sentinel9E598C",
             "Map clear/replacement destroys nodes; owning acoustic destruction invalidates entire map",
             FRESH+"0x140775b40.json", "76FED0 independently allocates40B nodes or reuses existing nodes, atomically retains name String, copies12B triple; deletes surplus node/String owners; parentC18D60 rebuilds buckets via721820/7115B0"),
    [FRESH+"0x140775b40.json", FRESH+"0x14076fed0.json", FRESH+"0x140c18d60.json", FRESH+"0x14070a790.json"],
    ["Complete hash-key function/equality and bucket rebuild helper contracts; insertion/deletion exception/allocation paths."]
))
for _model in MODELS:
    if _model["id"]=="VocalModeParameterNode":
        _model["native_identity"] = "40-byte circular doubly linked hash-map list node; key JUCE String+10 and12-byte float triple+18"
        _model["fields"].append(field("previous", "0x08", "VocalModeParameterNode* or sentinel", "container_link", FRESH+"0x14076fed0.json"))
        _model["lifetime"]["construct"] = "76FED0 allocates40B per new node, retains source name String and copies12-byte triple; writes next/previous links"
        _model["lifetime"]["release"] = "76FED0 surplus deletion decrements nameString(text-10) and9E598C-frees node; whole-map list destructor closure pending710A50"
        _model["lifetime"]["evidence"].append(FRESH+"0x14076fed0.json")
        _model["relationships"].append(rel("VocalModeParameterMap", "owned circular-list node; sentinel and bucket index govern lifetime", FRESH+"0x140775b40.json"))
        _model["unresolved"] = ["Complete whole-map erase/list-destructor helper closure and key-hash/equality semantics."]
_by_id["VoiceParameters"]["fields"] = [dict(f,type="VocalModeParameterMap",ownership="embedded_owned_hash_container") if f["name"]=="vocal_mode_parameters" else f for f in _by_id["VoiceParameters"]["fields"]]
_by_id["VoiceParameters"]["relationships"].append(rel("VocalModeParameterMap", "embedded native map at70; node pointer at78 is map sentinel, not a tree root", FRESH+"0x140775b40.json"))
_by_id["VoiceParameters"]["lifetime"]["release"] = "Deleting718FC0 calls70A790: releasesStringB8, destroys map buckets at88 via701120,list nodes atsentinel78 via710A50, frees sentinel, releasespreset68, destroys NestedObject base709990; flags&1 then rawfree. Embedded Ref destructor calls70A790 directly without freeing acoustic subobject."
_by_id["VoiceParameters"]["lifetime"]["evidence"].extend([FRESH+"0x140718fc0.json", FRESH+"0x14070a790.json"])
_by_id["NoteGroupReference"]["fields"].append(field("string_190", "0x190", "JUCE String UTF-8 text pointer; semantic label unresolved", "owned_string", FRESH+"0x14076b3e0.json"))
_by_id["NoteGroupReference"]["lifetime"]["release"] = "Deleting76B530->76B3E0 virtual-deletes owned snapshot210 and optionalcurve208; destroys embeddedRetakes198, String190, embedded acousticC0 via70A790, StringB8, seven-String descriptor80 via709AF0, UUID48/40,metadata30,base709990; flags&1 frees rawRef. Borrowed targetGroup200 is not deleted."
_by_id["NoteGroupReference"]["lifetime"]["evidence"].extend([FRESH+"0x14076b530.json", FRESH+"0x14076b3e0.json", FRESH+"0x14070a790.json"])
_by_id["NoteGroup"]["lifetime"]["release"] = "Deleting774230->76DE10 resets deferred2BC/frees2B0; destroys locked control180 and Note58 collections through76DF00; clears owned Automation arrays170/48 via70FA00 then frees arrays; releasesUUID40/name38; disposesmetadata30; base709990; flags&1 frees rawGroup. Embedded Track mainGroup destructor uses76DE10 without freeing subobject."
_by_id["NoteGroup"]["lifetime"]["evidence"].extend([FRESH+"0x140774230.json", FRESH+"0x14076de10.json"])
for _qualified in ("NoteGroupReference.getVoice", "NoteGroupReference.setVoice", "NoteGroupReference.clone"):
    METHODS[_qualified]["models"].append("VocalModeParameterMap")

_by_id["VoiceParameters"]["unresolved"] = ["Semantic names/types for unexposed scalar words44/48/50/54/58/5C/C0/C4/C8 and StringB8.", "Complete native mode-map key hash/equality and rebuild helpers."]
_by_id["NoteGroup"]["unresolved"] = ["Full shared base-class hierarchy from RTTI; complete auxiliary note/control cache layout and both locked collection destructor closures."]
_by_id["NoteGroupReference"]["unresolved"] = ["Full shared base-class hierarchy; semantic StringB8/String190 names, complete effective range/overlay and snapshot-chain payload structure."]
METHODS["Note.clone"]["limits"] = METHODS["Note.clone"]["unresolved"]
METHODS["Note.clone"]["unresolved"] = []
for _qualified in ("NoteGroupReference.getVoice", "NoteGroupReference.setVoice"):
    METHODS[_qualified]["unresolved"] = ["Native mode-map hash/equality and insertion/whole-map destruction helper contracts remain incomplete."]
    if _qualified.endswith("setVoice"):
        METHODS[_qualified]["unresolved"].append("Full database capability lookup model dependency and all scalar parser branches not yet annotated here.")

for _model in MODELS:
    if _model["id"]=="RetakeActiveUndoAction":
        _model["fields"].append(field("secondary_path", "0x20", "NativeObjectPath", "owned_path", FRESH+"0x140769e10.json"))
        _model["lifetime"]["release"] = "769E10 destroys paths20 and08 via7035C0; flags&1 frees80-byte action. Old/new IDs are inline scalars with no record allocation."
        _model["lifetime"]["evidence"].append(FRESH+"0x140769e10.json")
        _model["relationships"].append(rel("NativeObjectPath", "owns independently cleaned target/context paths08/20", FRESH+"0x140769e10.json"))
        _model["unresolved"] = []
    if _model["id"] in ("NoteCollectionUndoAction", "RetakeInsertDeleteUndoAction", "RetakeActiveUndoAction"):
        _model["fields"] = [dict(f,type="NativeObjectPath") if f["name"]=="target_path" else f for f in _model["fields"]]
        if _model["id"]=="RetakeInsertDeleteUndoAction":
            _model["unresolved"] = []
        elif _model["id"]=="NoteCollectionUndoAction":
            _model["unresolved"] = ["Shared target/context path base definitions supplied by NativeObjectPath owner; embedded Note copy/release closure traced, action allocation size observed392B."]

_by_id["VoiceParameters"]["projection"]["setter_scalar_patch"] = {
    "presence": "Absent keys preserve fields; present values admitted by tag metadata+0A==0 then native Var conversion; not strict JSON Number-only identity.",
    "first_five": "paramLoudness/Tension/Breathiness/Gender/ToneShift use slot20 DOUBLE conversion, store float32 at acoustic30/34/38/3C/40 without slider clamp.",
    "spacing": "Native closure converts DOUBLE then clamps0.5..2 into float32@CC; unordered/NaN follows lower fallback0.5.",
    "consonantStrength": "Native closure converts DOUBLE then clamps0..2 into float32@4C; unordered/NaN follows lower fallback0.",
    "SDK_boundary": "Typed public SDK separately rejects invalid bounds with typed errors before native invocation; this does not turn native clamp branches into rejection behavior.",
    "evidence": [FRESH+"0x140bab510.json", LAYOUT+":944"],
}
METHODS["NoteGroupReference.setVoice"]["unresolved"] = [
    "Native mode-map hash/equality and insertion/whole-map destruction helper contracts remain incomplete.",
    "Database capability lookup raw model dependency awaits canonical root model mapping.",
]

# NativeObjectPath is56B, so action08 and20 are its two24B vector
# subobjects, not two complete paths. Shared D9A550 establishes that layout.
for _model in MODELS:
    if _model["id"] not in ("NoteCollectionUndoAction", "RetakeInsertDeleteUndoAction", "RetakeActiveUndoAction"):
        continue
    _model["fields"] = [dict(f,name="selector_vector_alias",type="StdVectorInt32 (alias of target_path.selectors)")
                        if f["name"]=="secondary_path" else f for f in _model["fields"]]
    _model["relationships"] = [r for r in _model["relationships"] if r["target"]!="NativeObjectPath"]
    _model["relationships"].append(rel("NativeObjectPath", "one56B path ataction08; its indices vector isaction08,selectors vectoraction20,flagsaction38/39", FRESH+"0x140d9a550.json"))
    _model["lifetime"]["release"] = {
        "NoteCollectionUndoAction": "773810 destroys embedded Note50 viaBE99A0, then path.selectors vector20 and path.indices vector08 via7035C0; flags&1 frees action.",
        "RetakeInsertDeleteUndoAction": "770280 destroys path.selectors vector20 and path.indices vector08 via7035C0; inline24B record needs no heap release; flags&1 frees action.",
        "RetakeActiveUndoAction": "769E10 destroys path.selectors vector20 and path.indices vector08 via7035C0; inline old/new IDs need no heap release; flags&1 frees80B action.",
    }[_model["id"]]
    _model["evidence"].append(FRESH+"0x140d9a550.json")
    _model["unresolved"] = []

_by_id["PhonemeAttributes"]["unresolved"] = ["Fifth word+10 semantic key/meaning is pending native file reader/writer xref reconstruction; public getter/setter expose only four float fields."]
_by_id["RetakeList"]["limits"] = ["Generic script metadata follows native Var-copy ownership; no arbitrary recursive payload clone claim."]
_by_id["RetakeList"]["unresolved"] = ["Retake record+14 product semantics; native generation behavior is known but no serialized key was found."]
_by_id["RetakeRecord"]["unresolved"] = ["Auxiliary+14 product semantic meaning; ctor=-1,generation=max(existing)+1,full native copy preserved,serialization omits it."]
_by_id["RetakeRecord"]["evidence"].append(RETAKE+"/static-v1/generateTakeCore.json")

_GROUP_CLONE = "captures/revalidation-20261020/group-clone/static-v1/"
MODELS.append(model("ModelChildCollection", "native_locked_owning_child_collection",
    "Group note collection+58 and pitch-control collection+180; same774A60 constructor/76DF00 destructor, offsets through114", [
        field("native_lock", "0x00", "native critical-section lock (layout/span not invented)", "embedded_OS_resource", _GROUP_CLONE+"childContainerDestroy.json"),
        field("children", "0x30", "polymorphic child**", "owned_children_array", _GROUP_CLONE+"childContainerClear.json"),
        field("capacity", "0x38", "int32", "value", LAYOUT+":1453"),
        field("count", "0x3C", "int32", "value", _GROUP_CLONE+"childContainerClear.json"),
        field("interval_cache", "0x100", "polymorphic cache* orNULL; semantic class unresolved", "owned_polymorphic_object", _GROUP_CLONE+"childContainerDestroy.json"),
        field("interval_records", "0x108", "ModelChildInterval*;16-byte entries", "owned_array", FRESH+"0x140c09e90.json"),
        field("interval_capacity", "0x110", "int32", "value", FRESH+"0x140c09e90.json"),
        field("interval_count", "0x114", "int32", "value", _GROUP_CLONE+"childContainerDestroy.json"),
    ], [rel("NoteGroup", "same embedded owning collection implementation atGroup58 and180", FRESH+"0x140c12f20.json"),
        rel("Note", "collection58 holds complete raw Note pointers", LAYOUT+":1439"),
        rel("PitchControl", "collection180 holds complete control pointers; binding NestedObject adjustment+8 is separate", LAYOUT+":1100"),
        rel("ModelChildInterval", "parallel cached16-byte interval values rebuilt by Group clone", FRESH+"0x140c09e90.json")],
    lifetime("774A60 initializes native collection; full constructor interpretation pending",
             "76DF00 resetsinterval_count/freesinterval_array,virtual-deletes owned cache100,768DB0 deletes children backwards via virtualslot0(flags1),zeroscount/freeschildren30,destroys critical section",
             "Owner destruction or clear/delete invalidates child pointers; no raw-pointer retain occurs in collectionAt helper",
             _GROUP_CLONE+"childContainerDestroy.json", "Owns each attached child; cloning individually allocates model copies and rebinds providers"),
    [_GROUP_CLONE+"childContainerDestroy.json", _GROUP_CLONE+"childContainerClear.json", FRESH+"0x140c09e90.json"],
    ["Full constructor and remaining fields40..F8,polymorphic interval-cache type and lock-internal layout."]
))
MODELS.append(model("ModelChildInterval", "native_array_record", "16-byte parallel note-interval cache record", [
    field("onset", "0x00", "int64 blick", "value", FRESH+"0x140c09e90.json"),
    field("end", "0x08", "int64 max(onset,effective end)", "value", FRESH+"0x140c09e90.json"),
], [rel("ModelChildCollection", "owned contiguous cache records atcollection108", FRESH+"0x140c09e90.json")],
    lifetime("Group copyC09E90 obtains virtual Note+38 onset/end and appends16B pair", "Collection destructor frees array108", "Array replacement or collection destruction", FRESH+"0x140c09e90.json", "Value-copy only"),
    [FRESH+"0x140c09e90.json"], []))
_by_id["NoteGroup"]["fields"] = [dict(f,type="ModelChildCollection") if f["name"]=="note_collection" else f for f in _by_id["NoteGroup"]["fields"]]
_by_id["NoteGroup"]["fields"].append(field("pitch_control_collection", "0x180", "ModelChildCollection", "embedded_owned_collection", FRESH+"0x140c12f20.json"))
_by_id["NoteGroup"]["relationships"].append(rel("ModelChildCollection", "embeds owning Note and PitchControl collection implementations58/180", _GROUP_CLONE+"childContainerDestroy.json"))
_by_id["NoteGroup"]["lifetime"]["evidence"].extend([_GROUP_CLONE+"childContainerDestroy.json", _GROUP_CLONE+"childContainerClear.json"])
_by_id["NoteGroup"]["unresolved"] = ["Shared base RTTI hierarchy; full child collection auxiliary/cached fields and polymorphic cache type; additional automation array semantics."]
for _qualified,_record in METHODS.items():
    if _qualified.startswith("NoteGroup.") and _qualified.split(".")[1] in ("clone", "getNote", "getNumNotes", "addNote", "removeNote", "getPitchControl", "getNumPitchControls", "addPitchControl", "removePitchControl"):
        _record["models"].append("ModelChildCollection")
        _record["evidence"].append(_GROUP_CLONE+"childContainerDestroy.json")

_NOTE_BRACKET = "captures/revalidation-20261018/note-attributes-v1/current-bracket-static-20261020/"
_CONTROL_CRUD = "captures/revalidation-20261018/pitch-control-mutations-v1/static-v1/functions/"
MODELS.append(model("NoteEditUndoAction", "native_undo_action",
    "704-byte action inline constructed byC104F0; vtable0x14159DD80; distinct from392B collection action", [
        field("target_path", "0x08", "NativeObjectPath", "owned_path", _NOTE_BRACKET+"commit.json"),
        field("first_perform", "0x40", "uint8 initialized1", "value", _NOTE_BRACKET+"commit.json"),
        field("old_index", "0x48", "int32", "value", _NOTE_BRACKET+"commit.json"),
        field("new_index", "0x4C", "int32", "value", _NOTE_BRACKET+"commit.json"),
        field("old_note", "0x50", "Note", "embedded312B_owned_snapshot", _NOTE_BRACKET+"commit.json"),
        field("new_note", "0x188", "Note", "embedded312B_owned_snapshot", _NOTE_BRACKET+"commit.json"),
    ], [rel("Note", "Group prepare savesNote clone130; commit copies clone into old snapshot50,current Note into new188,then deletes detached clone", _NOTE_BRACKET+"commit.json"),
        rel("NativeObjectPath", "56B path resolves owning Group,not a retained raw Group pointer", _NOTE_BRACKET+"commit.json"),
        rel("NoteGroup", "C109B0/C104F0 own Note-specific prepare/commit transaction and sorted-index update", _NOTE_BRACKET+"prepare.json")],
    lifetime("C104F0 history1 allocates704B,constructs path08,constructs/copies2Notes viaBEACD0/BE9440",
             "Deleting slot0=773A70; complete destructor helper read pending capture",
             "UndoManager history clear/branch disposal destroys embedded snapshots; owning Note clone130 detached and deleted at commit",
             _NOTE_BRACKET+"commit.json", "History owner receives action through Group vtable+38; embedded Notes independently own attrs/retakes/native String refs"),
    [_NOTE_BRACKET+"prepare.json", _NOTE_BRACKET+"commit.json"],
    ["Full action undo/redo/no-change filtering/destructor functions queued773A70/C155B0/C156B0/C158B0."]
))
MODELS.append(model("PitchControlMembershipUndoAction", "native_undo_action",
    "88-byte action constructed by773960 from addC124E0/removeC0E240; distinct from96B ControlEditUndoAction", [],
    [rel("PitchControl", "collection membership constructor receives typed complete control and index; exact embedded/owned clone member pending ctor", _CONTROL_CRUD+"addCore.json"),
     rel("NoteGroup", "owning Group membership action via virtualslot7", _CONTROL_CRUD+"removeCore.json")],
    lifetime("History1 add/remove allocate88B and invoke773960(Group,index,removal[,snapshot inputs])",
             "Deleting destructor/owned clone release pending ctor/table reconstruction", "History clear/branch disposal",
             _CONTROL_CRUD+"addCore.json", "Action owns membership snapshot according to773960; precise retained type pending"),
    [_CONTROL_CRUD+"addCore.json", _CONTROL_CRUD+"removeCore.json"],
    ["Full ctor773960 fields/vtable and resulting destructor/undo/redo dependencies."]
))

def _operation(id_, identity, fields, evidence, relationships=()):
    return model(id_, "native_notification_operation", identity, [
        field("vtable", "0x00", "native operation function table*", "static_borrowed", evidence),
        field("reference_storage", "0x08", "int32 initialized0; precise refcount consumer pending", "unresolved", evidence),
        field("link16", "0x10", "pointer-sized initialized0; semantic type pending", "unresolved", evidence),
    ]+fields, list(relationships)+[rel("NoteGroup", "host-built descriptor transfers intoD9B120(Group,op,async0)", evidence)],
        lifetime("Native producer allocates descriptor with shown fixed fields", "Notification pipeline ownership/destructor consumes descriptor; exact consumer proof remains shared work",
                 "Dispatch/queue completion; receiver/child pointers borrowed synchronously unless consumer retains", evidence, "SDK must not invent manual descriptor release or model ownership"),
        [evidence], ["Shared operation header reference/link semantics and exact descriptor destructor/queue lifetime."])

MODELS.extend([
    _operation("NoteReorderOperation", "32-byte descriptor vtable14159DDD8", [
        field("old_index", "0x18", "int32", "value", _NOTE_BRACKET+"commit.json"),
        field("new_index", "0x1C", "int32", "value", _NOTE_BRACKET+"commit.json"),
    ], _NOTE_BRACKET+"commit.json"),
    _operation("NoteRangeOperation", "48-byte descriptor vtable14159DD68", [
        field("first_index", "0x18", "int32", "value", _NOTE_BRACKET+"commit.json"),
        field("last_index", "0x1C", "int32", "value", _NOTE_BRACKET+"commit.json"),
        field("range", "0x20", "int64[2] blick endpoints", "value", _NOTE_BRACKET+"commit.json"),
    ], _NOTE_BRACKET+"commit.json"),
    _operation("NoteChangeOperation", "40-byte descriptor vtable14159D968", [
        field("index", "0x18", "int32", "value", _NOTE_BRACKET+"commit.json"),
        field("change_word", "0x1C", "uint32 change mask; bit names unresolved", "value", _NOTE_BRACKET+"commit.json"),
        field("change_flags", "0x20", "uint16 change flags; bit names unresolved", "value", _NOTE_BRACKET+"commit.json"),
    ], _NOTE_BRACKET+"commit.json"),
    _operation("PitchControlMembershipOperation", "56-byte descriptor vtable14159D898", [
        field("index", "0x18", "int32", "value", _CONTROL_CRUD+"addCore.json"),
        field("removal", "0x1C", "uint8 boolean", "value", _CONTROL_CRUD+"removeCore.json"),
        field("control_flag", "0x1D", "uint8 copied completeControl+4C", "value", _CONTROL_CRUD+"addCore.json"),
        field("remove_flag", "0x1E", "uint8 from native remove argument; meaning unresolved", "value", _CONTROL_CRUD+"removeCore.json"),
        field("range", "0x20", "int64[2] from collection interval helper", "value", _CONTROL_CRUD+"addCore.json"),
        field("removed_control", "0x30", "complete PitchControl* orNULL", "borrowed_until_native_core_deletes_after_dispatch", _CONTROL_CRUD+"removeCore.json"),
    ], _CONTROL_CRUD+"removeCore.json", [rel("PitchControl", "remove descriptor includes raw pointer subsequently deleted by native core", _CONTROL_CRUD+"removeCore.json")]),
])
for _qualified,_record in METHODS.items():
    _owner,_method=_qualified.split(".")
    if _owner=="Note" and _method.startswith("set") and _method!="setScriptData":
        _record["models"].extend(["NoteEditUndoAction", "NoteReorderOperation", "NoteRangeOperation", "NoteChangeOperation"])
        _record["evidence"].extend([_NOTE_BRACKET+"prepare.json", _NOTE_BRACKET+"commit.json"])
    if _qualified in ("NoteGroup.addPitchControl", "NoteGroup.removePitchControl"):
        _record["models"].extend(["PitchControlMembershipUndoAction", "PitchControlMembershipOperation"])
        _record["evidence"].extend([_CONTROL_CRUD+"addCore.json", _CONTROL_CRUD+"removeCore.json"])

_NOTE_COLLECTION = "captures/revalidation-20261018/note-collection-setters-v1/static-v1/"
MODELS.append(_operation("NoteCollectionOperation", "40-byte descriptor vtable14159D7A8", [
    field("index", "0x18", "int32", "value", _NOTE_COLLECTION+"addCore.json"),
    field("removal", "0x1C", "uint8 boolean", "value", _NOTE_COLLECTION+"removeCore.json"),
    field("removed_note", "0x20", "Note* orNULL", "borrowed_until_core_deletes_after_dispatch", _NOTE_COLLECTION+"removeCore.json"),
], _NOTE_COLLECTION+"removeCore.json", [rel("Note", "remove descriptor includes complete Note pointer; native core deletes after dispatch", _NOTE_COLLECTION+"removeCore.json")]))
_note_property = _operation("NotePropertyOperation", "24-byte payload-free descriptor vtable14159CC60", [], ATTR+"/static-v2/noteNotify.json")
_note_property["relationships"] = [rel("Note", "BEA700 and setRapAccent post payload-free property operation viaD9B120(Note,op,async0)", ATTR+"/static-v2/noteNotify.json")]
_note_property["evidence"].append(STATIC+"/functions/Note_setRapAccent_body.json")
MODELS.append(_note_property)
for _qualified,_record in METHODS.items():
    _owner,_method=_qualified.split(".")
    if _owner=="Note" and _method.startswith("set") and _method!="setScriptData":
        _record["models"].append("NotePropertyOperation")
        _record["evidence"].append(ATTR+"/static-v2/noteNotify.json")
    if _qualified in ("NoteGroup.addNote", "NoteGroup.removeNote"):
        _record["models"].extend(["NoteCollectionOperation", "NoteRangeOperation"])
        _record["evidence"].extend([_NOTE_COLLECTION+"addCore.json", _NOTE_COLLECTION+"removeCore.json"])

_dirty = _operation("NoteDirtyOperation", "24-byte payload-free descriptor vtable14159CC90; distinct fromCC60 property descriptor", [],
                    "captures/model-inventory-20261023/functions/0x140bbce80.json")
_dirty["relationships"] = [rel("Note", "official setOnset/setDetune inline descriptor; other numeric/time setters callNote_notifyDirty(BEAB20)", "captures/model-inventory-20261023/functions/0x140bbce80.json")]
MODELS.append(_dirty)
for _qualified,_record in METHODS.items():
    if not _qualified.startswith("Note.set") or _qualified=="Note.setScriptData":
        continue
    _record["models"] = [m for m in _record["models"] if m!="NotePropertyOperation"]
    if _qualified in ("Note.setAttributes", "Note.setLanguageOverride", "Note.setLyrics", "Note.setPhonemes", "Note.setRapAccent"):
        _record["models"].append("NotePropertyOperation")
    elif _qualified in ("Note.setPitch", "Note.setDetune", "Note.setOnset", "Note.setDuration", "Note.setTimeRange"):
        _record["models"].append("NoteDirtyOperation")
    elif _qualified=="Note.setMusicalType":
        _record["unresolved"].append("BEA890 musical-type notification/rebuild helper descriptor/model dependencies pending full capture.")

_by_id["NoteGroup"]["fields"].extend([
    field("pending_note_range", "0x2A0", "int64[2] union of prepared note intervals", "transaction_value", _NOTE_BRACKET+"prepare.json"),
    field("note_commit_active", "0x2C8", "uint8 commit-internal flag; distinct from child snapshot2C9", "value", _NOTE_BRACKET+"commit.json"),
])
MODELS.append(_operation("GroupScaleOperation", "24-byte payload-free descriptor vtable14159DC40", [], FRESH+"0x140bb1460.json"))
METHODS["NoteGroup.setScale"]["models"].append("GroupScaleOperation")
METHODS["NoteGroup.setScale"]["evidence"].append(FRESH+"0x140bb1460.json")
METHODS["NoteGroup.setName"]["unresolved"].append("Name coreC0E440's native history action/notification model not yet reconstructed in this record.")

_by_id["PhonemeAttributes"]["fields"] = [dict(f,name="alt",type="int32 native serialized phoneme alternative field",evidence=f["evidence"]+[FRESH+"0x140c37a50.json",FRESH+"0x140c4d390.json"])
    if f["name"]=="word4" else f for f in _by_id["PhonemeAttributes"]["fields"]]
_by_id["PhonemeAttributes"]["projection"]["serialized_alt"] = "File writerC4D390 always emits NUMBER alt fromrecord10; readerC37A50 converts alt through int32 operation,default0,storesrecord10. Official scripting getAttributes intentionally omits alt; setAttributes rebuilt records setalt0."
_by_id["PhonemeAttributes"]["projection"]["evidence"].extend([FRESH+"0x140c37a50.json",FRESH+"0x140c4d390.json"])
_by_id["PhonemeAttributes"]["unresolved"] = []

_CONTROL_MEMBERSHIP = "captures/revalidation-20261020/point-clone/static-v1/"
for _model in MODELS:
    if _model["id"]!="PitchControlMembershipUndoAction":
        continue
    _model["native_identity"] = "88-byte action; ctor773960; primary table14159DC58; deletingdtor773A10; membership replayC15AB0/C15B60"
    _model["fields"] = [
        field("target_path", "0x08", "NativeObjectPath", "owned_path", _CONTROL_MEMBERSHIP+"controlAddActionConstruct.json"),
        field("first_perform", "0x40", "uint8 initialized1", "value", _CONTROL_MEMBERSHIP+"controlAddActionConstruct.json"),
        field("index", "0x48", "int32", "value", _CONTROL_MEMBERSHIP+"controlAddActionConstruct.json"),
        field("removal", "0x4C", "uint8 boolean", "value", _CONTROL_MEMBERSHIP+"controlAddActionConstruct.json"),
        field("snapshot", "0x50", "complete PitchControl* owning clone from virtualslot11(flag0)", "owned_polymorphic_model", _CONTROL_MEMBERSHIP+"controlAddActionConstruct.json"),
    ]
    _model["lifetime"]["construct"] = "773960 locks Group+180,resolves typed child index,invokes primaryvirtualslot11(+58)clone(outputaction50,flag0); constructs56B path08 and first40/index48/removal4C"
    _model["lifetime"]["release"] = "773A10 virtual-deletes snapshot50(flags1),destroys path selectors20/indices08,flags&1 frees88B action"
    _model["lifetime"]["retain"] = "Action owns separate polymorphic Point/Curve clone; reinsertion C15B60 clones snapshot again then transfers new control intoC124E0(history0). C15AB0 removes viaC0E240(index,history0,flag1)."
    _model["lifetime"]["evidence"].extend([_CONTROL_MEMBERSHIP+"controlAddActionConstruct.json",_CONTROL_MEMBERSHIP+"controlAddActionDestroy.json",_CONTROL_MEMBERSHIP+"controlAddActionRedo.json",_CONTROL_MEMBERSHIP+"controlAddActionUndo.json"])
    _model["relationships"].append(rel("NativeObjectPath", "one56B owningGroup path08; no raw Group retain", _CONTROL_MEMBERSHIP+"controlAddActionConstruct.json"))
    _model["unresolved"] = []
for _qualified in ("NoteGroup.addPitchControl", "NoteGroup.removePitchControl"):
    METHODS[_qualified]["evidence"].extend([_CONTROL_MEMBERSHIP+"controlAddActionConstruct.json",_CONTROL_MEMBERSHIP+"controlAddActionDestroy.json",_CONTROL_MEMBERSHIP+"controlAddActionRedo.json",_CONTROL_MEMBERSHIP+"controlAddActionUndo.json"])

_REF_CLONE = "captures/revalidation-20261020/ref-clone/static-v1/"
MODELS.append(model("ReferenceEditUndoAction", "native_undo_action",
    "1152-byte action; ctor773F80; primarytable14159DA30; deletingdtor774050; distinct from616B reference membership action", [
        field("target_path", "0x08", "NativeObjectPath", "owned_path", _REF_CLONE+"refOffsetActionConstruct.json"),
        field("first_perform", "0x40", "uint8 initialized1", "value", _REF_CLONE+"refOffsetActionConstruct.json"),
        field("old_index", "0x48", "int32 main0/extra1..N", "value", _REF_CLONE+"refOffsetActionConstruct.json"),
        field("new_index", "0x4C", "int32 main0/extra1..N", "value", _REF_CLONE+"refOffsetActionConstruct.json"),
        field("old_reference", "0x50", "NoteGroupReference", "embedded536B_owned_snapshot", _REF_CLONE+"refOffsetActionConstruct.json"),
        field("new_reference", "0x268", "NoteGroupReference", "embedded536B_owned_snapshot", _REF_CLONE+"refOffsetActionConstruct.json"),
    ], [rel("Track", "C10350/C0F780 main0 orsortedextra brackets own Ref edit transaction; path resolves Track", FRESH+"0x140c0f780.json"),
        rel("NoteGroupReference", "owns two536B snapshots; ctorC0D4B0 consumes/deletes transferred old temporary Ref210 aftercopy", _REF_CLONE+"refOffsetActionConstruct.json"),
        rel("NativeObjectPath", "56B path at08; doesnot retain raw Track", _REF_CLONE+"refOffsetActionConstruct.json")],
    lifetime("C0F780 detaches Ref210 and passesconsumed holder to773F80; constructsoldRef50,newRef268 viaC0D4B0,transfers1152B action toTrackslot7",
             "774050 destroys newRef268 andoldRef50 via76B3E0,pathselectors20/indices08 via7035C0,flags&1 freesaction",
             "Historyclear/branch disposal; snapshots haveindependent children/Strings but borrow targetGroup pointers",
             _REF_CLONE+"refOffsetActionConstruct.json", "C14BE0 undo/C14AE0 redo resolveTrack,refusealreadyactiveRef1E8,preparecorrectmain/extra,copyold/newRef viaC092B0,committoold/newindex history0"),
    [_REF_CLONE+"refOffsetActionConstruct.json",_REF_CLONE+"refOffsetActionDestroy.json",_REF_CLONE+"refOffsetActionUndo.json",_REF_CLONE+"refOffsetActionRedo.json",FRESH+"0x140c10350.json",FRESH+"0x140c0f780.json"], []
))
MODELS.append(model("GroupNameUndoAction", "native_undo_action",
    "88-byte action inlineconstructed byC0E440; primarytable14159D800; deletingdtor773BB0", [
        field("target_path", "0x08", "NativeObjectPath", "owned_path", FRESH+"0x140c0e440.json"),
        field("first_perform", "0x40", "uint8 initialized1", "value", FRESH+"0x140c0e440.json"),
        field("old_name", "0x48", "JUCE String", "independent_owned_String_ref", FRESH+"0x140c0e440.json"),
        field("new_name", "0x50", "JUCE String", "independent_owned_String_ref", FRESH+"0x140c0e440.json"),
    ], [rel("NoteGroup", "nameonlyaction,not Note prepare/commit snapshot; equal acceptedname stillrecordsaction", FRESH+"0x140c0e440.json"),
        rel("NativeObjectPath", "one56B ownerpath at08", FRESH+"0x140c0e440.json")],
    lifetime("C0E440 retainsold/current/input Stringrefs,constructs88B action,path08 andold/newrefs48/50; transfershistory throughGroupvirtualslot7",
             "Deletingdtor773BB0 pendingfullcapture; bothnames mustreleasedindependently",
             "Historyclear/branchdiscard; storednamebuffers can outlive Grouprename dueindependentStringrefs", FRESH+"0x140c0e440.json",
             "CopiesatomicallyretainStringtext-10; coreconsumes ownedinputString atreturn even equalname"),
    [FRESH+"0x140c0e440.json"], ["773BB0 destructor andC154E0/C15410 replay paths queued."]
))
MODELS.append(_operation("GroupNameOperation", "24-byte payloadfree descriptor vtable14159DD50", [], FRESH+"0x140c0e440.json"))
MODELS.append(_operation("ReferenceReorderOperation", "32-byte descriptor vtable14159DDF0 postedtoTrack", [
    field("old_index", "0x18", "int32", "value", FRESH+"0x140c0f780.json"),
    field("new_index", "0x1C", "int32", "value", FRESH+"0x140c0f780.json"),
], FRESH+"0x140c0f780.json", [rel("Track", "extraRefresort emitsold/newindices", FRESH+"0x140c0f780.json")]))
MODELS[-1]["relationships"] = [r for r in MODELS[-1]["relationships"] if r["target"]!="NoteGroup"]
MODELS.append(_operation("ReferenceTimeOperation", "32-byte descriptor vtable14159DE20", [
    field("changed", "0x18", "uint8 initialized1 onoffset/rangechange", "value", FRESH+"0x140c0f780.json"),
], FRESH+"0x140c0f780.json", [rel("NoteGroupReference", "comparesold/newsnapshot58,60,68,70 fieldsandpoststoRef", FRESH+"0x140c0f780.json")]))
MODELS[-1]["relationships"] = [r for r in MODELS[-1]["relationships"] if r["target"]!="NoteGroup"]
MODELS.append(_operation("ReferenceVoiceOperation", "32-byte descriptor vtable14159DCA8", [
    field("flags", "0x18", "uint8[5]; flag18 general,19 modepitch,1A acousticother,1Bspacing,1Calways1; exactconsumer meaningspending", "value", FRESH+"0x140c0f780.json"),
], FRESH+"0x140c0f780.json", [rel("NoteGroupReference", "comparesold/newacoustics andmodehashnodes,poststoRef", FRESH+"0x140c0f780.json")]))
MODELS[-1]["relationships"] = [r for r in MODELS[-1]["relationships"] if r["target"]!="NoteGroup"]
_by_id["NoteGroupReference"]["fields"] = [dict(f,name="edit_snapshot",type="NoteGroupReference* orNULL;536B independentcopy",ownership="Track_Ref_transaction_owned") if f["name"]=="undo_snapshot_chain" else f for f in _by_id["NoteGroupReference"]["fields"]]
_by_id["NoteGroupReference"]["fields"].append(field("edit_active", "0x1E8", "uint8 pendingflag", "transaction_value", FRESH+"0x140c10350.json"))
for _qualified,_record in METHODS.items():
    if _qualified.startswith("NoteGroupReference.set") and _qualified not in ("NoteGroupReference.setScriptData", "NoteGroupReference.setTarget"):
        _record["models"].extend(["ReferenceEditUndoAction", "ReferenceReorderOperation", "ReferenceTimeOperation", "ReferenceVoiceOperation"])
        _record["evidence"].extend([FRESH+"0x140c10350.json",FRESH+"0x140c0f780.json",_REF_CLONE+"refOffsetActionConstruct.json",_REF_CLONE+"refOffsetActionDestroy.json"])
METHODS["NoteGroupReference.setTarget"]["models"] = [m for m in METHODS["NoteGroupReference.setTarget"]["models"] if m!="Track"]
METHODS["NoteGroupReference.setTarget"]["models"].append("NativeObjectPath")
METHODS["NoteGroupReference.setTarget"]["behavior"] = "One-timeinitializer: requiresrawtarget200NULL; C11830 borrowsGroup200 andretainsitsUUID40intoRef48. NoTrackprepare/commit/historyaction ornotification inthisbody."
METHODS["NoteGroupReference.setTarget"]["evidence"].append(_REF_CLONE+"refTargetBind.json")
METHODS["NoteGroup.setName"]["models"].extend(["GroupNameUndoAction", "GroupNameOperation"])
METHODS["NoteGroup.setName"]["evidence"].append(FRESH+"0x140c0e440.json")
METHODS["NoteGroup.setName"]["unresolved"] = ["Groupnameactiondestructor/replayclosurepending773BB0/C154E0/C15410."]

_retake_collection_op = _operation("RetakeCollectionOperation", "24-byte payload-free descriptor vtable14159D1B0", [], RETAKE+"/static-v2/insertTakeCore.json")
_retake_collection_op["relationships"] = [rel("RetakeList", "insert/delete post collection-changed operation after native allocation/free", RETAKE+"/static-v1/deleteTakeCore.json")]
MODELS.append(_retake_collection_op)
_retake_active_op = _operation("RetakeActiveOperation", "40-byte descriptor vtable14159D198", [
    field("active_record", "0x18", "RetakeRecord*", "borrowed_from_owned_list", RETAKE+"/static-v1/setActiveTakeCore.json"),
    field("flags", "0x20", "uint8[6];20 active1,22changed1,23durationseedchanged,24pitchseedchanged,25timbreseedchanged;otherflags0", "value", RETAKE+"/static-v1/setActiveTakeCore.json"),
], RETAKE+"/static-v1/setActiveTakeCore.json")
_retake_active_op["relationships"] = [rel("RetakeList", "activeID update posts record pointer and seed-change flags", RETAKE+"/static-v1/setActiveTakeCore.json"),
    rel("RetakeRecord", "borrows selected record; flags compare three seed fields to former active record", RETAKE+"/static-v1/setActiveTakeCore.json")]
MODELS.append(_retake_active_op)
for _model in MODELS:
    if _model["id"]=="RetakeInsertDeleteUndoAction":
        _model["native_identity"] += "; allocation104B from native insert/delete producers"
        _model["evidence"].extend([RETAKE+"/static-v2/insertTakeCore.json",RETAKE+"/static-v1/deleteTakeCore.json"])
for _qualified in ("RetakeList.generateTake", "RetakeList.deleteTake"):
    METHODS[_qualified]["models"].append("RetakeCollectionOperation")
    METHODS[_qualified]["evidence"].extend([RETAKE+"/static-v2/insertTakeCore.json",RETAKE+"/static-v1/deleteTakeCore.json"])
for _qualified in ("RetakeList.setActiveTake", "RetakeList.deleteTake"):
    METHODS[_qualified]["models"].extend(["RetakeActiveOperation", "RetakeActiveUndoAction"])
    METHODS[_qualified]["evidence"].append(RETAKE+"/static-v1/setActiveTakeCore.json")
METHODS["RetakeList.deleteTake"]["behavior"] = "Deleting current active ID first selectsID0 throughBF3DC0(samehistoryflag),then snapshots/removes/frees selected24B record andpostscollectionchange; this can createbothactive80B andmembership104B actions. Missing ID exits withoutmembershipchange."

MODELS.append(model("InstrumentalAudioMetadata", "native_owned_polymorphic_model",
    "Ref+208 optional owned144-byte object cloned byBE8C20; full RTTI/vtable pending; distinct from Automation BE39D0", [
        field("duration_seconds", "0x38", "double", "value", FRESH+"0x140c0a8a0.json"),
    ], [rel("NoteGroupReference", "optional owned object208; instrumental effective end adds its duration seconds to time-offset converted through Project TimeAxis", FRESH+"0x140c0a8a0.json")],
    lifetime("Ref copyC092B0 allocates144B andcallsBE8C20 fromsource208,thenbindsparent viaobjectvirtualslot2",
             "Ref destructor76B3E0 virtual-deletes pointer208(flags1)", "OwningRefdestruction/replacement",
             FRESH+"0x140c092b0.json", "Independent model copy fromBE8C20; raw pointer borrowed by effective-end getter"),
    [FRESH+"0x140c092b0.json",FRESH+"0x14076b3e0.json",FRESH+"0x140c0a8a0.json"],
    ["Complete copyctorBE8C20,actualRTTI/vtable,remaining144B fields and native destructor."]
))
_by_id["NoteGroupReference"]["fields"] = [dict(f,name="instrumental_metadata",type="InstrumentalAudioMetadata* orNULL;144B copyviaBE8C20",evidence=f["evidence"]+[FRESH+"0x140c0a8a0.json"])
    if f["name"]=="optional_curve" else f for f in _by_id["NoteGroupReference"]["fields"]]
_by_id["NoteGroupReference"]["clone"]["content_copy"] = "C092B0 copies local descriptor/acoustics/offset/range/muted/retakes/metadata; optional owned144B InstrumentalAudioMetadata at208 is copied viaBE8C20/rebound. BorrowedtargetGroup200 is not cloned."
_by_id["NoteGroupReference"]["relationships"].append(rel("InstrumentalAudioMetadata", "owns optional208 audio-duration metadata; not an Automation pointer", FRESH+"0x140c0a8a0.json"))
_by_id["NoteGroupReference"]["effective_time"] = {
    "onset": "C0C770 receivessecondarythisRef38: ifsnapshot210nonnull andactive1E8,delegate tosnapshot38slot1; otherwise returncanonicalRef68.",
    "duration": "C0C710 receivessecondarythisRef38: sameactivesnapshotdelegation throughslot2; otherwise(end70>=0?end70:C0A8A0(rawRef))-begin68.",
    "fallback_end": "C0A8A0 follows flagged210 snapshotchain. Vocal: targetGroup200 lastsortedNote end viaNote38slot3 +offset58,max0 (not max ofalloverlappingNoteends); emptyGroup max(offset58,0). Instrumental: resolveTrack->ProjectTimeAxis48,convert offset58 toseconds,add optional208.duration38,convert backtoblick,max0; absenttypedparentsreturns0.",
    "evidence": [FRESH+"0x140c0c770.json",FRESH+"0x140c0c710.json",FRESH+"0x140c0a8a0.json"],
}
_by_id["NoteGroupReference"]["unresolved"] = ["SharedbaseRTTI; semanticStringB8/String190 names; InstrumentalAudioMetadata fullcopy/destructor fields; unexplained1F0/1F8 canonicalwords."]
METHODS["NoteGroupReference.clone"]["models"] = [m for m in METHODS["NoteGroupReference.clone"]["models"] if m!="Automation"]+["InstrumentalAudioMetadata"]
for _qualified in ("NoteGroupReference.getDuration", "NoteGroupReference.getEnd"):
    METHODS[_qualified]["models"].extend(["InstrumentalAudioMetadata", "TimeAxis", "Track", "Project", "Note"])
    METHODS[_qualified]["evidence"].extend([FRESH+"0x140c0c710.json",FRESH+"0x140c0a8a0.json"])
METHODS["NoteGroupReference.getOnset"]["evidence"].append(FRESH+"0x140c0c770.json")
for _model in MODELS:
    if _model["id"]=="NoteEditUndoAction":
        _model["lifetime"]["release"] = "773A70 destroys newNote188 thenoldNote50 viaBE99A0,destroys pathselectors20/indices08,flags&1 frees704B action"
        _model["lifetime"]["retain"] = "C156B0 redo resolves Group path/currentNote atoldindex48,refusesNote118pending,prepares,copiesnewNote188 viaBE9440,notifies,commits(old48,new4C,history0). C158B0 undo resolvesnewindex4C,copiesoldNote50,commits(new4C,old48,history0). RawtargetNote is re-resolved,not persisted."
        _model["comparison"] = "C155B0 tests old/newindex equality andNote musicaltype60,lyrics48,phonemes50,accent58,pitch64,detune68,onset70,duration78 andattrs80 viaBEA170. Retake/metadata are not listedinthis comparison. Consumer filteringpolicy requiresUndoManager contract,not equalityfunctionname."
        _model["lifetime"]["evidence"].extend([FRESH+"0x140773a70.json",FRESH+"0x140c156b0.json",FRESH+"0x140c158b0.json"])
        _model["evidence"].append(FRESH+"0x140c155b0.json")
        _model["unresolved"] = ["Exact attrs comparatorBEA170 semantics and sharedUndoManager action equality-filter consumer policy."]
METHODS["Note.setMusicalType"]["models"].append("NotePropertyOperation")
METHODS["Note.setMusicalType"]["evidence"].append(FRESH+"0x140bea890.json")
METHODS["Note.setMusicalType"]["unresolved"] = [u for u in METHODS["Note.setMusicalType"]["unresolved"] if "BEA890"not in u]
for _qualified in ("Note.setPitch", "Note.setDuration", "Note.setTimeRange"):
    METHODS[_qualified]["evidence"].append(FRESH+"0x140beab20.json")
_by_id["NoteGroupReference"]["lifetime"]["release"] = _by_id["NoteGroupReference"]["lifetime"]["release"].replace("optionalcurve208", "instrumental metadata208")
for _qualified in ("NoteGroup.clone", "NoteGroupReference.clone", "Note.clone"):
    _copy = _by_id[_qualified.split(".")[0]]["clone"]["copy_constructor"].lower()
    METHODS[_qualified]["evidence"].append(FRESH+_copy+".json")
    METHODS[_qualified]["unresolved"] = {
        "Note.clone": [],
        "NoteGroup.clone": ["Auxiliary child-collection/cache field semantics and complete cache-type ownership remain unresolved; ordinary child allocation, rebinding and destructor paths are traced."],
        "NoteGroupReference.clone": ["Owned instrumental metadata BE8C20 copy/destructor fields and unexposed Ref/acoustic field semantics remain unresolved."],
    }[_qualified]

for _model in MODELS:
    if _model["id"]=="GroupNameUndoAction":
        _model["lifetime"]["release"] = "773BB0 releases new_name50 thenold_name48 Stringrefs attext-10,freesbufferatref-1,destroys pathselectors20/indices08,flags&1 frees88B action"
        _model["lifetime"]["retain"] = "C154E0 undo/C15410 redo resolveGroup throughcopied56B path,retain old48/new50 String,callC0E440(history0),whichconsumes retainedinput; firstperformD9A530 skipsinitial replay"
        _model["lifetime"]["evidence"].extend([FRESH+"0x140773bb0.json",FRESH+"0x140c154e0.json",FRESH+"0x140c15410.json"])
        _model["unresolved"] = []
    if _model["id"]=="InstrumentalAudioMetadata":
        _model["native_identity"] = "144-byte polymorphic model; primarytable14159CBE0; copy-initializing helperBE8C20->BE8850; deletingdtor76B970"
        _model["fields"].extend([
            field("string30", "0x30", "JUCE String; semantic meaning pendingpayloadcopier", "owned_string", FRESH+"0x140be8c20.json"),
            field("storage40", "0x40", "uint64 zero-initialized; semantic typeunknown", "unresolved", FRESH+"0x140be8c20.json"),
            field("storage48", "0x48", "uint64 zero-initialized; semantic typeunknown", "unresolved", FRESH+"0x140be8c20.json"),
            field("flag60", "0x60", "uint8 initialized1", "value", FRESH+"0x140be8c20.json"),
        ])
        _model["evidence"].append(FRESH+"0x140be8c20.json")
        _model["unresolved"] = ["BE8850 payloadcopier,RDXsourceABI,the remaining144B fields,RTTI identity and76B970 destructor chain."]
    if _model["id"]=="VocalModeParameterMap":
        _model["key_lookup"] = "805D10 decodes UTF-8 codepoints and computes 64-bit polynomial h=101*h+codepoint; bucket=hash&mask30; vector18 has16-byte[first,last]pairs; backwardnode.prev8 lookup acceptskeypointerequality orString_compare==0,stopsatbucketfirst/sentinel."
        _model["evidence"].extend([FRESH+"0x140805d10.json",FRESH+"0x140c0f780.json"])
        _model["unresolved"] = ["Insertion/rehash and bucket rebuild helper contracts; exact template identity beyond observed MSVC unordered-map layout."]
MODELS.append(model("NoteChangeFlags", "native_six_boolean_change_record", "BE8E10 output;6bytes embedded atNoteChangeOperation1C", [
    field("pitch_override_or_dispersion", "0x00", "uint8 boolean; rTone/rIntonation/dF0VbrMod and3dispersionfloats", "value", FRESH+"0x140be8e10.json"),
    field("dispersion_or_syllable_duration", "0x01", "uint8 boolean;3dispersionfloats/evenSyllableDuration", "value", FRESH+"0x140be8e10.json"),
    field("phoneme_records", "0x02", "uint8 boolean; count/recordcomparisonBEA600", "value", FRESH+"0x140be8e10.json"),
    field("language_or_phoneset", "0x03", "uint8 boolean; StringB8/C0 contentcomparison", "value", FRESH+"0x140be8e10.json"),
    field("expression_coordinates", "0x04", "uint8 boolean;expValueX/Y", "value", FRESH+"0x140be8e10.json"),
    field("muted", "0x05", "uint8 boolean", "value", FRESH+"0x140be8e10.json"),
], [rel("Note", "comparescanonicalNote againstownedclone130; absentclone yieldsallzero; floatingunorderedclassificationhandledviaA1A490", FRESH+"0x140be8e10.json"),
    rel("NoteChangeOperation", "copiedinline intooperation1C..21; notbitpackedDWORD mask", _NOTE_BRACKET+"commit.json")],
    lifetime("BE8E10 initializes4B+2B zero,setsindividualbytes to1 accordingtosnapshotdifferences", "Inlinevalue,noheaprelease", "Stack/result/owningoperation lifetime", FRESH+"0x140be8e10.json", "Valuecopied withDWORD+WORD loads/stores"),
    [FRESH+"0x140be8e10.json",_NOTE_BRACKET+"commit.json"], ["Exact phoneme change comparatorBEA600 andfloatingclassifierA1A490 policy."]
))
for _model in MODELS:
    if _model["id"]=="NoteChangeOperation":
        _model["fields"] = [f for f in _model["fields"] if f["name"]not in ("change_word","change_flags")]+[
            field("changes", "0x1C", "NoteChangeFlags", "inline6B_value", FRESH+"0x140be8e10.json")]
        _model["relationships"].append(rel("NoteChangeFlags", "sixBooleanbytescopiedat1C fromBE8E10; noencodedbitmaskinference", FRESH+"0x140be8e10.json"))
METHODS["NoteGroup.setName"]["unresolved"] = []
METHODS["NoteGroup.setName"]["evidence"].extend([FRESH+"0x140773bb0.json",FRESH+"0x140c154e0.json",FRESH+"0x140c15410.json"])
for _qualified,_record in METHODS.items():
    if _qualified.startswith("Note.set") and _qualified!="Note.setScriptData":
        _record["models"].append("NoteChangeFlags")
        _record["evidence"].append(FRESH+"0x140be8e10.json")

for _model in MODELS:
    if _model["id"]=="VocalModeParameterNode":
        _model["lifetime"]["release"] = "710A50 takes sentinel,breakslast.next toNULL,walksfirst->next,atomically releaseskeyString10 then9E598C-frees eachnode.76FED0 independently deletes surplusnodeswithsamekeyrelease. Acousticdtor separately frees sentinel."
        _model["lifetime"]["evidence"].append(FRESH+"0x140710a50.json")
        _model["unresolved"] = []
    if _model["id"]=="VocalModeParameterMap":
        _model["lifetime"]["release"] = "70A790 destroysbucketvector via701120(map18): normalfreeorlargealignedbackpointerfree,zerosbegin/end/cap;710A50(sentinel8) freeskey-owningnodes,then9E598C frees40Bsentinel."
        _model["lifetime"]["evidence"].extend([FRESH+"0x140710a50.json",FRESH+"0x140701120.json"])
        _model["unresolved"] = ["Insertion/rehash and bucket-rebuild helper contracts remain tobe traced."]
for _qualified in ("NoteGroupReference.getVoice", "NoteGroupReference.setVoice"):
    METHODS[_qualified]["unresolved"] = ["Native mode-map insertion/rehash and bucket-rebuild helper contracts remain incomplete."]
    if _qualified.endswith("setVoice"):
        METHODS[_qualified]["unresolved"].append("Database capability lookup raw model dependency awaits canonical root model mapping.")

_SYNC_DISPATCH = "captures/revalidation-20261018/notification-chain-v1/dispatch-static-v1/dispatchOperation.json"
for _model in MODELS:
    if _model["kind"]!="native_notification_operation":
        continue
    _model["lifetime"]["retain"] = "Selected producers passasync0: listeners receive borroweddescriptor withindependentcopied56B path; noevent/modelrawretain isperformed byD99CE0 itself."
    _model["lifetime"]["release"] = "D9B120 constructsNativeObjectPath; invalid/unrootedpath directlyvirtual-deletesdescriptor(flags1). Rootedasync0 D99CE0 visitsallthree listenerlists thenvirtual-deletesdescriptor(flags1),destroysbothpathvectors."
    _model["lifetime"]["invalidation"] = "Descriptor invalidafter synchronousdispatchreturn. Payloadrawmodelpointers remainownedbytheirnativecore andcanbedeleted immediatelyafterdispatch."
    _model["lifetime"]["evidence"].extend([FRESH+"0x140d9b120.json",_SYNC_DISPATCH])
    _model["evidence"].extend([FRESH+"0x140d9b120.json",_SYNC_DISPATCH])
    _model["relationships"].append(rel("NativeObjectPath", "D9B120 builds56B sourcepath; dispatcher copiespathperlistener thenconsumesoriginal", _SYNC_DISPATCH))
    _model["unresolved"] = ["Commonheader+8/+10 semanticroles andsubtype deleting-destructor helperbody remainunresolved; synchronous transfer/disposal isproved bynativeconsumer."]
    _model["limits"] = ["Static synchronousnotificationclosure,not completedrender/audio/asynclistenereffects or livehosttest."]

# Full persisted acoustic schema is wider than the scripting getVoice projection.
_ACOUSTIC_READER = "captures/revalidation-20261018/track-retention-v1/voice-static-v4/presetRef3.json"
_ACOUSTIC_WRITER = "captures/revalidation-20261018/track-retention-v1/voice-static-v4/presetRef4.json"
_acoustic = _by_id["VoiceParameters"]
_acoustic["fields"] = [f for f in _acoustic["fields"] if not f["name"].startswith("unresolved_")]
for _name, _offset, _type, _ownership in [
    ("transpose_cents", "0x44", "float32", "value"),
    ("transpose_semitones", "0x48", "float32", "value"),
    ("consonant_duration", "0x50", "float32", "value"),
    ("render_mode", "0x54", "int32 enum: 0 omitted; 1 modePreferSpeed; 2 modePreferQuality", "value"),
    ("relaxed_pronunciation", "0x58", "int32 enum; default2 omitted; C4C040 string encoder/C51E30 decoder", "value"),
    ("european_pronunciation", "0x5C", "int32 enum; default2 omitted; C4C040 string encoder/C51E30 decoder", "value"),
    ("choir_part_name", "0xB8", "JUCE String UTF-8 text pointer", "owned_string"),
    ("choir_seating_seed", "0xC0", "uint32; reader uses native Var int64 conversion then truncates to32 bits", "value"),
    ("choir_seating_full_size", "0xC4", "int32", "value"),
    ("choir_seating_center_index", "0xC8", "int32", "value"),
]:
    _acoustic["fields"].append(field(_name, _offset, _type, _ownership, [_ACOUSTIC_READER, _ACOUSTIC_WRITER]))
_acoustic["projection"]["persisted_schema"] = {
    "reader": "C41CD0 parses the acoustic file dictionary; unknown keys ignored. Scalar values use native Var conversions. choirNumStems clamps1..16; choirSeatingSeed uses int64 conversion truncated to32 bits; fullSize/centerIndex use int32 conversion; separation is float32. Mode triples default missing dimensions to0 and insert via775E30.",
    "writer": "C55350 emits finite/NaN-tested acoustic float keys including transposeCents/transposeSemitones/consonantDuration; renderMode omitted at0; pronunciation flags omitted at2; vocalModeInherited/preset/params emitted; choirNumStems omitted at1; partName omitted empty; seed/fullSize/centerIndex omitted0; choirSeatingSeparation always emitted. Public getVoice instead exposes singers/spacing names for B0/CC and omits these additional stored fields.",
    "evidence": [_ACOUSTIC_READER, _ACOUSTIC_WRITER],
}
_acoustic["evidence"].extend([_ACOUSTIC_READER, _ACOUSTIC_WRITER])
_acoustic["unresolved"] = ["Exact pronunciation enum mapping in C4C040/C51E30.", "Native mode-map insertion/rehash and bucket-rebuild helper contracts remain incomplete."]

_OPERATION_DTORS = {
    "NoteReorderOperation": "70c290", "ReferenceReorderOperation": "70c290",
    "ReferenceTimeOperation": "70c290", "ReferenceVoiceOperation": "70c290",
    "NoteRangeOperation": "70c350", "NoteChangeOperation": "722510",
    "NoteCollectionOperation": "722510", "RetakeActiveOperation": "722510",
    "NotePropertyOperation": "70cc70", "NoteDirtyOperation": "70cc70",
    "GroupScaleOperation": "70cc70", "GroupNameOperation": "70cc70",
    "RetakeCollectionOperation": "70cc70",
}
for _model in MODELS:
    if _model["id"] not in _OPERATION_DTORS:
        continue
    _dtor_evidence = FRESH+"0x140"+_OPERATION_DTORS[_model["id"]]+".json"
    for _field in _model["fields"]:
        if _field["name"]=="link16":
            _field.update(name="attachment", type="optional polymorphic intrusive-refcounted object*; counter at attachment+8", ownership="owned_reference", evidence=[_dtor_evidence])
    _model["lifetime"]["release"] += " Deleting-destructor releases optional attachment10 byatomicdecrement(attachment+8),virtualdeletesattachment(flags1)whenpreviouscount1,thenfreesoperationifflags&1."
    _model["lifetime"]["evidence"].append(_dtor_evidence)
    _model["evidence"].append(_dtor_evidence)
    _model["unresolved"] = ["Operationheader+8 consumer and optional attachment concrete native type remain unresolved; producer initializes both zero."]
for _model in MODELS:
    if _model["id"]=="InstrumentalAudioMetadata":
        _model["fields"] = [f for f in _model["fields"] if f["name"]not in ("storage40", "storage48")]
        for _name,_off,_type,_own in [
            ("array_data","0x40","element type pending70F110","owned_array"),
            ("array_capacity","0x48","int32","value"),
            ("array_count","0x4C","int32","value"),
            ("storage50","0x50","uint64 copied verbatim","unresolved"),
            ("storage58","0x58","uint64 copied verbatim","unresolved"),
            ("storage68","0x68","uint64 copied verbatim","unresolved"),
            ("subobject70","0x70","16B native subobject copied766CA0","unresolved"),
            ("subobject80","0x80","16B native subobject copied766CA0","unresolved"),
        ]:
            _model["fields"].append(field(_name,_off,_type,_own,FRESH+"0x140be8850.json"))
        _model["lifetime"]["retain"] = "BE8850(destRCX,sourceRDX) retainsString30,replacesdestinationStringwithrelease,copiesduration38,independentlycopiesarray40/count4C via70F110 andfreesoldarray,copies50/58/68 words,766CA0-copies16Bsubobjects70/80. flag60 remainsconstructorstate."
        _model["lifetime"]["release"] += " Deleting76B970 calls767F50 then9E598C-freesrawobjectifflags&1."
        _model["evidence"].extend([FRESH+"0x140be8850.json",FRESH+"0x14076b970.json"])
        _model["unresolved"] = ["767F50 destructor graph;70F110 arrayelementtype;766CA0 subobjecttype; semanticString30/words50/58/68/flag60; native RTTI identity."]

MODELS.append(model(
    "ModelChildIntervalCache", "native_owned_polymorphic_cache",
    "BEB380 allocates32B wrapper withprimarytable14159CD20 andone80B zero-initialized allocation",
    [field("vtable", "0x00", "native function table14159CD20*", "static_borrowed", FRESH+"0x140beb380.json"),
     field("allocation", "0x08", "80B native structure*; allbytesinitializedzero", "owned_allocation", FRESH+"0x140beb380.json"),
     field("alias", "0x10", "same80B pointer initially; semantic role unresolved", "nonowning_alias", FRESH+"0x140beb380.json"),
     field("storage18", "0x18", "uint64 initialized0; semantic role unresolved", "value", FRESH+"0x140beb380.json")],
    [rel("ModelChildCollection", "collection+100 owns wrapper; constructedBEB380,destroyedbyvirtualslot0(flags1)in76DF00", FRESH+"0x140beb380.json")],
    dict(construct="BEB380 allocateswrapper32Bandstructure80B; assignsoutputuniqueowner", retain="No retain observed; collectionownsrawpointer", release="76DF00 invokeswrappervirtualdeletingdestructor; table slot0 points76CA60 inoriginalPE", invalidation="Owningcollectiondestruction", evidence=[FRESH+"0x140beb380.json",_GROUP_CLONE+"childContainerDestroy.json"]),
    [FRESH+"0x140beb380.json", _GROUP_CLONE+"childContainerDestroy.json"],
    ["76CA60 destructor graph;80B structuretype,fields andmutation/query operations;wrapperalias/count semantics."]
))
for _model in MODELS:
    if _model["id"]=="ModelChildCollection":
        _model["relationships"].append(rel("ModelChildIntervalCache", "ownedpointer100constructedBEB380", FRESH+"0x140beb380.json"))
        for _field in _model["fields"]:
            if _field["offset"].lower()=="0x100":
                _field.update(type="ModelChildIntervalCache*",ownership="owned_polymorphic_object")
        _model["unresolved"] = ["Remainingfields40..F8; ModelChildIntervalCache concrete80B structure/mutation semantics; nativecriticalsection internal layout."]
for _qualified in ("NoteGroup.clone", "NoteGroup.addNote", "NoteGroup.removeNote"):
    METHODS[_qualified]["models"].append("ModelChildIntervalCache")

# Original-PE RTTI and complete copy/destructor consumers refine ownership;
# element stride is evidence, but does not determine numeric interpretation.
_metadata = next(m for m in MODELS if m["id"] == "InstrumentalAudioMetadata")
_metadata["native_identity"] += "; RTTI TD1418B8D58 .?AVWlSrONSNhQR1C@@, COL1416162F0(signature1,offset0,self16162F0) verified in original PE"
for _field in _metadata["fields"]:
    if _field["name"] == "array_data":
        _field.update(type="4-byte trivially copied element*; signedness/numeric meaning unresolved", evidence=[FRESH+"0x14070f110.json"])
    elif _field["name"] in ("subobject70", "subobject80"):
        _field.update(type="JUCE array header: data+0, int32 capacity+8, int32 count+C; 8-byte trivially copied elements", ownership="embedded_owned_array", evidence=[FRESH+"0x140766ca0.json", FRESH+"0x140767f50.json"])
_metadata["lifetime"]["release"] = "767F50 clears counts8C/7C/4C, A16150-frees independent buffers80/70/40, releases String30 atomically attext-10, then destroys NestedObject base709990. Deleting76B970 frees144B allocation when flags&1. POD elements have no per-element destructor."
_metadata["lifetime"]["evidence"].extend([FRESH+"0x140767f50.json", FRESH+"0x140766ca0.json", FRESH+"0x14070f110.json"])
_metadata["evidence"].extend([FRESH+"0x140767f50.json", FRESH+"0x140766ca0.json", FRESH+"0x14070f110.json", "captures/synthv-unpacked-fixed.exe"])
_metadata["unresolved"] = ["Semantic String30/words50/58/68/flag60 and 4-byte/8-byte array element interpretation; stride and ownership alone do not establish numeric types."]
_cache = next(m for m in MODELS if m["id"] == "ModelChildIntervalCache")
_cache["native_identity"] += "; RTTI TD1418E2718 .?AVWIMfK7PTHYQaPXsh2fCfIHGG2Isey@@, COL141616690(signature1,offset0,self1616690) verified in original PE"
for _field in _cache["fields"]:
    if _field["name"] == "allocation":
        _field.update(name="sentinel", type="80B native sentinel/node*", ownership="owned_allocation")
    elif _field["name"] == "alias":
        _field.update(name="root", type="80B native node*; initially aliases sentinel8", ownership="owned_tree_root_unless_sentinel", evidence=[FRESH+"0x14076ca60.json"])
_cache["lifetime"]["release"] = "76CA60 ifroot10 nonNULL and!=sentinel8, destroys rootchildren10/18 via76CFF0, destroys rootpayload38 via70F4D0, freesroot; then destroys sentinelpayload38 and freessentinel; flags&1 freeswrapper."
_cache["lifetime"]["evidence"].append(FRESH+"0x14076ca60.json")
_cache["evidence"].extend([FRESH+"0x14076ca60.json", "captures/synthv-unpacked-fixed.exe"])
_cache["unresolved"] = ["Recursive76CFF0 and payload70F4D0 graphs; node field meanings and mutation/query operations; wrapper18 role."]

MODELS.append(model(
    "ModelChildIntervalCacheNode", "native_owned_tree_node",
    "80-byte node/sentinel allocation fromBEB380; recursive76CFF0; no polymorphic vtable proved", [
        field("child10", "0x10", "ModelChildIntervalCacheNode*; sentinel-terminated", "owned_child_unless_sentinel", FRESH+"0x14076cff0.json"),
        field("child18", "0x18", "ModelChildIntervalCacheNode*; sentinel-terminated", "owned_child_unless_sentinel", FRESH+"0x14076cff0.json"),
        field("records_begin", "0x38", "24-byte trivially destroyed record*", "owned_vector_buffer", FRESH+"0x14070f4d0.json"),
        field("records_end", "0x40", "one-past-used record*", "nonowning_vector_bound", FRESH+"0x14070f4d0.json"),
        field("records_capacity_end", "0x48", "one-past-allocation record*", "nonowning_vector_bound", FRESH+"0x14070f4d0.json"),
    ], [rel("ModelChildIntervalCache", "wrapper8 owns sentinel; wrapper10 ownsroot unlessidenticaltosentinel; recursivechildren terminateatsentinel", FRESH+"0x14076cff0.json")],
    lifetime("BEB380 zero-initializes all80 sentinelbytes; ordinarynodeconstruction notyettraced", "76CFF0 recursively freeschild10/18,70F4D0 freesPODvector38then9E598C freesnode; sentinel freedseparately by76CA60", "Cache destruction or untraced mutation path", FRESH+"0x14076cff0.json", "Exclusive tree ownership; no node refcount observed"),
    [FRESH+"0x140beb380.json", FRESH+"0x14076cff0.json", FRESH+"0x14070f4d0.json"],
    ["Fields00..0F/20..37; record24B field meanings and numeric types; ordinarynodeconstruction andmutation/query semantics."]
))
_cache["relationships"].append(rel("ModelChildIntervalCacheNode", "owns sentinel/root andrecursivechildgraph", FRESH+"0x14076cff0.json"))
_cache["evidence"].extend([FRESH+"0x14076cff0.json", FRESH+"0x14070f4d0.json"])
_cache["lifetime"]["evidence"].extend([FRESH+"0x14076cff0.json", FRESH+"0x14070f4d0.json"])
_cache["unresolved"] = ["Node/24B record field meanings and mutation/query operations; wrapper18 role. Recursive allocation disposal is statically closed."]
for _qualified in ("NoteGroup.clone", "NoteGroup.addNote", "NoteGroup.removeNote"):
    METHODS[_qualified]["models"].append("ModelChildIntervalCacheNode")
_by_id["NoteGroupReference"]["unresolved"] = ["SharedbaseRTTI; semanticStringB8/String190 names; InstrumentalAudioMetadata unexposed POD/string meanings; unexplained1F0/1F8 canonicalwords."]
METHODS["NoteGroupReference.clone"]["unresolved"] = ["Owned InstrumentalAudioMetadata copy/destructor allocation graph is closed, but unexposed Ref/acoustic/metadata field semantics remain unresolved."]
METHODS["NoteGroup.getScale"]["evidence"].append(FRESH+"0x140bb1a60.json")
METHODS["NoteGroupReference.setPitchOffset"]["evidence"].append(FRESH+"0x140bad150.json")
METHODS["NoteGroupReference.getTarget"]["evidence"].append(FRESH+"0x140bade70.json")
for _receiver in ("Note", "NoteGroup", "NoteGroupReference", "RetakeList"):
    METHODS[_receiver+".setScriptData"]["arguments"][0]["constraint"] = "String conversion through Var virtual+0x28; setter requires nonempty key. Get/has/remove do not impose this setter-only restriction."

MODELS.append(model("VocalModeParameterBucket", "native_hash_bucket_index", "16B bucket entry; two pointers into map-owned circular list", [
    field("first", "0x00", "VocalModeParameterNode*; sentinel when empty", "borrowed_container_index", FRESH+"0x1407115b0.json"),
    field("last", "0x08", "VocalModeParameterNode*; sentinel when empty", "borrowed_container_index", FRESH+"0x1407115b0.json"),
], [rel("VocalModeParameterNode", "indices borrow list-owned nodes; rebuilding relinks the same nodes without copying key/String owners", FRESH+"0x1407115b0.json")],
    lifetime("7115B0 rounds requested bucket count to power2, fills2 pointers per bucket with sentinel through701DD0, then reconstructs first/last ranges while relinking existing nodes", "Whole-map701120 frees pointer vector; buckets do not delete indexed nodes", "Rehash replaces index allocation and changes node iteration order", FRESH+"0x1407115b0.json", "No independent retain"),
    [FRESH+"0x1407115b0.json"], []))
_mode_map = next(m for m in MODELS if m["id"] == "VocalModeParameterMap")
_mode_map["fields"] = [dict(f,type="VocalModeParameterBucket*;16B entries") if f["name"] == "buckets_begin" else f for f in _mode_map["fields"]]
_mode_map["relationships"].append(rel("VocalModeParameterBucket", "owns2-pointer index entries for each bucket; mask=bucket_count-1", FRESH+"0x1407115b0.json"))
_mode_map["rehash"] = "C18D60 copies list nodes through76FED0 then computes requested count721820 and rebuilds7115B0.721820 dividesfloat32(nodeCount) by maxLoad0 beforeA30210 rounding/conversion; uses minimum8, currentbucketcount when sufficient, or8x currentcount below512 when sufficient.7115B0 rounds to power2, resets index pointers tosentinel, and relinks existingnodes into contiguous bucketranges using805D10 and String_compare."
_mode_map["evidence"].extend([FRESH+"0x140721820.json", FRESH+"0x1407115b0.json", FRESH+"0x14070e6c0.json"])
MODELS.append(model("ModelChildIntervalCacheRecord", "native_interval_multiset_value", "24B value fromBEB1C0; normalized interval plus duplicate ordinal", [
    field("begin", "0x00", "int64; minimum of input16B interval endpoints", "value", FRESH+"0x140beb1c0.json"),
    field("end", "0x08", "int64; maximum of input16B interval endpoints", "value", FRESH+"0x140beb1c0.json"),
    field("duplicate_ordinal", "0x10", "uint64;1+maximumordinal among records with exactly matching endpoints", "value", FRESH+"0x140beb1c0.json"),
], [rel("ModelChildInterval", "BEB1C0 normalizes16B interval into this24B cache value", FRESH+"0x140beb1c0.json"),
    rel("ModelChildIntervalCacheNode", "owned inline in node38 vector; no record destructor", FRESH+"0x14070f4d0.json")],
    lifetime("BEB1C0 queries76BE80, chooses duplicate ordinal, and inserts through76C800", "70F4D0 frees24B-stride buffer without per-value release", "Cache clear/mutation/destruction", FRESH+"0x140beb1c0.json", "POD value copy, no independent retain"),
    [FRESH+"0x140beb1c0.json", FRESH+"0x14070f4d0.json"], ["Node routing/query and insertion helpers76BE80/76C800 pending."]))
_cache["lifetime"]["invalidation"] = "BEB2F0 clear recursively destroys non-sentinel root graph, restores root=sentinel and resets wrapper18=0; collection774ED0 calls this after child/interval buffers are cleared."
_cache["evidence"].extend([FRESH+"0x140beb1c0.json", FRESH+"0x140beb2f0.json", FRESH+"0x140774ed0.json"])
_cache_node = next(m for m in MODELS if m["id"] == "ModelChildIntervalCacheNode")
_cache_node["fields"] = [dict(f,type="ModelChildIntervalCacheRecord*;24B stride") if f["name"] == "records_begin" else f for f in _cache_node["fields"]]
_cache_node["relationships"].append(rel("ModelChildIntervalCacheRecord", "owns24B POD record vector38", FRESH+"0x140beb1c0.json"))
MODELS.append(model("VocalModeParameterInsertResult", "native_stack_result_prefix", "Atleast9B consumed result atloc763BE0 within saved7639B0 instruction span; decompiler omits this adjacent routine", [
    field("node", "0x00", "VocalModeParameterNode*", "borrowed_map_owned_node", FRESH+"0x1407639b0.json"),
    field("inserted", "0x08", "uint8 boolean;0 existingkey,1 newnode", "value", FRESH+"0x1407639b0.json"),
], [rel("VocalModeParameterMap", "result node remains owned by map; BAB510 writes triple into returned node", FRESH+"0x140bab510.json")],
    lifetime("763BE0 receives caller-providedresultstorage; existingkey setsnode/false, insertion setsnewnode/true", "No resultowner release; stackstorage only", "Resultnode invalidated by maperase/destruction", FRESH+"0x1407639b0.json", "Result does not retain node or String"),
    [FRESH+"0x1407639b0.json", FRESH+"0x140bab510.json"], ["Unaccessed tailpadding/totalresultwidth; no16B size inferred solely from probable std::pair identity."]))
_mode_map["insertion"] = "Bounded instructions763BE0..763DD9 inside merged7639B0 capture: hashkey805D10/search710880; existingkey returnsnode,false. Elseallocate40B node,retainkey10,zero12Btriple18..23; checkfloat32(size+1)/bucketcount againstmaxLoad; rehash721820/7115B0 ifgreater; relinknode intoexistinglist andupdatebucketfirst/last; incrementsize10; returnnode,true. BAB510 writespitch/timbre/pronunciation floats18/1C/20."
_mode_map["evidence"].append(FRESH+"0x1407639b0.json")
_mode_node = next(m for m in MODELS if m["id"] == "VocalModeParameterNode")
_mode_node["lifetime"]["construct"] += "; original insertion763BE0 allocates40B, retainskey10, initializes12Btriplezero beforelinking; BAB510 then assigns3 parsedfloat32 values"
_mode_node["evidence"].append(FRESH+"0x1407639b0.json")
_mode_map["rehash"] = _mode_map["rehash"].replace("A30210 rounding/conversion", "A30210 ceil(float32) then integer conversion")
_mode_map["clear"] = "70E6C0 empty isno-op. For size>=bucket_count/8,710A50 destroysallnodes/keys, sentinelnext/prev self-link,size=0,and7021A0 fillsbucketvectorwithsentinel. Sparsebranch70F830 walksrange, decrementskeyStringowner/frees40Bnode/decrementssize, repairsfirst/lastbucketindices andboundarylinks. Bucketallocation/sentinel persist throughclear."
_mode_map["evidence"].extend([FRESH+"0x14070f830.json", FRESH+"0x140a30210.json"])
_mode_map["unresolved"] = ["Lookup helper710880 output-position contract pending; allocator-failure unwinding not separately modeled. Node/sentinel/bucket allocation,copy,rehash,clear and destruction ownership are traced."]
_mode_map["lifetime"]["retain"] += "; original763BE0 insertion and7115B0 rehash preserve independentnode/key ownership; clear70E6C0/70F830 releasesnodesbutpreservesindexallocation"
_cache["fields"] = [dict(f,name="record_count",type="uint64 accepted24B record count",evidence=[FRESH+"0x14076c800.json", FRESH+"0x140beb2f0.json"]) if f["name"] == "storage18" else f for f in _cache["fields"]]
_cache_node["fields"].extend([
    field("color", "0x00", "uint8 balancing metadata; initialized0", "value", FRESH+"0x14076c800.json"),
    field("parent", "0x08", "ModelChildIntervalCacheNode*; sentinel forroot", "borrowed_parent_link", FRESH+"0x14076c800.json"),
    field("maximum_record_end", "0x20", "int64; maximumend among same-start node records", "value", FRESH+"0x14076c800.json"),
    field("lower_bound", "0x28", "int64 initializedrecordbegin; augmentation semantics pending", "value", FRESH+"0x14076c800.json"),
    field("upper_bound", "0x30", "int64 initializedrecordend; propagated through76CD20", "value", FRESH+"0x14076c800.json"),
])
_cache_node["lifetime"]["construct"] = "76C800 emptytreeallocates80B root,color0,parent/children=sentinel,bounds20/28/30 initializedfromrecord,emptyvector38 then76D510 insertsfirst24Brecord; storesroot andrecordcount1. Childcreation76CDC0 pending."
_cache_node["evidence"].append(FRESH+"0x14076c800.json")
_cache_node["unresolved"] = ["Childcreation/balancing76CDC0,query76D120,augmentation76CD20,vectorinsertion76D510; bytes1..7padding not assigned semantic meaning."]
MODELS.append(model("VoiceDatabaseVersionKey", "native_version_lookup_value", "12B key copied asQWORD0+DWORD8 byAB0C50; equalityconsumesDWORD0,byte4,DWORD8", [
    field("major", "0x00", "int32 parsed decimal prefix", "value", FRESH+"0x140717ec0.json"),
    field("release", "0x04", "uint8 delimiter character a/b/dot; defaultsASCII dot", "value", FRESH+"0x140717ec0.json"),
    field("minor", "0x08", "int32 parsed suffix or0 when no delimiter", "value", FRESH+"0x140717ec0.json"),
], [], lifetime("717EC0 consumesownedString,parsesdecimalprefix/firsta,b,dot/suffix into12B callerstorage; AB0C50 also copiespreferredkeyfromgroup44", "Inlinevalue, noownerrelease", "Stack orcontainingregistrymodel lifetime", FRESH+"0x140717ec0.json", "Copiedvalue only"),
    [FRESH+"0x140717ec0.json", FRESH+"0x140ab0c50.json", FRESH+"0x140aacb90.json"], ["Bytes5..7padding unconsumed; parser decimal conversion edge semantics beyond keylayout."]))
MODELS.append(model("VoiceDatabaseRegistryGroup", "native_shared_version_group_consumed_prefix", "Atleast328B consumedprefix; managerentries holdNativeSharedPtr; AB0C50 name10/preferredkey44; AACB90 versionvector130", [
    field("name", "0x10", "JuceString", "owned_string_prefix_destructor_pending", FRESH+"0x140ab0c50.json"),
    field("preferred_version", "0x44", "VoiceDatabaseVersionKey", "inline_value", FRESH+"0x140ab0c50.json"),
    field("versions", "0x130", "MSVC vector<NativeSharedPtr<VoiceDatabaseCapability>>;begin130/end138/capacity140", "owned_vector_shared_elements", FRESH+"0x140aacb90.json"),
], [rel("NativeSharedPtr", "managerentrypairs retain grouppointee whilelockedlookupreadsname/key/vector; eachversionpair independentlyretainedforreturn", FRESH+"0x140ab0c50.json"),
    rel("VoiceDatabaseVersionKey", "preferred12Bvalueat44; bothspecialselectorStrings-1/-2 use thissamekey", FRESH+"0x140ab0c50.json"),
    rel("VoiceDatabaseCapability", "AACB90 searches16Bversionpairs bycapabilityversionkey28/2C/30", FRESH+"0x140aacb90.json")],
    lifetime("Registrygrouppopulation/constructor pending", "NativeSharedPtr strong8/weakC releaseproved; concretegroupdisposer pending", "Lastregistrygroupstrongowner", FRESH+"0x140ab0c50.json", "AB0C50 retains temporarygrouppair; releasesafterlookup; resultownsseparatecapabilitypair"),
    [FRESH+"0x140ab0c50.json", FRESH+"0x140aacb90.json"], ["Concreteconstructor/destructor andfullallocationwidth; unconsumedgroupfields."]))
MODELS.append(model("VoiceDatabaseCapability", "native_shared_capability_consumed_prefix", "Atleast52B accessspan: vtable0 and12Bversionkey28; setVoice onlycallsvirtualslot6(+30) boolean", [
    field("vtable", "0x00", "nativecapabilityvirtualtable*", "static_borrowed", FRESH+"0x140bab510.json"),
    field("version", "0x28", "VoiceDatabaseVersionKey", "inline_value", FRESH+"0x140aacb90.json"),
], [rel("VoiceDatabaseVersionKey", "AACB90 comparesDWORD28,byte2C,DWORD30", FRESH+"0x140aacb90.json"),
    rel("NativeSharedControlBlock", "lookupresult pair retainsstrongowner; BAB510 releasesstrong8/weakC throughvirtualdispose/controlfree", FRESH+"0x140bab510.json")],
    lifetime("Concreteproducerpending; borrowedfromregistryversionpair andretainedbyAACB90", "Strongzero invokesconcretecontrolvirtualslot0; weakzero invokescontrolslot1", "Laststrongowner", FRESH+"0x140aacb90.json", "NativeSharedPtrretainsresult; noindependentrawpointeeretain"),
    [FRESH+"0x140bab510.json", FRESH+"0x140aacb90.json", FRESH+"0x14070afd0.json"], ["Concreteproducer/control/disposeridentity; capabilityslot6 implementation. Prefixdefineslookupandcapabilityusage,notinstallationoractivationstate."]))
MODELS.append(model("VoiceDatabaseRegistryManager", "native_lazy_singleton_registry", "136B allocation7069B0/AB1360; global14191CC38; primarytable14158F3B0,listenerbase8 table14158F160", [
    field("vtable", "0x00", "nativevirtualtable14158F3B0*", "static_borrowed", FRESH+"0x140ab1360.json"),
    field("listener_vtable", "0x08", "nativevirtualtable14158F160*", "static_borrowed", FRESH+"0x140ab1360.json"),
    field("entries", "0x10", "JUCE array<NativeSharedPtr<VoiceDatabaseRegistryGroup>>;16B elements", "owned_array_shared_elements", FRESH+"0x140ab0c50.json"),
    field("entry_capacity", "0x18", "int32", "value", FRESH+"0x140ab1360.json"),
    field("entry_count", "0x1C", "int32", "value", FRESH+"0x140ab0c50.json"),
    field("entry_lock", "0x30", "nativecriticalsection; lockedthroughoutAB0C50", "embedded_OS_resource", FRESH+"0x140ab1360.json"),
], [rel("VoiceDatabaseRegistryGroup", "owns16Bsharedpairarray10; name/versionlookup doesnotproveactivationorinstallation", FRESH+"0x140ab0c50.json"),
    rel("NativeSharedPtr", "16Bentry/returnedcapability pair ownership", FRESH+"0x140ab0c50.json")],
    lifetime("7069B0 lazyconstructs136B onceundersingletonlock/recursionguard;AB1360 initializesarrays/lock,registerslistener8,thenAA6FE0populates; callingaccessorisnotread-only", "Concrete71B670destructor pending", "Singletonteardown orregistryrefresh", FRESH+"0x140ab1360.json", "Singletonglobalrawowner; perentryNativeSharedPtr ownership"),
    [FRESH+"0x1407069b0.json", FRESH+"0x140ab1360.json", FRESH+"0x140ab0c50.json"], ["Concrete71B670destructor; constructorinitializesadditional20..28/60..80containerswhoseownertype awaitsdisposalconsumer; group/capabilityproducergraph."]))
METHODS["NoteGroupReference.setVoice"]["models"].extend(["VoiceDatabaseRegistryManager", "VoiceDatabaseRegistryGroup", "VoiceDatabaseVersionKey", "VoiceDatabaseCapability", "VocalModeParameterBucket", "VocalModeParameterInsertResult"])
METHODS["NoteGroupReference.getVoice"]["models"].append("VocalModeParameterBucket")
_mode_map["key_lookup"] += "710880(map,outPair,key,precomputedHash) returns{insertionBefore,foundNode}; bucketempty yields{sentinel,NULL},miss yields{bucketfirst,NULL},hit yields{found.next,found}; noowners retained."
_mode_map["evidence"].append(FRESH+"0x140710880.json")
_mode_map["unresolved"] = []
_by_id["VoiceParameters"]["unresolved"] = [u for u in _by_id["VoiceParameters"]["unresolved"] if not any(term in u.lower() for term in ("mode-map", "hash", "rebuild"))]
_cache_node["fields"] = [dict(f,name="subtree_minimum_begin",type="int64 minimum recordbegin in subtree",evidence=[FRESH+"0x14076cdc0.json", FRESH+"0x14076cd20.json"]) if f["name"] == "lower_bound" else dict(f,name="subtree_maximum_end",type="int64 maximum recordend in subtree",evidence=[FRESH+"0x14076cdc0.json", FRESH+"0x14076cd20.json"]) if f["name"] == "upper_bound" else f for f in _cache_node["fields"]]
_cache_node["lifetime"]["construct"] += "76CDC0 allocates80B redchild(color1),parent/childreninitialsentinel,initializesboundsandownedrecordvector,linksleft/right,parent,propagatesminimum/maximumaugmentation,thenrecolors/rotatestobalance; rootblack(color0)."
_cache_node["query"] = "76CFB0 routesbyrecordbeginagainstnodefirstrecordbegin; allrecordsinnodehavethesamebegin andaresortedascendingend.76D120 returnscontainedrecords(begin>=querybegin,end<=queryend),recursesleftwhenstarteligible,iteratesnodeuntilend>queryend,andprunesrightwhensubtree_minimum_begin>queryend."
_cache_node["evidence"].extend([FRESH+"0x14076cdc0.json", FRESH+"0x14076cd20.json", FRESH+"0x14076cfb0.json", FRESH+"0x14076d120.json", FRESH+"0x14076d510.json"])
_cache_node["unresolved"] = ["Rotationhelpers76D2E0/76D3A0 andvectorreplacement76D680; bytes1..7 padding unconsumed."]
_cache_record = next(m for m in MODELS if m["id"] == "ModelChildIntervalCacheRecord")
_cache_record["unresolved"] = []
_cache_record["evidence"].extend([FRESH+"0x14076c800.json", FRESH+"0x14076d120.json", FRESH+"0x14076d510.json"])
_cache["unresolved"] = ["Rotationhelpers76D2E0/76D3A0 andvectorreplacement76D680; typednode/recordfields,construction,query andrecursiveallocationdisposalaretraced."]
for _qualified in ("NoteGroupReference.getVoice", "NoteGroupReference.setVoice"):
    METHODS[_qualified]["unresolved"] = [u for u in METHODS[_qualified]["unresolved"] if not any(term in u.lower() for term in ("map insertion", "map key", "bucket", "rehash"))]
MODELS.append(model("ModelChildIntervalCacheQueryResult", "native_owned_interval_result_vector", "24B MSVC vectorheader returnedin callerstorage by76BE80", [
    field("begin", "0x00", "ModelChildIntervalCacheRecord*", "owned_vector_buffer", FRESH+"0x14076be80.json"),
    field("end", "0x08", "one-past-used24Brecord*", "nonowning_vector_bound", FRESH+"0x14076be80.json"),
    field("capacity_end", "0x10", "one-past-allocated24Brecord*", "nonowning_vector_bound", FRESH+"0x14076be80.json"),
], [rel("ModelChildIntervalCacheRecord", "76D120 copiescontained24Brecords independently; returnedbufferdoesnotborrownodevector", FRESH+"0x14076d120.json")],
    lifetime("76BE80 zeroinitializesheader,reservesuint64-truncated(double(record_count)*0.25)through76CB00,traverses76D120,thenreallocatesshrink-to-fit orfreesemptybuffer", "BEB1C0 freesownedbufferafterduplicateordinalscan; buffers>=4096B validate/freealignedbackpointer", "Callertemporarydestruction", FRESH+"0x14076be80.json", "IndependentPODrecordcopies; no node/String/pointeeretain"),
    [FRESH+"0x14076be80.json", FRESH+"0x14076d120.json", FRESH+"0x140beb1c0.json"], []))
_cache["relationships"].append(rel("ModelChildIntervalCacheQueryResult", "queryreturnsindependentowned24Brecordvector", FRESH+"0x14076be80.json"))
_cache_node["lifetime"]["retain"] += "; rotations76D2E0/76D3A0 moveexistingnodes,parent/childlinks andcolorwithoutallocation orownerduplication; updatewrapperrootwhentheoldparentissentinel"
_cache_node["lifetime"]["release"] += "; vectorreplacement76D680 freesoldbuffer(normalorvalidatedalignedbackpointer),theninstallsbegin/end/capacity for24Brecords"
_cache_node["evidence"].extend([FRESH+"0x14076d2e0.json", FRESH+"0x14076d3a0.json", FRESH+"0x14076d680.json"])
_cache_node["unresolved"] = ["Augmentationrecompute76D460 bodypending; bytes1..7 padding unconsumed."]
_cache["unresolved"] = ["Augmentationrecompute76D460 bodypending; allocation/copy/query/rotation/clear/destruction ownership are traced."]
_registry = next(m for m in MODELS if m["id"] == "VoiceDatabaseRegistryManager")
_registry["lifetime"]["release"] = "71B670 clearsrelatedstaticowners,unregisterslistener8andconditionallyclearsglobal14191CC38;71B880destroys40Bsignal60;DeleteCriticalSection30;71D430destroys24Browsat20thenfreesbuffer;708130 releases16Bentrysharedpairsat10thenfreesbuffer;F50D50destroyscommonbase;flags&1 frees136Bmanager."
_registry["evidence"].extend([FRESH+"0x14071b670.json", FRESH+"0x14071b880.json", FRESH+"0x14071d430.json", FRESH+"0x140708130.json", FRESH+"0x140aa6fe0.json"])
_registry["lifetime"]["evidence"] = _registry["evidence"][:]
_registry_group = next(m for m in MODELS if m["id"] == "VoiceDatabaseRegistryGroup")
_registry_group["native_identity"] = "Exact344B object atcontrol+10 in360B allocate_shared allocation; controltable14158F008; managerentries holdNativeSharedPtr"
_registry_group["lifetime"]["construct"] = "AA6FE0 allocates360Bcontrol+object,setsstrong/weak8/C=1,table14158F008; constructorsAAF620(path,record)orAAF210(record)initialize344Bobjectatcontrol+10; selfweakpair0/8 isboundtocontrol; successfulpathbranchorrecordfallbackpublishesretainedpair into managerarray10."
_registry_group["evidence"].append(FRESH+"0x140aa6fe0.json")
_registry_group["unresolved"] = ["ConcreteconstructorsAAF620/AAF210 andcontrolstrongdisposer71D260; unconsumedgroupfields."]
_cache_node["augmentation"] = "76D460 recomputesminimum_begin fromnonempty-leftsubtree ornodefirstrecord.begin; maximum_end=max(left.maximum_end,right.maximum_end,node.maximum_record_end) using9E7450->9E6EC0 signed64max reduction (boundedoriginal-PEinstructioninspection). Rotationsswapcolors,repairlinks,recomputeoldrootthenpropagatemin/max to promotedroot."
_cache_node["evidence"].extend([FRESH+"0x14076d460.json", "captures/synthv-unpacked-fixed.exe"])
_cache_node["unresolved"] = ["Bytes1..7 padding unconsumed; no field meaning inferred."]
_cache["unresolved"] = []
_collection = next(m for m in MODELS if m["id"] == "ModelChildCollection")
_collection["lifetime"]["construct"] = "774A60 initializescriticalsection0,ownedchildrenJUCEarray30,embedded synchronizationstate48,constructsowned32B intervalcache100 throughBEB380,zerosparallel16Bintervalarray108."
_collection["evidence"].extend([FRESH+"0x140774a60.json", FRESH+"0x140774ed0.json", FRESH+"0x140769650.json"])
_collection["unresolved"] = ["Synchronizationprefix48..FF through7477C0; unconsumedgap40..47. Child/cache/interval allocation anddisposal graphs are closed."]
for _qualified in ("NoteGroup.clone", "NoteGroup.addNote", "NoteGroup.removeNote"):
    METHODS[_qualified]["models"].extend(["ModelChildIntervalCacheRecord", "ModelChildIntervalCacheQueryResult"])
MODELS.append(model("ModelChildCollectionLock", "native_embedded_exclusion_state", "184B collection48..FF;7477C0 receivespointertoembeddedstate", [
    field("spin", "0x00", "int32 atomiccompareexchange0/1", "synchronization_value", FRESH+"0x1407477c0.json"),
    field("wait_state", "0x08", "168B embeddednativewaitstate; F3AEE0 waits,F3AE70 signals", "embedded_synchronization_storage", FRESH+"0x140774a60.json"),
    field("active_count", "0xB0", "int32;7477C0 incrementsafterbothcounterszero,scopeexitdecrements", "synchronization_value", FRESH+"0x1407477c0.json"),
    field("other_count", "0xB4", "int32; acquisitionwaitsuntilactive_count+other_count==0", "synchronization_value", FRESH+"0x1407477c0.json"),
], [], lifetime("774A60 initializesinline spin/waitstate/counters; no separateheapallocation inobservedconstructor", "Inline storage; collection76DF00 hasnoindependentpointee/bufferreleaseforthis184Bstate", "Owningcollectionlifetime; lockscopeexitdecrementscounter/signalswaitstate", FRESH+"0x1407477c0.json", "7477C0 returnsborrowedstatepointerinscopeguard; no heapretain"),
    [FRESH+"0x1407477c0.json", FRESH+"0x140774a60.json", FRESH+"0x140774ed0.json"], ["Internal168Bwaitstatefields beyondnativewait/signalinterface; no fictitiousheapownerinferred."]))
_collection["fields"].append(field("exclusion_state", "0x48", "ModelChildCollectionLock;184B embeddedstate", "embedded_value", FRESH+"0x1407477c0.json"))
_collection["relationships"].append(rel("ModelChildCollectionLock", "embeddedat48; spansendFFbeforecachepointer100", FRESH+"0x140774a60.json"))
_collection["unresolved"] = ["Unconsumedgap40..47 andnativecriticalsection/embeddedwaitstateinternalfields; allconsumedchild/cache/interval/lockprefix fields andallocationownership aretraced."]
MODELS.append(model("VoiceDatabaseRegistryMetadataRow", "native_owned_metadata_value", "24B row inmanager20 JUCEarray; AA6FE0 copies2Stringsand2int32values", [
    field("text0", "0x00", "JuceString", "owned_string", FRESH+"0x140aa6fe0.json"),
    field("text8", "0x08", "JuceString", "owned_string", FRESH+"0x140aa6fe0.json"),
    field("category", "0x10", "int32 observed0..4", "value_semantics_unresolved", FRESH+"0x140aa6fe0.json"),
    field("flag", "0x14", "int32 observed0/1", "value_semantics_unresolved", FRESH+"0x140aa6fe0.json"),
], [rel("JuceString", "70A550 releasesString8then0; nootherownedrowpayload", FRESH+"0x14070a550.json")],
    lifetime("AA6FE0 obtains72BtemporaryrowscontainingtwoNativeStdStringvalues,convertsStringstotwoJuceStrings,andappends24Browinto manager20", "71D430 walks24Brows,70A550 releasesbothStrings;managerdestructorfreestheouterbuffer", "Registryrefresh/managerdestruction", FRESH+"0x140aa6fe0.json", "OwnedStringheaders copied/transferred,notborrowedtemporarytext"),
    [FRESH+"0x140aa6fe0.json", FRESH+"0x14071d430.json", FRESH+"0x14070a550.json"], ["TwoString/category/flagsemanticnames; completeoriginal72Bmetadataenumerationmodeloutsidelookupconsumedprefix."]))
MODELS.append(model("VoiceDatabaseRegistrySignal", "native_shared_notification_prefix", "40B manager60..87 state; initializedallzero byAB1360;71C4C0 dispatchesonlymode2", [
    field("source", "0x00", "NativeSharedPtr<JUCEarray<borrowedobserver*>>", "shared_control_owned", FRESH+"0x14071b880.json"),
    field("active_iterations", "0x10", "NativeSharedPtr<MSVCvector<borrowediterationState*>>", "shared_control_owned", FRESH+"0x14071c4c0.json"),
    field("mode", "0x20", "int32;0 constructor,2 enablesdispatch/clear", "value", FRESH+"0x14071c4c0.json"),
], [rel("NativeSharedPtr", "sourceanditerationlist eachindependentstrongcontrolowners;dispatchretainsbothduringcallbacks,destructionreleasesboth", FRESH+"0x14071b880.json")],
    lifetime("AB1360 zeroinitializes40B; externalobserverregistrationproduceroutsidecurrentlookupbody", "71B880 mode2clearssourcepointerarray andwrites0toactiveiterationstate+4,thenreleasesbothNativeSharedPtrpairs", "Managerdestruction/notificationdispatch", FRESH+"0x14071b880.json", "71C4C0 retainsbothpairswhilecallingborrowedobservervtable+8; iterationstateisborrowedstackrange registeredinvector"),
    [FRESH+"0x140ab1360.json", FRESH+"0x14071b880.json", FRESH+"0x14071c4c0.json"], ["Concreteexternalobserverregistrationproducer/controlpointees; lookup/constructorleavessignalemptyuntilotherhostcodeattachesobservers. No UIobserverclassesexpanded."]))
_registry["fields"].extend([
    field("metadata", "0x20", "JUCE array<VoiceDatabaseRegistryMetadataRow>;24B rows", "owned_array_and_String_elements", FRESH+"0x140aa6fe0.json"),
    field("metadata_capacity", "0x28", "int32", "value", FRESH+"0x140ab1360.json"),
    field("metadata_count", "0x2C", "int32", "value", FRESH+"0x140aa6fe0.json"),
    field("signal", "0x60", "VoiceDatabaseRegistrySignal;40B", "embedded_shared_owner", FRESH+"0x14071b880.json"),
])
_registry["relationships"].extend([rel("VoiceDatabaseRegistryMetadataRow", "owns24Browarray20", FRESH+"0x140aa6fe0.json"), rel("VoiceDatabaseRegistrySignal", "embedded40Bsignal60", FRESH+"0x14071b880.json")])
_registry["unresolved"] = ["Group/capabilityconcreteproducer/disposergraph; unconsumedbase/listenerinternals; signalexternalregistrationpointees documentedseparately."]
MODELS.append(model("VoiceDatabaseRegistrySourceRow", "native_owned_metadata_source_value", "72B temporaryvectorrowfrom009690; AA6FE0 consumesrow0/20Stringsand40/44int32", [
    field("text0", "0x00", "NativeStdString;32B", "embedded_owned_string", FRESH+"0x140aa6fe0.json"),
    field("text20", "0x20", "NativeStdString;32B", "embedded_owned_string", FRESH+"0x140aa6fe0.json"),
    field("flag", "0x40", "int32 mapped0/1", "value_semantics_unresolved", FRESH+"0x140aa6fe0.json"),
    field("category", "0x44", "int32 mapped0..4", "value_semantics_unresolved", FRESH+"0x140aa6fe0.json"),
], [rel("NativeStdString", "AA6FE0 destroysbothStringsthrough7012E0foreach72Browbeforefreeingoutervector", FRESH+"0x140aa6fe0.json"),
    rel("VoiceDatabaseRegistryMetadataRow", "converts2StringstopersistedJuceStringrow; numericfieldsreorderedcategorythenflag", FRESH+"0x140aa6fe0.json")],
    lifetime("009690 returnsindependentMSVCvector72Bsourcevalues; AA6FE0 iteratesfullrows", "AA6FE0 walksrows,7012E0(text20),7012E0(text0),thenfreesnormaloralignedouterbuffer", "Temporaryenumerationresultlifetime", FRESH+"0x140aa6fe0.json", "MetadataappendcreatesnewJuceStringowners; nosourceStringaliasretained"),
    [FRESH+"0x140aa6fe0.json"], ["String/category/flagsemanticnames andoriginalenumerationproducerbehavior."]))
_metadata_row = next(m for m in MODELS if m["id"] == "VoiceDatabaseRegistryMetadataRow")
_metadata_row["relationships"].append(rel("VoiceDatabaseRegistrySourceRow", "owned72Btemporarysourceprojectedinto24Brow", FRESH+"0x140aa6fe0.json"))
_metadata_row["unresolved"] = ["TwoString/category/flagsemanticnames; widthsandownershipareclosed."]
MODELS.append(model("VoiceDatabaseGroupMetadata", "native_embedded_owned_metadata", "80B object embeddedtwice in344Bregistrygroupat78/C8; destructor7038F0", [
    field("text", "0x00", "JuceString", "owned_string", FRESH+"0x1407038f0.json"),
    field("values", "0x08", "JUCEarrayheader; POD elementstridepending", "owned_array", FRESH+"0x1407038f0.json"),
    field("strings18", "0x18", "JUCEarray<JuceString>;16Bheader", "owned_array_String_elements", FRESH+"0x1407038f0.json"),
    field("strings28", "0x28", "JUCEarray<JuceString>;16Bheader", "owned_array_String_elements", FRESH+"0x1407038f0.json"),
    field("text38", "0x38", "JuceString", "owned_string", FRESH+"0x1407038f0.json"),
    field("records", "0x40", "JUCEarrayheader;706340 elementdisposerpending", "owned_array_elements_pending", FRESH+"0x1407038f0.json"),
], [rel("JuceString", "owns2Stringsand2Stringarrays;standardtextheaderretain/release", FRESH+"0x1407038f0.json")],
    lifetime("AAF210/AAF620 emptyinitialize2Stringsand4arrayheaders;subsequentmetadata populationpending", "7038F0 disposesrecords40through706340thenbufferfree,releasesString38,clearsStringarrays28/18through7063E0andfreesbuffers,freesPODbuffer8,releasesString0", "Registrygroupdestruction", FRESH+"0x1407038f0.json", "Copy/population contracts pending"),
    [FRESH+"0x1407038f0.json", FRESH+"0x140aaf210.json", FRESH+"0x140aaf620.json"], ["PODarray8strideandrecordarray40elementtype; fieldsemanticnames/population."]))
_registry_group["fields"] = [dict(f,ownership="owned_string") if f["name"] == "name" else f for f in _registry_group["fields"]]
_registry_group["fields"].extend([
    field("self", "0x00", "NativeWeakPtr<VoiceDatabaseRegistryGroup>", "weak_control_owned", FRESH+"0x140aaf010.json"),
    field("text18", "0x18", "JuceString", "owned_string", FRESH+"0x140aaf010.json"),
    field("folder_name", "0x20", "JuceString;pathlastcomponentinpathconstructor", "owned_string", FRESH+"0x140aaf620.json"),
    field("catalog_text", "0x28", "JuceString;source280BrecordString8", "owned_string", FRESH+"0x140aaf210.json"),
    field("path", "0x30", "JuceString;ownedpathwhenpathconstructor,emptyforrecordfallback", "owned_string", FRESH+"0x140aaf620.json"),
    field("version38", "0x38", "VoiceDatabaseVersionKey", "inline_value", FRESH+"0x140aaf210.json"),
    field("stable_version", "0x50", "VoiceDatabaseVersionKey;latestdot-release selectedbyrank", "inline_value", FRESH+"0x140aaf620.json"),
    field("strings60", "0x60", "JUCEarray<JuceString>;16Bheader", "owned_array_String_elements", FRESH+"0x140aaf010.json"),
    field("text70", "0x70", "JuceString", "owned_string", FRESH+"0x140aaf010.json"),
    field("metadata78", "0x78", "VoiceDatabaseGroupMetadata;80B", "embedded_owned_metadata", FRESH+"0x140aaf010.json"),
    field("metadataC8", "0xC8", "VoiceDatabaseGroupMetadata;80B", "embedded_owned_metadata", FRESH+"0x140aaf010.json"),
    field("strings118", "0x118", "JUCEarray<JuceString>;16Bheader", "owned_array_String_elements", FRESH+"0x140aaf010.json"),
    field("flag128", "0x128", "uint8;recordfallback initializes1;missingpreferredversion sets1", "value", FRESH+"0x140aaf620.json"),
    field("flag129", "0x129", "uint8 initialized0", "value_semantics_unresolved", FRESH+"0x140aaf210.json"),
    field("flag12A", "0x12A", "uint8 initialized0", "value_semantics_unresolved", FRESH+"0x140aaf210.json"),
    field("extra", "0x148", "optionalpolymorphicobject*;initialNULL", "exclusive_virtual_owner", FRESH+"0x140aaf010.json"),
    field("flag150", "0x150", "uint8 initialized0", "value_semantics_unresolved", FRESH+"0x140aaf210.json"),
])
_registry_group["relationships"].extend([rel("NativeWeakPtr", "selfpair0/8 retainsweakcontrol;AAF010 releasesweakonly", FRESH+"0x140aaf010.json"),rel("VoiceDatabaseGroupMetadata", "owns80Bmetadata78/C8", FRESH+"0x140aaf010.json")])
_registry_group["lifetime"]["release"] = "Strongdisposer71D260 invokesAAF010(object=control+10): clearsborrowedparent8ineachretainedversion,virtual-deletesoptionalextra148,71BAF0releasesversionpairs/freesvector,clearsStringarray118,destroysmetadataC8/78through7038F0,releasesString70,clearsStringarray60,releasesStrings30/28/20/18/10,thenreleasesweakselfcontrol8. Controlslot1=70F180 frees360Ballocationwhenweakzero."
_registry_group["evidence"].extend([FRESH+"0x140aaf210.json", FRESH+"0x140aaf620.json", FRESH+"0x140aaf010.json", FRESH+"0x14071d260.json", FRESH+"0x14071baf0.json"])
_registry_group["unresolved"] = ["Metadata78/C8 nestedarraytypes; source280Brecord/population; optionalextra148concreteproducer/type; flagsemanticnames. MainStrings/weakself/versionvectorsharedownershipareclosed."]
_url = next(m for m in MODELS if m["id"] == "VoiceDatabaseGroupMetadata")
_url["id"] = "NativeUrl"
_url["kind"] = "native_owned_parsed_url"
_url["native_identity"] = "80B parsed URL value; group78 profileImageUrl/C8 audioSampleUrl; AACDB0 constructsfromownedStringthroughEF1820"
_url["fields"] = [dict(f,name="url",type="JuceString") if f["name"] == "text" else dict(f,name="buffer",type="ownedbytebufferpointer;adjacent8Bsize/storage10",ownership="owned_buffer_size_contract_pending") if f["name"] == "values" else f for f in _url["fields"]]
_url["evidence"].append(FRESH+"0x140aacdb0.json")
_url["unresolved"] = ["Ownedbuffer8sizeword10 copycontract; recordarray40elementtype; URLparameter/body semantics beyondobservedownership."]
for _f in _registry_group["fields"]:
    if _f["name"] == "metadata78":_f.update(name="profile_image_url",type="NativeUrl;80B",evidence=[FRESH+"0x140aacdb0.json"])
    elif _f["name"] == "metadataC8":_f.update(name="audio_sample_url",type="NativeUrl;80B",evidence=[FRESH+"0x140aacdb0.json"])
    elif _f["name"] == "text18":_f.update(name="vendor",evidence=[FRESH+"0x140aacdb0.json"])
    elif _f["name"] == "strings60":_f.update(name="genres",evidence=[FRESH+"0x140aacdb0.json"])
    elif _f["name"] == "text70":_f.update(name="pitch_range",evidence=[FRESH+"0x140aacdb0.json"])
    elif _f["name"] == "strings118":_f.update(name="languages",evidence=[FRESH+"0x140aacdb0.json"])
    elif _f["name"] == "flag129":_f.update(name="is_trialable",type="uint8boolean;metadataonly,notactivationverdict",evidence=[FRESH+"0x140aacdb0.json"])
    elif _f["name"] == "flag12A":_f.update(name="is_download_available",type="uint8boolean;metadataonly,notinstallationverdict",evidence=[FRESH+"0x140aacdb0.json"])
for _r in _registry_group["relationships"]:
    if _r["target"] == "VoiceDatabaseGroupMetadata":_r["target"] = "NativeUrl"
_registry_group["evidence"].extend([FRESH+"0x140aacdb0.json", FRESH+"0x140aaec00.json"])

# RTTI values decoded directly from the original flat-RVA image, including
# hierarchy attributes, base-array descriptors and signed PMD displacements.
_rtti_common = [
    dict(type_descriptor="0x1418B6E80", native_name=".?AVtQmD8C4p5Z6MV5LEJNx53e@@", offset=0, contained_bases=3),
    dict(type_descriptor="0x1418AE1D8", native_name=".?AVDnVgjKMbevs7@@", offset=0, contained_bases=1),
    dict(type_descriptor="0x1418AE200", native_name=".?AVr7qoipadqv5mZ3kD56JciQ@@", offset=0, contained_bases=0),
    dict(type_descriptor="0x1418E2620", native_name=".?AVYjORG6BFDkrfwqkkHVSGy1rfAOkrF0FlRA0gCs3Iu@@@@", offset=0x30, contained_bases=0),
]
for _name,_col,_hierarchy in (("Note","0x141616428","0x141616638"), ("NoteGroup","0x141619B18","0x141618E58"), ("NoteGroupReference","0x141616068","0x141616028")):
    _item = next(m for m in MODELS if m["id"] == _name)
    _bases = [dict(x) for x in _rtti_common]
    if _name != "NoteGroup":
        _bases.append(dict(type_descriptor="0x1418E24E0", native_name=".?AVcTlpUzwmIhgW1wPAkF@@", offset=0x38, contained_bases=0,
                           observed_interface="vtable slots1/2/3 returnint64 onset/duration/end; slot0 adjustscompletepointer fordeletion"))
    _item["rtti_hierarchy"] = dict(complete_object_locator=_col, hierarchy=_hierarchy, attributes=1, bases=_bases,
                                   base_descriptor_common=dict(pdisp=-1,vdisp=0,attributes="0x40"), evidence=["captures/synthv-unpacked-fixed.exe"])
    _item["relationships"].extend([rel("ScriptableNestedObject", "tQmD base at0; includesDnV->r7 primarymodelchain", "captures/synthv-unpacked-fixed.exe"),
                                   rel("ScriptDataOwner", "nonpolymorphicownerbase at30, provedRTTI PMD mdisp48", "captures/synthv-unpacked-fixed.exe")])
    _item["evidence"].append("captures/synthv-unpacked-fixed.exe")
_by_id["Note"]["unresolved"] = ["Unexposedfieldsemantics outsideprovedlayout; basehierarchy andadjustments nowprovedbyoriginalPE RTTI."]
_by_id["NoteGroup"]["unresolved"] = ["Unexposedautomation-arraypolicy andunconsumedfieldsemantics; basehierarchy/childcache/collectionprefix ownership aretraced."]
_by_id["NoteGroupReference"]["unresolved"] = ["SemanticStringB8/String190 names; InstrumentalAudioMetadata unexposedPOD/stringmeanings; unexplained1F0/1F8canonicalwords. Basehierarchy andadjustments areproved."]

# Full instruction comparators, including their float32 classification leaf.
_float_comparison = "A1A490 tail-jumpsA403E0: float32 bitclassifier returns2 forNaN,1 forinfinity,0 forzero,-2 forsubnormal,-1 fornormal. AttrsfloatscompareequalwhenbothNaN orordinaryordered-equal(includingoppositesignedzero); infinitiesrequireusualsamevalue."
_phoneme_comparison = "BEA600 returnsDIFFERENT: float32left_offset+0 andstrength+C useordinaryordered-equality(twoNaNs differ),alt+10 comparesDWORDexactly; position+4/activity+8 use76B9F0,whichacceptsbothNaN,otherwiseordinaryequality,andacceptssame-signinfinities(A1A4A0movd/shr31 extractssignbit)."
for _model in MODELS:
    if _model["id"] == "NoteAttributes":
        _model["comparison"] = "BEA170 comparesall8float32overrides0..1C (lastviaBEA5A0),phonemecount2C/20Brecords20,boolean30/31,String38/40 bypointerorcontent. " + _float_comparison + " " + _phoneme_comparison
        _model["evidence"].extend([FRESH+"0x140bea170.json",FRESH+"0x140bea5a0.json",FRESH+"0x140a403e0.json",FRESH+"0x140bea600.json",FRESH+"0x14076b9f0.json"])
    elif _model["id"] == "PhonemeAttributes":
        _model["comparison"] = _phoneme_comparison
        _model["evidence"].extend([FRESH+"0x140bea600.json",FRESH+"0x14076b9f0.json",FRESH+"0x140a403e0.json",FRESH+"0x140a1a4a0.json"])
        _model["lifetime"]["construct"] = "BEA410 copiesentire20Brecord intoindependentcontiguousallocation,includingint32alt+10."
    elif _model["id"] == "NoteChangeFlags":
        _model["comparison"] = _float_comparison + " " + _phoneme_comparison + " BE8E10 mapsNote80/84/88->byte0,94/98/9C->bytes0and1,8C/90->byte4,B0->byte1,phonemesA0/AC->byte2,StringsB8/C0->byte3,B1->byte5."
        _model["unresolved"] = []
        _model["evidence"].extend([FRESH+"0x140a403e0.json",FRESH+"0x140bea600.json",FRESH+"0x14076b9f0.json",FRESH+"0x140a1a4a0.json"])
    elif _model["id"] == "NoteEditUndoAction":
        _model["comparison"] += " AttrsBEA170comparesall8overrideswithbothNaN-equality,phoneme20BrecordswithBEA600,booleansandStringcontent;retake/metadataexcluded. Comparatorisvirtualslot5(+28),notperformslot1."
        _model["comparison"] += " D9AA40 firstcallsslot5:TRUEdeletesactionwithoutperform/history;FALSEforwardstoProject+38 UndoManagerF48F30,orperforms via slot1thendeletesifnomanager. D9B2B0relaysownedactiontoparentslot7,ordetachedusesthesameslot5filter/slot1perform/delete. A1A4A0 returnsfloat32signbit(movd/shr31),so76B9F0same-signinfinitiescompareequal."
        _model["unresolved"] = []
        _model["evidence"].extend([FRESH+"0x140bea170.json",FRESH+"0x140bea5a0.json",FRESH+"0x140a403e0.json",FRESH+"0x140bea600.json",FRESH+"0x14076b9f0.json"])
        _model["evidence"].extend([FRESH+"0x140a1a4a0.json",FRESH+"0x140d9aa40.json",FRESH+"0x140d9b2b0.json"])

_metadata = next(m for m in MODELS if m["id"] == "InstrumentalAudioMetadata")
for _field in _metadata["fields"]:
    if _field["name"] == "string30":
        _field.update(name="source_location",type="JUCE String; BE89B0source/optionalbaseconstruction,backslash-to-slashnormalization",evidence=[FRESH+"0x140be89b0.json"])
_metadata["lifetime"]["construct"] += " BE89B0 initializesallthreearrayheaders40/70/80emptyandword68zero,flag60=1;words50/58arenotinitializedbythisconstructor;buildssource_location30fromconsumedsource/optionalbaseStringsandnormalizesbackslash→slash. EC5E10temporaryreaderprovidesduration38=int64reader18/doublereader8;readerthenvirtualdeleted. 7682B0allocates144Bandmoves/retainsStringinputsintothisconstructor."
_metadata["scope_boundary"] = "Exact275 getter/clone consumersreadduration38andcopy/freePODarrays40/70/80. DirectconstructorBE89B0leavesthemempty;BE8850preservesopaque4B/8Bvalueswithoutnumericaloperations. RTTIusersBDD9E0/BDDB50/C0C7E0/C0C8D0identifyparentchildIDs,notarrayelements. Strideandownershipdonotprovenumerictype;noDSPproducergraphinferred."
_metadata["evidence"].extend([FRESH+"0x140be89b0.json",FRESH+"0x1407682b0.json",FRESH+"0x140bdd420.json",FRESH+"0x140bddc80.json",FRESH+"0x140bdd9e0.json",FRESH+"0x140bddb50.json",FRESH+"0x140c0c7e0.json",FRESH+"0x140c0c8d0.json"])
_metadata["lifetime"]["evidence"].extend([FRESH+"0x140be89b0.json",FRESH+"0x1407682b0.json"])
_metadata["unresolved"] = ["Semanticmeaningofwords50/58/68/flag60andopaque4B/8Barrayelements;directexact275consumerspreservetheseasPODwithoutnumericinterpretation. Allocation/stride/copy/destructionareclosed;EC5E10temporaryreaderusedonlyfordurationandvirtualdeletionisexplicitopaqueboundary."]
_by_id["VoiceParameters"]["rtti_hierarchy"] = dict(type_descriptor="0x1418C8EE8", native_name=".?AVXbzneYMWZ@@", complete_object_locator="0x1415F69B8", hierarchy="0x1415F6C00", attributes=0,
    bases=[dict(type_descriptor="0x1418AE1D8",native_name=".?AVDnVgjKMbevs7@@",offset=0,contained_bases=1),dict(type_descriptor="0x1418AE200",native_name=".?AVr7qoipadqv5mZ3kD56JciQ@@",offset=0,contained_bases=0)],
    base_descriptor_common=dict(pdisp=-1,vdisp=0,attributes="0x40"), evidence=["captures/synthv-unpacked-fixed.exe"])
_capability = next(m for m in MODELS if m["id"] == "VoiceDatabaseCapability")
_capability["native_identity"] = "Common152B initializedstate viaAA87F0; concretelegacy152B14158F420 orDNNI168B14158F210;24Bsharedcontrol14158F100 ownsrawpolymorphicpointer16"
_capability["fields"].extend([
    field("parent_group", "0x08", "VoiceDatabaseRegistryGroup*;AAF010 clearsbeforegroupdies", "borrowed_parent", FRESH+"0x140aa87f0.json"),
    field("path", "0x10", "JuceString", "owned_string", FRESH+"0x140aa87f0.json"),
    field("name", "0x18", "JuceString;copiedtogroupname10", "owned_string", FRESH+"0x140aaf620.json"),
    field("vendor", "0x20", "JuceString;copiedtogroupvendor18", "owned_string", FRESH+"0x140aaf620.json"),
    field("initialization_result", "0x34", "uint8;AAAE70 storesALfromvirtualslot17;initial0", "value_semantics_unresolved", FRESH+"0x140aaae70.json"),
    field("capability_mode", "0x48", "int32 initialized2;virtualslot6 returns signed(mode<2)", "value_semantics_unresolved", FRESH+"0x140718410.json"),
])
_capability["lifetime"]["construct"] = "AA8660 createsuniqueownedlegacy152B viaAA87F0/table14158F420 orDNNI168B via719E60/table14158F210. AAAE70 allocates24Bcontrol14158F100 strong/weak8/C=1,payload16=rawpointer,movesuniqueownerintoreturnpair. Commonconstructorretainsownedpath10,emptiesname18/vendor20,versionkey28 andmetadata48."
_capability["lifetime"]["release"] = "Sharedstrongzero710B30 dereferencescontrol16 andcallsrawcapabilityvirtualslot0(flags1); legacy719BA0 andDNNI71B3C0 destroycommonmetadata48 via719DB0,basevia7180E0,thenfreeallocation. DNNI additionallyreleasesStringsA0/98 beforecommoncleanup. Controlslot1=70F180 frees24Bcontrolwhenweakzero."
_capability["evidence"].extend([FRESH+"0x140aa8660.json", FRESH+"0x140aaae70.json", FRESH+"0x140aa87f0.json", FRESH+"0x140719e60.json", FRESH+"0x140719ba0.json", FRESH+"0x14071b3c0.json", FRESH+"0x140718410.json", FRESH+"0x140710b30.json"])
_capability["unresolved"] = ["Commonmetadata48 fields/destructor719DB0 andbase7180E0; modeenumsemanticnames. Theseareconstructor/capabilityfacts,notinventoryavailabilitytests."]
for _id,_size,_table,_ctor,_dtor,_fields in (
    ("VoiceDatabaseLegacyCapability",152,"0x14158F420","0x140aa87f0.json","0x140719ba0.json",[]),
    ("VoiceDatabaseDnniCapability",168,"0x14158F210","0x140719e60.json","0x14071b3c0.json",[
        field("primary_dnni_path", "0x98", "JuceString;one/two*.dnniresultbranch", "owned_string", FRESH+"0x140719e60.json"),
        field("secondary_dnni_path", "0xA0", "JuceString;secondpathin2-resultbranch", "owned_string", FRESH+"0x140719e60.json")])):
    MODELS.append(model(_id,"native_concrete_capability",f"Exact{_size}B allocationAA8660;primarytable{_table}",_fields,
        [rel("VoiceDatabaseCapability","common152Bstateat0; no duplicatedbasefields",FRESH+_ctor)],
        lifetime("AA8660 selectsconcreteconstructorfromstaticfilesystembranch; no constructorcallperformed", "Virtualdeletingdestructor"+_dtor+" disposesownedfieldsandfreesallocationwhenflags1", "Lastsharedstrongowner", FRESH+_dtor, "Ownedby24Bsharedcontrol14158F100 rawpointer16"),
        [FRESH+"0x140aa8660.json",FRESH+_ctor,FRESH+_dtor],[]))
_registry_group["relationships"].extend([rel("VoiceDatabaseLegacyCapability","versionvectorcanholdlegacy152Binstances",FRESH+"0x140aa8660.json"),rel("VoiceDatabaseDnniCapability","versionvectorcanholdDNNI168Binstances",FRESH+"0x140aa8660.json")])
_url["fields"] = [dict(f,name="shared_objects",type="JUCEarray<intrusivelysharedpolymorphicpointer>;8Bpointerelements",ownership="owned_array_intrusive_shared_elements",evidence=[FRESH+"0x140706340.json",FRESH+"0x140718ad0.json"]) if f["name"] == "records" else f for f in _url["fields"]]
_url["lifetime"]["retain"] = "718AD0 independentlycopiesStrings,Stringarraysandbuffer; pointerarray40getsindependent8Bbuffer andincrementseachnonnullpointee'sint32refcount8; noNativeSharedPtrcontrolpairfortheseelements"
_url["evidence"].extend([FRESH+"0x140706340.json",FRESH+"0x140718ad0.json"])
_collection_lock = next(m for m in MODELS if m["id"] == "ModelChildCollectionLock")
_collection_lock["fields"] = [dict(f,type="NativeWaitableEvent;168B",evidence=[FRESH+"0x140774a60.json",FRESH+"0x140f3ae70.json"]) if f["name"] == "wait_state" else f for f in _collection_lock["fields"]]
_collection_lock["relationships"].append(rel("NativeWaitableEvent", "eventat8 exactlymatchesmanual_reset0/mutex8/condition58/triggeredA0 initialization andsameF3AE70signalconsumer; no duplicatedeventfields", FRESH+"0x140774a60.json"))
_collection_lock["unresolved"] = ["Wait/reset/STLprimitiveinternals centralizedinsharedNativeWaitableEvent model; unconsumedpadding4..7."]
_url["fields"] = [dict(f,type="JUCEarray<RefCountedNativeObject*>;8Bpointerelements") if f["name"] == "shared_objects" else f for f in _url["fields"]]
_url["relationships"].append(rel("RefCountedNativeObject", "array40 holdsintrusiveowners;718AD0 retainsrefs8,706340 releasesrefs8 andvirtual-deletesflags1whenlast", FRESH+"0x140706340.json"))
_url["fields"] = [dict(f,type="NativeBinaryBlock;16Binlinevalue",ownership="embedded_owned_byte_buffer",evidence=[FRESH+"0x140f3d8b0.json",FRESH+"0x140f3ea00.json"]) if f["name"] == "buffer" else f for f in _url["fields"]]
_url["relationships"].append(rel("NativeBinaryBlock","16Bpointer/bytecountat8;inlineheader,URLdestructoronlyfreespayloadnotheader",FRESH+"0x140f3d8b0.json"))
_url["evidence"].append(FRESH+"0x140f3d8b0.json")
_url["unresolved"] = ["URLparameter/bodyfieldsemanticnames; concreteintrusivepointeesunconsumedbyregistrylookup.80Bfieldwidths,String/array/buffer/intrusiveownershipareclosed."]
MODELS.append(model("NativeProductRecord", "native_owned_catalogue_value", "280B contiguousproductrecord;AFBE10 filterskind20='Voice Database' andcopies/mergeslocalandcataloguesources", [
    field("path", "0x00", "JuceString;catalogue/folderidentifierusedtoprojectgroupfolder20", "owned_string", FRESH+"0x140aaf210.json"),
    field("record_key", "0x08", "JuceString;deduplicationkeyandmetadatafilenamekey", "owned_string", FRESH+"0x140afbe10.json"),
    field("name", "0x10", "JuceString", "owned_string", FRESH+"0x140aaec00.json"),
    field("vendor", "0x18", "JuceString", "owned_string", FRESH+"0x140aaec00.json"),
    field("kind", "0x20", "JuceString;filterliteralVoice Database", "owned_string", FRESH+"0x140afbe10.json"),
    field("version", "0x28", "JuceString;parsedinto12Bversionkey", "owned_string", FRESH+"0x140aaec00.json"),
    field("storage30", "0x30", "24B inlineunconsumedstorage; noownedreleaseinthecompleterecorddestructor", "inline_storage_semantics_unresolved", FRESH+"0x1407176b0.json"),
    field("languages", "0x48", "JUCEarray<JuceString>;16Bheader", "owned_array_String_elements", FRESH+"0x140aaec00.json"),
    field("genres", "0x58", "JUCEarray<JuceString>;16Bheader", "owned_array_String_elements", FRESH+"0x140aaec00.json"),
    field("pitch_begin", "0x68", "int32", "value", FRESH+"0x140aaec00.json"),
    field("pitch_end", "0x6C", "int32", "value", FRESH+"0x140aaec00.json"),
    field("profile_image_url", "0x70", "NativeUrl;80B", "embedded_owned_value", FRESH+"0x140aaec00.json"),
    field("audio_sample_url", "0xC0", "NativeUrl;80B", "embedded_owned_value", FRESH+"0x140aaec00.json"),
    field("is_trialable", "0x110", "uint8booleanmetadata", "value", FRESH+"0x140aaec00.json"),
    field("is_download_available", "0x111", "uint8booleanmetadata", "value", FRESH+"0x140aaec00.json"),
    field("catalogue_selection_flag", "0x112", "uint8;AFBE10 catalogue-onlyappendrequiresflag0andtrialable1", "value_semantics_unresolved", FRESH+"0x140afbe10.json"),
], [rel("NativeUrl", "owns80BURLvalues70/C0", FRESH+"0x1407176b0.json"),rel("VoiceDatabaseRegistryGroup", "AAF210/AAF620consumeownedrecordfields;AAEC00retains/independentlycopiesselectednonemptyvalues", FRESH+"0x140aaec00.json")],
    lifetime("AFBE10 createsindependentJUCEarray280Brecordsusing717550copy;localproductentriesfilteredbykindandcataloguemetadataoverlaydeduplicatesbyrecord_key8", "71D980 walks280Brecords,7176B0 destroysURLsC0/70,Stringarrays58/48,sixStrings28..0;callerfreesouterarray", "Temporarymergedrecordarraydestruction;sourceownersindependent", FRESH+"0x140afbe10.json", "OwnedStringretains/deepcontainercopy;membershipdoesnotproveinstallationoractivation"),
    [FRESH+"0x140afbe10.json",FRESH+"0x1407176b0.json",FRESH+"0x14071d980.json",FRESH+"0x140aaec00.json"], ["717550fullcopybodypending;storage30semantics andunconsumedpadding113..117."]))
_registry_group["relationships"].append(rel("NativeProductRecord", "source280Brecordinthepath/fallbackconstructors", FRESH+"0x140aaf210.json"))
_operation_destructors = {
    "NoteReorderOperation":"70c290", "NoteRangeOperation":"70c350", "NoteChangeOperation":"722510",
    "PitchControlMembershipOperation":"773660", "NoteCollectionOperation":"722510",
    "NotePropertyOperation":"70cc70", "NoteDirtyOperation":"70cc70", "GroupScaleOperation":"70cc70",
    "GroupNameOperation":"70cc70", "ReferenceReorderOperation":"70c290", "ReferenceTimeOperation":"70c290",
    "ReferenceVoiceOperation":"70c290", "RetakeCollectionOperation":"70cc70", "RetakeActiveOperation":"722510",
}
for _item in MODELS:
    if _item["id"] not in _operation_destructors:continue
    _dtor = FRESH+"0x140"+_operation_destructors[_item["id"]]+".json"
    _item["fields"] = [field("base", "0x00", "ModelChangeEvent;24Bbaseprefix;concretevtableinnative_identity", "embedded_refcount_and_callback_link_owner", [_dtor,FRESH+"0x140f50cb0.json"])]+[f for f in _item["fields"] if f["offset"].lower() not in ("0x00","0x08","0x10")]
    _item["relationships"].extend([rel("ModelChangeEvent", "common24Bprefix;originalPEconcretetable slot1=F50CB0,slot0=verifieddeletingdestructor", _dtor),
                                   rel("RefCountedTargetLink", "base.callback_link10 releasesintrusiverefs8;F50CB0 loadslink.target10 beforecallbackdispatch", FRESH+"0x140f50cb0.json")])
    _item["lifetime"]["release"] += " Concrete deletingdestructor releasesbase.callback_link10 viaatomicrefs8andvirtualdelete(flags1),thenrawfreeseventwhenflags1; all14concretetablescheckedinoriginalPE."
    _item["evidence"].extend([_dtor,FRESH+"0x140f50cb0.json","captures/synthv-unpacked-fixed.exe"])
    _item["lifetime"]["evidence"].append(_dtor)
    _item["unresolved"] = (["Payloadflagconsumersemanticnamesremainunproved; widths/ownershipareknown."] if _item["id"] in ("PitchControlMembershipOperation","ReferenceVoiceOperation") else [])
_product = next(m for m in MODELS if m["id"] == "NativeProductRecord")
_product["fields"] = [f for f in _product["fields"] if f["name"] != "storage30"]+[
    field("storage30", "0x30", "uint32 copiedverbatim", "value_semantics_unresolved", FRESH+"0x140717550.json"),
    field("storage38", "0x38", "uint64 copiedverbatim", "value_semantics_unresolved", FRESH+"0x140717550.json"),
    field("flag40", "0x40", "uint8 copiedverbatim", "value_semantics_unresolved", FRESH+"0x140717550.json"),
]
_product["lifetime"]["construct"] = "AFBE10 createsindependentJUCEarray280Brecords;717550 retains6Stringowners,independentlycopiesbothStringarrayheaders/contentsvia71D1C0,constructs2URLvaluesvia714190,copiesDWORD30/QWORD38/byte40/pitchbounds/flags110..112. Localentriesfilteredbykind,cataloguemetadataoverlaydeduplicatesbyrecord_key8."
_product["evidence"].append(FRESH+"0x140717550.json")
_product["unresolved"] = ["Storage30/38/flag40semanticnames; unconsumedpadding34..37/41..47/113..117. Ownedfieldcopy/destructionaretraced; URLcopyconstructor714190 directbodypending."]
_rtti_report = "captures/model-inventory-20261023/notes-rtti-original-pe.json"
for _name in ("Note","NoteGroup","NoteGroupReference","VoiceParameters"):
    _item = next(m for m in MODELS if m["id"] == _name)
    _item["rtti_hierarchy"]["evidence"].append(_rtti_report)
    _item["evidence"].append(_rtti_report)
MODELS.append(model("VoiceDatabaseCapabilityRow", "native_owned_capability_metadata_row", "24B row ownedbymetadata38;71D7A0 strides24B", [
    field("name", "0x00", "JuceString", "owned_string", FRESH+"0x14071d7a0.json"),
    field("values", "0x08", "JUCEarrayheader;PODpayloadtype/strideunconsumedbydestructor", "owned_POD_buffer", FRESH+"0x14071d7a0.json"),
], [rel("JuceString", "rowString0 releasedthroughtextheaderrefcount", FRESH+"0x14071d7a0.json")],
    lifetime("Containingmetadataemptyinitializesouterarray; actualrowpopulationoutsidecurrentcapability-slot6 read", "71D7A0 clearsnestedcount14,freesnestedbuffer8,releasesname0foreach24Brow;metadata719DB0 freesouterbuffer", "Capabilitymetadatadestruction", FRESH+"0x14071d7a0.json", "No rowsharedretain; Stringandbufferownedbyrow"),
    [FRESH+"0x14071d7a0.json",FRESH+"0x140719db0.json"], ["NestedPODpayloadtype/stride androwpopulation; destructorconsumesonlyheader/free,notpayloadelements."]))
MODELS.append(model("VoiceDatabaseCapabilityMetadata", "native_owned_capability_metadata", "80B embeddedatcapability48;AA87F0 initializesallownedfields;719DB0 destroys", [
    field("mode", "0x00", "int32 initialized2;slot6 signedcompare<2", "value_semantics_unresolved", FRESH+"0x140718410.json"),
    field("text8", "0x08", "JuceString", "owned_string", FRESH+"0x140719db0.json"),
    field("text10", "0x10", "JuceString", "owned_string", FRESH+"0x140719db0.json"),
    field("strings18", "0x18", "JUCEarray<JuceString>;16Bheader", "owned_array_String_elements", FRESH+"0x140719db0.json"),
    field("strings28", "0x28", "JUCEarray<JuceString>;16Bheader", "owned_array_String_elements", FRESH+"0x140719db0.json"),
    field("records", "0x38", "JUCEarray<VoiceDatabaseCapabilityRow>;24Bstride", "owned_array_elements", FRESH+"0x14071d7a0.json"),
    field("flag48", "0x48", "uint8 initialized0", "value_semantics_unresolved", FRESH+"0x140aa87f0.json"),
], [rel("VoiceDatabaseCapabilityRow", "owns24Brecordarray38", FRESH+"0x14071d7a0.json")],
    lifetime("AA87F0 initializesmode2,2emptyStrings,3emptyarrayheaders,flag0;virtualmetadata-initializationmaypopulate", "719DB0 destroysrows38through71D7A0/freesbuffer,clearsStringarrays28/18through7063E0/freesbuffers,releasesStrings10/8", "Lastcapabilityowner", FRESH+"0x140719db0.json", "Embeddedexclusivecontainers; noindependentretain"),
    [FRESH+"0x140aa87f0.json",FRESH+"0x140718410.json",FRESH+"0x140719db0.json",FRESH+"0x14071d7a0.json"], ["Metadatafieldsemanticnames andnestedrowPODtype; virtualinitializationinternalsnotexpandedintoDSP."]))
_capability["fields"] = [f for f in _capability["fields"] if f["name"] != "capability_mode"]+[
    field("object38", "0x38", "optionalnativepolymorphicobject*;constructorNULL", "exclusive_virtual_owner", FRESH+"0x1407180e0.json"),
    field("object40", "0x40", "optionalnativepolymorphicobject*;constructorNULL", "exclusive_virtual_owner", FRESH+"0x1407180e0.json"),
    field("metadata", "0x48", "VoiceDatabaseCapabilityMetadata;80B", "embedded_owned_metadata", FRESH+"0x140719db0.json"),
]
_capability["relationships"].append(rel("VoiceDatabaseCapabilityMetadata", "embeddedat48; slot6 readsitsint32mode0", FRESH+"0x140718410.json"))
_capability["evidence"].extend([FRESH+"0x140719db0.json",FRESH+"0x1407180e0.json"])
_capability["unresolved"] = ["Opaqueexclusivepolymorphicpayloads38/40 areonlyvirtual-deletedinthesemethodpaths; internalDSPschemasunconsumed. Metadatapayloadsemanticsarenotinstallationoractivationpredicates."]
for _item in MODELS:
    if _item["id"] in _operation_destructors:
        _item["evidence"].append(_rtti_report)
_mode_map["lifetime"]["construct"] += "; sentinel40Binitializesonlynext/previousselflinks; key/triplepayloadisunconstructedandnotreleasedasordinarynode"
_url["lifetime"]["construct"] += ";714190 copyconstructorretainsString0/38,constructsindependentMemoryBlock8 viaF3EA00,deepcopiesStringarrays18/28 via71D1C0,andcopiesintrusivepointerarray40 via7179B0"
_url["evidence"].append(FRESH+"0x140714190.json")
_product["evidence"].append(FRESH+"0x140714190.json")
_product["unresolved"] = ["Storage30/38/flag40semanticnames; unconsumedpadding34..37/41..47/113..117.280Bownedfieldcopy/destructionaretraced."]
_url["evidence"].extend([FRESH+"0x140f3ea00.json",FRESH+"0x1407179b0.json"])
_url["unresolved"] = ["URLparameter/bodyfieldsemanticnames; concreteintrusivepointeesonlyretained/releasedthroughRefCountedNativeObjectprefixinthesemethodpaths.80Bcopy/assignment/destruction,widthsandownershipareclosed."]
_cap_row = next(m for m in MODELS if m["id"] == "VoiceDatabaseCapabilityRow")
_cap_row["fields"] = [dict(f,name="choice_pool",type="JUCEarray<4Bselectionvalues>;data8/capacity10/count14;AABCF0 readsDWORDat4*index",evidence=[FRESH+"0x140aabcf0.json"]) if f["name"] == "values" else f for f in _cap_row["fields"]]
_cap_row["evidence"].append(FRESH+"0x140aabcf0.json")
_cap_row["unresolved"] = ["Choice-pool4Bvaluenumericinterpretation/signedness; profile-tablecopygetterAA79E0 directbodypending. Rowheader/String/buffer/strideownershipareproved."]
_cap_metadata = next(m for m in MODELS if m["id"] == "VoiceDatabaseCapabilityMetadata")
_cap_metadata["unresolved"] = ["MetadataString/flagsemanticnames andchoice-pool4Bvaluenumericinterpretation; externalmetadata-loaderinternalsunconsumedbytypedprofileprojection. Ownedfieldgraphisclosed."]
_registry_group["unresolved"] = ["Optionalextra148 opaqueconcretepointeetypeonlyvirtual-deletedinthesepaths; flag128/150semanticnames; unconsumedpadding.344BString/weakself/URL/array/sharedversionownershipisclosed."]
_registry["unresolved"] = ["Unconsumedbase/listenerinternals; signalexternalobserverregistrationpointeesdocumentedseparately; metadatasemanticnames.136Bownedarrays/Strings/signal/criticalsectiondestructionistraced."]
_cap_row["lifetime"]["construct"] = "AA79E0 virtualslot7 reads capabilityarray80/count8C,allocatesindependent24Browarray,retainsnameString0and70F110-copies4Bchoice_pool8foreachrow,thensortsreturnedrows; sourcecontainersremainindependent. AABCF0alsoinitializesanownedfallbackrowwithone4Bzerochoice."
_cap_row["evidence"].append(FRESH+"0x140aa79e0.json")
_cap_row["unresolved"] = ["Choice-pool4Bvaluenumericinterpretation/signedness; originalexternalmetadata-loadingfieldnames. Rowallocation/copy/String/buffer/stride/destructionareproved."]
_cap_metadata["evidence"].append(FRESH+"0x140aa79e0.json")
_voice = _by_id["VoiceParameters"]
for _f in _voice["fields"]:
    if _f["name"] in ("relaxed_pronunciation","european_pronunciation"):
        _f.update(type='int32enum;0 false,1 true,2 null/default; nativeStringcodec literal false/true/null',evidence=[FRESH+"0x140c4c040.json",FRESH+"0x140c51e30.json"])
_voice["pronunciation_codec"] = dict(encode={"0":"false","1":"true","2":"null","other":"emptyString at14134A73E"},
    decode='ExactString true->1,false->0,allotherStrings->2;C51E30 consumesinputStringowner; theseareStringliterals,notnativeVar NULLtags.',
    evidence=[FRESH+"0x140c4c040.json",FRESH+"0x140c51e30.json","captures/synthv-unpacked-fixed.exe"])
_voice["evidence"].extend([FRESH+"0x140c4c040.json",FRESH+"0x140c51e30.json"])
_voice["unresolved"] = []
METHODS["NoteGroupReference.setVoice"]["unresolved"] = []

# Classify remaining evidence limits explicitly. These categories describe the
# observed contracts; an empty structural-gap list is not a completeness claim.
_semantic_remaining = {
    "Note", "NoteGroup", "NoteGroupReference", "RetakeList", "RetakeRecord",
    "PitchControlMembershipOperation", "ReferenceVoiceOperation",
    "InstrumentalAudioMetadata", "VoiceDatabaseRegistryMetadataRow",
    "VoiceDatabaseRegistrySourceRow", "NativeProductRecord",
    "VoiceDatabaseCapabilityRow", "VoiceDatabaseCapabilityMetadata",
}
_scope_remaining = {
    "ModelChildCollection", "ModelChildIntervalCacheNode",
    "VocalModeParameterInsertResult", "VoiceDatabaseVersionKey",
    "VoiceDatabaseRegistryGroup", "VoiceDatabaseCapability",
    "VoiceDatabaseRegistryManager", "ModelChildCollectionLock",
    "VoiceDatabaseRegistrySignal", "NativeUrl",
}
for _model in MODELS:
    _category = ("semantic_unknowns" if _model["id"] in _semantic_remaining
                 else "limitations" if _model["id"] in _scope_remaining else None)
    if _category and _model.get("unresolved"):
        _model.setdefault(_category, []).extend(_model["unresolved"])
        _model["unresolved"] = []
        _model["remaining_classification_evidence"] = list(_model["evidence"])

_note_models = {m["id"]: m for m in MODELS}
_note_models["ModelChildCollection"]["limitations"].append(
    "Embedded wait/reset primitives are delegated to NativeWaitableEvent; its internal STL is not duplicated here.")
_note_models["VoiceDatabaseRegistrySignal"]["relationships"].append(rel(
    "NativeListenerListState", "same40B two-owner-pair/mode state; selected cleanup71B880 and dispatch71C4C0 preserve borrowed observer/iteration pointers; concrete external observer classes are outside scope",
    FRESH+"0x14071b880.json"))
_node = _note_models["ModelChildIntervalCacheNode"]
_node["lifetime"]["construct"] = _node["lifetime"]["construct"].replace(
    " Childcreation76CDC0 pending.", " ")
for _model in MODELS:
    for _field in _model["fields"]:
        if _field["ownership"] == "value_semantics_unresolved":
            _field["ownership"] = "value"
        if _model["id"] == "InstrumentalAudioMetadata" and _field["name"] in ("storage50", "storage58", "storage68"):
            _field["ownership"] = "value"

for _qualified in ("NoteGroup.clone", "NoteGroupReference.clone"):
    _record = METHODS[_qualified]
    _record.setdefault("semantic_unknowns", []).extend(
        _note_models["NoteGroup" if _qualified == "NoteGroup.clone" else "NoteGroupReference"]["semantic_unknowns"])
    _record["unresolved"] = []
METHODS["NoteGroup.clone"]["limitations"] = [
    "Ordinary child allocations, parent rebinding, collection lock/cache prefix, interval nodes and24B records have traced copy/destructor ownership. Unexposed field meanings and unaccessed padding remain separate evidence limits; this does not claim every unrelated NoteGroup subsystem is reconstructed."]
for _name, _meaning in {
    "VoiceDatabaseVersionKey": "Decimal parser conversion edge behavior beyond the12B key layout remains unverified; bytes5..7 are unaccessed padding.",
    "VoiceDatabaseRegistryGroup": "Flag128/150 product meanings remain unknown; optional148 pointee is an explicit virtual-delete-only boundary.",
    "VoiceDatabaseRegistryManager": "Metadata field meanings remain unknown; selected136B ownership and destruction are traced.",
    "NativeUrl": "URL parameter/body field names remain unknown; retained intrusive objects use the proved RefCountedNativeObject prefix.",
}.items():
    _note_models[_name].setdefault("semantic_unknowns", []).append(_meaning)
_product = _note_models["NativeProductRecord"]
_product.setdefault("limitations", []).extend(_product["semantic_unknowns"])
_product["semantic_unknowns"] = ["Storage30/38/flag40 product meanings remain unknown; their widths and value-copy ownership are proved."]
_note_models["NativeUrl"]["lifetime"]["construct"] = _note_models["NativeUrl"]["lifetime"]["construct"].replace(
    "subsequentmetadata populationpending", "subsequent metadata population is outside the selected projection")

# Final completeness challenge found physical words hidden in semantic prose.
# The constructors/copy operations prove their extent, not their product names.
_reference = _note_models["NoteGroupReference"]
for _offset in ("0x1F0", "0x1F8"):
    _reference["fields"].append(field(
        "canonical_word_"+_offset[2:].lower(), _offset, "uint64 raw word; no pointer or signed arithmetic interpretation asserted", "value",
        [FRESH+"0x140c11930.json",FRESH+"0x140c0d4b0.json",FRESH+"0x140b316a0.json"]))
_reference["lifetime"]["construct"] += "; C11930 zeroes rawQWORD1F0/1F8 atC11A23/C11A2A; clone constructorC0D4B0 copies source1F8 atC0D66E/C0D675 and1F0 atC0D67C/C0D683 before content assignmentC092B0"
_reference["semantic_unknowns"] = [
    "StringB8/String190 product names, InstrumentalAudioMetadata POD meanings and canonical_word_1f0/1f8 domain meanings remain unknown; the two QWORD fields have proved initialization/value-copy and no destructor pointee release. B316A0 reads1F0 atB31A6B for cache restore comparison. Base hierarchy/adjustments are proved."]
_reference["evidence"].extend([FRESH+"0x140c11930.json",FRESH+"0x140c0d4b0.json",FRESH+"0x140b316a0.json"])
METHODS["NoteGroupReference.clone"]["semantic_unknowns"] = list(_reference["semantic_unknowns"])
_group = _note_models["NoteGroup"]
_deferred_evidence = "captures/revalidation-20261018/selection-parent-counters-v1/static-v5/group_child_snapshot_release.json"
_group["fields"].extend([
    field("deferred_control_capacity", "0x2B8", "int32", "value", [_deferred_evidence,FRESH+"0x140c12f20.json"]),
    field("deferred_control_count", "0x2BC", "int32", "value", [_deferred_evidence,FRESH+"0x14076de10.json"]),
])
_group["evidence"].append(_deferred_evidence)
for _relationship in _group["relationships"]:
    if _relationship["target"] == "Automation":
        _relationship["relation"] = "owns distinct primary48 and secondary170 pointer arrays; getParameter returns an independently owned binding wrapper around a borrowed Automation model; element teardown70FA00 followed by outer buffer release76DE10"
        _relationship["evidence"] = [FRESH+"0x14076de10.json"]

# Semantic body review supplements the raw extraction, never replaces it.
for _method in METHODS.values():
    _method["semantic_body_review"] = {
        "report": "captures/model-inventory-20261023/notes-computed-100-method-completion-ledger.json",
        "status": "full_invoker_sole_call_and_environment_cell_adjustment_confirmed",
        "scope": "Static method contract and actual body instructions; raw native_path remains unchanged; not a universal live-state validity claim",
    }
_word_1f8 = next(f for f in _reference["fields"] if f["offset"] == "0x1F8")
_word_1f8["evidence"].append(FRESH+"0x140b5a460.json")
_word_1f8["consumer"] = "B5A460:B5A8FE reads this rawQWORD; B4E2B0 returns backend database metadata fingerprint, stored backend+752 atB5A930 and compared with this value before validity_map restoration. Generation algorithm is not inferred."
_reference["evidence"].append(FRESH+"0x140b5a460.json")
