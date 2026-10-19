/* Production project-open JSON slice with SDK stubs; no actual host loading. */
#include "sv_sdk.h"
#include "../core/sv_bridge_json.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int failed, opens, resets;
static char opened[512];
static const char* filename = "E:\\工程 🎵\\sample.svp";
static sv_error_t open_result = SV_OK;
#define CHECK(c) do { if (!(c)) { fprintf(stderr, "FAIL line %d: %s\n", __LINE__, #c); failed++; } } while (0)
sv_error_t sv_open_project(const char* path) {
    opens++; CHECK(strlen(path) < sizeof(opened)); strcpy(opened, path); return open_result;
}
void bridge_handles_reset(void) { resets++; }
sv_project_t* sv_get_current_project(void) { return (sv_project_t*)1; }
const char* sv_project_get_file_name(sv_project_t* p) { CHECK(p == (void*)1); return filename; }
int sv_project_get_track_count(sv_project_t* p) { CHECK(p == (void*)1); return 11; }
void bridge_dispatch_parsed(const char* op, yyjson_val* params, char* out, size_t capacity, const char* id) {
    (void)op; (void)params; (void)out; (void)capacity; (void)id; CHECK(false);
}
#include "project_open_under_test.c"

static void check_request(const char* request, const char* decoded, int error, size_t capacity) {
    unsigned char output[4096]; memset(output, 0x5a, sizeof(output));
    int old_opens = opens, old_resets = resets;
    project_open_rpc(request, (char*)output, capacity);
    for (size_t i = capacity; i < sizeof(output); i++) CHECK(output[i] == 0x5a);
    CHECK(memchr(output, 0, capacity) != NULL);
    yyjson_doc* response = yyjson_read((char*)output, strlen((char*)output), 0);
    CHECK(response != NULL);
    yyjson_val* root = yyjson_doc_get_root(response);
    yyjson_val* result = yyjson_obj_get(root, "result");
    yyjson_val* failure = yyjson_obj_get(root, "error");
    if (error) CHECK(yyjson_get_int(yyjson_obj_get(failure, "code")) == error && !result);
    else {
        CHECK(!failure && yyjson_equals_str(yyjson_obj_get(result, "fileName"), filename));
        CHECK(yyjson_get_int(yyjson_obj_get(result, "trackCount")) == 11);
    }
    yyjson_doc* input = yyjson_read(request, strlen(request), 0);
    yyjson_val* id = yyjson_obj_get(yyjson_doc_get_root(input), "id");
    yyjson_val* reply_id = yyjson_obj_get(root, "id");
    if (id && (yyjson_is_str(id) || yyjson_is_num(id) || yyjson_is_null(id))) CHECK(yyjson_equals(id, reply_id));
    else CHECK(yyjson_is_null(reply_id));
    CHECK(opens - old_opens == (decoded ? 1 : 0));
    CHECK(resets - old_resets == (decoded && open_result == SV_OK ? 1 : 0));
    if (decoded) CHECK(!strcmp(opened, decoded));
    yyjson_doc_free(input); yyjson_doc_free(response);
}
static void params(const char* json, const char* decoded, int error) {
    char request[4096];
    snprintf(request, sizeof(request), "{\"jsonrpc\":\"2.0\",\"id\":\"quoted\\\" 🎵\",\"method\":\"ui.open_project\",\"params\":%s}", json);
    check_request(request, decoded, error, 2048);
}
int main(void) {
    params("{\"path\":\"E:\\\\工程 🎵/copy.svp\"}", "E:\\工程 🎵/copy.svp", 0);
    params("{\"path\":\"E:\\\\" "\\u5de5\\u7a0b \\ud83c\\udfb5/copy.svp\"}", "E:\\工程 🎵/copy.svp", 0);
    params("{\"path\":\"E:/quote\\\" tab\\t line\\n slash\\/copy.svp\"}", "E:/quote\" tab\t line\n slash/copy.svp", 0);
    const char* invalid[] = {"{}", "null", "[]", "{\"path\":null}", "{\"path\":true}",
        "{\"path\":12}", "{\"path\":{}}", "{\"path\":[]}", "{\"path\":\"\"}",
        "{\"path\":\"E:/a\\u0000b.svp\"}", "{\"other\":{\"path\":\"wrong.svp\"}}"};
    for (size_t i = 0; i < sizeof(invalid)/sizeof(*invalid); i++) params(invalid[i], NULL, -32602);
    const char* malformed[] = {"{\"path\":\"\\ud800\"}", "{\"path\":\"\\udfff\"}",
        "{\"path\":\"\\ud800x\"}", "{\"path\":\"\\ud800\\u0041\"}",
        "{\"path\":\"\\uZZZZ\"}", "{\"path\":\"\\x41\"}",
        "{\"path\":\"\xc0\xaf\"}", "{\"path\":\"x\"} trailing"};
    for (size_t i = 0; i < sizeof(malformed)/sizeof(*malformed); i++) params(malformed[i], NULL, -32700);
    char long_path[520], json[600]; memset(long_path, 'a', 511); long_path[511] = 0;
    snprintf(json, sizeof(json), "{\"path\":\"%s\"}", long_path); params(json, long_path, 0);
    long_path[511] = 'a'; long_path[512] = 0;
    snprintf(json, sizeof(json), "{\"path\":\"%s\"}", long_path); params(json, NULL, -32602);
    char multibyte[1100] = "{\"path\":\"";
    for (int i = 0; i < 171; i++) strcat(multibyte, "\\u5de5");
    strcat(multibyte, "\"}"); params(multibyte, NULL, -32602); /* UTF-8 length513. */
    check_request("{\"jsonrpc\":\"2.0\",\"id\":true,\"method\":\"ui.open_project\",\"params\":{\"path\":\"x.svp\"}}", NULL, -32600, 2048);
    check_request("{\"jsonrpc\":\"1.0\",\"method\":\"ui.open_project\",\"params\":{\"path\":\"x.svp\"}}", NULL, -32600, 2048);
    check_request("{\"jsonrpc\":\"2.0\",\"method\":\"other\",\"params\":{\"path\":\"x.svp\"}}", NULL, -32600, 2048);
    check_request("{\"jsonrpc\":\"2.0\",\"method\":\"ui.open_project\",\"path\":\"wrong.svp\",\"params\":{}}", NULL, -32602, 2048);
    open_result = SV_ERR_INVALID_ARG;
    params("{\"path\":\"E:/missing.svp\"}", "E:/missing.svp", -32000); open_result = SV_OK;
    filename = "E:\\a\"\n\r\t\b\f\\工程 🎵.svp";
    params("{\"path\":\"x.svp\"}", "x.svp", 0);
    char escaped_name[512]; memset(escaped_name, '\\', 511); escaped_name[511] = 0; filename = escaped_name;
    params("{\"path\":\"x.svp\"}", "x.svp", 0);
    check_request("{\"jsonrpc\":\"2.0\",\"id\":3,\"method\":\"ui.open_project\",\"params\":{\"path\":\"x.svp\"}}", "x.svp", -32006, 256);
    printf("Project-open JSON boundary: %d failures; %d SDK calls, %d handle resets\n", failed, opens, resets);
    return failed ? 1 : 0;
}
