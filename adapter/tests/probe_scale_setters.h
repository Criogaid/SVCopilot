/* Fixed two-property scale graph reuses independently admitted AttributeInput
 * primitives. Only owned native Strings and Identifiers; no raw model writes.
 * RV build131585 group-scale-setters-v1:reads-replay-v1(340) separately admits
 * ten graphs/twelve conversions;replay-v1(3180) verifies379 VOID calls and394
 * owned getters incl library/main180 pairs each. No public C writer, arbitrary
 * schema/nonobject/coercion/lifetime or callback/render/audio claim. */
/* Extension scale-coercions-v1/read643/write1938:8 valid field tags plus10
 * fixed text cases.130 setter/134 getter calls, explicit seed/case ordering;
 * typed graphs reused only synchronously, then own refs clear and poison.
 * Main scope is the main-reference target, not physical Group embedding. */
static const char* scale_types[]={"Major","NaturalMinor","HarmonicMinor","MelodicMinor","MajorPentatonic","MinorPentatonic","MajorBlues","MinorBlues","Dorian","Phrygian","Lydian","Mixolydian","Locrian","WholeTone","Octatonic"};
static const char* scale_roots[]={"C","C#","D","D#","E","F","F#","G","G#","A","A#","B"};
typedef struct { Capture* capture;yyjson_val* request;yyjson_mut_val* out;const char* mode;DWORD gui;int status,finish;unsigned sequence; } ScaleProbe;
#include "scale_coercion_input.h"
static bool scale_input(AttributeInput* input,int mask,const char* type,const char* root) {
    if(!attr_input_build(input,"empty-object"))return false;
    const char* keys[]={"type","root"};const char* strings[]={type,root};
    for(int i=0;i<2;i++)if(mask&(1<<i)) {
        SvThunkVar value;if(!attr_text(input,strings[i],&value)||!attr_entry(input,0,keys[i],value))return false;
    }
    return true;
}
static int scale_record(ScaleProbe* c,NoteTarget* target,yyjson_mut_val* parent,const char* key) {
    yyjson_mut_doc* d=c->capture->doc;yyjson_mut_val* out=yyjson_mut_obj(d);yyjson_mut_obj_add_val(d,parent,key,out);
    int32_t pair[2],pending=-1;
    void* typed=((SvHostDynamicCastFn)SV_VA_DYNAMIC_CAST)(target->group,0,(void*)SV_TD_NESTED_OBJECT,(void*)SV_TD_NOTE_GROUP,0);
    if(typed!=target->group||!read_host((uintptr_t)typed+SV_GROUP_FIELD_SCALE_TYPE,pair,sizeof(pair))||
       !read_host((uintptr_t)typed+SV_GROUP_FIELD_UNFINISHED_EDITS,&pending,sizeof(pending)))return SV_ERR_NOT_READY;
    yyjson_mut_obj_add_uint(d,out,"group",(uintptr_t)target->group);yyjson_mut_obj_add_uint(d,out,"typed",(uintptr_t)typed);
    yyjson_mut_obj_add_int(d,out,"type",pair[0]);yyjson_mut_obj_add_int(d,out,"root",pair[1]);yyjson_mut_obj_add_int(d,out,"pending",pending);
    if(target->attached) {
        uintptr_t clone=0;uint8_t active=0;
        if(!read_host((uintptr_t)target->attached+SV_NOTE_FIELD_PITCH_SNAPSHOT,&clone,sizeof(clone))||
           !read_host((uintptr_t)target->attached+SV_NOTE_FIELD_TIME_SNAPSHOT_ACTIVE,&active,sizeof(active)))return SV_ERR_NOT_READY;
        yyjson_mut_obj_add_real(d,out,"notePitch",api_sv_note_get_pitch(target->attached));
        yyjson_mut_obj_add_uint(d,out,"clone",clone);yyjson_mut_obj_add_uint(d,out,"timeActive",active);
    }
    text(d,out,"uuid",api_sv_note_group_get_uuid(target->group));
    if(!history_read(c->capture,out))return SV_ERR_NOT_READY;
    const SvThunkTableEntry* entry=NULL;
    for(int i=0;i<sv_thunk_table_count;i++)if(!strcmp(sv_thunk_tables[i].name,"NoteGroup.getScale")){entry=&sv_thunk_tables[i];break;}
    if(!sv_thunk_arity_is_exact(entry,0))return SV_ERR_UNSUPPORTED;
    SvThunkVar self={0},result={0};g_sessionEnv=api_sv_session_env();int status=sv_thunk_wrap_object(&self,target->group);
    if(status==SV_OK)status=sv_thunk_invoke((void*)entry->table,&self,NULL,0,&result);
    if(status==SV_OK) {
        yyjson_mut_val* value=attr_result_bits(d,&result,0);if(value)yyjson_mut_obj_add_val(d,out,"official",value);else status=SV_ERR_INTERNAL;
    }
    int cleanup=sv_thunk_native_release(&result);yyjson_mut_obj_add_int(d,out,"getterCleanup",cleanup);yyjson_mut_obj_add_int(d,out,"getterStatus",status);
    return status==SV_OK?cleanup:status;
}
static int scale_apply_built(ScaleProbe* c,NoteTarget* target,yyjson_mut_val* out,AttributeInput* input,bool built) {
    yyjson_mut_doc* d=c->capture->doc;int status=built?SV_OK:SV_ERR_NOT_READY;
    if(built) {
        AttributeInput retained=*input;SvThunkVar self={0},arg={SV_THUNK_TAG_OBJECT,(uintptr_t)&input->nodes[0]},result={0};
        void* cast=((SvHostDynamicCastFn)SV_VA_DYNAMIC_CAST)(&input->nodes[0],0,(void*)SV_TD_JEFUHNTJ,(void*)SV_TD_MIDUYS,0);
        if(cast!=&input->nodes[0])status=SV_ERR_INVALID_ARG;
        if(status==SV_OK)status=sv_thunk_wrap_object(&self,target->group);
        if(status==SV_OK)status=sv_thunk_invoke((void*)SV_VA_GROUP_SET_SCALE_TABLE,&self,&arg,1,&result);
        yyjson_mut_obj_add_uint(d,out,"resultTag",result.tag);if(status==SV_OK&&result.tag!=SV_THUNK_TAG_VOID)status=SV_ERR_INTERNAL;
        int cleanup=sv_thunk_native_release(&result);yyjson_mut_obj_add_int(d,out,"resultCleanup",cleanup);if(status==SV_OK)status=cleanup;
        yyjson_mut_obj_add_bool(d,out,"inputUnchanged",!memcmp(&retained,input,sizeof(*input)));
    }
    attr_input_clear(input);yyjson_mut_obj_add_uint(d,out,"keysCreated",input->keys_created);yyjson_mut_obj_add_uint(d,out,"keysReleased",input->keys_released);
    yyjson_mut_obj_add_uint(d,out,"stringsCreated",input->strings_created);yyjson_mut_obj_add_uint(d,out,"stringsReleased",input->strings_released);
    memset(input,0xa5,sizeof(*input));yyjson_mut_obj_add_bool(d,out,"inputPoisoned",true);yyjson_mut_obj_add_int(d,out,"status",status);
    return status==SV_OK?scale_record(c,target,out,"after"):status;
}
static int scale_apply(ScaleProbe* c,NoteTarget* target,yyjson_mut_val* rows,const char* label,int mask,const char* type,const char* root) {
    yyjson_mut_doc* d=c->capture->doc;yyjson_mut_val* out=yyjson_mut_obj(d);yyjson_mut_arr_add_val(rows,out);
    yyjson_mut_obj_add_uint(d,out,"order",c->sequence++);
    text(d,out,"label",label);text(d,out,"inputType",type);text(d,out,"inputRoot",root);yyjson_mut_obj_add_int(d,out,"mask",mask);
    AttributeInput input;bool built=scale_input(&input,mask,type,root);return scale_apply_built(c,target,out,&input,built);
}
static int scale_convert_fields(ScaleProbe* c,yyjson_mut_val* out,AttributeInput* input) {
    yyjson_mut_doc* d=c->capture->doc;yyjson_mut_val* fields=yyjson_mut_arr(d);yyjson_mut_obj_add_val(d,out,"fields",fields);
    void* typed=((SvHostDynamicCastFn)SV_VA_DYNAMIC_CAST)(&input->nodes[0],0,(void*)SV_TD_JEFUHNTJ,(void*)SV_TD_MIDUYS,0);
    yyjson_mut_obj_add_bool(d,out,"typedRoot",typed==&input->nodes[0]);if(typed!=&input->nodes[0])return SV_ERR_INVALID_ARG;
    for(int i=0;i<input->nodes[0].count;i++) {
        SvThunkEntry* e=&input->entries[0][i];yyjson_mut_val* field=yyjson_mut_obj(d);yyjson_mut_arr_add_val(fields,field);
        uint8_t metadata=255;if(!read_host(e->tag+SV_VAR_TAG_METADATA_0A_OFFSET,&metadata,sizeof(metadata)))return SV_ERR_NOT_READY;
        text(d,field,"key",(const char*)e->id);yyjson_mut_obj_add_uint(d,field,"tag",e->tag);yyjson_mut_obj_add_uint(d,field,"value",e->value);yyjson_mut_obj_add_uint(d,field,"metadata0A",metadata);
        if(e->tag==SV_THUNK_TAG_OBJECT) {
            void* object=((SvHostDynamicCastFn)SV_VA_DYNAMIC_CAST)((void*)e->value,0,(void*)SV_TD_JEFUHNTJ,(void*)SV_TD_MIDUYS,0);
            yyjson_mut_obj_add_uint(d,field,"typedObject",(uintptr_t)object);if(object!=(void*)e->value)return SV_ERR_INVALID_ARG;
        }
        if(e->tag==SV_THUNK_TAG_ARRAY) {
            void* header=((SvHostVarArrayAccessFn)attr_slot(e->tag,SV_VAR_TAG_TO_ARRAY_OFFSET))(&e->value);
            yyjson_mut_obj_add_uint(d,field,"arrayHeader",(uintptr_t)header);yyjson_mut_obj_add_uint(d,field,"expectedArrayHeader",(uintptr_t)&input->array.elements);
            if(header!=&input->array.elements)return SV_ERR_INVALID_ARG;
        }
        uintptr_t copy=0,function=attr_slot(e->tag,SV_VAR_TAG_TO_STRING_OFFSET);
        uintptr_t* returned=((SvHostVarStringFn)function)(&copy,&e->value);
        yyjson_mut_obj_add_uint(d,field,"stringFunction",function);yyjson_mut_obj_add_bool(d,field,"returnIsOutput",returned==&copy);
        text(d,field,"converted",(const char*)copy);ATTR_RELEASE(&copy);yyjson_mut_obj_add_bool(d,field,"copyReleased",true);
    }
    return SV_OK;
}
static int scale_typed_apply(ScaleProbe* c,NoteTarget* target,yyjson_mut_val* rows,int kind,int variant,bool admit,const ScaleAlias* alias) {
    yyjson_mut_doc* d=c->capture->doc;yyjson_mut_val* out=yyjson_mut_obj(d);yyjson_mut_arr_add_val(rows,out);
    yyjson_mut_obj_add_uint(d,out,"order",c->sequence++);
    text(d,out,"label",alias?alias->label:scale_kind_names[kind]);yyjson_mut_obj_add_int(d,out,"variant",variant);
    AttributeInput input;bool built=alias?scale_input(&input,3,alias->type,alias->root):scale_typed_input(&input,kind,variant);
    AttributeInput retained=input;int status=built?scale_convert_fields(c,out,&input):SV_ERR_NOT_READY;
    yyjson_mut_obj_add_bool(d,out,"conversionInputUnchanged",!memcmp(&retained,&input,sizeof(input)));
    if(status==SV_OK&&memcmp(&retained,&input,sizeof(input)))status=SV_ERR_INTERNAL;
    if(!admit&&status==SV_OK)return scale_apply_built(c,target,out,&input,true);
    attr_input_clear(&input);yyjson_mut_obj_add_uint(d,out,"keysCreated",input.keys_created);yyjson_mut_obj_add_uint(d,out,"keysReleased",input.keys_released);
    yyjson_mut_obj_add_uint(d,out,"stringsCreated",input.strings_created);yyjson_mut_obj_add_uint(d,out,"stringsReleased",input.strings_released);
    memset(&input,0xa5,sizeof(input));yyjson_mut_obj_add_bool(d,out,"inputPoisoned",true);yyjson_mut_obj_add_int(d,out,"status",status);return status;
}
static int scale_admit(ScaleProbe* c) {
    yyjson_mut_doc* d=c->capture->doc;yyjson_mut_val* rows=yyjson_mut_arr(d);yyjson_mut_obj_add_val(d,c->out,"admission",rows);
    const int masks[]={3,3,1,2,0};
    for(int n=0;n<5;n++) {
        yyjson_mut_val* out=yyjson_mut_obj(d),*fields=yyjson_mut_arr(d);yyjson_mut_arr_add_val(rows,out);
        AttributeInput input;bool built=scale_input(&input,masks[n],n==1?"HarmonicMinor":"Major",n==1?"A#":"C");int status=built?SV_OK:SV_ERR_NOT_READY;
        AttributeInput retained=input;void* cast=built?((SvHostDynamicCastFn)SV_VA_DYNAMIC_CAST)(&input.nodes[0],0,(void*)SV_TD_JEFUHNTJ,(void*)SV_TD_MIDUYS,0):NULL;
        yyjson_mut_obj_add_uint(d,out,"object",(uintptr_t)&input.nodes[0]);yyjson_mut_obj_add_uint(d,out,"typed",(uintptr_t)cast);yyjson_mut_obj_add_int(d,out,"mask",masks[n]);
        if(cast!=&input.nodes[0])status=SV_ERR_INVALID_ARG;
        yyjson_mut_obj_add_val(d,out,"fields",fields);
        if(status==SV_OK)for(int i=0;i<input.nodes[0].count;i++) {
            SvThunkEntry* e=&input.entries[0][i];uintptr_t copy=0;uintptr_t* result=((SvHostVarStringFn)attr_slot(e->tag,SV_VAR_TAG_TO_STRING_OFFSET))(&copy,&e->value);
            yyjson_mut_val* field=yyjson_mut_obj(d);yyjson_mut_arr_add_val(fields,field);text(d,field,"key",(const char*)e->id);text(d,field,"text",(const char*)copy);
            yyjson_mut_obj_add_uint(d,field,"tag",e->tag);yyjson_mut_obj_add_bool(d,field,"returnIsOutput",result==&copy);yyjson_mut_obj_add_bool(d,field,"sameTextPointer",copy==e->value);
            ATTR_RELEASE(&copy);yyjson_mut_obj_add_bool(d,field,"copyReleased",true);
        }
        yyjson_mut_obj_add_bool(d,out,"inputUnchanged",!memcmp(&retained,&input,sizeof(input)));attr_input_clear(&input);
        yyjson_mut_obj_add_uint(d,out,"keysCreated",input.keys_created);yyjson_mut_obj_add_uint(d,out,"keysReleased",input.keys_released);
        yyjson_mut_obj_add_uint(d,out,"stringsCreated",input.strings_created);yyjson_mut_obj_add_uint(d,out,"stringsReleased",input.strings_released);
        memset(&input,0xa5,sizeof(input));yyjson_mut_obj_add_bool(d,out,"inputPoisoned",true);yyjson_mut_obj_add_int(d,out,"status",status);if(status!=SV_OK)return status;
    }
    return SV_OK;
}
static void scale_main(void* parameter) {
    ScaleProbe* c=parameter;yyjson_mut_doc* d=c->capture->doc;c->gui=GetCurrentThreadId();c->finish=SV_OK;
    NoteTarget target={.project=c->capture->project,.query=yyjson_obj_get(c->request,"scaleTarget")};note_target_main(&target);
    c->status=SV_ERR_NOT_READY;if(!target.group)return;
    int32_t original[2],pending=-1;
    if(!read_host((uintptr_t)target.group+SV_GROUP_FIELD_SCALE_TYPE,original,sizeof(original))||original[0]<0||original[0]>=15||original[1]<0||original[1]>=12||
       !read_host((uintptr_t)target.group+SV_GROUP_FIELD_UNFINISHED_EDITS,&pending,sizeof(pending))||pending)return;
    bool owned=!api_sv_session_is_active();c->status=owned?api_sv_session_begin():SV_OK;
    if(c->status==SV_OK)c->status=api_sv_session_wire();
    if(c->status==SV_OK)c->status=scale_record(c,&target,c->out,"before");
    yyjson_mut_val* rows=yyjson_mut_arr(d);yyjson_mut_obj_add_val(d,c->out,"calls",rows);
    if(c->status==SV_OK&&(!strcmp(c->mode,"coerce-admit")||!strcmp(c->mode,"coercions"))) {
        bool admit=!strcmp(c->mode,"coerce-admit");yyjson_mut_val* typed=yyjson_mut_arr(d);yyjson_mut_obj_add_val(d,c->out,"typedCalls",typed);
        for(int kind=0;kind<SCALE_KINDS&&c->status==SV_OK;kind++)for(int variant=0;variant<(admit||kind==0?1:3)&&c->status==SV_OK;variant++) {
            if(!admit)c->status=scale_apply(c,&target,rows,"coercion-seed",3,"Dorian","F#");
            if(c->status==SV_OK)c->status=scale_typed_apply(c,&target,typed,kind,variant,admit,NULL);
        }
        for(size_t i=0;i<sizeof(scale_aliases)/sizeof(scale_aliases[0])&&c->status==SV_OK;i++) {
            if(!admit)c->status=scale_apply(c,&target,rows,"alias-seed",3,"Dorian","F#");
            if(c->status==SV_OK)c->status=scale_typed_apply(c,&target,typed,0,0,admit,&scale_aliases[i]);
        }
        if(!admit&&c->status==SV_OK)c->status=scale_apply(c,&target,rows,"restore",3,scale_types[original[0]],scale_roots[original[1]]);
    }
    if(c->status==SV_OK&&!strcmp(c->mode,"admit"))c->status=scale_admit(c);
    if(c->status==SV_OK&&!strcmp(c->mode,"matrix")) {
        for(int t=0;t<15&&c->status==SV_OK;t++)for(int r=0;r<12&&c->status==SV_OK;r++)c->status=scale_apply(c,&target,rows,"canonical",3,scale_types[t],scale_roots[r]);
        if(c->status==SV_OK)c->status=scale_apply(c,&target,rows,"seed",3,"Dorian","F#");
        for(int mask=0;mask<3&&c->status==SV_OK;mask++)c->status=scale_apply(c,&target,rows,"missing-key",mask,"Major","C");
        if(c->status==SV_OK)c->status=scale_apply(c,&target,rows,"unknown-type",3,"not-a-scale","G");
        if(c->status==SV_OK)c->status=scale_apply(c,&target,rows,"unknown-root",3,"NaturalMinor","not-a-root");
        if(c->status==SV_OK)c->status=scale_apply(c,&target,rows,"empty-strings",3,"","");
        if(c->status==SV_OK)c->status=scale_apply(c,&target,rows,"restore",3,scale_types[original[0]],scale_roots[original[1]]);
    }
    if(c->status==SV_OK&&!strcmp(c->mode,"seed")) {
        if(!target.attached)c->status=SV_ERR_NOT_READY;
        else {c->status=api_sv_note_set_pitch(target.attached,api_sv_note_get_pitch(target.attached)+1.);yyjson_mut_obj_add_int(d,c->out,"noteSeedStatus",c->status);}
        if(c->status==SV_OK)c->status=scale_apply(c,&target,rows,"seed",3,"Dorian","F#");
    }
    if(c->status==SV_OK&&!strcmp(c->mode,"pending")) {
        uintptr_t clone=1;uint8_t active=255;
        if(!target.attached||!read_host((uintptr_t)target.attached+SV_NOTE_FIELD_PITCH_SNAPSHOT,&clone,sizeof(clone))||clone||
           !read_host((uintptr_t)target.attached+SV_NOTE_FIELD_TIME_SNAPSHOT_ACTIVE,&active,sizeof(active))||active)c->status=SV_ERR_NOT_READY;
        else {
            ((SvHostNoteUndoPrepareFn)SV_VA_NOTE_UNDO_PREPARE)(target.group,0);yyjson_mut_obj_add_bool(d,c->out,"prepareCalled",true);
            c->status=scale_apply(c,&target,rows,"during-pending",3,"HarmonicMinor","A");
            ((SvHostNoteUndoCommitFn)SV_VA_NOTE_UNDO_COMMIT)(target.group,0,-1,1);yyjson_mut_obj_add_bool(d,c->out,"commitCalled",true);
            int cleanup=scale_record(c,&target,c->out,"committed");if(c->status==SV_OK)c->status=cleanup;
            if(c->status==SV_OK)c->status=scale_apply(c,&target,rows,"restore",3,scale_types[original[0]],scale_roots[original[1]]);
        }
    }
    if(c->status==SV_OK)c->status=scale_record(c,&target,c->out,"after");
    yyjson_mut_obj_add_bool(d,c->out,"implicitSessionOwned",owned);
    if(owned&&api_sv_session_is_active())c->finish=api_sv_session_finish();
    yyjson_mut_obj_add_bool(d,c->out,"activeAfter",api_sv_session_is_active());
}
static int scale_request(yyjson_val* request,Capture* capture,yyjson_mut_val* root) {
    const char* mode=yyjson_get_str(yyjson_obj_get(request,"scaleMode"));
    if(!mode||(strcmp(mode,"admit")&&strcmp(mode,"matrix")&&strcmp(mode,"seed")&&strcmp(mode,"inspect")&&strcmp(mode,"pending")&&strcmp(mode,"coerce-admit")&&strcmp(mode,"coercions")))return SV_ERR_INVALID_ARG;
    yyjson_mut_doc* d=capture->doc;yyjson_mut_val* out=yyjson_mut_obj(d);yyjson_mut_obj_add_val(d,root,"scaleProbe",out);text(d,out,"mode",mode);
    yyjson_mut_obj_add_int(d,out,"commitsBefore",api_sv_session_commit_count());
    ScaleProbe c={.capture=capture,.request=request,.out=out,.mode=mode,.status=SV_ERR_NOT_READY};
    if(!api_sv_run_on_main_thread(scale_main,&c))c.status=SV_ERR_NOT_READY;
    yyjson_mut_obj_add_int(d,out,"status",c.status);yyjson_mut_obj_add_int(d,out,"finishStatus",c.finish);yyjson_mut_obj_add_uint(d,out,"gui",c.gui);
    yyjson_mut_obj_add_int(d,out,"commitsAfter",api_sv_session_commit_count());return c.status==SV_OK?c.finish:c.status;
}
