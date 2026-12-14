# Phase 6 Pre-Registered Experimental Protocol (`PHASE6_EXPERIMENT_PROTOCOL.md`)

**Frozen Date**: 2026-12-13 (prior to launching any Phase 6 batch execution)  
**Frozen Core Protected**: `v2.0.0` (`backend/`, `configs/phase3_frozen.json`, `results/phase3/` — 39 baseline SHA-256 hashes recorded in `results/phase6_sci_extensions/audit/frozen_baseline_hashes.json`).  
**Output Isolation**: All new code resides in `experiments/phase6/`; all new data, statistics, audits, tables, and figures reside in `results/phase6_sci_extensions/`.

---

## 1. Study Classification & Anti-Leakage Discipline

We explicitly distinguish two classes of experiments:
- **Class A — Extended Validation on the 40 Frozen Phase 3 Maps** (`Simple`, `Urban`, `Dense`, `Complex Wind`; seeds `201–210`; 10 generator-seed blocks; 10 optimizer seeds `1000–1009`; 4,000 logical evaluations): Because Phase 3 results for M1–M5 on these 40 maps were already observed, adding modern MOEAs (E1), representation-matched controls (E2), external high-budget reference fronts (E3), 10-block ablations (E4), and encoding controls (E5) on these maps is classified as **extended comparative validation**, NOT unseen out-of-sample testing. Frozen M4/M5 parameters are NOT re-tuned.
- **Class B — Independent Unseen Maps** (Calibration dev seeds `501–503` used only for battery tier calibration; E6 formal battery stress seeds `601–605`; E5 small-scale exact enumeration seeds `701–704`, $n=4$ tasks): Completely disjoint from Phase 3 formal seeds `201–210` and robustness seeds `401–404`.

**Success Criterion**: Answering the 7 scientific questions truthfully. M5 ranking first is **never** a success condition; unfavorable or non-significant outcomes are retained verbatim.

---

## 2. Frozen Experiment Matrix (E1–E6)

| Exp | Scientific Question | Algorithms / Variants | Map Set | Seeds | Budget | Representation Space |
|---|---|---|---|---|---|---|
| **E1** | Comparison vs. modern 3-objective MOEAs | **MOEA/D** ($N=66, T=10, \delta=0.9, n_r=2$), **NSGA-III** ($N=66, H=10$), **SPEA2** ($N=64, \bar{N}=64$); compared against frozen **M3, M4, M5** | 40 Phase 3 formal maps (10 blocks) | `1000–1009` (10) | 4,000 logical evals | Finite directed candidate library (same as M4) |
| **E2** | Search gain vs. smoothing space expansion | **M4-S** (NSGA-II + S), **M5-NoS** (H+L, no S), **MOEA/D-S** (MOEA/D + S), **NSGA-III-S** (NSGA-III + S); compared with frozen **M4, M5** | 40 Phase 3 formal maps (10 blocks) | `1000–1009` (10) | 4,000 logical evals | Matched finite (M4, M5-NoS, MOEA/D, NSGA-III, SPEA2) vs. Matched smoothed (M4-S, M5, MOEA/D-S, NSGA-III-S) |
| **E3** | Sensitivity to IGD reference front | Independent high-budget pool: **M4, MOEA/D, NSGA-III, SPEA2** (finite space) and **M4-S, M5, MOEA/D-S, NSGA-III-S** (smoothed space) | 40 Phase 3 formal maps | Independent ref seed `9901` | **20,000** logical evals per solver | Two separate frozen reference fronts: $P^*_{\text{ext,finite}}$ and $P^*_{\text{ext,smooth}}$ (never mixing incompatible spaces; never adding 4k test archives) |
| **E4** | Powered 10-block ablation + real mechanism diagnostics | Full $2^3$ factorial **A0–A7** (`None, H, L, S, H+L, H+S, L+S, H+L+S`) with instrumented H/L/S telemetry | All **40 formal maps (10 generator blocks)** | `1000–1009` (10) | 4,000 logical evals | Both matched (`A4 vs A0`, `A7 vs A3`) and full factorial; diagnostic re-runs log exact H/L/S counters |
| **E5** | Independent value of dual-layer encoding | **Encoding-1** (Single-layer distance-priority leg), **Encoding-2** (Single-layer balanced-weight `[0.34,0.33,0.33]` leg), **Encoding-3** (Dual-layer `M4`, no smoothing) + **Small-scale exact enumeration** ($n=4$, 4 maps seeds `701–704`) | 40 Phase 3 formal maps + 4 exact maps ($n=4$) | `1000–1009` (10) | 4,000 logical evals (and exact exhaustive) | Strictly finite candidate space (smoothing OFF for all three to isolate encoding) |
| **E6** | Active battery constraint stress | **M3, M4, M5, MOEA/D, NSGA-III, SPEA2** across dev-calibrated tiers: **Loose `160 Wh`**, **Medium `12 Wh`**, **Tight `8 Wh`**, **Ultra-Tight `5 Wh`**, **Certified Infeasible `1 Wh`** | 5 unseen `Urban` maps ($n=10$, seeds `601–605`) | `1200–1204` (5) | 2,000 logical evals | Standard per-algorithm space; tracks feasibility rate, first feasible eval, battery margin, and certified infeasibility |

