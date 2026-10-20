/* Public C entry, linked to the actual full live dispatcher or mock backend.
 * Live GUI callbacks are refused here: no host functions or model ABI calls. */
#include "sv_rpc_dispatcher.h"
#include "sv_sdk.h"
#include "../core/sv_bridge_json.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#ifdef TEST_LIVE_DISPATCH
#include <wchar.h>
static int gui_calls;
bool sv_run_on_main_thread(void (*callback)(void*), void* parameter) {
    (void)callback; (void)parameter; ++gui_calls; return false;
}
bool sv_send_drop_file(const wchar_t* path) { (void)path; return false; }
void bridge_handles_reset(void) {}
int sv_dwm_diag_counts(const char** names, long* counts, int max) {
    (void)names; (void)counts; (void)max; return 0;
}
void bridge_dispatch_parsed(const char* op, yyjson_val* params, char* out, size_t capacity, const char* id) {
    (void)params;
    if (!strcmp(op, "ping")) bridge_ok(out, capacity, id, "{\"pong\":true}");
    else bridge_err(out, capacity, id, -32601, "test bridge route");
}
#endif
static int failures;
#define CHECK(c) do { if (!(c)) { fprintf(stderr, "FAIL %d: %s\n", __LINE__, #c); ++failures; } } while (0)

static int request(const char* input, const char* expected_id, int error_code, size_t capacity) {
    unsigned char output[4096]; memset(output, 0x5a, sizeof(output));
    int code = sv_rpc_dispatch(input, (char*)output, capacity);
    for (size_t i = capacity; i < sizeof(output); ++i) CHECK(output[i] == 0x5a);
    CHECK(code == 0);
    if (code) return 0;
    CHECK(memchr(output, 0, capacity));
    yyjson_doc* response = yyjson_read((char*)output, strnlen((char*)output, capacity), 0);
    yyjson_doc* reference = yyjson_read(expected_id, strlen(expected_id), 0);
    CHECK(response && reference);
    yyjson_val* root = yyjson_doc_get_root(response);
    CHECK(yyjson_equals(yyjson_obj_get(root, "id"), yyjson_doc_get_root(reference)));
    CHECK(yyjson_equals_str(yyjson_obj_get(root, "jsonrpc"), "2.0"));
    yyjson_val* error = yyjson_obj_get(root, "error");
    if (error_code) CHECK(yyjson_get_int(yyjson_obj_get(error, "code")) == error_code);
    else CHECK(yyjson_obj_get(root, "result") && !error);
    int sdk_code = yyjson_get_int(yyjson_obj_get(error, "sdkCode"));
    yyjson_doc_free(response); yyjson_doc_free(reference);
    return sdk_code;
}

