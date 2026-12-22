// Exercise the same plugin code twice on a single UI thread and model service.
#define sv_plugin_init analyze_once
#include "../src/plugin.c"
#undef sv_plugin_init

__declspec(dllexport) const char *__cdecl sv_plugin_init(const SvPluginContext *ctx) {
    const char *error = analyze_once(ctx);
    if (error) return error;
    if (rename("result.json", "first.json") || rename("input.f32", "first.f32") ||
        rename("second.f32", "input.f32")) return "Cannot switch the isolated test input.";
    return analyze_once(ctx);
}
