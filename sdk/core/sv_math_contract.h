/* Shared musical conversions. Build 131585 arithmetic evidence: math/static.
 * No host calls or model state. Float narrowing and operation order follow
 * the official numeric closures; CRT last-bit/FP-status parity is not assumed. */
#ifndef SV_MATH_CONTRACT_H
#define SV_MATH_CONTRACT_H
#include "sv_sdk.h"
#include <math.h>
#include <string.h>

static inline int64_t sv_math_to_int64(double value) {
    /* Match the result of x64 truncating conversion, including indefinite. */
    if (!(value >= -0x1p63 && value < 0x1p63)) return INT64_MIN;
    return (int64_t)value;
}

static inline double sv_math_pitch_to_freq(double pitch) {
    return (double)(float)(440.0 * pow(2.0, ((double)(float)pitch - 69.0) / 12.0));
}

static inline double sv_math_freq_to_pitch(double freq) {
    return (double)(float)(log2((double)(float)freq / 440.0) * 12.0 + 69.0);
}

static inline int64_t sv_math_seconds_to_blick(double seconds, double bpm) {
    return sv_math_to_int64(seconds * (double)SV_BLICK_PER_QUARTER * bpm / 60.0);
}

static inline double sv_math_blick_to_seconds(int64_t blick, double bpm) {
    return (double)blick * 60.0 / bpm / (double)SV_BLICK_PER_QUARTER;
}

static inline int64_t sv_math_quarter_to_blick(double quarters) {
    return sv_math_to_int64(quarters * (double)SV_BLICK_PER_QUARTER);
}

static inline double sv_math_blick_to_quarter(int64_t blick) {
    return (double)blick / (double)SV_BLICK_PER_QUARTER;
}

static inline int64_t sv_math_blick_round_div(int64_t val, int64_t unit) {
    if (unit == 0) return val; /* Existing SDK fallback; native unit0 can fault. */
    if (!val) return 0;
    /* Native ADD/SUB wrap at 64 bits. Use unsigned arithmetic to avoid C UB.
     * Preserve its asymmetric negative branch, even for odd units and unit1. */
    uint64_t adjusted = (uint64_t)val;
    if (val > 0) adjusted += (uint64_t)(unit / 2);
    else adjusted = adjusted - (uint64_t)(unit / 2) + 1;
    int64_t numerator;
    memcpy(&numerator, &adjusted, sizeof(numerator));
    return numerator / unit;
}
#endif
