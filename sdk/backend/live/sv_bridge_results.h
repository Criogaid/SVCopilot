#ifndef SV_BRIDGE_RESULTS_H
#define SV_BRIDGE_RESULTS_H
/* GUI-only owned result cursors. Include after the bridge result encoder and
 * handle checkpoint helpers. These are wire limits, not host ABI constants. */
#define BRIDGE_RESULT_OWNERS 64
#define BRIDGE_RESULT_PAGE 64
#define BRIDGE_RESULT_PATH 8
#define BRIDGE_RESULT_DICT_SCAN 4096

typedef struct {
    bool used;
    int token;
    SvThunkVar value;
    char type[40];
    void* env;
    uint64_t epoch;
} BridgeResultOwner;
static BridgeResultOwner s_results[BRIDGE_RESULT_OWNERS + 1];

static BridgeResultOwner* bridge_results_lookup(int token) {
    int slot = bridge_handle_slot(token);
    if (slot < 1 || slot > BRIDGE_RESULT_OWNERS || !s_results[slot].used ||
        s_results[slot].token != token) return NULL;
    return &s_results[slot];
}

/* False means native cleanup failed; preserve the owner for later cleanup. */
static bool bridge_results_free(int token) {
    BridgeResultOwner* owner = bridge_results_lookup(token);
    if (!owner) return false;
    if (sv_thunk_native_release(&owner->value) != SV_OK) return false;
    owner->used = false;
    owner->type[0] = 0;
    owner->env = NULL;
    return true;
}

static void bridge_results_reset(void) {
    for (int i = 1; i <= BRIDGE_RESULT_OWNERS; ++i)
        if (s_results[i].used) (void)bridge_results_free(s_results[i].token);
}

static bool bridge_results_current(const BridgeResultOwner* owner) {
    return owner->env == sv_session_env() && owner->epoch == sv_session_callback_epoch();
}

/* Call before invoking retainResult:true methods: capacity failure must not
 * execute a mutation. Reclaim expired owners without dereferencing old envs. */
static bool bridge_results_available(void) {
    bool available = false;
    for (int i = 1; i <= BRIDGE_RESULT_OWNERS; ++i) {
        if (s_results[i].used && !bridge_results_current(&s_results[i]))
            (void)bridge_results_free(s_results[i].token);
        if (!s_results[i].used && bridge_handle_next_token(i, s_results[i].token) > 0)
            available = true;
    }
    return available;
}

static int bridge_results_store(const SvThunkVar* value, const char* type) {
    if (!value || (type && strlen(type) >= sizeof(s_results[0].type))) return -1;
    for (int i = 1; i <= BRIDGE_RESULT_OWNERS; ++i) {
        BridgeResultOwner* owner = &s_results[i];
        if (owner->used) continue;
        int token = bridge_handle_next_token(i, owner->token);
        if (token < 1) continue;
        SvThunkVar owned = {0};
        if (sv_thunk_native_copy(&owned, value) != SV_OK) return -1;
        owner->value = owned;
        owner->token = token;
        owner->env = sv_session_env();
        owner->epoch = sv_session_callback_epoch();
        snprintf(owner->type, sizeof(owner->type), "%s", type ? type : "Unknown");
        owner->used = true;
        return token;
    }
    return -1;
}

static bool bridge_results_integer(yyjson_val* value, int* out) {
    if (!yyjson_is_int(value)) return false;
    if (yyjson_is_uint(value)) {
        uint64_t n = yyjson_get_uint(value);
        if (n > INT_MAX) return false;
        *out = (int)n;
    } else {
        int64_t n = yyjson_get_sint(value);
        if (n < 0 || n > INT_MAX) return false;
        *out = (int)n;
    }
    return true;
}

static bool bridge_results_key(yyjson_val* value, char* text) {
    return bridge_copy_string(value, text, BRIDGE_METHOD_BYTES) && text[0] &&
        MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, text, -1, NULL, 0) > 0;
}

/* Plain dictionaries only. Scan every entry before exposing a value, so a
 * model's __ptr__ later in the property array cannot be bypassed by path. */
static int bridge_results_property(const SvThunkVar* source, const char* key,
                                   SvThunkVar* selected) {
    if (source->tag != SV_THUNK_TAG_OBJECT ||
        !sv_memory_readable((void*)source->value, SV_WRAPPER_ACCESS_BYTES)) return -32602;
    const SvThunkRawWrapper* object = (const SvThunkRawWrapper*)source->value;
    if (object->vt != SV_VA_WRAPPER_VT) return -32602;
    if (object->count < 0 || object->capacity < object->count) return -32005;
    if (object->count > BRIDGE_RESULT_DICT_SCAN) return -32006;
    if (object->count && !sv_memory_readable((void*)object->entries,
            sizeof(SvThunkEntry) * (size_t)object->count)) return -32005;
    const SvThunkEntry* entries = (const SvThunkEntry*)object->entries;
    bool found = false;
    for (int i = 0; i < object->count; ++i) {
        const char* name = (const char*)entries[i].id;
        if (!name) return -32005;
        size_t length = strnlen(name, BRIDGE_METHOD_BYTES);
        if (length == BRIDGE_METHOD_BYTES) return -32006;
        if (!strcmp(name, "__ptr__")) return -32602;
        if (!strcmp(name, key)) {
            if (found) return -32005;
            *selected = (SvThunkVar){entries[i].tag, entries[i].value};
            found = true;
        }
    }
    return found ? 0 : -32602;
}

