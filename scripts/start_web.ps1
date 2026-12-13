param([switch]$Dev,[switch]$NoBuild)
$ErrorActionPreference='Stop'
$projectRoot=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
Set-Location -LiteralPath $projectRoot
$logRoot=Join-Path $projectRoot 'results\phase5\logs'
New-Item -ItemType Directory -Force -Path $logRoot | Out-Null
try { $health=Invoke-RestMethod 'http://127.0.0.1:8000/api/health' -TimeoutSec 2; if ($health.version -eq '5.0.0') { Write-Output 'AeroOpt AI already running: http://127.0.0.1:8000'; exit 0 } } catch {}
if (-not $Dev -and -not $NoBuild) {
    & (Join-Path $PSScriptRoot 'build_web.ps1')
    if ($LASTEXITCODE -ne 0) { throw 'Frontend build failed' }
}
if ($Dev) { $env:AEROOPT_DEV='1' } else { $env:AEROOPT_DEV='0' }
$pythonExe=if(Test-Path '.venv\Scripts\python.exe'){(Resolve-Path '.venv\Scripts\python.exe').Path}else{(Get-Command python).Source}
$backendProcess=Start-Process -FilePath $pythonExe -ArgumentList @('-m','backend.api.webapp') -WorkingDirectory $projectRoot -WindowStyle Hidden -RedirectStandardOutput (Join-Path $logRoot 'server.stdout.log') -RedirectStandardError (Join-Path $logRoot 'server.stderr.log') -PassThru
$records=@(@{pid=$backendProcess.Id;kind='backend';started=$backendProcess.StartTime.ToUniversalTime().ToString('o')})
if ($Dev) {
    $vitePath=Join-Path $projectRoot 'frontend\node_modules\vite\bin\vite.js'
    $nodeExe=(Get-Command node).Source
    $viteProcess=Start-Process -FilePath $nodeExe -ArgumentList @("`"$vitePath`"",'--host','127.0.0.1') -WorkingDirectory (Join-Path $projectRoot 'frontend') -WindowStyle Hidden -RedirectStandardOutput (Join-Path $logRoot 'vite.stdout.log') -RedirectStandardError (Join-Path $logRoot 'vite.stderr.log') -PassThru
    $records+=@{pid=$viteProcess.Id;kind='vite';started=$viteProcess.StartTime.ToUniversalTime().ToString('o')}
}
$records | ConvertTo-Json -Depth 4 | Set-Content -Encoding UTF8 -LiteralPath (Join-Path $logRoot 'services.json')
for ($attempt=0;$attempt -lt 40;$attempt++) {
    try { $health=Invoke-RestMethod 'http://127.0.0.1:8000/api/health' -TimeoutSec 2; if ($health.status -eq 'ok') { Write-Output 'AeroOpt AI: http://127.0.0.1:8000'; Write-Output 'API docs: http://127.0.0.1:8000/api/docs'; if ($Dev) {Write-Output 'Vite: http://127.0.0.1:5173'}; exit 0 } } catch {}
    Start-Sleep -Milliseconds 500
}
throw 'Backend did not become healthy. Inspect results/phase5/logs/server.stderr.log'
