/* Real name route with controlled C results, lazy roots and borrowed text. */
#include "sv_sdk.h"
#include "../core/sv_bridge_json.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static bool on_main, active, dispatch_enabled, lazy_root, project_ready, track_ready, null_name;
static int dispatches, setters, finishes;
static sv_error_t set_status, finish_status;
static char stored[1024], borrowed[1024];
void bridge_dispatch_parsed(const char* op, yyjson_val* params, char* out, size_t capacity, const char* id) {
    (void)op; (void)params; (void)out; (void)capacity; (void)id; assert(false);
}
bool sv_run_on_main_thread(void (*callback)(void*), void* parameter) {
    ++dispatches;
    if (!dispatch_enabled) return false;
    assert(!on_main); on_main = true; callback(parameter); on_main = false; return true;
}
bool sv_session_is_active(void) { assert(on_main); return active; }
sv_error_t sv_session_finish(void) {
    assert(on_main && active); ++finishes; strcpy(borrowed, "poisoned at finish");
    if (finish_status == SV_OK) active = false;
    return finish_status;
}
sv_project_t* sv_get_current_project(void) {
    assert(on_main); if (lazy_root) active = true;
    return project_ready ? (sv_project_t*)(uintptr_t)1 : NULL;
}
sv_track_t* sv_project_get_track(sv_project_t* project, int index) {
    assert(on_main && project == (sv_project_t*)(uintptr_t)1);
    return track_ready && index == 0 ? (sv_track_t*)(uintptr_t)2 : NULL;
}
sv_error_t sv_track_set_name(sv_track_t* track, const char* name) {
    assert(on_main && track == (sv_track_t*)(uintptr_t)2); ++setters;
    if (set_status == SV_OK) strcpy(stored, name);
    return set_status;
}
const char* sv_track_get_name(sv_track_t* track) {
    assert(on_main && track == (sv_track_t*)(uintptr_t)2);
    strcpy(borrowed, stored); return null_name ? NULL : borrowed;
}
#include "../backend/live/sv_rpc_track_name.h"

