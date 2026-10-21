/* Shared bridge envelope, encoding and wire limits; no backend object access. */
#include "sv_bridge_json.h"
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static bool bridge_argument_value(yyjson_val* v,unsigned depth,size_t* nodes,size_t* bytes) {
    if(depth>BRIDGE_RESULT_MAX_DEPTH||!*nodes)return false;
    --*nodes;
    if(yyjson_is_str(v)) {
        size_t n=yyjson_get_len(v);
        if(n>=BRIDGE_ARG_STRING_BYTES||n>*bytes||memchr(yyjson_get_str(v),0,n))return false;
        *bytes-=n;return true;
    }
    if(yyjson_is_int(v))return !yyjson_is_uint(v)||yyjson_get_uint(v)<=INT64_MAX;
    if(yyjson_is_num(v))return isfinite(yyjson_get_num(v));
    if(yyjson_is_null(v)||yyjson_is_bool(v))return true;
    if(yyjson_is_arr(v)) {
        size_t i,n;yyjson_val* child;
        yyjson_arr_foreach(v,i,n,child)if(!bridge_argument_value(child,depth+1,nodes,bytes))return false;
        return true;
    }
    if(yyjson_is_obj(v)) {
        size_t i,n;yyjson_val *key,*child;
        yyjson_obj_foreach(v,i,n,key,child) {
            size_t length=yyjson_get_len(key);
            if(!length||length>=BRIDGE_METHOD_BYTES||length>*bytes||memchr(yyjson_get_str(key),0,length)||
               yyjson_equals_str(key,"__ptr__"))return false;
            *bytes-=length;
            /* Duplicate keys must not create competing native properties. */
            size_t j,m;yyjson_val *prior,*ignored;
            yyjson_obj_foreach(v,j,m,prior,ignored) {
                if(j>=i)break;
                if(yyjson_equals(prior,key))return false;
            }
            if(!bridge_argument_value(child,depth+1,nodes,bytes))return false;
        }
        yyjson_val* handle=yyjson_obj_get(v,"__handle__");
        if(handle) {
            if(bridge_json_get_handle(handle)<0||yyjson_obj_size(v)>2)return false;
            yyjson_val* type=yyjson_obj_get(v,"__type__");
            if(yyjson_obj_size(v)==2&&(!type||!yyjson_is_str(type)))return false;
        }
        return true;
    }
    return false;
}

bool bridge_validate_arguments(yyjson_val* arguments) {
    if(!arguments)return true;
    if(!yyjson_is_arr(arguments)||yyjson_arr_size(arguments)>BRIDGE_MAX_ARGS)return false;
    size_t nodes=BRIDGE_RESULT_MAX_ELEMENTS,bytes=BRIDGE_ARGUMENT_MAX_BYTES;
    size_t i,n;yyjson_val* value;
    yyjson_arr_foreach(arguments,i,n,value)
        if(!bridge_argument_value(value,0,&nodes,&bytes))return false;
    return true;
}

size_t bridge_write_json(char* out, size_t max, yyjson_mut_val* value) {
    size_t len = 0;
    char* json = yyjson_mut_val_write(value, 0, &len);
    if (!json) return BRIDGE_ENCODING_ERROR;
    size_t result = len < max ? len : BRIDGE_OVERFLOW;
    if (len < max) memcpy(out, json, len + 1);
    free(json);
    return result;
}

