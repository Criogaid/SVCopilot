"""Build131585 computed-group cache, sampler and result evidence.

These are distinct from the editable Note/Ref models. Cache readiness is a
native state value, not an assertion about voice availability or rendering.
"""

FRESH = "captures/model-inventory-20261023/functions/"
OLD = "captures/revalidation-20261019/computed-pitch/"


def field(name, offset, type_, ownership, evidence):
    return dict(name=name, offset=offset, type=type_, ownership=ownership,
                evidence=[evidence] if isinstance(evidence, str) else evidence)


def rel(target, relation, evidence):
    return dict(target=target, relation=relation, evidence=[evidence])


def model(id_, kind, identity, fields, relationships, lifetime, evidence, unresolved=()):
    return dict(id=id_, kind=kind, native_identity=identity, fields=fields,
                relationships=relationships, lifetime=lifetime, evidence=evidence,
                unresolved=list(unresolved))


def life(construct, release, invalidation, evidence, retain="Borrowed read-only by the three computed getters; no cache retain in these bodies."):
    return dict(construct=construct, retain=retain, release=release,
                invalidation=invalidation, evidence=evidence)


MODELS = [
    model("ComputedCacheTable", "native_two_level_cache_index",
          "embedded at document+0x28E0; B33570(table,Ref) uses typed parent Track index and mainRef0/extraRef(providerindex+1)", [
              field("track_rows", "0x00", "ComputedTrackCacheRow**", "native_owner_pending", FRESH+"0x140b33570.json"),
              field("track_count", "0x0C", "int32", "value", FRESH+"0x140b33570.json"),
          ], [rel("ComputedTrackCacheRow", "table[Track.index] then row[main0 or extra+1]", FRESH+"0x140b33570.json"),
              rel("NoteGroupReference", "typed borrowed lookup key; uses mainflag50/provider28/parentTrack", FRESH+"0x140b33570.json")],
          life("Lookup consumes already constructed native table", "Table owner allocation/destructor not traced", "Document/cache rebuild", [FRESH+"0x140b33570.json"]),
          [FRESH+"0x140b33570.json"], ["Complete table construction, capacity field and recursive teardown owner."]),
    model("ComputedTrackCacheRow", "native_reference_cache_pointer_array", "B33570 second index layer", [
        field("references", "0x00", "ComputedReferenceCache**", "native_owner_pending", FRESH+"0x140b33570.json"),
        field("reference_count", "0x0C", "int32", "value", FRESH+"0x140b33570.json"),
    ], [rel("ComputedReferenceCache", "row slots reference computed state per main/extra reference", FRESH+"0x140b33570.json")],
        life("Native owner not yet traced", "Native owner not yet traced", "Parent table rebuild", [FRESH+"0x140b33570.json"]),
        [FRESH+"0x140b33570.json"], ["Row construction, capacity and destructor graph."]),
    model("ComputedReferenceCache", "native_computed_reference_state", "88B access span throughB321D0; not editable Ref", [
        field("variant_count", "0x00", "int32; sampler uses positive count or1", "value", FRESH+"0x140b3a5c0.json"),
        field("notes", "0x20", "ComputedNoteCache**", "owned_children", OLD+"prerequisite-result-static/transfer.json"),
        field("notes_capacity", "0x28", "int32", "value", OLD+"prerequisite-result-static/transfer.json"),
        field("notes_count", "0x2C", "int32", "value", FRESH+"0x140bc7670.json"),
        field("group", "0x30", "NoteGroup*; passed to70EB40(group+58,noteindex)", "borrowed", OLD+"prerequisite-publish-static/cacheUpdate.json"),
    ], [rel("ComputedNoteCache", "B321D0 separately allocates176B and clonesB32BD0; getters borrow pointer array", OLD+"prerequisite-result-static/transfer.json"),
        rel("NoteGroup", "cache preserves raw group pointer distinct from Ref", OLD+"prerequisite-result-static/transfer.json")],
        life("B321D0 appends independently cloned note records into initialized destination and retains Strings8/10/40", "Full cache destructor pending", "Cache owner rebuild/destruction; copied records independent", [OLD+"prerequisite-result-static/transfer.json"]),
        [FRESH+"0x140b33570.json", OLD+"prerequisite-result-static/transfer.json"],
        ["Other88B fields, exact allocation owner, destructor and variant-count producer."]),
    model("ComputedNoteCache", "native_computed_note_state", "176B allocated inB321D0/cacheUpdate; nonpolymorphic copied snapshot B32BD0", [
        field("onset", "0x00", "int64 blick; Note.timeinterface38 virtualslot1", "value", FRESH+"0x140b32830.json"),
        field("end", "0x08", "int64 blick; Note.timeinterface38 virtualslot3", "value", FRESH+"0x140b32830.json"),
        field("rap", "0x10", "uint8 bool; Note.musicalType60==1", "value", FRESH+"0x140b32830.json"),
        field("even_syllable_duration", "0x11", "uint8 boolean copiedfromNote+B0 atB328D4/B328DB; notNote+B1 muted", "value", FRESH+"0x140b32830.json"),
        field("pitch", "0x14", "float32 MIDIsemitones=pitch64+detune68/100", "value", FRESH+"0x140b32830.json"),
        field("dispersion", "0x18", "float32[3] copiedNote94/98/9C; NaNclassifiedinput replaced1", "value", FRESH+"0x140b32830.json"),
        field("phonemes", "0x28", "JUCE String fromNote50", "owned_string_ref", FRESH+"0x140b32830.json"),
        field("lyrics", "0x30", "JUCE String fromNote48", "owned_string_ref", FRESH+"0x140b32830.json"),
        field("accent", "0x38", "JUCE String fromNote58", "owned_string_ref", FRESH+"0x140b32830.json"),
        field("language", "0x40", "JUCE String fromNoteB8", "owned_string_ref", FRESH+"0x140b32830.json"),
        field("phoneset", "0x48", "JUCE String fromNoteC0", "owned_string_ref", FRESH+"0x140b32830.json"),
        field("duration_seed", "0x50", "uint32 activetake+8", "value", FRESH+"0x140b32830.json"),
        field("pitch_seed", "0x54", "uint32 activetake+C", "value", FRESH+"0x140b32830.json"),
        field("suppressed", "0x6C", "uint8; nonzero skips phrase accumulation", "value", FRESH+"0x140b39590.json"),
        field("strings70", "0x70", "JUCE String array: data70, int32 capacity78/count7C; copy71D1C0", "owned_array_and_string_refs", [OLD+"prerequisite-copy-static/recordCopy.json", FRESH+"0x14073ea40.json"]),
        field("rap_tone", "0x80", "float32; NaN becomesVOID", "value", FRESH+"0x140bc7cb0.json"),
        field("rap_intonation", "0x84", "float32; NaN becomesVOID", "value", FRESH+"0x140bc7cb0.json"),
        field("variants", "0x88", "ComputedNoteVariant**", "owned_children", OLD+"prerequisite-copy-static/recordCopy.json"),
        field("variant_capacity", "0x90", "int32", "value", OLD+"prerequisite-copy-static/recordCopy.json"),
        field("variant_count", "0x94", "int32", "value", FRESH+"0x140bc7cb0.json"),
        field("source_note", "0x98", "Note*; B32AD0 storesinput,copy preservesrawpointer", "borrowed", FRESH+"0x140b32ad0.json"),
        field("note_identity", "0xA0", "JUCE String retainedfromNote40", "owned_string_ref", FRESH+"0x140b32830.json"),
        field("phoneme_state", "0xA8", "int32; getter requires1", "value", FRESH+"0x140bc8b80.json"),
        field("pitch_state", "0xAC", "int32; getter requires1", "value", FRESH+"0x140bc7670.json"),
    ], [rel("ComputedNoteVariant", "B32BD0 allocates176B per variant throughB32DE0; attributes/phonemes use firstvariant; pitch loopsselectedvariants", OLD+"prerequisite-copy-static/recordCopy.json"),
        rel("Note", "cacheUpdate refreshes record from current Note throughB32830", OLD+"prerequisite-publish-static/cacheUpdate.json")],
        life("B32AD0 setsallstorage/defaults,NaNrap80/84,statesA8/AC0,source98thenB32830refreshesNoteprojection. B32BD0 retainsStrings andindependentlyclonesarray70/variants88", "73EA40 releasesidentityA0,73EF00deletesvariants88thenfreesarray,7063E0releasesStringelements70thenfreesarray,releasesfiveStrings48..28,andfrees176B allocation", "Cache invalidation or owner destruction; flagsA8/AC reset by model events", [FRESH+"0x140b32ad0.json", FRESH+"0x14073ea40.json", OLD+"prerequisite-copy-static/recordCopy.json", OLD+"prerequisite-publish-static/cacheUpdate.json"]),
        [OLD+"prerequisite-copy-static/recordCopy.json", FRESH+"0x140bc7cb0.json"],
        ["Unprojected fields58..68; strings70 semantic role; variant-array destructor helper pending. No readiness cause inferred."]),
    model("ComputedNoteVariant", "native_computed_note_variant", "176B allocation copiedB32DE0; accessed viaComputedNoteCache88", [
        field("accent", "0x08", "JUCE String", "owned_string_ref_pending_dtor", FRESH+"0x140bc7cb0.json"),
        field("phonemes", "0x18", "ComputedPhoneme**", "owned_children_pending_dtor", FRESH+"0x140bc7cb0.json"),
        field("phoneme_count", "0x24", "int32", "value", FRESH+"0x14073ff50.json"),
        field("pitch_edge_count", "0x28", "int32; attenuation width in sample frames", "value", FRESH+"0x140b39590.json"),
        field("pitch_begin", "0x30", "float32*", "owned_vector_pending_dtor", FRESH+"0x140b39590.json"),
        field("pitch_end", "0x38", "one-past-used float32*", "vector_bound", FRESH+"0x140b39590.json"),
        field("pitch_capacity_end", "0x40", "one-past-allocation float32*", "vector_bound", FRESH+"0x140b32de0.json"),
        *[field("shared_payload_"+hex(o), hex(o), "pair{opaque payload*, native shared control*}; control.refs+8 retained", "shared_control_owned", FRESH+"0x140b32de0.json") for o in (0x48, 0x58, 0x68, 0x78, 0x88)],
        field("storage98", "0x98", "uint64 copiedverbatim", "unresolved", FRESH+"0x140b32de0.json"),
        field("pitch_delta", "0xA0", "float64 semitones", "value", FRESH+"0x140b39590.json"),
        field("storageA8", "0xA8", "uint64 copiedverbatim", "unresolved", FRESH+"0x140b32de0.json"),
    ], [rel("ComputedPhoneme", "attributes emitsfirstvariantphonemes; phoneme getter joins symbols withsingleASCIIspace", FRESH+"0x14073ff50.json")],
        life("B32DE0 retainsaccentString8,independentlymemcpycopiesfloat32pitchvector30,retainsfivecontrolpairsatcontrol+8,copies0/10/28/98/A0/A8,allocates56BphonemesandcopiesB33090", "Variant destructor pending", "Owning note cache destruction", [FRESH+"0x140b32de0.json"]),
        [FRESH+"0x140bc7cb0.json", FRESH+"0x140b39590.json", OLD+"prerequisite-copy-static/recordCopy.json"],
        ["Other variant fields, complete phoneme/pitch ownership and construction/destruction."]),
    model("ComputedPhoneme", "native_computed_phoneme_record", "pointer element from firstvariant+18", [
        field("symbol", "0x00", "JUCE String", "string_ref_pending_owner", FRESH+"0x140bc7cb0.json"),
        field("language", "0x08", "JUCE String", "string_ref_pending_owner", FRESH+"0x140bc7cb0.json"),
        field("activity", "0x18", "float64; NaN becomesVOID", "value", FRESH+"0x140bc7cb0.json"),
        field("position", "0x20", "float64; NaN becomesVOID", "value", FRESH+"0x140bc7cb0.json"),
    ], [], life("Producer/copy pending", "Destructor pending", "Owning variant replacement/destruction", [FRESH+"0x140bc7cb0.json"]),
        [FRESH+"0x140bc7cb0.json", FRESH+"0x14073ff50.json"], ["Allocation width, field10, producer/copy/destructor ownership."]),
    model("ComputedPitchSampler", "native_stack_sampling_context", "64B initialized atBC7670; buildB3A5C0/populateB399E0", [
        field("cache_table", "0x00", "ComputedCacheTable*", "borrowed", FRESH+"0x140bc7670.json"),
        field("reference", "0x08", "NoteGroupReference*", "borrowed", FRESH+"0x140bc7670.json"),
        field("storage10", "0x10", "uint64 initialized0", "value", FRESH+"0x140bc7670.json"),
        field("start", "0x18", "int64 project blick", "value", FRESH+"0x140bc7670.json"),
        field("end", "0x20", "int64 max(start,start+step*(count-1))", "value", FRESH+"0x140bc7670.json"),
        field("lanes_begin", "0x28", "ComputedPitchLane*", "owned_vector", FRESH+"0x140b3a5c0.json"),
        field("lanes_end", "0x30", "one-past-used ComputedPitchLane*", "vector_bound", FRESH+"0x140b3a5c0.json"),
        field("lanes_capacity_end", "0x38", "one-past-allocation ComputedPitchLane*", "vector_bound", FRESH+"0x140b3a5c0.json"),
    ], [rel("ComputedPitchLane", "one160B laneperpositiveRefCache.variantcount or1", FRESH+"0x140b3a5c0.json"),
        rel("TimeAxis", "build resolves Project+48 and convertsprojectblick/seconds", FRESH+"0x140b399e0.json"),
        rel("Automation", "addsGroup-local andparentTrack pitchautomation", FRESH+"0x140b399e0.json")],
        life("BC7670 initializescontext; B3A5C0 resizeslanes,clearscurves,translatesRef58 togroupinterval, thenB399E0 samples0.005-secondgrid", "740200 destroyslanes via7403A0 thenfreesvector; largealignedbuffer usesvalidatedbackpointer", "Getter return; no sampler pointer escapes", [FRESH+"0x140bc7670.json", FRESH+"0x140740200.json"]),
        [FRESH+"0x140b3a5c0.json", FRESH+"0x140b399e0.json", FRESH+"0x140740200.json"], ["Lane destructor body and temporary grid matrix helper ownership."]),
    model("ComputedPitchLane", "native_sampler_lane", "160B = four40B interpolators at0/28/50/78", [
        field("pitch", "0x00", "ComputedLinearInterpolator", "embedded_owner", FRESH+"0x140b3a5c0.json"),
        field("voicing", "0x28", "ComputedLinearInterpolator", "embedded_owner", FRESH+"0x140b38fd0.json"),
        field("secondary_pitch", "0x50", "ComputedLinearInterpolator", "embedded_owner", FRESH+"0x140b399e0.json"),
        field("secondary_voicing", "0x78", "ComputedLinearInterpolator", "embedded_owner", FRESH+"0x140b399e0.json"),
    ], [rel("ComputedLinearInterpolator", "sampler voiced testsvoicing>=1; pitch averagesonlyvoicedlanes usingfloat32", FRESH+"0x140b390a0.json")],
        life("B3A5C0 zeroesallfourcurvevectorheaders/cursors; B399E0 appendsknots viaD984E0", "7403A0 pendingbody; build independentlyfreesallfourpriorbuffers", "Sampler release/rebuild", [FRESH+"0x140b3a5c0.json"]),
        [FRESH+"0x140b3a5c0.json", FRESH+"0x140b38fd0.json", FRESH+"0x140b390a0.json"], ["Exact secondary pair semantics and lane destructor body."]),
    model("ComputedLinearInterpolator", "native_linear_sample_curve", "40B observed byD982A0 and sampler reset", [
        field("begin", "0x00", "ComputedSampleKnot*", "owned_vector", OLD+"static/curveEval.json"),
        field("end", "0x08", "one-past-used knot*", "vector_bound", OLD+"static/curveEval.json"),
        field("capacity_end", "0x10", "one-past-allocation knot*", "vector_bound", FRESH+"0x140b3a5c0.json"),
        field("last_index", "0x18", "int32 cachedlowersegmentindex", "value", OLD+"static/curveEval.json"),
        field("last_coordinate", "0x20", "float64 cachedquerycoordinate", "value", OLD+"static/curveEval.json"),
    ], [rel("ComputedSampleKnot", "16B POD elements; empty->0; constantoutsidebounds; linearbetweenknots", OLD+"static/curveEval.json")],
        life("Zero/reset byB3A5C0; appendD984E0", "Vector buffer freed withlargeallocationbackpointerhandling; PODelements", "Lane reset/destruction", [FRESH+"0x140b3a5c0.json"]),
        [OLD+"static/curveEval.json", FRESH+"0x140b3a5c0.json"], ["Append duplicate-coordinate policy pendingD984E0; bytes1C..1F padding meaning unproved."]),
    model("ComputedSampleKnot", "native_curve_point", "16B POD stride", [
        field("coordinate", "0x00", "float64 projectblick", "value", OLD+"static/curveEval.json"),
        field("value", "0x08", "float32; semitonepitch orvoicingweight dependingcurve", "value", OLD+"static/curveEval.json"),
    ], [], life("D984E0 appends point", "No perelementcleanup; containingvectorownsbytes", "Containingcurve replacement/destruction", [OLD+"static/curveEval.json"]),
        [OLD+"static/curveEval.json", FRESH+"0x140b399e0.json"], ["Final4B padding semantics unproved."]),
]

