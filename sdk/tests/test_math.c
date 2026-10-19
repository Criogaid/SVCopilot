/* Public C regressions for discrepancies found in build 131585 closures. */
#include "sv_sdk.h"
#include <assert.h>
#include <math.h>
#include <stdio.h>

int main(void) {
    const struct { int64_t value, unit, expected; } division[] = {
        {15,10,2}, {14,10,1}, {-15,10,-1}, {-16,10,-2}, {0,10,0},
        {10,1,10}, {-1,1,0}, {-2,3,0},
        {INT64_MAX,2,INT64_MIN/2}, {INT64_MIN,2,INT64_MIN/2},
        {17,0,17}, {17,-2,-8}, {INT64_MIN,-1,INT64_MAX}
    };
    for (size_t i=0;i<sizeof(division)/sizeof(division[0]);++i)
        assert(sv_blick_round_div(division[i].value,division[i].unit)==division[i].expected);
    assert(sv_pitch_to_freq(69.0)==440.0);
    assert(sv_pitch_to_freq(69.0000001)==440.0); /* Official input is float. */
    assert(sv_freq_to_pitch(440.0000001)==69.0);
    assert(isinf(sv_freq_to_pitch(0.0)) && sv_freq_to_pitch(0.0)<0);
    assert(isnan(sv_freq_to_pitch(-1.0)));
    assert(sv_seconds_to_blick(1.0,120.0)==1411200000LL);
    assert(sv_seconds_to_blick(0.3,93.234)==328929552LL); /* Old order lost one blick. */
    assert(sv_seconds_to_blick(1.0,0.0)==0);
    assert(sv_seconds_to_blick(1.0,-60.0)==-705600000LL);
    assert(sv_seconds_to_blick(INFINITY,120.0)==INT64_MIN);
    assert(sv_quarter_to_blick(0.5)==352800000LL);
    assert(sv_quarter_to_blick(-0.5)==-352800000LL);
    assert(sv_quarter_to_blick(NAN)==INT64_MIN);
    assert(sv_quarter_to_blick(0x1p63)==INT64_MIN);
    assert(sv_blick_to_quarter(352800000)==0.5);
    assert(sv_blick_to_seconds(1411200000LL,120.0)==1.0);
    assert(isinf(sv_blick_to_seconds(1,0.0)));
    assert(isnan(sv_blick_to_seconds(0,0.0)));
    puts("Public musical conversions: passed");
    return 0;
}
