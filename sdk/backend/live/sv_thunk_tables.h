#ifndef SV_THUNK_TABLES_H
#define SV_THUNK_TABLES_H
#include <stdint.h>

typedef struct {
    const char* name;      /* "Class.method" */
    uintptr_t   table;     /* method-closure vtable base */
    int         arity_min; /* inclusive; min=max=-1 means inherited unknown */
    int         arity_max; /* RV STATIC build131585: SV.create accepts1..2.
                           * pitch-control-mutations-v1/static-replay-v2;
                           * SCOPED LIVE factory-arity-v1/live-v2 + replay-v1:
                           * Point/Curve argc1/2, bridge/legacy reject0/3,
                           * actual C Note argc2/defaults/discard preserved.
                           * Legacy success is offline only; optional false,
                           * not every factory/coercion or native free traced.
                           * Other arities preserved, not newly verified. */
    const char* ret;       /* returned object class, NULL for scalar results;
                           * PitchControl is a verified Point/Curve family
                           * marker resolved by bridge RTTI before handle copy.
                           * pitch-controls-v1/fixed-replay-v1, build131585. */
} SvThunkTableEntry;

/* Fixed SDK getter/setter guards require a verified exact contract. Unknown
 * metadata must not silently authorize those native calls. */
static inline int sv_thunk_arity_is_exact(const SvThunkTableEntry* e, int count) {
    return e && count >= 0 && e->arity_min == count && e->arity_max == count;
}
static inline int sv_thunk_arity_known_accepts(const SvThunkTableEntry* e, int count) {
    return e && count >= 0 && e->arity_min >= 0 &&
           count >= e->arity_min && count <= e->arity_max;
}
/* Generic bridge/legacy dispatch retains its existing unknown-arity policy. */
static inline int sv_thunk_arity_accepts(const SvThunkTableEntry* e, int count) {
    return e && count >= 0 && ((e->arity_min == -1 && e->arity_max == -1) ||
                              sv_thunk_arity_known_accepts(e, count));
}

#ifdef __cplusplus
extern "C" {
#endif
extern const SvThunkTableEntry sv_thunk_tables[];
extern const int sv_thunk_table_count;
#ifdef __cplusplus
}
#endif

#endif /* SV_THUNK_TABLES_H */
