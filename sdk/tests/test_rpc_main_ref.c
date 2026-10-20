/* Actual compatibility-route header and extracted production JSON helpers.
 * Stub successes test result propagation, not attached-Track host support. */
#include "sv_sdk.h"
#include "../core/sv_bridge_json.h"
#include <assert.h>
#include <limits.h>
#include <stdio.h>
#include <string.h>

static int main_ref_rpc(const char*, char*, size_t, const char*);
static bool on_main, enabled, active, lazy_root, no_project, no_track, add_activates, interleave;
static int dispatches, navigation, adds, reads, finishes, boundaries, selected[4], selected_count;
static int add_result, group_count;
static sv_error_t finish_error;
static char nested_output[1024];

void bridge_dispatch_parsed(const char* op, yyjson_val* params, char* out, size_t capacity, const char* id) {
    (void)op; (void)params; (void)out; (void)capacity; (void)id; assert(false);
}
bool sv_run_on_main_thread(void (*callback)(void*), void* parameter) {
    ++dispatches;
    if (!enabled) return false;
    assert(!on_main);
    if (interleave) {
        interleave = false;
        assert(main_ref_rpc("{\"params\":{\"trackIndex\":1}}", nested_output, sizeof(nested_output), "2") == 0);
    }
    on_main = true; callback(parameter); on_main = false; return true;
}
bool sv_session_is_active(void) { assert(on_main); return active; }
sv_error_t sv_session_finish(void) {
    assert(on_main && active); ++finishes;
    if (finish_error == SV_OK) active = false;
    return finish_error;
}
sv_project_t* sv_get_current_project(void) {
    assert(on_main); ++navigation;
    if (lazy_root) active = true;
    return no_project ? NULL : (sv_project_t*)(uintptr_t)1;
}
sv_track_t* sv_project_get_track(sv_project_t* project, int index) {
    assert(on_main && project && selected_count < 4); selected[selected_count++] = index;
    return !no_track && index < 2 ? (sv_track_t*)(uintptr_t)(index + 2) : NULL;
}
int sv_track_add_main_group_ref(sv_track_t* track) {
    assert(on_main && track); ++adds;
    if (add_activates) active = true;
    return add_result;
}
int sv_track_get_num_groups(sv_track_t* track) { assert(on_main && track); ++reads; return group_count; }
sv_error_t sv_project_new_undo_record(sv_project_t* project) {
    assert(on_main && project); ++boundaries; return SV_OK;
}

#include "main_ref_helpers_under_test.c"
#include "../backend/live/sv_rpc_main_ref.h"

