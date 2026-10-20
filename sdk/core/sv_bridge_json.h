#ifndef SV_BRIDGE_JSON_H
#define SV_BRIDGE_JSON_H
#include "../third_party/yyjson/yyjson.h"
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/* Wire limits and tests: docs/BRIDGE_JSON.md. */
#define BRIDGE_MAX_HANDLES 512
#define BRIDGE_MAX_HANDLE_ID INT32_MAX
#define BRIDGE_MAX_ARGS 8
#define BRIDGE_METHOD_BYTES 96
#define BRIDGE_ARG_STRING_BYTES 256
#define BRIDGE_RESULT_MAX_BYTES 2048
#define BRIDGE_RESULT_MAX_ELEMENTS 512
#define BRIDGE_RESULT_MAX_DEPTH 8
#define BRIDGE_ARGUMENT_MAX_BYTES 8192
/* Whole argument tree, shared by live/mock before backend interpretation. */
bool bridge_validate_arguments(yyjson_val* arguments);
#define BRIDGE_OVERFLOW ((size_t)-1)
#define BRIDGE_ENCODING_ERROR ((size_t)-2)

size_t bridge_write_json(char* out, size_t max, yyjson_mut_val* value);
void bridge_err(char* out, size_t max, const char* id, int code, const char* msg);
/* True only when the complete success envelope fits. False writes the existing
 * bounded error response; callers with deferred side effects must not commit. */
bool bridge_ok(char* out, size_t max, const char* id, const char* result_json);
bool bridge_copy_string(yyjson_val* value, char* out, size_t max);
int bridge_json_get_handle(yyjson_val* value);
/* Opaque positive int32 tokens, 512 simultaneous slots. A slot remembers its
 * last token across free/reset; exhaustion retires it instead of wrapping.
 * Wire identity only: no guarantee about the backend model's lifetime.
 * Boundary/exhaustion coverage: sdk/tests/test_bridge_json.c; wire contract
 * and backend evidence: docs/BRIDGE_JSON.md. */
int bridge_handle_slot(int token);
int bridge_handle_next_token(int slot, int previous_token);
void bridge_dispatch(const char* op, const char* request, char* out, size_t capacity);
/* The selected backend consumes validated envelope members synchronously. */
void bridge_dispatch_parsed(const char* op, yyjson_val* params,
                            char* out, size_t capacity, const char* encoded_id);
bool sv_rpc_scalar(const char* request, const char* method, char* out, size_t capacity);
bool sv_rpc_singers(const char* request, const char* method, char* out, size_t capacity);
bool sv_rpc_installed_database(const char* request, const char* method, char* out, size_t capacity);
/* One synchronous owner for dispatcher envelope validation and response checks.
 * begin writes protocol errors and returns false; end always releases ownership.
 * Callers first reject NULL arguments/capacity<64. No backend call on false. */
typedef struct {
    yyjson_doc* document;
    yyjson_val* id;
    char* encoded_id;
    const char* method;
} SvRpcEnvelope;
bool sv_rpc_request_begin(SvRpcEnvelope* envelope, const char* request, char* out, size_t capacity);
int sv_rpc_response_end(SvRpcEnvelope* envelope, char* out, size_t capacity);
#endif
