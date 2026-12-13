param([int]$Workers = 4)
$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot\..
try {
    python -m pytest -q --junitxml=results/phase2/logs/pytest.xml
    if ($LASTEXITCODE -ne 0) { throw 'Tests failed' }
    foreach ($module in @('audit_phase2','compare_m3')) {
        python -m "scripts.$module"
        if ($LASTEXITCODE -ne 0) { throw "$module failed" }
    }
    python -m scripts.run_phase2 --workers $Workers
    if ($LASTEXITCODE -ne 0) { throw 'Experiments failed' }
    python -m scripts.revise_m3_phase2
    if ($LASTEXITCODE -ne 0) { throw 'M3 revision failed' }
    foreach ($module in @('export_phase2','plot_phase2')) {
        python -m "scripts.$module"
        if ($LASTEXITCODE -ne 0) { throw "$module failed" }
    }
    python -m scripts.verify_phase2 --workers $Workers
    if ($LASTEXITCODE -ne 0) { throw 'Independent audit failed' }
    foreach ($module in @('seal_phase2','report_phase2')) {
        python -m "scripts.$module"
        if ($LASTEXITCODE -ne 0) { throw "$module failed" }
    }
} finally { Pop-Location }
