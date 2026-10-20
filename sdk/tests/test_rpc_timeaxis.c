/* The production wire owner with controlled public-SDK stubs. These tests
 * prove admission, integer fidelity and session/error handling, not host ABI. */
#include "sv_sdk.h"
#include "../core/sv_rpc_timeaxis.h"
#include "../core/sv_bridge_json.h"
#include <limits.h>
#include <math.h>
#include <stdio.h>
#include <string.h>

static int failures, dispatches, navigation, mutations, finishes;
static bool on_main, dispatch_enabled = true, active, cold_getter = true;
static bool project_ready = true, axis_ready = true, setter_finishes;
static sv_error_t mutation_status = SV_OK, finish_status = SV_OK;
static int project_storage, axis_storage, operation, measure, numerator, denominator;
static int64_t blick;
static double bpm;
#define CHECK(x) do { if (!(x)) { fprintf(stderr, "FAIL %d: %s\n", __LINE__, #x); ++failures; } } while (0)

void bridge_dispatch_parsed(const char* op, yyjson_val* params, char* out, size_t capacity, const char* id) {
    (void)op; (void)params; (void)out; (void)capacity; (void)id; CHECK(false);
}
bool sv_run_on_main_thread(void (*callback)(void*), void* parameter) {
    ++dispatches;
    if (!dispatch_enabled) return false;
    CHECK(!on_main); on_main = true; callback(parameter); on_main = false; return true;
}
bool sv_session_is_active(void) { CHECK(on_main); return active; }
sv_error_t sv_session_finish(void) { CHECK(on_main && active); ++finishes; active = false; return finish_status; }
sv_project_t* sv_get_current_project(void) {
    CHECK(on_main); ++navigation;
    if (cold_getter) active = true;
    return project_ready ? (sv_project_t*)&project_storage : NULL;
}
sv_timeaxis_t* sv_project_get_time_axis(sv_project_t* project) {
    CHECK(on_main && project == (sv_project_t*)&project_storage); ++navigation;
    return axis_ready ? (sv_timeaxis_t*)&axis_storage : NULL;
}
static sv_error_t mutate(sv_timeaxis_t* axis, int op) {
    CHECK(on_main && axis == (sv_timeaxis_t*)&axis_storage); ++mutations; operation = op;
    if (setter_finishes) active = false;
    return mutation_status;
}
sv_error_t sv_timeaxis_add_tempo_mark(sv_timeaxis_t* axis, int64_t value, double rate) {
    blick = value; bpm = rate; return mutate(axis, 0);
}
sv_error_t sv_timeaxis_remove_tempo_mark(sv_timeaxis_t* axis, int64_t value) {
    blick = value; return mutate(axis, 1);
}
sv_error_t sv_timeaxis_add_meter_mark(sv_timeaxis_t* axis, int value, int num, int den) {
    measure = value; numerator = num; denominator = den; return mutate(axis, 2);
}
sv_error_t sv_timeaxis_remove_meter_mark(sv_timeaxis_t* axis, int value) {
    measure = value; return mutate(axis, 3);
}

