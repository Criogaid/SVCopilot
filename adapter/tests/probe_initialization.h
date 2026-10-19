/* Real deployed exports from the native worker and GUI, with no model calls. */
typedef struct { DWORD gui; int status; bool ready; } InitializationProbe;
static void initialization_main(void* parameter) {
    InitializationProbe* probe = parameter;
    probe->gui = GetCurrentThreadId();
    probe->status = api_sv_init();
    probe->ready = api_sv_is_ready();
}
static int initialization_probe(Capture* before, yyjson_mut_val* root) {
    yyjson_mut_doc* d = before->doc;
    int status = api_sv_init();
    bool ready = api_sv_is_ready();
    InitializationProbe probe = {0};
    bool completed = api_sv_run_on_main_thread(initialization_main, &probe);
    yyjson_mut_obj_add_sint(d, root, "initializationWorkerStatus", status);
    yyjson_mut_obj_add_bool(d, root, "readyWorker", ready);
    yyjson_mut_obj_add_sint(d, root, "initializationGuiStatus", probe.status);
    yyjson_mut_obj_add_bool(d, root, "readyGui", probe.ready);
    yyjson_mut_obj_add_uint(d, root, "initializationGui", probe.gui);
    return completed && status == SV_OK && probe.status == SV_OK && ready && probe.ready ? SV_OK : SV_ERR_NOT_READY;
}
