param([int]$Workers = 16)
$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot\..
try {
    foreach ($cmd in @('preflight_phase3','run_phase3 init','run_phase3 prepare','generator_audit_phase3','run_phase3 smoke','run_phase3 run','finalize_phase3')) {
        $parts = $cmd -split ' '
        $module = 'scripts.' + $parts[0]
        if ($parts.Length -gt 1) {
            $action = $parts[1]
            if ($action -eq 'init') { python -m $module $action }
            elseif ($action -eq 'smoke') { python -m $module $action --stage formal --workers 4 }
            else { python -m $module $action --workers $Workers }
        } else { python -m $module }
        if ($LASTEXITCODE -ne 0) { throw "$cmd failed; completed jobs are preserved" }
    }
} finally { Pop-Location }
