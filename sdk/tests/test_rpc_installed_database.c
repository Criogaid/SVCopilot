/* Production shared endpoint with controlled public C operations. No host ABI. */
#include "sv_sdk.h"
#include "../core/sv_bridge_json.h"
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int failures, dispatches, queries, roots, tracks, begins, writes, reads, finishes, records, extra_undo;
static bool on_main, active, enabled, cold, project_ready, track_ready, query_activates, locked;
static bool mutate_before_error, different_readback;
static sv_error_t query_error, begin_error, write_error, read_error, finish_error;
static sv_database_desc_t selected, model, setter_input;
static char last_name[64], last_version[32];
static int last_track;
static unsigned char output[8193];
static int public_result;
static size_t output_length;
#define CHECK(value) do { if (!(value)) { fprintf(stderr, "FAIL %d: %s\n", __LINE__, #value); ++failures; } } while (0)
static sv_project_t* project(void) { return (sv_project_t*)(uintptr_t)1; }
static sv_track_t* track(void) { return (sv_track_t*)(uintptr_t)2; }

void bridge_dispatch_parsed(const char* op, yyjson_val* params, char* out, size_t capacity, const char* id) {
    (void)op; (void)params; (void)out; (void)capacity; (void)id; CHECK(false);
}
bool sv_run_on_main_thread(void (*callback)(void*), void* parameter) {
    ++dispatches; if (!enabled) return false;
    CHECK(!on_main); on_main = true; callback(parameter); on_main = false; return true;
}
bool sv_session_is_active(void) { CHECK(on_main); return active; }
sv_error_t sv_session_begin(void) { CHECK(on_main && !active); ++begins; if (!begin_error) active = true; return begin_error; }
sv_error_t sv_session_finish(void) { CHECK(on_main && active); ++finishes; if (!finish_error) active = false; return finish_error; }
sv_error_t sv_singers_get_installed_database(const char* name, const char* version, sv_database_desc_t* out) {
    CHECK(on_main && !locked); ++queries; locked = true;
    strcpy(last_name, name); strcpy(last_version, version);
    if (query_activates) active = true;
    if (!query_error) *out = selected;
    locked = false; return query_error;
}
sv_project_t* sv_get_current_project(void) {
    CHECK(on_main && !locked && queries == 1); ++roots;
    if (cold) active = true;
    return project_ready ? project() : NULL;
}
sv_track_t* sv_project_get_track(sv_project_t* value, int index) {
    CHECK(on_main && value == project() && !locked); ++tracks; last_track = index;
    return track_ready ? track() : NULL;
}
sv_error_t sv_track_set_database(sv_track_t* value, const sv_database_desc_t* database) {
    CHECK(on_main && active && !locked && value == track()); ++writes; setter_input = *database;
    if (!write_error || mutate_before_error) {
        if (memcmp(&model, database, sizeof(model))) { model = *database; ++records; }
    }
    return write_error;
}
sv_error_t sv_track_get_database(sv_track_t* value, sv_database_desc_t* out) {
    CHECK(on_main && active && !locked && value == track() && writes == 1); ++reads;
    if (!read_error) {
        *out = model;
        if (different_readback) strcpy(out->language_override, "actual getter override");
    }
    return read_error;
}
sv_error_t sv_project_new_undo_record(sv_project_t* value) { (void)value; ++extra_undo; CHECK(false); return SV_OK; }

static void reset(void) {
    dispatches = queries = roots = tracks = begins = writes = reads = finishes = records = extra_undo = 0;
    on_main = active = query_activates = locked = mutate_before_error = different_readback = false;
    enabled = cold = project_ready = track_ready = true;
    query_error = begin_error = write_error = read_error = finish_error = SV_OK;
    last_name[0] = last_version[0] = 0; last_track = -1;
    selected = (sv_database_desc_t){0}; model = (sv_database_desc_t){0}; setter_input = (sv_database_desc_t){0};
    strcpy(selected.name, "Local 歌 \"🎵"); strcpy(selected.version, "201.1");
    strcpy(selected.language, "ja-JP"); strcpy(selected.phoneset, "phones\\set");
    strcpy(selected.language_override, "override\nline"); strcpy(selected.phoneset_override, "p\"override");
    strcpy(selected.backend, "SVR3"); strcpy(model.name, "previous"); strcpy(model.version, "-1");
}

