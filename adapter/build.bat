@echo off
setlocal
echo ============================================================
echo Compiling Synthesizer V In-Process MCP Adapter (dwmapi.dll)...
echo ============================================================

if not exist ..\sdk\lib mkdir ..\sdk\lib
g++ -c -std=c++20 -fno-exceptions -fno-rtti -O2 -Wall -Wextra -I ../sdk/include -I ../sdk/backend/live ../sdk/backend/live/sv_scalar_setters.cpp -o ../sdk/lib/sv_ref_offsets_adapter.o
if %ERRORLEVEL% NEQ 0 ( echo Failed to compile sv_ref_offsets.cpp & exit /b 1 )

gcc -shared -o dwmapi.dll src/main.c ../sdk/backend/live/sv_access.c ../sdk/backend/live/sv_cores.c ../sdk/backend/live/sv_track.c ../sdk/lib/sv_ref_offsets_adapter.o ../sdk/backend/live/sv_thunk.c ../sdk/backend/live/sv_thunk_tables.c ../sdk/backend/live/bridge.c ../sdk/third_party/yyjson/yyjson.c ../sdk/backend/live/sv_live.c ../sdk/backend/live/sv_automation.c ../sdk/backend/live/sv_fx.c ../sdk/backend/live/sv_voice.c ../sdk/backend/live/sv_rpc_legacy.c ../sdk/core/sv_rpc_scalar.c ../sdk/core/sv_rpc_singers.c ../sdk/core/sv_rpc_installed_database.c ../sdk/core/sv_rpc_timeaxis.c ../sdk/core/sv_bridge_json.c dwmapi.def -I ../sdk/include -I ../sdk/backend/live -O2 -s -Wall -Wextra -lws2_32

if %ERRORLEVEL% EQU 0 (
    del ..\sdk\lib\sv_ref_offsets_adapter.o
    echo ============================================================
    echo Build SUCCESS: adapter/dwmapi.dll ready for deployment!
    echo ============================================================
) else (
    echo [ERROR] Build FAILED!
    exit /b 1
)
