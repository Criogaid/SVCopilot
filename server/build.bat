@echo off
setlocal
rem Build the in-process MCP server (mcpdwmapi.dll) and the offline fake host.
gcc -shared -o dwmapi.dll src/sv_mcp.c src/sv_lua.c src/sv_host_string.c src/sv_voice.c src/sv_project.c src/sv_render.c src/sv_synth.c src/sv_audio.c third_party/yyjson/yyjson.c dwmapi.def -I third_party/yyjson -I third_party/dr_libs -O2 -s -Wall -Wextra -lws2_32 -lversion -lshlwapi -lole32 -lmfuuid
if %ERRORLEVEL% NEQ 0 ( echo [ERROR] dwmapi.dll build failed & exit /b 1 )
if not exist build mkdir build
gcc -o build/synthv-studio.exe tests/fake_host.c -O2 -s -Wall -Wextra -municode
if %ERRORLEVEL% NEQ 0 ( echo [ERROR] fake host build failed & exit /b 1 )
gcc -o build/test_synth_wait.exe tests/test_synth_wait.c -O2 -s -Wall -Wextra
if %ERRORLEVEL% NEQ 0 ( echo [ERROR] synthesis wait test build failed & exit /b 1 )
echo Build SUCCESS: server\dwmapi.dll
