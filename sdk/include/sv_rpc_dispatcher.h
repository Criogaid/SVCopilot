/**
 * @file sv_rpc_dispatcher.h
 * @brief Unified JSON-RPC 2.0 Dispatcher for Synthesizer V Studio 2 SDK
 *
 * Shared envelope/response rules for the live dwmapi.dll and offline mock DLL.
 * Supported methods differ; mock success is not evidence of live host support.
 */

#ifndef SV_RPC_DISPATCHER_H
#define SV_RPC_DISPATCHER_H

#include "sv_sdk.h"
#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

#define SV_DEFAULT_RPC_PORT 28765

/**
 * @brief Process an incoming JSON-RPC 2.0 request string and produce a JSON response.
 *
 * @param json_request Borrowed NUL-terminated UTF-8 JSON object. method is a
 * nonempty string of at most95 bytes; ID is string/number/null. Missing ID
 * receives a null-ID reply (compatibility behavior, not notification handling).
 * jsonrpc may be omitted for legacy callers; if present it must be "2.0".
 * params, when present, must be an object; batch requests are not supported.
 * Duplicate method/id/jsonrpc/params members are rejected before dispatch.
 * @param out_response Separate writable storage; no overlap with json_request.
 * @param max_response_len Storage size including NUL, at least64 bytes.
 * @return 0 means a complete JSON response, including protocol/backend errors.
 * Parse errors are JSON -32700; invalid envelopes -32600, invalid params -32602.
 * Returns -1 for NULL arguments, capacity<64 or an unrepresentable response;
 * supplied output is then empty when capacity>0. A backend action may already
 * have completed before a response encoding/size failure; do not blindly retry.
 * This entry owns request/ID copies only until return and retains no caller
 * storage. It does not begin/end a script session around every method.
 */
int sv_rpc_dispatch(const char* json_request, char* out_response, size_t max_response_len);

#ifdef __cplusplus
}
#endif

#endif /* SV_RPC_DISPATCHER_H */
