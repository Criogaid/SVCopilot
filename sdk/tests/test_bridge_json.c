/* Offline bridge boundary tests. No host process or live addresses are called. */
#include "sv_internal.h"
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "../third_party/yyjson/yyjson.h"
#define sv_thunk_invoke unused_live_invoke
#include "../backend/live/sv_thunk.c"
#undef sv_thunk_invoke
#include "../backend/live/bridge.c"

void* g_sessionEnv;
static int invoked;
static SvThunkVar captured[8];
static SvThunkVar returned;
static bool echo_argument;
static int failed;
#define CHECK(condition) do { if (!(condition)) { \
    fprintf(stderr, "FAIL line %d: %s\n", __LINE__, #condition); failed++; \
} } while (0)

void* sv_session_env(void) { return NULL; }
sv_error_t sv_session_begin(void) { return SV_ERR_NOT_READY; }
sv_error_t sv_session_wire(void) { return SV_ERR_NOT_READY; }
bool sv_run_on_main_thread(void (*cb)(void*), void* param) { cb(param); return true; }
sv_error_t sv_thunk_invoke(const void* table, const SvThunkVar* self,
                           const SvThunkVar* args, int argc, SvThunkVar* result) {
    (void)table; (void)self;
    invoked++;
    memcpy(captured, args, (size_t)argc * sizeof(*args));
    *result = echo_argument && argc ? args[0] : returned;
    return SV_OK;
}

static yyjson_doc* call(const char* params) {
    char request[8192];
    char response[65536];
    snprintf(request, sizeof(request),
             "{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"bridge.call\",\"params\":%s}", params);
    invoked = 0;
    bridge_dispatch("call", request, response, sizeof(response));
    yyjson_doc* doc = yyjson_read(response, strlen(response), 0);
    CHECK(doc != NULL);
    return doc;
}

static void reject(const char* params) {
    yyjson_doc* doc = call(params);
    CHECK(invoked == 0);
    CHECK(yyjson_is_obj(yyjson_obj_get(yyjson_doc_get_root(doc), "error")));
    yyjson_doc_free(doc);
}

static void roundtrip(const char* json_string, const char* expected) {
    char params[4096];
    snprintf(params, sizeof(params),
             "{\"handle\":1,\"method\":\"setLyrics\",\"args\":[%s]}", json_string);
    echo_argument = true;
    yyjson_doc* doc = call(params);
    yyjson_val* value = yyjson_obj_get(yyjson_doc_get_root(doc), "result");
    CHECK(invoked == 1);
    CHECK(yyjson_equals_str(value, expected));
    yyjson_doc_free(doc);
    echo_argument = false;
}

static void test_strings(void) {
    char text[301];
    char params[1024];
    memset(text, 'x', sizeof(text) - 1); text[300] = 0;
    snprintf(params, sizeof(params),
             "{\"handle\":1,\"method\":\"setLyrics\",\"args\":[\"%s\"]}", text);
    reject(params);
    reject("{\"handle\":1,\"method\":\"getLyrics\\u0000ignored\",\"args\":[]}");
    reject("{\"handle\":1,\"method\":\"setLyrics\",\"args\":[\"a\\u0000b\"]}");
    roundtrip("\"He said \\\"hi\\\" \\\\ ok\\n\\r\\t\\b\\f\"", "He said \"hi\" \\ ok\n\r\t\b\f");
    roundtrip("\"\\u4f60\\u597d\"", "\xe4\xbd\xa0\xe5\xa5\xbd");
    roundtrip("\"\\ud83c\\udfb5\"", "\xf0\x9f\x8e\xb5");
    reject("{\"handle\":1,\"method\":\"setLyrics\",\"args\":[\"\\ud83c\"]}");
    text[255] = 0;
    char quoted[258]; snprintf(quoted, sizeof(quoted), "\"%s\"", text);
    roundtrip(quoted, text);
    for (int i = 0; i < 85; i++) memcpy(text + i * 3, "\xe4\xbd\xa0", 3);
    text[255] = 0;
    snprintf(quoted, sizeof(quoted), "\"%s\"", text);
    roundtrip(quoted, text);
}

static void test_argument_scope(void) {
    yyjson_doc* doc = call("{\"handle\":1,\"method\":\"setTimeRange\",\"args\":[{\"__handle__\":1},{\"__handle__\":2}]}");
    CHECK(invoked == 1);
    CHECK(captured[0].value == s_handles[1].value);
    CHECK(captured[1].value == s_handles[2].value);
    yyjson_doc_free(doc);
    reject("{\"handle\":1,\"method\":\"setTimeRange\",\"args\":[{},{\"__handle__\":2}]}");
    reject("{\"handle\":1,\"method\":\"setPitch\",\"args\":[{},60]}");
    reject("{\"handle\":1,\"method\":\"getPitch\",\"args\":{}}");
    reject("{\"handle\":1,\"method\":\"setPitch\",\"args\":[{\"__handle__\":1.5}]}");
    reject("{\"handle\":1,\"method\":\"setPitch\",\"args\":[{\"__handle__\":\"1\"}]}");
}

static void test_invalid_json(void) {
    const char* tokens[] = {"60oops", "trueX", "1 2", "1,", "NaN", "Infinity", "1e999", "0x10"};
    char params[256];
    for (size_t i = 0; i < sizeof(tokens) / sizeof(tokens[0]); i++) {
        snprintf(params, sizeof(params),
                 "{\"handle\":1,\"method\":\"setPitch\",\"args\":[%s]}", tokens[i]);
        reject(params);
    }
    yyjson_doc* doc = call("{\"handle\":1,\"method\":\"missing\\nmethod\",\"args\":[]}");
    CHECK(invoked == 0);
    yyjson_val* error = yyjson_obj_get(yyjson_doc_get_root(doc), "error");
    CHECK(yyjson_get_int(yyjson_obj_get(error, "code")) == -32601);
    yyjson_doc_free(doc);
}