# Wire projections have field keys, not offsets into the cache/native dictionary.
for _id, _schema, _body, _rule, _targets in [
    ("ComputedPitchResult", "ARRAY<DOUBLE semitones|VOID>", "bc7670", "Exactlycountitems whenready; empty ifcount<=0/cachemissing/anypitchstate!=1. UnvoicedsampleVOID; float32pitchpromotedtoDOUBLE. start/step areint64,countint32.", ["ComputedPitchSampler", "ComputedReferenceCache", "VarArray"]),
    ("ComputedAttributesResult", "ARRAY<DICT{accent:STRING,rapTone:DOUBLE|VOID,rapIntonation:DOUBLE|VOID,phonemes:ARRAY<DICT{symbol:STRING,language:STRING,activity:DOUBLE|VOID,position:DOUBLE|VOID}>}>", "bc7cb0", "Oneitempernote; all-or-empty ifanyphonemestate!=1 orvariantcount==0; firstvariantonly; NaN numericfieldsbecomeVOID. Stringsindependentlyretained.", ["ComputedNoteCache", "ComputedNoteVariant", "ComputedPhoneme", "DynamicObject", "VarArray", "Var"]),
    ("ComputedPhonemesResult", "ARRAY<STRING>", "bc8b80", "Onejoinedstringpernote; firstvariantphonemesymbolsjoinedwithASCIIspace; noexistingvariant yields emptystring. All-or-empty ifanyphonemestate!=1. Body dereferencescachelookupwithoutNULLguard; noinventedabsentcachebehavior.", ["ComputedNoteCache", "ComputedNoteVariant", "ComputedPhoneme", "VarArray", "JuceString"]),
]:
    _ev = FRESH+"0x140"+_body+".json"
    MODELS.append(model(_id, "native_Var_result_projection", _schema, [],
        [rel(t, "result dependency", _ev) for t in _targets],
        life("Body constructsnative Var ARRAY; dictionariesareDynamicObject; no rawcachepointerescapes", "OrdinaryVar/array/dictionarytypedrelease; temporaryarraysdisposedaftertransfer", "Last returnedVar owner release", [_ev], "Result independentlyownsStrings/arrays/dictionaries; sourcecacheborrowendsatreturn"),
        [_ev]))
    MODELS[-1]["projection"] = dict(schema=_schema, behavior=_rule, evidence=[_ev])

METHODS = {}

_models = {m["id"]: m for m in MODELS}
_ref = _models["ComputedReferenceCache"]
for _name, _off, _type, _owner in [
    ("string08", "0x08", "JUCE String; meaning pending", "owned_string_ref"),
    ("string10", "0x10", "JUCE String; meaning pending", "owned_string_ref"),
    ("flag18", "0x18", "uint8 copiedverbatim", "value"),
    ("flag19", "0x19", "uint8 copiedverbatim", "value"),
    ("reference", "0x38", "NoteGroupReference*; job resolvesvoicefromthispointer", "borrowed"),
    ("string40", "0x40", "JUCE String; meaning pending", "owned_string_ref"),
    ("storage48", "0x48", "uint64 copiedverbatim", "unresolved"),
    ("storage50", "0x50", "uint64 copiedverbatim", "unresolved"),
]:
    _ref["fields"].append(field(_name, _off, _type, _owner, OLD+"prerequisite-result-static/transfer.json"))
_ref["relationships"].append(rel("NoteGroupReference", "borrowedreference38; independent88B snapshot embeddedjob+68", OLD+"prerequisite-job-static/jobCtor.json"))
_ref["lifetime"]["construct"] += "; B37460 initializes88B job-localcopyat68: count1,Strings8/10/40empty,flags18/19zero,notesempty,rawgroup/refNULL,words48/50zero beforeB321D0"
_ref["evidence"].append(OLD+"prerequisite-job-static/jobCtor.json")
_variant = _models["ComputedNoteVariant"]
_variant["relationships"].append(rel("NativeSharedPtr", "five16B pairs48/58/68/78/88 useordinarynative strong/weakcontrolcontract; concretepointeetypesunproved", FRESH+"0x14073ef90.json"))
_variant["lifetime"]["release"] = "73EF90 releasesfivecontrolpairsbackwards: decrementstrong+8,controlslot0destroypointeeiflast,decrementweak+C,slot1freecontroliflast;7035C0freespitchvector30;73B400deletesphonemes18thenfreespointerarray; releasesaccent8.73EF00freesvariant176Bafterthisdtor."
_variant["evidence"].extend([FRESH+"0x140b32de0.json", FRESH+"0x14073ef90.json", FRESH+"0x14073ef00.json"])
_variant["lifetime"]["evidence"] = _variant["evidence"][:]
_variant["unresolved"] = ["Variantconstructor; semanticfields0/10/98/A8; concretepointee/controltypesforfiveNativeSharedPtr; phoneme deletionhelper73B400."]
_phoneme = _models["ComputedPhoneme"]
_phoneme["native_identity"] = "56B independentallocation inB32DE0 copiedB33090; firstvariantphonemepointerarray18"
_phoneme["fields"].extend([
    field("storage10", "0x10", "uint64 copiedverbatim; semantictypeunproved", "value", FRESH+"0x140b33090.json"),
    field("shared_payload", "0x28", "NativeSharedPtr; payload28/control30", "shared_control_owned", FRESH+"0x140b33090.json"),
])
_phoneme["relationships"].append(rel("NativeSharedPtr", "B33090retainscontrol30+8; controlstrong/weakreleaseverifiedininitialdestinationreplacement", FRESH+"0x140b33090.json"))
_phoneme["lifetime"]["construct"] = "B32DE0allocates56B;B33090retainssymbol0/language8,copieswords10/18/20,andindependentlyretainscontrol30+8,copyingNativeSharedPtr28"
_phoneme["evidence"].append(FRESH+"0x140b33090.json")
_phoneme["unresolved"] = ["Field10semantictype,concretesharedpayloadtypeandphonemedeletion73B400."]
for _id in ("ComputedPitchLane", "ComputedPitchSampler"):
    _models[_id]["evidence"].extend([FRESH+"0x1407403a0.json", FRESH+"0x140707770.json"])
_models["ComputedPitchLane"]["lifetime"]["release"] = "7403A0walks160Blanes;707770on78/50/28/0freesindependentPOD16Bpointvectors,zerosbegin/end/capacity;largeallocationsvalidatealignedbackpointer"
_models["ComputedPitchLane"]["unresolved"] = ["Exact secondary pair semantics and ordinarylaneconstructor beyondzero/reset."]
_models["ComputedPitchSampler"]["unresolved"] = ["Temporary gridmatrix helper ownership; sampler storage10semantic role."]

MODELS.extend([
    model("ComputedPitchGridContext", "native_stack_accumulation_context", "64B stackrecord passedB39590; initializedB399E0", [
        field("cache", "0x00", "ComputedReferenceCache*", "borrowed", FRESH+"0x140b399e0.json"),
        field("frame_count", "0x08", "int32; (endseconds-startseconds)/0.005 truncation", "value", FRESH+"0x140b399e0.json"),
        field("reference_offset", "0x10", "int64 blick fromRef58", "value", FRESH+"0x140b399e0.json"),
        field("reference_pitch", "0x18", "float64 convertedfromsignedint32Ref60", "value", FRESH+"0x140b399e0.json"),
        field("project", "0x20", "Project*; TimeAxis+48", "borrowed", FRESH+"0x140b399e0.json"),
        field("start_seconds", "0x28", "float64 snapped5ms", "value", FRESH+"0x140b399e0.json"),
        field("end_seconds", "0x30", "float64 maxsnappedend/start", "value", FRESH+"0x140b399e0.json"),
        field("step_seconds", "0x38", "float64 0.005", "value", FRESH+"0x140b399e0.json"),
    ], [rel("ComputedPitchGridMatrix", "fourtemporaryfloatmatricesforpitchsum/weight splitbycanonicalNote118==0/!=0; B39590addsselectedvariantframes; no muted-flaginterpretation", FRESH+"0x140b399e0.json"),
        rel("ComputedNoteVariant", "B39590usespitchvector30,edgecount28,pitchdeltaA0; note'scanonicalpitchthroughBEAC60", FRESH+"0x140b39590.json")],
        life("B399E0constructsinlinevaluesbeforeallnoteloops", "Noownedallocationincontextitself", "B399E0return", [FRESH+"0x140b399e0.json"]),
        [FRESH+"0x140b399e0.json", FRESH+"0x140b39590.json"]),
    model("ComputedPitchGridMatrix", "native_temporary_float_matrix", "24B outerMSVCvector; 24B rowsareMSVCvector<float32>; fourindependentmatricesB399E0", [
        field("rows_begin", "0x00", "row{float32*begin,end,capacity_end}*", "owned_rows_and_float_buffers", FRESH+"0x140b399e0.json"),
        field("rows_end", "0x08", "one-past-usedrow*", "vector_bound", FRESH+"0x140b399e0.json"),
        field("rows_capacity_end", "0x10", "one-past-allocationrow*", "vector_bound", FRESH+"0x140b399e0.json"),
    ], [], life("B399E0allocateszeroedfloat32templateofgridframecount,740130independentlycopiesforeachlane; templatefreedaftereachmatrixconstruction", "707EF0eachmatrixafterallknotsappended; fullhelperpending", "B399E0return", [FRESH+"0x140b399e0.json"]),
        [FRESH+"0x140b399e0.json"], ["740130rowcopyand707EF0recursivebufferreleasehelperbodies."]),
])

_ref["lifetime"]["release"] = "73F110 releasesString40,73EC20walksnotesbackwards/calls73EA40on176Bchildrenandfreesthepointerarray,releasesStrings10/8; embeddedcachebytesnotfreedby73F110itself"
_ref["lifetime"]["evidence"].extend([FRESH+"0x14073f110.json", FRESH+"0x14073ec20.json"])
_ref["evidence"].extend([FRESH+"0x14073f110.json", FRESH+"0x14073ec20.json"])
_ref["unresolved"] = ["Table-ownedcachefactoryandrow/tableallocationteardown; semanticStrings8/10/40/flags18/19/words48/50; variant-countproducer."]
_models["ComputedNoteCache"]["unresolved"] = ["Unprojectedfields58..68; strings70semantic role; originalvariantproducer. No readinesscauseinferred."]
_models["ComputedNoteCache"]["evidence"].extend([FRESH+"0x140b32ad0.json", FRESH+"0x140b32830.json", FRESH+"0x14073ea40.json", FRESH+"0x14073ef00.json"])
_variant["unresolved"] = ["Variantconstructor; semanticfields0/10/98/A8; concretepointee/controltypesforfiveNativeSharedPtr. Independentarray/stringandsharedcontrolcopy/disposalareclosed."]
_variant["evidence"].extend([FRESH+"0x14073b400.json", FRESH+"0x14073c960.json", FRESH+"0x1407035c0.json"])
_phoneme["lifetime"]["release"] = "73B400walkspointerarraybackwards,73C960releasesNativeSharedPtr28via control30 strong8/weakC slots0/1,releaseslanguage8thensymbol0;73B400thenfrees56Bphonemeallocation"
_phoneme["lifetime"]["evidence"].extend([FRESH+"0x140b33090.json", FRESH+"0x14073b400.json", FRESH+"0x14073c960.json"])
_phoneme["evidence"].extend([FRESH+"0x14073b400.json", FRESH+"0x14073c960.json"])
for _field in _phoneme["fields"]:
    if _field["name"] in ("symbol", "language"):
        _field["ownership"] = "owned_string_ref"
_phoneme["unresolved"] = ["Originalproducer; field10semantictype; concreteNativeSharedPtr28pointee/controltype."]
_matrix = next(m for m in MODELS if m["id"] == "ComputedPitchGridMatrix")
_matrix["lifetime"]["construct"] = "740130zeroesoutervector,allocates24Bperlane;707A30independentlyallocates4Bperframeandmemcpycopieseachfloatrowtemplate; temporarytemplatefreedafterconstruction"
_matrix["lifetime"]["release"] = "707EF0walks24Brows,7035C0freesrowfloatbufferwithlargealignedbackpointervalidation;thenfreesouterrowbufferandzerosallthreepointers"
_matrix["evidence"].extend([FRESH+"0x140740130.json", FRESH+"0x140707a30.json", FRESH+"0x140707ef0.json", FRESH+"0x1407035c0.json"])
_matrix["lifetime"]["evidence"] = _matrix["evidence"][:]
_matrix["unresolved"] = []
_models["ComputedPitchSampler"]["unresolved"] = ["Samplerstorage10semanticrole; originalcache/pointeeproducersremainseparatelyunresolved."]
_models["ComputedPitchSampler"]["relationships"].extend([
    rel("ComputedPitchGridContext", "B399E0constructstemporaryaccumulationrecordfromsamplerandRef", FRESH+"0x140b399e0.json"),
    rel("ComputedPitchGridMatrix", "owns fourtemporaryrowmatricesduringbuild; allreleasedbeforereturn", FRESH+"0x140b399e0.json"),
])
_models["ComputedNoteCache"]["fields"].extend([
    field("storage58", "0x58", "16B trivially copied; constructorinitializeszero", "value_semantics_unresolved", FRESH+"0x140b32bd0.json"),
    field("storage68", "0x68", "32-bit storage; initialized0xBF800000,copiedDWORD; numerictypeunproved", "value_semantics_unresolved", FRESH+"0x140b32ad0.json"),
])
_variant["fields"].extend([
    field("storage00", "0x00", "uint64 copiedverbatim; semantictypeunproved", "value_semantics_unresolved", FRESH+"0x140b32de0.json"),
    field("storage10", "0x10", "uint32 copiedverbatim; semantictypeunproved", "value_semantics_unresolved", FRESH+"0x140b32de0.json"),
    field("phoneme_capacity", "0x20", "int32", "value", FRESH+"0x140b32de0.json"),
])
for _field in _variant["fields"]:
    if _field["name"] == "accent":
        _field["ownership"] = "owned_string_ref"
    elif _field["name"] == "phonemes":
        _field["ownership"] = "owned_children"
    elif _field["name"] == "pitch_begin":
        _field["ownership"] = "owned_vector"
_curve = _models["ComputedLinearInterpolator"]
_curve["lifetime"]["construct"] = "B3A5C0zero/reset;D984E0lower-boundinserts16Bknotbycoordinateascendingthenvalueascendingatduplicatecoordinate,equalpairinsertedbeforeexistingpair; duplicatesnotcoalesced. Growthvia76AD80; resetscachedindex18/query20to0aftereveryinsert."
_curve["evidence"].append(FRESH+"0x140d984e0.json")
_curve["lifetime"]["evidence"].append(FRESH+"0x140d984e0.json")
_curve["unresolved"] = ["76AD80buffer-growthbody; bytes1C..1Fandknot+C..Fpaddingmeaningunproved. Duplicatecoordinatesarepreserved,notreplaced."]
_models["ComputedSampleKnot"]["lifetime"]["construct"] = "D984E0sortedinsertionofcoordinatefloat64andvaluefloat32; copies16Bincludinguninterpretedtail4B"
_models["ComputedSampleKnot"]["evidence"].append(FRESH+"0x140d984e0.json")
_lane = _models["ComputedPitchLane"]
_lane["lifetime"]["construct"] = "7406C0 zeroes all160 bytes per new lane, including four curve vector headers/cursors. B3A5C0 also resets existing lanes before population."
_lane["lifetime"]["retain"] = "740400 grows the outer vector by max(requested,oldcapacity+oldcapacity/2), initializes new lanes via7406C0, transfers each old curve's three buffer pointers and cursor state, zeroes source buffer pointers, then destroys/frees old outer storage. This is ownership transfer, not shared retention or deep copy."
_lane["evidence"].extend([FRESH+"0x1407406c0.json", FRESH+"0x140740400.json"])
_lane["lifetime"]["evidence"] = _lane["evidence"][:]
_lane["unresolved"] = ["Exact secondary pair consumer semantics outside the three getters."]
_models["ComputedPitchSampler"]["evidence"].extend([FRESH+"0x1407406c0.json", FRESH+"0x140740400.json"])

# Original cache construction and result publication are distinct from copying.
_ref["lifetime"]["construct"] = "B323A0 initializes88B: count1, Strings8/10/40empty, flags18/19zero, notesempty, words48/50zero; borrows inputRef38 and Ref.targetGroup200 into30; retains Ref.UUID40 into cache.identity40. Iterates group's current notes, allocates176B each viaB32AD0, thenB31EC0refreshes reference-level state."
_ref["evidence"].extend([FRESH+"0x140b323a0.json", FRESH+"0x140b34c80.json"])
_ref["lifetime"]["evidence"].append(FRESH+"0x140b323a0.json")
for _field in _ref["fields"]:
    if _field["name"] == "string40":
        _field.update(name="reference_identity", type="JUCE String retained from Ref.UUID40", evidence=[FRESH+"0x140b323a0.json"])
_ref["lifetime"]["invalidation"] += "; reference removal B34C80 calls73F110 then frees88B; added reference allocates88B/B323A0 and inserts owned pointer into row"
_row = _models["ComputedTrackCacheRow"]
for _field in _row["fields"]:
    if _field["name"] == "references":
        _field["ownership"] = "owned_children"
_row["fields"].append(field("reference_capacity", "0x08", "int32", "value", FRESH+"0x140b34c80.json"))
_row["lifetime"]["release"] = "73EB80 removes reference pointers backwards,73F110 destroys each88B cache then9E598C frees it; clears count andA16150-frees pointer buffer. Row wrapper disposal owner pending."
_row["lifetime"]["construct"] = "B34C80 allocates88B reference caches throughB323A0; growsrow pointerbuffer via703490 andshiftsindices oninsert/remove. Originalrow wrapperallocation pending."
_row["evidence"].extend([FRESH+"0x14073eb80.json", FRESH+"0x140b34c80.json"])
_row["lifetime"]["evidence"] = _row["evidence"][:]
_row["unresolved"] = ["Original16B row wrapper construction and outer-table destructor/factory."]
_variant["lifetime"]["construct"] = "B37460 job constructor resizes each independent note snapshot's variant count to referencecount: surplusvariants destroyed, missingvariants allocate176B withallscalar/pointerstoragezero andaccentString8empty. B32DE0 independently clones vectors/phonemes but retains five shared payload owners."
_variant["evidence"].append(OLD+"prerequisite-job-static/jobCtor.json")
_variant["lifetime"]["evidence"].append(OLD+"prerequisite-job-static/jobCtor.json")
_variant["unresolved"] = ["Semanticfields0/10/98/A8; concretepointee/controltypesforfiveNativeSharedPtr; original phoneme population producer B35ED0. Independent allocation/default construction/copy/disposal are traced."]
_models["ComputedNoteCache"]["lifetime"]["invalidation"] += "; B338F0 publication destroys current variant array then moves the worker snapshot's independent pointerbuffer/count/capacity into persistent NoteCache88,zeroing the source; strings70 transferred separately via75F130."
_models["ComputedNoteCache"]["evidence"].extend([FRESH+"0x140b338f0.json", FRESH+"0x140b34290.json"])
_models["ComputedNoteCache"]["unresolved"] = ["Unprojectedfields58..68 andStringarray70 semantics; original phoneme population producer. No readinesscauseinferred."]
for _field in _models["ComputedNoteCache"]["fields"]:
    if _field["name"] == "storage58":
        _field.update(name="render_interval_seconds", type="float64[2]; start58/end60, snapped5ms inB37460 throughProject.TimeAxis; end=max(start,end)", evidence=[OLD+"prerequisite-job-static/jobCtor.json"])
    elif _field["name"] == "storage68":
        _field.update(name="effective_pitch", type="float32; Ref.pitchDelta60+NoteCache.pitch14+acoustic.transposeCents44/100+transposeSemitones48; NaN acoustic terms replaced0", evidence=[OLD+"prerequisite-job-static/jobCtor.json"])
