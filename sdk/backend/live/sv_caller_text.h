/* Private SDK UTF-8 return storage. No native String reference escapes here.
 * Each getter owns a separate slot; adopt runs on the original calling fiber,
 * after synchronous GUI copying. Only successful adoption replaces old text.
 * FLS releases the last malloc-owned copy on caller thread/fiber exit. */
#ifndef SV_CALLER_TEXT_H
#define SV_CALLER_TEXT_H
#include <windows.h>
#include <stdlib.h>

typedef struct { INIT_ONCE once; DWORD slot; } SvCallerText;
#define SV_CALLER_TEXT_INIT { INIT_ONCE_STATIC_INIT, FLS_OUT_OF_INDEXES }

static VOID CALLBACK sv_caller_text_free(PVOID text) { free(text); }
static BOOL CALLBACK sv_caller_text_init(PINIT_ONCE once, PVOID parameter, PVOID* context) {
    (void)once; (void)context;
    SvCallerText* cache = (SvCallerText*)parameter;
    cache->slot = FlsAlloc(sv_caller_text_free);
    return cache->slot != FLS_OUT_OF_INDEXES;
}

/* Consumes text on every path. Failure preserves the last successful view. */
static inline const char* sv_caller_text_adopt(SvCallerText* cache, char* text) {
    if (!text) return "";
    if (!InitOnceExecuteOnce(&cache->once, sv_caller_text_init, cache, NULL)) {
        free(text); return "";
    }
    char* previous = (char*)FlsGetValue(cache->slot);
    if (!FlsSetValue(cache->slot, text)) { free(text); return ""; }
    free(previous);
    return text;
}
#endif
