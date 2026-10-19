/* Public-only FFI descriptor for the live probe; offsetof comes from the same
 * C compiler/header as the SDK, rather than a second handwritten native layout. */
#include "sv_sdk.h"
#include <stdio.h>
#define FIELD(member, kind) printf("{\"path\":\"" #member "\",\"kind\":\"" kind "\",\"offset\":%llu},", (unsigned long long)offsetof(sv_fx_params_v2_t, member))
#define FILTER(index) FIELD(postRoomEq.filters[index].freq, "double"); FIELD(postRoomEq.filters[index].gain, "double"); FIELD(postRoomEq.filters[index].q, "double")
int main(void) {
    printf("{\"size\":%llu,\"types\":{\"clean\":%d,\"hall\":%d,\"room\":%d},\"fields\":[",
           (unsigned long long)sizeof(sv_fx_params_v2_t), SV_FX_REVERB_CLEAN, SV_FX_REVERB_HALL, SV_FX_REVERB_ROOM);
    FIELD(room.enabled, "bool"); FIELD(room.positionX, "double"); FIELD(room.positionY, "double");
    FIELD(room.size, "double"); FIELD(room.reflectionGain, "double");
    FIELD(postRoomEq.enabled, "bool"); FILTER(0); FILTER(1); FILTER(2);
    FIELD(postRoomEq.lowShelf.freq, "double"); FIELD(postRoomEq.lowShelf.gain, "double");
    FIELD(compressor.enabled, "bool"); FIELD(compressor.attack, "double");
    FIELD(compressor.ratio, "double"); FIELD(compressor.threshold, "double");
    FIELD(reverb.enabled, "bool"); FIELD(reverb.type, "type"); FIELD(reverb.preDelay, "double");
    FIELD(reverb.decay, "double");
    printf("{\"path\":\"reverb.dryWetRatio\",\"kind\":\"double\",\"offset\":%llu}]}\n",
           (unsigned long long)offsetof(sv_fx_params_v2_t, reverb.dryWetRatio));
    return 0;
}
