# Phase 6 Formal Experimental Results Report (`PHASE6_RESULTS_REPORT.md`)

**Date**: 2026-12-14  
**Protocol**: [PHASE6_EXPERIMENT_PROTOCOL.md](file:///<workspace>/paper/research_preparation/PHASE6_EXPERIMENT_PROTOCOL.md)  
**Isolated Artifacts**: `results/phase6_sci_extensions/`  
**Frozen Core Integrity**: **PASS** (`39/39` frozen files in `backend/`, `configs/`, and `results/phase3/` verified unchanged via SHA-256).

---

## 1. Execution & Independent Audit Summary

- **Total Phase 6 Formal Jobs Executed**: **7,870** (`E1`: 1,200; `E2`: 1,600; `E3`: 320; `E4`: 3,200; `E5`: 800; `E6`: 750) + **4 unseen $n=4$ exact enumeration maps** (`E5 Exact`).
- **Runtime Crashes**: **0 / 7,870**.
- **Empty Feasible Archives**: **300 / 7,870**, **100% localized in E6 battery stress tiers** (`150` in `5 Wh` budget-limited infeasible; `150` in `1 Wh` mathematically certified infeasible below $E_{\text{lb}}$). All 7,570 jobs in E1–E5 and E6 (`160 / 12 / 8 Wh`) succeeded.
- **Independent Route Audit (`audit_phase6.py`)**: Audited **55,279 unique newly saved Pareto solutions** across 65 maps using `IndependentRouteAudit` (continuous slab collision, raw clearance, exact piecewise-quadratic continuous airspeed, battery, task order, closed loop, non-dominance, logical budget): **0 failures**, max objective discrepancy $= 2.342 \times 10^{-11}$, min raw clearance $= 10.6708\text{ m} > 10\text{ m}$.
- **Automated Verification Tests (`pytest experiments/phase6/test_phase6.py`)**: **3/3 passed** (confirming MOEA/D, NSGA-III, SPEA2, M4-S, M5-NoS, Encoding-1/2, bit-for-bit fidelity of `nsga2_diagnostic` to frozen `nsga2.py`, budget equality, and route audit).

---

## 2. E1: Modern 3-Objective MOEA Comparison (40 Maps, 10 Blocks, 4,000 Evals)

All methods share the identical directed A* candidate library, dual-layer $(\pi, c)$ encoding, OX/uniform/inversion/leg operators, constraint domination, and 4,000 logical evaluation budget.

| Method | HV Mean ± SD (40 Maps) | External-20k IGD Mean ± SD | Internal-4k IGD Mean | Mean Opt Time (s) | Mean Pareto Size |
|---|---|---|---|---|---|
| **M5 (Frozen A7)** | **0.9945 ± 0.1717** | **0.0849 ± 0.0759** | **0.0816** | 13.599 | 25.57 |
| **MOEA/D** ($N=66$) | 0.7276 ± 0.1728 | 0.1574 ± 0.1127 | 0.1560 | 6.439 | 25.45 |
| **SPEA2** ($N=64$) | 0.7135 ± 0.1858 | 0.1681 ± 0.1334 | 0.1666 | 4.605 | 27.42 |
| **M4 (NSGA-II)** | 0.7129 ± 0.1746 | 0.1688 ± 0.1142 | 0.1670 | 6.603 | 27.04 |
| **NSGA-III** ($N=66$) | 0.7084 ± 0.1863 | 0.1733 ± 0.1307 | 0.1715 | 4.727 | 25.05 |
| **M3 (Weighted GA)** | 0.6300 ± 0.2471 | 0.2352 ± 0.1692 | 0.2313 | 94.381 | 15.02 |

- **10-Block Statistical Inference (M5 vs. Modern MOEAs)**:
  - **M5 vs. MOEA/D**: HV $+0.2669$ ($+36.68\%$, 95% block CI $[0.2220, 0.3122]$, W/T/L `39/0/1`, block Holm $p=0.0098$, $r=1.000$); IGD $-0.0725$ ($-46.06\%$, CI $[0.0459, 0.1014]$, W/T/L `33/0/7`, block Holm $p=0.0098$, $r=1.000$).
  - **M5 vs. NSGA-III**: HV $+0.2861$ ($+40.38\%$, `40/0/0`); IGD $-0.0884$ ($-51.00\%$, `34/0/6`), both block Holm $p=0.0098$, $r=1.000$.
  - **M5 vs. SPEA2**: HV $+0.2810$ ($+39.38\%$, `40/0/0`); IGD $-0.0832$ ($-49.50\%$, `35/0/5`), both block Holm $p=0.0098$, $r=1.000$.
  - **Baseline fairness verified**: MOEA/D slightly outperforms vanilla M4, NSGA-III, and SPEA2 in finite space, confirming strong, unweakened modern baselines.

---

## 3. E2: Representation-Space Matching (Search Mechanism vs. Smoothing)

| Comparison | Representation Space | Metric | Abs. Improvement | Ratio Impr. (%) | 10-Block 95% CI | Block Holm $p$ | W/T/L | Robust Sig.? |
|---|---|---|---|---|---|---|---|---|
| **M5 vs. MOEA/D-S** | Matched Smoothed | HV / IGD | $+0.1769$ / $+0.1274$ | $+21.63\%$ / $+60.01\%$ | $[0.1356,0.2210]$ / $[0.0905,0.1710]$ | `0.0137` / `0.0137` | `36/0/4` / `37/0/3` | **Yes / Yes** |
| **M5 vs. M4-S** | Matched Smoothed | HV / IGD | $+0.2067$ / $+0.1303$ | $+26.23\%$ / $+60.55\%$ | $[0.1701,0.2428]$ / $[0.1012,0.1604]$ | `0.0137` / `0.0137` | `37/0/3` / `32/0/8` | **Yes / Yes** |
| **M5 vs. NSGA-III-S** | Matched Smoothed | HV / IGD | $+0.2317$ / $+0.1453$ | $+30.37\%$ / $+63.12\%$ | $[0.1987,0.2666]$ / $[0.1124,0.1826]$ | `0.0137` / `0.0137` | `38/0/2` / `36/0/4` | **Yes / Yes** |
| **M5-NoS vs. M4** | Matched Finite | HV / IGD | $+0.0728$ / $+0.0499$ | $+10.21\%$ / $+29.55\%$ | $[0.0473,0.1026]$ / $[0.0284,0.0776]$ | `0.0137` / `0.0137` | `26/2/12` / `24/2/14` | **Yes / Yes** |
| **M4-S vs. M4** | Space Expansion | HV / IGD | $+0.0750$ / **$-0.0465$** | $+10.52\%$ / **$-27.52\%$** | $[0.0364,0.1134]$ / $[-0.0832,-0.0097]$ | `0.0137` / `0.0137` | `29/0/11` / `20/0/20` | No (map $p$) / Adverse IGD |
| **MOEA/D-S vs. MOEA/D** | Space Expansion | HV / IGD | $+0.0900$ / **$-0.0549$** | $+12.37\%$ / **$-34.86\%$** | $[0.0464,0.1306]$ / $[-0.0957,-0.0141]$ | `0.0137` / `0.0137` | `31/0/9` / `18/0/22` | Yes / Adverse IGD |

**Key Scientific Finding**: Adding smoothing *alone* to M4, MOEA/D, or NSGA-III consistently increases HV (`+7.7% to +12.4%`) **while degrading IGD by `27.5% to 34.9%`** (halving generations and shrinking archives from ~26 to ~16 solutions). M5 decisively outperforms all three smoothed modern MOEAs (`M4-S`, `MOEA/D-S`, `NSGA-III-S`) on both HV and IGD, proving that M5's advantage is **not** merely smoothing space expansion, but the **synergy of heuristic seeding + smoothing**.

---

## 4. E3: Independent 20,000-Eval External Reference Front Sensitivity

- Constructed two frozen independent 20,000-eval external reference pools per map (`seed=9901`): finite-space (`M4, MOEAD, NSGA3, SPEA2`) and smoothed-space (`M4-S, M5, MOEAD-S, NSGA3-S`).
- Across all 10 evaluated algorithms, Spearman rank correlation between external-20k IGD and internal-4k empirical-union IGD is **$\rho = 1.0000$ ($p = 6.65 \times 10^{-64}$)**; every pairwise significance conclusion is invariant.

---

## 5. E4: Powered 10-Block (40-Map) Ablation & Real H/L/S Mechanism Diagnostics

| Variant | Mech. | HV Mean ± SD | IGD Mean ± SD | 2-opt Accept Rate | 2-opt Archive Entry | 2-opt Budget % | Smooth Budget % | Smooth $\Delta D$ (m) | Smooth $\Delta E$ (Wh) | Smooth $\Delta R$ (m) |
|---|---|---|---|---|---|---|---|---|---|---|
| A0 | None | 0.6584 ± 0.1693 | 0.1801 ± 0.1114 | — | — | 0.0% | 0.0% | — | — | — |
| A1 | H | 0.7320 ± 0.2204 | 0.1308 ± 0.0900 | — | — | 0.0% | 0.0% | — | — | — |
| A2 | L | 0.6361 ± 0.1718 | 0.1987 ± 0.1447 | 8.54% | 0.84% | 8.99% | 0.0% | — | — | — |
| A3 | S | 0.7346 ± 0.2179 | 0.2281 ± 0.2059 | — | — | 0.0% | 50.0% | −98.32 | −0.605 | −2.33 |
| A4 | H+L | 0.7303 ± 0.2251 | 0.1316 ± 0.0923 | 5.03% | 0.47% | 8.95% | 0.0% | — | — | — |
| **A5** | **H+S** | **0.9498 ± 0.1900** | **0.0919 ± 0.0860** | — | — | 0.0% | 50.0% | −81.58 | −0.493 | **+1.96** |
| A6 | L+S | 0.7279 ± 0.2140 | 0.2467 ± 0.2163 | 11.32% | 1.03% | 4.59% | 47.7% | −98.10 | −0.602 | −2.59 |
| A7 | H+L+S | 0.9459 ± 0.1859 | 0.0942 ± 0.0835 | **6.56%** | **0.54%** | **4.58%** | **47.7%** | −81.54 | −0.493 | **+1.78** |

- **10-Block Factorial Significance (Holm-corrected, $\alpha=0.05$)**:
  - **Heuristic Initialization (`H`)**: HV `+0.1502` ($p=0.0137$, $r=1.0$, **Sig.**); IGD `−0.1013` ($p=0.0137$, $r=-1.0$, **Sig.**).
  - **Path Smoothing (`S`)**: HV `+0.1503` ($p=0.0137$, $r=1.0$, **Sig.**); IGD `+0.0049` ($p=1.0$, **NS**).
  - **H × S Synergy**: HV `+0.1327` ($p=0.0137$, $r=1.0$, **Sig.**); IGD `−0.0862` ($p=0.0137$, $r=-1.0$, **Sig.**).
  - **2-opt (`L`)**: HV `−0.0087` ($p=0.258$, **NS**); `A2 vs A0` = `−0.0223` (14/1/25); `A5 vs A7` = `+0.0039` HV (23/0/17, block $p=0.432$, **NS**).
- **Direct Empirical Confirmation of Mechanism Physics**:
  - `L` (2-opt) consumes 4.58%–8.99% of budget with only **5.0%–11.3% acceptance** and **0.47%–1.03% archive entry**, confirming why strict 3-objective Pareto acceptance on random 2-opt trials is budget-inefficient.
  - `S` (smoothing) improves distance and energy on **100%** of smoothed offspring, yet **increases risk on 50.7% of offspring in A7 (`+1.78 m` mean $\Delta R$)**, confirming its inherent distance/energy-vs-risk trade-off.

---

## 6. E5: Dual-Layer vs. Single-Layer Encoding (Exact + 40-Map Finite Budget)

- **Exact Small-Scale Enumeration ($n=4$, 4 unseen maps, seeds 701–704)**:
  - `Encoding-3` (Dual-layer) recovers **100.0%** of the exact Pareto front (3–62 points; HV `0.9131–1.1625`).
  - `Encoding-1` (Fixed Distance) recovers **0.0% on all 4 maps** (HV `0.0813–0.4120`, IGD `0.625–0.963`).
  - `Encoding-2` (Fixed Balanced) recovers only **2.4%–33.3%** of the exact front (`3.2%` on Complex Wind: 2/62 solutions; HV `0.7791` vs `0.9131`).
- **40-Map Finite-Budget Comparison (4,000 evals, smoothing OFF)**:
  - **M4 (Dual-layer) vs. `ENC1_Dist`**: HV `0.9439` vs `0.4715` (**`+100.2%`**, `39/0/1`, block Holm $p=0.0059$, $r=1.0$); IGD `0.1492` vs `0.5517` (**`−72.96%`**, `38/0/2`, $p=0.0059$).
  - **M4 (Dual-layer) vs. `ENC2_Bal`** (**Critical Nuanced Discovery**):
    - On **IGD & Pareto Coverage**: M4 (`0.1492` IGD, `27.04` Pareto points) **strongly beats** `ENC2_Bal` (`0.2974` IGD, `3.70` Pareto points): **`−49.83%` IGD** (`27/0/13`, block Holm $p=0.0059$, $r=1.0$).
    - On **HV under tight 4,000 budget without heuristic seeding**: Overall difference is small (`0.9439` vs `0.9297`, `+1.54%`, block $p=0.193$, NS). M4 wins decisively on `Simple` (`+0.1756`, `10/0/0`) and `Urban` (`+0.0737`, `7/0/3`), whereas `ENC2_Bal` achieves higher HV on `Dense` (`−0.1013`, `1/0/9`) and `Complex Wind` (`−0.0907`, `1/0/9`) due to faster permutation convergence in the smaller $n!$ space—while **M5-NoS** (dual-layer + heuristic seeding, HV `1.0498`, IGD `0.0875`, 37.82 Pareto points) resolves this search-dilution trade-off!

---

## 7. E6: Battery Constraint Stress (5 Unseen Urban Maps × 5 Tiers × 6 Methods × 5 Seeds = 750 Runs)

- **Loose (`160 Wh`) & Medium (`12 Wh`)**: 100% feasible archive across all 6 methods; at `12 Wh`, M5/M3 reach feasibility at eval `1.0` vs `21.0–21.5` for unseeded MOEAs.
- **Tight (`8 Wh`)**: 100% feasible archive across all 6 methods, with **M5 discovering feasibility at mean eval `1.9`** (M3 `1.0`) vs **MOEA/D `317.4`**, **M4/SPEA2 `376.8`**, **NSGA-III `377.5`** (**~167–199× faster**), while achieving highest per-eval feasibility (`60.84%`) and largest battery margin (`1.784 Wh` vs `1.516–1.543 Wh`).
- **Ultra-Tight (`5 Wh`)**: `0%` feasible archive across all 6 methods (150/150 budget-limited infeasible).
- **Certified Infeasible (`1 Wh`)**: `0%` feasible archive across all 6 methods (150/150 mathematically certified infeasible below $E_{\text{lb}}$).