static void bridge_results_dispatch(const char* op, yyjson_val* params,
                                     char* out, size_t capacity, const char* id) {
    bool read = !strcmp(op, "bridge.result.read");
    if (!read && strcmp(op, "bridge.result.free")) {
        bridge_err(out, capacity, id, -32601, "Unknown result operation"); return;
    }
    int token = 0, offset = 0, limit = 32;
    unsigned seen = 0;
    yyjson_val* path = NULL;
    if (!yyjson_is_obj(params)) goto invalid;
    size_t i, count;
    yyjson_val *key, *value;
    yyjson_obj_foreach(params, i, count, key, value) {
        unsigned bit = 0;
        if (yyjson_equals_str(key, "handle")) {
            bit = 1;
            if (!bridge_results_integer(value, &token) || token < 1) goto invalid;
        } else if (read && yyjson_equals_str(key, "path")) {
            bit = 2; path = value;
            if (!yyjson_is_arr(path) || yyjson_arr_size(path) > BRIDGE_RESULT_PATH) goto invalid;
            size_t j, n; yyjson_val* part;
            yyjson_arr_foreach(path, j, n, part) {
                char text[BRIDGE_METHOD_BYTES]; int index;
                if (yyjson_is_str(part)) {
                    if (!bridge_results_key(part, text)) goto invalid;
                } else if (!bridge_results_integer(part, &index)) goto invalid;
            }
        } else if (read && yyjson_equals_str(key, "offset")) {
            bit = 4;
            if (!bridge_results_integer(value, &offset)) goto invalid;
        } else if (read && yyjson_equals_str(key, "limit")) {
            bit = 8;
            if (!bridge_results_integer(value, &limit) || limit < 1 || limit > BRIDGE_RESULT_PAGE) goto invalid;
        } else goto invalid;
        if (seen & bit) goto invalid;
        seen |= bit;
    }
    if (!(seen & 1)) goto invalid;
    BridgeResultOwner* owner = bridge_results_lookup(token);
    if (!read) {
        if (!bridge_ok(out, capacity, id, owner ? "{\"freed\":true}" : "{\"freed\":false}")) return;
        if (owner && !bridge_results_free(token))
            bridge_err(out, capacity, id, -32005, "Result release failed");
        return;
    }
    if (!owner || !bridge_results_current(owner)) {
        if (owner) (void)bridge_results_free(token);
        bridge_err(out, capacity, id, -32004, "Result cursor expired"); return;
    }
    SvThunkVar selected = owner->value;
    const char* type = owner->type;
    if (path) {
        size_t j, n; yyjson_val* part;
        yyjson_arr_foreach(path, j, n, part) {
            if (yyjson_is_str(part)) {
                SvThunkVar child; char text[BRIDGE_METHOD_BYTES];
                (void)bridge_results_key(part, text);
                int error = bridge_results_property(&selected, text, &child);
                if (error) { bridge_err(out, capacity, id, error, "Result path unavailable"); return; }
                selected = child;
            } else {
                int index = 0, size = 0; const SvThunkVar* elements;
                (void)bridge_results_integer(part, &index);
                if (!sv_thunk_array_view(&selected, &elements, &size) || index >= size) goto invalid;
                selected = elements[index];
            }
            type = NULL;
        }
    }
    SvThunkBorrowedArray slice;
    int total = -1;
    if (selected.tag == SV_THUNK_TAG_ARRAY) {
        const SvThunkVar* elements;
        if (!sv_thunk_array_view(&selected, &elements, &total)) {
            bridge_err(out, capacity, id, -32005, "Invalid owned array"); return;
        }
        if (offset > total) goto invalid;
        int size = total - offset;
        if (size > limit) size = limit;
        memset(&slice, 0, sizeof(slice));
        slice.vt = SV_VA_VAR_ARRAY_VTABLE;
        slice.elements = size ? (uintptr_t)(elements + offset) : 0;
        slice.capacity = slice.count = size;
        /* Encoder-only shell: never native-copy or release this stack value. */
        selected = (SvThunkVar){SV_THUNK_TAG_ARRAY, (uintptr_t)&slice};
        type = NULL;
    } else if (seen & (4 | 8)) goto invalid;
    BridgeHandleCheckpoint checkpoint;
    bridge_handles_checkpoint(&checkpoint);
    char encoded[BRIDGE_RESULT_MAX_BYTES], response[BRIDGE_RESULT_MAX_BYTES];
    size_t length = bridge_encode_result(encoded, sizeof(encoded), &selected, type);
    if (length == BRIDGE_OVERFLOW || length == BRIDGE_ENCODING_ERROR) {
        bridge_handles_rollback(&checkpoint);
        bridge_err(out, capacity, id, length == BRIDGE_OVERFLOW ? -32006 : -32005,
                   "Result page cannot be encoded"); return;
    }
    int bytes = total >= 0
        ? snprintf(response, sizeof(response), "{\"value\":%s,\"count\":%d,\"offset\":%d}", encoded, total, offset)
        : snprintf(response, sizeof(response), "{\"value\":%s}", encoded);
    if (bytes < 0 || (size_t)bytes >= sizeof(response)) {
        bridge_handles_rollback(&checkpoint);
        bridge_err(out, capacity, id, -32006, "Result page exceeds byte limit"); return;
    }
    if (!bridge_ok(out, capacity, id, response)) bridge_handles_rollback(&checkpoint);
    return;
invalid:
    bridge_err(out, capacity, id, -32602, "Invalid result parameters or path");
}
#endif