_models["ComputedNoteCache"]["unresolved"] = ["Stringarray70 semantic role; original phoneme population producer. No readinesscauseinferred."]

for _field in _ref["fields"]:
    if _field["name"] == "string08":
        _field.update(name="effective_language", type="JUCE String; descriptor override-language else language, adjusted to database default if unsupported", evidence=[FRESH+"0x140b31ec0.json"])
    elif _field["name"] == "string10":
        _field.update(name="effective_phoneset", type="JUCE String; descriptor override-phoneset else phoneset, adjusted with database default language", evidence=[FRESH+"0x140b31ec0.json"])
    elif _field["name"] == "flag18":
        _field.update(name="relaxed_pronunciation", type="uint8 bool; effective acoustic58 enum==1", evidence=[FRESH+"0x140b31ec0.json"])
    elif _field["name"] == "flag19":
        _field.update(name="european_pronunciation", type="uint8 bool; effective acoustic5C enum==1", evidence=[FRESH+"0x140b31ec0.json"])
_ref["projection"] = dict(variant_count="B31EC0 copies effective acoustic.choirNumStemsB0 into count0; nonNULL database whose virtualslot6 returns true forces1. No installation/activation conclusion follows from this capability call.", evidence=[FRESH+"0x140b31ec0.json"])
_ref["relationships"].extend([
    rel("VoiceDatabaseDescriptor", "C13070 resolves independent seven-String descriptor; B31EC0 chooses effective language/phoneset", FRESH+"0x140b31ec0.json"),
    rel("VoiceParameters", "C10B30 resolves effective208B acoustic copy for choir count and pronunciation flags;70A790 destroys temporary", FRESH+"0x140b31ec0.json"),
])
_ref["evidence"].append(FRESH+"0x140b31ec0.json")
_ref["unresolved"] = ["Original row/table ownership; words48/50 semantic meaning; concrete database capability object dependency (separate from descriptor)."]
_phoneme["lifetime"]["construct"] += "; B35ED0 directly creates fallback56B records with empty symbol/language, float64 fields10/18/20NaN, sharedpair28NULL; assigns symbol sil and engine default language for nonexcluded empty variants. B27E10 populates actual processed phonemes."
for _field in _phoneme["fields"]:
    if _field["name"] == "storage10":
        _field.update(type="float64; initialized NaN in original producer; semantic role pending", evidence=[FRESH+"0x140b35ed0.json"])
_phoneme["evidence"].append(FRESH+"0x140b35ed0.json")
_models["ComputedNoteCache"]["projection"] = dict(normalized_phonemes="B35ED0 normalizes explicit NoteCache.phonemes28 through B26530 and stores independent JUCE String array70; else derives tokens from lyrics30 after the special leading-period path. ReadinessA8 set1 by this preprocessing, including no-language-processor path; does not prove voiced output.", evidence=[FRESH+"0x140b35ed0.json"])
_models["ComputedNoteCache"]["unresolved"] = ["Original phoneme population B27E10 and concrete retained engine payload types; no readinesscauseinferred."]

MODELS.extend([
    model("ComputedCacheResultPacket", "native_owned_worker_result", "136B allocated inlineB359F0; transferred throughB33CE0, consumedB338F0", [
        field("track_index", "0x00", "int32", "value", OLD+"prerequisite-run-static/run.json"),
        field("reference_index", "0x04", "int32", "value", OLD+"prerequisite-run-static/run.json"),
        field("note_index", "0x08", "int32; -1 allnotes", "value", OLD+"prerequisite-run-static/run.json"),
        field("discarded", "0x0C", "uint8 boolean", "value", FRESH+"0x140b338f0.json"),
        field("cache_snapshot", "0x10", "ComputedReferenceCache;88B independent snapshot", "embedded_owner", OLD+"prerequisite-run-static/run.json"),
        field("changed_notes", "0x68", "JUCE int32 array; data68/capacity70/count74", "owned_array", FRESH+"0x140b338f0.json"),
        field("note_intervals", "0x78", "JUCE array of8B{int32 begin,end}; data78/capacity80/count84", "owned_array", OLD+"prerequisite-run-static/run.json"),
    ], [rel("ComputedReferenceCache", "B321D0 clones worker's snapshot into packet10; B338F0 moves changed variant arrays into persistentcache then destroys remaining packet graph", FRESH+"0x140b338f0.json"),
        rel("ComputedCacheWorkItem", "item58 exclusive packet owner until B33CE0 moves pointer and clears item58", FRESH+"0x140b33ce0.json")],
        life("B359F0 allocates136B and initializes inline88B snapshot; intervals fromB33340 transferred into78; B35ED0 fillschangednotes68", "73F9F0/73F920 orB338F0 freeinterval78/changed68,73F110 destroyscache10,thenfree136B; B338F0 may firsttransfer ownednotedata into persistentcache", "Worker result consumed or dropped; packet pointer cannot outlive queue consumption", [OLD+"prerequisite-run-static/run.json", FRESH+"0x140b338f0.json", FRESH+"0x14073f9f0.json", FRESH+"0x14073f920.json"], "Exclusive move from work item to locked result queue; no packet refcount"),
        [OLD+"prerequisite-run-static/run.json", FRESH+"0x140b338f0.json", FRESH+"0x140b33ce0.json", FRESH+"0x14073f9f0.json", FRESH+"0x14073f920.json"]),
    model("ComputedCacheWorkItem", "native_async_cache_job", "304B allocated byB34290/B34C80; ctorB37460; destructor73F500; primarytable141595648", [
        field("name", "0x08", "JUCE String", "owned_string_ref", FRESH+"0x14073f500.json"),
        field("cancelled", "0x18", "uint8; cancellation publication guard", "value", OLD+"prerequisite-run-static/run.json"),
        field("indices", "0x48", "int32[3] track/reference/note", "value", OLD+"prerequisite-job-static/jobCtor.json"),
        field("result", "0x58", "ComputedCacheResultPacket* orNULL", "exclusive_owner", FRESH+"0x14073f500.json"),
        field("controller", "0x60", "native cache controller*", "borrowed", OLD+"prerequisite-job-static/jobCtor.json"),
        field("snapshot", "0x68", "ComputedReferenceCache;88B independent copy", "embedded_owner", OLD+"prerequisite-job-static/jobCtor.json"),
        field("parameters", "0xC0", "56B native job parameter state; destructor718CE0", "embedded_owner_pending_fields", FRESH+"0x14073f500.json"),
        *[field("shared_"+hex(o), hex(o), "NativeSharedPtr", "shared_control_owned", FRESH+"0x14073f500.json") for o in (0xF8, 0x108, 0x118)],
        field("flags", "0x128", "uint8[4] controls298/299 observed by worker/inference; semantics pending", "value", OLD+"prerequisite-job-static/jobCtor.json"),
    ], [rel("ComputedReferenceCache", "owns independent working snapshot68; creates/resizes176B variants and derived note intervals/pitch", OLD+"prerequisite-job-static/jobCtor.json"),
        rel("NativeSharedPtr", "three pairsF8/108/118 release via strong8/weakC slots0/1", FRESH+"0x14073f500.json"),
        rel("ComputedCacheResultPacket", "exclusive result58; B33CE0 moves to queue", FRESH+"0x140b33ce0.json")],
        life("B37460 constructs304B job and clones persistent88B cache throughB321D0; queues throughF3B3E0", "73F500 releases three shared pairs,718CE0 parametersC0,73F110 snapshot68,remainingresult58 graph,thread state8083A0 at20,andname8. Deletingwrapper allocation disposal requires virtualslot0 owner", "Queue completion/cancellation/destruction; raw model links in snapshot remain borrowed", [OLD+"prerequisite-job-static/jobCtor.json", FRESH+"0x14073f500.json"]),
        [OLD+"prerequisite-job-static/jobCtor.json", FRESH+"0x140b34290.json", FRESH+"0x140b34c80.json", FRESH+"0x14073f500.json"],
        ["Job parameterC0 concrete fields/teardown718CE0; shared pointee types; job deletingwrapper and controller/queue complete owner graph."]),
    model("ComputedLanguageSegment", "native_temporary_language_partition", "32B vector element inB35ED0", [
        field("begin_note", "0x00", "int32 inclusive", "value", FRESH+"0x140b35ed0.json"),
        field("end_note", "0x04", "int32 exclusive", "value", FRESH+"0x140b35ed0.json"),
        field("language", "0x08", "JUCE String", "owned_string_ref", FRESH+"0x140b35ed0.json"),
        field("phoneset", "0x10", "JUCE String", "owned_string_ref", FRESH+"0x140b35ed0.json"),
        field("option18", "0x18", "uint8 fromjob129", "value", FRESH+"0x140b35ed0.json"),
        field("european_pronunciation", "0x19", "uint8 fromRefCache19", "value", FRESH+"0x140b35ed0.json"),
    ], [rel("ComputedReferenceCache", "partitions nonready note intervals by effective Note.language/phoneset falling back to Ref cache strings8/10", FRESH+"0x140b35ed0.json")],
        life("B35ED0 builds32B partitions; retains twoStringsperrecord; vector growth73FC50 orcopy73F770", "B35ED0 walksrecords+8 via70A550 then freesouter32Bvector,withlargealignedbackpointervalidation", "B35ED0 return", [FRESH+"0x140b35ed0.json"]),
        [FRESH+"0x140b35ed0.json"], ["First option18 semantic role and language processor result/model types."]),
])

_row["native_identity"] = "24B object: JUCE reference-cache pointer array at0 and borrowed Track pointer10; ctorB31DB0"
_row["fields"].append(field("track", "0x10", "Track*", "borrowed", FRESH+"0x140b31db0.json"))
_row["relationships"].append(rel("Track", "owns noTrack: B31DB0 borrows sourceTrack10; builds mainRef fromTrack3F0 andextrasTrack608/count614", FRESH+"0x140b31db0.json"))
_row["lifetime"]["construct"] = "B31DB0 zeroes array0/data/cap/count,borrowsTrack10,allocates88B mainRefcache atindex0 viaB323A0(Track3F0),thenallocates88BcacheforeachTrack608extraRef;703490growsownedpointerbuffer"
_row["evidence"].append(FRESH+"0x140b31db0.json")
_row["unresolved"] = ["Outer-table factory and destruction of24B row wrapper allocations."]
_phoneme["lifetime"]["construct"] += "; B27E10 firstdestroys oldvariantphones,thencreates56B records for every nonempty explicit-space token or processor syllable phone; owns newly converted symbol/language Strings; numeric fields10/18/20 NaN and NativeSharedPtr28 NULL."
_phoneme["evidence"].append(FRESH+"0x140b27e10.json")
_phoneme["unresolved"] = ["Field10 downstream numerical meaning; concreteNativeSharedPtr28 engine payload type after inference. Originalallocation/copy/disposalaretraced."]
_variant["fields"] = [dict(f, name="syllable_count", type="int32; number of processor-result syllables, or1 for explicit phone override", ownership="value", evidence=[FRESH+"0x140b27e10.json"]) if f["name"] == "storage10" else f for f in _variant["fields"]]
_variant["projection"] = dict(accent="B27E10 sets accent8 from parsed syllable tone; mandarin default0->1; explicit NoteCache.accent38 or final lyric digits override; empty/firstexcludedphone resets to native default. Number16 is syllable count, not model type flag.", evidence=[FRESH+"0x140b27e10.json"])
_variant["evidence"].append(FRESH+"0x140b27e10.json")
_variant["unresolved"] = ["Semanticfields0/98/A8; concretepointee/controltypesforfiveNativeSharedPtr. Originalallocation/defaultconstruction/phonemepopulation/copy/disposalaretraced."]
MODELS.extend([
    model("ComputedProcessorNoteResult", "native_temporary_language_processor_result", "24B element fromB24AD0; borrowed byB27E10 then destroyedB73AAC0", [
        field("text", "0x00", "JUCE String; semantic text role unproved", "owned_string_ref", FRESH+"0x140b35ed0.json"),
        field("syllables", "0x08", "JUCE array of ComputedProcessorSyllable; data8/capacity10/count14", "owned_array_and_elements", FRESH+"0x140b27e10.json"),
    ], [rel("ComputedProcessorSyllable", "32B contiguous syllables flattened to ownedvariant56Bphonemes; variant16receivessyllablecount", FRESH+"0x140b27e10.json")],
        life("B24AD0 createslanguageprocessorresult;73B770copy used byB35ED0 beforepassingtoB27E10", "73AC70destroys syllablearray8;String0 released;B35ED0 destroysouter24Barray via73AAC0", "Temporaryper-language-segment phonemization", [FRESH+"0x140b35ed0.json", FRESH+"0x140b27e10.json"]),
        [FRESH+"0x140b35ed0.json", FRESH+"0x140b27e10.json"], ["B24AD0resultfactory and73B770/73AC70/73AAC0 nestedcopy/disposalhelperbodies."]),
    model("ComputedProcessorSyllable", "native_language_processor_syllable", "32B contiguous element; copied inlineB27E10", [
        field("text", "0x00", "JUCE String; meaning unproved", "owned_string_ref", FRESH+"0x140b27e10.json"),
        field("tone", "0x08", "int32 converted to accentString byB27E10", "value", FRESH+"0x140b27e10.json"),
        field("phones", "0x10", "JUCE String array; data10/capacity18/count1C", "owned_array_and_string_refs", FRESH+"0x140b27e10.json"),
    ], [], life("B27E10 independentlyretainsString0 and copiesphones10 via71D1C0 into temporary32Brecord", "7063E0releasesphoneStringsandA16150freesarray;thenString0release", "Owningprocessorresultortemporarycopydestruction", [FRESH+"0x140b27e10.json"]),
        [FRESH+"0x140b27e10.json"], ["Originalsyllableproducer and processorresult collection destructor helper."]),
    model("ComputedJobParameters", "native_owned_processing_parameters", "56B embedded workitemC0; destructor718CE0", [
        field("string", "0x00", "JUCE String", "owned_string_ref", FRESH+"0x140718ce0.json"),
        field("records", "0x08", "JUCE array; data8/capacity10/count14; elementtypepending71D730", "owned_array_and_elements", FRESH+"0x140718ce0.json"),
        field("storage18", "0x18", "uint64 initialized0x3F333333 inB37460; width/meaning pendingtypedconsumer", "value_semantics_unresolved", OLD+"prerequisite-job-static/jobCtor.json"),
        field("storage20", "0x20", "uint32 initialized0", "value_semantics_unresolved", OLD+"prerequisite-job-static/jobCtor.json"),
        field("values", "0x28", "JUCE array; data28/capacity30/count34; elementtypepending", "owned_array", FRESH+"0x140718ce0.json"),
    ], [], life("B37460 initializesStringempty,arrayheaderszero,scalar18bits0x3F333333,scalar20zero", "718CE0clearscount34andfreesvalues28;71D730destroysrecords8elementsandfreesbuffer;releasesString0", "Workitemdestruction", [OLD+"prerequisite-job-static/jobCtor.json", FRESH+"0x140718ce0.json"]),
        [OLD+"prerequisite-job-static/jobCtor.json", FRESH+"0x140718ce0.json"], ["Records8elementtype/destructor71D730;values28stride/type; scalar18/20typedconsumers."]),
])
_job = next(m for m in MODELS if m["id"] == "ComputedCacheWorkItem")
for _field in _job["fields"]:
    if _field["name"] == "parameters":
        _field.update(type="ComputedJobParameters", ownership="embedded_owner")
_job["relationships"].append(rel("ComputedJobParameters", "owns embedded56BstateatC0", FRESH+"0x140718ce0.json"))

_table = _models["ComputedCacheTable"]
_table["native_identity"] = "32B native cache table: JUCE owned-row array0, borrowed Project10, owned persisted-cache helper18; B316A0 resets/builds it; getter reaches its base at environment-context+28E0"
for _field in _table["fields"]:
    if _field["name"] == "track_rows":
        _field["ownership"] = "owned_children"
_table["fields"].extend([
    field("track_capacity", "0x08", "int32", "value", FRESH+"0x140b316a0.json"),
    field("project", "0x10", "Project*", "borrowed", FRESH+"0x140b316a0.json"),
    field("persistent_store", "0x18", "ComputedPersistentCacheStore* orNULL", "exclusive_owner", FRESH+"0x140b316a0.json"),
])
_table["lifetime"]["construct"] = "B316A0 replaces Project10, destroys prior helper18 via73ED10,73EE70 clears/frees24B rows, freesoldouterbufferifcapacitynonzero and resetscapacity. Allocates24B rowperProject.tracksC0/countCC throughB31DB0 and growsouterbuffer703490;allocates88B persisted-cache helper18."
_table["lifetime"]["release"] = "73EE70 walksrowpointersbackwards:73EB80 destroysrow's owned88B references andpointerbuffer,then9E598C frees24Brow. B316A0 also freesouterpointerbuffer duringreset. B35000 applies same rowdelete/free onTrack removal; outertableembeddedbytes lifetime belongs its host owner."
_table["lifetime"]["invalidation"] = "B316A0 project reset/rebuild or owner destruction; Track insert/removeB35000 changesindexing and invalidatesborrowed rowviews"
_table["evidence"].extend([FRESH+"0x140b316a0.json", FRESH+"0x140b35000.json", FRESH+"0x14073ee70.json"])
_table["lifetime"]["evidence"] = _table["evidence"][:]
_table["relationships"].extend([
    rel("Project", "borrowsProject10andusesactualTrackC0/countCC", FRESH+"0x140b316a0.json"),
    rel("ComputedPersistentCacheStore", "exclusive88B helper18; restoresownednote/variantpayloadsbyidentity", FRESH+"0x140b316a0.json"),
])
_table["unresolved"] = ["Final embeddedtable owner destructor beyond reset; persisted helper73ED10 disposal pending."]
_row["lifetime"]["release"] += " 73EE70 andB35000 free24Browallocationafter73EB80."
_row["evidence"].extend([FRESH+"0x14073ee70.json", FRESH+"0x140b35000.json"])
_row["unresolved"] = []
for _field in _ref["fields"]:
    if _field["name"] in ("storage48", "storage50"):
        _field.update(name="restored_generation" if _field["name"] == "storage48" else "current_generation", type="int64 generation/timestamp token copiedfromRef1F0 on successfuldiskrestore; two roles exactpolicy pending", ownership="value", evidence=[FRESH+"0x140b316a0.json"])
