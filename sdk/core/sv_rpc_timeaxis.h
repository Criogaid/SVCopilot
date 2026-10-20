#ifndef SV_RPC_TIMEAXIS_H
#define SV_RPC_TIMEAXIS_H
#include <stdbool.h>
#include <stddef.h>

/* Legacy tempo/meter write routes. Uses the public SDK on the GUI thread;
 * returns false without touching out when method belongs to another owner.
 * Invalid parameters and an undersized success response never call the SDK. */
bool sv_rpc_timeaxis(const char* request, const char* method, char* out, size_t capacity);
#endif
