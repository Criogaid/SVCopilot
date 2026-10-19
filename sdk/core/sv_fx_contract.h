/* Public full-snapshot FX input policy, independent of host storage. */
#ifndef SV_FX_CONTRACT_H
#define SV_FX_CONTRACT_H
#include "sv_sdk.h"
#include <math.h>
#include <float.h>

/* Accept the decimal interval and its exact float32 endpoint projections.
 * No tolerance: a neighboring double outside these values is invalid. */
static inline bool sv_fx_in_range(double value, double lower, double upper) {
    return isfinite(value) && ((value >= lower && value <= upper) ||
           value == (double)(float)lower || value == (double)(float)upper);
}

static inline sv_error_t sv_fx_validate(const sv_fx_params_v2_t* value) {
    if (!value) return SV_ERR_NULL_PTR;
    if (!sv_fx_in_range(value->room.positionX, -FLT_MAX, FLT_MAX) ||
        !sv_fx_in_range(value->room.positionY, -FLT_MAX, FLT_MAX) ||
        !sv_fx_in_range(value->room.size, 5, 30) ||
        !sv_fx_in_range(value->room.reflectionGain, -15, 15) ||
        !sv_fx_in_range(value->postRoomEq.lowShelf.freq, 20, 20000) ||
        !sv_fx_in_range(value->postRoomEq.lowShelf.gain, -24, 24) ||
        !sv_fx_in_range(value->compressor.attack, 0, .5) ||
        !sv_fx_in_range(value->compressor.ratio, 1, 40) ||
        !sv_fx_in_range(value->compressor.threshold, -70, 12) ||
        !sv_fx_in_range(value->reverb.preDelay, 0, .2) ||
        !sv_fx_in_range(value->reverb.decay, .1, 10) ||
        !sv_fx_in_range(value->reverb.dryWetRatio, 0, 1) ||
        value->reverb.type < SV_FX_REVERB_CLEAN || value->reverb.type > SV_FX_REVERB_ROOM)
        return SV_ERR_INVALID_ARG;
    for (int i = 0; i < SV_FX_EQ_FILTER_COUNT; i++) {
        const sv_fx_filter_t* filter = &value->postRoomEq.filters[i];
        if (!sv_fx_in_range(filter->freq, 25, 19500) ||
            !sv_fx_in_range(filter->gain, -24, 24) ||
            !sv_fx_in_range(filter->q, .1, 18)) return SV_ERR_INVALID_ARG;
    }
    return SV_OK;
}
#endif
