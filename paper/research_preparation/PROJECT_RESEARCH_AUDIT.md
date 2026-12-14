# Project Research Audit (`PROJECT_RESEARCH_AUDIT.md`)

**Audit Date**: 2026-12-13  
**Workspace**: `<workspace>`  
**Frozen Research Core**: `2.0.0` (`M3 nn-seeded-v2`), SHA-256 manifest in `configs/phase3_frozen.json`  
**GitHub Release Verified in Local Metadata**: `https://github.com/HanZhaojin111/Hybrid-NSGA-II-UAV/releases/tag/v5.0.1` (`0d17001ee82cbaf0d1d9eba495a726244b26808e`; latest `main` recorded in `results/github_release/publication_state.json`: `a5a194f54dc628a33fa2ef60a4ab3167326072f0`; local root is not a `.git` repository, git working copy is `publication/Hybrid-NSGA-II-UAV`).  
**Scope of Audit**: Read-only verification of documentation, frozen configuration, core algorithm source code, independent verification logic, and formal Phase 3 statistical/audit outputs. No frozen code, parameters, or results were modified.

---

## 1. Problem Definition & Operations Research Classification

### 1.1 Exact Problem Statement (Verified from Source)
From `backend/environment/city.py`, `backend/objectives/evaluator.py`, and `backend/algorithms/nsga2.py`, the problem is a **single-UAV, multi-target, closed-loop, tri-objective mission routing and obstacle-constrained path planning problem** in a 2D fixed-altitude, fixed-ground-speed environment:

- **Workspace**: $32 \times 32$ square grid with resolution $\Delta g = 10\text{ m}$ ($320\text{ m} \times 320\text{ m}$ physical footprint). Occupied cells (rectangular/polygonal buildings plus a circular no-fly zone) are modeled as closed unit squares in grid coordinates (`City.line_safe`, `city.py:24-42`).
- **Safety Inflation**: A conservative clearance buffer $c_{\min} = 10\text{ m}$ is enforced by marking grid cells with Euclidean center-to-obstacle distance $d < 10 + 10/\sqrt{2}\text{ m} \approx 17.071\text{ m}$ as blocked (`city.py:59-61`), plus the outer 1-cell border (`city.py:62`).
- **Nodes**: One depot $v_0$ and $n$ target waypoints $V_T = \{v_1, \dots, v_n\}$ sampled without replacement from the largest 4-connected free component (`city.py:63-66`).
- **Decision Variables (Joint Two-Level Decision)**:
  1. **Visit permutation** $\pi = (\pi_1, \dots, \pi_n) \in S_n$ defining the closed tour $(v_0, v_{\pi_1}, \dots, v_{\pi_n}, v_0)$. Passing through another target's coordinates en route does not count as servicing it; sequential order is checked monotonically (`evaluator.py:45-51`).
  2. **Directed leg path selection** $c = (c_0, \dots, c_n)$ where $c_k \in \{0, \dots, |L(u_k, u_{k+1})|-1\}$ selects a precomputed directed candidate path between consecutive nodes $(u_k, u_{k+1})$, optionally followed by per-leg obstacle-aware line-of-sight shortcutting (`evaluator.py:55-61`).
- **Objectives**: Simultaneously minimize $\mathbf{F}(P) = [D(P), E(P), R(P)]^\top$: cumulative flight distance $D(P)$ (m), cumulative energy proxy $E(P)$ (Wh), and cumulative integrated risk proxy $R(P)$ (m).
- **Hard Constraints**: (i) valid permutation of all $n$ targets, (ii) closed loop starting and ending at $v_0$, (iii) continuous segment-vs-closed-square collision freedom against the clearance-inflated grid (`City.line_safe`), (iv) sequential target visitation, (v) battery capacity $E(P) \le E_{\max} = 160\text{ Wh}$, and (vi) continuous airspeed upper bound $\max_{s \in P} \|\mathbf{v}_g(s) - \mathbf{w}(s)\|_2 \le v_{\text{air,max}} = 16\text{ m/s}$.

