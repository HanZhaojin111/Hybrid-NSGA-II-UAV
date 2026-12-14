# Prioritized Additional Experiment Plan (`ADDITIONAL_EXPERIMENT_PLAN.md`)

**Date**: 2026-12-13  
**Policy**: This document is a **decision and pre-registration blueprint only**. No additional experiments have been executed in this phase, and **none of the proposed experiments modify the frozen v2.0.0 core (`backend/`) or Phase 3 formal archives (`results/phase3/`)**. All new experiments must be executed in an isolated directory (e.g., `results/phase6_sci_extensions/`) under pre-registered protocols.

---

## Priority Overview

| Priority | Exp ID | Experiment Name | Core Scientific Question Answered | Est. Runs | Est. Compute (16 workers) | Affects Frozen Phase 3? |
|---|---|---|---|---|---|---|
| **P0 (Must-Do)** | **E1** | Modern 3-Objective MOEA Baselines (MOEA/D, NSGA-III, SPEA2) | Does M5 outperform modern decomposition-, reference-point-, and archive-based MOEAs under identical library & budget? | 1,200 (3 alg × 40 maps × 10 seeds) | ~15–25 min | No (additive comparison) |
| **P0 (Must-Do)** | **E2** | Representation-Matched M4+S on All 40 Maps | How much of M5's gain over M4 holds when M4 is given the exact same line-of-sight smoothing representation space? | 400 (1 alg × 40 maps × 10 seeds) | ~5–8 min | No (additive comparison) |
| **P0 (Must-Do)** | **E3** | Independent High-Budget Reference Front for IGD | Does M5's IGD advantage persist without self-referential empirical-union bias? | 160 (4 alg × 40 maps × 1 high-budget run @ 20k evals) | ~10–15 min | No (re-evaluates saved archives against external $P^*$) |
| **P1 (Strongly Recommended)** | **E4** | Powered 10-Block Ablation (H, L, S on All 40 Maps or 10 Independent Urban/Complex Maps) | Do H, S, and H×S achieve block-level statistical significance ($p < 0.05$) with $n=10$ blocks, and does A5 > A7 generalize? | 600–2,400 (6 new variants × 10–40 maps × 10 seeds) | ~10–35 min | No (reuses frozen M4=A0, M5=A7 on 40 maps) |
| **P1 (Strongly Recommended)** | **E5** | Dual-Layer vs. Single-Layer Permutation Encoding Control | Does optimizing the 2nd chromosome layer (directed multi-cost leg selection) genuinely outperform fixed single-path legs? | 800 (2 controls × 40 maps × 10 seeds) | ~8–12 min | No |
| **P1 (Strongly Recommended)** | **E6** | Active-Battery Constraint Stress Suite | How do M5 and modern MOEAs handle binding battery constraints ($E_{\max} \in \{10, 15, 20\}\text{ Wh}$)? | 450 (5 alg × 3 levels × 3 maps × 10 seeds) | ~5 min | No |
| **P2 (Optional Extension)** | **E7** | Real-World 2D Urban GIS / OSM Building-Footprint Case Study | Does the method transfer cleanly from synthetic $32\times 32$ grids to real city-block building geometry? | 100 (5 alg × 2 city maps × 10 seeds) | ~5–10 min | No |
| **P2 (Optional Extension)** | **E8** | Analytical Rotary-Wing Energy Sensitivity Check (Zeng et al., 2019) | Are algorithm rankings robust if the cubic-drag proxy is replaced by a 3-term induced+profile+parasitic power curve? | 200 (4 alg × 5 maps × 10 seeds) | ~5 min | No |

---

## Detailed Specifications

### P0 — Must-Do Experiments (Required for Q1 Submission)

#### E1: Modern 3-Objective MOEA Baselines (MOEA/D, NSGA-III, SPEA2)
1. **Scientific Question**: Is M5 competitive against state-of-the-art 3-objective MOEAs (not just 2002 NSGA-II and weighted GA) on the exact same asymmetric multi-target routing problem?
2. **Literature Basis**: Zhang & Li (2007, *IEEE TEVC*), Deb & Jain (2014, *IEEE TEVC*), Zitzler et al. (2001), Darlan et al. (2025, *SWEVO*).
3. **Comparators**: **MOEA/D** (Tchebycheff decomposition, 66 simplex weight vectors, neighborhood $T=10$), **NSGA-III** (Das–Dennis 3-obj reference points $H=10 \Rightarrow 66$ points), **SPEA2** (strength fitness + $k$-NN density, archive 64). All share the *exact same* directed A* library, dual-layer $(\pi, c)$ chromosome, OX crossover ($p_c=0.9$), inversion/leg mutation ($p_m=0.4$), modulo repair, and `Evaluator` budget counter. *(Optional companion: MOEA/D+H+S to test whether our domain mechanisms also boost decomposition-based search.)*
4. **Dataset & Seeds**: Existing 40 formal maps (seeds 201–210) × 10 formal optimizer seeds (1000–1009).
5. **Budget & Metrics**: 4,000 logical evaluations; HV (same map scale & ref `[1.1,1.1,1.1]`) and IGD (against E3 independent reference front).
6. **Statistics**: Same 10-block Wilcoxon + Holm + 10,000-replicate hierarchical bootstrap CI.
7. **Possible Adverse Outcome**: MOEA/D or NSGA-III could match or beat M4, or MOEA/D+H+S could rival M5. Both outcomes are scientifically valuable and must be reported honestly (success is *not* defined as M5 winning 100%).

