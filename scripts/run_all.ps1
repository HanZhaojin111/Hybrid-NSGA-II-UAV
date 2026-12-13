param([int]$Budget = 400, [int]$Population = 32)
$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot\..
try {
    python -m pytest -q --junitxml=results/logs/pytest.xml
    if ($LASTEXITCODE -ne 0) { throw 'Tests failed' }
    python -m scripts.run_phase1 --budget $Budget --population $Population
    if ($LASTEXITCODE -ne 0) { throw 'Benchmark failed' }
    python -m scripts.postprocess
    if ($LASTEXITCODE -ne 0) { throw 'Postprocess failed' }
    python -m scripts.verify_outputs
    if ($LASTEXITCODE -ne 0) { throw 'Audit failed' }
    python -m scripts.make_report
    if ($LASTEXITCODE -ne 0) { throw 'Report failed' }
} finally { Pop-Location }
