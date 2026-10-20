/* Real shared RPC owner with controlled C API/session results. No host ABI. */
#include "sv_sdk.h"
#include "../core/sv_bridge_json.h"
#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static bool on_main, active, cold, enabled, project_ready, track_ready, ref_ready, group_ready, note_ready, mixer_ready;
static bool null_text, invalid_number, changed_on_error;
static int dispatches, roots, writes, finishes, voice_reads, database_reads;
static sv_error_t setter_error, finish_error, voice_error, database_error;
static int64_t time_value;
static double pitch_value, gain_value, pan_value;
static bool muted, solo, bounced;
static char text_value[4096], borrowed_text[4096];
#define HANDLE(type, number) ((type*)(uintptr_t)(number))
bool sv_run_on_main_thread(void (*callback)(void*), void* argument) {
    ++dispatches; if (!enabled) return false;
    assert(!on_main); on_main = true; callback(argument); on_main = false; return true;
}
bool sv_session_is_active(void) { assert(on_main); return active; }
sv_error_t sv_session_finish(void) {
    assert(on_main && active); ++finishes; strcpy(borrowed_text, "overwritten after finish");
    if (finish_error == SV_OK) active = false;
    return finish_error;
}
sv_project_t* sv_get_current_project(void) {
    assert(on_main); ++roots; if (cold) active = true;
    return project_ready ? HANDLE(sv_project_t, 1) : NULL;
}
sv_track_t* sv_project_get_track(sv_project_t* project, int index) {
    assert(on_main && project); return track_ready && index == 0 ? HANDLE(sv_track_t, 2) : NULL;
}
sv_group_ref_t* sv_track_get_group_ref(sv_track_t* track, int index) {
    assert(on_main && track); return ref_ready && index == 0 ? HANDLE(sv_group_ref_t, 3) : NULL;
}
sv_note_group_t* sv_group_ref_get_target(sv_group_ref_t* ref) {
    assert(on_main && ref); return group_ready ? HANDLE(sv_note_group_t, 4) : NULL;
}
sv_note_t* sv_note_group_get_note(sv_note_group_t* group, int index) {
    assert(on_main && group); return note_ready && index == 0 ? HANDLE(sv_note_t, 5) : NULL;
}
sv_mixer_t* sv_track_get_mixer(sv_track_t* track) {
    assert(on_main && track); return mixer_ready ? HANDLE(sv_mixer_t, 6) : NULL;
}
/* Existing C setters finish only sessions they themselves activate. */
static bool write_begin(void* receiver) {
    assert(on_main && receiver); ++writes; bool own = !active; active = true; return own;
}
static sv_error_t write_end(bool own) {
    sv_error_t status = setter_error;
    if (own) { sv_error_t cleanup = sv_session_finish(); if (status == SV_OK) status = cleanup; }
    return status;
}
#define WRITE_SCALAR(name, type, value_type, storage, expression) \
sv_error_t name(type* receiver, value_type value) { \
    bool own = write_begin(receiver); \
    if (setter_error == SV_OK || changed_on_error) storage = (expression); \
    return write_end(own); \
}
WRITE_SCALAR(sv_group_ref_set_time_offset, sv_group_ref_t, int64_t, time_value, value)
WRITE_SCALAR(sv_group_ref_set_pitch_offset, sv_group_ref_t, double, pitch_value, trunc(value))
WRITE_SCALAR(sv_track_set_muted, sv_track_t, bool, muted, value)
WRITE_SCALAR(sv_track_set_solo, sv_track_t, bool, solo, value)
WRITE_SCALAR(sv_track_set_bounced, sv_track_t, bool, bounced, value)
WRITE_SCALAR(sv_mixer_set_gain_db, sv_mixer_t, double, gain_value, nextafter(value, INFINITY))
WRITE_SCALAR(sv_mixer_set_pan, sv_mixer_t, double, pan_value, value)
sv_error_t sv_note_set_lyrics(sv_note_t* note, const char* value) {
    bool own = write_begin(note);
    if (setter_error == SV_OK || changed_on_error) strcpy(text_value, value);
    return write_end(own);
}
sv_error_t sv_note_set_phonemes(sv_note_t* note, const char* value) { return sv_note_set_lyrics(note, value); }
int64_t sv_group_ref_get_time_offset(sv_group_ref_t* ref) { assert(on_main && ref); return time_value; }
double sv_group_ref_get_pitch_offset(sv_group_ref_t* ref) { assert(on_main && ref); return invalid_number ? NAN : pitch_value; }
bool sv_track_is_muted(sv_track_t* track) { assert(on_main && track); return muted; }
bool sv_track_is_solo(sv_track_t* track) { assert(on_main && track); return solo; }
bool sv_track_is_bounced(sv_track_t* track) { assert(on_main && track); return bounced; }
double sv_mixer_get_gain_db(sv_mixer_t* mixer) { assert(on_main && mixer); return invalid_number ? INFINITY : gain_value; }
double sv_mixer_get_pan(sv_mixer_t* mixer) { assert(on_main && mixer); return invalid_number ? NAN : pan_value; }
const char* sv_note_get_lyrics(sv_note_t* note) {
    assert(on_main && note); strcpy(borrowed_text, text_value); return null_text ? NULL : borrowed_text;
}
const char* sv_note_get_phonemes(sv_note_t* note) { return sv_note_get_lyrics(note); }
sv_error_t sv_track_get_voice(sv_track_t* track, sv_voice_info_t* value) {
    assert(on_main && track && value); ++voice_reads;
    if (voice_error != SV_OK) return voice_error;
    memset(value, 0, sizeof(*value)); value->tension = NAN; value->breathiness = 0.25f;
    strcpy(value->vdbUri, "歌\"\\🎵"); return SV_OK;
}
sv_error_t sv_track_get_database(sv_track_t* track, sv_database_desc_t* value) {
    assert(on_main && track && value); ++database_reads;
    if (database_error != SV_OK) return database_error;
    memset(value, 0, sizeof(*value)); strcpy(value->name, "voice"); return SV_OK;
}
void bridge_dispatch_parsed(const char* op, yyjson_val* params, char* out, size_t capacity, const char* id) {
    (void)op; (void)params; (void)out; (void)capacity; (void)id; assert(false);
}

