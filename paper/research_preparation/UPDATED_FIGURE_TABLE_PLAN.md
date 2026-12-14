# Updated Paper Figure & Table Plan (`UPDATED_FIGURE_TABLE_PLAN.md`)

**Date**: 2026-12-14 (Integrates Phase 3 frozen assets + 14 newly generated Phase 6 publication figures in `results/phase6_sci_extensions/figures/`.)

## 1. Main Manuscript Figures (Recommended: 10 Figures)

| Fig # | Title / Purpose | Source Asset Path | Status | Target Section |
|---|---|---|---|---|
| **Fig. 1** | Four urban environments (obstacles, NFZ, wind vectors, risk heatmap) | `results/phase3/figures/Figure02_formal_environments.pdf` | Reuse / Minor polish | Sec. 3 / 5.1 |
| **Fig. 2** | Two-level Directed A*–NSGA-II architecture & dual-layer chromosome $(\pi, c)$ | `results/phase3/figures/Figure01_architecture_encoding.pdf` | Redraw vector schematic (remove "Hybrid A*" ambiguity) | Sec. 4 |
| **Fig. 3** | Representative routes, 3D/2D Pareto fronts, and 4-preference trade-offs | `Figure03` + `Figure04` + `Figure05` (`results/phase3/figures/`) | Merge into crisp 2×2 panel | Sec. 5.3 |
| **Fig. 4** | E1 Modern 3-objective MOEA comparison (M3, M4, MOEA/D, NSGA-III, SPEA2, M5) across 4 environments | `results/phase6_sci_extensions/figures/Phase6_Fig01_modern_moea_comparison.pdf` | **Ready (Generated)** | Sec. 5.3 |
| **Fig. 5** | E2 Representation-space matched comparison (Finite vs. Smoothed) & E1/E2 10-block paired CIs | `Phase6_Fig02_representation_matched.pdf` + `Phase6_Fig12_paired_block_ci.pdf` | **Ready (Generated; can merge 2 panels)** | Sec. 5.3 |
| **Fig. 6** | Multi-algorithm unsmoothed HV convergence trajectories (0–4000 evals) | `results/phase6_sci_extensions/figures/Phase6_Fig13_convergence_curves.pdf` | **Ready (Generated)** | Sec. 5.3 |
| **Fig. 7** | E5 Dual-layer vs. single-layer encoding (40-map HV/IGD + exact $n=4$ coverage + wind regime gain) | `Phase6_Fig04`, `Phase6_Fig05`, `Phase6_Fig10` (`results/phase6_sci_extensions/figures/`) | **Ready (Generated; merge into 3-panel)** | Sec. 5.4 |
| **Fig. 8** | E4 10-block 8-way ablation & factorial main/interaction effects (H, L, S) | `Phase6_Fig06_ablation_10block.pdf` + `Phase6_Fig07_factorial_effects_10block.pdf` | **Ready (Generated)** | Sec. 5.5 |
| **Fig. 9** | E4 Mechanism diagnostics: 2-opt acceptance/budget & smoothing objective trade-offs | `Phase6_Fig08_2opt_diagnostics.pdf` + `Phase6_Fig09_smoothing_diagnostics.pdf` | **Ready (Generated)** | Sec. 5.5 |
| **Fig. 10** | Scalability (5–50 tasks precomp vs. opt runtime) & E6 active battery stress feasibility | `Figure15_runtime_memory.pdf` + `Phase6_Fig11_battery_stress.pdf` + `Phase6_Fig14_runtime_breakdown.pdf` | **Ready (Generated)** | Sec. 5.6 |

## 2. Supplementary Figures (All Ready)
- **Fig. S1**: E3 External 20k vs. Internal 4k Reference-Front Sensitivity (`Phase6_Fig03_external_reference_sensitivity.pdf`, $\rho = 1.000$).
- **Fig. S2–S5**: Existing Phase 3 `Figure16` (wind energy), `Figure17` (risk adaptation), `Figure19` (exact reference), `Figure20` (Phase 2 evaluator microbenchmark).

## 3. Main Manuscript Tables (All CSV Sources Ready)
- **Table 1**: Literature comparison matrix (`LITERATURE_MATRIX.csv`).
- **Table 2**: Model & frozen algorithm parameters (`Table01_parameters.csv`, `PHASE6_EXPERIMENT_PROTOCOL.md`).
- **Table 3**: E1 & E2 Main and representation-matched quality (`Phase6_Table01_Main_And_Matched_Quality.csv`).
- **Table 4**: 10-block statistical inference (`Phase6_Table03_Statistical_Inference.csv`).
- **Table 5**: E5 Dual-layer vs. single-layer encoding (`Phase6_Table02_Finite_And_Encoding_Quality.csv` + `exact_small_scale.json`).
- **Table 6**: E4 10-block ablation & H/L/S diagnostics (`Phase6_Table04_Ablation_10Block_Diagnostics.csv`, `Phase6_Table05_Factorial_10Block_Effects.csv`).
- **Table 7**: Scalability & E6 battery stress (`Table08_scalability.csv`, `Phase6_Table06_Battery_Stress.csv`).
