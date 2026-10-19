#ifndef SV_F0_CONTRACT_H
#define SV_F0_CONTRACT_H
#include "sv_sdk.h"
#include <limits.h>

/* Inclusive interval with an explicit caller capacity, without signed overflow
 * or an overflowing +1 for the full int64 range. Shared live/mock contract. */
static inline sv_error_t sv_f0_sample_count(int64_t begin, int64_t end, int32_t step,
                                           size_t capacity, size_t* out_count) {
    if (step <= 0 || end < begin) return SV_ERR_INVALID_ARG;
    const uint64_t unsigned_begin = (uint64_t)begin, unsigned_end = (uint64_t)end;
    const uint64_t intervals = (unsigned_end - unsigned_begin) / (uint32_t)step;
    const size_t count = intervals >= capacity ? capacity : (size_t)intervals + 1;
    if (count > INT32_MAX || count > SIZE_MAX / sizeof(sv_f0_sample_t)) return SV_ERR_OUT_OF_RANGE;
    *out_count = count;
    return SV_OK;
}
#endif