### 1.2 Operations Research Problem Classification
The problem is **not** a standard single-start-to-single-goal UAV path planning problem, nor a pure Euclidean TSP. Its closest formal classifications in the OR/AI literature are:
1. **Asymmetric Multi-Objective Traveling Salesman Problem with Path Alternatives (AMO-TSP-PA)** — because directional wind creates asymmetric leg costs ($c(i,j) \neq c(j,i)$) and multiple non-dominated candidate paths exist between each ordered pair $(i,j)$, coupled with **sequence-dependent transition (turning) costs** at every intermediate target node (`nsga2.py:64`).
2. **Obstacle-Constrained Multi-Objective Multi-Target UAV Route Planning (MO-MT-URP)** — unifying high-level combinatorial target sequencing with low-level continuous-obstacle-aware trajectory selection/smoothing.

*Rigorous boundary*: Because per-leg smoothing (`smooth`) can generate geometric segments outside the finite precomputed graph library, M5 operates over a slightly larger path representation space than the finite AMO-TSP-PA graph used by M4. No unverified formal NP-hardness equivalence is claimed beyond noting that the single-objective distance special case reduces to the Metric/Asymmetric TSP (NP-hard).

---

## 2. Mathematical Model Audit (Code-Verified Formulas & Units)

All formulas below are extracted verbatim from `backend/environment/city.py` and `backend/objectives/evaluator.py`:

| Component | Exact Code Formula | Parameters & Units | Source | Audit Finding |
|---|---|---|---|---|
| **Distance** $D(P)$ | $D(P) = \sum_{e=1}^{M} L_e$, where $L_e = \Delta g \|\mathbf{p}_e - \mathbf{p}_{e-1}\|_2$ | $\Delta g = 10\text{ m}$, unit: $\text{m}$ | `evaluator.py:26,38` | Exact, dimensionally consistent. |
| **Midpoint Quadrature** | Each segment $e$ is subdivided into $m_e = \max(1, \lceil L_e / \Delta s \rceil)$ sub-segments; midpoints $q_{e,r}$ evaluated via bilinear `map_coordinates(..., order=1, mode='nearest')`. | $\Delta s = 5\text{ m}$ | `evaluator.py:28-33` | Exact for constant/linear fields; Phase 2 audit found $\approx 4.14 \times 10^{-6}$ relative error vs $0.1\text{ m}$ reference on test field, but no universal error theorem across all maps (`MATHEMATICAL_MODEL.md:17`). |
| **Wind Field** $\mathbf{w}(x,y)$ | $w_x = s_w(1 + 0.4\sin(y/6))$, $w_y = 0.6 s_w \cos(x/7)$ | $s_w = 3.5\text{ m/s}$ (Complex Wind), $2.0\text{ m/s}$ (others) | `city.py:70-71` | Smooth deterministic trigonometric proxy; spatially varying, time-invariant. Note: $w_x > 0$ everywhere (prevailing east wind), creating strong directional asymmetry. |
| **Energy Proxy** $E(P)$ | $E(P) = \frac{1}{3600}\left[\sum_{e,r} \left(P_0 + k \|\mathbf{v}_{g,e} - \mathbf{w}(q_{e,r})\|_2^3\right)\frac{L_e / m_e}{v_g} + \lambda_\theta \sum_{e=1}^{M-1} \arccos\left(\text{clip}(\hat{\mathbf{u}}_{e-1}\cdot\hat{\mathbf{u}}_e, -1, 1)\right)\right]$ | $P_0 = 120\text{ W}$, $k = 0.08\text{ W/(m/s)}^3$, $v_g = 8\text{ m/s}$, $\lambda_\theta = 4\text{ J/rad}$, $E_{\max} = 160\text{ Wh}$ | `city.py:16-21`, `evaluator.py:34-36,38` | Dimensionally consistent ($\text{W}\cdot\text{s} + \text{J} \to \text{J} / 3600 = \text{Wh}$). **Scientific critique**: Simplified cubic aerodynamic drag + constant hover power proxy. Unlike Zeng et al. (2019), it omits induced power decrease with forward speed (blade profile + induced + parasitic three-term rotary-wing power curve), climb/descent, payload, acceleration, and hover service time. Must be explicitly framed as a tractable surrogate energy model in the paper. |
| **Risk Field & Integral** $R(P)$ | $r(x,y) = 0.4 e^{-d(x,y)/35} + 0.3 G_w(x,y) + 0.3 G_g(x,y)$ where $G_w, G_g$ are 2D Gaussian hotspots; $R(P) = \sum_{e,r} r(q_{e,r}) (L_e / m_e)$ | $r(x,y)$ dimensionless; $R(P)$ unit: $\text{m}$ (risk-weighted path length) | `city.py:67-69`, `evaluator.py:37` | Dimensionally consistent as cumulative risk exposure (m). **Scientific critique**: Not a calibrated casualty/failure probability (cannot be called "accident probability"). Because $r \ge 0$, $R(P)$ is positively correlated with $D(P)$ unless high-risk zones induce detours. |
| **Continuous Airspeed Bound** | On each segment $[\mathbf{a}, \mathbf{b}]$, takes component-wise $\min/\max$ of $\mathbf{w}$ over the bounding grid rectangle and computes $\max \|\mathbf{v}_g - \mathbf{w}\|_2$ via interval corners. | $v_{\text{air,max}} = 16\text{ m/s}$ | `evaluator.py:5-20` | Mathematically sound conservative upper bound by convexity of bilinear interpolation. May reject marginally feasible paths, never admits infeasible ones. |
| **Continuous Collision Check** | Exact ray-box (slab) intersection of segment $[\mathbf{a}, \mathbf{b}]$ against every blocked closed square $[x-0.5, x+0.5] \times [y-0.5, y+0.5]$ in the segment's bounding box. | Tolerance $10^{-12}$ | `city.py:24-42` | Exact continuous check against inflated closed squares; independent audit verified minimum raw obstacle clearance $10.6708\text{ m} > 10\text{ m}$ across all 43,329 solutions. |
| **Connection Turns** | `Evaluator.evaluate` sums pre-cached leg objectives (each including internal turns) and adds $\frac{\lambda_\theta}{3600}\sum_{k=0}^{n-1} \arccos(\text{clip}(\hat{\mathbf{u}}_{\text{end},k}\cdot\hat{\mathbf{u}}_{\text{start},k+1}, -1, 1))$. | $\lambda_\theta = 4\text{ J/rad}$ | `nsga2.py:63-64` | Accurately accounts for inter-leg heading changes at target nodes. |

