$ErrorActionPreference='Stop'
Push-Location (Join-Path $PSScriptRoot '..\frontend')
try { npm run build; if ($LASTEXITCODE -ne 0) { throw 'Production build failed' } } finally { Pop-Location }
