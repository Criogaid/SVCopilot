/* Diagnostic DLL-local cache only. Run once on GUI before helper unload.
 * Native709960 releases a String owner without clearing its input slot.
 * Consume the shared owner before calling it so repeated/reentrant cleanup
 * cannot release a cached Identifier twice. The environment is borrowed. */
#ifndef SV_PROBE_THUNK_CACHE_H
#define SV_PROBE_THUNK_CACHE_H
static void probe_thunk_cache_clear_main(void* unused) {
    (void)unused;
    uintptr_t owned = s_ptrId;
    s_ptrId = 0;
    g_sessionEnv = NULL;
    if (owned) ((SvHostStringReleaseFn)SV_VA_JUCE_STRING_RELEASE)(&owned);
}
#endif
