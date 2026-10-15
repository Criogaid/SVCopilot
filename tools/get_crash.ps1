$OutputEncoding = [Console]::OutputEncoding = [Text.Encoding]::UTF8
$events = Get-WinEvent -FilterHashtable @{LogName='Application'; Id=1000} -MaxEvents 10 -ErrorAction SilentlyContinue
foreach ($e in $events) {
    if ($e.Message -like '*synthv*') {
        $lines = $e.Message -split "`n"
        ($lines | Select-Object -First 14) -join "`n"
        "----"
    }
}