### 2.1 Critical Model & Generator Findings for SCI Review
1. **Generator Seed Block Dependence**: In `city.py:46-57`, `Simple` (5 obs), `Urban` (14 obs), `Dense` (25 obs), and `Complex Wind` (18 obs) share the exact same RNG sequence for the first 5 buildings when called with the same seed (201–210). Phase 3 already detected and handled this via 10-block inference (`PHASE3_PREREGISTRATION.md`, `statistics_phase3.py:42-63`), which is a major methodological strength in statistical honesty.
2. **Unused Variable in `astar.py`**: Line 21 computes `wind=(city.wind[y,x]+city.wind[b[1],b[0]])/2` but does not use it because line 22 uses `air=airspeed_bound(city,[a,b])`. This is harmless (no runtime bug) and consistent with `FINAL_ALGORITHM.md:11`, but should be accurately described in the paper as a conservative upper-bound energy proxy on graph edges.
3. **Battery Constraint Slack**: With default $E_{\max} = 160\text{ Wh}$ on a $320\text{ m} \times 320\text{ m}$ grid, the battery constraint is rarely active in the 40 main maps (feasibility rate $\approx 100\%$); it only becomes binding in the robustness stress tests ($10\text{ Wh}, 5\text{ Wh}, 0.01\text{ Wh}$). Reviewers will notice this and ask about tight-battery regimes.

---

## 3. Core Algorithm Audit (Source-Verified Mechanisms)

All five algorithms are verified in `backend/algorithms/`:

