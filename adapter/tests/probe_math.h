/* Real exported C values versus the official pure numeric closures. */
typedef struct { Capture* capture; yyjson_mut_val* root; int status; } MathProbe;
static void math_probe_main(void* parameter) {
    MathProbe* probe=parameter;yyjson_mut_doc* d=probe->capture->doc;
    enum { PITCH, FREQ, QUARTER, BLICK, SECONDS, TIME, DIVISION };
    const struct { int kind; double value, bpm; int64_t blick, unit; } cases[]={
        {PITCH,69.0000001,0,0,0},{PITCH,69.25,0,0,0},
        {FREQ,440.0000001,0,0,0},{FREQ,440.5,0,0,0},
        {QUARTER,.5,0,0,0},{QUARTER,-.5,0,0,0},{BLICK,0,0,INT64_MAX,0},
        {SECONDS,.3,93.234,0,0},{SECONDS,1,0,0,0},{SECONDS,1,-60,0,0},
        {TIME,0,120,1411200000LL,0},{TIME,0,0,1,0},
        {DIVISION,0,0,15,10},{DIVISION,0,0,-15,10},{DIVISION,0,0,-16,10},
        {DIVISION,0,0,-1,1},{DIVISION,0,0,-2,3},{DIVISION,0,0,INT64_MAX,2},
        {DIVISION,0,0,INT64_MIN,2},{DIVISION,0,0,0,10},
        {DIVISION,0,0,17,-2},{DIVISION,0,0,INT64_MIN,-1}
    };
    const char* names[]={"SV.pitch2Freq","SV.freq2Pitch","SV.quarter2Blick","SV.blick2Quarter",
                         "SV.seconds2Blick","SV.blick2Seconds","SV.blickRoundDiv"};
    g_sessionEnv=api_sv_session_env();
    if(!g_sessionEnv){probe->status=SV_ERR_NOT_READY;return;}
    yyjson_mut_val* rows=yyjson_mut_arr(d);yyjson_mut_obj_add_val(d,probe->root,"math",rows);
    for(size_t i=0;i<sizeof(cases)/sizeof(cases[0]);i++) {
        const int kind=cases[i].kind;const char* method=names[kind];
        const SvThunkTableEntry* entry=NULL;
        for(int j=0;j<sv_thunk_table_count;j++)if(!strcmp(method,sv_thunk_tables[j].name)){entry=&sv_thunk_tables[j];break;}
        int argc=kind>=SECONDS?2:1;
        if(!sv_thunk_arity_is_exact(entry,argc)){probe->status=SV_ERR_UNSUPPORTED;return;}
        SvThunkVar args[2]={{0}},self={SV_THUNK_TAG_VOID,0},result={0};
        bool integer_input=kind==BLICK||kind==TIME||kind==DIVISION;
        if(integer_input)args[0]=(SvThunkVar){SV_THUNK_TAG_INT64,(uintptr_t)cases[i].blick};
        else sv_thunk_var_double(&args[0],cases[i].value,0);
        if(kind==DIVISION)args[1]=(SvThunkVar){SV_THUNK_TAG_INT64,(uintptr_t)cases[i].unit};
        else if(argc==2)sv_thunk_var_double(&args[1],cases[i].bpm,1);
        probe->status=sv_thunk_invoke((void*)entry->table,&self,args,argc,&result);
        if(probe->status!=SV_OK)return;
        bool integer_output=kind==QUARTER||kind==SECONDS||kind==DIVISION;
        int64_t integral=0;double real=0;
        switch(kind) {
        case PITCH:real=api_sv_pitch_to_freq(cases[i].value);break;
        case FREQ:real=api_sv_freq_to_pitch(cases[i].value);break;
        case QUARTER:integral=api_sv_quarter_to_blick(cases[i].value);break;
        case BLICK:real=api_sv_blick_to_quarter(cases[i].blick);break;
        case SECONDS:integral=api_sv_seconds_to_blick(cases[i].value,cases[i].bpm);break;
        case TIME:real=api_sv_blick_to_seconds(cases[i].blick,cases[i].bpm);break;
        case DIVISION:integral=api_sv_blick_round_div(cases[i].blick,cases[i].unit);break;
        }
        yyjson_mut_val* row=yyjson_mut_obj(d);yyjson_mut_arr_add_val(rows,row);text(d,row,"method",method);
        yyjson_mut_obj_add_real(d,row,"input",cases[i].value);yyjson_mut_obj_add_real(d,row,"bpm",cases[i].bpm);
        yyjson_mut_obj_add_sint(d,row,"blick",cases[i].blick);yyjson_mut_obj_add_sint(d,row,"unit",cases[i].unit);
        if(integer_output) {
            if(result.tag!=SV_THUNK_TAG_INT64)probe->status=SV_ERR_INTERNAL;
            yyjson_mut_obj_add_sint(d,row,"sdk",integral);yyjson_mut_obj_add_sint(d,row,"official",(int64_t)result.value);
            yyjson_mut_obj_add_bool(d,row,"match",(uintptr_t)integral==result.value);
        } else {
            if(result.tag!=SV_THUNK_TAG_DOUBLE)probe->status=SV_ERR_INTERNAL;
            uint64_t bits;memcpy(&bits,&real,sizeof(bits));char a[32],b[32];
            snprintf(a,sizeof(a),"%016llx",(unsigned long long)bits);snprintf(b,sizeof(b),"%016llx",(unsigned long long)result.value);
            text(d,row,"sdkBits",a);text(d,row,"officialBits",b);yyjson_mut_obj_add_bool(d,row,"match",bits==result.value);
        }
        int cleanup=sv_thunk_native_release(&result);
        if(probe->status==SV_OK)probe->status=cleanup;
        if(probe->status!=SV_OK)return;
    }
}
static int math_probe(Capture* before,yyjson_mut_val* root) {
    MathProbe probe={before,root,SV_OK};
    return api_sv_run_on_main_thread(math_probe_main,&probe)?probe.status:SV_ERR_NOT_READY;
}