---

## 3. Shared Fairness & Implementation Rules

1. **Common Operators**: All dual-layer evolutionary algorithms (M4, M5, MOEA/D, NSGA-III, SPEA2, M4-S, M5-NoS, MOEA/D-S, NSGA-III-S) use identical OX crossover ($p_c = 0.9$), uniform leg crossover ($0.5$), inversion mutation ($p_m = 0.4$), single-leg random mutation ($p_m = 0.4$), modulo repair (`repair`), and `Evaluator` logical budget accounting (cache hits, smoothing evaluations, and 2-opt trials all consume budget).
2. **Population Sizes**: M4/M5/SPEA2 use $N=64$; MOEA/D and NSGA-III use $N=66$ (exact Das-Dennis 3-objective simplex lattice $H=10 \Rightarrow \binom{12}{2}=66$, closest valid lattice size to 64). Total logical evaluation budget is strictly identical (`4,000`) for all methods.
3. **Constraint Handling**: Deb's constraint-domination principle (`violation_a < violation_b` dominates; ties broken by Pareto dominance / scalarized fitness) is applied uniformly across all MOEAs.
4. **Metrics & Normalization**:
   - **HV** (primary, strictly Pareto-compliant): Reference point `(1.1, 1.1, 1.1)` on map-specific shared min/max normalization across the evaluated algorithm suite (finite-space suite and extended-space suite computed cleanly without cross-space distortion).
   - **IGD**: Evaluated against the frozen independent 20,000-eval external reference front ($P^*_{\text{ext,finite}}$ for finite-space comparisons; $P^*_{\text{ext,smooth}}$ for extended-space comparisons). Note: external high-budget fronts remain empirical approximations, NOT true global Pareto fronts.
5. **Statistical Protocol**:
   - Statistical unit: **10 generator-seed blocks** (averaging across the 4 environments per generator seed `201–210` to account for shared building prefixes), reported alongside 40-map paired summaries.
   - Tests: Two-sided paired Wilcoxon signed-rank test + Holm step-down correction within pre-registered comparison families ($\alpha = 0.05$) + rank-biserial effect size + 10,000-replicate hierarchical bootstrap 95% CI (seed `9090`).
   - Failures: Empty feasible archive $\Rightarrow \text{HV}=0$, $\text{IGD}=\text{NA}$; never dropped from feasibility statistics.

---

## 4. Dev-Map Battery Calibration Record (Pre-Registration Basis for E6)

Evaluated on unseen dev maps (`Urban` $n=10$ and `Dense` $n=15$, seeds `501–503`):
- Energy lower bound $E_{\text{lb}}$: `1.609 – 2.615 Wh`
- Feasible optimized energy range: `6.065 – 11.436 Wh` (NN tours `6.630 – 11.293 Wh`)
- Frozen E6 tiers: **`160.0 Wh`** (Loose), **`12.0 Wh`** (Medium), **`8.0 Wh`** (Tight/Active), **`5.0 Wh`** (Ultra-Tight/Budget-Challenging), **`1.0 Wh`** (Certified Infeasible, $< E_{\text{lb}}$).
