/* Production legacy read encoders with actual mock C models, not host ABI proof. */
#include "sv_mock.h"
#include "../core/sv_bridge_json.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "../backend/live/sv_rpc_reads.h"
void bridge_dispatch_parsed(const char* op, yyjson_val* params, char* out, size_t capacity, const char* id) {
    (void)op; (void)params; (void)out; (void)capacity; (void)id; assert(false);
}

static yyjson_doc* response(const char* method, const char* request, size_t capacity) {
    static unsigned char buffer[65537];
    memset(buffer, 0x5a, sizeof(buffer));
    char envelope[2048];
    assert(snprintf(envelope, sizeof(envelope), "{\"params\":%s}", request) < (int)sizeof(envelope));
    assert(read_rpc(method, envelope, (char*)buffer, capacity, "\"ID\\\"🎵\""));
    assert(buffer[capacity] == 0x5a && memchr(buffer, 0, capacity));
    yyjson_doc* document = yyjson_read((char*)buffer, strlen((char*)buffer), 0);
    assert(document);
    assert(yyjson_equals_str(yyjson_obj_get(yyjson_doc_get_root(document), "id"), "ID\"🎵"));
    return document;
}
int main(void) {
    sv_mock_reset();
    sv_track_t* track = sv_mock_create_track("声部\"\n🎵");
    assert(track && sv_project_add_track(sv_get_current_project(), track) == SV_OK);
    assert(sv_track_add_main_group_ref(track) == 0);
    sv_note_group_t* group = sv_track_get_main_group(track);
    char text[256]; memset(text, 'a', sizeof(text)); text[255] = 0;
    memcpy(text + 1, "\"\\\n", 3);
    for (int i = 0; i < 50; ++i) {
        text[0] = (char)('A' + i % 26);
        sv_note_t* note = sv_mock_create_note(60, i * 100, 100, text, "p\"\\\n🎵");
        assert(note && sv_note_group_add_note(group, note) == SV_OK);
    }
    yyjson_doc* document = response("sv_get_track_info", "{}", 65536);
    yyjson_val* result = yyjson_obj_get(yyjson_doc_get_root(document), "result");
    assert(yyjson_equals_str(yyjson_obj_get(result, "name"), "声部\"\n🎵"));
    yyjson_doc_free(document);
    document = response("sv_get_notes", "{\"max\":50}", 65536);
    result = yyjson_obj_get(yyjson_doc_get_root(document), "result");
    yyjson_val* notes = yyjson_obj_get(result, "notes");
    assert(yyjson_get_int(yyjson_obj_get(result, "total")) == 50 && yyjson_arr_size(notes) == 50);
    for (int i = 0; i < 50; ++i) {
        yyjson_val* note = yyjson_arr_get(notes, (size_t)i);
        text[0] = (char)('A' + i % 26);
        assert(yyjson_equals_str(yyjson_obj_get(note, "l"), text));
        assert(yyjson_equals_str(yyjson_obj_get(note, "ph"), "p\"\\\n🎵"));
        assert(yyjson_get_sint(yyjson_obj_get(note, "on")) == i * 100);
    }
    yyjson_doc_free(document);
    document = response("sv_get_notes", "{\"max\":50}", 200);
    assert(yyjson_get_int(yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(document), "error"), "code")) == -32006);
    yyjson_doc_free(document);
    document = response("sv_get_notes", "{\"max\":257}", 200);
    assert(yyjson_get_int(yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(document), "error"), "code")) == -32602);
    yyjson_doc_free(document);
    sv_mock_reset();
    puts("Legacy read text escaping/copy/long list/overflow/bounds: passed");
    return 0;
}
