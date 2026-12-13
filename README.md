# A hybrid A*–NSGA-II approach for multi-objective multi-target UAV path planning

[English](README.md) | [简体中文](README_CN.md)

Research implementation and reproducible numerical experiments.  
Publication status: Manuscript in preparation.

## 1. Overview

Five methods, 40 formal maps in four synthetic environments, 10 optimizer seeds for stochastic methods, 2657 experiment records / 2417 distinct jobs, and 43329 independently audited saved routes. The study originates from Tongji University's *Fundamentals of Artificial Intelligence* course. Its intended research output is a manuscript; the Web interface is supplementary. The title is provisional and the novelty of the integration has not been established by a comprehensive literature review.

Core method: **Hybrid A*–NSGA-II**. Research core **2.0.0**, supplementary Web **5.0.0**. The former software engineering name was AeroOpt-AI; historical package names and code imports are deliberately retained. This is a **single-UAV, multi-target, multi-objective route-planning** study, not a multi-UAV or validated dynamics-based trajectory-planning system.

## 2. Problem Formulation

$$
\min_P \mathbf F(P)=[D(P),E(P),R(P)].
$$
$$
D(P)=\sum_i\|p_{i+1}-p_i\|_2,\quad
E(P)=\frac{\sum_j(P_0+k\|v_g-w_j\|^3)\Delta t_j+\lambda_\theta\sum_i|\Delta\theta_i|}{3600},\quad
R(P)\approx\sum_j\rho_j\Delta s_j.
$$

Distance is in metres, energy in Wh, and accumulated dimensionless-field risk in metres. The numerical model uses composite midpoint integration at at most 5 m and bilinear field interpolation. Defaults: 10 m cells, 120 W baseline power, 0.08 cubic-air-speed coefficient, 4 J/rad turn cost, 160 Wh battery and 16 m/s maximum air speed. Constraints enforce one execution of each task in the designated order, return to base, closed-cell collision avoidance, conservative safety clearance, battery capacity and continuous air-speed bounds. Passing another task coordinate is not executing that task. See [frozen model](docs/MATHEMATICAL_MODEL.md) and [current algorithm clarification](docs/FINAL_ALGORITHM.md).

## 3. Methodology

Directed multi-cost A* builds up to four distinct local candidates per directed task pair; reverse legs are searched separately. The additive search energy is an upper-bound-based proxy, without complete-route connection turns. Final physical objectives are independently integrated on the full decoded route. The dual-layer chromosome combines a task permutation with local candidate indices. NSGA-II uses constraint dominance, nondominated sorting, crowding, OX, mutation and elitist survival. The hybrid adds heuristic initialization, Pareto-nonworsening multi-objective 2-opt proposals and collision-aware per-leg smoothing. All evaluated feasible nondominated solutions enter the archive. This is an implemented integration, not a claim that A*, NSGA-II or 2-opt was invented here.

![Implemented framework and actual chromosome example](results/phase3/figures/Figure01_architecture_encoding.png)

[Source/function index](docs/ALGORITHM_SOURCE_INDEX.md). Baselines: M1 NN+Dijkstra; M2 NN+A*; M3 seven-weight GA+A*; M4 standard NSGA-II; M5 Hybrid A*–NSGA-II.

## 4. Experimental Setup

Simple, Urban, Dense and Complex Wind; generator seeds 201–210; optimizer seeds 1000–1009. M1/M2 run once per map, not ten duplicate deterministic samples. Main/ablation budget 4000, requested population 64; scalability/robustness budget 1000. M4/M5 share 0.9 crossover and 0.4 mutation; M3 uses 0.7/0.4. M5 uses floor(40% × population) heuristic starts, 10% local proposals and frozen A7. Cache hits, smoothing and local proposals consume full-route logical evaluations. Precomputation and genuine wall time are recorded separately.

Record counts: main 1280; ablation 960 (A0/A7 include 240 aliases, not extra jobs); scalability 375; robustness 42. [Protocol](docs/FINAL_EXPERIMENT_PROTOCOL.md).

![Actual formal environments](results/phase3/figures/Figure02_formal_environments.png)

## 5. Main Results

Ratios below use grand means, not the mean of per-map percentages. Positive values favour M5. W/T/L refers to actual map means, not individual-map significance. CI is the absolute-improvement generator-block bootstrap interval; p is the block-level, within-family Holm-adjusted two-sided Wilcoxon result.

|Comparison|Metric|Mean-ratio improvement|Map W/T/L|Block 95% CI|Block Holm p|
|---|---|---:|---|---|---:|
|M5 vs M4|HV|41.76%|40/0/0|[0.280892, 0.367174]|0.00390625|
|M5 vs M4|IGD|58.43%|35/0/5|[0.070083, 0.120416]|0.00390625|
|M5 vs M3|HV|53.26%|40/0/0|[0.330490, 0.444346]|0.00390625|
|M5 vs M3|IGD|65.68%|38/0/2|[0.096997, 0.164584]|0.00390625|

|Environment|M4 HV mean ± SD|M5 HV mean ± SD|M4 IGD mean ± SD|M5 IGD mean ± SD|
|---|---:|---:|---:|---:|
|Simple|0.8457 ± 0.1720|1.0335 ± 0.1732|0.0448 ± 0.0284|0.0155 ± 0.0153|
|Urban|0.8150 ± 0.2096|1.1028 ± 0.1278|0.1201 ± 0.0783|0.0887 ± 0.0752|
|Dense|0.7475 ± 0.1813|1.1398 ± 0.1039|0.1819 ± 0.0749|0.0855 ± 0.0608|
|Complex Wind|0.7184 ± 0.2135|1.1561 ± 0.1599|0.3010 ± 0.1528|0.0797 ± 0.0903|

