# Reproducibility

## Verified environment and lightweight validation

Use Python3.13, requirements-phase3-lock.txt; additional API dependencies are in requirements-web-lock.txt. The installed-version and hardware record is results/github_release/reproducibility/environment.json (deidentified: no hostname or user directories). Original machine CPU: Intel Core i9-14900HX, 24 cores/32 logical processors, about32GiB installed RAM. No pymoo solver is substituted for the implemented NSGA-II; pymoo supports the independent metric validation tests. Frontend versions are locked in frontend/package-lock.json. Original performance measurements are machine/load dependent.

```bash
git clone https://github.com/HanZhaojin111/Hybrid-NSGA-II-UAV.git
cd Hybrid-NSGA-II-UAV
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
python -m pip install -r requirements-phase3-lock.txt
python -m scripts.research_smoke --output results/reproduction_smoke
python -m pytest -q tests/test_core.py tests/test_phase2.py tests/test_phase3.py tests/test_phase3_analysis.py
```

The small experiment uses a new map/seed, all five actual methods and IndependentRouteAudit. It writes only its requested output directory and actual Pareto PNG/PDF, not formal results. Lightweight CI runs the four existing core test modules plus this experiment and frontend tests/type/build. Full Web integration additionally requires the actual local service and restored evidence. CI does not schedule the2417-job study.

## Data, frozen protocol and reruns

```bash
# Private repository: authenticate to GitHub first (gh auth login).
python -m scripts.restore_research_data
python -m scripts.restore_research_data --verify-only
python -m scripts.run_phase3 status
```

The complete restoration manifest is data/RESEARCH_DATA_MANIFEST.json. Private Release access requires GitHub authorization; a manually downloaded archive can be supplied with --archive. --verify-only checks every restored byte. Existing different files are never silently overwritten. Preserve the archive for offline verification.

Main budget4000/population64; optimizer seeds1000–1009, generator seeds201–210. M4/M5 crossover0.9/mutation0.4; M3 crossover0.7/mutation0.4 and seven independent weights; M5 floor40% heuristic,0.1 local proposals,A7. Scale/robustness budget1000. The frozen source hashes and exact settings are in configs/phase3_frozen.json; do not replace them with generic defaults. A* minimizes a local additive proxy; final route energy includes all turns and uses independent midpoint integration. Ordinary Git attributes disable newline normalization to preserve the frozen byte hashes on Windows/Linux.

```bash
# These commands are for a separate reproduction clone, not the preserved local archive.
python -m scripts.run_phase3 run --stage formal --workers 4
python -m scripts.run_phase3 run --stage ablation --workers 4
python -m scripts.run_phase3 run --stage scalability --workers 4
python -m scripts.run_phase3 run --stage robustness --workers 4
# Resume: the same commands verify and reuse completed checkpoints.
python -m scripts.analyze_phase3 --workers 4
python -m scripts.statistics_phase3
python -m scripts.tables_phase3
python -m scripts.plot_phase3
```

`python -m scripts.run_phase3 smoke --workers 2` is a historical formal-budget subset and can still cost substantial time; the new research_smoke is the lightweight alternative. `python -m scripts.run_phase3 status` verifies checkpoints and reports progress. A truly fresh full experiment should be isolated in another clone/output copy; preserve the original evidence first. The historical all-stage wrapper exists at scripts/run_all_phase3.ps1. `finalize_phase3` includes legacy baseline timing repairs and writes derived results, so it is not a read-only integrity command. Do not execute it on the protected original workspace.

## Statistics and figures

The canonical pipeline is analyze_phase3 -> statistics_phase3 -> tables_phase3 -> plot_phase3. Normalization and empirical fronts are stage/map specific. Ten generator blocks address shared environment structure; ablations have only three blocks. Run derived rebuilding only in the remote reproduction clone. Plotting can select one figure, e.g. `python -m scripts.plot_phase3 Figure04_pareto3d`; full source and original plotting inputs are retained. Frozen formal outcomes are not recomputed or edited for publication.

## Supplementary Web

After restoring data and installing both dependency locks, run npm ci and npm run build in frontend, then python -m backend.api.webapp. It listens on127.0.0.1:8000. Full integration command: python -m pytest -q after that service is genuinely running; otherwise the Web module intentionally skips and is not a full pass. Historical software test records are distinguished from the new clone/CI validation. No GitHub Pages deployment is configured.
