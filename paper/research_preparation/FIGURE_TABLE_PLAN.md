# Paper Figure & Table Plan (`FIGURE_TABLE_PLAN.md`)

**Date**: 2026-12-13  
**Principle**: Select **8–10 high-density, publication-grade main manuscript figures** (merging related panels cleanly rather than dumping all 20 raw Phase 3 figures) and place detailed diagnostic plots in **Supplementary Material**. No web UI screenshots are used as scientific figures.

---

## 1. Main Manuscript Figures (Planned: 9 Figures)

| Manuscript Fig | Scientific Purpose | Source Asset(s) & Script | Action Status | Suggested Panel Layout | Target Section | Supported Claim |
|---|---|---|---|---|---|---|
| **Fig. 1** | Problem schematic & 4 formal urban environments (obstacles, NFZ, wind vectors, risk heatmap, depot/targets) | `Figure02_formal_environments.pdf` (`scripts/plot_phase3.py`) | **Revise / Polish** (tighter typography, unified colorbar, add small problem schematic panel if helpful) | 2×2 (Simple, Urban, Dense, Complex Wind) | Sec. 3 / 5.1 | Visualizes asymmetric wind, risk hotspots, and obstacle complexity |
| **Fig. 2** | Two-level Directed A*–NSGA-II architecture & dual-layer chromosome $(\pi, c)$ with inter-leg turn coupling | `Figure01_architecture_encoding.pdf` (`scripts/plot_phase3.py`) | **Redraw (Vector Diagram)** — upgrade to crisp journal-grade TikZ/DrawIO/matplotlib vector schematic avoiding "Hybrid A*" ambiguity | 2-panel (Left: 2-stage flow; Right: dual-layer chromosome + repair + smoothing) | Sec. 4 | Clearly explains directed library, encoding, and budget accounting |
| **Fig. 3** | Qualitative route comparison & 4-preference decision-support trade-offs on representative urban/wind map | `Figure03_five_method_routes.pdf` + `Figure06_preferences_tradeoffs.pdf` | **Merge & Revise** into 1 crisp multi-panel figure | (a) Representative routes; (b) 4-preference trade-off bar/radar | Sec. 5.3 | Illustrates physical route differences (detours around risk/headwind) & operator choices |
| **Fig. 4** | 3D Pareto front & three 2D objective projections ($D$–$E$, $D$–$R$, $E$–$R$) | `Figure04_pareto3d.pdf` + `Figure05_pareto_projections.pdf` | **Merge & Update (after P0)** to include MOEA/D, NSGA-III, SPEA2, M4+S | 2×2 (3D front + 3 orthogonal 2D projections) | Sec. 5.3 | Visualizes non-dominated trade-off surface & coverage differences |
| **Fig. 5** | Main comparative HV & IGD distributions across 4 environments | `Figure07_hv_distributions.pdf` + `Figure08_igd_distributions.pdf` | **Merge & Update (after P0)** with modern MOEA baselines & external-front IGD | 2×4 or 2-row grouped box/violin plots (Row 1: HV; Row 2: IGD) | Sec. 5.3 | Core quantitative performance comparison across 40 maps |
| **Fig. 6** | Convergence trajectories (HV & IGD vs. logical evaluations, 0–4000) | `Figure09_hv_convergence.pdf` + `Figure10_igd_convergence.pdf` | **Merge & Update (after P0)** (unsmoothed curves, mean ± CI band) | 1×2 or 2×2 (HV & IGD convergence) | Sec. 5.3 | Demonstrates early-budget convergence advantage of heuristic seeding |
| **Fig. 7** | Paired statistical improvements & 95% generator-block bootstrap CIs | `Figure11_paired_improvements.pdf` (`statistics/comparisons.json`) | **Update (after P0)** to show M5 vs. M4, M4+S, M3, MOEA/D, NSGA-III, SPEA2 | 1×2 forest/paired-improvement plot (HV & IGD) | Sec. 5.3 | Shows robust block-level statistical inference & adverse maps transparently |
| **Fig. 8** | Mechanistic ablation (`A0–A7`), matched controls, and dual-layer vs. single-layer encoding | `Figure12_factorial_outcomes.pdf` + `Figure13_mechanism_effects.pdf` | **Merge & Update (after P1 E4+E5)** with 10-block ablation & encoding control | 1×3 (a: A0–A7 HV/IGD; b: factorial effects; c: dual vs single layer) | Sec. 5.4 | Quantifies H×S synergy, L inefficiency, and dual-layer encoding benefit |
| **Fig. 9** | Scalability (5–50 tasks: quality rank + precomputation vs. optimization runtime) & stress-test robustness | `Figure14_scaling_quality.pdf` + `Figure15_runtime_memory.pdf` + `Figure18_battery_feasibility.pdf` | **Merge & Update (after P1 E6)** | 1×3 (a: scaling quality; b: stacked precomp+opt runtime; c: battery stress feasibility) | Sec. 5.5 | Exposes $O(n^2)$ precomputation bottleneck & active constraint handling |

---

## 2. Supplementary Figures (Keep Existing High-Res PDFs)
- **Fig. S1**: Wind-multiplier energy response (`Figure16_wind_energy.pdf`) — *Reuse as-is*.
- **Fig. S2**: Risk-field shift/scaling adaptation (`Figure17_risk_adaptation.pdf`) — *Reuse as-is*.
- **Fig. S3**: Small-scale finite candidate-space exact enumeration verification (`Figure19_exact_reference.pdf`) — *Reuse as-is*.
- **Fig. S4**: Phase 2 fixed-200-request evaluator caching microbenchmark (`Figure20_engineering_speedup.pdf`) — *Reuse as-is (clearly labeled microbenchmark only)*.

---

## 3. Main Manuscript Tables (Planned: 6–7 Tables)

| Manuscript Table | Contents | Existing Source | Status |
|---|---|---|---|
| **Table 1** | Comparative literature summary (8–10 key papers vs. our work across targets, objectives, wind, obstacles, encoding, baselines) | `LITERATURE_MATRIX.csv` | **New (from verified corpus)** |
| **Table 2** | Mathematical model & frozen algorithm parameters with units | `Table01_parameters.csv`, `Table02_environments.csv` | **Reuse / Merge** |
| **Table 3** | Main comparative HV & IGD (Mean ± SD across 4 environments + grand mean) | `Table03_formal_quality.csv` | **Update with P0 baselines** |
| **Table 4** | Statistical inference summary (40-map & 10-block Holm $p$, 95% block CI, rank-biserial $r$, W/T/L) | `Table06_inference.csv` | **Update with P0 baselines** |
| **Table 5** | 8-way ablation (`A0–A7`) & representation-matched controls (`A4 vs A0`, `A7 vs A3`, `A3 vs A0`, `A7 vs A4`) | `Table07_ablation.csv`, `Supplement_representation_matched.csv` | **Update with P1 10-block ablation** |
| **Table 6** | Scalability breakdown (5–50 tasks: library size, precompute time, optimization time, end-to-end time, feasibility) | `Table08_scalability.csv` | **Reuse as-is** |
| **Table 7** | Stress-test robustness & failure taxonomy (wind/density/risk/battery + 0.01 Wh certificate vs. 5 Wh budget limit) | `Table09_robustness.csv` | **Update with P1 tight-battery suite** |