_ref["unresolved"] = ["Generation48/50 exact update policy; concrete database capability object dependency (separate from descriptor)."]
MODELS.append(model("ComputedPersistentCacheStore", "native_persisted_cache_owner", "88B allocatedinlineB316A0; nonpolymorphic owner, not a model database descriptor", [
    field("project", "0x00", "Project*", "borrowed", FRESH+"0x140b316a0.json"),
    field("cache_table", "0x08", "ComputedCacheTable*", "borrowed", FRESH+"0x140b316a0.json"),
    field("database", "0x10", "native database owner pointer; concrete type pending", "owned_native_resource", FRESH+"0x140b316a0.json"),
    field("string18", "0x18", "JUCE String; constructorempty", "owned_string_ref", FRESH+"0x140b316a0.json"),
    field("project_identity_string", "0x20", "JUCE String retainedfromProject180", "owned_string_ref", FRESH+"0x140b316a0.json"),
    field("lock", "0x28", "native CRITICAL_SECTION", "embedded_native_resource", FRESH+"0x140b316a0.json"),
], [rel("ComputedCacheTable", "B316A0mayrestorefields/readinessfrompersistednoteentrythenmovesownedvariantarraysintolivecache; rejectsentrieswithoutretainedenginepayload/pitchsamples", FRESH+"0x140b316a0.json")],
    life("B316A0allocates88B,borrowsProject/table,setsDBNULL,initializes2Stringsandcriticalsection,retainsProject180String,thenB2AD60cleansstaleon-diskcachefiles; database resource initialized lazily throughB2B0A0", "B316A0replacementpath runsB2A5D0/B29E60/B295C0/B29050,disposesDB10throughD99730/73DBB0/73DC30,destroyscriticalsection,releasesStrings20/18,andfrees88B; standalone73ED10pending", "Table projectreset or destruction", [FRESH+"0x140b316a0.json"]),
    [FRESH+"0x140b316a0.json"], ["Native database concrete resource prefix/ownership; standalone73ED10 destructor and lazyresourceconstructorB2B0A0; trailingbytes50..57 meaning unproved."]
))
_processor = next(m for m in MODELS if m["id"] == "ComputedProcessorNoteResult")
_processor["lifetime"]["construct"] = "B24AD0fills24Bresultrecordsand32Bsyllables,thenreturnsownedJUCEarraybytransferringbuffer/capacity/count;73B770 independentlyretainstext0,allocates32Bsyllables,and71D1C0-copieseachsyllable'sStringarray10"
_processor["lifetime"]["release"] = "73AAC0walks24Brecords:73AC70destroysowned32Bsyllablearray8thenreleasestext0; clearscountandfreesouterarray.73AC70releasesphoneStrings10andarraybuffer,releasessyllabletext0,thenfrees32Barraybuffer."
_processor["evidence"].extend([FRESH+"0x140b24ad0.json", FRESH+"0x14073b770.json", FRESH+"0x14073ac70.json", FRESH+"0x14073aac0.json"])
_processor["lifetime"]["evidence"] = _processor["evidence"][:]
_processor["unresolved"] = ["Text0semantic role; languageprocessor internals do not change verified independentresult ownership."]
_syllable = next(m for m in MODELS if m["id"] == "ComputedProcessorSyllable")
_syllable["evidence"].extend([FRESH+"0x140b24ad0.json", FRESH+"0x14073b770.json", FRESH+"0x14073ac70.json"])
_syllable["unresolved"] = ["Text0semantic role; parsed tone integer and phonestringarray layout/ownership areproved."]

MODELS.extend([
    model("ComputedEngineNoteBatch", "native_owned_inference_note_batch", "40B allocation inB6D030; owned104B rowvector plus variantcount/flags/timing", [
        field("rows_begin", "0x00", "ComputedEngineNoteRecord*", "owned_vector_and_elements", FRESH+"0x140b6d030.json"),
        field("rows_end", "0x08", "one-past-used row*", "vector_bound", FRESH+"0x140b6d030.json"),
        field("rows_capacity_end", "0x10", "one-past-allocation row*", "vector_bound", FRESH+"0x140b6d030.json"),
        field("variant_count", "0x18", "int32 fromRefCache.count0", "value", FRESH+"0x140b6d030.json"),
        field("flags", "0x1C", "uint8[4]; leading/trailing transition flags observed1D/1E", "value", FRESH+"0x140b6d030.json"),
        field("leading_gap", "0x20", "float64 seconds", "value", FRESH+"0x140b6d030.json"),
    ], [rel("ComputedEngineNoteRecord", "owned104Brows; B68390flattens borrowedengine pointers into engine API arrays without retaining rawpointers", FRESH+"0x140b68390.json")],
        life("B6D030allocates40B,initializesvector/flags/gap,andmovesbuilt104Browvectorintoobject", "72AA40releasesrowdoublevectors50/38andNativeSharedPtrvector0thenfreesouterrowbuffer; B6AF00frees40Bbatchallocation", "Inferencecall completion/rebuild", [FRESH+"0x140b6d030.json", FRESH+"0x14072aa40.json", FRESH+"0x140b6af00.json"]),
        [FRESH+"0x140b6d030.json", FRESH+"0x140b68390.json", FRESH+"0x14072aa40.json", FRESH+"0x140b6af00.json"]),
    model("ComputedEngineNoteRecord", "native_inference_note_record", "104B vector element; ctorB6A5A0", [
        field("engine_notes", "0x00", "MSVC vector<NativeSharedPtr<ComputedEngineNote>>;24B header", "owned_vector_and_shared_controls", FRESH+"0x140b6a5a0.json"),
        field("note_index", "0x18", "int32 primarycacheindex", "value", FRESH+"0x140b6a5a0.json"),
        field("other_note_index", "0x1C", "int32 secondaryindex or-1", "value", FRESH+"0x140b6a5a0.json"),
        field("flag20", "0x20", "uint8; alternate resultbranch", "value", FRESH+"0x140b69f50.json"),
        field("flag21", "0x21", "uint8; transition resultbranch", "value", FRESH+"0x140b69f50.json"),
        field("initial_duration", "0x28", "float64 copiedEngineNote.duration18", "value", FRESH+"0x140b6a5a0.json"),
        field("seating_start", "0x30", "int32 fromJobParameters20", "value", FRESH+"0x140b6a5a0.json"),
        field("duration_adjustments", "0x38", "MSVC vector<float64>;24B header", "owned_vector", FRESH+"0x140b6af00.json"),
        field("pitch_adjustments", "0x50", "MSVC vector<float64>;24B header", "owned_vector", FRESH+"0x140b6af00.json"),
    ], [rel("NativeSharedPtr", "ctorretains initialengineNote control andstores16Bpairinownedvector", FRESH+"0x140b6a5a0.json"),
        rel("ComputedEngineNote", "shared rawengineNote pointees, not editableSDK Note", FRESH+"0x140b6a5a0.json"),
        rel("ComputedNoteVariant", "B6A3F0copiesadjustments tovariant98/A0orsecondaryA8; B69F50copiesNativeSharedPtrresultpairsfromengineNote/enginephoneme", FRESH+"0x140b69f50.json")],
        life("B6A5A0constructs104BwithoneNativeSharedPtrengineNote,indices/flags,duration,seating; twoemptydoublevectors", "72AA40calls701120ontwodoublevectorsand722880onsharedpairvector;722880delegates723D70elementreleaseandfrees16Bpairbuffer", "Owningbatch replacement/destruction", [FRESH+"0x140b6a5a0.json", FRESH+"0x140722880.json", FRESH+"0x14072aa40.json"]),
        [FRESH+"0x140b6a5a0.json", FRESH+"0x140b6a3f0.json", FRESH+"0x140b69f50.json", FRESH+"0x140722880.json", FRESH+"0x14072aa40.json"], ["723D70 sharedpair element release body; flag20/21 domain names beyond verified destination branches."]),
    model("ComputedEngineNote", "native_engine_note_consumed_prefix", "Atleast216B accessed; native factory interface slots4/6; shared control1415965A0 ownsrawpointer16", [
        field("duration", "0x18", "float64 seconds", "value", FRESH+"0x140b6d030.json"),
        field("pitch", "0x20", "float32 semitones", "value", FRESH+"0x140b6af00.json"),
        field("kind", "0x24", "int32; transition handlingtests1", "value", FRESH+"0x140b6af00.json"),
        field("text", "0x38", "NativeStdString", "embedded_owned_string", FRESH+"0x140751050.json"),
        field("pitch_frames", "0x90", "MSVC vector<float32>;24B header", "owned_vector", FRESH+"0x140751050.json"),
        field("result", "0xA8", "NativeSharedPtr<opaque engine note result>", "shared_control_owned", FRESH+"0x140b69f50.json"),
        field("phonemes", "0xB8", "MSVC vector<ComputedEnginePhoneme*>;24B header", "owned_vector_and_pointees", FRESH+"0x140751050.json"),
        field("left_dispersion", "0xD0", "float32 max(cache18or1C,0.01)", "value", FRESH+"0x140b6af00.json"),
        field("vibrato_dispersion", "0xD4", "float32 max(cache20,0.01)", "value", FRESH+"0x140b6af00.json"),
    ], [rel("NativeStdString", "32BbyteString38 destroyed7012E0", FRESH+"0x140751050.json"),
        rel("NativeSharedControlBlock", "24Bconcretecontrol1415965A0slot0=750E60dereferencesownedrawnote16then751050; slot1=70F180 freescontrol", FRESH+"0x140750e60.json"),
        rel("ComputedEnginePhoneme", "exclusive rawphonemepointersinvectorB8; eachdisposed750560", FRESH+"0x140751050.json")],
        life("Engineinterface slots4/6returnownedrawEngineNote;B6D030wraps in24B controlwithcounts8/C=1,payload16", "750E60strong-dispose->751050:750560destroysownedphones,B8vectorfree,releaseA8sharedresult,7035C0freefloatvector90,7012E0destroyStdString38,free rawnote", "LastNativeSharedPtr strong owner", [FRESH+"0x140b6d030.json", FRESH+"0x140750e60.json", FRESH+"0x140751050.json"]),
        [FRESH+"0x140b6d030.json", FRESH+"0x140b6af00.json", FRESH+"0x140b69f50.json", FRESH+"0x140750e60.json", FRESH+"0x140751050.json"], ["Nativeenginefactory concreteallocation size/unconsumed fields; opaque resultA8pointee prefix;750560phonemepointeedisposal. This model deliberately bounds engine data consumed by cache transfers, not generic DSP internals."]),
    model("ComputedEnginePhoneme", "native_engine_phoneme_consumed_prefix", "Atleast112Baccessspan viaB69F50; independentlyownedrawpointerinEngineNoteB8", [
        field("duration", "0x48", "float64 copiedtocomputedphoneme10", "value", FRESH+"0x140b69f50.json"),
        field("activity", "0x50", "float64 copiedtocomputedphoneme18", "value", FRESH+"0x140b69f50.json"),
        field("position", "0x58", "float64 copiedtocomputedphoneme20", "value", FRESH+"0x140b69f50.json"),
        field("result", "0x60", "NativeSharedPtr<opaque engine phoneme result>", "shared_control_owned", FRESH+"0x140b69f50.json"),
    ], [rel("ComputedPhoneme", "B69F50transfersnumericprojectionandretainsresult60intoComputedPhoneme28", FRESH+"0x140b69f50.json")],
        life("Nativeenginephonemefactory not yettraced", "750560 helperpending; EngineNote751050walkseachownedpointer", "OwningEngineNote destruction; copiedsharedresultsurvivesaslongascacheowner", [FRESH+"0x140751050.json", FRESH+"0x140b69f50.json"]),
        [FRESH+"0x140751050.json", FRESH+"0x140b69f50.json"], ["750560destructor; rawenginephonemeproducer/allocation size; unconsumed prefix00..47 and opaque sharedresult60pointee prefix."]),
])
_phoneme["fields"] = [dict(f, name="duration", type="float64 seconds; fromEnginePhoneme48; NaNuncomputed", evidence=[FRESH+"0x140b69f50.json"]) if f["name"] == "storage10" else f for f in _phoneme["fields"]]
_phoneme["relationships"].append(rel("ComputedEnginePhoneme", "origin ofthreecomputedvaluesandretainedresultpair", FRESH+"0x140b69f50.json"))
_phoneme["unresolved"] = ["Concrete sharedresult28pointee type; numeric/String/NativeSharedPtr ownership and originalpopulation aretraced."]
_variant["fields"] = [dict(f, name="duration_adjustment", type="float64 seconds; B6A3F0 fromEngineRecord38lanevalue", ownership="value", evidence=[FRESH+"0x140b6a3f0.json"]) if f["name"] == "storage98" else dict(f, name="secondary_duration_adjustment", type="float64 seconds", ownership="value", evidence=[FRESH+"0x140b6a3f0.json"]) if f["name"] == "storageA8" else f for f in _variant["fields"]]
_variant["relationships"].append(rel("ComputedEngineNoteRecord", "B69F50copiesengineA8sharedresultandperphonemeresults; branch20/21selectsvariant48/58/68/78/88destinations", FRESH+"0x140b69f50.json"))
_variant["evidence"].extend([FRESH+"0x140b6a3f0.json", FRESH+"0x140b69f50.json"])

_current = {m["id"]: m for m in MODELS}
_engine_phone = _current["ComputedEnginePhoneme"]
_engine_phone["fields"].extend([
    field("symbol", "0x00", "NativeStdString", "embedded_owned_string", FRESH+"0x140750560.json"),
    field("language", "0x20", "NativeStdString", "embedded_owned_string", FRESH+"0x140750560.json"),
])
_engine_phone["relationships"].append(rel("NativeStdString", "owns two32BbyteStrings0/20", FRESH+"0x140750560.json"))
_engine_phone["lifetime"]["release"] = "750560takespointercell; ifpointeenonNULL,releasesresult60control68throughstrong8/weakCslots0/1,destroysNativeStdString20then0through7012E0,thenfreesrawphoneme"
_engine_phone["evidence"].append(FRESH+"0x140750560.json")
_engine_phone["lifetime"]["evidence"].append(FRESH+"0x140750560.json")
_engine_phone["unresolved"] = ["Nativeenginefactory totalallocationwidth and unconsumedword40; opaque result60pointee concrete schema. Consumedprefix andownedString/control disposalareclosed."]
_engine_note = _current["ComputedEngineNote"]
_engine_note["fields"].extend([
    field("pitch_edge_count", "0x00", "int32 transferredtoComputedNoteVariant28", "value", FRESH+"0x140b6edb0.json"),
    field("rap_intonation", "0x58", "float32 transferredtoComputedNoteCache84", "value", FRESH+"0x140b6edb0.json"),
    field("rap_tone", "0x5C", "float32 transferredtoComputedNoteCache80", "value", FRESH+"0x140b6edb0.json"),
])
_engine_note["evidence"].append(FRESH+"0x140b6edb0.json")
_engine_note["unresolved"] = ["Nativeenginefactory totalallocationwidth and unconsumedfields; opaque resultA8pointee concrete schema. Engine note String/floatvector/phonemepointer/sharedcontrol disposalareclosed."]
_current["ComputedEngineNoteRecord"]["evidence"].append(FRESH+"0x140723d70.json")
_current["ComputedEngineNoteRecord"]["lifetime"]["release"] += ";723D70explicitlywalks16Bpairsanddecrementsstrong8,disposespointeeat0,decrementsweakC,destroyscontrolat1; no rawenginepointer retainoutsideNativeSharedPtr"
_current["ComputedEngineNoteRecord"]["unresolved"] = ["Flag20/21domain names beyond verified destination branches."]
_job["lifetime"]["release"] += "; actualvirtualslot0=73F4C0calls73F500thenfrees304Ballocationwhenflags&1"
_job["evidence"].append(FRESH+"0x14073f4c0.json")
_job["unresolved"] = ["Concretebackendsharedpointee schemas; jobparameters8/28POD semantics; completecontrollerqueue implementation is outside consumedprefix."]
_params = _current["ComputedJobParameters"]
_params["fields"] = [f for f in _params["fields"] if f["name"] != "storage18"]
_params["fields"].extend([
    field("scalar18", "0x18", "32-bit storage from databaseprofile; initialized0x3F333333, numericmeaning pending", "value_semantics_unresolved", FRESH+"0x140aaba10.json"),
    field("stem_count", "0x1C", "int32 fromeffectiveAcoustic.choirNumStemsB0", "value", FRESH+"0x140aaba10.json"),
])
for _field in _params["fields"]:
    if _field["name"] == "records":
        _field.update(type="JUCE array<ComputedChoirProfileRow>;16B elements", evidence=[FRESH+"0x14071bb90.json"])
    elif _field["name"] == "values":
        _field.update(type="JUCE array<4-byte POD>; data28/capacity30/count34", evidence=[FRESH+"0x140aaba10.json", FRESH+"0x14070f110.json"])
    elif _field["name"] == "storage20":
        _field.update(name="seating_start", type="int32: max(0,min(fullSize-stemCount,centerIndex-(stemCount+1)/2)) in validcustomseatingbranch", evidence=[FRESH+"0x140aaba10.json"])
