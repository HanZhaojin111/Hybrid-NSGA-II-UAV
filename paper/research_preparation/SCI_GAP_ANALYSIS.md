# SCI Submission Gap Analysis (`SCI_GAP_ANALYSIS.md`)

**Date**: 2026-12-13  
**Perspective**: Simulated peer review for Q1/Q2 SCI journals (*Swarm and Evolutionary Computation*, *Applied Soft Computing*, *Expert Systems with Applications*, *Engineering Applications of Artificial Intelligence*, *Computers & Operations Research*, *Journal of Intelligent & Robotic Systems*).

---

## 1. Executive Summary of Readiness

The project's **engineering rigor, statistical honesty, constraint verification, and reproducibility** (40 maps, 2,657 formal records, 43,329 audited routes, generator-block-aware inference, GitHub Release `v5.0.1`) already **exceed** the median standard of many published applied-AI UAV papers.  
However, from a strict SCI peer-review standpoint, there are **2 Critical gaps** and **5 Major gaps** that must be addressed (either via targeted P0/P1 experiments or careful framing) before submitting to a top Q1 venue.

---

## 2. Detailed Gap Audit by Dimension

### 2.1 Baselines (CRITICAL)
- **Current state**: M1 (NN+Dijkstra), M2 (NN+A*), M3 (7-weight GA+A*), M4 (Standard NSGA-II+A*), M5 (Hybrid A*–NSGA-II).
- **Reviewer critique**: M1 and M2 are deterministic single-solution greedy baselines (producing 1 point, hence HV $\approx 0.002$–$0.188$), and M3 is a scalarized GA. Effectively, **M4 (vanilla 2002 NSGA-II) is the only true multi-objective evolutionary baseline**. In Q1 EC/AI journals (*SWEVO*, *ASOC*, *ESWA*, *EAAI*), comparing an enhanced NSGA-II solely against vanilla NSGA-II and a weighted GA is almost guaranteed to trigger a Major Revision or Reject demanding modern 3-objective MOEAs (e.g., **MOEA/D** [Zhang & Li, 2007], **NSGA-III** [Deb & Jain, 2014], **SPEA2** [Zitzler et al., 2001], or **SMS-EMOA** [Beume et al., 2007]).
- **Recommendation**: Add **MOEA/D**, **NSGA-III**, and **SPEA2** (or **SMS-EMOA**) operating on the *exact same* directed candidate library, dual-layer encoding, crossover/mutation operators, and 4000 logical evaluation budget (P0). Also consider adding **hybrid-equipped MOEA/D+H+S** or **NSGA-III+H+S** (or clearly testing M4+S vs M5) to separate *search engine* effects from *domain-mechanism* effects.

### 2.2 Representation-Space Confounding & Dual-Layer Proof (MAJOR)
- **Current state**: M5 enables `smooth()` (generating continuous line-of-sight shortcuts outside the 8-connected library), whereas M4 does not. Furthermore, both M4 and M5 use dual-layer encoding, so there is no isolated test of **dual-layer vs. single-layer permutation encoding**.
- **Reviewer critique**: "How much of M5's +41.76% HV gain over M4 comes from expanding the feasible geometric space via line-of-sight smoothing rather than better evolutionary search? And do you actually need the second chromosome layer?"
- **Current partial defense**: The ablation already includes representation-matched controls (`A4 vs A0` unsmoothed, `A7 vs A3` smoothed), which is excellent! However, those controls only ran on 12 maps (3 generator blocks).
- **Recommendation**: (a) Run **M4+S** (or expand matched controls) across all 40 maps / 10 blocks; (b) Add a **single-layer permutation baseline** (fixed shortest-distance or single-balanced-weight leg) to directly quantify the value of the dual-layer path-alternative chromosome (P1).

### 2.3 Underpowered Ablation & The A5 > A7 / L (2-opt) Issue (MAJOR)
- **Current state**: Ablation uses 12 maps from only **3 generator blocks** (seeds 201–203). Because the minimum two-sided Wilcoxon $p$ for $n=3$ is $0.25$, **no mechanism achieves block-level significance**. Worse, **A5 (H+S, HV 0.8664)** outperforms frozen **A7 (H+L+S, HV 0.8538)**, and **A2 (L alone, 0.5901)** underperforms **A0 (0.6125)**.
- **Reviewer critique**: "Why keep a 2-opt local search component (`L`) in your flagship algorithm when your own ablation shows it degrades performance and wastes evaluations?"
- **Recommendation**:
  - Do **not** hide `A5 > A7` or retroactively alter frozen Phase 3 results.
  - Explain the exact code-level cause (`nsga2.py:133-136`: single stochastic inversion with strict 3-objective Pareto dominance acceptance is budget-inefficient under 3 conflicting objectives).
  - Expand the ablation to **$n \ge 10$ independent generator-seed maps** (P1) so H, S, and H×S achieve rigorous block-level statistical power ($p < 0.05$). Optionally evaluate an improved variant (e.g., A5 without L, or non-dominated/scalarized local search) strictly on a **new independent validation set** if proposing a v2.1 algorithmic upgrade.

