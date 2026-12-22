@echo off
setlocal
gcc -std=c11 -shared -O2 -Wall -Wextra -Werror -I ../server/src src/plugin.c src/predict.c -o audio2score_probe.dll
if errorlevel 1 exit /b 1
if not exist build mkdir build
gcc -std=c11 -shared -O2 -Wall -Wextra -Werror -I ../server/src tests/reuse.c src/predict.c -o build/reuse.dll
if errorlevel 1 exit /b 1
echo Built audio2score_probe.dll and the two-clip fixture
