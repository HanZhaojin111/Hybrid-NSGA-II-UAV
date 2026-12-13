$ErrorActionPreference='Stop'
$projectRoot=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
foreach($relativePath in @('backend\api\webapp.py','configs\phase3_frozen.json','results\phase3\manifest.json','frontend\dist\index.html')) {
    if(-not(Test-Path -LiteralPath (Join-Path $projectRoot $relativePath))){throw "Missing required file: $relativePath. Run setup_web.ps1 and build_web.ps1 first."}
}
Set-Location -LiteralPath $projectRoot
$pythonExe=if(Test-Path '.venv\Scripts\python.exe'){(Resolve-Path '.venv\Scripts\python.exe').Path}else{(Get-Command python).Source}
& $pythonExe -m scripts.verify_demo_data
if($LASTEXITCODE -ne 0){throw 'Frozen core or dataset integrity check failed'}
& (Join-Path $PSScriptRoot 'start_web.ps1') -NoBuild
if($LASTEXITCODE -ne 0){throw 'Local service startup failed'}
Start-Process 'http://127.0.0.1:8000/#dashboard'
