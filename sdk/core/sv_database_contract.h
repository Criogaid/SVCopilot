/* Caller-owned descriptor bounds and installed-version selectors; no host ABI.
 * Descriptor encoding checks belong to each backend after terminator checks. */
#ifndef SV_DATABASE_CONTRACT_H
#define SV_DATABASE_CONTRACT_H
#include "sv_sdk.h"
#include <string.h>
static inline bool sv_database_key_text_valid(const char* text, size_t capacity) {
    size_t length = 0;
    while (length < capacity && text[length]) length++;
    if (!length || length == capacity) return false;
    const unsigned char* bytes = (const unsigned char*)text;
    for (size_t i = 0; i < length;) {
        unsigned char lead = bytes[i++];
        if (lead < 0x80) continue;
        size_t continuation;
        unsigned char low = 0x80, high = 0xbf;
        if (lead >= 0xc2 && lead <= 0xdf) continuation = 1;
        else if (lead >= 0xe0 && lead <= 0xef) {
            continuation = 2;
            if (lead == 0xe0) low = 0xa0;
            if (lead == 0xed) high = 0x9f;
        } else if (lead >= 0xf0 && lead <= 0xf4) {
            continuation = 3;
            if (lead == 0xf0) low = 0x90;
            if (lead == 0xf4) high = 0x8f;
        } else return false;
        if (continuation > length - i || bytes[i] < low || bytes[i] > high) return false;
        i++;
        for (size_t j = 1; j < continuation; j++, i++)
            if (bytes[i] < 0x80 || bytes[i] > 0xbf) return false;
    }
    return true;
}
static inline sv_error_t sv_installed_database_key_validate(const char* name, const char* version) {
    if (!name || !version) return SV_ERR_NULL_PTR;
    return sv_database_key_text_valid(name, sizeof(((sv_database_desc_t*)0)->name)) &&
           sv_database_key_text_valid(version, sizeof(((sv_database_desc_t*)0)->version))
        ? SV_OK : SV_ERR_INVALID_ARG;
}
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
