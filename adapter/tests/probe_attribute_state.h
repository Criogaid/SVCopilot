/* Selected first Note only. Called inside GUI snapshot; no model write. */
_Static_assert(sizeof(SvHostNoteAttributes)==72,"attribute read span");
_Static_assert(SV_NOTE_FIELD_ATTRIBUTES+offsetof(SvHostNoteAttributes,language)==SV_NOTE_FIELD_LANGUAGE,"language offset");
_Static_assert(sizeof(SvHostNotePhoneme)==20,"phoneme stride");
static bool attr_state_note(Capture* c,yyjson_mut_val* snapshot,sv_note_t* note,const char* key) {
    if(!note)return false;
    void* typed=((SvHostDynamicCastFn)SV_VA_DYNAMIC_CAST)(note,0,(void*)SV_TD_NESTED_OBJECT,(void*)SV_TD_NOTE,0);
    SvHostNoteAttributes raw;
    if(!typed||!read_host((uintptr_t)typed+SV_NOTE_FIELD_ATTRIBUTES,&raw,sizeof(raw))||raw.count<0||raw.count>128||raw.capacity<raw.count)return false;
    yyjson_mut_doc* d=c->doc;yyjson_mut_val* v=yyjson_mut_obj(d),*bits=yyjson_mut_arr(d),*phonemes=yyjson_mut_arr(d);
    yyjson_mut_obj_add_val(d,snapshot,key,v);yyjson_mut_obj_add_val(d,v,"overrideBits",bits);
    yyjson_mut_obj_add_uint(d,v,"note",(uintptr_t)note);yyjson_mut_obj_add_uint(d,v,"typed",(uintptr_t)typed);
    for(int i=0;i<8;i++){uint32_t word;memcpy(&word,&raw.overrides[i],sizeof(word));yyjson_mut_arr_add_uint(d,bits,word);}
    yyjson_mut_obj_add_uint(d,v,"evenSyllableDuration",raw.even_syllable_duration);yyjson_mut_obj_add_uint(d,v,"muted",raw.muted);
    text(d,v,"languageOverride",(const char*)raw.language);text(d,v,"phonesetOverride",(const char*)raw.phoneset);
    yyjson_mut_obj_add_val(d,v,"phonemes",phonemes);
    for(int i=0;i<raw.count;i++) {
        SvHostNotePhoneme p;
        if(!raw.phonemes||!read_host(raw.phonemes+(size_t)i*sizeof(p),&p,sizeof(p)))return false;
        yyjson_mut_val* item=yyjson_mut_arr(d);yyjson_mut_arr_add_val(phonemes,item);
        for(size_t k=0;k<sizeof(p)/sizeof(uint32_t);k++){uint32_t word;memcpy(&word,(char*)&p+k*sizeof(word),sizeof(word));yyjson_mut_arr_add_uint(d,item,word);}
    }
    return true;
}
static bool attr_state(Capture* c,yyjson_mut_val* snapshot) {
    NoteTarget t={.project=c->project,.query=c->attribute_query};note_target_main(&t);
    return attr_state_note(c,snapshot,t.attached,"noteAttributes");
}
