/* Isolated cursor ownership/wire tests; no host address is called. The encoder
 * stub publishes model owners to test outer-envelope rollback separately. */
#include "sv_internal.h"
#include "../../sdk/core/sv_bridge_json.h"
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int failed, copies, releases, published, rollback_count;
static bool fail_release;
static void* current_env = (void*)1;
static uint64_t current_epoch = 1;
void bridge_dispatch_parsed(const char* op, yyjson_val* params, char* out, size_t capacity, const char* id) {
    (void)op; (void)params; (void)out; (void)capacity; (void)id;
}
typedef struct { int published; } BridgeHandleCheckpoint;
static void bridge_handles_checkpoint(BridgeHandleCheckpoint* point) { point->published = published; }
static void bridge_handles_rollback(const BridgeHandleCheckpoint* point) {
    published = point->published; ++rollback_count;
}
void* sv_session_env(void) { return current_env; }
uint64_t sv_session_callback_epoch(void) { return current_epoch; }
sv_error_t sv_thunk_native_copy(SvThunkVar* out, const SvThunkVar* source) {
    ++copies; *out = *source; return SV_OK;
}
sv_error_t sv_thunk_native_release(SvThunkVar* value) {
    if (fail_release) return SV_ERR_INTERNAL;
    ++releases; *value = (SvThunkVar){0}; return SV_OK;
}
static yyjson_mut_val* encode_value(yyjson_mut_doc* doc, const SvThunkVar* value) {
    if (value->tag == SV_THUNK_TAG_NUMBER) return yyjson_mut_sint(doc, (int32_t)value->value);
    if (value->tag == SV_THUNK_TAG_STRING) return yyjson_mut_str(doc, (const char*)value->value);
    if (value->tag == SV_THUNK_TAG_ARRAY) {
        const SvThunkVar* items; int count;
        if (!sv_thunk_array_view(value, &items, &count)) return NULL;
        yyjson_mut_val* array = yyjson_mut_arr(doc);
        for (int i = 0; i < count; ++i) {
            yyjson_mut_val* child = encode_value(doc, items + i);
            if (!child || !yyjson_mut_arr_append(array, child)) return NULL;
        }
        return array;
    }
    if (value->tag == SV_THUNK_TAG_OBJECT) {
        ++published;
        yyjson_mut_val* object = yyjson_mut_obj(doc);
        yyjson_mut_obj_add_int(doc, object, "__handle__", published);
        yyjson_mut_obj_add_str(doc, object, "padding", "abcdefghijklmnopqrstuvwxyzabcdefghijklmnopqrstuvwxyzabcdefghijklmnopqrstuvwxyz");
        return object;
    }
    return yyjson_mut_null(doc);
}
static size_t bridge_encode_result(char* out, size_t capacity, const SvThunkVar* value, const char* type) {
    (void)type;
    yyjson_mut_doc* doc = yyjson_mut_doc_new(NULL);
    yyjson_mut_val* encoded = encode_value(doc, value);
    size_t result = encoded ? bridge_write_json(out, capacity, encoded) : BRIDGE_ENCODING_ERROR;
    yyjson_mut_doc_free(doc);
    return result;
}
#include "../backend/live/sv_bridge_results.h"

