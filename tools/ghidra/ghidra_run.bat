@echo off
rem ghidra_run.bat - Ghidra headless analyze + DecompileTargets.py postScript for SV2.
rem Usage: cmd /c tools\ghidra\ghidra_run.bat
rem Output: captures\ghidra-decompile\*.c + summary.json; project dir %TEMP%\sv2-ghidra removed after run.
setlocal
set GHIDRA=C:\Users\Kripto\tools\ghidra_12.1.4_PUBLIC\support\analyzeHeadless.bat
set REPO=%~dp0..\..
set BIN=%REPO%\captures\synthv-unpacked-fixed.exe
set PROJDIR=%TEMP%\sv2-ghidra
set LOG=%REPO%\captures\ghidra-decompile-run.log

if not exist "%GHIDRA%" ( echo Ghidra not found: %GHIDRA% & exit /b 1 )
if not exist "%BIN%"   ( echo target PE not found: %BIN% & exit /b 1 )
if not exist "%PROJDIR%" mkdir "%PROJDIR%"

set SV2_CAPTURES=%REPO%\captures

call "%GHIDRA%" "%PROJDIR%" SV2 -import "%BIN%" -scriptPath "%REPO%\tools\ghidra" -postScript DecompileTargets.py -deleteProject -analysisTimeoutPerFile 1800 -max-cpu 4 > "%LOG%" 2>&1
set EC=%ERRORLEVEL%
echo ghidra exit=%EC%
type "%LOG%" | more +40
exit /b %EC%
