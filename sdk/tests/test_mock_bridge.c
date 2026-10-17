/* Regression checks for mock text rejection and bridge reset lifetime. */
#include "sv_mock.h"
#include "sv_rpc_dispatcher.h"
#include "../third_party/yyjson/yyjson.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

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
    puts("Mock bridge lifetime and text checks passed");
    return 0;
}
