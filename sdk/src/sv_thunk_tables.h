#ifndef SV_THUNK_TABLES_H
#define SV_THUNK_TABLES_H
#include <stdint.h>

typedef struct {
    const char* name;      /* "Class.method" */
    uintptr_t   table;     /* method-closure vtable base */
    int         arity;     /* argument count; -1 = unknown */
    const char* ret;       /* returned object class, NULL for scalar results */
} SvThunkTableEntry;

#ifdef __cplusplus
extern "C" {
#endif
extern const SvThunkTableEntry sv_thunk_tables[];
extern const int sv_thunk_table_count;
#ifdef __cplusplus
}
#endif

#endif /* SV_THUNK_TABLES_H */
