/* Canonical local acoustic scalars/preset and effective database identity.
 * RV build131585 voice-reads-v1: constructor/file/official/native evidence;
 * voice-c-v1/static-v1: resolver returns out[7], release consumes each owner.
 * No session, transaction or model mutation is needed by these host reads.
 * LIVE voice-c-v1/sdk-live-v1, independent sdk-replay-v1: 106 public
 * reads (11 Tracks/42 Refs, voice+database), 12 NULL/wrong-type refusals
 * with unchanged output canaries; worker entry, host access on GUI.
 * Sample local/effective descriptor coverage only, not audible inheritance,
 * arbitrary stale/foreign/pending objects. Installed inventory is a separate
 * locked manager snapshot below, not a project descriptor lookup. */
#include "sv_internal.h"
#include "../../core/sv_database_contract.h"
#include <string.h>
#include <stdio.h>
#include <stdlib.h>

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

/* Keep borrowed manager/entry/version storage inside one GUI callback and the
 * manager's initialized critical section. Only SDK-owned text escapes it. */
typedef struct {
    sv_singer_info_t* items;
    int count;
    sv_error_t status;
    const char* name;
    const char* version;
    sv_database_desc_t descriptor;
} InstalledSingersRead;

static bool installed_read(uintptr_t base,size_t offset,void* out,size_t size) {
    if(base>UINTPTR_MAX-offset||!sv_memory_readable((void*)(base+offset),size))return false;
    memcpy(out,(const void*)(base+offset),size);return true;
}

/* Preserve host order, comma-separated in the existing scalar C field. Never
 * truncate a language or silently discard the rest of a multilingual list. */
static sv_error_t installed_languages(uintptr_t entry,char* out,size_t capacity) {
    SvVoiceArrayHeader languages;
    if(!installed_read(entry,SV_DB_ENTRY_FIELD_LANGUAGES,&languages,sizeof(languages))||
       languages.count<0||languages.capacity<languages.count||
       (size_t)languages.count>SIZE_MAX/sizeof(uintptr_t)||
       (languages.count&&(!languages.data||!sv_memory_readable((void*)languages.data,(size_t)languages.count*sizeof(uintptr_t)))))return SV_ERR_NOT_READY;
    size_t used=0;out[0]=0;
    for(int i=0;i<languages.count;i++) {
        uintptr_t text=0;char language[sizeof(((sv_singer_info_t*)0)->language)];
        if(!installed_read(languages.data,(size_t)i*sizeof(uintptr_t),&text,sizeof(text)))return SV_ERR_NOT_READY;
        sv_error_t status=voice_text(text,language,sizeof(language));
        if(status!=SV_OK)return status;
        size_t length=strlen(language);
        if(!length||strchr(language,','))return SV_ERR_UNSUPPORTED;
        if(length+(i?1u:0u)>=capacity-used)return SV_ERR_UNSUPPORTED;
        if(i)out[used++]=',';
        memcpy(out+used,language,length+1);used+=length;
    }
    return SV_OK;
}

/* The producer replaces existing String owners, so each of its seven slots
 * must start as a constructed empty String. The selected version is borrowed
 * only while the installed snapshot owner holds the manager lock. */
static sv_error_t installed_database(uintptr_t version,sv_database_desc_t* out) {
    uintptr_t strings[SV_DB_FIELDS]={0};
    sv_error_t status=SV_ERR_NOT_READY;
    for(int i=0;i<SV_DB_FIELDS;i++) {
        ((SvHostUtf8StringCtorFn)SV_VA_JUCE_STRING_FROM_UTF8)(&strings[i],"");
        if(!strings[i])goto done;
    }
    ((SvHostVersionDatabaseFn)SV_VA_DB_VERSION_POPULATE_DESC)((void*)version,strings);
    status=voice_descriptor(strings,out);
done:
    for(int i=SV_DB_FIELDS-1;i>=0;i--)
        if(strings[i])((SvHostStringReleaseFn)SV_VA_JUCE_STRING_RELEASE)(&strings[i]);
    return status;
}

