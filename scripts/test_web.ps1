$ErrorActionPreference='Stop'
$projectRoot=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
Set-Location -LiteralPath $projectRoot
& (Join-Path $PSScriptRoot 'start_web.ps1')
$pythonExe=if(Test-Path '.venv\Scripts\python.exe'){(Resolve-Path '.venv\Scripts\python.exe').Path}else{(Get-Command python).Source}
& $pythonExe -m pytest -q --junitxml=results/phase5/tests/all-python.xml
if ($LASTEXITCODE -ne 0) {throw 'Python tests failed'}
$env:AEROOPT_TEST_OUT='../results/phase5/tests'
$env:AEROOPT_SCREENSHOTS='../results/phase5/screenshots/after'
Push-Location frontend
try { npm test; if ($LASTEXITCODE -ne 0) {throw 'Frontend unit tests failed'}; npm run e2e; if ($LASTEXITCODE -ne 0) {throw 'Browser tests failed'} } finally {Pop-Location}
