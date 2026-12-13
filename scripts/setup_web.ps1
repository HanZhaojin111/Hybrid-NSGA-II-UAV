param([switch]$WithBrowserTests,[switch]$RuntimeOnly)
$ErrorActionPreference='Stop'
$projectRoot=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
Set-Location -LiteralPath $projectRoot
if (-not (Test-Path -LiteralPath '.venv\Scripts\python.exe')) { python -m venv .venv; if ($LASTEXITCODE -ne 0) {throw 'venv creation failed'} }
& '.\.venv\Scripts\python.exe' -m pip install -r requirements-web.txt
if ($LASTEXITCODE -ne 0) {throw 'Python dependency install failed'}
if (-not $RuntimeOnly) {
Push-Location frontend
try { npm ci; if ($LASTEXITCODE -ne 0) {throw 'npm ci failed'}; if ($WithBrowserTests) {npx playwright install chromium; if ($LASTEXITCODE -ne 0) {throw 'Browser install failed'}} } finally {Pop-Location}
}
Write-Output 'Dependencies installed. Run scripts/start_web.ps1 next.'