#### E2: Representation-Matched Control (`M4+S`) on All 40 Maps
1. **Scientific Question**: On all 40 maps / 10 blocks, how much of M5's advantage over M4 persists when both operate in the **same smoothed path representation space**?
2. **Literature Basis**: Daniel et al. (2010, *JAIR*) on post-smoothing space expansion; `FINAL_ALGORITHM.md:15`.
3. **Comparator**: `M4+S` (= ablation variant `A3`: standard NSGA-II + per-leg smoothing, no H, no L).
4. **Dataset, Budget, Seeds**: All 40 formal maps × 10 seeds, 4,000 logical evaluations.
5. **Expected Conclusion**: Decisively separates *representation expansion* (`M4+S vs M4`) from *search-mechanism gain* (`M5 vs M4+S`) with full 10-block statistical power.

#### E3: Independent High-Budget Reference Front ($P^*_{\text{ext}}$)
1. **Scientific Question**: Eliminating circularity in IGD—do M5's IGD improvements hold against a high-budget external reference front?
2. **Literature Basis**: Zitzler et al. (2003, *IEEE TEVC*).
3. **Protocol**: On each of the 40 maps, run 4 diverse solvers (M4, M4+S, M5, MOEA/D+H+S) at **20,000 logical evaluations** (separate seed `9999`), take the non-dominated union as $P^*_{\text{ext}}$, and recompute IGD for all saved 4,000-eval archives (frozen M1–M5 + new E1/E2).
4. **Impact on Frozen Data**: Zero modification to raw Phase 3 solution archives; only adds an external IGD column in `phase6_sci_extensions/`.

---

### P1 — Strongly Recommended Experiments (High ROI for Q1 *ASOC* / *ESWA* / *SWEVO*)

#### E4: Powered 10-Block Ablation
- Extend the 8-way ablation (`A1, A2, A3, A4, A5, A6`; reusing frozen `A0=M4` and `A7=M5`) across all 10 generator seeds (e.g., all 10 `Complex Wind` and `Dense` maps, or all 40 maps). With $n=10$ blocks, two-sided Wilcoxon can reach $p = 0.00195$, resolving the current $n=3$ statistical power floor ($p_{\min}=0.25$) and confirming definitively whether `A5 (H+S)` reliably outperforms `A7 (H+L+S)`.

#### E5: Dual-Layer vs. Single-Layer Permutation Encoding Control
- Compare M4 and M5 against single-layer permutation-only controls: `M5-SingleDist` (fixed shortest-distance A* leg per pair) and `M5-SingleBal` (fixed balanced-weight `[0.34, 0.33, 0.33]` A* leg per pair), same 4,000 budget, 40 maps × 10 seeds. Directly proves whether the 2nd chromosome layer (`choices`) is essential for Pareto coverage in wind-asymmetric risk maps.

#### E6: Tight-Battery Constraint Stress Suite
- Test M3, M4, M5, MOEA/D, NSGA-III under binding battery capacities ($E_{\max} \in \{10, 15, 20\}\text{ Wh}$) on independent maps (seeds 501–505) to demonstrate active constraint-domination performance (feasibility rate + feasible HV) where the default $160\text{ Wh}$ budget is slack.

---

### P2 — Optional Extensions (Not Mandatory for Initial Submission)
- **E7 (Real-World 2D OSM City-Block Case Study)**: Rasterize 2 real urban districts (e.g., $320\text{ m}\times 320\text{ m}$ or $640\text{ m}\times 640\text{ m}$ at $10\text{ m}$ resolution) with real building footprints to demonstrate transferability beyond synthetic maps.
- **E8 (Zeng et al. 2019 Rotary-Wing Power Sensitivity)**: Evaluate sensitivity of relative algorithm rankings when substituting a 3-term rotary-wing power model (blade profile + induced + parasitic) on 5 maps.

### What Is NOT Worth Adding
- **Do NOT add 10+ trendy bio-inspired metaheuristics** (whale, grey wolf, black-winged kite, etc.) — top journals (*SWEVO*, *ASOC*, *COR*) prefer 3–4 canonical, well-understood MOEAs (MOEA/D, NSGA-III, SPEA2/SMS-EMOA) over metaphor-heavy optimizers.
- **Do NOT force incompatibility with Darlan et al. (2025) 3D single-O–D benchmark** — it is a different problem class (no target permutation, no wind).
- **Do NOT re-tune frozen parameters on the 40 test maps** — any new algorithmic variant (e.g., replacing L) must be validated on a fresh independent seed set (e.g., seeds 601–610).
