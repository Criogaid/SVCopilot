/* Canonical local acoustic scalars/preset and effective database identity.
 * RV build131585 voice-reads-v1: constructor/file/official/native evidence;
 * voice-c-v1/static-v1: resolver returns out[7], release consumes each owner.
 * No session, transaction or model mutation is needed by these host reads.
 * LIVE voice-c-v1/sdk-live-v1, independent sdk-replay-v1: 106 public
 * reads (11 Tracks/42 Refs, voice+database), 12 NULL/wrong-type refusals
 * with unchanged output canaries; worker entry, host access on GUI.
 * Sample local/effective descriptor coverage only, not audible inheritance,
 * arbitrary stale/foreign/pending objects or installed voice inventory. */
#include "sv_internal.h"
#include <string.h>

typedef struct {
    void* object;
    bool track, database;
    sv_voice_info_t voice;
    sv_database_desc_t descriptor;
    sv_error_t status;
} VoiceRead;

static void* voice_typed(void* object, uintptr_t type, size_t span) {
    if (!sv_is_host_object(object, sizeof(uintptr_t))) return NULL;
    void* typed = ((SvHostDynamicCastFn)SV_VA_DYNAMIC_CAST)(object, 0,
                    (void*)SV_TD_NESTED_OBJECT, (void*)type, 0);
    return typed && sv_memory_readable(typed, span) ? typed : NULL;
}

/* Bound the host read by the caller's representation, then validate the
 * SDK-owned copy. Never strlen an unbounded borrowed host pointer. */
static sv_error_t voice_text(uintptr_t source, char* out, size_t capacity) {
    if (!source) return SV_ERR_NOT_READY;
    for (size_t i = 0; i < capacity; i++) {
        if (source > UINTPTR_MAX-i || !sv_memory_readable((void*)(source+i), 1)) return SV_ERR_NOT_READY;
        out[i] = *(const char*)(source+i);
        if (!out[i]) {
            if (i && !MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, out, (int)i, NULL, 0)) return SV_ERR_INTERNAL;
            return SV_OK;
        }
    }
    return SV_ERR_UNSUPPORTED;
}

static sv_error_t voice_descriptor(const uintptr_t* strings, sv_database_desc_t* out) {
    char* fields[SV_DB_FIELDS] = {out->name,out->language,out->phoneset,
        out->language_override,out->phoneset_override,out->backend,out->version};
    const size_t capacities[SV_DB_FIELDS] = {sizeof(out->name),sizeof(out->language),sizeof(out->phoneset),
        sizeof(out->language_override),sizeof(out->phoneset_override),sizeof(out->backend),sizeof(out->version)};
    for (int i = 0; i < SV_DB_FIELDS; i++) {
        sv_error_t status = voice_text(strings[i], fields[i], capacities[i]);
        if (status != SV_OK) return status;
    }
    return SV_OK;
}

static void voice_read_main(void* parameter) {
    VoiceRead* call = parameter;
    void* ref;
    if (call->track) {
        void* track = voice_typed(call->object, SV_TD_TRACK, SV_TRACK_ACCESS_BYTES);
        if (!track) { call->status = SV_ERR_INVALID_ARG; return; }
        ref = voice_typed((void*)((uintptr_t)track+SV_TRACK_FIELD_MAIN_REF), SV_TD_GROUP_REF, SV_REF_ACCESS_BYTES);
    } else ref = voice_typed(call->object, SV_TD_GROUP_REF, SV_REF_ACCESS_BYTES);
    if (!ref) { call->status = SV_ERR_INVALID_ARG; return; }
    if (!call->database) {
        /* Preserve exact canonical float bits, including unset NaNs. The
         * stored label may be empty/Customized; it is not mode params or an
         * effective inherited preset. No fallback or numeric clamp here. */
        const size_t offsets[] = {SV_REF_VOICE_LOUDNESS,SV_REF_VOICE_TENSION,SV_REF_VOICE_BREATHINESS,
            SV_REF_VOICE_GENDER,SV_REF_VOICE_TONE_SHIFT,SV_REF_VOICE_CONSONANT,SV_REF_VOICE_SPACING};
        float* values[] = {&call->voice.loudnessDb,&call->voice.tension,&call->voice.breathiness,
            &call->voice.gender,&call->voice.toneShift,&call->voice.consonantStrength,&call->voice.stereoSpacing};
        for (size_t i = 0; i < sizeof(offsets)/sizeof(offsets[0]); i++)
            memcpy(values[i], (const void*)((uintptr_t)ref+offsets[i]), sizeof(float));
        memcpy(&call->voice.numSingers,(const void*)((uintptr_t)ref+SV_REF_VOICE_SINGERS),sizeof(int32_t));
        uintptr_t preset = *(const uintptr_t*)((uintptr_t)ref+SV_REF_VOICE_PRESET);
        call->status = voice_text(preset,call->voice.vocalMode,sizeof(call->voice.vocalMode));
        if (call->status != SV_OK) return;
    }
    uintptr_t strings[SV_DB_FIELDS] = {0};
    uintptr_t* result = ((SvHostResolveDatabaseFn)SV_VA_REF_RESOLVE_DB_DESC)(ref, strings);
    bool complete = true;
    for (int i = 0; i < SV_DB_FIELDS; i++) if (!strings[i]) complete = false;
    call->status = result != strings ? SV_ERR_INTERNAL : !complete ? SV_ERR_NOT_READY : call->database
        ? voice_descriptor(strings,&call->descriptor)
        : voice_text(strings[0],call->voice.vdbUri,sizeof(call->voice.vdbUri));
    /* Resolver supplies independent owners. Release every non-NULL slot on
     * success or decode failure; never hand a partial array to709AF0, which
     * dereferences all7 unconditionally. Single-String release is verified
     * independently and, like709AF0, leaves the slot unchanged. */
    for (int i = SV_DB_FIELDS-1; i >= 0; i--)
        if (strings[i]) ((SvHostStringReleaseFn)SV_VA_JUCE_STRING_RELEASE)(&strings[i]);
}

static sv_error_t voice_read(void* object, bool track, sv_voice_info_t* out_voice, sv_database_desc_t* out_db) {
    if (!object || (!out_voice && !out_db)) return SV_ERR_NULL_PTR;
    VoiceRead call = {.object=object,.track=track,.database=out_db!=NULL,.status=SV_ERR_NOT_READY};
    if (!sv_run_on_main_thread(voice_read_main,&call)) return SV_ERR_NOT_READY;
    if (call.status == SV_OK) {
        if (out_db) *out_db = call.descriptor;
        else *out_voice = call.voice;
    }
    return call.status;
}

sv_error_t sv_group_ref_get_voice(sv_group_ref_t* ref, sv_voice_info_t* out) {
    return voice_read(ref,false,out,NULL);
}
sv_error_t sv_track_get_voice(sv_track_t* track, sv_voice_info_t* out) {
    return voice_read(track,true,out,NULL);
}
sv_error_t sv_group_ref_get_database(sv_group_ref_t* ref, sv_database_desc_t* out) {
    return voice_read(ref,false,NULL,out);
}
sv_error_t sv_track_get_database(sv_track_t* track, sv_database_desc_t* out) {
    return voice_read(track,true,NULL,out);
}