#define CHECK(c) do { if (!(c)) { fprintf(stderr, "FAIL %d: %s\n", __LINE__, #c); ++failed; } } while (0)
static yyjson_doc* request(const char* op, const char* parameters, size_t capacity) {
    yyjson_doc* input = yyjson_read(parameters, strlen(parameters), 0);
    char output[4096];
    bridge_results_dispatch(op, yyjson_doc_get_root(input), output, capacity, "1");
    yyjson_doc_free(input);
    yyjson_doc* result = yyjson_read(output, strlen(output), 0);
    CHECK(result != NULL);
    return result;
}
static int error_code(yyjson_doc* doc) {
    return yyjson_get_int(yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(doc), "error"), "code"));
}
static void refuses(int token, const char* suffix) {
    char parameters[512];
    snprintf(parameters, sizeof(parameters), "{\"handle\":%d%s}", token, suffix);
    yyjson_doc* result = request("bridge.result.read", parameters, 4096);
    CHECK(error_code(result) == -32602); yyjson_doc_free(result);
}
int main(void) {
    SvThunkVar points[208], values[208][2];
    SvThunkBorrowedArray pairs[208];
    memset(pairs, 0, sizeof(pairs));
    for (int i = 0; i < 208; ++i) {
        values[i][0] = (SvThunkVar){SV_THUNK_TAG_NUMBER, (uintptr_t)i};
        values[i][1] = (SvThunkVar){SV_THUNK_TAG_NUMBER, (uintptr_t)(i + 1000)};
        pairs[i].elements = (uintptr_t)values[i]; pairs[i].count = pairs[i].capacity = 2;
        points[i] = (SvThunkVar){SV_THUNK_TAG_ARRAY, (uintptr_t)&pairs[i]};
    }
    SvThunkBorrowedArray outer = {0};
    outer.elements = (uintptr_t)points; outer.count = outer.capacity = 208;
    SvThunkVar original = {SV_THUNK_TAG_ARRAY, (uintptr_t)&outer};
    CHECK(bridge_results_available());
    int token = bridge_results_store(&original, NULL);
    CHECK(token > 0 && copies == 1);
    int decoded = 0;
    for (int offset = 0; offset < 208; offset += 32) {
        char params[128]; snprintf(params, sizeof(params), "{\"handle\":%d,\"offset\":%d}", token, offset);
        yyjson_doc* doc = request("bridge.result.read", params, 4096);
        CHECK(error_code(doc) == 0);
        yyjson_val* result = yyjson_obj_get(yyjson_doc_get_root(doc), "result");
        CHECK(yyjson_get_int(yyjson_obj_get(result, "count")) == 208);
        CHECK(yyjson_get_int(yyjson_obj_get(result, "offset")) == offset);
        yyjson_val* page = yyjson_obj_get(result, "value");
        for (size_t i = 0; i < yyjson_arr_size(page); ++i) {
            yyjson_val* pair = yyjson_arr_get(page, i);
            CHECK(yyjson_get_int(yyjson_arr_get(pair, 0)) == decoded);
            CHECK(yyjson_get_int(yyjson_arr_get(pair, 1)) == decoded + 1000); ++decoded;
        }
        yyjson_doc_free(doc);
    }
    CHECK(decoded == 208 && copies == 1 && releases == 0); /* no borrowed slice cleanup */
    char params[128];
    snprintf(params, sizeof(params), "{\"handle\":%d,\"offset\":208,\"limit\":64}", token);
    yyjson_doc* doc = request("bridge.result.read", params, 4096);
    CHECK(yyjson_arr_size(yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(doc), "result"), "value")) == 0);
    yyjson_doc_free(doc);
    refuses(token, ",\"limit\":0"); refuses(token, ",\"limit\":65");
    refuses(token, ",\"offset\":-1"); refuses(token, ",\"offset\":1.0");
    refuses(token, ",\"offset\":18446744073709551615"); refuses(token, ",\"offset\":209");
    refuses(token, ",\"path\":[true]"); refuses(token, ",\"path\":[-1]");
    refuses(token, ",\"path\":[\"\"]"); refuses(token, ",\"path\":[\"a\\u0000b\"]");
    refuses(token, ",\"path\":[0,1],\"limit\":1"); refuses(token, ",\"extra\":1");
    refuses(token, ",\"handle\":1"); refuses(token, ",\"path\":[0,0,0,0,0,0,0,0,0]");
    snprintf(params, sizeof(params), "{\"handle\":%d,\"path\":[207,1]}", token);
    doc = request("bridge.result.read", params, 4096);
    CHECK(yyjson_get_int(yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(doc), "result"), "value")) == 1207);
    yyjson_doc_free(doc);
    SvThunkEntry entries[] = {{(uintptr_t)"points", original.tag, original.value}};
    SvThunkRawWrapper dictionary = {SV_VA_WRAPPER_VT, 0, (uintptr_t)entries, 1, 1};
    SvThunkVar object = {SV_THUNK_TAG_OBJECT, (uintptr_t)&dictionary};
    int dictionary_token = bridge_results_store(&object, NULL);
    snprintf(params, sizeof(params), "{\"handle\":%d,\"path\":[\"points\",207,0]}", dictionary_token);
    doc = request("bridge.result.read", params, 4096);
    CHECK(yyjson_get_int(yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(doc), "result"), "value")) == 207);
    yyjson_doc_free(doc);
    entries[0].id = (uintptr_t)"__ptr__";
    refuses(dictionary_token, ",\"path\":[\"__ptr__\"]");
    snprintf(params, sizeof(params), "{\"handle\":%d}", dictionary_token);
    int before = rollback_count;
    doc = request("bridge.result.read", params, 128);
    CHECK(error_code(doc) != 0 && published == 0 && rollback_count > before);
    CHECK(bridge_results_lookup(dictionary_token) != NULL); yyjson_doc_free(doc);
    doc = request("bridge.result.read", params, 4096);
    CHECK(error_code(doc) == 0 && published == 1); yyjson_doc_free(doc);
    CHECK(bridge_results_free(dictionary_token) && published == 1);
    CHECK(bridge_results_free(token));
    snprintf(params, sizeof(params), "{\"handle\":%d}", token);
    doc = request("bridge.result.free", params, 4096);
    CHECK(!yyjson_get_bool(yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(doc), "result"), "freed")));
    yyjson_doc_free(doc);
    char long_text[2200]; memset(long_text, 'x', sizeof(long_text) - 1); long_text[sizeof(long_text) - 1] = 0;
    SvThunkVar text = {SV_THUNK_TAG_STRING, (uintptr_t)long_text};
    int large = bridge_results_store(&text, NULL);
    snprintf(params, sizeof(params), "{\"handle\":%d}", large);
    for (int attempt = 0; attempt < 2; ++attempt) {
        doc = request("bridge.result.read", params, 4096);
        CHECK(error_code(doc) == -32006 && bridge_results_lookup(large) != NULL);
        yyjson_doc_free(doc);
    }
    CHECK(bridge_results_free(large));
    int next = bridge_results_store(&original, "Unknown");
    CHECK(next != token && bridge_results_lookup(token) == NULL);
    ++current_epoch;
    snprintf(params, sizeof(params), "{\"handle\":%d}", next);
    doc = request("bridge.result.read", params, 4096);
    CHECK(error_code(doc) == -32004 && bridge_results_lookup(next) == NULL); yyjson_doc_free(doc);
    next = bridge_results_store(&original, NULL); current_env = (void*)2;
    CHECK(bridge_results_available() && bridge_results_lookup(next) == NULL);
    for (int i = 0; i < 64; ++i) CHECK(bridge_results_store(&original, NULL) > 0);
    CHECK(!bridge_results_available() && bridge_results_store(&original, NULL) == -1);
    fail_release = true; bridge_results_reset(); CHECK(!bridge_results_available());
    fail_release = false; bridge_results_reset(); CHECK(bridge_results_available());
    /* Exhausted generations retire slots; reset must never revive one. */
    s_results[1].token = INT_MAX;
    for (int i = 0; i < 63; ++i) CHECK(bridge_results_store(&original, NULL) > 0);
    CHECK(!bridge_results_available()); bridge_results_reset();
    CHECK(s_results[1].token == INT_MAX && bridge_results_lookup(token) == NULL);
    doc = request("bridge.result.read", "{\"handle\":1.0}", 4096);
    CHECK(error_code(doc) == -32602); yyjson_doc_free(doc);
    doc = request("bridge.result.read", "{\"handle\":true}", 4096);
    CHECK(error_code(doc) == -32602); yyjson_doc_free(doc);
    CHECK(copies == releases);
    puts(failed ? "bridge results FAILED" : "bridge results passed");
    return failed ? 1 : 0;
}
