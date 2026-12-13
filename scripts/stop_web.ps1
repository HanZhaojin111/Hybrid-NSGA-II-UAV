$ErrorActionPreference='Stop'
$projectRoot=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$recordFile=Join-Path $projectRoot 'results\phase5\logs\services.json'
if (-not (Test-Path -LiteralPath $recordFile)) { Write-Output 'No service record'; exit 0 }
try {
    $jobs=Invoke-RestMethod 'http://127.0.0.1:8000/api/planning/history' -TimeoutSec 2
    foreach ($job in $jobs) { if ($job.status -in @('queued','running')) { Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/api/planning/jobs/$($job.job_id)/cancel" -ContentType 'application/json' -Body '{}' | Out-Null } }
} catch {}
$records=Get-Content -Raw -Encoding UTF8 -LiteralPath $recordFile | ConvertFrom-Json
foreach ($record in $records) {
    $serviceProcess=Get-Process -Id $record.pid -ErrorAction SilentlyContinue
    if ($serviceProcess -and [Math]::Abs(($serviceProcess.StartTime.ToUniversalTime()-[datetime]::Parse($record.started).ToUniversalTime()).TotalSeconds) -lt 2) {
        $command=(Get-CimInstance Win32_Process -Filter "ProcessId=$($record.pid)").CommandLine
        if ($command -match 'backend.api.webapp|vite[\\/]bin[\\/]vite.js') {
            # Uvicorn development reload owns a separate server child process.
            # Resolve descendants only after validating this recorded root PID.
            $allProcesses=Get-CimInstance Win32_Process
            $ownedIds=[System.Collections.Generic.HashSet[int]]::new()
            [void]$ownedIds.Add([int]$record.pid)
            do {
                $previousCount=$ownedIds.Count
                foreach ($candidate in $allProcesses) { if ($ownedIds.Contains([int]$candidate.ParentProcessId)) { [void]$ownedIds.Add([int]$candidate.ProcessId) } }
            } while ($ownedIds.Count -gt $previousCount)
            foreach ($ownedId in $ownedIds) { if ($ownedId -ne $record.pid) { Stop-Process -Id $ownedId -Force -ErrorAction SilentlyContinue } }
            Stop-Process -Id $record.pid -Force -ErrorAction SilentlyContinue
        }
    }
}
Write-Output 'Stopped recorded AeroOpt services and cancelled active jobs.'
