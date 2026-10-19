/* Caller-owned fixed descriptor bounds; no host inspection or native ABI.
 * Encoding checks belong to each backend, after these terminator checks. */
#ifndef SV_DATABASE_CONTRACT_H
#define SV_DATABASE_CONTRACT_H
#include "sv_sdk.h"
#include <string.h>
static inline sv_error_t sv_database_desc_validate(const sv_database_desc_t* desc) {
    if(!desc)return SV_ERR_NULL_PTR;
    const char* fields[]={desc->name,desc->language,desc->phoneset,desc->language_override,
                         desc->phoneset_override,desc->backend,desc->version};
    const size_t capacities[]={sizeof(desc->name),sizeof(desc->language),sizeof(desc->phoneset),
                               sizeof(desc->language_override),sizeof(desc->phoneset_override),
                               sizeof(desc->backend),sizeof(desc->version)};
    for(size_t i=0;i<sizeof(fields)/sizeof(fields[0]);i++)
        if(!memchr(fields[i],0,capacities[i]))return SV_ERR_INVALID_ARG;
    return desc->name[0]?SV_OK:SV_ERR_INVALID_ARG;
}
#endif
