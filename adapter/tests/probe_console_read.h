/* Standard WinAPI only. The caller supplies an already observed process-local
 * output HANDLE. No attach/allocate console, input, setters or host ABI calls.
 * Limits are diagnostic policy, not host layout constants. */
enum { PROBE_CONSOLE_ROWS=32, PROBE_CONSOLE_COLUMNS=1024 };
static BOOL console_read_attempt(yyjson_mut_doc* d,yyjson_mut_val* attempt,HANDLE handle,DWORD* mode,CONSOLE_SCREEN_BUFFER_INFO* info,DWORD* screen_error) {
    SetLastError(ERROR_SUCCESS);BOOL mode_ok=GetConsoleMode(handle,mode);DWORD error=mode_ok?ERROR_SUCCESS:GetLastError();
    yyjson_mut_obj_add_bool(d,attempt,"modeSuccess",mode_ok!=0);yyjson_mut_obj_add_uint(d,attempt,"mode",*mode);yyjson_mut_obj_add_uint(d,attempt,"modeError",error);
    SetLastError(ERROR_SUCCESS);BOOL ok=GetConsoleScreenBufferInfo(handle,info);*screen_error=ok?ERROR_SUCCESS:GetLastError();
    yyjson_mut_obj_add_bool(d,attempt,"screenSuccess",ok!=0);yyjson_mut_obj_add_uint(d,attempt,"screenError",*screen_error);return ok;
}
static void console_read_snapshot(Capture* c,yyjson_mut_val* snapshot) {
    yyjson_mut_doc* d=c->doc;yyjson_mut_val* out=yyjson_mut_obj(d);
    HANDLE original=(HANDLE)c->console_handle,handle=NULL;DWORD mode=0;
    yyjson_mut_obj_add_val(d,snapshot,"consoleRead",out);
    yyjson_mut_obj_add_uint(d,out,"handle",c->console_handle);
    yyjson_mut_obj_add_uint(d,out,"thread",GetCurrentThreadId());
    SetLastError(ERROR_SUCCESS);DWORD kind=GetFileType(original),error=GetLastError();
    yyjson_mut_obj_add_uint(d,out,"fileType",kind);yyjson_mut_obj_add_uint(d,out,"fileTypeError",error);
    yyjson_mut_val* attempts=yyjson_mut_arr(d);yyjson_mut_obj_add_val(d,out,"readAttempts",attempts);
    CONSOLE_SCREEN_BUFFER_INFO info={0},after={0};
    BOOL ok=FALSE;DWORD screen_error=ERROR_INVALID_HANDLE;
    yyjson_mut_val* attempt=yyjson_mut_obj(d);yyjson_mut_arr_add_val(attempts,attempt);text(d,attempt,"source","DuplicateHandle GENERIC_READ");
    SetLastError(ERROR_SUCCESS);BOOL acquired=DuplicateHandle(GetCurrentProcess(),original,GetCurrentProcess(),&handle,GENERIC_READ,FALSE,0);
    error=acquired?ERROR_SUCCESS:GetLastError();yyjson_mut_obj_add_bool(d,attempt,"acquired",acquired!=0);yyjson_mut_obj_add_uint(d,attempt,"acquireError",error);
    if(acquired) {
        yyjson_mut_obj_add_uint(d,attempt,"handle",(uintptr_t)handle);ok=console_read_attempt(d,attempt,handle,&mode,&info,&screen_error);
        if(ok)text(d,out,"readHandleSource","DuplicateHandle GENERIC_READ");
        else {
            SetLastError(ERROR_SUCCESS);BOOL closed=CloseHandle(handle);error=closed?ERROR_SUCCESS:GetLastError();
            yyjson_mut_obj_add_bool(d,attempt,"closed",closed!=0);yyjson_mut_obj_add_uint(d,attempt,"closeError",error);handle=NULL;
        }
    }
    if(!ok) {
        attempt=yyjson_mut_obj(d);yyjson_mut_arr_add_val(attempts,attempt);text(d,attempt,"source","CONOUT$ GENERIC_READ");
        SetLastError(ERROR_SUCCESS);handle=CreateFileW(L"CONOUT$",GENERIC_READ,FILE_SHARE_READ|FILE_SHARE_WRITE,NULL,OPEN_EXISTING,0,NULL);
        acquired=handle!=INVALID_HANDLE_VALUE;error=acquired?ERROR_SUCCESS:GetLastError();
        yyjson_mut_obj_add_bool(d,attempt,"acquired",acquired!=0);yyjson_mut_obj_add_uint(d,attempt,"acquireError",error);
        if(acquired) {
            yyjson_mut_obj_add_uint(d,attempt,"handle",(uintptr_t)handle);mode=0;memset(&info,0,sizeof(info));
            ok=console_read_attempt(d,attempt,handle,&mode,&info,&screen_error);text(d,out,"readHandleSource","CONOUT$ GENERIC_READ");
        } else {handle=NULL;screen_error=error;}
    }
    yyjson_mut_obj_add_uint(d,out,"readHandle",(uintptr_t)handle);yyjson_mut_obj_add_uint(d,out,"mode",mode);
    yyjson_mut_val* mode_result=yyjson_mut_obj_get(attempt,"modeSuccess");
    yyjson_mut_obj_add_bool(d,out,"modeSuccess",yyjson_mut_get_bool(mode_result));
    yyjson_mut_obj_add_uint(d,out,"modeError",mode_result?yyjson_mut_get_uint(yyjson_mut_obj_get(attempt,"modeError")):screen_error);
    error=ok?ERROR_SUCCESS:screen_error;
    yyjson_mut_obj_add_bool(d,out,"screenSuccess",ok!=0);yyjson_mut_obj_add_uint(d,out,"screenError",error);
    if(!ok)goto close_read_handle; /* Access failure is a completed diagnostic. */
    if(info.dwSize.X<=0||info.dwSize.Y<=0||info.dwCursorPosition.X<0||info.dwCursorPosition.Y<0||
       info.dwCursorPosition.X>=info.dwSize.X||info.dwCursorPosition.Y>=info.dwSize.Y) {
        yyjson_mut_obj_add_bool(d,out,"boundsValid",false);goto close_read_handle;
    }
    yyjson_mut_obj_add_bool(d,out,"boundsValid",true);hex_value(d,out,"infoHex",&info,sizeof(info));
    yyjson_mut_obj_add_int(d,out,"width",info.dwSize.X);yyjson_mut_obj_add_int(d,out,"height",info.dwSize.Y);
    yyjson_mut_obj_add_int(d,out,"cursorX",info.dwCursorPosition.X);yyjson_mut_obj_add_int(d,out,"cursorY",info.dwCursorPosition.Y);
    int columns=info.dwSize.X<PROBE_CONSOLE_COLUMNS?info.dwSize.X:PROBE_CONSOLE_COLUMNS;
    int first=info.dwCursorPosition.Y-PROBE_CONSOLE_ROWS+1;if(first<0)first=0;
    yyjson_mut_obj_add_int(d,out,"firstRow",first);yyjson_mut_obj_add_int(d,out,"columnsRead",columns);
    yyjson_mut_obj_add_bool(d,out,"clippedWidth",columns!=info.dwSize.X);
    yyjson_mut_val* rows=yyjson_mut_arr(d);yyjson_mut_obj_add_val(d,out,"tailRows",rows);bool complete=true;
    for(int y=first;y<=info.dwCursorPosition.Y;y++) {
        WCHAR buffer[PROBE_CONSOLE_COLUMNS+1]={0};DWORD count=0;COORD origin={0,(SHORT)y};
        SetLastError(ERROR_SUCCESS);BOOL read_ok=ReadConsoleOutputCharacterW(handle,buffer,(DWORD)columns,origin,&count);
        error=read_ok?ERROR_SUCCESS:GetLastError();
        yyjson_mut_val* row=yyjson_mut_obj(d);yyjson_mut_arr_add_val(rows,row);
        yyjson_mut_obj_add_int(d,row,"y",y);yyjson_mut_obj_add_bool(d,row,"success",read_ok!=0);
        yyjson_mut_obj_add_uint(d,row,"count",count);yyjson_mut_obj_add_uint(d,row,"error",error);
        if(!read_ok||count!=(DWORD)columns){complete=false;continue;}
        hex_value(d,row,"utf16Hex",buffer,(size_t)count*sizeof(WCHAR));
        char utf8[PROBE_CONSOLE_COLUMNS*3+1];
        int bytes=count?WideCharToMultiByte(CP_UTF8,WC_ERR_INVALID_CHARS,buffer,(int)count,utf8,sizeof(utf8)-1,NULL,NULL):0;
        if(count&&!bytes){yyjson_mut_obj_add_uint(d,row,"utf8Error",GetLastError());complete=false;continue;}
        utf8[bytes]=0;yyjson_mut_obj_add_strncpy(d,row,"text",utf8,(size_t)bytes);
    }
    SetLastError(ERROR_SUCCESS);BOOL after_ok=GetConsoleScreenBufferInfo(handle,&after);error=after_ok?ERROR_SUCCESS:GetLastError();
    yyjson_mut_obj_add_bool(d,out,"afterSuccess",after_ok!=0);yyjson_mut_obj_add_uint(d,out,"afterError",error);
    if(after_ok)hex_value(d,out,"afterInfoHex",&after,sizeof(after));
    yyjson_mut_obj_add_bool(d,out,"headerStable",after_ok&&!memcmp(&info,&after,sizeof(info)));
    yyjson_mut_obj_add_bool(d,out,"readComplete",complete);
close_read_handle:
    if(handle) {
        SetLastError(ERROR_SUCCESS);BOOL closed=CloseHandle(handle);error=closed?ERROR_SUCCESS:GetLastError();
        yyjson_mut_obj_add_bool(d,out,"readHandleClosed",closed!=0);yyjson_mut_obj_add_uint(d,out,"readHandleCloseError",error);
    }
}
