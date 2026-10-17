$dir = Join-Path $env:APPDATA 'Dreamtonics\Synthesizer V Studio 2'
$log = Join-Path $dir 'adapter.log'
if (Test-Path $log) {
  Write-Output "=== adapter.log tail ==="
  Get-Content $log -Tail 40
} else {
  Write-Output "no adapter.log; searching..."
  Get-ChildItem $dir -Filter 'adapter*' -Recurse -ErrorAction SilentlyContinue | Select-Object -First 5 FullName, Length, LastWriteTime
  # main.c builds path from where? print candidates
  Get-ChildItem $dir -Filter '*.log' -ErrorAction SilentlyContinue | Select-Object Name, Length, LastWriteTime
}