_params["lifetime"]["construct"] = "AABA10callsdatabasevirtualslot9withAcoustic.choirPartNameB8fornative56Bprofile; validcustomseatingdeepcopiesnested4BPODrowsvia71BB90,4BPODvaluesvia70F110,overridesstem_count1C/seating_start20;73F660movesownedarraysandswapsString0intojobC0,releasingolddestinationarrays"
_params["evidence"].extend([FRESH+"0x140aaba10.json", FRESH+"0x14073f660.json", FRESH+"0x14071bb90.json", FRESH+"0x14071d730.json"])
_params["lifetime"]["evidence"] = _params["evidence"][:]
_params["unresolved"] = ["DatabaseprofileString0/scalar18/4BPODarray semantics; 4Bstrideandnestedindependentownershipareproved."]
_params["relationships"].append(rel("ComputedChoirProfileRow", "owns16B rowarray8; eachrowownsindependent4BPODbuffer", FRESH+"0x14071bb90.json"))
MODELS.append(model("ComputedChoirProfileRow", "native_owned_profile_array", "16B nestedarray elementcopied71BB90anddestroyed71D730", [
    field("values", "0x00", "4-byte trivially copiedelement*", "owned_array", FRESH+"0x14071bb90.json"),
    field("capacity", "0x08", "int32", "value", FRESH+"0x14071bb90.json"),
    field("count", "0x0C", "int32", "value", FRESH+"0x14071bb90.json"),
], [], life("71BB90allocates16Browarrayandindependentlycopieseach4BPODbufferthrough70F110", "71D730clearsrowcountandA16150-freesrowbuffer;718CE0thenfreesouterrowarray", "Jobprofiledestruction/replacement", [FRESH+"0x14071bb90.json", FRESH+"0x14071d730.json"]),
    [FRESH+"0x14071bb90.json", FRESH+"0x14071d730.json"], ["4BPODsignedness/numerictype/semanticdimensions unproved; not inferredfrommemcpystride."]
))
_store = _current["ComputedPersistentCacheStore"]
_store["lifetime"]["release"] = "73ED10(ownerRCX,storeRDX) checksnonNULLstore;nonemptyidentity20triggerscacheflush/reconciliationandDBcheckpoint; closesDB10viaD99730/73DBB0,DeleteCriticalSection28,releasesStrings20/18,73DC30disposesDBowner10,andfrees88Bstore. B316A0replacementinlines equivalentcleanup."
_store["evidence"].append(FRESH+"0x14073ed10.json")
_store["lifetime"]["evidence"].append(FRESH+"0x14073ed10.json")
_store["unresolved"] = ["NativeDBresource10 concreteownerprefix andclose/resethelpers73DBB0/73DC30/D99730; lazyresourceconstructorB2B0A0; trailingbytes50..57meaningunproved."]
_table["unresolved"] = ["Final embeddedtable owner destructor beyond provedprojectreset; nativepersistentDBresource10prefix remainsseparate."]
_variant["projection"]["pitch_population"] = "B6EDB0 requires normalengine-rowflags20/21both0 andmatchingvariantcount;7505E0copiesEngineNote90floatvectorintoVariant30; EngineNoteDWORD0->Variant.edgeCount28; EngineNoterap58/5C->NoteCache84/80; a4truewritesNoteCache.pitchStateAC1."
_variant["projection"]["evidence"].append(FRESH+"0x140b6edb0.json")
_variant["evidence"].append(FRESH+"0x140b6edb0.json")

# Publication transfers the changed-index buffer; it does not borrow the packet.
MODELS.append(model("ComputedCachePublicationOperation", "native_model_change_event", "56B allocation B338F0; vtable141595630; common ModelChangeEvent24B prefix", [
    field("track_index", "0x18", "int32", "value", FRESH+"0x140b338f0.json"),
    field("reference_index", "0x1C", "int32", "value", FRESH+"0x140b338f0.json"),
    field("note_index", "0x20", "int32; initialized -1 then copied from packet8", "value", FRESH+"0x140b338f0.json"),
    field("changed_indices", "0x28", "JUCE array<int32>; pointer28/capacity30/count34", "owned_array_moved_from_packet68", FRESH+"0x140b338f0.json"),
], [rel("ModelChangeEvent", "embedded common24B polymorphic event prefix; optional attachment10 released by reference count8", FRESH+"0x14073f800.json"),
    rel("ComputedCacheResultPacket", "moves changed-index buffer from packet68 and clears source pointer/capacity/count", FRESH+"0x140b338f0.json"),
    rel("AsyncModelNotification", "D9B120 transfers event to asynchronous notification with flag1", FRESH+"0x140b338f0.json")],
    life("B338F0 allocates56B, zeroes fields, installs vtable, moves packet68 array and copies three indices", "73F800 clears count34, frees buffer28, releases optional attachment10 and frees56B when deleting flags&1", "Asynchronous notification consumption/destruction", [FRESH+"0x140b338f0.json", FRESH+"0x14073f800.json"], retain="Notification queue owns event after D9B120; no packet alias survives the move."),
    [FRESH+"0x140b338f0.json", FRESH+"0x14073f800.json"]))
_variant["evidence"].append(FRESH+"0x1407505e0.json")
_variant["projection"]["pitch_population"] += " 7505E0 proves4B element stride and independent allocation/copy, retaining destination capacity when sufficient."
_variant["fields"] = [dict(f, name="cumulative_timing_adjustment", type="float64 seconds; B6AF00 writes cumulative adjustment", ownership="value", evidence=[FRESH+"0x140b6af00.json"]) if f["name"] == "storage00" else f for f in _variant["fields"]]
MODELS.append(model("ComputedPersistentDatabase", "native_exclusive_database_resource", "At least416B consumed span; exclusive pointer in ComputedPersistentCacheStore10", [
    field("handle", "0x00", "opaque native database handle; cleared after close", "exclusive_native_handle", FRESH+"0x140d99730.json"),
    field("identity", "0x08", "JuceString", "owned_string", FRESH+"0x14073dc30.json"),
    field("lock", "0x28", "embedded native recursive lock; acquired through742700", "embedded_lock", FRESH+"0x140d99730.json"),
    field("buffer", "0x190", "owned array pointer; element type/stride unproved", "owned_array", FRESH+"0x14073dc30.json"),
    field("count", "0x19C", "int32; cleared before buffer disposal", "value", FRESH+"0x14073dc30.json"),
], [rel("JuceString", "identity8 released through standard String header reference count", FRESH+"0x14073dc30.json"),
    rel("ComputedPersistentCacheStore", "exclusive resource pointer10;73DBB0 reset and73DC30 final disposal", FRESH+"0x14073dbb0.json")],
    life("Lazy builder B2B0A0 and concrete allocation pending", "73DC30 closes handle throughD99730, clears count19C, frees buffer190, releases String8, and frees resource;73DBB0 first replaces owner pointer then performs equivalent old-resource disposal", "Store replacement/destruction", [FRESH+"0x14073dc30.json", FRESH+"0x14073dbb0.json", FRESH+"0x140d99730.json"], retain="Exclusive ownership; no resource reference count in observed disposal."),
    [FRESH+"0x14073dc30.json", FRESH+"0x14073dbb0.json", FRESH+"0x140d99730.json"], ["Concrete constructor/allocation width; buffer190 element type/stride and capacity; unconsumed database internals."]))
_store["relationships"].append(rel("ComputedPersistentDatabase", "exclusive owner10; reset73DBB0 and finaldispose73DC30", FRESH+"0x14073dc30.json"))
_store["unresolved"] = ["LazyresourceconstructorB2B0A0; trailingbytes50..57 semantic meaning; database constructor/buffer element shape documented separately."]
_models["ComputedNoteCache"]["unresolved"] = ["Concrete retained engine result payload types beyond shared-control ownership; cache states are proved values without inferred readiness cause."]
_variant["unresolved"] = ["Concrete pointee schemas for five retained engine result NativeSharedPtr pairs; numeric fields0/98/A0/A8 and original allocation/population/copy/disposal are traced."]
_models["ComputedPitchSampler"]["unresolved"] = ["Storage10 semantic role; getter only initializes it to zero."]
_current["ComputedLanguageSegment"]["unresolved"] = ["Option18 semantic role; language processor result layouts are separate ComputedProcessorNoteResult/ComputedProcessorSyllable models."]
_database = next(m for m in MODELS if m["id"] == "ComputedPersistentDatabase")
_database["native_identity"] = "Exact416B allocation in B2B0A0; exclusive pointer in ComputedPersistentCacheStore10"
_database["fields"].extend([
    field("configuration10", "0x10", "uint64 initialized0x8000000; passed in open configuration", "value", FRESH+"0x140b2b0a0.json"),
    field("configuration18", "0x18", "int32 initialized126", "value_semantics_unresolved", FRESH+"0x140b2b0a0.json"),
    field("configuration1C", "0x1C", "uint8 initialized1", "value_semantics_unresolved", FRESH+"0x140b2b0a0.json"),
    field("configuration1D", "0x1D", "uint8 initialized1", "value_semantics_unresolved", FRESH+"0x140b2b0a0.json"),
    field("flag20", "0x20", "uint8 initialized0", "value_semantics_unresolved", FRESH+"0x140b2b0a0.json"),
])
_database["lifetime"]["construct"] = "B2B0A0 under storecriticalsection allocates416B, initializes handle0NULL/String8empty/configuration10..20, constructs embeddedlock28 throughF36F50, transfers unique pointer into store10 through73DBB0, then opens throughD997E0; failure resets/disposesresource; successfulopen retains cachepath into store18."
_database["evidence"].append(FRESH+"0x140b2b0a0.json")
_database["lifetime"]["evidence"].append(FRESH+"0x140b2b0a0.json")
_database["unresolved"] = ["Embeddedlock28 constructor F36F50; buffer190 element type/stride/capacity; unconsumed database internals and configuration semantics."]
_store["unresolved"] = ["Trailingbytes50..57 semantic meaning; database embeddedlock/buffer element shape documented separately."]
_database["fields"] = [dict(f, type="376B embedded recursive synchronization state; F36F50 initializes two168B wait objects and owner/recursion/buffer tail", evidence=[FRESH+"0x140f36f50.json"]) if f["name"] == "lock" else dict(f, name="lock_waiters", type="JUCE array header in embeddedlock tail; data190/capacity198/count19C; element stride pending", evidence=[FRESH+"0x140f36f50.json"]) if f["name"] == "buffer" else f for f in _database["fields"]]
_database["fields"].extend([
    field("lock_recursion_count", "0x180", "int32; embeddedlock relative344", "synchronization_value", FRESH+"0x140d99730.json"),
    field("lock_owner", "0x188", "8-byte owner token; cleared on final unlock", "synchronization_value", FRESH+"0x140d99730.json"),
    field("lock_waiter_capacity", "0x198", "int32", "value", FRESH+"0x140f36f50.json"),
])
_database["lifetime"]["construct"] += " F36F50 initializes full376B synchronization state at28 and reserves32 waiter slots through712150. D997E0 retains identity8, copies16-byte configuration10 and sets flag20=1."
_database["evidence"].extend([FRESH+"0x140f36f50.json", FRESH+"0x140d997e0.json"])
_database["lifetime"]["evidence"].extend([FRESH+"0x140f36f50.json", FRESH+"0x140d997e0.json"])
_database["unresolved"] = ["Embeddedlock waiter-array190 element stride through712150; unconsumed synchronization internals and database configuration semantics."]
_table["lifetime"]["release"] = "B31CB0 destroys owned store18 through73ED10(table,store), recursively destroys all24B rows through73EE70, clears countC and frees rowpointer allocation0. B316A0 projectreset also performs the same recursive graph before replacement."
_table["lifetime"]["evidence"].append(FRESH+"0x140b31cb0.json")
_table["evidence"].append(FRESH+"0x140b31cb0.json")
_table["unresolved"] = []
_database["fields"] = [dict(f, type="JUCE array<16B lock waiter records>; data190/capacity198/count19C; buffer initialized capacity32 and emptycount", evidence=[FRESH+"0x140f36f50.json", FRESH+"0x140712150.json"]) if f["name"] == "lock_waiters" else f for f in _database["fields"]]
_database["relationships"].append(rel("ComputedDatabaseLockWaiter", "exclusive16B POD-stride buffer in embedded synchronization state; no element destructor in resource disposal", FRESH+"0x140712150.json"))
_database["evidence"].append(FRESH+"0x140712150.json")
_database["unresolved"] = ["Unconsumed synchronization internals and16B waiter field semantics; database configuration semantic names. Exact allocation and all owned buffers/String/handle disposal are closed."]
MODELS.append(model("ComputedDatabaseLockWaiter", "native_synchronization_array_element", "16B allocation stride through712150; buffer belongs to database embeddedlock, not cached note data", [
    field("storage", "0x00", "16B inline record; internal field meanings unconsumed by computed paths", "inline_storage_semantics_unresolved", FRESH+"0x140712150.json"),
], [], life("F36F50 initializes empty16B-stride array with capacity32 through712150", "Resource73DC30/73DBB0 clears count and frees complete buffer without per-element destruction", "Synchronization owner destruction", [FRESH+"0x140712150.json", FRESH+"0x14073dc30.json"], retain="No independent ownership or retain operation in consumed paths."),
    [FRESH+"0x140712150.json", FRESH+"0x140f36f50.json", FRESH+"0x14073dc30.json"], ["Internal waiter field meanings; no pointer ownership inferred from16B stride."]))

# This is the same168B event layout already modeled for native Thread owners.
MODELS.append(model("ComputedDatabaseRecursiveLock", "native_embedded_recursive_lock", "376B state constructedF36F50 atdatabase28; twoNativeWaitableEvent values", [
    field("spin", "0x00", "atomicint32 compareexchange0/1", "synchronization_value", FRESH+"0x140d99730.json"),
    field("event", "0x08", "NativeWaitableEvent;168B", "embedded_value", FRESH+"0x140f36f50.json"),
    field("secondary_event", "0xB0", "NativeWaitableEvent;168B", "embedded_value", FRESH+"0x140f36f50.json"),
    field("recursion_count", "0x158", "int32", "synchronization_value", FRESH+"0x140d99730.json"),
    field("owner", "0x160", "8B owner token;clearedonfinalunlock", "synchronization_value", FRESH+"0x140d99730.json"),
    field("waiters", "0x168", "JUCEarray<ComputedDatabaseLockWaiter>;16Bheader;initialcapacity32,count0", "owned_array", FRESH+"0x140712150.json"),
], [rel("NativeWaitableEvent", "events8/B0 matchmanual_reset0,mutex8,condition58,triggeredA0 andsameF3AE70 signalconsumer", FRESH+"0x140f36f50.json"),
    rel("ComputedDatabaseLockWaiter", "owns16Bstridebuffer; noelementreleaseinfinalownerdestructor", FRESH+"0x140712150.json")],
    life("F36F50 initializescomplete376Bstateandreserves32waiterentries", "Database73DC30/73DBB0 clearsrelativecount174 andfreesrelativebuffer168 beforedatabasefree; eventsinline", "Owningdatabase lifetime", [FRESH+"0x140f36f50.json",FRESH+"0x14073dc30.json"],retain="Embeddedlockvalue; noindependentretain"),
    [FRESH+"0x140f36f50.json",FRESH+"0x140712150.json",FRESH+"0x140d99730.json",FRESH+"0x14073dc30.json"], ["Waiterfieldsemantics; genericwait/reset/STLprimitiveinternalscentralizedinNativeWaitableEvent."]))
_database["fields"] = [dict(f,type="ComputedDatabaseRecursiveLock;376B",ownership="embedded_owned_lock") if f["name"] == "lock" else f for f in _database["fields"] if f["name"] not in ("lock_waiters","count","lock_recursion_count","lock_owner","lock_waiter_capacity")]
_database["relationships"] = [r for r in _database["relationships"] if r["target"] != "ComputedDatabaseLockWaiter"]
_database["relationships"].append(rel("ComputedDatabaseRecursiveLock", "embedded376Bstateat28; ownsallremainingdatabasefields28..19F", FRESH+"0x140f36f50.json"))
_database["unresolved"] = ["Databaseconfigurationsemanticnames; lock/waitersemanticsdocumentedinsharedmodels. Exact416BallocationandString/handle/lock-bufferownershipareclosed."]
_store["unresolved"] = ["Trailingbytes50..57semanticmeaning; databaseconfiguration andlockwaitersemanticnames documentedseparately. Store/database allocationanddisposalgraphisclosed."]

_params = next(m for m in MODELS if m["id"] == "ComputedJobParameters")
for _f in _params["fields"]:
    if _f["name"] == "string":
        _f.update(name="part_name",type="JuceString;resolvedchoirpartname,firstavailableprofilewhenrequestednameabsent",evidence=[FRESH+"0x140aabcf0.json"])
    elif _f["name"] == "records":
        _f.update(type="JUCEarray<ComputedChoirProfileRow>;16Browheaderscontainingint32stemindices",evidence=[FRESH+"0x140aabcf0.json"])
    elif _f["name"] == "scalar18":
        _f.update(name="spacing",type="float32;AABA10 supplieseffectiveacousticCC;AABCF0movss provesfloatingstorage",ownership="value",evidence=[FRESH+"0x140aabcf0.json",FRESH+"0x140aaba10.json"])
    elif _f["name"] == "stem_count":
        _f.update(name="stem_count_override",type="int32;AABCF0 initializes0;validcustomseatingAABA10 setsacousticB0,otherwise0",evidence=[FRESH+"0x140aabcf0.json",FRESH+"0x140aaba10.json"])
    elif _f["name"] == "values":
        _f.update(name="selected_values",type="JUCEarray<4Bselectionvalues>;seededselectionfromcapabilityrowchoicepool,DWORDbitpreservingcopies",evidence=[FRESH+"0x140aabcf0.json"])
    elif _f["name"] == "seating_start":
        _f.update(type="int32;default0;validcustomseatingmax(0,min(fullSize-stemCount,centerIndex-(stemCount+1)/2))",ownership="value",evidence=[FRESH+"0x140aaba10.json",FRESH+"0x140aabcf0.json"])
_params["relationships"].extend([rel("VoiceDatabaseCapabilityRow","AABCF0 obtainsowned24Bpartprofilesviaslot7,looks upStringnameand4Bchoicepool;destroystemporaryrowgraph71D7A0",FRESH+"0x140aabcf0.json"),
    rel("ComputedChoirSeatIndex","AB0260 returns8Brow/columnlocationsusedtoassignint32stemindicesintonestedrows",FRESH+"0x140aabcf0.json")])