int main(void) {
    request("{\"method\":\"session.status\",\"id\":7}", "7", 0, 4096);
    request("{\"params\":{\"method\":\"session.begin\",\"id\":99},\"method\":\"session.status\",\"id\":8}", "8", 0, 4096);
    request("{\"method\":\"\\u0073ession.status\",\"id\":\"引号\\\"\\n🎵\\u0000\"}", "\"引号\\\"\\n🎵\\u0000\"", 0, 4096);
    request("{\"method\":\"session.status\",\"id\":18446744073709551615}", "18446744073709551615", 0, 4096);
    request("{\"method\":\"session.status\",\"id\":-2.5e10}", "-2.5e10", 0, 4096);
    request("{\"method\":\"session.status\",\"id\":null}", "null", 0, 4096);
    request("{\"method\":\"session.status\"}", "null", 0, 4096);
    request("{\"method\":\"bad\\\"\\nmethod\",\"id\":\"escaped\"}", "\"escaped\"", -32601, 4096);
    request("{\"method\":\"bridge.ping\",\"params\":{},\"id\":22}", "22", 0, 4096);
    request("{\"method\":\"session.begin\",\"id\":false}", "null", -32600, 4096);
    request("{\"method\":\"session.begin\",\"id\":1} junk", "null", -32700, 4096);
    request("{\"method\":\"session.begin\",\"method\":\"session.status\"}", "null", -32600, 4096);
    request("{\"method\":\"session.begin\",\"id\":1,\"id\":2}", "null", -32600, 4096);
    request("{\"method\":\"session.begin\",\"jsonrpc\":\"1.0\",\"id\":3}", "3", -32600, 4096);
    request("{\"method\":\"session.begin\",\"params\":[],\"id\":4}", "4", -32602, 4096);
    request("{\"method\":\"session.status\\u0000suffix\",\"id\":5}", "5", -32600, 4096);
    request("[{}]", "null", -32600, 4096);
    request("{", "null", -32700, 4096);
    char small[64]; memset(small, 0x5a, sizeof(small));
    CHECK(sv_rpc_dispatch("{\"method\":\"session.status\",\"id\":\"0123456789012345678901234567890123456789012345678901234567890123456789\"}", small, sizeof(small)) == -1 && !small[0]);
    CHECK(sv_rpc_dispatch(NULL, small, sizeof(small)) == -1 && !small[0]);
    CHECK(sv_rpc_dispatch("{}", NULL, 64) == -1);
    CHECK(sv_rpc_dispatch("{}", small, 0) == -1);
    CHECK(sv_rpc_dispatch("{}", small, 1) == -1 && !small[0]);
#ifdef TEST_LIVE_DISPATCH
    request("{\"method\":\"sv_bind_singer\",\"params\":{\"name\":\"x\",\"trackIndex\":0.5},\"id\":31}", "31", -32602, 4096);
    request("{\"method\":\"sv_set_database\",\"params\":{\"name\":false},\"id\":32}", "32", -32602, 4096);
    request("{\"method\":\"sv_bind_singer\",\"params\":{\"name\":\"x\",\"name\":\"y\"},\"id\":33}", "33", -32602, 4096);
    request("{\"method\":\"sv_set_voice\",\"params\":{\"tension\":1,\"singers\":2.5},\"id\":34}", "34", -32602, 4096);
    request("{\"method\":\"sv_set_voice\",\"params\":{\"tension\":\"1\",\"singers\":2},\"id\":35}", "35", -32602, 4096);
    request("{\"jsonrpc\":\"2.0\",\"method\":\"sv_add_track\",\"params\":{\"name\":\"first\",\"na\\u006de\":false},\"id\":92}", "92", -32602, 4096);
    request("{\"jsonrpc\":\"2.0\",\"method\":\"sv_add_track\",\"params\":{\"singer\":\"\",\"singer\":\"hidden\"},\"id\":93}", "93", -32602, 4096);
    request("{\"method\":\"sv_list_singers\",\"params\":[],\"id\":94}", "94", -32602, 4096);
    CHECK(gui_calls == 0);
    request("{\"method\":\"sv_add_notes\",\"params\":{\"notes\":[{}, {\"duration\":0}]},\"id\":36}", "36", -32602, 4096);
    request("{\"method\":\"sv_batch_edit_notes\",\"params\":{\"notes\":[{\"pitch\":127.5}]},\"id\":37}", "37", -32602, 4096);
    request("{\"method\":\"sv_edit_note\",\"params\":{\"lyrics\":\"x\",\"duration\":0},\"id\":38}", "38", -32602, 4096);
    request("{\"method\":\"sv_remove_note\",\"params\":{\"note\":0.5},\"id\":39}", "39", -32602, 4096);
    CHECK(gui_calls == 0);
    request("{\"method\":\"sv_set_singer\",\"params\":{\"singer\":\"x\",\"trackIndex\":0.5},\"id\":40}", "40", -32602, 4096);
    request("{\"method\":\"sv_set_track_singer\",\"params\":{\"singer\":\"x\",\"singer\":\"y\"},\"id\":41}", "41", -32602, 4096);
    CHECK(gui_calls == 0);
    request("{\"method\":\"sv_set_singer\",\"params\":{\"singer\":\"x\"},\"id\":42}", "42", -32000, 4096);
    request("{\"method\":\"sv_set_track_singer\",\"params\":{\"singer\":\"x\",\"trackIndex\":1},\"id\":43}", "43", -32000, 4096);
    CHECK(gui_calls == 2);
    CHECK(request("{\"method\":\"sv_add_tempo_mark\",\"params\":{\"blick\":0},\"id\":44}", "44", -32602, 4096) == SV_ERR_INVALID_ARG);
    CHECK(request("{\"method\":\"sv_remove_tempo_mark\",\"params\":{},\"id\":45}", "45", -32602, 4096) == SV_ERR_INVALID_ARG);
    CHECK(request("{\"method\":\"sv_add_meter_mark\",\"params\":{\"measure\":0,\"num\":4.5,\"den\":4},\"id\":46}", "46", -32602, 4096) == SV_ERR_INVALID_ARG);
    CHECK(request("{\"method\":\"sv_remove_meter_mark\",\"params\":{\"nested\":{\"measure\":0}},\"id\":47}", "47", -32602, 4096) == SV_ERR_INVALID_ARG);
    CHECK(gui_calls == 2);
    CHECK(request("{\"method\":\"sv_add_tempo_mark\",\"params\":{\"blick\":-1,\"bpm\":137.5},\"id\":48}", "48", -32000, 4096) == SV_ERR_NOT_READY);
    CHECK(request("{\"method\":\"sv_remove_tempo_mark\",\"params\":{\"blick\":0},\"id\":49}", "49", -32000, 4096) == SV_ERR_NOT_READY);
    CHECK(request("{\"method\":\"sv_add_meter_mark\",\"params\":{\"measure\":0,\"num\":17,\"den\":3},\"id\":50}", "50", -32000, 4096) == SV_ERR_NOT_READY);
    CHECK(request("{\"method\":\"sv_remove_meter_mark\",\"params\":{\"measure\":0},\"id\":51}", "51", -32000, 4096) == SV_ERR_NOT_READY);
    CHECK(gui_calls == 6);
    CHECK(request("{\"method\":\"sv_set_pitch\",\"params\":{\"pitch\":true},\"id\":52}", "52", -32602, 4096) == SV_ERR_INVALID_ARG);
    CHECK(request("{\"method\":\"sv_set_pitch\",\"params\":{\"shadow\":{\"pitch\":61}},\"id\":53}", "53", -32602, 4096) == SV_ERR_INVALID_ARG);
    CHECK(request("{\"method\":\"sv_tune\",\"params\":{\"tension\":1,\"vibrato\":0.5},\"id\":54}", "54", -32006, 4096) == SV_ERR_UNSUPPORTED);
    CHECK(request("{\"method\":\"sv_tune_track\",\"params\":{\"breathiness\":1,\"pitchShift\":2},\"id\":55}", "55", -32006, 4096) == SV_ERR_UNSUPPORTED);
    CHECK(gui_calls == 6);
    CHECK(request("{\"method\":\"sv_set_pitch\",\"params\":{\"pitch\":61.9,\"ref\":-1},\"id\":56}", "56", -32000, 4096) == SV_ERR_NOT_READY);
    CHECK(request("{\"method\":\"sv_tune\",\"params\":{\"tension\":1.25},\"id\":57}", "57", -32000, 4096) == SV_ERR_NOT_READY);
    CHECK(request("{\"method\":\"sv_tune_track\",\"params\":{\"breathiness\":-0.75},\"id\":58}", "58", -32000, 4096) == SV_ERR_NOT_READY);
    CHECK(gui_calls == 9);
    const char* invalid_routes[] = {
        "{\"method\":\"sv_get_track_info\",\"params\":{\"trackIndex\":0.5},\"id\":90}",
        "{\"method\":\"sv_get_notes\",\"params\":{\"max\":true},\"id\":90}",
        "{\"method\":\"sv_timeaxis_get_tempo\",\"params\":{},\"id\":90}",
        "{\"method\":\"sv_timeaxis_get_meter\",\"params\":{\"index\":0.0},\"id\":90}",
        "{\"method\":\"sv_select_track\",\"params\":{\"index\":true},\"id\":90}",
        "{\"method\":\"sv_playback_seek\",\"params\":{\"nested\":{\"seconds\":1}},\"id\":90}",
        "{\"method\":\"sv_set_mixer_params\",\"params\":{},\"id\":90}",
        "{\"method\":\"sv_new_undo_record\",\"params\":{\"unexpected\":1},\"id\":90}",
        "{\"method\":\"sv_set_mixer_pan\",\"params\":{\"trackIndex\":0,\"value\":0.5,\"value\":0.5},\"id\":90}",
        "{\"method\":\"sv_get_voice\",\"params\":{\"trackIndex\":0,\"trackIndex\":0},\"id\":90}",
        "{\"method\":\"sv_set_track_name\",\"params\":{\"trackIndex\":0,\"name\":\"A\",\"name\":\"B\"},\"id\":90}",
        "{\"method\":\"sv_get_track_name\",\"params\":{\"trackIndex\":false},\"id\":90}",
        "{\"method\":\"sv_track_add_main_ref\",\"params\":{\"trackIndex\":0,\"trackIndex\":1},\"id\":90}",
        "{\"method\":\"sv_get_installed_database\",\"params\":{\"name\":\"x\"},\"id\":90}",
        "{\"method\":\"sv_bind_installed_singer\",\"params\":{\"name\":\"x\",\"version\":\"v\",\"trackIndex\":0,\"na\\u006de\":\"y\"},\"id\":90}"
    };
    for (size_t i = 0; i < sizeof(invalid_routes)/sizeof(*invalid_routes); ++i)
        CHECK(request(invalid_routes[i], "90", -32602, 4096) == SV_ERR_INVALID_ARG);
    CHECK(gui_calls == 9);
    const struct { const char* method; const char* params; } routed[] = {
        {"sv_get_track_info", "{}"}, {"sv_get_notes", "{\"ref\":-1}"},
        {"sv_get_project_info", "{}"}, {"sv_timeaxis_info", "{}"},
        {"sv_timeaxis_get_tempo", "{\"index\":0}"}, {"sv_timeaxis_get_meter", "{\"index\":0}"},
        {"sv_select_track", "{\"index\":1}"}, {"sv_get_selection", "{}"},
        {"sv_playback_play", "{}"}, {"sv_playback_pause", "{}"},
        {"sv_playback_seek", "{\"seconds\":2.5}"}, {"sv_playback_status", "{}"},
        {"sv_new_undo_record", "{}"}, {"sv_undo", "{}"}, {"sv_redo", "{}"},
        {"sv_set_mixer_params", "{\"gainDb\":-3.25,\"pan\":-0.25,\"reverbMix\":0.3}"},
        {"sv_set_mixer_pan", "{\"trackIndex\":0,\"value\":0.5}"},
        {"sv_get_voice", "{\"trackIndex\":0}"},
        {"sv_get_track_name", "{\"trackIndex\":0}"},
        {"sv_set_track_name", "{\"trackIndex\":0,\"name\":\"轨名\"}"},
        {"sv_track_add_main_ref", "{}"},
        {"sv_list_singers", "{}"}, {"sv_list_installed_singers", "{}"},
        {"sv_add_notes", "{\"notes\":[{}]}"}, {"sv_batch_edit_notes", "{\"notes\":[{}]}"},
        {"sv_get_installed_database", "{\"name\":\"x\",\"version\":\"v\"}"},
        {"sv_bind_installed_singer", "{\"name\":\"x\",\"version\":\"v\",\"trackIndex\":0}"}
    };
    for (size_t i = 0; i < sizeof(routed)/sizeof(*routed); ++i) {
        char input[512];
        snprintf(input, sizeof(input), "{\"method\":\"%s\",\"params\":%s,\"id\":91}", routed[i].method, routed[i].params);
        CHECK(request(input, "91", -32000, 4096) == SV_ERR_NOT_READY);
        CHECK(gui_calls == 10 + (int)i);
    }
    int before_capacity = gui_calls;
    CHECK(sv_rpc_dispatch("{\"method\":\"sv_set_mixer_pan\",\"params\":{\"trackIndex\":0,\"value\":0.5},\"id\":\"0123456789012345678901234567890123456789012345678901234567890123456789\"}", small, sizeof(small)) == -1 && !small[0]);
    CHECK(sv_rpc_dispatch("{\"method\":\"sv_set_track_name\",\"params\":{\"trackIndex\":0,\"name\":\"轨名\"},\"id\":\"0123456789012345678901234567890123456789012345678901234567890123456789\"}", small, sizeof(small)) == -1 && !small[0]);
    CHECK(gui_calls == before_capacity);
#endif
#ifndef TEST_LIVE_DISPATCH
    request("{\"method\":\"sv_get_installed_database\",\"params\":{\"name\":\"AVER AI 2\",\"version\":\"201\"},\"id\":95}", "95", 0, 4096);
    CHECK(request("{\"method\":\"sv_get_installed_database\",\"params\":{\"name\":\"AVER AI 2\",\"version\":\"absent\"},\"id\":96}", "96", -32602, 4096) == SV_ERR_INVALID_ARG);
#endif
    printf("Public RPC envelope/ID/guard/response contract: %d failures\n", failures);
    return failures != 0;
}
