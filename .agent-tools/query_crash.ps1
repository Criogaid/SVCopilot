Write-Output "--- WER 1001 events (30min) ---"
Get-WinEvent -FilterHashtable @{LogName='Application'; Id=1001; StartTime=(Get-Date).AddMinutes(-30)} -MaxEvents 5 -ErrorAction SilentlyContinue | ForEach-Object {
  Write-Output ("[{0}] {1}" -f $_.TimeCreated, ($_.Message.Substring(0, [Math]::Min(400, $_.Message.Length))))
}
Write-Output "--- all Error-level, any log (30min) ---"
Get-WinEvent -FilterHashtable @{Level=2; StartTime=(Get-Date).AddMinutes(-30)} -MaxEvents 10 -ErrorAction SilentlyContinue | ForEach-Object {
  Write-Output ("[{0}] {1}/{2}: {3}" -f $_.TimeCreated, $_.LogName, $_.ProviderName, ($_.Message -split "`n")[0])
}
Write-Output "--- CrashDumps dir ---"
Get-ChildItem "$env:LOCALAPPDATA\CrashDumps" -ErrorAction SilentlyContinue | Sort-Object LastWriteTime -Descending | Select-Object -First 5 Name, Length, LastWriteTime | Format-Table -AutoSize