static yyjson_doc* raw_request(const char* method, const char* input, size_t capacity) {
    char output[4096]; memset(output, 0x5a, sizeof(output));
    CHECK(capacity <= sizeof(output));
    CHECK(sv_rpc_timeaxis(input, method, output, capacity));
    for (size_t i = capacity; i < sizeof(output); ++i) CHECK(output[i] == 0x5a);
    CHECK(memchr(output, 0, capacity));
    yyjson_doc* doc = yyjson_read(output, strlen(output), 0); CHECK(doc != NULL); return doc;
}
static yyjson_doc* request(const char* method, const char* params) {
    char input[2048];
    snprintf(input, sizeof(input), "{\"jsonrpc\":\"2.0\",\"id\":\"quoted\\\"id\\u0000\",\"method\":\"%s\",\"params\":%s}", method, params);
    yyjson_doc* doc = raw_request(method, input, 4096);
    yyjson_val* id = yyjson_obj_get(yyjson_doc_get_root(doc), "id");
    CHECK(yyjson_equals_strn(id, "quoted\"id\0", 10));
    return doc;
}
static void success(const char* method, const char* params, int expected) {
    int previous = mutations;
    yyjson_doc* doc = request(method, params);
    yyjson_val* root = yyjson_doc_get_root(doc), *result = yyjson_obj_get(root, "result");
    CHECK(!yyjson_obj_get(root, "error") && yyjson_equals_str(yyjson_obj_get(result, "status"), "ok"));
    CHECK(mutations == previous + 1 && operation == expected); yyjson_doc_free(doc);
}
static void error(const char* method, const char* params, int expected_code, int expected_sdk) {
    yyjson_doc* doc = request(method, params);
    yyjson_val* root = yyjson_doc_get_root(doc), *value = yyjson_obj_get(root, "error");
    CHECK(!yyjson_obj_get(root, "result"));
    CHECK(yyjson_get_int(yyjson_obj_get(value, "code")) == expected_code);
    if (expected_sdk) CHECK(yyjson_get_int(yyjson_obj_get(value, "sdkCode")) == expected_sdk);
    yyjson_doc_free(doc);
}
static void reject(const char* method, const char* params) {
    int old_dispatch = dispatches, old_navigation = navigation, old_mutations = mutations, old_finishes = finishes;
    error(method, params, -32602, SV_ERR_INVALID_ARG);
    CHECK(dispatches == old_dispatch && navigation == old_navigation && mutations == old_mutations && finishes == old_finishes);
}
static void protocol_error(const char* method, const char* input, int code) {
    int previous = dispatches;
    yyjson_doc* doc = raw_request(method, input, 4096);
    yyjson_val* error = yyjson_obj_get(yyjson_doc_get_root(doc), "error");
    CHECK(yyjson_get_int(yyjson_obj_get(error, "code")) == code && dispatches == previous);
    yyjson_doc_free(doc);
}

