# MiniDumpWriteDump via P/Invoke, no external tools, no admin for same-user same-session processes.
# usage: powershell -NoProfile -ExecutionPolicy Bypass -File memdump.ps1 [-ProcessName synthv-studio] [-OutFile path] [-Full]
param(
  [string]$ProcessName = "synthv-studio",
  [string]$OutFile = "E:\Github\SV2\captures\memdump\synthv-full.dmp",
  [switch]$Full
)

$code = @'
using System;
using System.Runtime.InteropServices;
public static class MiniDumper {
  [DllImport("dbghelp.dll", SetLastError = true)]
  public static extern bool MiniDumpWriteDump(
    IntPtr hProcess, uint processId, IntPtr hFile,
    uint dumpType, IntPtr exceptionParam, IntPtr userStreamParam, IntPtr callbackParam);
}
'@
Add-Type -TypeDefinition $code

$p = Get-Process -Name $ProcessName -ErrorAction Stop
if ($p.Count -gt 1) { throw "multiple processes named ${ProcessName}: $($p.Id -join ',')" }

# MiniDumpWithFullMemory = 0x2 | MiniDumpWithPrivateReadWriteMemory = 0x200 | WithUnloadedModules = 0x20 | WithProcessThreadData = 0x4 | WithThreadInfo = 0x40
if ($Full) { $flags = [uint32]0x2 } else { $flags = [uint32]0x00000266 }

$dir = Split-Path -Parent $OutFile
if (-not (Test-Path $dir)) { New-Item -ItemType Directory -Path $dir -Force | Out-Null }
if (Test-Path $OutFile) { Remove-Item $OutFile -Force }

$fs = [System.IO.File]::Create($OutFile)
try {
  $ok = [MiniDumper]::MiniDumpWriteDump($p.Handle, [uint32]$p.Id, $fs.SafeFileHandle.DangerousGetHandle(), $flags, [IntPtr]::Zero, [IntPtr]::Zero, [IntPtr]::Zero)
  if (-not $ok) { throw "MiniDumpWriteDump failed: GLE=$([Runtime.InteropServices.Marshal]::GetLastWin32Error())" }
} finally { $fs.Close() }

Get-Item $OutFile | ForEach-Object { Write-Host ("dump written: " + $_.FullName + " " + [math]::Round($_.Length/1MB,1) + " MB") }