static void reset(void) {
    on_main = active = lazy_root = no_project = no_track = add_activates = interleave = false;
    enabled = true; dispatches = navigation = adds = reads = finishes = boundaries = selected_count = 0;
    memset(selected, 0, sizeof(selected)); memset(nested_output, 0, sizeof(nested_output));
    add_result = SV_ERR_INVALID_ARG; group_count = 3; finish_error = SV_OK;
}
static yyjson_doc* request(const char* params, int code, sv_error_t sdk, sv_error_t cleanup, bool attempted) {
    char input[2048], output[2049]; memset(output, 0x5a, sizeof(output));
    if (params) snprintf(input, sizeof(input), "{\"params\":%s}", params);
    else strcpy(input, "{}");
    assert(main_ref_rpc(input, output, 2048, "\"R\\\"🎵\"") == 0);
    assert(output[2048] == 0x5a && memchr(output, 0, 2048));
    yyjson_doc* doc = yyjson_read(output, strlen(output), 0); assert(doc);
    yyjson_val* root = yyjson_doc_get_root(doc), *error = yyjson_obj_get(root, "error");
    assert(yyjson_equals_str(yyjson_obj_get(root, "id"), "R\"🎵"));
    if (code) {
        assert(!yyjson_obj_get(root, "result") && error);
        if (yyjson_get_int(yyjson_obj_get(error, "code")) != code) fprintf(stderr, "%s\n", output);
        assert(yyjson_get_int(yyjson_obj_get(error, "code")) == code);
        assert(yyjson_get_int(yyjson_obj_get(error, "sdkCode")) == sdk);
        assert(yyjson_get_int(yyjson_obj_get(error, "cleanupCode")) == cleanup);
        assert(yyjson_get_bool(yyjson_obj_get(error, "mutationMayHaveOccurred")) == attempted);
    } else {
        yyjson_val* result = yyjson_obj_get(root, "result");
        assert(!error && yyjson_equals_str(yyjson_obj_get(result, "status"), "ok"));
        assert(yyjson_get_int(yyjson_obj_get(result, "refIndex")) == add_result);
        assert(yyjson_get_int(yyjson_obj_get(result, "refsCount")) == group_count);
    }
    assert(!boundaries);
    return doc;
}
static void run(const char* params, int code, sv_error_t sdk, sv_error_t cleanup, bool attempted) {
    yyjson_doc_free(request(params, code, sdk, cleanup, attempted));
}
int main(void) {
    const char* bad[] = {"null", "[]", "false", "{\"trackIndex\":null}", "{\"trackIndex\":false}",
        "{\"trackIndex\":\"0\"}", "{\"trackIndex\":0.0}", "{\"trackIndex\":-1}",
        "{\"trackIndex\":2147483648}", "{\"trackIndex\":18446744073709551615}",
        "{\"trackIndex\":0,\"trackIndex\":1}", "{\"trackIndex\":0,\"track\\u0049ndex\":1}",
        "{\"trackIndex\":{\"trackIndex\":0}}"};
    for (size_t i = 0; i < sizeof(bad)/sizeof(*bad); ++i) {
        reset(); yyjson_doc* doc = request(bad[i], -32602, SV_ERR_INVALID_ARG, SV_OK, false);
        const char* message = yyjson_get_str(yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(doc), "error"), "message"));
        assert(message && !strstr(message, "detached")); yyjson_doc_free(doc);
        assert(!dispatches && !navigation && !adds && !reads && !finishes);
    }
    /* Actual project callers reach the real C attached refusal. No fake
     * success, extra factory or post-operation undo boundary is substituted. */
    reset(); lazy_root = true;
    yyjson_doc* doc = request("{}", -32602, SV_ERR_INVALID_ARG, SV_OK, true);
    const char* message = yyjson_get_str(yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(doc), "error"), "message"));
    assert(strstr(message, "detached") && strstr(message, "already has")); yyjson_doc_free(doc);
    assert(dispatches == 1 && selected[0] == 0 && adds == 1 && !reads && finishes == 1 && !active);
    reset(); run(NULL, -32602, SV_ERR_INVALID_ARG, SV_OK, true); assert(selected[0] == 0);
    reset(); run("{\"unknown\":1,\"unknown\":2,\"nested\":{\"trackIndex\":1}}", -32602, SV_ERR_INVALID_ARG, SV_OK, true);
    assert(selected[0] == 0);
    reset(); run("{\"trackIndex\":1,\"nested\":{\"trackIndex\":0}}", -32602, SV_ERR_INVALID_ARG, SV_OK, true);
    assert(selected[0] == 1);
    reset(); lazy_root = no_project = true;
    run("{}", -32000, SV_ERR_NOT_READY, SV_OK, false); assert(!adds && !reads && finishes == 1 && !active);
    reset(); lazy_root = no_track = true;
    run("{}", -32602, SV_ERR_OUT_OF_PROJECT, SV_OK, false); assert(!adds && finishes == 1 && !active);
    reset(); run("{\"trackIndex\":2147483647}", -32602, SV_ERR_OUT_OF_PROJECT, SV_OK, false);
    assert(selected[0] == INT_MAX && !adds);
    reset(); enabled = false;
    run("{}", -32000, SV_ERR_NOT_READY, SV_OK, false); assert(!navigation && !adds && !finishes);
    const sv_error_t errors[] = {SV_ERR_NOT_INITIALIZED, SV_ERR_NULL_PTR, SV_ERR_OUT_OF_PROJECT,
        SV_ERR_NOT_READY, SV_ERR_UNSUPPORTED, SV_ERR_OUT_OF_RANGE, SV_ERR_INTERNAL};
    const int codes[] = {-32000, -32602, -32602, -32000, -32006, -32602, -32000};
    for (size_t i = 0; i < sizeof(errors)/sizeof(*errors); ++i) {
        reset(); add_result = errors[i]; add_activates = true;
        doc = request("{}", codes[i], errors[i], SV_OK, true);
        message = yyjson_get_str(yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(doc), "error"), "message"));
        assert(message && !strstr(message, "detached")); yyjson_doc_free(doc);
        assert(adds == 1 && !reads && finishes == 1 && !active);
    }
    reset(); add_activates = true; finish_error = SV_ERR_INTERNAL;
    run("{}", -32602, SV_ERR_INVALID_ARG, SV_ERR_INTERNAL, true); assert(active && finishes == 1);
    reset(); lazy_root = no_track = true; finish_error = SV_ERR_NOT_READY;
    run("{}", -32602, SV_ERR_OUT_OF_PROJECT, SV_ERR_NOT_READY, false); assert(active && !adds);
    reset(); active = true;
    run("{}", -32602, SV_ERR_INVALID_ARG, SV_OK, true); assert(active && !finishes);
    reset(); active = no_project = true;
    run("{}", -32000, SV_ERR_NOT_READY, SV_OK, false); assert(active && !adds && !finishes);
    reset(); active = no_track = true;
    run("{}", -32602, SV_ERR_OUT_OF_PROJECT, SV_OK, false); assert(active && !adds && !finishes);

    /* Controlled future/legal C results propagate without changing the real
     * detached-only owner. Readback and finish failures still reject success. */
    reset(); add_result = 1; add_activates = true;
    run("{}", 0, SV_OK, SV_OK, true); assert(reads == 1 && finishes == 1 && !active);
    reset(); add_result = 0; group_count = 1;
    run("{}", 0, SV_OK, SV_OK, true); assert(reads == 1);
    reset(); add_result = 1; group_count = 1; add_activates = true;
    run("{}", -32000, SV_ERR_INTERNAL, SV_OK, true); assert(!active && reads == 1);
    reset(); add_result = 1; add_activates = true; finish_error = SV_ERR_NOT_READY;
    run("{}", -32000, SV_ERR_NOT_READY, SV_ERR_NOT_READY, true); assert(active && reads == 1);
    reset(); add_result = 1; add_activates = true; finish_error = SV_ERR_INVALID_ARG;
    doc = request("{}", -32602, SV_ERR_INVALID_ARG, SV_ERR_INVALID_ARG, true);
    message = yyjson_get_str(yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(doc), "error"), "message"));
    assert(strstr(message, "finish") && !strstr(message, "detached")); yyjson_doc_free(doc);
    reset(); active = true; add_result = 1;
    run("{}", 0, SV_OK, SV_OK, true); assert(active && !finishes);

    /* A second request arriving before the queued callback must not replace
     * the first request's track index, as the old global slot could do. */
    reset(); interleave = lazy_root = true;
    run("{\"trackIndex\":0}", -32602, SV_ERR_INVALID_ARG, SV_OK, true);
    assert(dispatches == 2 && selected_count == 2 && selected[0] == 1 && selected[1] == 0);
    assert(adds == 2 && finishes == 2 && !active);
    doc = yyjson_read(nested_output, strlen(nested_output), 0); assert(doc);
    assert(yyjson_get_int(yyjson_obj_get(yyjson_doc_get_root(doc), "id")) == 2); yyjson_doc_free(doc);

    for (int long_id = 0; long_id < 2; ++long_id) {
        reset(); char output[257], id[242]; memset(output, 0x5a, sizeof(output));
        memset(id, 'x', sizeof(id)); id[0] = '"'; id[sizeof(id)-2] = '"'; id[sizeof(id)-1] = 0;
        const char widest[] = "{\"jsonrpc\":\"2.0\",\"id\":1,\"result\":{\"status\":\"ok\",\"refIndex\":2147483647,\"refsCount\":2147483647}}";
        size_t capacity = long_id ? 256 : sizeof(widest) - 1;
        assert(main_ref_rpc("{}", output, capacity, long_id ? id : "1") == 0);
        assert((unsigned char)output[capacity] == 0x5a && memchr(output, 0, capacity));
        doc = yyjson_read(output, strlen(output), 0); assert(doc);
        assert(yyjson_obj_get(yyjson_doc_get_root(doc), "error") && !yyjson_obj_get(yyjson_doc_get_root(doc), "result"));
        yyjson_doc_free(doc); assert(!dispatches && !navigation && !adds && !finishes);
    }
    puts("Legacy main-ref RPC strict input/request ownership/session/error contract: passed");
    return 0;
}