_params["lifetime"]["construct"] = "AABA10 invokescapabilityslot9=AA77E0 withownedpartNameB8,int32count(C4forfullcustomseatingelseB0),uint32seedC0,float32spacingCC. AA77E0 capabilitymode<2forcesconstantname/count1/seed0/spacing0;elseforwardsinputs.AABCF0 initializes56B,retainsresolvedpartname,buildsindependent16Bseatingrowheaderswithint32stemindices,andselects4Bpoolvaluesusingseed(withreplacementonlywhencount>poolsize;count1usesseed%poolsize). AABA10 custombranch deepcopiesrows/valuesandsetsstem_count_override/seating_start;73F660movesowned56BgraphintojobC0."
_params["lifetime"]["retain"] = "No independentparameterrefcount;Stringheaderretainanddeepnestedarraycopies;jobownsallcontainersaftertransfer."
_params["evidence"].extend([FRESH+"0x140aa77e0.json",FRESH+"0x140aabcf0.json"])
_params["unresolved"] = ["Numericinterpretation/signednessofselected4Bchoicepoolvalues; exactprofile-tablecopygetterAA79E0 notedseparately.56Bfields,nested16B/4Bstrides,construction,movesanddestructionaretraced."]
_choir_row = next(m for m in MODELS if m["id"] == "ComputedChoirProfileRow")
_choir_row["fields"] = [dict(f,type="int32stemindex*;AABCF0 assignsloopindex0..count-1",evidence=[FRESH+"0x140aabcf0.json"]) if f["name"] == "values" else f for f in _choir_row["fields"]]
_choir_row["evidence"].append(FRESH+"0x140aabcf0.json")
_choir_row["unresolved"] = []
MODELS.append(model("ComputedChoirSeatIndex","native_seating_coordinate_value","8BtemporaryelementfromAB0260,consumedbyAABCF0",[
    field("row","0x00","int32;indexes16Browheaderarray","value",FRESH+"0x140aabcf0.json"),
    field("column","0x04","int32;negativecolumnskipped;nonnegativeindexes4Bstemindexbuffer","value",FRESH+"0x140aabcf0.json"),
],[],life("AB0260 returnsJUCEarray<8Bcoordinate>;AABCF0 readsLOWDWORDrow/HIGHDWORDcolumn", "AABCF0 clearscountandfreescoordinatebuffer;noelementdestructors", "Temporaryprofileconstructionlifetime",[FRESH+"0x140aabcf0.json"],retain="PODvaluecopyonly"),
    [FRESH+"0x140aabcf0.json"],[]))
_params["evidence"].append(FRESH+"0x140aa79e0.json")
_params["unresolved"] = ["Numericinterpretation/signednessofselected4Bchoicepoolvalues.56Bfields,nested16B/4Bstrides,sourceprofiletablecopy,construction,movesanddestructionaretraced."]
_curve = next(m for m in MODELS if m["id"] == "ComputedLinearInterpolator")
_curve["lifetime"]["construct"] += " 76AD80 grows16BPODvector to max(size+1,capacity+capacity/2), subjectto maxcount0xFFFFFFFFFFFFFFF; allocatesvia702130, writesinsertedelementbeforecopyingprefix/suffix, freesoldbufferandinstallsbegin/end/capacity. Largeallocations>=4096bytes usealignedbackpointer[-8] with<=31bytevalidation. Returnsinsertedpointer."
_curve["evidence"].append(FRESH+"0x14076ad80.json")
_curve["lifetime"]["evidence"].append(FRESH+"0x14076ad80.json")
_curve["unresolved"] = ["Unconsumedpadding1C..1F/knotC..F;duplicatecoordinatespreserved. Ownedbuffer,growth,insertionanddestructionareproved."]

# Separate unknown product meanings from actual missing consumed layout or
# ownership. Opaque engine result pointees retain their explicit scope boundary.
_computed_models = {m["id"]: m for m in MODELS}
_ref_cache = _computed_models["ComputedReferenceCache"]
_ref_cache["unresolved"] = ["Generation48/50 exact update policy."]
_ref_cache["relationships"].append(rel(
    "VoiceDatabaseCapability", "B31EC0 resolves shared capability through70AFD0, reads slots2/3/6/10 for defaults/languages/count policy, then releases returned control; this is distinct from seven-String descriptor and proves no availability predicate",
    FRESH+"0x140b31ec0.json"))
_job = _computed_models["ComputedCacheWorkItem"]
_job["fields"].append(field("listeners", "0x20", "NativeListenerListState;40B locked variant, mode atjob+40", "embedded_owner", FRESH+"0x140b37460.json"))
_job["relationships"].append(rel(
    "NativeListenerListState", "B37460 initializes fourpointerwords20..38 andmodeDWORD40;73F500 disposes job+20 through locked-list destructor8083A0; shared model owns concrete array/iteration/control contracts",
    FRESH+"0x1408083a0.json"))
_job["lifetime"]["release"] = _job["lifetime"]["release"].replace(
    "thread state8083A0 at20", "locked listener state8083A0 at20")
_job["evidence"].extend([FRESH+"0x140b37460.json", FRESH+"0x1408083a0.json"])
_job["unresolved"] = ["Concrete backend shared pointee schemas are opaque beyond retained controls; complete controller queue implementation is outside the consumed job prefix."]
_job["semantic_unknowns"] = ["Selected4B choice-pool value interpretation remains unknown; job parameters+8 seating rows and+28 selected values now have traced widths and ownership."]
_store = _computed_models["ComputedPersistentCacheStore"]
for _field in _store["fields"]:
    if _field["name"] == "database":
        _field["type"] = "ComputedPersistentDatabase* orNULL; exclusive owner"
    elif _field["name"] == "lock":
        _field["type"] = "WindowsCriticalSection;40B at28"
_store["relationships"].append(rel(
    "WindowsCriticalSection", "B316A0 initializes embedded OSlock28;73ED10 deletes it before store disposal; no lock field writes or duplicate platform layout",
    FRESH+"0x14073ed10.json"))
_computed_models["ComputedTrackCacheRow"]["lifetime"]["release"] = _computed_models["ComputedTrackCacheRow"]["lifetime"]["release"].replace(
    " Row wrapper disposal owner pending.", "")

_semantic_remaining = {
    "ComputedReferenceCache", "ComputedPitchSampler", "ComputedPitchLane",
    "ComputedLanguageSegment", "ComputedProcessorNoteResult",
    "ComputedProcessorSyllable", "ComputedJobParameters",
    "ComputedEngineNoteRecord", "ComputedPersistentDatabase",
}
_scope_remaining = {
    "ComputedNoteCache", "ComputedNoteVariant", "ComputedPhoneme",
    "ComputedLinearInterpolator", "ComputedSampleKnot", "ComputedCacheWorkItem",
    "ComputedPersistentCacheStore", "ComputedEngineNote", "ComputedEnginePhoneme",
    "ComputedDatabaseLockWaiter", "ComputedDatabaseRecursiveLock",
}
for _model in MODELS:
    _category = ("semantic_unknowns" if _model["id"] in _semantic_remaining
                 else "limitations" if _model["id"] in _scope_remaining else None)
    if _category and _model.get("unresolved"):
        _model.setdefault(_category, []).extend(_model["unresolved"])
        _model["unresolved"] = []
        _model["remaining_classification_evidence"] = list(_model["evidence"])
    for _field in _model["fields"]:
        if _field["ownership"] == "value_semantics_unresolved":
            _field["ownership"] = "value"
        elif _model["id"] == "ComputedDatabaseLockWaiter" and _field["name"] == "storage":
            _field["ownership"] = "inline_opaque_value"
_computed_models["ComputedDatabaseRecursiveLock"]["limitations"].append(
    "Wait/reset and its STL contracts are centralized in NativeWaitableEvent; this model references that owner instead of duplicating internals.")
_lane = _computed_models["ComputedPitchLane"]
_lane.setdefault("limitations", []).extend(_lane.pop("semantic_unknowns", []))
_computed_models["ComputedNoteCache"].setdefault("semantic_unknowns", []).append(
    "Cache-state numeric values are proved; their domain readiness causes are not inferred.")
_job["lifetime"]["retain"] = "The three getters do not retain a job; its listener/shared-payload owners and copied snapshot have independent proved cleanup. Complete controller queue ownership policy is outside this selected prefix."
_job["unresolved"] = [
    "Queued304B job ownership is not closed by the deleting destructor alone: B34290/B34C80 submit B37460 jobs toF3B3E0(controller+60), but queue acceptance/rejection, completion/cancellation removal and the owner that invokes73F4C0 still require direct consumer evidence. Job base+10 and lifecycle bytes19/1A may be consumed by this owner."]
_computed_models["ComputedPitchSampler"]["relationships"].append(dict(
    target="ComputedCacheTable", relation="borrowed lookup input at sampler0; BC7670 obtains existing88B reference cache throughB33570 before building lanes; getter does not construct or own background jobs",
    evidence=[FRESH+"0x140bc7670.json", FRESH+"0x140b33570.json"],
    dependency_kind="borrowed_lookup", selected_call_reachable=True))
_ref_cache["relationships"].append(dict(
    target="ComputedCacheTable", relation="B33570 returns a borrowed reference-cache pointer owned by the table/track-row graph; selected getters read this existing host cache",
    evidence=[FRESH+"0x140b33570.json", FRESH+"0x140b31cb0.json"],
    dependency_kind="borrowed_lookup_and_lifetime_owner", selected_call_reachable=True))
_ref_cache["relationships"].append(dict(
    target="ComputedCacheResultPacket", relation="cache production support: B338F0 can transfer independently owned note data from a worker result packet into persistent reference cache. This explains origin and ownership of getter-visible data; no direct getter-to-job scheduling call is asserted",
    evidence=[FRESH+"0x140b338f0.json", FRESH+"0x140b33ce0.json"],
    dependency_kind="producer_dependency", selected_call_reachable=False))
_job["scope_boundary"] = "Background cache-production support, not a function invoked by the three selected getters. Their direct bodies callB33570 lookup and read ready cache records; asynchronous event registration/scheduling is separate evidence and does not follow from model graph reachability."

MODELS.append(model("NativeThreadPoolJob", "native_job_prefix",
    "72B constructor prefix selected inB37460; no standalone72B allocation asserted", [
        field("vptr", "0x00", "job interface; slot0 deleting destructor,slot1 run", "static", FRESH+"0x140f07b40.json"),
        field("name", "0x08", "JUCE String", "owned_string_ref", FRESH+"0x140b37460.json"),
        field("pool", "0x10", "NativeThreadPool* orNULL", "borrowed_membership_backpointer", FRESH+"0x140f3b3e0.json"),
        field("cancelled", "0x18", "uint8 atomic flag", "value", FRESH+"0x140f07b40.json"),
        field("running", "0x19", "uint8 atomic flag", "value", FRESH+"0x140f07b40.json"),
        field("delete_on_removal", "0x1A", "uint8; F3B3E0 sets1", "value", FRESH+"0x140f3b060.json"),
        field("listeners", "0x20", "NativeListenerListState;40B locked variant", "embedded_owner", FRESH+"0x1408083a0.json"),
    ], [rel("NativeThreadPool", "membership pointer is borrowed; selected submission enables conditional pool deletion", FRESH+"0x140f3b3e0.json"),
        rel("NativeListenerListState", "cancel dispatch/cleanup use existing locked-list contract", FRESH+"0x1408083a0.json")],
    life("B37460 initializes name,poolNULL,threeflags0 and40B listener state", "73F500 derived destructor disposes listener state through8083A0 then releases name; pool invokes dynamic slot0(flags1) after removal", "Pool completion/cancellation; no job refcount", [FRESH+"0x140b37460.json",FRESH+"0x14073f500.json",FRESH+"0x1407486b0.json"], retain="Pool membership is not reference counting; ownership depends on delete_on_removal."),
    [FRESH+"0x140b37460.json",FRESH+"0x140f3b3e0.json",FRESH+"0x140f07b40.json",FRESH+"0x140f3b060.json"], []))
MODELS.append(model("NativeThreadPool", "native_background_job_owner",
    "248B selected storage extent: two16B arrays,40B OSlock at20hex,168B event at50hex; no standaloneallocation asserted", [
        field("jobs", "0x00", "JUCE array<NativeThreadPoolJob*>;data0/cap8/countC", "conditional_job_owners_and_owned_storage", FRESH+"0x140f3b3e0.json"),
        field("workers", "0x10", "JUCE array<NativeThreadPoolWorker*>;data10/cap18/count1C", "owned_children_and_storage", FRESH+"0x140f3b590.json"),
        field("lock", "0x20", "WindowsCriticalSection;40B", "embedded_os_resource", FRESH+"0x140f3b590.json"),
        field("completion_event", "0x50", "NativeWaitableEvent;168B", "embedded_resource", FRESH+"0x140f3b060.json"),
    ], [rel("NativeThreadPoolJob", "F3B3E0 accepts only job.poolNULL; sets pool/cancel0/running0/delete1, appends underlock; alreadyqueued input is left untouched", FRESH+"0x140f3b3e0.json"),
        rel("NativeThreadPoolWorker", "constructs/owns552B workers and wakes each NativeThread.default_event312 on submission", FRESH+"0x140f3b590.json"),
        rel("WindowsCriticalSection", "platform lock initialized/deleted by pool", FRESH+"0x140f3b4b0.json"),
        rel("NativeWaitableEvent", "wait/reset contracts delegated to shared model", FRESH+"0x140f3b060.json")],
    life("F3B590 initializes arrays/lock/event, creates max(1,options.worker_count) workers, starts them through shared NativeThread path", "F3B4B0 calls remove/cancelF3B060(timeout5000), requests thread exit and notifies listeners, stops each worker throughF3C130(timeout500), deletes OSlock,808080 releases worker objects viaF3C2B0/free, then frees jobs storage. No stronger timeout-success guarantee inferred.", "Pool embedding owner teardown; job integers/pointers are not lifetime leases", [FRESH+"0x140f3b590.json",FRESH+"0x140f3b4b0.json",FRESH+"0x140808080.json"], retain="Jobs with delete_on_removal1 are exclusive conditional owners; workers and their pointer storage are owned."),
    [FRESH+"0x140f3b3e0.json",FRESH+"0x140f3b590.json",FRESH+"0x140f3b4b0.json",FRESH+"0x140f3b060.json",FRESH+"0x140f07b40.json",FRESH+"0x1407486b0.json",FRESH+"0x140808080.json"],
    ["Computed controller embedding construction/destruction connection remains to locate; existing queue consumer proves job removal/deletion but does not by itself prove the enclosing controller lifetime."]))
MODELS[-1]["completion_policy"] = "F07B40 selects nonrunning/noncancelled job, sets running19, stores borrowedworker.current_job536, calls virtualrun+8, clears currentjob, then clears running under poollock. Return1&&!cancel keeps/reorders membership; otherwise removes,sets cancelled,clears poolbackpointer,signalscompletionevent, and deletes selected auto-owned job through7486B0 afterunlock. F3B060 removes nonrunning jobs similarly; running jobs are cancelled/notified and polled until removed or timeout."
MODELS[-1]["limitations"] = ["Bytes48hex..4Fhex between OS40B lock extent and event are unaccessed reservation/padding; no field assigned. Pool runtime scheduling optimization and OS implementation are outside selected ownership proof."]
MODELS.append(model("NativeThreadPoolWorker", "native_pool_worker_thread",
    "552B allocation fromF3B590; primarytable1415C0B88", [
        field("thread", "0x00", "NativeThread;536B", "inherited_owner", FRESH+"0x140f3b590.json"),
        field("current_job", "0x218", "NativeThreadPoolJob* orNULL; interlocked publication", "borrowed", FRESH+"0x140f07b40.json"),
        field("pool", "0x220", "NativeThreadPool*", "borrowed", FRESH+"0x140f3b590.json"),
    ], [rel("NativeThread", "constructionF3C330,stopF3C130,disposalF3C2B0 reused without duplicating thread/event implementation", FRESH+"0x1407fd1b0.json"),
        rel("NativeThreadPool", "run7FD140 invokesF07B40(pool,self), waiting on shared default_event312 when no work", FRESH+"0x1407fd140.json")],
    life("F3B590 allocates552B, constructs threadbase, sets currentjobNULL/poolborrowed", "7FD1B0 callsF3C2B0 then frees whenflags1; pool808080 performs equivalent base disposal/free", "Pool teardown after stop policy; no independent worker refcount", [FRESH+"0x140f3b590.json",FRESH+"0x1407fd1b0.json",FRESH+"0x140808080.json"], retain="Pool owns worker allocation."),
    [FRESH+"0x140f3b590.json",FRESH+"0x1407fd140.json",FRESH+"0x1407fd1b0.json",FRESH+"0x140f07b40.json"], []))
MODELS.append(model("NativeThreadPoolOptions", "native_constructor_argument_prefix",
    "28B consumed prefix of pool constructor options; no totalallocation width asserted", [
        field("name", "0x00", "JUCE String", "borrowed_input_retained_by_worker_thread", FRESH+"0x140f3b590.json"),
        field("worker_count", "0x08", "int32; max(1,count)", "value", FRESH+"0x140f3b590.json"),
        field("thread_configuration", "0x10", "uint64 passed toF3C330", "borrowed_constructor_value", FRESH+"0x140f3b590.json"),
        field("priority", "0x18", "uint32 passed toF084A0", "value", FRESH+"0x140f3b590.json"),
    ], [rel("NativeThreadPool", "borrowed constructor configuration", FRESH+"0x140f3b590.json")],
    life("External caller prepares options; F3B590 consumes selected prefix synchronously", "No options release by pool; workers own copied String references", "Constructor return", [FRESH+"0x140f3b590.json"], retain="Borrowed argument; no whole-options retain."),
    [FRESH+"0x140f3b590.json"], []))
MODELS.append(model("ComputedCacheStatusMessage", "native_queued_notification_envelope",
    "24B allocation on B359F0 status3; vtable141595748", [
        field("base", "0x00", "RefCountedNativeObject", "inline_refcounted_prefix", [OLD+"prerequisite-run-static/run.json",FRESH+"0x140b33750.json"]),
        field("job", "0x10", "ComputedCacheWorkItem*", "borrowed_no_retain_or_release", FRESH+"0x140b33790.json"),
    ], [rel("NotificationMessageQueue", "F50920 posting uses existing generic message retain/delivery/rejection contract", OLD+"prerequisite-run-static/run.json"),
        rel("ComputedCacheWorkItem", "only borrowed pointer; wrapper destruction does not extend or dispose job lifetime", FRESH+"0x140b33750.json")],
    life("B359F0 allocates24B, refs0, installs141595748 and rawjob16, then postsF50920", "B33750 frees wrapper whenflags1; no cleanup/retain of job16", "Queue delivery/disposal; rawjob lifetime is not proved by wrapper ownership", [OLD+"prerequisite-run-static/run.json",FRESH+"0x140b33750.json",FRESH+"0x140b33790.json"], retain="Native queue owns its accepted message reference; envelope owns no job reference."),
    [OLD+"prerequisite-run-static/run.json",FRESH+"0x140b33750.json",FRESH+"0x140b33790.json"], []))
