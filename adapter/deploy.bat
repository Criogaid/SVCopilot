@echo off
setlocal
echo ============================================================
echo Deploying In-Process MCP Adapter to Synthesizer V Studio 2...
echo ============================================================

set "TARGET_DIR=C:\Program Files\Synthesizer V Studio 2 Pro"
set "TARGET_DLL=%TARGET_DIR%\dwmapi.dll"

if not exist "%TARGET_DIR%" (
    echo [ERROR] Installation directory not found: "%TARGET_DIR%"
    echo Please make sure Synthesizer V Studio 2 Pro is installed.
    exit /b 1
)

if not exist "dwmapi.dll" (
    echo Building dwmapi.dll first...
    call build.bat
    if %ERRORLEVEL% NEQ 0 exit /b 1
)

echo Copying dwmapi.dll to "%TARGET_DIR%"...
copy /Y "dwmapi.dll" "%TARGET_DLL%"

if %ERRORLEVEL% EQU 0 (
    echo ============================================================
    echo DEPLOY SUCCESS! 
    echo Adapter deployed to: "%TARGET_DLL%"
    echo Restart Synthesizer V Studio 2 to activate the In-Process MCP Adapter.
    echo [INFO] To uninstall: simply delete "%TARGET_DLL%"
    echo ============================================================
) else (
    echo [ERROR] Deployment failed. Check write permissions.
    exit /b 1
)
