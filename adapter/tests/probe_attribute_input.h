/* Admission only: actual native RTTI/tag conversions, no setter/session. */
#define ATTR_INTERN(key) sv_thunk_intern_id(key)
#define ATTR_RELEASE(slot) ((SvHostStringReleaseFn)SV_VA_JUCE_STRING_RELEASE)(slot)
#define ATTR_STRING(slot,text) ((SvHostUtf8StringCtorFn)SV_VA_JUCE_STRING_FROM_UTF8)(slot,text)
#include "attribute_input_tree.h"
#include <xmmintrin.h>
typedef struct { Capture* capture;const char* mode;yyjson_mut_val* out;DWORD gui;int status; } AttrAdmission;
static uintptr_t attr_slot(uintptr_t tag,size_t offset) {return *(const uintptr_t*)(tag+offset);}
static void attr_admit_main(void* parameter) {
    AttrAdmission* c=parameter;yyjson_mut_doc* d=c->capture->doc;yyjson_mut_val* out=c->out;
    c->gui=GetCurrentThreadId();unsigned mxcsr=_mm_getcsr();yyjson_mut_obj_add_uint(d,out,"mxcsr",mxcsr);
    if(!strcmp(c->mode,"quiet-nan")&&!(mxcsr&_MM_MASK_INVALID)){c->status=SV_ERR_NOT_READY;return;}
    AttributeInput t;bool built=attr_input_build(&t,c->mode);
    c->status=built?SV_OK:SV_ERR_INTERNAL;
    yyjson_mut_obj_add_uint(d,out,"keysCreated",t.keys_created);yyjson_mut_obj_add_uint(d,out,"stringsCreated",t.strings_created);
    yyjson_mut_val* nodes=yyjson_mut_arr(d);yyjson_mut_obj_add_val(d,out,"nodes",nodes);
    AttributeInput retained=t;
    const SvHostDynamicCastFn cast=(SvHostDynamicCastFn)SV_VA_DYNAMIC_CAST;
    if(built)for(int n=0;n<ATTR_NODES;n++) {
        if(n&&!t.nodes[n].count)continue;
        void* typed=cast(&t.nodes[n],0,(void*)SV_TD_JEFUHNTJ,(void*)SV_TD_MIDUYS,0);
        if(typed!=&t.nodes[n]){c->status=SV_ERR_INTERNAL;break;}
        yyjson_mut_val* node=yyjson_mut_obj(d),*entries=yyjson_mut_arr(d);yyjson_mut_arr_add_val(nodes,node);
        yyjson_mut_obj_add_int(d,node,"index",n);yyjson_mut_obj_add_uint(d,node,"address",(uintptr_t)&t.nodes[n]);
        yyjson_mut_obj_add_uint(d,node,"typed",(uintptr_t)typed);hex_value(d,node,"headerHex",&t.nodes[n],sizeof(t.nodes[n]));
        yyjson_mut_obj_add_val(d,node,"entries",entries);
        for(int i=0;i<t.nodes[n].count;i++) {
            SvThunkEntry* e=&t.entries[n][i];yyjson_mut_val* v=yyjson_mut_obj(d);yyjson_mut_arr_add_val(entries,v);
            text(d,v,"key",(const char*)e->id);yyjson_mut_obj_add_uint(d,v,"tag",e->tag);yyjson_mut_obj_add_uint(d,v,"value",e->value);
            bool typed=!strcmp(c->mode,"typed-coercions");
            bool flag=!strcmp((const char*)e->id,"muted")||!strcmp((const char*)e->id,"evenSyllableDuration");
            bool string=!strcmp((const char*)e->id,"languageOverride")||!strcmp((const char*)e->id,"phonesetOverride");
            if((typed&&!flag&&!string&&e->tag!=SV_THUNK_TAG_ARRAY)||e->tag==SV_THUNK_TAG_DOUBLE||
               (!strcmp(c->mode,"mixed-phonemes")&&n==1)) {
                double value=((SvHostVarDoubleFn)attr_slot(e->tag,SV_VAR_TAG_TO_DOUBLE_OFFSET))(&e->value);
                uint64_t word;memcpy(&word,&value,sizeof(word));yyjson_mut_obj_add_uint(d,v,"nativeNumberBits",word);
                if(isfinite(value))yyjson_mut_obj_add_real(d,v,"nativeNumber",value);
                else text(d,v,"nativeClass",isnan(value)?"quiet-nan":"infinite");
            } else if((typed&&flag)||(!typed&&e->tag==SV_THUNK_TAG_BOOL)) {
                uint8_t value=((SvHostVarBoolFn)attr_slot(e->tag,SV_VAR_TAG_TO_BOOL_OFFSET))(&e->value);
                yyjson_mut_obj_add_uint(d,v,"nativeBool",value);
            } else if((typed&&string)||(!typed&&e->tag==SV_THUNK_TAG_STRING)) {
                uintptr_t copy=0;uintptr_t* result=((SvHostVarStringFn)attr_slot(e->tag,SV_VAR_TAG_TO_STRING_OFFSET))(&copy,&e->value);
                yyjson_mut_obj_add_bool(d,v,"returnIsOutput",result==&copy);yyjson_mut_obj_add_bool(d,v,"sameTextPointer",copy==e->value);
                text(d,v,"nativeString",(const char*)copy);ATTR_RELEASE(&copy);yyjson_mut_obj_add_bool(d,v,"copyReleased",true);
            } else if(e->tag==SV_THUNK_TAG_ARRAY) {
                void* header=((SvHostVarArrayAccessFn)attr_slot(e->tag,SV_VAR_TAG_TO_ARRAY_OFFSET))(&e->value);
                yyjson_mut_obj_add_uint(d,v,"nativeArrayHeader",(uintptr_t)header);
                yyjson_mut_obj_add_uint(d,v,"expectedHeader",(uintptr_t)&t.array.elements);
                yyjson_mut_obj_add_uint(d,v,"arrayAddress",(uintptr_t)&t.array);
                hex_value(d,v,"arrayHex",&t.array,sizeof(t.array));
                yyjson_mut_obj_add_int(d,v,"count",t.array.count);yyjson_mut_obj_add_int(d,v,"capacity",t.array.capacity);
                if(header!=&t.array.elements){c->status=SV_ERR_INTERNAL;break;}
                yyjson_mut_val* elements=yyjson_mut_arr(d);yyjson_mut_obj_add_val(d,v,"elements",elements);
                for(int k=0;k<t.array.count;k++) {
                    yyjson_mut_val* element=yyjson_mut_obj(d);yyjson_mut_arr_add_val(elements,element);
                    yyjson_mut_obj_add_uint(d,element,"tag",t.elements[k].tag);yyjson_mut_obj_add_uint(d,element,"value",t.elements[k].value);
                }
            } else {c->status=SV_ERR_INTERNAL;break;}
        }
    }
    yyjson_mut_obj_add_bool(d,out,"borrowedInputUnchanged",!memcmp(&retained,&t,sizeof(t)));
    attr_input_clear(&t);yyjson_mut_obj_add_uint(d,out,"keysReleased",t.keys_released);yyjson_mut_obj_add_uint(d,out,"stringsReleased",t.strings_released);
    memset(&t,0xa5,sizeof(t));yyjson_mut_obj_add_bool(d,out,"borrowedInputPoisoned",true);
}
static int attr_admission(yyjson_val* request,Capture* capture,yyjson_mut_val* root) {
    const char* mode=yyjson_get_str(yyjson_obj_get(request,"attributeInput"));
    if(!mode||(strcmp(mode,"full")&&strcmp(mode,"unicode")&&strcmp(mode,"sparse")&&strcmp(mode,"empty-array")&&strcmp(mode,"empty-object")&&strcmp(mode,"finite-bounds")&&strcmp(mode,"quiet-nan")&&strcmp(mode,"typed-coercions")&&strcmp(mode,"nonarray-phonemes")&&strcmp(mode,"mixed-phonemes")&&strcmp(mode,"filtered-phonemes")))return SV_ERR_INVALID_ARG;
    yyjson_mut_val* out=yyjson_mut_obj(capture->doc);yyjson_mut_obj_add_val(capture->doc,root,"attributeAdmission",out);
    AttrAdmission call={capture,mode,out,0,SV_ERR_NOT_READY};
    if(!api_sv_run_on_main_thread(attr_admit_main,&call))call.status=SV_ERR_NOT_READY;
    yyjson_mut_obj_add_uint(capture->doc,out,"gui",call.gui);yyjson_mut_obj_add_int(capture->doc,out,"status",call.status);
    return call.status;
}