static void reset(void) {
    on_main = active = null_text = invalid_number = changed_on_error = false;
    cold = enabled = project_ready = track_ready = ref_ready = group_ready = note_ready = mixer_ready = true;
    dispatches = roots = writes = finishes = voice_reads = database_reads = 0;
    setter_error = finish_error = voice_error = database_error = SV_OK;
    time_value = 5; pitch_value = 1; gain_value = -3; pan_value = 0; muted = solo = bounced = false;
    strcpy(text_value, "original"); borrowed_text[0] = 0;
}
static yyjson_doc* request(const char* method, const char* params, int code, sv_error_t status, sv_error_t cleanup, bool attempted) {
    char input[8192]; unsigned char output[8193]; memset(output, 0x5a, sizeof(output));
    snprintf(input, sizeof(input), "{\"id\":\"ID\\\"🎵\",\"method\":\"%s\",\"params\":%s}", method, params);
    assert(sv_rpc_scalar(input, method, (char*)output, sizeof(output)-1));
    assert(output[8192] == 0x5a && memchr(output, 0, 8192));
    yyjson_doc* doc = yyjson_read((char*)output, strlen((char*)output), 0); assert(doc);
    yyjson_val* root = yyjson_doc_get_root(doc), *error = yyjson_obj_get(root, "error");
    assert(yyjson_equals_str(yyjson_obj_get(root, "id"), "ID\"🎵"));
    if (code) {
        if (!error || yyjson_get_int(yyjson_obj_get(error, "code")) != code) fprintf(stderr, "%s\n", output);
        assert(error && yyjson_get_int(yyjson_obj_get(error, "code")) == code);
        assert(yyjson_is_str(yyjson_obj_get(error, "message")));
        assert(yyjson_get_int(yyjson_obj_get(error, "sdkCode")) == status);
        assert(yyjson_get_int(yyjson_obj_get(error, "cleanupCode")) == cleanup);
        assert(yyjson_get_bool(yyjson_obj_get(error, "attempted")) == attempted);
    } else assert(!error && yyjson_obj_get(root, "result"));
    return doc;
}
static void run(const char* method, const char* params, int code, sv_error_t status, sv_error_t cleanup, bool attempted) {
    yyjson_doc_free(request(method, params, code, status, cleanup, attempted));
}
static yyjson_val* value(yyjson_doc* doc) { return yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(doc), "result"), "value"); }
static const struct { const char* method; const char* params; } routes[] = {
    {"sv_set_group_ref_time_offset", "{\"trackIndex\":0,\"refIndex\":0,\"value\":-9007199254740993}"},
    {"sv_set_group_ref_pitch_offset", "{\"trackIndex\":0,\"refIndex\":0,\"value\":2.75}"},
    {"sv_set_track_muted", "{\"trackIndex\":0,\"value\":true}"},
    {"sv_set_track_solo", "{\"trackIndex\":0,\"value\":true}"},
    {"sv_set_track_bounced", "{\"trackIndex\":0,\"value\":true}"},
    {"sv_set_mixer_gain", "{\"trackIndex\":0,\"value\":3.6}"},
    {"sv_set_mixer_pan", "{\"trackIndex\":0,\"value\":-0.125}"},
    {"sv_set_note_lyrics", "{\"trackIndex\":0,\"refIndex\":0,\"noteIndex\":0,\"value\":\"歌\\\"\\\\\\n🎵\"}"},
    {"sv_set_note_phonemes", "{\"trackIndex\":0,\"refIndex\":0,\"noteIndex\":0,\"value\":\"hh ah\"}"},
    {"sv_get_voice", "{\"trackIndex\":0}"}
};