MODELS[-1]["limitations"] = ["B33790 builds inline callback target141595660 with rawjob+8 and passes it toAE7280(703B10singleton,...). UI callback implementation is excluded; no safe delayed job lifetime or additional ownership is inferred."]
_job["fields"] = [f for f in _job["fields"] if f["name"] not in ("name", "cancelled", "listeners")]
_job["fields"].append(field("job_base", "0x00", "NativeThreadPoolJob;72B", "inherited_owner", FRESH+"0x140b37460.json"))
_job["relationships"].extend([
    rel("NativeThreadPoolJob", "72B base owns name/listeners and exposes borrowedpool plus lifecycle flags; previously flattened selected fields factored here", FRESH+"0x140b37460.json"),
    rel("NativeThreadPool", "production support: submitF3B3E0 enables exclusive deletion;F07B40/removalF3B060→7486B0→73F4C0 closes conditional job disposal", FRESH+"0x140f07b40.json"),
    rel("ComputedCacheStatusMessage", "production support only: run status3 creates borrowed-job notification envelope", OLD+"prerequisite-run-static/run.json")])
_job["unresolved"] = ["Enclosing cache-controller construction/disposal of embedded pool and selected callback/result-queue fields remains to connect; pool job acceptance/removal/conditional deletion is now proved byF3B3E0/F07B40/F3B060/7486B0."]
MODELS.append(model("ComputedCacheResultQueue", "native_locked_packet_owner",
    "64B controller+1B0hex prefix, selected callback+180hex; reservedlock48B then16B pointerarray", [
        field("lock", "0x00", "WindowsCriticalSection;40B", "embedded_os_resource", FRESH+"0x140b38b00.json"),
        field("packets", "0x30", "ComputedCacheResultPacket**", "exclusive_children_and_owned_storage", FRESH+"0x140b33ce0.json"),
        field("capacity", "0x38", "int32", "value", FRESH+"0x140b33ce0.json"),
        field("count", "0x3C", "int32", "value", FRESH+"0x14073f920.json"),
    ], [rel("ComputedCacheResultPacket", "B33CE0 moves job58 pointer and clears source before lockedappend;73F920 recursively destroys pendingpackets thenfreesarray", FRESH+"0x14073f920.json"),
        rel("WindowsCriticalSection", "B38B00 initializes;73F920 deletes after owner cleanup", FRESH+"0x14073f920.json")],
    life("B38B00 initializes embeddedlock432 andemptyarray480/488", "73F920 destroys packets/array then deletes lock; B38990 invokes it atcontroller432", "Publication consumptionB338F0 orcontroller destruction", [FRESH+"0x140b38b00.json",FRESH+"0x140b38990.json",FRESH+"0x14073f920.json"], retain="Exclusive packet transfer; mutex protects storage operations, not external raw-pointer leases."),
    [FRESH+"0x140b33ce0.json",FRESH+"0x140b338f0.json",FRESH+"0x14073f920.json",FRESH+"0x140b38b00.json",FRESH+"0x140b38990.json"], []))
MODELS[-1]["limitations"] = ["Bytes28hex..2Fhex after OS40B lock are unaccessed reservation/padding; no field inferred."]
MODELS.append(model("ComputedCacheController", "native_cache_production_owner_prefix",
    "496B observed controller prefix through constructorB38B00; no standaloneallocation or enclosinghostcontext size asserted", [
        field("nested", "0x00", "NestedObject;48B", "inherited_owner", FRESH+"0x140b38b00.json"),
        field("job_callbacks", "0x30", "vptr1415955F8;slot1 startB33DE0/slot2 completedB33CE0", "inline_borrowed_callback_interface", FRESH+"0x140b38b00.json"),
        field("application_observer", "0x38", "vptr1415956D0", "borrowed_external_registration", FRESH+"0x140b38990.json"),
        field("registry_observer", "0x40", "vptr1415955C0", "borrowed_external_registration", FRESH+"0x140b38990.json"),
        field("publisher_vptr", "0x48", "vptr141595618; initializedbyB44D00", "static", FRESH+"0x140b38b00.json"),
        field("publisher_lifetime", "0x50", "NativeSharedPtr<NativeSharedBooleanControl>;truebyte payload", "shared_control_owned", FRESH+"0x140b44d00.json"),
        field("pool", "0x60", "NativeThreadPool;248B", "embedded_owner", FRESH+"0x140b38b00.json"),
        field("table", "0x158", "ComputedCacheTable;32B", "embedded_owner", FRESH+"0x140b38990.json"),
        field("gate", "0x178", "WindowsCriticalSection;40B", "embedded_os_resource", FRESH+"0x140b38b00.json"),
        field("project", "0x1A8", "Project* orNULL", "borrowed", FRESH+"0x140b34c80.json"),
        field("completed", "0x1B0", "ComputedCacheResultQueue;64B", "embedded_owner", FRESH+"0x140b38990.json"),
    ], [rel("NativeThreadPool", "B38B00 constructs at96 throughF3B590;B38990 removes jobs then disposes at96 throughF3B4B0", FRESH+"0x140b38990.json"),
        rel("ComputedCacheTable", "owns embedded344 table; destructor disposes persistentstore368 and rows344 through73ED10/73EE70", FRESH+"0x140b38990.json"),
        rel("ComputedCacheResultQueue", "owns embedded432 completionqueue; callbackB33CE0 receives adjustedcontroller+48 and usesrelative384", FRESH+"0x140b33ce0.json"),
        rel("NativeSharedBooleanControl", "B44D00 initializes true-lifetime owner atpublisher+8;73F3A0 releases it", FRESH+"0x14073f3a0.json"),
        rel("NestedObject", "initial48B ownershipcells zeroed and709990 disposed", FRESH+"0x140b38990.json")],
    life("B38B00 initializes nestedprefix, constructs248B pool96, installs secondarycallbacks, constructs24B lifetimeprefix72, zeroestable344 andProject424, initializes gate376 andcompletionqueue432; registers borrowedobserveraddresses56/64", "B38990 locks gate376, callsB35600, removes/cancels jobs(timeout5000), unregisters observeraddresses, unlocks, destroyscompletionqueue73F920, deletesgate, destroysstore/rows, releases publisher lifetime73F3A0, disposespoolF3B4B0, then nested709990", "Host controller lifetime; selectedgetters borrow existing table views without retainingcontroller", [FRESH+"0x140b38b00.json",FRESH+"0x140b38990.json",FRESH+"0x14073f920.json",FRESH+"0x14073f3a0.json"], retain="Host-owned containing object; no independent controller refcount inferred."),
    [FRESH+"0x140b38b00.json",FRESH+"0x140b38990.json",FRESH+"0x140b33ce0.json",FRESH+"0x140b338f0.json",FRESH+"0x140b34290.json",FRESH+"0x140b34c80.json"], [
        "B35600 direct teardown helper remains uninspected; its cancellation/project-detach accesses must not be claimed closed merely from the outer destructor.",
        "B44CA0 consumes publisher72 and a newly allocated24B event fromB33CE0; ownership through this publication bridge remains uninspected. Existing56B publication event downstream ofB338F0 is separately modeled.",
        "Enclosing host-context construction/disposal of this496B prefix has not been connected; selected getters only prove borrowed cache lookup, not controller allocation ownership."]))
MODELS[-1]["limitations"] = ["Unaccessed padding1A0hex..1A7hex and unrelated observer/UI implementations are not expanded. Callback secondaryobject offset48 is independently verified by originalPE COL141607CA0. Cache production support is not direct getter call reachability."]
_pool = next(m for m in MODELS if m["id"] == "NativeThreadPool")
_pool["unresolved"] = []
_pool["relationships"].extend([
    rel("NativeThreadPoolOptions", "borrowed constructor configuration, not an owned options allocation", FRESH+"0x140f3b590.json"),
    rel("ComputedCacheController", "selected controller owns embeddedpool96; constructor/destructorconnection B38B00/B38990 proved", FRESH+"0x140b38990.json")])
_pool["evidence"].extend([FRESH+"0x140b38b00.json",FRESH+"0x140b38990.json",FRESH+"0x140807fd0.json",FRESH+"0x140808120.json",FRESH+"0x140809890.json"])
_job["relationships"].append(dict(target="ComputedCacheController", relation="borrowed controller60; producer callback/lifetime support is separate fromgetterlookup", evidence=[FRESH+"0x140b37460.json",FRESH+"0x140b38b00.json"], dependency_kind="producer_dependency", selected_call_reachable=False))
_job["unresolved"] = ["Pool submission/completion/cancellation deletion is proved; remaining controller teardownB35600/publication bridgeB44CA0/enclosingcontextowner gaps are recorded onComputedCacheController, not hidden as generic queue limitations."]
_job["evidence"].extend([FRESH+"0x140f3b3e0.json",FRESH+"0x140f07b40.json",FRESH+"0x140f3b060.json",FRESH+"0x1407486b0.json",FRESH+"0x140b38b00.json",FRESH+"0x140b38990.json"])
_pool["completion_policy"] = "F07B40 selects nonrunning/noncancelled job, sets running19, publishes borrowedworker.current_job536, calls virtualrun+8, and unconditionally clears worker.current_job. Under poollock it first rechecks membership: if job is no longer present it only unlocks/cleans temporary arrays, without writing job flags/backpointer or deleting it. If still present it clears running19; return1&&!cancel keeps/reorders membership; otherwise removes,sets cancelled,clears poolbackpointer,signalscompletionevent and conditionally deletes through7486B0 afterunlock. F3B060 removes nonrunning jobs similarly; running jobs are cancelled/notified and polled until removal or timeout."
MODELS.append(model("NativeSharedAtomicInt32Control", "native_inline_shared_control",
    "24B control allocated B37460, vtable141202E38; payloadpointer=control+16", [
        field("base", "0x00", "NativeSharedControlBlock;16B", "inherited_control_owner", FRESH+"0x140b37460.json"),
        field("value", "0x10", "atomic uint32; initialized0, cancellation exchanges1", "inline_value", FRESH+"0x140b35600.json"),
    ], [rel("NativeSharedControlBlock", "strong/weak prefix reused; slot0 no-op7067D0,slot1 bridge70F180 delegates slot2 deleting7297D0", FRESH+"0x1407297d0.json")],
    life("B37460 allocates24B,strong/weak=1,valueDWORD16=0 andmoves sharedpair intojob280 through70E870", "73F500 releases strong/control pair; laststrong invokes no-op payload disposer, lastweak70F180→7297D0 frees24B whenflags1", "Last native strong/weak owner", [FRESH+"0x140b37460.json",FRESH+"0x140b35600.json",FRESH+"0x14073f500.json",FRESH+"0x14070f180.json",FRESH+"0x1407297d0.json"], retain="NativeSharedPtr owns control refs; this is a DWORD cancellation cell, distinct from byte boolean controls."),
    [FRESH+"0x140b37460.json",FRESH+"0x140b35600.json",FRESH+"0x14070f180.json",FRESH+"0x1407297d0.json"], []))
MODELS[-1]["limitations"] = ["Bytes20..23 are allocation padding; no meaning assigned. OriginalPE7067D0 bytesC20000 prove payload no-op return."]
for _field in _job["fields"]:
    if _field["offset"] == "0x118":
        _field.update(name="engine_cancellation", type="NativeSharedPtr<NativeSharedAtomicInt32Control.value>; payload is4B atomic cell", evidence=[FRESH+"0x140b37460.json",FRESH+"0x140b35600.json"])
_job["relationships"].append(rel("NativeSharedAtomicInt32Control", "B35600 obtains job280 payloadpointer and InterlockedExchangeDWORD1 before cancelling/notifying jobbase; only F8/108 backend schemas remain opaque", FRESH+"0x140b35600.json"))
_controller = next(m for m in MODELS if m["id"] == "ComputedCacheController")
_controller["relationships"].append(dict(target="Document", relation="borrowed enclosing host root: getter environment.document8+28E0 iscontroller.table344; A89620 constructs controller atDocument2788 andA87A10 disposes same prefix", evidence=[FRESH+"0x140bc7670.json",FRESH+"0x140bc7cb0.json",FRESH+"0x140bc8b80.json",FRESH+"0x140a89620.json",FRESH+"0x140a87a10.json"],dependency_kind="borrowed_root_and_embedding_owner",selected_call_reachable=False))
_controller["lookup_source"] = "BC7917/BC791A load Document=[*envcell+8],BC791E adds28E0 thenB33570. AttributesBC7EE3..7EF4 andPhonemesBC8D73..8D81 match. Document+A89D9D/A89DA4 constructs at2788 throughB38B00;A8801F/A88026 disposes throughB38990. No wholeDocument/UI lifetime expansion is inferred."
_controller["teardown_cancellation"] = "B35600 snapshots pooljobcount underlock, fetches each borrowedjob underlock, RTTI-casts toComputedCacheWorkItem andbreaks ifcast fails. For uncancelled matchingjobs it exchanges backend atomicDWORD at*job280 to1, sets bytecancel24 andnotifies locked listeners809890. It does not delete jobs; pool removal owns that policy."
_controller["evidence"].extend([FRESH+"0x140b35600.json",FRESH+"0x140a89620.json",FRESH+"0x140a87a10.json",FRESH+"0x140b44ca0.json",FRESH+"0x140b43f90.json"])
_controller["unresolved"] = ["B44CA0 publication bridge now traced throughB43F90: no dispatcher means immediate event virtual-delete; live dispatcher owns a new32B {event*,borrowedpublisher*,weakpair} envelope in its immediate deque64. Dispatcher queue drain/destructor B44270/743EA0 and timedqueue destructor744050 remain the finite consumed owner frontier; do not infer closure from envelope allocation alone."]
_controller["limitations"].append("Document is a borrowed host root for selected getters; its complete UI/process lifetime is an external boundary, while this embedded controller's actual constructor/destructor calls are proved.")
_job["unresolved"] = ["Pool/controller component lifetimes and cancellation are proved. Deferred event envelope/deque drain/disposal frontier B44270/743EA0/744050 is recorded onComputedCacheController; no getter-to-backgroundjob call reachability is implied."]
MODELS.append(model("NativePublisherEventEnvelope", "native_deferred_owned_event",
    "32B allocation B43F90; nonpolymorphic record", [
        field("event", "0x00", "ModelChangeEvent* orNULL", "exclusive_virtual_delete_owner", FRESH+"0x140b43f90.json"),
        field("publisher", "0x08", "24B lifetime-publisher prefix* orNULL", "borrowed_weak_gated_target", FRESH+"0x140b44270.json"),
        field("publisher_weak", "0x10", "NativeWeakPtr; points to publisher lifetime byte", "weak_control_owned", FRESH+"0x140b43f90.json"),
    ], [rel("ModelChangeEvent", "B33CE0 supplies24B emptyevent; envelope owns virtualdeletion afterdelivery/drop", FRESH+"0x140743fb0.json"),
        rel("NativeWeakPtr", "B43F90 incrementscontrol weakC;B44270 CAS-promotes strong only forcallback", FRESH+"0x140b44270.json")],
    life("B43F90 allocates32B, consumes event, borrows publisher andcopies weaklifetime pair", "743FB0 releases weakcontrolC, virtual-deletes event(flags1), frees32B. B44270 pop/drain inlines samecleanup even whenweakpromotionfails.", "Dispatcherdrain/drop; event/publisher pointers do not escape envelope lifetime", [FRESH+"0x140b43f90.json",FRESH+"0x140743fb0.json",FRESH+"0x140b44270.json"], retain="Exclusive event owner; weak publisher owner, not a strong publisher lease."),
    [FRESH+"0x140b43f90.json",FRESH+"0x140b44270.json",FRESH+"0x140743fb0.json"], []))
MODELS.append(model("NativePublisherDequeHeader", "native_parameterized_deque_owner",
    "40B MSVC-style header; immediate elements are8B envelope pointers, timed elements are16B sharedpairs", [
        field("proxy", "0x00", "NativeOfflineDequeProxy*; same16B {container*,iteratorhead*} shape", "owned_proxy_allocation", FRESH+"0x140727b10.json"),
        field("map", "0x08", "void** map of owned16B blocks", "owned_map_and_blocks", FRESH+"0x140743ea0.json"),
        field("map_capacity", "0x10", "uint64; power-of-two indexing", "value", FRESH+"0x140b43f90.json"),
        field("front_index", "0x18", "uint64", "value", FRESH+"0x140b44270.json"),
        field("count", "0x20", "uint64", "value", FRESH+"0x140744050.json"),
    ], [rel("NativeOfflineDequeProxy", "physical16B genericcontainer-proxy shape reused;727B10 writes containerbackpointer/NULLiteratorhead; no RTTIalias assertion", FRESH+"0x140727b10.json"),
        rel("NativePublisherEventEnvelope", "immediate specialization owns2 envelopepointer elements per16B block;743EA0 invokes743FB0 foreach thenfreesblocks/map/proxy", FRESH+"0x140743ea0.json"),
        rel("NativeSharedPtr", "timed specialization owns1 sharedpair per16B block;744170 moves/release pairs;744050 releases allpairs thenblocks/map;dispatcher frees itsproxy separately", FRESH+"0x140744050.json")],
    life("727B10 initializes twoemptyheaders andallocates one16B proxyeach;B43F90 allocates immediate16Bblocks asneeded", "743EA0 immediatecleanup destroysenvelopes/allblocks/map/proxy;744050 timedcleanup releases sharedpairs/allblocks/map and743D30 frees timedproxy", "Deque growth/erase/dispatcher destruction", [FRESH+"0x140727b10.json",FRESH+"0x140b43f90.json",FRESH+"0x140743ea0.json",FRESH+"0x140744050.json",FRESH+"0x140744170.json",FRESH+"0x140743d30.json"], retain="Map/header does not introduce additional element references beyond its specialization's owner contract."),
    [FRESH+"0x140727b10.json",FRESH+"0x140b43f90.json",FRESH+"0x140743ea0.json",FRESH+"0x140744050.json",FRESH+"0x140744170.json"], ["Immediate deque map-growth helper744680 is called byselectedB43F90 but its map/block ownership body remains uninspected."]))
