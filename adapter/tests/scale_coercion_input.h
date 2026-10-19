/* Fixed valid Var payloads. All pointees are owned/borrowed from this call's
 * AttributeInput; no arbitrary pointer, tag, root object or native cleanup. */
enum { SCALE_KINDS=8 };
static const char* scale_kind_names[]={"STRING","NUMBER","INT64","DOUBLE","BOOL","VOID","OBJECT","ARRAY"};
typedef struct { const char* label;const char* type;const char* root; } ScaleAlias;
static const ScaleAlias scale_aliases[]={
    {"type-case","nAtUrAlMiNoR","A#"},{"type-space","Natural Minor","A#"},
    {"type-leading"," NaturalMinor","A#"},{"type-trailing","NaturalMinor ","A#"},
    {"type-unicode","\xe8\x87\xaa\xe7\x84\xb6\xe5\xb0\x8f\xe8\xb0\x83","A#"},
    {"root-case","HarmonicMinor","g#"},{"root-flat","HarmonicMinor","Db"},
    {"root-sharp-unicode","HarmonicMinor","F\xe2\x99\xaf"},
    {"root-leading","HarmonicMinor"," G#"},{"root-trailing","HarmonicMinor","G# "}};
static bool scale_coercion_value(AttributeInput* input,int kind,int field,SvThunkVar* value) {
    switch(kind) {
    case 0:return attr_text(input,field?"A#":"HarmonicMinor",value);
    case 1:*value=attr_number(field?-7:42);return true;
    case 2:*value=(SvThunkVar){SV_THUNK_TAG_INT64,(uintptr_t)(uint64_t)(field?INT64_C(4294967297):-INT64_C(4294967297))};return true;
    case 3:*value=attr_double(field?-.25:.5);return true;
    case 4:*value=(SvThunkVar){SV_THUNK_TAG_BOOL,field?0:1};return true;
    case 5:*value=(SvThunkVar){SV_THUNK_TAG_VOID,0};return true;
    case 6:*value=(SvThunkVar){SV_THUNK_TAG_OBJECT,(uintptr_t)&input->nodes[field+1]};return true;
    case 7:*value=(SvThunkVar){SV_THUNK_TAG_ARRAY,(uintptr_t)&input->array};return true;
    default:return false;
    }
}
static bool scale_typed_input(AttributeInput* input,int kind,int variant) {
    if(!attr_input_build(input,"empty-object")||kind<0||kind>=SCALE_KINDS||variant<0||variant>2)return false;
    const char* keys[]={"type","root"};
    for(int field=0;field<2;field++) {
        int selected=((variant==1&&field==1)||(variant==2&&field==0))?0:kind;SvThunkVar value;
        if(!scale_coercion_value(input,selected,field,&value)||!attr_entry(input,0,keys[field],value))return false;
    }
    return true;
}
