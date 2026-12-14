# Formal SCI Paper Outline (`PAPER_OUTLINE.md`)

**Date**: 2026-12-13  
**Target Primary Venues**: *Applied Soft Computing* / *Engineering Applications of Artificial Intelligence* / *Swarm and Evolutionary Computation* (LaTeX English manuscript; outline only — no full manuscript text drafted in this phase).

---

## Candidate SCI Titles (Recommended First)

1. **(Recommended #1)** *Directed A\*-Assisted NSGA-II with Dual-Layer Encoding for Multi-Objective Multi-Target UAV Route and Path Planning in Wind-Affected Urban Environments*
   - **Why #1**: Avoids confusion with Dolgov's kinematic "Hybrid A*", explicitly distinguishes *multi-target route* (sequencing) + *path planning* (obstacle-avoiding legs), highlights the wind-affected urban setting and dual-layer encoding, and matches Q1 *ASOC*/*EAAI*/*SWEVO* naming conventions.
2. *A Two-Level A\*–NSGA-II Framework for Asymmetric Multi-Objective Multi-Target UAV Route Planning under Wind and Risk Fields*
3. *Joint Target Sequencing and Wind-Aware Path Selection for Multi-Objective UAV Route Planning via Directed A\* and NSGA-II*
4. *Multi-Objective Multi-Target UAV Route Planning with Directed Path Alternatives and Collision-Aware Smoothing: An A\*–NSGA-II Study*

---

## Section-by-Section Outline

### Front Matter
- **Title**, **Authors** (*TBD — not confirmed*), **Abstract** (200–250 words: problem gap, unified 3-obj asymmetric formulation, directed A* + dual-layer NSGA-II + smoothing/seeding mechanisms, key verified quantitative findings across 40 maps / 10 blocks + P0 baselines once run, honest mechanistic/surrogate scope), **Keywords** (6–8 terms: *Multi-objective optimization; Unmanned aerial vehicle; Multi-target route planning; NSGA-II; A\* search; Asymmetric wind-aware routing; Pareto front*).

### 1. Introduction
- **Core Scientific Question**: Why do existing single-O–D UAV path planners and straight-line drone TSP/VRP models fail when a UAV must visit multiple urban targets in a closed loop under spatially non-uniform wind, obstacles, and risk?
- **Contents**: (1) Urban low-altitude multi-target UAV missions (inspection, emergency response, parcel delivery); (2) Structural gap between single-O–D geometric path planning (Darlan et al., 2025; Primatesta et al., 2019) and Euclidean multi-target drone routing (Dorling et al., 2017; Cheng et al., 2020), anchored by Daşdemir et al. (2020, 2023, 2025) and Jiang et al. (2024); (3) Directional wind asymmetry ($E(i\to j) \neq E(j\to i)$) and inter-leg turning-energy coupling; (4) Concise bulleted list of 3–4 evidence-backed contributions (strictly Category A + completed P0/P1 items).
- **Code/Data/Refs**: `city.py`, `FINAL_ALGORITHM.md`; Refs R06–R12, R13–R16, R23, R30.
- **Figures**: Suggested **Fig. 1** (Problem overview & schematic of 4 urban environments + wind/risk fields).

### 2. Related Work
- **Organization (by scientific problem, NOT paper-by-paper listing)**:
  - **2.1 Multi-Objective UAV Path Planning vs. Multi-Target UAV Route Planning** (Daşdemir et al., 2020/2023/2025; Darlan et al., 2025; Zhou et al., 2024; Pehlivanoglu & Pehlivanoglu, 2021; Khoufi et al., 2019).
  - **2.2 Wind-Aware Energy and Urban Risk Modeling** (Zeng et al., 2019; Stolaroff et al., 2018; Kirschstein, 2020; Chan et al., 2023; Primatesta et al., 2019; Qi et al., 2025).
  - **2.3 Hybrid Graph-Search and Evolutionary Optimization with Path Alternatives** (Nazarahari et al., 2019; Ghambari et al., 2020; Daniel et al., 2010 [Theta*]; Nosrati & Arshadi Khamseh, 2020; Zhang et al., 2024; Yang et al., 2025; Jiang et al., 2024).
  - **2.4 Summary of Research Gaps** (compact comparative table contrasting 8–10 key papers vs. our work).
- **Missing Evidence**: None (all 39 references Crossref-verified).

### 3. Problem Formulation
- **Core Scientific Question**: How is the 2D urban multi-target closed-loop UAV routing problem mathematically formulated with verifiable continuous constraints?
- **Contents**:
  - **3.1 Workspace, Obstacles, Clearance, and Spatial Fields** ($32\times 32$ grid, $\Delta g = 10\text{ m}$, closed-square occupancy, $c_{\min} = 10\text{ m}$ conservative inflation, wind field $\mathbf{w}(x,y)$, risk field $r(x,y)$).
  - **3.2 Decision Variables and Tri-Objective Functions** (permutation $\pi$, leg choices $c$, distance $D(P)$ [m], wind- and turn-coupled energy proxy $E(P)$ [Wh] via $5\text{ m}$ composite midpoint quadrature, cumulative risk exposure $R(P)$ [m]).
  - **3.3 Hard Constraints & Soundness Propositions**:
    - *Proposition 1*: Exact continuous closed-square collision check (`City.line_safe`) guarantees raw clearance $\ge c_{\min}$.
    - *Proposition 2*: Convexity of bilinear wind interpolation guarantees conservative continuous airspeed upper bound (`airspeed_bound`).
  - **3.4 Modeling Assumptions and Scope Boundaries** (2D fixed altitude/ground speed, uncalibrated surrogate energy vs. Zeng et al. 2019, exposure risk $\neq$ accident probability).
- **Code/Data/Refs**: `city.py`, `evaluator.py`, `Table01_parameters.csv`; Refs R03, R12, R14–R16, R25, R38.

### 4. Methodology: Directed A*–NSGA-II Framework
- **Core Scientific Question**: How does the two-level architecture co-optimize asymmetric target sequences and obstacle-avoiding paths under a strict logical evaluation budget?
- **Contents**:
  - **4.1 Overall Architecture** (Fig. 2: Stage 1 directed multi-cost A* library + Stage 2 dual-layer NSGA-II + post-hoc 4-preference decision support).
  - **4.2 Stage 1: Directed Multi-Cost Candidate Path Library** (`astar.py`: 8-connected no-corner-cutting graph, conservative edge airspeed bound, 4 weight profiles, deduplication; *Proposition 3*: Admissibility of Euclidean distance lower bound).
  - **4.3 Stage 2: Dual-Layer Chromosome, Repair, and Inter-Leg Turn-Coupled Evaluation** (`nsga2.py`: $(\pi, c)$, OX crossover, uniform leg crossover, inversion & leg mutation, modulo repair, content-addressed leg/route caching with full logical budget accounting).
  - **4.4 Hybrid Mechanisms** (Heuristic initialization `H` [40% target], obstacle-aware greedy line-of-sight smoothing `S` [explicitly noting dual unsmoothed/smoothed evaluation and representation-space expansion], stochastic 2-opt proposal `L` [10% frequency, Pareto non-worsening acceptance]).
  - **4.5 Computational Complexity & Search Space Analysis** (*Proposition 4*: search space $n!\prod |L|$, precomputation $O(n^2|W||V|\log|V|)$ vs. optimization $O(B n \bar{m})$).
- **Code/Data/Refs**: `astar.py`, `nsga2.py`, `hybrid_nsga2.py`, `pareto.py`, `evaluator.py`; Refs R01, R02, R04, R05, R20, R28, R29.

### 5. Numerical Experiments and Statistical Analysis
- **5.1 Experimental Setup, Frozen Protocol, and Benchmark Positioning** (4 environments × 10 seeds = 40 maps; justify synthetic suite vs. Darlan et al. 2025; frozen parameters; logical evaluation budget = 4,000; independent verification audit of 43,329 solutions).
- **5.2 Baseline Algorithms & Performance Indicators** (M1–M5 + **P0 additions: MOEA/D, NSGA-III, SPEA2, M4+S**; HV [primary, strictly Pareto-compliant, Zitzler et al., 2003] and IGD [with **P0 independent high-budget reference front**]; map-level and 10-block Wilcoxon/Holm + 10,000-replicate hierarchical bootstrap).
- **5.3 Main Comparative Results and Pareto Front Analysis** (Table of HV/IGD across 4 environments, 3D/2D Pareto fronts, 4-preference trade-offs, representative routes, convergence curves, and transparent reporting of 5 adverse IGD maps & Urban IGD non-significance).
- **5.4 Mechanistic Ablation and Encoding Analysis** (8-way factorial ablation `A0–A7`, representation-matched controls `A4 vs A0` & `A7 vs A3`, honest diagnosis of `A5 > A7` and `L` inefficiency, plus **P1 10-block ablation & dual-layer vs. single-layer control**).
- **5.5 Scalability, Runtime Decomposition, and Stress-Test Robustness** (5–50 tasks, explicit precomputation $203.45\text{ s}$ vs. optimization $12.19\text{ s}$ breakdown; wind/density/risk/battery stress tests distinguishing 5 Wh budget failure from 0.01 Wh certified infeasibility; **P1 tight-battery test**; brief note on Phase 2 evaluator caching microbenchmark).
- **Missing Evidence**: P0 experiments (E1, E2, E3) and P1 experiments (E4, E5, E6) before final manuscript submission.

### 6. Discussion
- **Contents**: (1) System-level gains vs. representation-space expansion (smoothing + seeding synergy); (2) Why naive Pareto-strict 2-opt (`L`) fails in 3-objective spaces and how multi-objective local search should be redesigned; (3) Precomputation bottleneck ($O(n^2)$) at $n=50$ and mitigation strategies (lazy/on-demand A* caching); (4) Honest model limitations (2D surrogate, uncalibrated energy/risk, synthetic grids) and pathways to 3D/CFD wind (Veiga-Piñeiro et al., 2025).

### 7. Conclusions
- Concise synthesis of verified findings, practical decision-support implications, and 3 concrete future research directions (lazy A* scaling, analytical rotary-wing/3D wind coupling, dynamic online replanning).

### Back Matter
- **Data Availability** (`v5.0.1` GitHub Release + `restore_research_data.py`), **Code Availability**, **Supplementary Material** (brief pointer to interactive verification web tool & extended tables), **References** (Crossref-verified `references.bib`).
