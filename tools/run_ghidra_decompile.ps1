# run_ghidra_decompile.ps1 — 用 Ghidra headless 一次性分析+批量反编译 SV2 目标函数。
# REA MCP 桥对 46.9MB PE 首次导入会超过工具超时，故直接调 analyzeHeadless（Ghidra 12.1.4 已装）。
# 用法: powershell -NoProfile -ExecutionPolicy Bypass -File tools\run_ghidra_decompile.ps1
# 产物: captures\ghidra-decompile\*.c + summary.json；工程目录 %TEMP%\sv2-ghidra（-deleteProject 跑完删）
$ErrorActionPreference = "Stop"

$ghidra = "C:\Users\Kripto\tools\ghidra_12.1.4_PUBLIC\support\analyzeHeadless.bat"
$repo  = Split-Path $PSScriptRoot -Parent
$bin   = Join-Path $repo "captures\synthv-unpacked.exe"
$proj  = Join-Path $env:TEMP "sv2-ghidra"

if (-not (Test-Path $ghidra)) { throw "Ghidra not found: $ghidra" }
if (-not (Test-Path $bin))    { throw "target PE not found: $bin" }

$env:SV2_CAPTURES = Join-Path $repo "captures"
$log = Join-Path $repo "captures\ghidra-decompile-run.log"

# cmd 包装避免 java stderr 警告触发 NativeCommandError
$cmd = '"' + $ghidra + '" "' + $proj + '" SV2 -import "' + $bin + '" -scriptPath "' + $repo + '\tools\ghidra" -postScript DecompileTargets.py -deleteProject -analysisTimeoutPerFile 1800 -max-cpu 4 > "' + $log + '" 2>&1'
cmd /c $cmd | Out-Null
"ghidra exit=$LASTEXITCODE"
Get-Content $log -Tail 25
