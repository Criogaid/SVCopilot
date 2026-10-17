@echo off
setlocal
echo ============================================================
echo Compiling Synthesizer V In-Process MCP Adapter (dwmapi.dll)...
echo ============================================================

gcc -shared -o dwmapi.dll src/main.c ../sdk/src/sv_access.c ../sdk/src/sv_cores.c ../sdk/src/sv_thunk.c ../sdk/src/sv_thunk_tables.c ../sdk/src/bridge.c ../sdk/third_party/yyjson/yyjson.c ../sdk/src/sv_live.c ../sdk/src/sv_rpc_dispatcher.c dwmapi.def -I ../sdk/include -I ../sdk/src -O2 -s -Wall -Wextra -lws2_32

if %ERRORLEVEL% EQU 0 (
    echo ============================================================
    echo Build SUCCESS: adapter/dwmapi.dll ready for deployment!
    echo ============================================================
) else (
    echo [ERROR] Build FAILED!
    exit /b 1
)