static void installed_singers_main(void* parameter) {
    InstalledSingersRead* call=parameter;
    uintptr_t manager=0,table=0;
    if(!installed_read(SV_VA_VOICE_DB_MANAGER_SLOT,0,&manager,sizeof(manager))||!manager||
       !installed_read(manager,0,&table,sizeof(table))||table!=SV_TAG_VOICE_DB_MANAGER||
       manager>UINTPTR_MAX-SV_DB_MANAGER_FIELD_LOCK||
       !sv_memory_readable((void*)(manager+SV_DB_MANAGER_FIELD_LOCK),sizeof(CRITICAL_SECTION)))return;
    LPCRITICAL_SECTION lock=(LPCRITICAL_SECTION)(manager+SV_DB_MANAGER_FIELD_LOCK);
    if(!TryEnterCriticalSection(lock))return;
    SvVoiceArrayHeader header;
    if(!installed_read(manager,SV_DB_MANAGER_FIELD_ENTRIES,&header,sizeof(header))||
       header.count<=0||header.capacity<header.count||!header.data||
       (size_t)header.count>SIZE_MAX/sizeof(SvVoiceSharedPair)||
       !sv_memory_readable((void*)header.data,(size_t)header.count*sizeof(SvVoiceSharedPair)))goto done;
    if(!call->name) {
        if((size_t)header.count>SIZE_MAX/sizeof(*call->items)) {call->status=SV_ERR_OUT_OF_RANGE;goto done;}
        call->items=calloc((size_t)header.count,sizeof(*call->items));
        if(!call->items){call->status=SV_ERR_INTERNAL;goto done;}
    }
    uintptr_t matched_version=0;
    for(int i=0;i<header.count;i++) {
        SvVoiceSharedPair entry;
        memcpy(&entry,(const void*)(header.data+(size_t)i*sizeof(entry)),sizeof(entry));
        SvVoiceVersionVector versions;SvVoiceVersionKey preferred;
        if(!entry.object||!entry.control||!sv_memory_readable((void*)entry.object,SV_DB_ENTRY_ACCESS_BYTES)||
           !installed_read(entry.object,SV_DB_ENTRY_FIELD_VERSIONS,&versions,sizeof(versions))||
           versions.begin>versions.end||versions.end>versions.capacity||
           (versions.end-versions.begin)%sizeof(SvVoiceSharedPair))goto done;
        /* Catalogue-only records have no initialized local version objects. */
        if(versions.begin==versions.end)continue;
        if(!versions.begin||!sv_memory_readable((void*)versions.begin,versions.end-versions.begin)||
           !installed_read(entry.object,SV_DB_ENTRY_FIELD_PREFERRED,&preferred,sizeof(preferred))||preferred.major<=0)goto done;
        uintptr_t selected=0;
        bool duplicate=false;
        for(uintptr_t cursor=versions.begin;cursor<versions.end;cursor+=sizeof(SvVoiceSharedPair)) {
            SvVoiceSharedPair version;SvVoiceVersionKey key;
            memcpy(&version,(const void*)cursor,sizeof(version));
            if(!version.object||!version.control||
               !installed_read(version.object,SV_DB_VERSION_FIELD_VERSION,&key,sizeof(key)))goto done;
            if(key.major==preferred.major&&key.tag==preferred.tag&&key.minor==preferred.minor) {
                if(selected) {
                    if(!call->name)goto done;
                    duplicate=true;
                } else selected=version.object;
            }
        }
        if(!selected||!sv_memory_readable((void*)selected,SV_DB_VERSION_COMMON_BYTES)||
           !installed_read(selected,0,&table,sizeof(table))||
           (table!=SV_TAG_DB_VERSION_NATIVE&&table!=SV_TAG_DB_VERSION_LEGACY))goto done;
        const unsigned char* bytes=(const unsigned char*)selected;
        if(bytes[SV_DB_VERSION_FIELD_INITIALIZED]!=1||bytes[SV_DB_VERSION_FIELD_LOAD_FAILED])goto done;
        sv_singer_info_t key_row={0};
        sv_singer_info_t* row=call->name?&key_row:&call->items[call->count];
        uintptr_t name=0,vendor=0,pitch=0;
        if(!installed_read(selected,SV_DB_VERSION_FIELD_NAME,&name,sizeof(name))||
           (!call->name&&(!installed_read(entry.object,SV_DB_ENTRY_FIELD_VENDOR,&vendor,sizeof(vendor))||
                         !installed_read(entry.object,SV_DB_ENTRY_FIELD_PITCH_RANGE,&pitch,sizeof(pitch)))))goto done;
        call->status=voice_text(name,row->name,sizeof(row->name));
        if(call->status!=SV_OK)goto done;
        if(!call->name) {
            call->status=voice_text(vendor,row->vendor,sizeof(row->vendor));
            if(call->status!=SV_OK)goto done;
            call->status=voice_text(pitch,row->pitchRange,sizeof(row->pitchRange));
            if(call->status!=SV_OK)goto done;
            call->status=installed_languages(entry.object,row->language,sizeof(row->language));
            if(call->status!=SV_OK)goto done;
        }
        call->status=SV_ERR_NOT_READY;
        if(!row->name[0]||!preferred.tag||preferred.minor<0)goto done;
        /* 706810's complete formatter: omit the '.' suffix only at minor0. */
        int length=preferred.tag=='.'&&!preferred.minor
            ?snprintf(row->version,sizeof(row->version),"%d",preferred.major)
            :snprintf(row->version,sizeof(row->version),"%d%c%d",preferred.major,preferred.tag,preferred.minor);
        if(length<0||(size_t)length>=sizeof(row->version)){call->status=SV_ERR_UNSUPPORTED;goto done;}
        if(call->name) {
            const bool matches=!strcmp(call->name,row->name)&&!strcmp(call->version,row->version);
            if(duplicate) {call->status=matches?SV_ERR_INVALID_ARG:SV_ERR_NOT_READY;goto done;}
            if(matches) {
                if(matched_version) {call->status=SV_ERR_INVALID_ARG;goto done;}
                matched_version=selected;
            }
            continue;
        }
        strcpy(row->vdbUri,row->name);
        call->count++;
    }
    call->status=call->name
        ?matched_version?installed_database(matched_version,&call->descriptor):SV_ERR_INVALID_ARG
        :SV_OK;
done:
    LeaveCriticalSection(lock);
}

