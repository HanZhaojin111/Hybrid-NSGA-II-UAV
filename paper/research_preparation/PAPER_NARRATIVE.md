# Scientific Narrative & Argumentation Strategy (`PAPER_NARRATIVE.md`)

**Date**: 2026-12-13  
**Purpose**: Establish a cohesive, reviewer-proof scientific storyline that maximizes real research value without exaggerating novelty or hiding unfavorable results.

---

## 1. The Central Research Storyline (One-Paragraph Arc)

Low-altitude urban UAV missions such as infrastructure inspection and emergency delivery require visiting **multiple targets in a closed loop** while simultaneously balancing flight distance, wind-sensitive propulsion energy, and urban risk exposure. However, the literature is split between *single-origin-to-destination geometric path planners* (which ignore combinatorial target sequencing) and *Euclidean multi-target drone routing models* (which ignore urban obstacles, spatial risk, turning energy, and directional wind asymmetry). We formulate this coupled problem as an **asymmetric tri-objective multi-target UAV route and path planning problem** with provably sound continuous collision and airspeed constraints. To solve it under tight evaluation budgets, we integrate a **directed multi-cost A\* candidate path library** with a **dual-layer NSGA-II** equipped with multi-objective heuristic initialization and per-leg obstacle-aware smoothing, accounting for full inter-leg turning energy. Across 40 urban environments (10 generator-seed blocks) and 43,329 independently audited solutions, the hybrid framework achieves substantial, statistically robust improvements in Hypervolume and IGD over standard NSGA-II, weighted GA, and (after P0) modern 3-objective MOEAs. Crucially, our representation-matched ablations reveal *why* it works—and *what does not*: strong synergy arises between heuristic seeding and collision-aware smoothing, whereas naive single-trial Pareto-strict 2-opt local search is budget-inefficient in 3-objective spaces, and quadratic A\* precomputation dominates runtime at large task counts ($n=50$).

---

## 2. How to Frame Strengths vs. Weaknesses (Reviewer-Proof Posture)

| Topic | Weak / Risky Framing (AVOID) | Strong / SCI-Grade Framing (ADOPT) |
|---|---|---|
| **Algorithmic Identity** | "We propose a novel Hybrid A*–NSGA-II algorithm combining A* and NSGA-II." | "We formulate a two-level directed A*–NSGA-II architecture that decouples continuous urban obstacle/wind-asymmetric leg generation from dual-layer combinatorial tour-and-path co-optimization with full inter-leg turn coupling." |
| **A5 > A7 (2-opt L)** | Hide A5, or claim all three mechanisms (H, L, S) independently improve performance. | Highlight the **diagnostic mechanistic finding**: strict 3-objective Pareto-dominance acceptance on a single stochastic 2-opt trial has low acceptance probability under conflicting objectives, making H+S (A5) more budget-efficient than H+L+S (A7). This turns a potential weakness into a sharp scientific insight! |
| **Smoothing Space Expansion** | Claim M5 beats M4 purely due to better evolutionary search. | Explicitly distinguish **system-level superiority** (`M5 vs M4`) from **representation-matched search gain** (`M5 vs M4+S` / `A7 vs A3`, `A4 vs A0`), citing Theta* (Daniel et al., 2010) on post-smoothing geometry. |
| **Generator Seed Dependence** | Treat 40 maps or 400 runs as 400 independent i.i.d. samples. | Present **both** pre-registered 40-map inference and conservative 10-generator-block inference ($p=0.00390625$, $r=1.000$) as a hallmark of methodological rigor. |
| **Model Fidelity** | Claim realistic flight dynamics and accident probability minimization. | Explicitly position the 2D fixed-altitude cubic-drag and exposure-integral model as a **tractable, independently auditable surrogate benchmark** (contrasted against Zeng et al., 2019 and Primatesta et al., 2019), leaving 3D/CFD dynamics for future work. |
| **Precomputation Cost** | Report only M5 optimization time ($12.19\text{ s}$ at $n=50$). | Report precomputation ($203.45\text{ s}$) and optimization ($12.19\text{ s}$) transparently alongside the $O(n^2|W||V|\log|V|)$ complexity bound, identifying lazy on-demand A* caching as a concrete scaling remedy. |

---

## 3. Target Writing Style Reminders (for Subsequent LaTeX Drafting)
- Active, direct, concise scientific English; avoid filler transitions (*"Firstly, Secondly, Moreover, Furthermore, In conclusion"* in sequence) and AI-cliché adjectives (*"groundbreaking, seamless, paramount, delve into, tapestry"*).
- Reserve *"significant"* strictly for statistically tested results ($p < 0.05$ after Holm correction).
- Every quantitative claim must map 1-to-1 to `claim_evidence.csv` or the P0/P1 extension tables.
