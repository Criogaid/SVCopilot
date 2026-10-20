/* SDK offset JSON contract, executed against the offline backend. */
#include "sv_mock.h"
#include <assert.h>
#include <stdio.h>
#include "../core/sv_rpc_scalar.c"
void bridge_dispatch_parsed(const char* op, yyjson_val* params, char* out, size_t capacity, const char* id) {
    (void)op; (void)params; (void)out; (void)capacity; (void)id; assert(false);
}

static yyjson_doc* request(const char* params, bool pitch) {
    char input[1024], output[2048];
    snprintf(input, sizeof(input), "{\"jsonrpc\":\"2.0\",\"id\":\"quoted\\\"id\",\"method\":\"sv_set_group_ref_%s_offset\",\"params\":%s}",
             pitch ? "pitch" : "time", params);
    assert(sv_rpc_scalar(input, pitch ? "sv_set_group_ref_pitch_offset" : "sv_set_group_ref_time_offset", output, sizeof(output)));
    yyjson_doc* doc = yyjson_read(output, strlen(output), 0);
    assert(doc);
    assert(yyjson_equals_str(yyjson_obj_get(yyjson_doc_get_root(doc), "id"), "quoted\"id"));
    return doc;
}
int main(void) {
    sv_mock_reset();
    sv_project_t* project = sv_get_current_project();
    sv_track_t* track = sv_mock_create_track("offsets");
    assert(sv_project_add_track(project, track) == SV_OK);
    assert(sv_track_add_main_group_ref(track) == 0);
    sv_group_ref_t* ref = sv_track_get_group_ref(track, 0);
    yyjson_doc* doc = request("{\"trackIndex\":0,\"refIndex\":0,\"value\":4294967297}", false);
    assert(yyjson_get_sint(yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(doc), "result"), "value")) == INT64_C(4294967297));
    assert(sv_group_ref_get_time_offset(ref) == INT64_C(4294967297));
    yyjson_doc_free(doc);
    doc = request("{\"trackIndex\":0,\"refIndex\":0,\"value\":2.75}", true);
    assert(yyjson_get_num(yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(doc), "result"), "value")) == 2);
    assert(sv_group_ref_get_pitch_offset(ref) == 2);
    yyjson_doc_free(doc);
    const char* invalid[] = {
        "null", "{}", "{\"trackIndex\":true,\"refIndex\":0,\"value\":0}",
        "{\"trackIndex\":-1,\"refIndex\":0,\"value\":0}",
        "{\"trackIndex\":0,\"refIndex\":1.5,\"value\":0}",
        "{\"trackIndex\":0,\"refIndex\":0,\"value\":\"12\"}",
        "{\"trackIndex\":0,\"refIndex\":0,\"value\":true}",
        "{\"trackIndex\":0,\"refIndex\":0,\"value\":9223372036854775808}",
        "{\"trackIndex\":0,\"trackIndex\":1,\"refIndex\":0,\"value\":0}",
        "{\"trackIndex\":0,\"refIndex\":0,\"refIndex\":1,\"value\":0}",
        "{\"trackIndex\":0,\"refIndex\":0,\"value\":0,\"val\\u0075e\":1}",
    };
    for (size_t i = 0; i < sizeof(invalid)/sizeof(*invalid); i++) {
        doc = request(invalid[i], false);
        assert(yyjson_get_int(yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(doc), "error"), "code")) == -32602);
        yyjson_doc_free(doc);
        assert(sv_group_ref_get_time_offset(ref) == INT64_C(4294967297));
    }
    doc = request("{\"trackIndex\":0,\"refIndex\":1,\"value\":0}", false);
    assert(yyjson_get_int(yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(doc), "error"), "sdkCode")) == SV_ERR_OUT_OF_RANGE);
    yyjson_doc_free(doc);
    assert(sv_group_ref_set_pitch_offset(ref, NAN) == SV_ERR_INVALID_ARG);
    assert(sv_group_ref_set_pitch_offset(ref, INFINITY) == SV_ERR_INVALID_ARG);
    assert(sv_group_ref_set_pitch_offset(ref, (double)INT32_MAX + 1) == SV_ERR_INVALID_ARG);
    assert(sv_group_ref_get_pitch_offset(ref) == 2);
    sv_mock_reset();
    puts("SDK reference offset JSON: passed");
    return 0;
}
