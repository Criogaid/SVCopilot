@echo off
setlocal
echo ============================================================
echo Building Synthesizer V Studio 2 Native C SDK...
echo ============================================================

if not exist lib mkdir lib

echo [1/5] Compiling libsv_live.a (Host In-Process Native Engine)...
gcc -c -O2 -Wall -Wextra -I include -I src src/sv_access.c -o lib/sv_access.o
if %ERRORLEVEL% NEQ 0 ( echo Failed to compile sv_access.c & exit /b 1 )
gcc -c -O2 -Wall -Wextra -I include -I src src/sv_cores.c -o lib/sv_cores.o
if %ERRORLEVEL% NEQ 0 ( echo Failed to compile sv_cores.c & exit /b 1 )
gcc -c -O2 -Wall -Wextra -I include -I src src/sv_thunk.c -o lib/sv_thunk.o
if %ERRORLEVEL% NEQ 0 ( echo Failed to compile sv_thunk.c & exit /b 1 )
gcc -c -O2 -Wall -Wextra -I include -I src src/sv_thunk_tables.c -o lib/sv_thunk_tables.o
if %ERRORLEVEL% NEQ 0 ( echo Failed to compile sv_thunk_tables.c & exit /b 1 )
gcc -c -O2 -Wall -Wextra -I include -I src src/sv_live.c -o lib/sv_live.o
if %ERRORLEVEL% NEQ 0 ( echo Failed to compile sv_live.c & exit /b 1 )
ar rcs lib/libsv_live.a lib/sv_access.o lib/sv_cores.o lib/sv_thunk.o lib/sv_thunk_tables.o lib/sv_live.o
del lib\sv_access.o lib\sv_cores.o lib\sv_thunk.o lib\sv_thunk_tables.o lib\sv_live.o

echo [2/5] Compiling libsv_mock.a (Standalone Offline Mock Static Library)...
gcc -c -O2 -Wall -Wextra -I include src/sv_mock.c -o lib/sv_mock.o
if %ERRORLEVEL% NEQ 0 ( echo Failed to compile sv_mock.c & exit /b 1 )
ar rcs lib/libsv_mock.a lib/sv_mock.o
del lib\sv_mock.o

echo [3/5] Compiling sv_mock.dll (Standalone Dynamic Link Library for Python/Node/FFI)...
gcc -shared -o lib/sv_mock.dll src/sv_mock.c sv_mock.def -I include -O2 -s -Wall -Wextra
if %ERRORLEVEL% NEQ 0 ( echo Failed to compile sv_mock.dll & exit /b 1 )

echo [4/5] Building test_mock.exe...
gcc -O2 -Wall -Wextra -I include tests/test_mock.c lib/libsv_mock.a -o tests/test_mock.exe
if %ERRORLEVEL% NEQ 0 ( echo Failed to build test_mock.exe & exit /b 1 )

echo [5/5] Running test_mock.exe verification...
tests\test_mock.exe
if %ERRORLEVEL% NEQ 0 ( echo Mock verification test failed! & exit /b 1 )

echo ============================================================
echo SDK Build SUCCESS:
echo - sdk/lib/libsv_live.a (Static library for Host Live Engine)
echo - sdk/lib/libsv_mock.a (Static library for Offline C/C++ linking)
echo - sdk/lib/sv_mock.dll  (Dynamic library for Python / Node.js / FFI)
echo ============================================================
