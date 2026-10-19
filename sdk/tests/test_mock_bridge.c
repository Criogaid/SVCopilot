/* Regression checks for mock text rejection and bridge reset lifetime. */
#include "sv_mock.h"
#include "sv_rpc_dispatcher.h"
#include "../third_party/yyjson/yyjson.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static yyjson_doc* rpc(const char* method, const char* params) {
    char request[512], out[4096];
    snprintf(request, sizeof(request), "{\"method\":\"bridge.%s\",\"params\":%s}", method, params);
    assert(sv_rpc_dispatch(request, out, sizeof(out)) == 0);
    yyjson_doc* doc = yyjson_read(out, strlen(out), 0);
    assert(doc);
    return doc;
}

static int acquire_project(void) {
    yyjson_doc* doc = rpc("call", "{\"method\":\"getProject\"}");
    int token = yyjson_get_int(yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(doc), "result"), "__handle__"));
    assert(token > 0);
    yyjson_doc_free(doc);
    return token;
}

static void free_token(int token) {
    char params[64]; snprintf(params, sizeof(params), "{\"handle\":%d}", token);
    yyjson_doc* doc = rpc("free", params);
    assert(yyjson_get_bool(yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(doc), "result"), "freed")));
    yyjson_doc_free(doc);
}

static void check_project(int token, bool stale) {
    const char* methods[] = {"getNumTracks", "Project.getNumTracks"};
    for (size_t i = 0; i < sizeof(methods) / sizeof(*methods); i++) {
        char params[128];
        snprintf(params, sizeof(params), "{\"handle\":%d,\"method\":\"%s\"}", token, methods[i]);
        yyjson_doc* doc = rpc("call", params);
        yyjson_val* root = yyjson_doc_get_root(doc);
        if (stale) assert(yyjson_get_int(yyjson_obj_get(yyjson_obj_get(root, "error"), "code")) == -32004);
        else assert(yyjson_is_int(yyjson_obj_get(root, "result")) && !yyjson_obj_get(root, "error"));
        yyjson_doc_free(doc);
    }
}

int main(void) {
    sv_mock_reset();
    sv_note_t* note = sv_note_create();
    char text[SV_MOCK_TEXT_BYTES + 1];
    memset(text, 'x', sizeof(text));
    text[SV_MOCK_TEXT_BYTES - 1] = 0;
    assert(sv_note_set_lyrics(note, text) == SV_OK);
    assert(strlen(sv_note_get_lyrics(note)) == SV_MOCK_TEXT_BYTES - 1);
    text[SV_MOCK_TEXT_BYTES - 1] = 'x';
    text[SV_MOCK_TEXT_BYTES] = 0;
    assert(sv_note_set_lyrics(note, text) == SV_ERR_INVALID_ARG);
    assert(sv_note_set_phonemes(note, "\xff") == SV_ERR_INVALID_ARG);
    assert(strlen(sv_note_get_lyrics(note)) == SV_MOCK_TEXT_BYTES - 1);
    sv_track_t* track = sv_track_create("before");
    assert(sv_track_set_name(track, text) == SV_ERR_INVALID_ARG);
    assert(strcmp(sv_track_get_name(track), "before") == 0);
    sv_note_group_t* group = sv_mock_create_group("before");
    assert(sv_note_group_set_name(group, text) == SV_ERR_INVALID_ARG);
    assert(strcmp(sv_note_group_get_name(group), "before") == 0);

    char out[4096];
    assert(sv_rpc_dispatch("{\"method\":\"bridge.call\",\"params\":{\"method\":\"getProject\"}}", out, sizeof(out)) == 0);
    yyjson_doc* doc = yyjson_read(out, strlen(out), 0);
    assert(doc);
    int handle = yyjson_get_int(yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(doc), "result"), "__handle__"));
    assert(handle > 0);
    yyjson_doc_free(doc);
    sv_mock_reset();
    char request[256];
    snprintf(request, sizeof(request), "{\"method\":\"bridge.call\",\"params\":{\"handle\":%d,\"method\":\"getNumTracks\"}}", handle);
    assert(sv_rpc_dispatch(request, out, sizeof(out)) == 0);
    doc = yyjson_read(out, strlen(out), 0);
    assert(doc);
    assert(yyjson_get_int(yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(doc), "error"), "code")) == -32004);
    yyjson_doc_free(doc);
    int fresh = acquire_project();
    assert(fresh != handle);
    check_project(handle, true); /* validate after replacement has reused the slot */
    free_token(handle);
    check_project(fresh, false);
    for (int i = 0; i < 520; i++) {
        int previous = fresh;
        free_token(previous);
        fresh = acquire_project();
        assert(fresh != previous && fresh > 512);
        assert(acquire_project() == fresh); /* live dedup remains stable */
        check_project(previous, true);
        free_token(previous);
        check_project(fresh, false);
    }
    /* Reset invalidates old IDs even if the allocator reuses a model address. */
    for (int i = 0; i < 3; i++) {
        int previous = fresh;
        sv_mock_reset();
        fresh = acquire_project();
        assert(fresh != previous);
        free_token(previous);
        check_project(previous, true);
        check_project(fresh, false);
    }
    free_token(fresh);
    puts("Mock bridge lifetime and text checks passed");
    return 0;
}