Within-map optimizer replicates are not independent maps. Related environments share generator seeds, so the ten generator blocks are also analysed. HV uses common same-map normalization and reference (1.1,1.1,1.1); IGD uses the empirical union. Unfavourable IGD maps remain included. [Statistics](docs/STATISTICAL_ANALYSIS.md), [machine-readable claim evidence](claim_evidence.csv).

## 6. Pareto Front Visualization

![Actual three-objective fronts](results/phase3/figures/Figure04_pareto3d.png)
![Three two-objective projections](results/phase3/figures/Figure05_pareto_projections.png)
![Representative preference trade-offs](results/phase3/figures/Figure06_preferences_tradeoffs.png)

Saved feasible routes, not fitted surfaces. Full PNG/PDF originals, provenance and data sources are indexed in [paper assets](docs/PAPER_ASSET_INDEX.md).

## 7. Ablation Study

All eight H/L/S combinations, twelve scenarios but only three generator-seed blocks. A5 has a better mean than A7 in the formal ablation; individual mechanisms have not established block-level, multiplicity-corrected significance. Standalone 2-opt gains are unstable. Frozen A7 is retained rather than selected after inspecting outcomes. M5 versus M4 includes representation expansion by smoothing; A4/A0 and A7/A3 provide matched-representation controls. See [factorial evidence](results/phase3/statistics/factorial.json).

## 8. Repository Structure

```text
backend/             frozen algorithms, model, metrics and supplementary API
frontend/            supplementary React/TypeScript source and lockfile
configs/, datasets/  frozen experiment settings and baseline environments
scripts/, tests/     experiment, analysis, restoration and validation tools
results/phase3/      tracked figures, tables and statistical summaries
data/                complete external-evidence manifest (Release companion)
docs/                model, protocol, provenance and reproduction indices
.github/workflows/   lightweight validation; no full experiment per push
```

Actual stable imports and paths are preserved; large evidence is restored to its original relative locations, not moved into a new experiment framework.

## 9. Installation

Python 3.13 was used; create an isolated environment. Node 24 is needed only to build/test the supplementary frontend.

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

The new small smoke is explicitly separate from the formal results and generates actual feasible fronts and independent audits. There is no real UAV interface.

## 10. Reproducibility

The repository is private. Authorized readers obtain the full raw evidence using the Release companion, including per-job solutions, maps, candidate libraries, checksums, failed cases and historical checkpoints:

```bash
# Private repository: authenticate to GitHub first (gh auth login).
python -m scripts.restore_research_data
python -m scripts.restore_research_data --verify-only
python -m scripts.run_phase3 status
```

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

Completed jobs are hash-checked and resumed; a complete fresh run involves 2417 jobs and substantial CPU time. Do not run the full study for a smoke test. `python -m scripts.finalize_phase3` is the historical all-derived-output pipeline and also performs timing repairs; use it only in a reproduction clone, never on the preserved original archive. Read [reproduction guide](docs/REPRODUCIBILITY.md) and [data availability](docs/DATA_AVAILABILITY.md) before running. No formal experiment was rerun for this publication task.

## 11. Supplementary Visualization

The existing FastAPI/React interface supports local inspection and interaction, not the principal paper contribution. After restoring data: install `requirements-web-lock.txt`, run `npm ci` and `npm run build` in `frontend`, then `python -m backend.api.webapp` from the repository root; open http://127.0.0.1:8000. Windows also supports `scripts/start_demo.ps1`. [Software boundaries](docs/ADVANCED_SIMULATION.md).

## 12. Limitations

The vehicle model is two-dimensional at fixed visualization height and constant 8 m/s ground speed. Energy is an uncalibrated proxy; risk is not accident probability. Candidate paths and smoothing define a finite/limited representation, not a proof of continuous-space global Pareto optimality. IGD uses a same-map empirical reference front. Related environments share generator structure: maps, optimizer seeds and generator blocks are different statistical units. Results are conditional on this model and budget. Supplementary event replanning supports one synthetic change per mission at an actual task-completion grid position; it is not continuous control or real-flight avoidance. Multi-version continuation archives are not independently importable.

The historical approximately 30.98× engineering speedup is only a fixed-chromosome evaluator benchmark, not end-to-end planning speed. Historical documents are stage-specific: old statements that no Web interface existed refer to that stage, not current software.

## 13. References

- Hart, Nilsson and Raphael (1968), *A Formal Basis for the Heuristic Determination of Minimum Cost Paths*. [DOI](https://doi.org/10.1109/TSSC.1968.300136).
- Deb, Pratap, Agarwal and Meyarivan (2002), *A fast and elitist multiobjective genetic algorithm: NSGA-II*. [DOI](https://doi.org/10.1109/4235.996017).
- Zeng, Xu and Zhang (2019), *Energy Minimization for Wireless Communication With Rotary-Wing UAV*. [DOI](https://doi.org/10.1109/TWC.2019.2902559). Background only: its full rotorcraft propulsion model is not implemented here.

See [verified bibliography](references.bib) and [metadata verification](docs/REFERENCE_VERIFICATION.md).

## 14. Citation

Cite the repository title, URL and version/tag, not a nonexistent journal paper or DOI: https://github.com/HanZhaojin111/Hybrid-NSGA-II-UAV, v5.0.0. Team authorship is explicitly not yet confirmed; no author-bearing CITATION.cff is fabricated. [Citation status](docs/CITATION_STATUS.md). No open-source licence has been selected; this private deposit does not grant a licence.
