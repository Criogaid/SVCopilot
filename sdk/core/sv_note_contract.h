#ifndef SV_NOTE_CONTRACT_H
#define SV_NOTE_CONTRACT_H
#include <stdbool.h>
#include <stdint.h>
#include <math.h>

/* Note pitch converts toward zero before checking the integer MIDI bounds.
 * Check the equivalent finite domain before the C cast to avoid undefined
 * conversion for NaN, infinity or values outside the integer type. */
static inline bool sv_note_pitch_value(double value, int32_t* out) {
    if (!isfinite(value) || value <= -1.0 || value >= 128.0) return false;
    *out = (int32_t)value;
    return true;
}
#endif