int main(void) {
    for (size_t i = 0; i < sizeof(routes)/sizeof(*routes); ++i) {
        reset(); yyjson_doc* doc = request(routes[i].method, routes[i].params, 0, SV_OK, SV_OK, false);
        if (i == 0) assert(yyjson_get_sint(value(doc)) == -INT64_C(9007199254740993));
        if (i == 1) assert(yyjson_get_num(value(doc)) == 2);
        if (i == 5) assert(yyjson_get_num(value(doc)) == gain_value && gain_value != 3.6);
        if (i == 7 || i == 8) assert(yyjson_equals_str(value(doc), text_value));
        if (i == 9) {
            yyjson_val* result = yyjson_obj_get(yyjson_doc_get_root(doc), "result");
            assert(!yyjson_obj_get(result, "tension") && yyjson_get_num(yyjson_obj_get(result, "breathiness")) == 0.25);
        }
        yyjson_doc_free(doc); assert(dispatches == 1 && finishes == 1 && !active && writes == (i < 9));
        reset(); active = true; run(routes[i].method, routes[i].params, 0, SV_OK, SV_OK, false); assert(active && !finishes);
        reset(); enabled = false; run(routes[i].method, routes[i].params, -32000, SV_ERR_NOT_READY, SV_OK, false); assert(!roots && !writes && !finishes);
        reset(); project_ready = false; run(routes[i].method, routes[i].params, -32000, SV_ERR_NOT_READY, SV_OK, false); assert(!active && finishes == 1 && !writes);
        reset(); track_ready = false; run(routes[i].method, routes[i].params, i == 9 ? -32004 : -32000, SV_ERR_OUT_OF_PROJECT, SV_OK, false); assert(!active && finishes == 1 && !writes);
        reset(); finish_error = SV_ERR_INTERNAL; run(routes[i].method, routes[i].params, -32000, SV_ERR_INTERNAL, SV_ERR_INTERNAL, i < 9); assert(active && finishes == 1);
    }
    for (size_t i = 0; i < 9; ++i) {
        reset(); setter_error = SV_ERR_UNSUPPORTED;
        run(routes[i].method, routes[i].params, -32000, SV_ERR_UNSUPPORTED, SV_OK, true); assert(writes == 1 && finishes == 1 && !active);
        reset(); setter_error = SV_ERR_INVALID_ARG; finish_error = SV_ERR_INTERNAL; changed_on_error = true;
        run(routes[i].method, routes[i].params, -32602, SV_ERR_INVALID_ARG, SV_ERR_INTERNAL, true); assert(writes == 1 && finishes == 1 && active);
        reset(); active = true; setter_error = SV_ERR_NOT_READY;
        run(routes[i].method, routes[i].params, -32000, SV_ERR_NOT_READY, SV_OK, true); assert(active && !finishes);
    }
    const char* bad[] = {
        "{}", "{\"trackIndex\":false,\"value\":0}", "{\"trackIndex\":0.0,\"value\":0}",
        "{\"trackIndex\":0,\"value\":0,\"value\":1}", "{\"trackIndex\":0,\"track\\u0049ndex\":1,\"value\":0}",
        "{\"trackIndex\":0,\"value\":\"0\"}", "{\"nested\":{\"trackIndex\":0,\"value\":0}}",
        "{\"trackIndex\":0,\"value\":25}", "{\"trackIndex\":18446744073709551615,\"value\":0}"
    };
    for (size_t i = 0; i < sizeof(bad)/sizeof(*bad); ++i) {
        reset(); run("sv_set_mixer_gain", bad[i], -32602, SV_ERR_INVALID_ARG, SV_OK, false); assert(!dispatches && !writes && !roots);
    }
    reset(); run("sv_set_note_lyrics", "{\"trackIndex\":0,\"refIndex\":0,\"noteIndex\":0,\"noteIndex\":1,\"value\":\"x\"}", -32602, SV_ERR_INVALID_ARG, SV_OK, false); assert(!dispatches);
    reset(); run("sv_get_voice", "{\"trackIndex\":0,\"trackIndex\":1}", -32602, SV_ERR_INVALID_ARG, SV_OK, false); assert(!dispatches);
    reset(); run("sv_set_mixer_gain", "{\"trackIndex\":0,\"value\":0,\"unknown\":1,\"unknown\":2,\"refIndex\":false}", 0, SV_OK, SV_OK, false); assert(writes == 1);
    reset(); run("sv_get_voice", "{\"trackIndex\":0,\"unknown\":1,\"unknown\":2}", 0, SV_OK, SV_OK, false); assert(!writes);
    reset(); ref_ready = false; run(routes[0].method, routes[0].params, -32000, SV_ERR_OUT_OF_RANGE, SV_OK, false); assert(!active && !writes);
    reset(); group_ready = false; run(routes[7].method, routes[7].params, -32000, SV_ERR_NOT_READY, SV_OK, false); assert(!active && !writes);
    reset(); note_ready = false; run(routes[7].method, routes[7].params, -32000, SV_ERR_OUT_OF_RANGE, SV_OK, false); assert(!active && !writes);
    reset(); mixer_ready = false; run(routes[5].method, routes[5].params, -32000, SV_ERR_NOT_READY, SV_OK, false); assert(!active && !writes);
    reset(); null_text = true; run(routes[7].method, routes[7].params, -32000, SV_ERR_NOT_READY, SV_OK, true); assert(!active && writes == 1);
    reset(); invalid_number = true; run(routes[5].method, routes[5].params, -32000, SV_ERR_UNSUPPORTED, SV_OK, true); assert(!active && writes == 1);
    reset(); voice_error = SV_ERR_UNSUPPORTED; finish_error = SV_ERR_INTERNAL;
    run(routes[9].method, routes[9].params, -32006, SV_ERR_UNSUPPORTED, SV_ERR_INTERNAL, false); assert(!database_reads && active);
    reset(); database_error = SV_ERR_INTERNAL; run(routes[9].method, routes[9].params, -32000, SV_ERR_INTERNAL, SV_OK, false); assert(!active);
    reset(); cold = false; run(routes[5].method, routes[5].params, 0, SV_OK, SV_OK, false);
    assert(!active && finishes == 1); /* The C setter already closed its own session. */
    reset(); char voice_output[160];
    assert(sv_rpc_scalar("{\"id\":\"voice\",\"method\":\"sv_get_voice\",\"params\":{\"trackIndex\":0}}", "sv_get_voice", voice_output, sizeof(voice_output)));
    yyjson_doc* voice_doc = yyjson_read(voice_output, strlen(voice_output), 0); assert(voice_doc);
    yyjson_val* voice_root = yyjson_doc_get_root(voice_doc);
    assert(yyjson_equals_str(yyjson_obj_get(voice_root, "id"), "voice") &&
           yyjson_get_int(yyjson_obj_get(yyjson_obj_get(voice_root, "error"), "code")) == -32006);
    yyjson_doc_free(voice_doc); assert(!active && finishes == 1 && !writes);
    /* Full escaped ID and a worst-width success are checked before navigation.
     * At capacities unable to hold a correlated error, output is empty and the
     * public dispatcher must report failure, never malformed success JSON. */
    for (size_t i = 0; i < 9; ++i) for (size_t capacity = 0; capacity <= 160; ++capacity) {
        reset(); char input[8192]; unsigned char output[8193]; memset(output, 0x5a, sizeof(output));
        snprintf(input, sizeof(input), "{\"id\":\"long\\\"🎵012345678901234567890123456789012345678901234567890123456789\",\"method\":\"%s\",\"params\":%s}", routes[i].method, routes[i].params);
        assert(sv_rpc_scalar(input, routes[i].method, (char*)output, capacity)); assert(output[capacity] == 0x5a);
        if (!capacity || !output[0]) { assert(!writes); continue; }
        yyjson_doc* doc = yyjson_read((char*)output, strlen((char*)output), 0); assert(doc);
        yyjson_val* root = yyjson_doc_get_root(doc);
        assert(yyjson_equals_str(yyjson_obj_get(root, "id"), "long\"🎵012345678901234567890123456789012345678901234567890123456789"));
        if (yyjson_obj_get(root, "error")) { assert(!writes && !dispatches); assert(yyjson_is_str(yyjson_obj_get(yyjson_obj_get(root, "error"), "message"))); }
        else assert(writes == 1 && finishes == 1 && !active);
        yyjson_doc_free(doc);
    }
    reset(); char output[64]; memset(output, 'x', sizeof(output));
    assert(!sv_rpc_scalar("{}", "unrelated", output, sizeof(output)) && output[0] == 'x' && !dispatches);
    puts("Shared scalar/voice boundaries: sessions, params, actual readback and publication passed");
    return 0;
}