static InstalledSingersRead installed_singers_snapshot(void) {
    InstalledSingersRead call={.status=SV_ERR_NOT_READY};
    if(!sv_run_on_main_thread(installed_singers_main,&call))call.status=SV_ERR_NOT_READY;
    return call;
}

int sv_singers_get_installed_count(void) {
    InstalledSingersRead call=installed_singers_snapshot();
    int result=call.status==SV_OK?call.count:call.status;
    free(call.items);return result;
}

int sv_singers_scan_installed(sv_singer_info_t* out,int capacity) {
    if(!out)return SV_ERR_NULL_PTR;
    if(capacity<=0)return SV_ERR_INVALID_ARG;
    InstalledSingersRead call=installed_singers_snapshot();
    int result=call.status;
    if(call.status==SV_OK) {
        if(capacity<call.count)result=SV_ERR_OUT_OF_RANGE;
        else {if(call.count)memcpy(out,call.items,(size_t)call.count*sizeof(*out));result=call.count;}
    }
    free(call.items);return result;
}

sv_error_t sv_singers_get_installed_database(const char* name,const char* version,sv_database_desc_t* out) {
    if(!out)return SV_ERR_NULL_PTR;
    sv_error_t status=sv_installed_database_key_validate(name,version);
    if(status!=SV_OK)return status;
    InstalledSingersRead call={.status=SV_ERR_NOT_READY,.name=name,.version=version};
    if(!sv_run_on_main_thread(installed_singers_main,&call))return SV_ERR_NOT_READY;
    if(call.status==SV_OK)*out=call.descriptor;
    return call.status;
}