### 2.4 Empirical Reference Front for IGD (MAJOR)
- **Current state**: IGD uses the union of the 5 tested algorithms' final archives on each map as the empirical reference front $P^*$.
- **Reviewer critique**: Because M5 is the *only* algorithm with smoothing in the main 5-method suite, M5 dominates the smoothed region of the union front, which can create **self-referential bias** in IGD favoring M5 (though HV does not suffer from reference-front bias, only reference-point scaling).
- **Recommendation**: Construct an **independent high-budget reference front** (e.g., pooled multi-algorithm 20,000-evaluation runs including MOEA/D, NSGA-III, M4+S, M5) for IGD computation (P0/P1), while emphasizing **Hypervolume (HV)** as the primary strictly Pareto-compliant metric (Zitzler et al., 2003).

### 2.5 Mathematical Model Fidelity & Battery Constraint Slack (MAJOR)
- **Current state**: 2D fixed-altitude, fixed-ground-speed ($8\text{ m/s}$) cubic drag proxy ($P_0 + k v_{\text{air}}^3$), deterministic exposure risk (m), and $160\text{ Wh}$ battery (which is non-binding on the 40 main maps, giving 100% feasibility).
- **Reviewer critique**:
  1. Aerospace/transportation journals (*TRB*, *AESCTE*, *IEEE TITS*) will criticize omitting rotary-wing induced power variation with airspeed (Zeng et al., 2019), climb/descent, payload, and 3D terrain.
  2. Reviewers may ask why the battery constraint is never active in the 40 main instances.
- **Recommendation**: Frame the model transparently as a **2D fixed-altitude surrogate benchmark** for urban low-altitude cruise; add a concise **tight-battery sensitivity table** (e.g., $E_{\max} \in \{10, 15, 20, 160\}\text{ Wh}$ or larger map footprint) to demonstrate active constraint-handling capability; and target AI/EC/OR journals (*ASOC*, *ESWA*, *EAAI*, *SWEVO*, *COR*, *JINT*) rather than flight-dynamics aerospace journals.

### 2.6 Datasets & Public Benchmarks (MAJOR — Framing + Verification)
- **Current state**: 40 synthetic $32\times 32$ maps generated by `city.py` with 4 environment profiles.
- **Reviewer critique**: "Why did you not test on public UAV path planning benchmarks?"
- **Literature-backed answer**: Verified public multi-objective UAV benchmarks such as **Darlan et al. (2025, *SWEVO*)** are **single-O–D 3D waypoint problems** with no multi-target sequencing and no wind fields, whereas classic TSPLIB instances have no obstacles, wind, or risk fields. Therefore, directly running on them would either destroy the problem definition or require artificial adaptation.
- **Recommendation**: Explicitly explain this benchmark incompatibility in Section 5 using Darlan et al. (2025) and Daşdemir et al. (2025), **and** consider adding 1–2 **real-world urban GIS/OSM building footprints** (e.g., 2D footprint of an actual city block with real building polygons) as a case study (P1/P2) to dramatically boost practical credibility!

### 2.7 Theoretical & Complexity Analysis (MINOR–MAJOR)
- **Current state**: No formal complexity derivation or mathematical propositions in the docs.
- **What IS legitimately provable (without fabricating convergence theorems)**:
  1. **Proposition 1 (Admissibility of Multi-Cost A*)**: Since edge energy and risk are non-negative and `weights >= 0`, $h(a) = w_0 \Delta g \|a - g\|_2$ is strictly admissible, guaranteeing exact minimum-proxy-cost directed legs (`astar.py:35-36`).
  2. **Proposition 2 (Conservative Continuous Airspeed Bound)**: By convexity of bilinear interpolation over each unit grid cell, taking component-wise wind extrema over a segment's bounding grid rectangle yields a sound upper bound on $\sup_{t\in[0,1]} \|\mathbf{v}_g - \mathbf{w}(\mathbf{p}(t))\|_2$ (`evaluator.py:5-20`).
  3. **Proposition 3 (Combinatorial Search Space & Time Complexity)**: Exact search space size is $n! \prod_{k=0}^{n} |L(u_k, u_{k+1})|$ (up to $n! \cdot 4^{n+1}$ before smoothing); candidate library precomputation is $O(n^2 |W| |V| \log |V|)$ (explaining the $203.45\text{ s}$ bottleneck at $n=50$), while evolutionary evaluation is $O(B \cdot n \cdot \bar{m})$ with caching.
  4. **Proposition 4 (Exactness of Segment-vs-Closed-Square Safety)**: Slab intersection guarantees zero overlap with clearance-inflated closed cells, implying raw obstacle clearance $\ge c_{\min}$ (`city.py:24-42, 59-61`).

### 2.8 Naming & Presentation Risks (MINOR)
- **"Hybrid A*–NSGA-II" vs. Dolgov's Hybrid A***: Clarify early or rename to *A*-assisted NSGA-II* / *Two-Level Directed A*–NSGA-II* so robotics reviewers do not confuse it with kinematic Hybrid A*.
- **M3 Wall-Clock Fairness**: Explicitly disclose that M3's $94.38\text{ s}$ mean optimization time reflects 7 unshared `Evaluator` caches and repeated uncached `nearest()` calls, so runtime comparisons between M3 and M4/M5 must be interpreted carefully (logical evaluation budget is strictly equal at 4000).
