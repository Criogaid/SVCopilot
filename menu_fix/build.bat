@echo off
setlocal
rem Build the menu_fix.dll plugin for dwmapi.dll and its offline unit test.
gcc -shared -o menu_fix.dll src/menu_fix.c src/menu_guard.c -I src -I ../server/src -lwinmm -O2 -s -Wall -Wextra
if %ERRORLEVEL% NEQ 0 ( echo [ERROR] menu_fix.dll build failed & exit /b 1 )
if not exist build mkdir build
gcc -o build/test_menu_guard.exe tests/test_menu_guard.c src/menu_guard.c -I src -O2 -s -Wall -Wextra
if %ERRORLEVEL% NEQ 0 ( echo [ERROR] test_menu_guard.exe build failed & exit /b 1 )
echo Build SUCCESS: menu_fix\menu_fix.dll
