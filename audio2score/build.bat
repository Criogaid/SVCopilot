@echo off
setlocal
if not exist build mkdir build
python -B -X utf8 model.py
if errorlevel 1 exit /b 1
set "flags=-std=c11 -shared -O2 -Wall -Wextra -Werror -I ../server/src -I build"
set "core=src/flat.c src/predict.c"
set "plugin=src/loader.c src/dialog.c src/job.c src/lyrics.c %core% ../server/src/sv_flat.c ../server/src/sv_lua.c"
gcc %flags% -Wa,-I../server src/plugin.c %plugin% -lbcrypt -o audio2score.dll
if errorlevel 1 exit /b 1
gcc %flags% src/probe.c %core% -o audio2score_probe.dll
if errorlevel 1 exit /b 1
gcc %flags% tests/reuse.c %core% -o build/reuse.dll
if errorlevel 1 exit /b 1
gcc %flags% -Wa,-I../server tests/drive.c %plugin% -lbcrypt -o build/drive.dll
if errorlevel 1 exit /b 1
echo Built audio2score.dll, audio2score_probe.dll and both test fixtures
