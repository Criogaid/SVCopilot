/* Official setter, fixed admitted graph only. No raw model writes. */
#include "attribute_result_bits.h"
typedef struct { Capture* capture;yyjson_val* request;yyjson_mut_val* out;DWORD gui;int status,finish;bool called; } AttrWrite;
static void attr_cache_clear_main(void* unused) {
    (void)unused;if(s_ptrId)((SvHostStringReleaseFn)SV_VA_JUCE_STRING_RELEASE)(&s_ptrId);
}
static void attr_write_main(void* parameter) {
    AttrWrite* c=parameter;Capture* capture=c->capture;yyjson_mut_doc* d=capture->doc;yyjson_mut_val* out=c->out;
    c->gui=GetCurrentThreadId();c->status=SV_ERR_INVALID_ARG;c->finish=SV_OK;
    const char* mode=yyjson_get_str(yyjson_obj_get(c->request,"attributeInput"));
    if(!mode||(strcmp(mode,"sparse")&&strcmp(mode,"full")&&strcmp(mode,"empty-object")&&strcmp(mode,"empty-array")&&strcmp(mode,"finite-bounds")&&strcmp(mode,"quiet-nan")&&strcmp(mode,"typed-coercions")&&strcmp(mode,"nonarray-phonemes")&&strcmp(mode,"mixed-phonemes")&&strcmp(mode,"filtered-phonemes")))return;
    unsigned mxcsr=_mm_getcsr();yyjson_mut_obj_add_uint(d,out,"mxcsr",mxcsr);
    if(!strcmp(mode,"quiet-nan")&&!(mxcsr&_MM_MASK_INVALID)){c->status=SV_ERR_NOT_READY;return;}
    NoteTarget t={.project=capture->project,.query=yyjson_obj_get(c->request,"attributeTarget")};note_target_main(&t);
    if(!t.attached)return;
    const SvThunkTableEntry* entry=NULL;
    for(int i=0;i<sv_thunk_table_count;i++)if(!strcmp(sv_thunk_tables[i].name,"Note.setAttributes")){entry=&sv_thunk_tables[i];break;}
    if(!sv_thunk_arity_is_exact(entry,1)){c->status=SV_ERR_UNSUPPORTED;return;}
    AttributeInput input;bool built=attr_input_build(&input,mode);c->status=built?SV_OK:SV_ERR_NOT_READY;
    bool owned=false;
    if(built) {
        owned=!api_sv_session_is_active();if(owned)c->status=api_sv_session_begin();
        if(c->status==SV_OK)c->status=api_sv_session_wire();
        g_sessionEnv=api_sv_session_env();
        if(c->status==SV_OK)c->status=api_sv_project_new_undo_record(capture->project);
        if(c->status==SV_OK) {
            AttributeInput retained=input;SvThunkVar self={0},argument={SV_THUNK_TAG_OBJECT,(uintptr_t)&input.nodes[0]},result={0};
            c->status=sv_thunk_wrap_object(&self,t.attached);
            if(c->status==SV_OK){c->called=true;c->status=sv_thunk_invoke((void*)entry->table,&self,&argument,1,&result);}
            yyjson_mut_obj_add_uint(d,out,"resultTag",result.tag);
            if(c->status==SV_OK&&result.tag!=SV_THUNK_TAG_VOID)c->status=SV_ERR_INTERNAL;
            int cleanup=sv_thunk_native_release(&result);if(c->status==SV_OK)c->status=cleanup;
            yyjson_mut_obj_add_bool(d,out,"inputUnchanged",!memcmp(&retained,&input,sizeof(input)));
        }
        if(owned){c->finish=api_sv_session_finish();if(c->status==SV_OK)c->status=c->finish;}
    }
    attr_input_clear(&input);
    yyjson_mut_obj_add_uint(d,out,"keysCreated",input.keys_created);yyjson_mut_obj_add_uint(d,out,"keysReleased",input.keys_released);
    yyjson_mut_obj_add_uint(d,out,"stringsCreated",input.strings_created);yyjson_mut_obj_add_uint(d,out,"stringsReleased",input.strings_released);
    memset(&input,0xa5,sizeof(input));yyjson_mut_obj_add_bool(d,out,"inputPoisoned",true);
    if(c->status==SV_OK&&(!strcmp(mode,"finite-bounds")||!strcmp(mode,"quiet-nan"))) {
        int status=attr_official_result(capture,t.attached,out);yyjson_mut_obj_add_int(d,out,"getterStatus",status);
        if(status!=SV_OK)c->status=status;
    }
    yyjson_mut_obj_add_bool(d,out,"implicitSessionOwned",owned);yyjson_mut_obj_add_bool(d,out,"activeAfter",api_sv_session_is_active());
}
static int attr_write(yyjson_val* request,Capture* capture,yyjson_mut_val* root) {
    yyjson_mut_val* out=yyjson_mut_obj(capture->doc);yyjson_mut_obj_add_val(capture->doc,root,"attributeWrite",out);
    AttrWrite c={.capture=capture,.request=request,.out=out,.status=SV_ERR_NOT_READY};
    yyjson_mut_obj_add_int(capture->doc,out,"commitsBefore",api_sv_session_commit_count());
    if(!api_sv_run_on_main_thread(attr_write_main,&c))c.status=SV_ERR_NOT_READY;
    yyjson_mut_obj_add_int(capture->doc,out,"commitsAfter",api_sv_session_commit_count());
    yyjson_mut_obj_add_uint(capture->doc,out,"gui",c.gui);yyjson_mut_obj_add_bool(capture->doc,out,"called",c.called);
    yyjson_mut_obj_add_int(capture->doc,out,"status",c.status);yyjson_mut_obj_add_int(capture->doc,out,"finishStatus",c.finish);return c.status;
}