MODELS.append(model("NativePublisherTimedState", "native_external_timed_callback_prefix",
    "120B minimumaccessedprefix; concrete totalallocation/factory notasserted", [
        field("deadline", "0x00", "float64", "value", FRESH+"0x140b44270.json"),
        field("cancelled", "0x08", "uint8", "value", FRESH+"0x140b44270.json"),
        field("timer_scheduled", "0x09", "uint8", "value", FRESH+"0x140b43b50.json"),
        field("callback", "0x10", "NativeCallableHolder;64B targetpointer atstate72", "embedded_type_erased_callable_owner", FRESH+"0x140b44270.json"),
        field("lock", "0x50", "WindowsCriticalSection;40B access extent", "external_producer_resource", FRESH+"0x140b44270.json"),
    ], [rel("NativeCallableHolder", "B44270 invokes targetstate72 throughvtable+16 understate lock80; concretecallback implementation excluded", FRESH+"0x140b44270.json"),
        rel("NativeSharedPtr", "timeddeque/snapshot/timercapture retain controlstrong8 and release throughgeneric sharedinterface", FRESH+"0x140b43b50.json")],
    life("External timedproducer supplies sharedstate; selectedimmediateB43F90 doesnotconstruct it", "744050/744170 andB44270snapshot release native sharedcontrol; concrete timedstate/control disposers are externalproducer/interface boundaries", "Lastnative sharedowner; callbacktarget is type-erased", [FRESH+"0x140744050.json",FRESH+"0x140744170.json",FRESH+"0x140b44270.json"], retain="Existing hosttimed work is visited by commondispatcher; no concrete sharedfactory allocation claim."),
    [FRESH+"0x140b43b50.json",FRESH+"0x140b44270.json",FRESH+"0x140744050.json",FRESH+"0x140744170.json"], []))
MODELS[-1]["limitations"] = ["Timedproducer is not triggered byselectedB43F90 path. Modelcoversactuallyread120Bprefix andshared/interface ownership, not complete timedclass construction/allocation or UIcallback implementation. Local callbacktarget1415959F8 capturesstate/control at8/16;F50400 receives ownedtype-erased callable through existingNativeCallableHolder/TimeoutTimer contracts."]
MODELS.append(model("NativePublisherDispatcher", "native_deferred_event_singleton_owner",
    "152B allocation727B10; primarytable1415959E8", [
        field("registration", "0x00", "NativeGlobalRegistration;8B polymorphic base", "inherited_process_registration", FRESH+"0x140727b10.json"),
        field("lock", "0x08", "WindowsCriticalSection;40B", "embedded_os_resource", FRESH+"0x140727b10.json"),
        field("wakeup_pending", "0x38", "uint8", "value", FRESH+"0x140b43f90.json"),
        field("immediate", "0x40", "NativePublisherDequeHeader<NativePublisherEventEnvelope*>;40B", "embedded_owner", FRESH+"0x140727b10.json"),
        field("timed", "0x68", "NativePublisherDequeHeader<NativeSharedPtr<NativePublisherTimedState>>;40B", "embedded_owner", FRESH+"0x140b43b50.json"),
        field("thread_id", "0x90", "uint32 fromED8100", "value", FRESH+"0x140727b10.json"),
    ], [rel("NativeGlobalRegistration", "constructorF50E40/destructorF50D50 processregistration reused", FRESH+"0x140743d30.json"),
        rel("NativePublisherDequeHeader", "owns immediate64 andtimed104 specializations, withdistinct elementstrides", FRESH+"0x140743d30.json"),
        rel("NativePublisherEventEnvelope", "B43F90 consumes newlyowned32B envelope intoimmediate64", FRESH+"0x140b43f90.json"),
        rel("NativePublisherTimedState", "commonwakeup visits existing hosttimedsharedstates; no selectedtimedproducer claim", FRESH+"0x140b43b50.json")],
    life("727B10 lazilyallocates152B underglobal lock14191D0B8 withguard141930031; singleton14191D0E8,reentry mayreturnNULL; constructsregistration/lock, two16Bproxies, emptydeques, threadid", "743D30 clears singletonifself,744050 disposestimeddeque/freesitsproxy,743EA0 disposesimmediatedeque, deleteslock, removesglobalregistration, frees152B whenflags1", "Processdispatcher teardown; borrowedlookup isnotwholehost lifetimelease", [FRESH+"0x140727b10.json",FRESH+"0x140743d30.json",FRESH+"0x140743ea0.json",FRESH+"0x140744050.json"], retain="Globalprocess owner; perpost dispatcher lookup doesnotretain it."),
    [FRESH+"0x140727b10.json",FRESH+"0x140b43f90.json",FRESH+"0x140b43b50.json",FRESH+"0x140b44270.json",FRESH+"0x140743d30.json"], []))
MODELS[-1]["delivery"] = "B43B50 clearswakeup_pending, callsB44270 todrainthe immediatequeue. B44270 popsunderlock, releaseslock, acquires externalGUI synchronization, CAS-promotes publisherweak tostrong, invokes publisher.slot1(event) onlyifpromotion succeeds, thenalwaysreleasesweak,event and32Benvelope. It additionally visits existingtimedstates, erasescancelledpairs andexecutesduecallback understate lock. GUIlockF4E860/acquireF4E540/F4E3D0 internals remain excluded boundary, not eventowner cleanup."
MODELS[-1]["limitations"] = ["Lockreservation48..55,flagpadding57..63,allocationtail148..151 unaccessed. GUI synchronization/callback implementation andexternal timedproducer implementations are excluded; immediateevent anddeque owners are explicit."]
MODELS.append(model("NativePublisherWakeMessage", "native_queued_dispatch_signal",
    "24B allocationB43F90; primarytable141595A30; no payloadfield read bycallback", [
        field("base", "0x00", "RefCountedNativeObject", "inline_refcounted_prefix", FRESH+"0x140b43f90.json"),
    ], [rel("NotificationMessageQueue", "F50920 owns acceptedmessage reference through existingqueue contract", FRESH+"0x140b43f90.json"),
        rel("NativePublisherDispatcher", "callbackB43B50 reads current globalsingleton, not anownedmessage targetpointer", FRESH+"0x140b43b50.json")],
    life("B43F90 onlywhenpending0 sets1 andallocates24B/refcount0/messagevt,thenpostsF50920", "B43B10 freeswrapper whenflags1; it ownsnoevent ordeque pointers", "Queue delivery/drop; pendingflagbehavior is native anddoesnotinvent retryonfailedpost", [FRESH+"0x140b43f90.json",FRESH+"0x140b43b10.json",FRESH+"0x140b43b50.json"], retain="Genericqueue owns acceptedRefCountedNativeObject reference."),
    [FRESH+"0x140b43f90.json",FRESH+"0x140b43b10.json",FRESH+"0x140b43b50.json"], []))
_controller["relationships"].append(rel("NativePublisherDispatcher", "B44CA0 withno727B10dispatcher immediatelyvirtual-deletes event; otherwiseB43F90 transfersowned32Benvelope intoimmediatequeue andweak-gates borrowedpublisher", FRESH+"0x140b44ca0.json"))
_controller["unresolved"] = ["Selected dispatcher immediate-deque growth744680 remains uninspected; element transfer/drain/drop/destructor ownership is nowclosed byB43F90/B44270/743FB0/743EA0. SeeNativePublisherDequeHeader forfinite storageproducer frontier."]
_job["unresolved"] = ["Backgroundproducer support still depends on selected immediate-deque mapgrowth744680; job/controller ownership isproved. No getter-to-backgroundjob scheduling call is implied."]
_deque = next(m for m in MODELS if m["id"] == "NativePublisherDequeHeader")
_deque["growth"] = "Immediate8B-element specialization744680 allocates a new8B-pointer map with doubledpower-of-two capacity, at least8 and greaterthanoldcapacity; moves/rotates existing16Bblock pointers usingfront_index>>1, zeroes unusedmap entries, frees onlyoldmap (alignedmetadata validation for>=4096B), andinstallsnewmap/capacity. It doesnotcopy orretain envelopeobjects orfree their blocks duringmapgrowth."
_deque["evidence"].append(FRESH+"0x140744680.json")
_deque["unresolved"] = []
_controller["unresolved"] = []
_controller["relationships"].append(rel("NativePublisherEventEnvelope", "ordinary event transfer/drop/drain/destruction now traced throughB44CA0/B43F90/B44270/743FB0/743EA0; selected immediate mapgrowth744680 traced separately", FRESH+"0x140743fb0.json"))
_controller["evidence"].extend([FRESH+"0x140b44270.json",FRESH+"0x140743fb0.json",FRESH+"0x140743ea0.json",FRESH+"0x140744680.json"])
_job["unresolved"] = []
_dispatcher = next(m for m in MODELS if m["id"] == "NativePublisherDispatcher")
_dispatcher["delivery"] = _dispatcher["delivery"].replace(
    "CAS-promotes publisherweak tostrong", "CAS-promotes only the separate publisher lifetime-control strongcount")
_dispatcher["limitations"].append("Weakpromotion holds the separate lifetimecontrol duringdelivery; it doesnot establish an arbitrary concurrent target-object/UAF lease. Borrowed target lifetime and externalGUI synchronization remain explicit interface boundaries.")
_envelope = next(m for m in MODELS if m["id"] == "NativePublisherEventEnvelope")
_envelope["limitations"] = ["Strong guard belongs to the separate publisher lifetimecontrol, not directly to the borrowed target object; no arbitrary concurrent target lifetime guarantee is inferred."]
next(m for m in MODELS if m["id"] == "NativePublisherWakeMessage")["limitations"] = ["Allocationbytes16..23 are not read byselectedcallback/destructor; no payloadowner is inferred from24B allocation alone."]

# These edges describe existing host cache production, not calls made by a
# selected scripting getter. Keep the distinction machine-readable.
_support_models = {m["id"]: m for m in MODELS}
for _source, _target, _description, _evidence in [
    ("ComputedCacheController", "ComputedCachePublicationOperation", "B338F0 consumes a result packet and constructs the owned publication event; D9B120 receives it", FRESH+"0x140b338f0.json"),
    ("ComputedCacheWorkItem", "ComputedLanguageSegment", "B359F0 calls B35ED0; processing owns temporary 32B language partitions until return", FRESH+"0x140b35ed0.json"),
    ("ComputedLanguageSegment", "ComputedProcessorNoteResult", "B35ED0 calls B24AD0 at B36D54 and B27E10 at B36FD0, then destroys the owned processor-result array", FRESH+"0x140b35ed0.json"),
    ("ComputedCacheWorkItem", "ComputedEngineNoteBatch", "B359F0 calls B35820; B35820 calls B6AF00; B6AF00 constructs owned batches through B6D030 at B6AFC9/B6B35E and disposes them before return", OLD+"prerequisite-result-static/perform.json"),
    ("NativePublisherDispatcher", "NativePublisherWakeMessage", "B43F90 constructs and posts a refcounted wake message only on pending 0 to 1; message does not own dispatcher", FRESH+"0x140b43f90.json"),
]:
    _support_models[_source]["relationships"].append(dict(
        target=_target, relation=_description, evidence=[_evidence],
        dependency_kind="producer_dependency", selected_call_reachable=False))
for _id in ("ComputedLanguageSegment", "ComputedProcessorNoteResult", "ComputedProcessorSyllable", "ComputedEngineNoteBatch", "ComputedEngineNoteRecord", "ComputedEngineNote", "ComputedEnginePhoneme", "ComputedChoirProfileRow"):
    _support_models[_id]["lifetime"]["retain"] = "Existing cache-production support only; not borrowed directly by the three scripting getters. Ownership/copy/release is specified by this model's concrete field and lifetime contracts; no extra getter retain is implied."
for _field in _support_models["ComputedReferenceCache"]["fields"]:
    if _field["offset"] in ("0x48", "0x50"):
        _field["type"] = "uint64 raw comparison token copied from NoteGroupReference.canonical_word_1f0 on successful disk restore; no signed arithmetic or pointer interpretation asserted"

# The audio branch B42C70 -> 7428A0 -> B44A90 supplies a concrete timed
# producer. The earlier external-producer-only boundary is disproved.
_timed = _support_models["NativePublisherTimedState"]
_timed["kind"] = "native_owned_timed_callback_payload"
_timed["native_identity"] = "128B payload embedded at16 in144B NativePublisherTimedControl; selected consumers access120B"
for _field in _timed["fields"]:
    _field["evidence"].append(FRESH+"0x140b44a90.json")
    if _field["name"] == "lock":
        _field["ownership"] = "embedded_os_resource"
_timed["lifetime"] = life(
    "B44A90 allocates144B control/payload, zeroes128B payload, initializes lock80, computes deadline from native clock conversion plus integerdelay, and7331A0 target-defined-clones suppliedcallable into callback16;7428A0 supplies NativeAudioDeferredCallback specialization",
    "744010 onlaststrong deletes lock80, destroys callback16 target72 via target.slot4(inline/allocationflag), andclears target;744480 onlastweak conditionallyfrees144B allocation without repeatingpayloadcleanup",
    "Timed queue/snapshot/timer owner release; concreteproducer is now traced, not an external-only boundary",
    [FRESH+"0x140b44a90.json",FRESH+"0x1407331a0.json",FRESH+"0x140744010.json",FRESH+"0x140744480.json"],
    retain="Dispatcher timeddeque owns NativeSharedPtr{payload,control};B44A90 increments strong8 on insertion then drops factorystrong. Consumer snapshots and timercaptures use the same native sharedcontrol contract.")
_timed["relationships"].extend([
    rel("NativePublisherTimedControl", "concrete144B allocation owns this128B payload at16; no independentpayloadfree", FRESH+"0x140b44a90.json"),
    rel("WindowsCriticalSection", "payloadlock80 constructed atcontrol96,deleted by744010", FRESH+"0x140744010.json"),
    dict(target="NativeAudioDeferredCallback", relation="B42C70->7428A0 supplies96B target to B44A90;7331A0 clones through target.slot0, so callback ownership follows concrete nativeaudio target contract", evidence=[FRESH+"0x1407428a0.json",FRESH+"0x1407331a0.json"], dependency_kind="native_audio_producer", computed_getter_call_reachable=False),
])
_timed["evidence"].extend([FRESH+"0x140b44a90.json",FRESH+"0x1407428a0.json",FRESH+"0x1407331a0.json",FRESH+"0x140744010.json",FRESH+"0x140744480.json"])
_timed["limitations"] = ["Payload120..127 is zeroed byconstructor but not read byselectedconsumer/destructor; no semanticpurpose is invented. Concrete nativeaudio producer/control/callbackowner are traced; other type-erased callback implementations and GUI/OS internals remain interface boundaries. No scheduling call from the three computedgetter bodies is implied."]
MODELS.append(model("NativePublisherTimedControl", "native_inplace_shared_timed_callback_owner",
    "144B B44A90 allocation; table1415959C0 slots0=744010,1=70F180,2=744480", [
        field("base", "0x00", "NativeSharedControlBlock;16B counts strong8/weakC initialized1/1", "inline_control_prefix", FRESH+"0x140b44a90.json"),
        field("payload", "0x10", "NativePublisherTimedState;128B reservedpayload,120B consumedprefix", "embedded_payload_owner", FRESH+"0x140b44a90.json"),
    ], [rel("NativeSharedControlBlock", "native strong/weak allocation lifecycle,slot0 disposespayload only,slot1 ultimatelyinvokes deleting slot2", FRESH+"0x140744010.json"),
        rel("NativePublisherTimedState", "owns inplacepayload at16; payload address is sharedpairpointer, allocation address is sharedpaircontrol", FRESH+"0x140b44a90.json")],
    life("B44A90 operator_new144,installstable1415959C0,initializescounts1/1 andpayload", "744010 laststrong payloadcleanup;70F180 lastweak dispatches744480,which flags1 frees144B without secondpayloadcleanup", "Laststrong destroys payload; lastweak releasesallocation", [FRESH+"0x140b44a90.json",FRESH+"0x140744010.json",FRESH+"0x140744480.json"], retain="Queue insertion retains strong8; factoryreference released afterenqueue; sharedsnapshots/timerholders retain separately."),
    [FRESH+"0x140b44a90.json",FRESH+"0x140744010.json",FRESH+"0x140744480.json"]))
for _relationship in _dispatcher["relationships"]:
    if _relationship["target"] == "NativePublisherTimedState":
        _relationship["relation"] = "owns timed104 sharedpairs created by B44A90, including nativeaudio7428A0 specialization; B43B50/B44270 visit due states and preserve sharedowner during callback"
        _relationship["evidence"].append(FRESH+"0x140b44a90.json")
_dispatcher["limitations"] = ["Lockreservation48..55,flagpadding57..63,allocationtail148..151 remain unaccessed. GUI synchronization and arbitrary callback implementations remain excluded interfaces; nativeaudio timedproducer B44A90 and its concrete payload/control disposal are now traced.", "Weakpromotion in immediate delivery guards separate publisher lifetimecontrol; no arbitrary concurrent borrowedtarget lifetime guarantee is inferred."]
_deque["relationships"].append(rel("NativePublisherTimedControl", "B44A90 timed16B-element specialization stores{payload=control16,control};each16Bblock ownsone strongpair", FRESH+"0x140b44a90.json"))
_deque["unresolved"] = ["Newly evidenced timedproducer B44A90 calls7444B0 for16B-element mapgrowth; fullhelpercapture requested to prove map/block ownership transfer rather than infer it from immediate744680."]
_dispatcher["evidence"].append(FRESH+"0x140b44a90.json")
_wake = _support_models["NativePublisherWakeMessage"]
_wake["lifetime"]["construct"] += ";B44A90 timedproducer also posts same24B message when pending0 transitions1"
_wake["evidence"].append(FRESH+"0x140b44a90.json")
_deque["growth"] += " Timed16B-element specialization7444B0 likewise doubles power-of-two mapcapacity to at least8 andgreaterthanoldcapacity; indexes mapfront directly(one16Bblock perelement), rotates/copies existing8B blockpointers, zeros emptyentries, validates alignedoldmap headerwhen>=4096B, frees onlyoldmap, andinstalls newmap/capacity. It doesnotcopy sharedpair payloads, adjust strong/weak counts, orfree existing16B elementblocks."
_deque["evidence"].append(FRESH+"0x1407444b0.json")
_deque["unresolved"] = []
_timed["evidence"].append("captures/model-inventory-20261023/independent-audio-publication-owner-review.json")
next(m for m in MODELS if m["id"] == "NativePublisherTimedControl")["evidence"].append(
    "captures/model-inventory-20261023/independent-audio-publication-owner-review.json")