/* Match the public dispatcher's existing shared envelope, then invoke the
 * actual new route. Its bool is routing only; public_result comes from end. */
static yyjson_doc* invoke(const char* input, const char* method, size_t capacity) {
    CHECK(capacity < sizeof(output)); memset(output, 0xA5, sizeof(output));
    if (capacity < 64) {
        CHECK(sv_rpc_installed_database(input, method, (char*)output, capacity));
        public_result = -1;
    } else {
        SvRpcEnvelope envelope;
        if (sv_rpc_request_begin(&envelope, input, (char*)output, capacity))
            CHECK(sv_rpc_installed_database(input, method, (char*)output, capacity));
        public_result = sv_rpc_response_end(&envelope, (char*)output, capacity);
    }
    for (size_t i = capacity; i < sizeof(output); ++i) CHECK(output[i] == 0xA5);
    output_length = 0;
    if (!capacity) return NULL;
    CHECK(memchr(output, 0, capacity) != NULL);
    if (!output[0]) { CHECK(public_result == -1); return NULL; }
    output_length = strlen((char*)output); CHECK(public_result == 0);
    yyjson_doc* document = yyjson_read((char*)output, output_length, 0); CHECK(document);
    if (document) {
        yyjson_val* root = yyjson_doc_get_root(document);
        CHECK(yyjson_equals_str(yyjson_obj_get(root, "jsonrpc"), "2.0"));
        CHECK(!!yyjson_obj_get(root, "result") != !!yyjson_obj_get(root, "error"));
    }
    return document;
}

static const char* query_method = "sv_get_installed_database";
static const char* bind_method = "sv_bind_installed_singer";
static const char* query_params = "{\"name\":\"Local \\u6b4c \\\"\\ud83c\\udfb5\",\"version\":\"201.1\"}";
static const char* bind_params = "{\"trackIndex\":0,\"name\":\"Local \\u6b4c \\\"\\ud83c\\udfb5\",\"version\":\"201.1\"}";

static yyjson_doc* request(const char* method, const char* params, size_t capacity) {
    char input[4096];
    snprintf(input, sizeof(input), "{\"jsonrpc\":\"2.0\",\"id\":\"id\\\"\\n🎵\",\"method\":\"%s\",\"params\":%s}", method, params);
    yyjson_doc* document = invoke(input, method, capacity);
    if (document) CHECK(yyjson_equals_str(yyjson_obj_get(yyjson_doc_get_root(document), "id"), "id\"\n🎵"));
    return document;
}
static void database_matches(yyjson_doc* document, const sv_database_desc_t* database, bool binding) {
    CHECK(document); if (!document) return;
    yyjson_val* root = yyjson_doc_get_root(document), *result = yyjson_obj_get(root, "result");
    CHECK(!yyjson_obj_get(root, "error") && yyjson_is_obj(result));
    CHECK(yyjson_obj_size(result) == (binding ? 3 : 1));
    if (binding) { CHECK(yyjson_equals_str(yyjson_obj_get(result, "status"), "ok")); CHECK(yyjson_get_int(yyjson_obj_get(result, "trackIndex")) == last_track); }
    yyjson_val* object = yyjson_obj_get(result, "database"); CHECK(yyjson_obj_size(object) == 7);
    CHECK(yyjson_equals_str(yyjson_obj_get(object, "name"), database->name));
    CHECK(yyjson_equals_str(yyjson_obj_get(object, "version"), database->version));
    CHECK(yyjson_equals_str(yyjson_obj_get(object, "language"), database->language));
    CHECK(yyjson_equals_str(yyjson_obj_get(object, "phoneset"), database->phoneset));
    CHECK(yyjson_equals_str(yyjson_obj_get(object, "languageOverride"), database->language_override));
    CHECK(yyjson_equals_str(yyjson_obj_get(object, "phonesetOverride"), database->phoneset_override));
    CHECK(yyjson_equals_str(yyjson_obj_get(object, "backend"), database->backend));
}
static void error(const char* method, const char* params, int code, sv_error_t sdk, sv_error_t cleanup, bool attempted) {
    yyjson_doc* document = request(method, params, 8192); CHECK(document);
    yyjson_val* object = yyjson_obj_get(yyjson_doc_get_root(document), "error");
    CHECK(yyjson_is_obj(object)); CHECK(yyjson_get_int(yyjson_obj_get(object, "code")) == code);
    if (sdk) {
        CHECK(yyjson_get_int(yyjson_obj_get(object, "sdkCode")) == sdk);
        CHECK(yyjson_get_int(yyjson_obj_get(object, "cleanupCode")) == cleanup);
        CHECK(yyjson_is_bool(yyjson_obj_get(object, "attempted")));
        CHECK(yyjson_get_bool(yyjson_obj_get(object, "attempted")) == attempted);
    }
    yyjson_doc_free(document);
}