static void test_arrays(void) {
    SvThunkVar values[513];
    for (int i = 0; i < 513; i++) sv_thunk_var_number(&values[i], 0);
    struct ArrayFixture {
        uintptr_t header[2];
        SvThunkVar* elements;
        int32_t capacity, count;
    } fixture = {{0}, values, 513, 512};
    _Static_assert(offsetof(struct ArrayFixture, elements) == 0x10, "array elements layout");
    _Static_assert(offsetof(struct ArrayFixture, count) == 0x1c, "array count layout");
    returned = (SvThunkVar){SV_THUNK_TAG_ARRAY, (uintptr_t)&fixture};
    yyjson_doc* doc = call("{\"handle\":1,\"method\":\"getScriptDataKeys\",\"args\":[]}");
    CHECK(yyjson_arr_size(yyjson_obj_get(yyjson_doc_get_root(doc), "result")) == 512);
    yyjson_doc_free(doc);
    fixture.count = 513;
    doc = call("{\"handle\":1,\"method\":\"getScriptDataKeys\",\"args\":[]}");
    yyjson_val* error = yyjson_obj_get(yyjson_doc_get_root(doc), "error");
    CHECK(yyjson_get_int(yyjson_obj_get(error, "code")) == -32006);
    yyjson_doc_free(doc);
    char large[16341]; memset(large, 'x', sizeof(large) - 1); large[16340] = 0;
    values[0] = (SvThunkVar){SV_THUNK_TAG_STRING, (uintptr_t)large};
    fixture.count = 2;
    doc = call("{\"handle\":1,\"method\":\"getScriptDataKeys\",\"args\":[]}");
    error = yyjson_obj_get(yyjson_doc_get_root(doc), "error");
    CHECK(yyjson_get_int(yyjson_obj_get(error, "code")) == -32006);
    yyjson_doc_free(doc);
    /* Expansion, not source length, decides the byte limit. */
    char escaped[BRIDGE_RESULT_MAX_BYTES / 2 + 1];
    memset(escaped, '"', sizeof(escaped) - 1); escaped[sizeof(escaped) - 1] = 0;
    returned = (SvThunkVar){SV_THUNK_TAG_STRING, (uintptr_t)escaped};
    doc = call("{\"handle\":1,\"method\":\"getLyrics\",\"args\":[]}");
    error = yyjson_obj_get(yyjson_doc_get_root(doc), "error");
    CHECK(yyjson_get_int(yyjson_obj_get(error, "code")) == -32006);
    yyjson_doc_free(doc);
    escaped[sizeof(escaped) - 2] = 0;
    doc = call("{\"handle\":1,\"method\":\"getLyrics\",\"args\":[]}");
    CHECK(yyjson_equals_str(yyjson_obj_get(yyjson_doc_get_root(doc), "result"), escaped));
    yyjson_doc_free(doc);
    returned = (SvThunkVar){SV_THUNK_TAG_VOID, 0};
}

static void test_envelope(void) {
    char response[4096];
    bridge_dispatch("index", "{\"id\":\"a\\\"b\\n\",\"params\":{\"field\":\"QUARTER\"}}", response, sizeof(response));
    yyjson_doc* doc = yyjson_read(response, strlen(response), 0);
    CHECK(doc != NULL);
    CHECK(yyjson_equals_str(yyjson_obj_get(yyjson_doc_get_root(doc), "id"), "a\"b\n"));
    CHECK(yyjson_get_int(yyjson_obj_get(yyjson_doc_get_root(doc), "result")) == 705600000);
    yyjson_doc_free(doc);
    bridge_dispatch("index", "{\"params\":{\"extra\":\"QUARTER\",\"field\":\"bad\"}}", response, sizeof(response));
    doc = yyjson_read(response, strlen(response), 0);
    CHECK(yyjson_is_obj(yyjson_obj_get(yyjson_doc_get_root(doc), "error")));
    yyjson_doc_free(doc);
    reject("{\"handle\":1,\"method\":\"setLyrics\",\"args\":[\"\xc0\xaf\"]}");
    echo_argument = true;
    doc = call("{\"handle\":1,\"method\":\"setOnset\",\"args\":[2822400000]}");
    CHECK(invoked == 1);
    CHECK(yyjson_get_num(yyjson_obj_get(yyjson_doc_get_root(doc), "result")) == 2822400000.0);
    yyjson_doc_free(doc);
    echo_argument = false;
}

int main(void) {
    CHECK(bridge_handle_new(0x123450, "Note") == 1);
    CHECK(bridge_handle_new(0x234560, "NoteGroupReference") == 2);
    returned = (SvThunkVar){SV_THUNK_TAG_VOID, 0};
    test_strings();
    test_argument_scope();
    test_invalid_json();
    test_arrays();
    test_envelope();
    for (int truth = 0; truth <= 1; truth++) {
        returned = (SvThunkVar){SV_THUNK_TAG_BOOL, (uintptr_t)(0x100 | truth)};
        yyjson_doc* doc = call("{\"handle\":2,\"method\":\"isMain\",\"args\":[]}");
        yyjson_val* value = yyjson_obj_get(yyjson_doc_get_root(doc), "result");
        CHECK(yyjson_is_bool(value));
        CHECK(yyjson_get_bool(value) == (truth != 0));
        yyjson_doc_free(doc);
    }
    printf("Bridge JSON: %d failures\n", failed);
    return failed ? 1 : 0;
}
