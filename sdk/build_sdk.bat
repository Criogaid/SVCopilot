@echo off
setlocal
echo ============================================================
echo Building Synthesizer V Studio 2 Native C SDK...
echo ============================================================

python -X utf8 ../tools/check_re_free.py --self-test
if %ERRORLEVEL% NEQ 0 exit /b 1
python -X utf8 ../tools/check_re_free.py
if %ERRORLEVEL% NEQ 0 exit /b 1

if not exist lib mkdir lib

echo [1/6] Compiling libsv_live.a (Host In-Process Native Engine)...
g++ -c -std=c++20 -fno-exceptions -fno-rtti -O2 -Wall -Wextra -I include -I backend/live backend/live/sv_scalar_setters.cpp -o lib/sv_ref_offsets.o
if %ERRORLEVEL% NEQ 0 ( echo Failed to compile sv_ref_offsets.cpp & exit /b 1 )
gcc -c -O2 -Wall -Wextra -I include -I backend/live backend/live/sv_access.c -o lib/sv_access.o
if %ERRORLEVEL% NEQ 0 ( echo Failed to compile sv_access.c & exit /b 1 )
gcc -c -O2 -Wall -Wextra -I include -I backend/live backend/live/sv_cores.c -o lib/sv_cores.o
if %ERRORLEVEL% NEQ 0 ( echo Failed to compile sv_cores.c & exit /b 1 )
gcc -c -O2 -Wall -Wextra -I include -I backend/live backend/live/sv_track.c -o lib/sv_track.o
if %ERRORLEVEL% NEQ 0 ( echo Failed to compile sv_track.c & exit /b 1 )
gcc -c -O2 -Wall -Wextra -I include -I backend/live backend/live/sv_thunk.c -o lib/sv_thunk.o
if %ERRORLEVEL% NEQ 0 ( echo Failed to compile sv_thunk.c & exit /b 1 )
gcc -c -O2 -Wall -Wextra -I include -I backend/live backend/live/sv_thunk_tables.c -o lib/sv_thunk_tables.o
if %ERRORLEVEL% NEQ 0 ( echo Failed to compile sv_thunk_tables.c & exit /b 1 )
gcc -c -O2 -Wall -Wextra -I include -I backend/live backend/live/sv_live.c -o lib/sv_live.o
if %ERRORLEVEL% NEQ 0 ( echo Failed to compile sv_live.c & exit /b 1 )
gcc -c -O2 -Wall -Wextra -I include -I backend/live backend/live/sv_automation.c -o lib/sv_automation.o
if %ERRORLEVEL% NEQ 0 ( echo Failed to compile sv_automation.c & exit /b 1 )
gcc -c -O2 -Wall -Wextra -I include -I backend/live backend/live/sv_fx.c -o lib/sv_fx.o
if %ERRORLEVEL% NEQ 0 ( echo Failed to compile sv_fx.c & exit /b 1 )
gcc -c -O2 -Wall -Wextra -I include -I backend/live backend/live/sv_voice.c -o lib/sv_voice.o
if %ERRORLEVEL% NEQ 0 ( echo Failed to compile sv_voice.c & exit /b 1 )
ar rcs lib/libsv_live.a lib/sv_access.o lib/sv_cores.o lib/sv_track.o lib/sv_ref_offsets.o lib/sv_thunk.o lib/sv_thunk_tables.o lib/sv_live.o lib/sv_automation.o lib/sv_fx.o lib/sv_voice.o
if %ERRORLEVEL% NEQ 0 ( echo Failed to archive libsv_live.a & exit /b 1 )
del lib\sv_access.o lib\sv_cores.o lib\sv_track.o lib\sv_ref_offsets.o lib\sv_thunk.o lib\sv_thunk_tables.o lib\sv_live.o lib\sv_automation.o lib\sv_fx.o lib\sv_voice.o

echo [2/6] Compiling libsv_mock.a (Standalone Offline Mock Static Library)...
gcc -c -O2 -Wall -Wextra -I include backend/mock/sv_mock.c -o lib/sv_mock.o
if %ERRORLEVEL% NEQ 0 ( echo Failed to compile sv_mock.c & exit /b 1 )
ar rcs lib/libsv_mock.a lib/sv_mock.o
del lib\sv_mock.o

echo [3/6] Compiling sv_mock.dll (Standalone Dynamic Link Library for Python/Node/FFI)...
gcc -shared -o lib/sv_mock.dll backend/mock/sv_mock.c backend/mock/sv_mock_bridge.c core/sv_bridge_json.c core/sv_rpc_scalar.c core/sv_rpc_singers.c core/sv_rpc_installed_database.c third_party/yyjson/yyjson.c sv_mock.def -I include -O2 -s -Wall -Wextra
if %ERRORLEVEL% NEQ 0 ( echo Failed to compile sv_mock.dll & exit /b 1 )

echo [4/6] Building test_mock.exe...
gcc -O2 -Wall -Wextra -I include tests/test_mock.c lib/libsv_mock.a -o tests/test_mock.exe
if %ERRORLEVEL% NEQ 0 ( echo Failed to build test_mock.exe & exit /b 1 )

echo [5/6] Running test_mock.exe verification...
tests\test_mock.exe
if %ERRORLEVEL% NEQ 0 ( echo Mock verification test failed! & exit /b 1 )

echo [6/6] Running offline native boundary regressions...
python -X utf8 tests/run_native_regressions.py
if %ERRORLEVEL% NEQ 0 ( echo Native boundary regression failed! & exit /b 1 )

echo ============================================================
echo SDK Build SUCCESS:
echo - sdk/lib/libsv_live.a (Static library for Host Live Engine)
echo - sdk/lib/libsv_mock.a (Static library for Offline C/C++ linking)
echo - sdk/lib/sv_mock.dll  (Dynamic library for Python / Node.js / FFI)
echo ============================================================
