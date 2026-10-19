#ifndef SV_AUTOMATION_CONTRACT_H
#define SV_AUTOMATION_CONTRACT_H
#include "sv_sdk.h"
#include <math.h>

/* Caller supplies the curve's actual definition. Never clamp SDK input. */
static inline sv_error_t sv_automation_value_validate(double value, double lower, double upper) {
    if (!isfinite(lower) || !isfinite(upper) || lower > upper) return SV_ERR_INTERNAL;
    return isfinite(value) && value >= lower && value <= upper ? SV_OK : SV_ERR_INVALID_ARG;
}
#endif