void bridge_err(char* out, size_t max, const char* id, int code, const char* msg) {
    yyjson_mut_doc* doc = yyjson_mut_doc_new(NULL);
    yyjson_mut_val* root = yyjson_mut_obj(doc);
    yyjson_mut_val* error = yyjson_mut_obj(doc);
    bool ok = yyjson_mut_obj_add_str(doc, root, "jsonrpc", "2.0")
        && yyjson_mut_obj_add_val(doc, root, "id", yyjson_mut_raw(doc, id))
        && yyjson_mut_obj_add_int(doc, error, "code", code)
        && yyjson_mut_obj_add_str(doc, error, "message", msg)
        && yyjson_mut_obj_add_val(doc, root, "error", error);
    size_t len = ok ? bridge_write_json(out, max, root) : BRIDGE_ENCODING_ERROR;
    yyjson_mut_doc_free(doc);
    if (len == BRIDGE_ENCODING_ERROR || len == BRIDGE_OVERFLOW) {
        /* Never publish a truncated JSON document. */
        const char fallback[] = "{\"jsonrpc\":\"2.0\",\"id\":null,\"error\":{\"code\":-32603,\"message\":\"response encoding failed\"}}";
        if (max >= sizeof(fallback)) memcpy(out, fallback, sizeof(fallback));
        else if (max) out[0] = 0;
    }
}

bool bridge_ok(char* out, size_t max, const char* id, const char* result_json) {
    int len = snprintf(out, max, "{\"jsonrpc\":\"2.0\",\"id\":%s,\"result\":%s}", id, result_json);
    if (len < 0 || (size_t)len >= max) {
        bridge_err(out, max, id, -32006, "resultTooLarge");
        return false;
    }
    return true;
}

bool bridge_copy_string(yyjson_val* value, char* out, size_t max) {
    const char* str = yyjson_get_str(value);
    size_t len = yyjson_get_len(value);
    if (!str || len >= max || memchr(str, 0, len)) return false;
    memcpy(out, str, len + 1);
    return true;
}

int bridge_json_get_handle(yyjson_val* value) {
    if (!yyjson_is_num(value)) return -1;
    double number = yyjson_get_num(value);
    if (!isfinite(number) || number < 1 || number > BRIDGE_MAX_HANDLE_ID || trunc(number) != number) return -1;
    return (int)number;
}

int bridge_handle_slot(int token) {
    if (token < 1 || token > BRIDGE_MAX_HANDLE_ID) return -1;
    return (token - 1) % BRIDGE_MAX_HANDLES + 1;
}

int bridge_handle_next_token(int slot, int previous_token) {
    if (slot < 1 || slot > BRIDGE_MAX_HANDLES) return -1;
    if (!previous_token) return slot;
    if (bridge_handle_slot(previous_token) != slot ||
        previous_token > BRIDGE_MAX_HANDLE_ID - BRIDGE_MAX_HANDLES) return -1;
    return previous_token + BRIDGE_MAX_HANDLES;
}

bool sv_rpc_request_begin(SvRpcEnvelope* envelope, const char* request, char* out, size_t capacity) {
    *envelope = (SvRpcEnvelope){0};
    out[0] = 0;
    envelope->document = yyjson_read(request, strlen(request), 0);
    if (!envelope->document) {
        bridge_err(out, capacity, "null", -32700, "invalid JSON");
        return false;
    }
    yyjson_val* root = yyjson_doc_get_root(envelope->document);
    yyjson_val* id = yyjson_obj_get(root, "id");
    bool valid_id = !id || yyjson_is_str(id) || yyjson_is_num(id) || yyjson_is_null(id);
    /* Reject ambiguous envelope members before any route can cause side effects. */
    unsigned seen = 0;
    bool duplicate = false;
    size_t index, count; yyjson_val *key, *value;
    yyjson_obj_foreach(root, index, count, key, value) {
        unsigned bit = yyjson_equals_str(key, "method") ? 1u : yyjson_equals_str(key, "id") ? 2u :
                       yyjson_equals_str(key, "params") ? 4u : yyjson_equals_str(key, "jsonrpc") ? 8u : 0u;
        if (seen & bit) duplicate = true;
        seen |= bit;
    }
    if (!yyjson_is_obj(root) || !valid_id || duplicate) {
        bridge_err(out, capacity, "null", -32600, "invalid request envelope");
        return false;
    }
    envelope->id = id;
    envelope->encoded_id = id ? yyjson_val_write(id, 0, NULL) : NULL;
    if (id && !envelope->encoded_id) {
        envelope->id = NULL;
        bridge_err(out, capacity, "null", -32603, "id encoding failed");
        return false;
    }
    const char* encoded = envelope->encoded_id ? envelope->encoded_id : "null";
    yyjson_val* version = yyjson_obj_get(root, "jsonrpc");
    yyjson_val* method = yyjson_obj_get(root, "method");
    if ((version && !yyjson_equals_str(version, "2.0")) || !yyjson_is_str(method) ||
        !yyjson_get_len(method) || yyjson_get_len(method) >= BRIDGE_METHOD_BYTES ||
        memchr(yyjson_get_str(method), 0, yyjson_get_len(method))) {
        bridge_err(out, capacity, encoded, -32600, "invalid request version or method");
        return false;
    }
    yyjson_val* params = yyjson_obj_get(root, "params");
    if (params && !yyjson_is_obj(params)) {
        bridge_err(out, capacity, encoded, -32602, "params must be an object");
        return false;
    }
    envelope->method = yyjson_get_str(method);
    return true;
}

