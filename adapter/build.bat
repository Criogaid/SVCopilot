@echo off
setlocal
echo ============================================================
echo Compiling Synthesizer V In-Process MCP Adapter (dwmapi.dll)...
echo ============================================================

if not exist ..\sdk\lib mkdir ..\sdk\lib
g++ -c -std=c++17 -fno-exceptions -fno-rtti -O2 -Wall -Wextra -I ../sdk/include -I ../sdk/src ../sdk/src/sv_ref_offsets.cpp -o ../sdk/lib/sv_ref_offsets_adapter.o
if %ERRORLEVEL% NEQ 0 ( echo Failed to compile sv_ref_offsets.cpp & exit /b 1 )

gcc -shared -o dwmapi.dll src/main.c ../sdk/src/sv_access.c ../sdk/src/sv_cores.c ../sdk/lib/sv_ref_offsets_adapter.o ../sdk/src/sv_thunk.c ../sdk/src/sv_thunk_tables.c ../sdk/src/bridge.c ../sdk/third_party/yyjson/yyjson.c ../sdk/src/sv_live.c ../sdk/src/sv_rpc_dispatcher.c ../sdk/src/sv_rpc_ref.c dwmapi.def -I ../sdk/include -I ../sdk/src -O2 -s -Wall -Wextra -lws2_32

if %ERRORLEVEL% EQU 0 (
    del ..\sdk\lib\sv_ref_offsets_adapter.o
    echo ============================================================
    echo Build SUCCESS: adapter/dwmapi.dll ready for deployment!
    echo ============================================================
) else (
    echo [ERROR] Build FAILED!
    exit /b 1
)
