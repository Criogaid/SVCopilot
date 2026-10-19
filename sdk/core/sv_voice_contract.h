/* Scalar subset accepted without triggering the host's silent numeric clamps.
 * First five fields are forwarded as floats, including NaN/Inf; they do not
 * have the inherited UI-slider bounds. NaNs follow native conversion rules.
 * This validates caller data only, without inspecting any host object. */
#ifndef SV_VOICE_CONTRACT_H
#define SV_VOICE_CONTRACT_H
#include "sv_sdk.h"
#include <string.h>
static inline sv_error_t sv_voice_fields_validate(const sv_voice_info_t* voice,uint32_t mask) {
    if(!voice)return SV_ERR_NULL_PTR;
    if(!mask||(mask&~SV_VOICE_F_ALL))return SV_ERR_INVALID_ARG;
    if(!memchr(voice->vdbUri,0,sizeof(voice->vdbUri)))return SV_ERR_INVALID_ARG;
    if((mask&SV_VOICE_F_SINGERS)&&(voice->numSingers<1||voice->numSingers>16))return SV_ERR_INVALID_ARG;
    if((mask&SV_VOICE_F_CONSONANT)&&(voice->consonantStrength<0.0f||voice->consonantStrength>2.0f))return SV_ERR_INVALID_ARG;
    if((mask&SV_VOICE_F_SPACING)&&(voice->stereoSpacing<0.5f||voice->stereoSpacing>2.0f))return SV_ERR_INVALID_ARG;
    return SV_OK;
}
#endif
