param([Parameter(Mandatory = $true)][string]$OutDirectory)
$ErrorActionPreference = 'Stop'
$probeRoot = Split-Path -Parent $PSScriptRoot
$probeOutput = [System.IO.Path]::GetFullPath((Join-Path $probeRoot $OutDirectory))
$captureRoot = [System.IO.Path]::GetFullPath((Join-Path $probeRoot 'captures')) + [System.IO.Path]::DirectorySeparatorChar
if (-not $probeOutput.StartsWith($captureRoot, [System.StringComparison]::OrdinalIgnoreCase)) {
    throw 'Output must be below captures'
}
if (Test-Path -LiteralPath $probeOutput) { throw 'Refusing existing output directory' }
$null = New-Item -ItemType Directory -Path $probeOutput
$adapterSource = Join-Path $probeRoot 'adapter/src/main.c'
$sourceText = [System.IO.File]::ReadAllText($adapterSource)
$start = $sourceText.IndexOf('static HWND g_hMainWindow = NULL;')
$end = $sourceText.IndexOf('__declspec(dllexport) HRESULT WINAPI Proxy_DwmExtendFrameIntoClientArea', $start)
if ($start -lt 0 -or $end -le $start) { throw 'Production dispatch extraction boundaries changed' }
$encoding = New-Object System.Text.UTF8Encoding($false)
$extracted = Join-Path $probeOutput 'dispatch_under_test.c'
[System.IO.File]::WriteAllText($extracted, $sourceText.Substring($start, $end - $start), $encoding)
$probeSource = Join-Path $probeRoot 'adapter/tests/probe_dispatch_completion.c'
$executable = Join-Path $probeOutput 'probe_dispatch_completion.exe'
$buildLog = Join-Path $probeOutput 'build.log'
$compilerPreference = $ErrorActionPreference
try {
    # Windows PowerShell 5.1 wraps native stderr (including warnings) in
    # ErrorRecords. The compiler exit code determines whether the build failed.
    $ErrorActionPreference = 'Continue'
    $compilerOutput = & gcc -std=c11 -O2 -Wall -Wextra -I $probeOutput $probeSource -o $executable -luser32 -lshell32 2>&1
    $buildExit = $LASTEXITCODE
} finally {
    $ErrorActionPreference = $compilerPreference
}
[System.IO.File]::WriteAllLines($buildLog, [string[]]$compilerOutput, $encoding)
if ($buildExit -ne 0) { throw "Probe compilation failed; see $buildLog" }
$observation = & $executable
$probeExit = $LASTEXITCODE
[System.IO.File]::WriteAllLines((Join-Path $probeOutput 'observation.json'), [string[]]$observation, $encoding)
$metadata = [ordered]@{
    utc = [DateTime]::UtcNow.ToString('o')
    adapter_source_sha256 = (Get-FileHash -LiteralPath $adapterSource -Algorithm SHA256).Hash.ToLowerInvariant()
    extracted_source_sha256 = (Get-FileHash -LiteralPath $extracted -Algorithm SHA256).Hash.ToLowerInvariant()
    probe_source_sha256 = (Get-FileHash -LiteralPath $probeSource -Algorithm SHA256).Hash.ToLowerInvariant()
    executable_sha256 = (Get-FileHash -LiteralPath $executable -Algorithm SHA256).Hash.ToLowerInvariant()
    build_exit = $buildExit
    probe_exit = $probeExit
    exit_semantics = '0 = suspected early-success defect reproduced; 1 = not reproduced; 2 = harness failure'
    limits = 'Actual extracted dispatcher; synthetic message-only window, no real host. No use-after-return dereference is attempted.'
}
[System.IO.File]::WriteAllText((Join-Path $probeOutput 'metadata.json'), ($metadata | ConvertTo-Json -Depth 4), $encoding)
$observation
if ($probeExit -ne 0) { throw "Probe exit $probeExit; see metadata and observation" }