int main(void) {
    reset(); yyjson_doc* document = request(query_method, query_params, 8192);
    database_matches(document, &selected, false); yyjson_doc_free(document);
    CHECK(dispatches == 1 && queries == 1 && !roots && !writes && !reads && !finishes && !active);
    CHECK(!strcmp(last_name, selected.name) && !strcmp(last_version, selected.version));
    reset(); document = request(bind_method, bind_params, 8192);
    database_matches(document, &model, true); size_t exact = output_length + 1; yyjson_doc_free(document);
    CHECK(dispatches == 1 && queries == 1 && roots == 1 && writes == 1 && reads == 1 && records == 1 && !extra_undo);
    CHECK(finishes == 1 && !active && !begins && !memcmp(&setter_input, &selected, sizeof(selected)));
    reset(); cold = false; document = request(bind_method, bind_params, 8192); yyjson_doc_free(document);
    CHECK(begins == 1 && finishes == 1 && !active);
    reset(); active = true; document = request(bind_method, bind_params, 8192); yyjson_doc_free(document);
    CHECK(active && !begins && !finishes && writes == 1 && reads == 1);
    reset(); model = selected; document = request(bind_method, bind_params, 8192); yyjson_doc_free(document);
    CHECK(writes == 1 && reads == 1 && !records && !extra_undo && finishes == 1);
    reset(); different_readback = true; document = request(bind_method, bind_params, 8192);
    sv_database_desc_t actual = model; strcpy(actual.language_override, "actual getter override");
    database_matches(document, &actual, true); yyjson_doc_free(document);

    const char* invalid[] = {
        "{}", "[]", "null", "{\"name\":\"x\"}", "{\"version\":\"201\"}",
        "{\"name\":\"\",\"version\":\"201\"}", "{\"name\":\"x\",\"version\":\"\"}",
        "{\"name\":false,\"version\":\"201\"}", "{\"name\":\"x\",\"version\":201}",
        "{\"name\":\"x\\u0000y\",\"version\":\"201\"}", "{\"name\":\"x\",\"version\":\"2\\u00001\"}",
        "{\"nested\":{\"name\":\"x\",\"version\":\"201\"}}",
        "{\"name\":\"x\",\"name\":\"x\",\"version\":\"201\"}",
        "{\"name\":\"x\",\"na\\u006de\":\"y\",\"version\":\"201\"}",
        "{\"name\":\"x\",\"version\":\"201\",\"vers\\u0069on\":\"201\"}"
    };
    for (size_t i = 0; i < sizeof(invalid)/sizeof(*invalid); ++i) {
        reset(); error(query_method, invalid[i], -32602, 0, SV_OK, false); CHECK(!dispatches && !queries && !roots && !writes);
    }
    const char* bad_index[] = {"null", "true", "0.0", "-1", "2147483648", "18446744073709551615", "\"0\"", "{}"};
    for (size_t i = 0; i < sizeof(bad_index)/sizeof(*bad_index); ++i) {
        char params[512]; snprintf(params, sizeof(params), "{\"name\":\"x\",\"version\":\"v\",\"trackIndex\":%s}", bad_index[i]);
        reset(); error(bind_method, params, -32602, SV_ERR_INVALID_ARG, SV_OK, false); CHECK(!dispatches && !writes);
    }
    reset(); active = true; error(bind_method, query_params, -32602, SV_ERR_INVALID_ARG, SV_OK, false); CHECK(active && !finishes && !dispatches);
    reset(); error(bind_method, "{\"name\":\"x\",\"version\":\"v\",\"nested\":{\"trackIndex\":0}}", -32602, SV_ERR_INVALID_ARG, SV_OK, false); CHECK(!dispatches);
    reset(); error(bind_method, "{\"name\":\"x\",\"version\":\"v\",\"trackIndex\":0,\"track\\u0049ndex\":0}", -32602, SV_ERR_INVALID_ARG, SV_OK, false); CHECK(!dispatches);
    reset(); document = request(bind_method, "{\"name\":\"x\",\"version\":\"v2:opaque\",\"trackIndex\":2147483647,\"extension\":1,\"extension\":2,\"nested\":{\"name\":null,\"trackIndex\":-1}}", 8192);
    database_matches(document, &model, true); yyjson_doc_free(document); CHECK(last_track == INT_MAX && !strcmp(last_name, "x") && !strcmp(last_version, "v2:opaque"));
    for (int over = 0; over < 2; ++over) {
        char name[65], version[33], params[256]; memset(name, 'n', 63 + over); name[63 + over] = 0;
        memset(version, 'v', 31 + over); version[31 + over] = 0;
        snprintf(params, sizeof(params), "{\"name\":\"%s\",\"version\":\"v\"}", name);
        reset(); if (over) { error(query_method, params, -32602, SV_ERR_INVALID_ARG, SV_OK, false); CHECK(!dispatches); }
        else { document = request(query_method, params, 8192); yyjson_doc_free(document); CHECK(strlen(last_name) == 63); }
        snprintf(params, sizeof(params), "{\"name\":\"n\",\"version\":\"%s\"}", version);
        reset(); if (over) { error(query_method, params, -32602, SV_ERR_INVALID_ARG, SV_OK, false); CHECK(!dispatches); }
        else { document = request(query_method, params, 8192); yyjson_doc_free(document); CHECK(strlen(last_version) == 31); }
    }

    const sv_error_t sdk_errors[] = {SV_ERR_NOT_READY, SV_ERR_OUT_OF_RANGE, SV_ERR_UNSUPPORTED, SV_ERR_INTERNAL, SV_ERR_INVALID_ARG};
    const int wire_errors[] = {-32000, -32007, -32006, -32000, -32602};
    for (size_t i = 0; i < sizeof(sdk_errors)/sizeof(*sdk_errors); ++i) {
        reset(); query_error = sdk_errors[i]; error(bind_method, bind_params, wire_errors[i], query_error, SV_OK, false);
        CHECK(queries == 1 && !roots && !writes && !finishes && !active);
    }
    reset(); active = true; query_error = SV_ERR_NOT_READY; error(bind_method, bind_params, -32000, query_error, SV_OK, false); CHECK(active && !finishes);
    reset(); query_activates = true; query_error = SV_ERR_OUT_OF_RANGE; finish_error = SV_ERR_INTERNAL;
    error(query_method, query_params, -32007, query_error, finish_error, false); CHECK(active && finishes == 1 && !roots);
    reset(); query_activates = true; document = request(query_method, query_params, 8192); yyjson_doc_free(document); CHECK(!active && finishes == 1 && !roots);
    reset(); enabled = false; error(bind_method, bind_params, -32000, SV_ERR_NOT_READY, SV_OK, false); CHECK(!queries && !roots && !writes && !finishes);
    reset(); project_ready = false; error(bind_method, bind_params, -32000, SV_ERR_NOT_READY, SV_OK, false); CHECK(roots == 1 && !tracks && !writes && finishes == 1 && !active);
    reset(); track_ready = false; error(bind_method, bind_params, -32004, SV_ERR_OUT_OF_PROJECT, SV_OK, false); CHECK(!writes && finishes == 1 && !active);
    reset(); track_ready = false; active = true; error(bind_method, bind_params, -32004, SV_ERR_OUT_OF_PROJECT, SV_OK, false); CHECK(active && !finishes);
    reset(); cold = false; begin_error = SV_ERR_INTERNAL; error(bind_method, bind_params, -32000, begin_error, SV_OK, false); CHECK(begins == 1 && !writes && !finishes);
    reset(); write_error = SV_ERR_UNSUPPORTED; error(bind_method, bind_params, -32006, write_error, SV_OK, true); CHECK(writes == 1 && !reads && !records && finishes == 1 && !active);
    reset(); write_error = SV_ERR_UNSUPPORTED; finish_error = SV_ERR_INTERNAL; mutate_before_error = true;
    error(bind_method, bind_params, -32006, write_error, finish_error, true); CHECK(records == 1 && active && finishes == 1 && !reads);
    reset(); read_error = SV_ERR_INTERNAL; error(bind_method, bind_params, -32000, read_error, SV_OK, true); CHECK(writes == 1 && reads == 1 && records == 1 && !active);
    reset(); finish_error = SV_ERR_INTERNAL; error(bind_method, bind_params, -32000, finish_error, finish_error, true); CHECK(records == 1 && reads == 1 && active && finishes == 1);
    reset(); active = true; read_error = SV_ERR_INTERNAL; error(bind_method, bind_params, -32000, read_error, SV_OK, true); CHECK(active && !finishes && !begins);

    reset(); document = request(bind_method, bind_params, exact); database_matches(document, &model, true); yyjson_doc_free(document); CHECK(writes == 1);
    for (int caller = 0; caller < 2; ++caller) {
        reset(); active = caller != 0; document = request(bind_method, bind_params, exact - 1); CHECK(document);
        yyjson_val* refusal = yyjson_obj_get(yyjson_doc_get_root(document), "error");
        CHECK(yyjson_get_int(yyjson_obj_get(refusal, "code")) == -32006); yyjson_doc_free(document);
        CHECK(queries == 1 && !roots && !writes && !finishes && active == (caller != 0));
    }
    for (size_t capacity = 0; capacity <= 200; capacity += 10) {
        reset(); char input[1024];
        snprintf(input, sizeof(input), "{\"id\":\"long\\\"🎵012345678901234567890123456789012345678901234567890123456789\",\"method\":\"%s\",\"params\":%s}", bind_method, bind_params);
        document = invoke(input, bind_method, capacity);
        if (document) { CHECK(yyjson_obj_get(yyjson_doc_get_root(document), "error")); yyjson_doc_free(document); }
        CHECK(!roots && !writes && !finishes && !active && queries == (int)(capacity >= 64));
    }
    reset(); document = invoke("{\"method\":\"sv_get_installed_database\",\"params\":{\"name\":\"x\",\"version\":\"v\"},\"id\":9007199254740993}", query_method, 8192);
    CHECK(yyjson_get_uint(yyjson_obj_get(yyjson_doc_get_root(document), "id")) == UINT64_C(9007199254740993)); yyjson_doc_free(document);
    reset(); document = invoke("{\"method\":\"sv_get_installed_database\",\"params\":{\"name\":\"\xff\",\"version\":\"v\"}}", query_method, 8192);
    CHECK(yyjson_get_int(yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(document), "error"), "code")) == -32700); yyjson_doc_free(document); CHECK(!dispatches);
    memset(output, 'x', sizeof(output)); CHECK(!sv_rpc_installed_database("{}", "other", (char*)output, 8192) && output[0] == 'x');
    CHECK(!sv_rpc_installed_database("{}", NULL, (char*)output, 8192));
    printf("Installed database RPC/session/capacity/readback: %d failures\n", failures);
    return failures ? 1 : 0;
}