int main(void) {
    const char* add_tempo = "sv_add_tempo_mark", *remove_tempo = "sv_remove_tempo_mark";
    const char* add_meter = "sv_add_meter_mark", *remove_meter = "sv_remove_meter_mark";
    const char* all_methods[] = {add_tempo, remove_tempo, add_meter, remove_meter};
    for (size_t i = 0; i < sizeof(all_methods)/sizeof(*all_methods); ++i) {
        reject(all_methods[i], "{}");
        /* Non-object params are owned by the shared envelope boundary. */
        error(all_methods[i], "null", -32602, 0);
        error(all_methods[i], "[]", -32602, 0);
    }
    const char* bad_blick[] = {
        "{\"bpm\":120}", "{\"blick\":null,\"bpm\":120}", "{\"blick\":true,\"bpm\":120}",
        "{\"blick\":\"0\",\"bpm\":120}", "{\"blick\":0.0,\"bpm\":120}",
        "{\"blick\":1e0,\"bpm\":120}", "{\"blick\":-0.5,\"bpm\":120}",
        "{\"blick\":9223372036854775808,\"bpm\":120}", "{\"blick\":-9223372036854775809,\"bpm\":120}",
        "{\"blick\":18446744073709551615,\"bpm\":120}", "{\"blick\":{},\"bpm\":120}",
        "{\"nested\":{\"blick\":0},\"bpm\":120}", "{\"blick\":0,\"blick\":1,\"bpm\":120}",
        "{\"blick\":0,\"bl\\u0069ck\":1,\"bpm\":120}", "{\"blick\\u0000\":0,\"bpm\":120}"
    };
    for (size_t i = 0; i < sizeof(bad_blick)/sizeof(*bad_blick); ++i) {
        reject(add_tempo, bad_blick[i]); reject(remove_tempo, bad_blick[i]);
    }
    const char* bad_bpm[] = {
        "{\"blick\":0}", "{\"blick\":0,\"bpm\":0}", "{\"blick\":0,\"bpm\":-1}",
        "{\"blick\":0,\"bpm\":false}", "{\"blick\":0,\"bpm\":\"120\"}",
        "{\"blick\":0,\"bpm\":[]}", "{\"blick\":0,\"nested\":{\"bpm\":120}}",
        "{\"blick\":0,\"bpm\":120,\"bpm\":130}"
    };
    for (size_t i = 0; i < sizeof(bad_bpm)/sizeof(*bad_bpm); ++i) reject(add_tempo, bad_bpm[i]);
    const char* bad_measure[] = {
        "{\"num\":4,\"den\":4}", "{\"measure\":-1,\"num\":4,\"den\":4}",
        "{\"measure\":0.0,\"num\":4,\"den\":4}", "{\"measure\":true,\"num\":4,\"den\":4}",
        "{\"measure\":\"0\",\"num\":4,\"den\":4}", "{\"measure\":2147483648,\"num\":4,\"den\":4}",
        "{\"measure\":18446744073709551615,\"num\":4,\"den\":4}",
        "{\"nested\":{\"measure\":0},\"num\":4,\"den\":4}",
        "{\"measure\":0,\"measure\":1,\"num\":4,\"den\":4}"
    };
    for (size_t i = 0; i < sizeof(bad_measure)/sizeof(*bad_measure); ++i) {
        reject(add_meter, bad_measure[i]); reject(remove_meter, bad_measure[i]);
    }
    const char* bad_meter[] = {
        "{\"measure\":0,\"num\":4}", "{\"measure\":0,\"den\":4}",
        "{\"measure\":0,\"num\":0,\"den\":4}", "{\"measure\":0,\"num\":4,\"den\":-1}",
        "{\"measure\":0,\"num\":4.5,\"den\":4}", "{\"measure\":0,\"num\":4,\"den\":false}",
        "{\"measure\":0,\"num\":2147483648,\"den\":4}", "{\"measure\":0,\"num\":4,\"den\":2147483648}",
        "{\"measure\":0,\"num\":4,\"num\":3,\"den\":4}", "{\"measure\":0,\"num\":4,\"den\":4,\"den\":8}"
    };
    for (size_t i = 0; i < sizeof(bad_meter)/sizeof(*bad_meter); ++i) reject(add_meter, bad_meter[i]);
    CHECK(dispatches == 0 && navigation == 0 && mutations == 0 && finishes == 0 && !active);

    protocol_error(remove_tempo, "{\"method\":\"sv_remove_tempo_mark\"}", -32602);
    protocol_error(remove_tempo, "{\"method\":\"sv_remove_tempo_mark\",\"params\":{},\"params\":{\"blick\":0}}", -32600);
    protocol_error(remove_tempo, "{\"method\":\"sv_remove_tempo_mark\",\"params\":{\"blick\":0},\"id\":1,\"id\":2}", -32600);
    protocol_error(remove_tempo, "{\"method\":\"sv_remove_tempo_mark\",\"method\":\"sv_add_tempo_mark\",\"params\":{\"blick\":0}}", -32600);
    protocol_error(remove_tempo, "{\"method\":\"sv_remove_meter_mark\",\"params\":{\"blick\":0}}", -32600);
    protocol_error(add_tempo, "{\"method\":\"sv_add_tempo_mark\",\"params\":{\"blick\":0,\"bpm\":1e999}}", -32700);
    protocol_error(remove_tempo, "{bad", -32700);

    success(add_tempo, "{\"blick\":9007199254740993,\"bpm\":137.25}", 0);
    CHECK(blick == INT64_C(9007199254740993) && bpm == 137.25 && finishes == 1 && !active);
    success(add_tempo, "{\"blick\":-9223372036854775808,\"bpm\":120}", 0);
    CHECK(blick == INT64_MIN && bpm == 120 && !active);
    success(remove_tempo, "{\"blick\":9223372036854775807}", 1); CHECK(blick == INT64_MAX);
    success(remove_tempo, "{\"nested\":{\"blick\":0},\"blick\":-1}", 1); CHECK(blick == -1);
    success(remove_tempo, "{\"bl\\u0069ck\":0}", 1); CHECK(blick == 0);
    success(add_meter, "{\"measure\":2147483647,\"num\":2147483647,\"den\":2147483647}", 2);
    CHECK(measure == INT_MAX && numerator == INT_MAX && denominator == INT_MAX);
    success(add_meter, "{\"measure\":0,\"num\":17,\"den\":3}", 2); CHECK(measure == 0 && numerator == 17 && denominator == 3);
    success(remove_meter, "{\"measure\":0}", 3); CHECK(measure == 0);
    success(remove_meter, "{\"nested\":{\"measure\":0},\"measure\":2147483647}", 3); CHECK(measure == INT_MAX);

    /* Explicit callers own their session. The RPC only closes a session its
     * cold getter opened; it must not double-finish after the C owner did. */
    active = true; int old_finishes = finishes;
    success(add_tempo, "{\"blick\":1,\"bpm\":121}", 0); CHECK(active && finishes == old_finishes);
    active = false; cold_getter = false; setter_finishes = true;
    success(remove_tempo, "{\"blick\":-1}", 1); CHECK(!active && finishes == old_finishes);
    cold_getter = true; setter_finishes = false;
    finish_status = SV_ERR_INTERNAL;
    error(add_tempo, "{\"blick\":1,\"bpm\":121}", -32000, SV_ERR_INTERNAL); CHECK(finishes == old_finishes + 1);
    mutation_status = SV_ERR_UNSUPPORTED;
    error(add_tempo, "{\"blick\":1,\"bpm\":121}", -32006, SV_ERR_UNSUPPORTED); CHECK(finishes == old_finishes + 2);
    finish_status = SV_OK;
    const sv_error_t statuses[] = {SV_ERR_INVALID_ARG, SV_ERR_OUT_OF_PROJECT, SV_ERR_OUT_OF_RANGE, SV_ERR_NULL_PTR, SV_ERR_NOT_READY};
    const int codes[] = {-32602, -32004, -32007, -32000, -32000};
    for (size_t i = 0; i < sizeof(statuses)/sizeof(*statuses); ++i) {
        mutation_status = statuses[i]; error(remove_meter, "{\"measure\":0}", codes[i], statuses[i]); CHECK(!active);
    }
    mutation_status = SV_OK;
    int old_mutations = mutations;
    project_ready = false; error(remove_tempo, "{\"blick\":0}", -32000, SV_ERR_NOT_READY);
    project_ready = true; axis_ready = false; error(remove_tempo, "{\"blick\":0}", -32000, SV_ERR_NOT_READY);
    CHECK(mutations == old_mutations && !active); axis_ready = true;
    dispatch_enabled = false; old_finishes = finishes;
    error(remove_tempo, "{\"blick\":0}", -32000, SV_ERR_NOT_READY);
    CHECK(mutations == old_mutations && finishes == old_finishes); dispatch_enabled = true;

    char small[128], before[128]; memset(small, 0x5a, sizeof(small)); memcpy(before, small, sizeof(small));
    int old_dispatches = dispatches;
    CHECK(sv_rpc_timeaxis("{}", remove_tempo, small, 20) && !memcmp(small, before, sizeof(small)));
    CHECK(!sv_rpc_timeaxis("{}", "sv_timeaxis_info", small, sizeof(small)) && !memcmp(small, before, sizeof(small)));
    const char* too_long = "{\"id\":\"012345678901234567890123456789012345678901234567890123456789012345678901234567890123456789\",\"method\":\"sv_remove_tempo_mark\",\"params\":{\"blick\":0}}";
    CHECK(sv_rpc_timeaxis(too_long, remove_tempo, small, sizeof(small)) && dispatches == old_dispatches);
    CHECK(!small[0]); /* Neither the full success nor correlated error fits. */
    printf("TimeAxis JSON boundaries: %d failures; %d legitimate SDK mutations\n", failures, mutations);
    return failures ? 1 : 0;
}