- **M1 (`dijkstra.py` + `astar.py:search(..., dijkstra=True)`)**: Euclidean nearest-neighbor target order + 8-connected no-corner-cutting Dijkstra shortest distance path per leg. Deterministic, 1 solution per map.
- **M2 (`astar.py:search(..., dijkstra=False)`)**: Same nearest-neighbor order + admissible Euclidean-heuristic A*. Deterministic, 1 solution per map.
- **M3 (`weighted_ga.py` -> `nsga2.py:optimize(weighted=True, weighted_seeded=True)`)**: 7 independent scalarized GAs over fixed weight vectors `WEIGHT_SET` (`nsga2.py:9`), splitting the 4000 logical budget as $572 \times 3 + 571 \times 4 = 4000$, sub-population $\min(64, \text{alloc}//6) = 64$, `crossover_probability=0.7`, `mutation_probability=0.4`, 20% nearest-neighbor seeding (`nn-seeded-v2`). **Audit note**: M3's high wall-clock time ($94.38\text{ s}$ mean vs M4 $6.60\text{ s}$ and M5 $13.60\text{ s}$) is partly an implementation artifact: each of the 7 sub-runs creates a fresh `Evaluator` (losing cross-weight leg caching) and recomputes `nearest()` via uncached `objectives()` calls.
- **M4 (`nsga2.py:optimize(heuristic=False, local=False, smoothing=False)`)**: Standard NSGA-II on the directed multi-cost candidate path library (`WEIGHTS = [(1,0,0), (0.15,0.85,0), (0.15,0,0.85), (0.34,0.33,0.33)]`, deduplicated up to 4 paths per ordered pair $(i,j)$). Uses dual-layer chromosome $(\pi, c)$, OX crossover (`p=0.9`), uniform crossover on $c$, inversion mutation on $\pi$ (`p=0.4`), single-leg random replacement on $c$ (`p=0.4`), modulo repair (`repair`), constraint-domination sorting (`pareto.py:8-9`), crowding distance, $(\mu+\lambda)$ elitist survival, and external non-dominated archive.
- **M5 (`hybrid_nsga2.py` -> `nsga2.py:optimize(heuristic=True, local=True, smoothing=True)`)**: Adds three mechanisms to M4 under the exact same 4000 logical evaluation budget:
  1. **Multi-objective Heuristic Initialization (H, 40% target)**: Generates 3 greedy nearest-neighbor orders (one each for minimum distance, energy, and risk across candidate legs), fills $\lfloor 0.4 \times 64 \rfloor = 25$ initial orders (3 exact + 22 single-inversion perturbations) and 39 random orders (`nsga2.py:102-107`).
  2. **Obstacle-Aware Greedy Line-of-Sight Smoothing (S)**: For every generated individual (initial and offspring), evaluates *both* the unsmoothed chromosome and its per-leg smoothed variant (`evaluator.py:55-61`), appending both to the candidate pool (`nsga2.py:108-109, 131-132`). **Crucial audit finding**: Because every offspring triggers 2 logical evaluations, M5 runs roughly half as many generations as M4 under the 4000 budget, while extending the geometric representation space beyond the 8-connected grid library. Moreover, `smooth()` only checks `city.line_safe` (collision), not wind or risk, so smoothing alone can cut across high-risk or headwind areas.
  3. **Stochastic 2-opt Proposal (L, 10% frequency)**: With probability 0.10 per offspring, applies a single random inversion `mutate(order, rng)` and evaluates it; adds to `children` only if `trial['violation'] <= child['violation']` and `trial['f'] <= child['f']` in *all three* objectives (`nsga2.py:133-136`). **Crucial audit finding**: Because simultaneous improvement across 3 conflicting objectives from a single random 2-opt move is rare, this mechanism has low acceptance efficiency and consumes budget — directly explaining why A2 underperforms A0 and A7 slightly trails A5 in the formal ablation!

---

## 4. Formal Experiment & Statistical Verification Audit

All numbers reported in `docs/PHASE3_FINAL_RESULTS.md` and `claim_evidence.csv` were independently verified against `results/phase3/statistics/*.json`, `results/phase3/audit/final_audit.json`, `results/phase3/tables/*.csv`, and `results/phase2/benchmarks/performance.json`:

1. **Main Experiment (40 maps, 1280 runs)**:
   - Grand means (40 maps): M5 achieves HV $= 1.1081 \pm 0.1462$ vs M4 $0.7816 \pm 0.1942$ (+41.76% ratio-of-means, $+0.3264$ absolute) and M3 $0.7230 \pm 0.2187$ (+53.26%). On IGD: M5 $= 0.0673 \pm 0.0709$ vs M4 $0.1619 \pm 0.1315$ ($-58.43\%$) and M3 $0.1961 \pm 0.1324$ ($-65.68\%$).
   - **Statistical robustness**: Both map-level ($n=40$, Holm $p = 3.64 \times 10^{-12}$ for HV, $1.30 \times 10^{-7}$ for IGD) and conservative generator-seed-block level ($n=10$, Holm $p = 0.00390625$, rank-biserial $r = 1.000$, 95% block bootstrap CI excluding 0) confirm M5's overall system-level advantage over M4 and M3.
   - **Adverse/non-significant cases verified**: M5 loses to M4 on IGD in 5/40 maps (Simple: 2, Urban: 2, Dense: 1, Complex Wind: 0). In per-environment exploratory tests, Urban IGD improvement ($+0.0314$) is **not** statistically significant (Holm $p = 0.2324$, 95% CI $[-0.0138, 0.0794]$).
2. **Formal 8-Way Ablation (12 maps = 3 generator blocks, 960 records)**:
   - A5 (H+S, HV $= 0.8664$, IGD $= 0.1087$) numerically outperforms frozen A7 (H+L+S, HV $= 0.8538$, IGD $= 0.1180$).
   - Map-level factorial analysis finds significant positive `heuristic:smoothing` synergy on HV ($+0.1219$, map Holm $p = 0.0479$), and matched controls `A7 vs A3` ($p = 0.0195$) and `A7 vs A4` ($p = 0.0342$) on HV; **however**, at the conservative 3-block level, **no single mechanism or interaction reaches $p < 0.05$** (all block Holm $p = 1.0000$, because $n=3$ blocks has minimum possible two-sided Wilcoxon $p = 0.25$, which exceeds $0.05$ even before Holm correction!).
   - **Critical statistical insight**: With only $n=3$ generator blocks, it is *mathematically impossible* for a two-sided Wilcoxon signed-rank test to achieve $p < 0.05$ (minimum $p = 2/2^3 = 0.25$). Thus, the ablation is underpowered at the block level by design, not necessarily because H and S lack true effects.
3. **Scalability (5–50 tasks, 375 runs, budget = 1000)**:
   - 100% feasibility across all 375 runs. At $n=50$, M5 precomputation averages $203.45\text{ s}$ vs optimization $12.19\text{ s}$ (end-to-end $215.65\text{ s}$). Precomputation scales quadratically $O(n^2 \cdot |W| \cdot |V|\log|V|)$ and dominates end-to-end runtime for $n \ge 20$.
4. **Robustness & Audit**:
   - 6/2417 jobs produced empty feasible archives, all in $5\text{ Wh}$ (budget-limited) and $0.01\text{ Wh}$ (certified infeasible) battery stress tests.
   - Independent audit verified all 43,329 unique saved solutions with 0 failures, max objective discrepancy $4.184 \times 10^{-11}$, and min raw clearance $10.6708\text{ m}$.
   - Phase 2 evaluator microbenchmark ($30.98\times$ speedup, $13.574\text{ s} \to 0.438\text{ s}$, peak traced memory $72.6\text{ KB} \to 986.3\text{ KB}$) applies strictly to the fixed 200-request evaluator test.

---

## 5. Evidence-Supported vs. Unsupported Claims

- **Supported**: (1) System-level superiority of Hybrid A*–NSGA-II (M5) over M4 and M3 in HV and IGD across 40 maps / 10 generator blocks under the frozen 2D proxy model and 4000-evaluation budget; (2) Asymmetric wind-aware directed candidate library and joint sequence/path optimization with full inter-leg turn accounting; (3) Zero-violation verified feasibility across 43,329 archived solutions; (4) Complete reproducibility and auditability.
- **Not Supported**: (1) Theoretical originality of A*, NSGA-II, OX, 2-opt, or dual-layer encoding; (2) Independent statistical significance of each individual hybrid mechanism (especially L / 2-opt); (3) Real-flight aerodynamic/battery accuracy or probabilistic accident risk; (4) Continuous-space global Pareto optimality; (5) Superiority over modern state-of-the-art MOEAs (MOEA/D, SPEA2, NSGA-III, SMS-EMOA) or published domain-specific UAV planners (not yet tested).