static void reset(void) {
    on_main = active = null_name = false;
    dispatch_enabled = lazy_root = project_ready = track_ready = true;
    dispatches = setters = finishes = 0; set_status = finish_status = SV_OK;
    strcpy(stored, "Original");
}
static yyjson_doc* invoke(bool setter, const char* params, const char* id, size_t capacity) {
    char input[4096], output[4096];
    memset(output, 0xA5, sizeof(output));
    snprintf(input, sizeof(input), "{\"jsonrpc\":\"2.0\",\"id\":%s,\"method\":\"%s\",\"params\":%s}",
             id, setter ? "sv_set_track_name" : "sv_get_track_name", params);
    track_name_rpc(input, setter, output, capacity);
    for (size_t i = capacity; i < sizeof(output); ++i) assert((unsigned char)output[i] == 0xA5);
    return output[0] ? yyjson_read(output, strlen(output), 0) : NULL;
}
static void error(bool setter, const char* params, int code, sv_error_t sdk) {
    yyjson_doc* doc = invoke(setter, params, "\"quoted\\\"id\"", 4096); assert(doc);
    yyjson_val* root = yyjson_doc_get_root(doc), *value = yyjson_obj_get(root, "error");
    assert(yyjson_equals_str(yyjson_obj_get(root, "id"), "quoted\"id"));
    assert(yyjson_get_int(yyjson_obj_get(value, "code")) == code);
    assert(yyjson_get_int(yyjson_obj_get(value, "sdkCode")) == (int)sdk);
    assert(yyjson_is_str(yyjson_obj_get(value, "message")));
    assert(!yyjson_obj_get(root, "result")); yyjson_doc_free(doc);
}
int main(void) {
    reset();
    const char* invalid[] = {
        "{}", "{\"trackIndex\":false}", "{\"trackIndex\":0.0}", "{\"trackIndex\":-1}",
        "{\"trackIndex\":18446744073709551615}", "{\"nested\":{\"trackIndex\":0}}",
        "{\"trackIndex\":0,\"trackIndex\":0,\"name\":\"Bad\"}",
        "{\"trackIndex\":0,\"name\":\"A\",\"name\":\"B\"}",
        "{\"trackIndex\":0,\"name\":false}", "{\"trackIndex\":0,\"name\":\"a\\u0000b\"}"
    };
    for (size_t i = 0; i < sizeof(invalid)/sizeof(*invalid); ++i)
        error(true, invalid[i], -32602, SV_ERR_INVALID_ARG);
    assert(!dispatches && !setters && !finishes && !strcmp(stored, "Original"));
    error(false, "{\"trackIndex\":0,\"trackIndex\":0}", -32602, SV_ERR_INVALID_ARG);
    assert(!dispatches);

    yyjson_doc* doc = invoke(true, "{\"trackIndex\":0,\"name\":\"声部 \\\"\\n🎵\",\"extra\":1,\"extra\":2}",
                              "9007199254740993", 4096); assert(doc);
    yyjson_val* root = yyjson_doc_get_root(doc);
    assert(yyjson_get_uint(yyjson_obj_get(root, "id")) == UINT64_C(9007199254740993));
    assert(yyjson_equals_str(yyjson_obj_get(yyjson_obj_get(root, "result"), "name"), "声部 \"\n🎵"));
    assert(!strcmp(stored, "声部 \"\n🎵") && setters == 1 && finishes == 1 && !active);
    yyjson_doc_free(doc);
    doc = invoke(false, "{\"trackIndex\":0}", "null", 4096); assert(doc);
    assert(yyjson_equals_str(yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(doc), "result"), "name"), stored));
    yyjson_doc_free(doc); assert(finishes == 2 && !active);

    reset(); active = true;
    doc = invoke(true, "{\"trackIndex\":0,\"name\":\"Caller\"}", "1", 4096); assert(doc);
    yyjson_doc_free(doc); assert(active && !finishes && setters == 1);
    error(false, "{\"trackIndex\":1}", -32004, SV_ERR_OUT_OF_PROJECT); assert(active && !finishes);

    reset(); project_ready = false;
    error(false, "{\"trackIndex\":0}", -32000, SV_ERR_NOT_READY); assert(!active && finishes == 1);
    reset(); error(true, "{\"trackIndex\":1,\"name\":\"Bad\"}", -32004, SV_ERR_OUT_OF_PROJECT);
    assert(!active && finishes == 1 && !setters);
    reset(); set_status = SV_ERR_UNSUPPORTED;
    error(true, "{\"trackIndex\":0,\"name\":\"Bad\"}", -32006, SV_ERR_UNSUPPORTED);
    assert(!active && finishes == 1 && setters == 1 && !strcmp(stored, "Original"));
    reset(); null_name = true;
    error(false, "{\"trackIndex\":0}", -32000, SV_ERR_INTERNAL); assert(finishes == 1 && !active);
    reset(); memset(stored, 'a', 256); stored[256] = 0;
    error(false, "{\"trackIndex\":0}", -32006, SV_ERR_OUT_OF_RANGE); assert(finishes == 1 && !active);

    reset(); finish_status = SV_ERR_INTERNAL;
    doc = invoke(true, "{\"trackIndex\":0,\"name\":\"Written\"}", "1", 4096); assert(doc);
    yyjson_val* failure = yyjson_obj_get(yyjson_doc_get_root(doc), "error");
    assert(yyjson_get_int(yyjson_obj_get(failure, "cleanupCode")) == SV_ERR_INTERNAL);
    assert(yyjson_get_bool(yyjson_obj_get(failure, "mutationMayHaveOccurred")) && !strcmp(stored, "Written"));
    yyjson_doc_free(doc); assert(finishes == 1 && active);
    reset(); set_status = SV_ERR_INVALID_ARG; finish_status = SV_ERR_INTERNAL;
    doc = invoke(true, "{\"trackIndex\":0,\"name\":\"Bad\"}", "1", 4096); assert(doc);
    failure = yyjson_obj_get(yyjson_doc_get_root(doc), "error");
    assert(yyjson_get_int(yyjson_obj_get(failure, "sdkCode")) == SV_ERR_INVALID_ARG &&
           yyjson_get_int(yyjson_obj_get(failure, "cleanupCode")) == SV_ERR_INTERNAL);
    yyjson_doc_free(doc);
    reset(); dispatch_enabled = false;
    error(false, "{\"trackIndex\":0}", -32000, SV_ERR_NOT_READY); assert(!setters && !finishes);

    reset(); char params[512], name[256]; memset(name, '\n', 255); name[255] = 0;
    /* Highly escaped names use real encoded width, not UTF-8 byte count. */
    yyjson_mut_doc* argument = yyjson_mut_doc_new(NULL);
    yyjson_mut_val* object = yyjson_mut_obj(argument);
    yyjson_mut_obj_add_int(argument, object, "trackIndex", 0);
    yyjson_mut_obj_add_str(argument, object, "name", name);
    char* encoded = yyjson_mut_val_write(object, 0, NULL); assert(encoded);
    doc = invoke(true, encoded, "1", 100); assert(doc);
    assert(yyjson_get_int(yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(doc), "error"), "code")) == -32006);
    yyjson_doc_free(doc); assert(!dispatches && !setters && !active);
    free(encoded); yyjson_mut_doc_free(argument);
    char long_id[512]; long_id[0] = '"'; memset(long_id + 1, 'x', 450); strcpy(long_id + 451, "\"");
    snprintf(params, sizeof(params), "{\"trackIndex\":0,\"name\":\"Never\"}");
    assert(!invoke(true, params, long_id, 100)); assert(!dispatches && !setters);
    puts("Track name strict JSON/full response/session/borrowed text: passed");
    return 0;
}
