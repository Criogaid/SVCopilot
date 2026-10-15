/**
 * @file sv_rpc_dispatcher.h
 * @brief Unified JSON-RPC 2.0 Dispatcher for Synthesizer V Studio 2 SDK
 *
 * Implements a shared, cross-environment JSON-RPC dispatcher used identically by:
 * 1. Live In-Process Adapter (adapter/version.dll running inside host)
 * 2. Standalone Mock Server (sdk/bin/sv_mock_server.exe running offline)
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
 * @param json_request Incoming JSON string (e.g. {"jsonrpc":"2.0","method":"sv_playback_play","id":1})
 * @param out_response Buffer to write serialized JSON response
 * @param max_response_len Size of out_response buffer
 * @return int 0 on success, negative error code on fatal parsing error
 */
int sv_rpc_dispatch(const char* json_request, char* out_response, size_t max_response_len);

#ifdef __cplusplus
}
#endif

#endif /* SV_RPC_DISPATCHER_H */