static bool rpc_response_valid(const SvRpcEnvelope* envelope, const char* out, size_t capacity) {
    size_t length = strnlen(out, capacity);
    if (!length || length == capacity) return false;
    yyjson_doc* document = yyjson_read(out, length, 0);
    yyjson_val* root = yyjson_doc_get_root(document);
    yyjson_val* id = yyjson_obj_get(root, "id");
    yyjson_val* error = yyjson_obj_get(root, "error");
    bool valid = yyjson_is_obj(root) && yyjson_equals_str(yyjson_obj_get(root, "jsonrpc"), "2.0") &&
                 id && (envelope->id ? yyjson_equals(id, envelope->id) : yyjson_is_null(id)) &&
                 (!!yyjson_obj_get(root, "result") != !!error) &&
                 (!error || (yyjson_is_obj(error) && yyjson_is_int(yyjson_obj_get(error, "code")) &&
                             yyjson_is_str(yyjson_obj_get(error, "message"))));
    yyjson_doc_free(document);
    return valid;
}

int sv_rpc_response_end(SvRpcEnvelope* envelope, char* out, size_t capacity) {
    bool valid = rpc_response_valid(envelope, out, capacity);
    if (!valid) {
        bool full = strnlen(out, capacity) >= capacity - 1;
        bridge_err(out, capacity, envelope->encoded_id ? envelope->encoded_id : "null",
                   full ? -32006 : -32603, full ? "resultTooLarge" : "invalid backend response");
        valid = rpc_response_valid(envelope, out, capacity);
    }
    free(envelope->encoded_id);
    yyjson_doc_free(envelope->document);
    *envelope = (SvRpcEnvelope){0};
    if (!valid) out[0] = 0;
    return valid ? 0 : -1;
}

void bridge_dispatch(const char* op, const char* request, char* out, size_t capacity) {
    yyjson_doc* doc = yyjson_read(request, strlen(request), 0);
    if (!doc) {
        bridge_err(out, capacity, "null", -32700, "invalid JSON");
        return;
    }
    yyjson_val* root = yyjson_doc_get_root(doc);
    yyjson_val* id = yyjson_obj_get(root, "id");
    yyjson_val* params = yyjson_obj_get(root, "params");
    bool valid_id = !id || yyjson_is_str(id) || yyjson_is_num(id) || yyjson_is_null(id);
    char* encoded_id = id && valid_id ? yyjson_val_write(id, 0, NULL) : NULL;
    const char* req_id = encoded_id ? encoded_id : "null";
    if (!yyjson_is_obj(root) || !valid_id)
        bridge_err(out, capacity, req_id, -32600, "request must be an object with a string, number or null id");
    else if (id && !encoded_id)
        bridge_err(out, capacity, "null", -32603, "id encoding failed");
    else if (!yyjson_is_obj(params))
        bridge_err(out, capacity, req_id, -32602, "params must be an object");
    else
        bridge_dispatch_parsed(op, params, out, capacity, req_id);
    free(encoded_id);
    yyjson_doc_free(doc);
}
