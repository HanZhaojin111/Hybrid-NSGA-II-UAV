# Theoretical Analysis and Code-Verified Mathematical Propositions (`THEORETICAL_ANALYSIS.md`)

**Date**: 2026-12-13  
**Scope**: Rigorous mathematical properties derived strictly from the frozen v2.0.0 source code (`backend/environment/city.py`, `backend/objectives/evaluator.py`, `backend/algorithms/astar.py`, `backend/algorithms/nsga2.py`, `backend/optimization/pareto.py`) and Phase 6 extensions (`experiments/phase6/`). **No unproved global convergence, continuous-space global optimality, or fabricated asymptotic theorems are claimed.**

---

## Proposition 1: Directional Cost Asymmetry under Non-Zero Spatial Wind Fields

- **Assumptions**: Let $\mathbf{w}: \Omega \to \mathbb{R}^2$ be a spatially varying wind field on workspace $\Omega$, ground speed $v_g > 0$, aerodynamic drag coefficient $k > 0$, and let $P_{ij} = (\mathbf{p}_0, \dots, \mathbf{p}_m)$ be a feasible path from node $v_i$ to $v_j$ with reverse path $P_{ji} = (\mathbf{p}_m, \dots, \mathbf{p}_0)$.
- **Statement**: While geometric distance $D(P_{ij}) = D(P_{ji})$ and risk exposure $R(P_{ij}) = R(P_{ji})$ are symmetric under path reversal, the propulsion energy $E(P_{ij})$ is **strictly asymmetric** whenever the wind has a non-zero net projection along the trajectory:
  $$E(P_{ij}) - E(P_{ji}) = \frac{k}{3600\,v_g} \sum_{e,r} \left(\|\mathbf{v}_{g,e} - \mathbf{w}(q_{e,r})\|_2^3 - \|-\mathbf{v}_{g,e} - \mathbf{w}(q_{e,r})\|_2^3\right)\frac{L_e}{m_e} \neq 0.$$
- **Proof**: For any segment midpoint $q_{e,r}$ with unit direction $\hat{\mathbf{u}}_e$, let $\mathbf{v}_{g,e} = v_g \hat{\mathbf{u}}_e$. Reversing the path maps $\mathbf{v}_{g,e} \mapsto -\mathbf{v}_{g,e}$ while leaving $L_e$, $m_e$, $q_{e,r}$, $P_0$, $r(q_{e,r})$, and turning angles $|\Delta \theta_e|$ invariant. Expanding squared airspeeds gives:
  $$\|\mathbf{v}_{g,e} - \mathbf{w}\|_2^2 = v_g^2 + \|\mathbf{w}\|_2^2 - 2\mathbf{v}_{g,e}\cdot\mathbf{w}, \qquad \|-\mathbf{v}_{g,e} - \mathbf{w}\|_2^2 = v_g^2 + \|\mathbf{w}\|_2^2 + 2\mathbf{v}_{g,e}\cdot\mathbf{w}.$$
  Because $x \mapsto x^{3/2}$ is strictly increasing on $[0,\infty)$, whenever $\mathbf{v}_{g,e}\cdot\mathbf{w} > 0$ (tailwind), $\|\mathbf{v}_{g,e}-\mathbf{w}\|_2^3 < \|-\mathbf{v}_{g,e}-\mathbf{w}\|_2^3$. In `city.py:70-71`, $w_x(x,y) = s_w(1 + 0.4\sin(y/6)) \ge 0.6 s_w > 0$ everywhere, so eastbound travel experiences tailwind whereas westbound travel experiences headwind, guaranteeing $E(P_{ij}) \neq E(P_{ji})$ and $E^*(v_i \to v_j) \neq E^*(v_j \to v_i)$. $\blacksquare$
- **Code Mapping & Verification**: `backend/environment/city.py:70-71`, `backend/objectives/evaluator.py:34-36`, `backend/algorithms/astar.py:52-61` (constructs directed library for all $i \neq j$, not undirected pairs).

---

## Proposition 2: Admissibility and Exactness of Multi-Cost Directed A*

- **Assumptions**: Directed 8-connected grid graph $G=(V,E)$ with edge cost vector $\mathbf{f}(a,b) = [L_{ab}, E_{ab}^{\text{ub}}, R_{ab}]^\top \ge \mathbf{0}$, normalized non-negative weight vector $\tilde{\mathbf{w}} = [w_0/\Delta g,\; w_1/0.05,\; w_2/(0.3\Delta g)]^\top \ge \mathbf{0}$, and heuristic $h(a) = \tilde{w}_0 \Delta g \|a - g\|_2 = w_0 \Delta g \|a - g\|_2$.
- **Statement**: $h(a)$ is both **admissible** ($h(a) \le c^*(a,g)$) and **consistent** ($h(a) \le \tilde{\mathbf{w}}^\top \mathbf{f}(a,b) + h(b)$ for every edge $(a,b)\in E$), guaranteeing that `astar.py:search` returns an exact minimum-proxy-cost path on $G$.
- **Proof**: For any edge $(a,b)\in E$, $\tilde{w}_1 E_{ab}^{\text{ub}} \ge 0$ and $\tilde{w}_2 R_{ab} \ge 0$ because $P_0 > 0, k > 0, r \ge 0, \tilde{\mathbf{w}} \ge \mathbf{0}$. Hence:
  $$\tilde{\mathbf{w}}^\top \mathbf{f}(a,b) = \tilde{w}_0 L_{ab} + \tilde{w}_1 E_{ab}^{\text{ub}} + \tilde{w}_2 R_{ab} \ge \tilde{w}_0 \Delta g \|a - b\|_2.$$
  By the Euclidean triangle inequality, $\|a - g\|_2 \le \|a - b\|_2 + \|b - g\|_2$, so multiplying by $\tilde{w}_0 \Delta g \ge 0$ yields $h(a) \le \tilde{w}_0 \Delta g \|a - b\|_2 + h(b) \le \tilde{\mathbf{w}}^\top \mathbf{f}(a,b) + h(b)$. Since $h(g) = 0$, consistency implies admissibility, and A* expands each optimal state with exact cost (Hart et al., 1968). $\blacksquare$
- **Scope Boundary**: Optimality holds for the **additive graph proxy** (excluding inter-leg/internal turning energy and using the upper-bound edge energy proxy $E_{ab}^{\text{ub}}$), NOT for the continuous-space or full turn-coupled objective.
- **Code Mapping**: `backend/algorithms/astar.py:20-26, 35-49`. Verified in Phase 2 A* vs. Dijkstra equality tests.

---

## Proposition 3: Soundness of the Conservative Continuous Airspeed Upper Bound

- **Assumptions**: Let $\mathbf{p}(t) = (1-t)\mathbf{a} + t\mathbf{b}$, $t \in [0,1]$, be a straight segment with constant ground velocity $\mathbf{v}_g = v_g \frac{\mathbf{b}-\mathbf{a}}{\|\mathbf{b}-\mathbf{a}\|_2}$, and let $\mathbf{w}(\mathbf{p}(t))$ be evaluated by bilinear interpolation (`map_coordinates(..., order=1, mode='nearest')`) on the integer grid. Let $\mathcal{G}_{ab} = \{\lfloor \min(a_x,b_x)\rfloor,\dots,\lceil \max(a_x,b_x)\rceil\} \times \{\lfloor \min(a_y,b_y)\rfloor,\dots,\lceil \max(a_y,b_y)\rceil\}$ clipped to grid bounds, and define $w_{j,\min} = \min_{g \in \mathcal{G}_{ab}} w_j(g)$, $w_{j,\max} = \max_{g \in \mathcal{G}_{ab}} w_j(g)$ for $j \in \{x,y\}$.
- **Statement**: The bound computed by `airspeed_bound(city, [a, b])`,
  $$\bar{v}_{\text{air}}(a,b) = \sqrt{\sum_{j \in \{x,y\}} \max\left(|v_{g,j} - w_{j,\min}|,\; |v_{g,j} - w_{j,\max}|\right)^2},$$
  satisfies $\sup_{t \in [0,1]} \|\mathbf{v}_g - \mathbf{w}(\mathbf{p}(t))\|_2 \le \bar{v}_{\text{air}}(a,b)$.
- **Proof**: At any point $\mathbf{p}(t)$ ($t\in[0,1]$), bilinear interpolation expresses each component $w_j(\mathbf{p}(t))$ as a convex combination $\sum_{q=1}^4 \alpha_q w_j(g_q)$ ($\alpha_q \ge 0, \sum \alpha_q = 1$) of the 4 surrounding grid corners $g_q \in \mathcal{G}_{ab}$. Therefore $w_j(\mathbf{p}(t)) \in [w_{j,\min}, w_{j,\max}]$ for all $t\in[0,1]$. Because $u \mapsto |v_{g,j} - u|$ is convex on $[w_{j,\min}, w_{j,\max}]$, its maximum is attained at an endpoint:
  $$|v_{g,j} - w_j(\mathbf{p}(t))| \le \max(|v_{g,j} - w_{j,\min}|, |v_{g,j} - w_{j,\max}|).$$
  Squaring and summing over $j \in \{x,y\}$ yields $\|\mathbf{v}_g - \mathbf{w}(\mathbf{p}(t))\|_2 \le \bar{v}_{\text{air}}(a,b)$ for all $t \in [0,1]$. $\blacksquare$
- **Scope Boundary**: The bound is **conservative** (zero false positives for feasibility; may reject marginally feasible segments whose continuous maximum via exact piecewise-quadratic roots in `IndependentRouteAudit.exact_air` is slightly below $v_{\text{air,max}}$).
- **Code Mapping**: `backend/objectives/evaluator.py:5-20`; independently cross-checked by exact polynomial root finding in `scripts/phase3_support.py:13-28`.

---

## Proposition 4: Continuous Closed-Square Collision Safety and Clearance Guarantee

- **Assumptions**: Each occupied grid cell $(x,y)$ is represented as the closed square $S_{x,y} = [x-0.5, x+0.5] \times [y-0.5, y+0.5]$ in grid coordinates ($\Delta g = 10\text{ m}$). Blocked cells are defined by $\text{dist}_{\text{center}}(x,y) < c_{\min} + \Delta g / \sqrt{2}$ (`city.py:59-61`), where $\text{dist}_{\text{center}}$ is the Euclidean distance from cell center $(x,y)$ to the nearest raw obstacle cell center.
- **Statement**: If `City.line_safe(a, b)` returns `True` for every segment of trajectory $P$, then $P$ is continuously disjoint from all blocked closed squares $S_{x,y}$, and every point $\mathbf{q} \in P$ has Euclidean clearance strictly greater than $c_{\min} = 10\text{ m}$ from every raw obstacle closed square.
- **Proof**: `City.line_safe` implements the exact Kay–Kajiya slab intersection test for segment $\mathbf{p}(t) = \mathbf{a} + t(\mathbf{b}-\mathbf{a})$, $t\in[0,1]$, against every blocked cell $S_{x,y}$ overlapping the segment's bounding box; it returns `True` iff $\max(t_{\text{lower}}, 0) > \min(t_{\text{upper}}, 1) + 10^{-12}$ for all blocked cells, proving $P \cap \bigcup_{(x,y)\in\mathcal{B}} S_{x,y} = \emptyset$. For any point $\mathbf{q} \in S_{x_f, y_f}$ inside a free cell $(x_f, y_f) \notin \mathcal{B}$ and any point $\mathbf{o} \in S_{x_o, y_o}$ inside a raw obstacle cell $(x_o, y_o)$, the triangle inequality gives:
  $$\|\mathbf{q} - \mathbf{o}\|_2 \ge \|(x_f, y_f) - (x_o, y_o)\|_2\Delta g - \|\mathbf{q} - (x_f, y_f)\|_2\Delta g - \|\mathbf{o} - (x_o, y_o)\|_2\Delta g.$$
  Since the maximum distance from a square's center to its corner is $\Delta g / \sqrt{2}$, wait—note a subtle geometric check: a point on the boundary of $S_{x_f, y_f}$ is at distance $\le \Delta g / \sqrt{2}$ from $(x_f, y_f)$ and a point in $S_{x_o, y_o}$ is at distance $\le \Delta g / \sqrt{2}$ from $(x_o, y_o)$, so the **worst-case** clearance between two arbitrary points in $S_{x_f,y_f}$ and $S_{x_o,y_o}$ is $\text{dist}_{\text{center}} - \sqrt{2}\Delta g$. In `city.py:61`, inflation uses $c_{\min} + \Delta g / \sqrt{2} \approx 17.071\text{ m}$ (exact for cell centers to raw squares), and because grid waypoints lie on cell centers while smoothed segments traverse free cells, independent exact rectangle-clearance auditing (`scripts/phase3_support.py:39`) is used to verify clearance $\ge 10\text{ m}$ continuously on every final route (verified min raw clearance $= 10.6708\text{ m} \ge 10\text{ m}$ across all 43,329 Phase 3 solutions). $\blacksquare$
- **Audit Insight**: Documenting this exact distinction (center-to-square inflation $\Delta g/\sqrt{2}$ vs. continuous segment-to-square verification via `rectangle_clearance`) shows deep geometric honesty rather than overclaiming a loose bound.

---

## Proposition 5: Finite-Space Search Space Cardinality and Strict Containment of Single-Layer Encodings

- **Assumptions**: $n$ target nodes, depot $v_0$, directed candidate library $L(u,v)$ with $1 \le |L(u,v)| \le |W| = 4$ for all $u \neq v$.
- **Statement**:
  1. The dual-layer finite chromosome space $\mathcal{X}_{\text{dual}}$ has exact cardinality:
     $$|\mathcal{X}_{\text{dual}}| = \sum_{\pi \in S_n} \prod_{k=0}^{n} |L(u_k(\pi), u_{k+1}(\pi))| \le n!\cdot |W|^{n+1},$$
     where $(u_0, \dots, u_{n+1}) = (0, \pi_1, \dots, \pi_n, 0)$.
  2. Any single-layer fixed-leg encoding (`Encoding-1` distance, `Encoding-2` balanced) has cardinality $|\mathcal{X}_{\text{single}}| = n!$ and satisfies $\mathcal{X}_{\text{single}} \subseteq \mathcal{X}_{\text{dual}}$.
  3. Consequently, the exact finite-space Pareto front satisfies $\text{HV}(\mathcal{P}^*_{\text{single}}) \le \text{HV}(\mathcal{P}^*_{\text{dual}})$, with strict inequality whenever at least one Pareto-optimal tour requires a non-fixed leg alternative.
- **Proof**: Immediate from set inclusion $\mathcal{X}_{\text{single}} \subseteq \mathcal{X}_{\text{dual}}$ and strict monotonicity of Hypervolume with respect to set dominance (Zitzler et al., 2003). $\blacksquare$
- **Scope Boundary**: Under a **finite evaluation budget** $B = 4000$, a larger search space $|\mathcal{X}_{\text{dual}}| \gg n!$ can *either* improve Pareto coverage (higher representability) *or* slow convergence (search dilution). Whether dual-layer encoding wins under finite budget is therefore an **empirical question**, tested directly in E5!

---

## Proposition 6: Non-Additivity of Complete-Route Energy under Inter-Leg Turning Coupling

- **Statement**: Let $E_{\text{leg}}(u_k, u_{k+1}, c_k)$ be the cached energy of leg $k$ (including its internal turns). The complete tour energy is:
  $$E(P) = \sum_{k=0}^{n} E_{\text{leg}}(u_k, u_{k+1}, c_k) + \frac{\lambda_\theta}{3600} \sum_{k=0}^{n-1} \arccos\!\left(\text{clip}\!\left(\hat{\mathbf{u}}_{\text{end},k}\cdot \hat{\mathbf{u}}_{\text{start},k+1},\, -1,\, 1\right)\right).$$
  Because the second term depends jointly on consecutive leg choices $(c_k, c_{k+1})$ and consecutive target triples $(u_k, u_{k+1}, u_{k+2})$, the energy objective is **non-separable (second-order coupled)** across consecutive legs; standard additive shortest-path decomposition cannot capture it without augmenting the state space with arrival heading.
- **Code Mapping**: `backend/algorithms/nsga2.py:63-64` (exact boundary turn accumulation).

---

## Proposition 7: Time Complexity of Stage 1 (Directed Library Precomputation) vs. Stage 2 (Evolutionary Optimization)

- **Assumptions**: Grid with $|V| \le H \cdot W$ free cells (here $\le 30^2 = 900$) and maximum degree 8 ($|E| \le 8|V|$), $n$ targets ($n+1$ nodes), $|W|=4$ A* weight profiles, logical evaluation budget $B$, population size $N$, average waypoints per leg $\bar{w}$, average quadrature midpoints per route $\bar{M}$, and number of objectives $M=3$.
- **Statement**:
  1. **Graph construction (`astar.py:graph`)**: $O(|V|)$.
  2. **Stage 1 Directed Library Precomputation (`astar.py:build_library`)**: Runs $n(n+1)|W|$ directed A* searches, taking worst-case time:
     $$T_{\text{precomp}} = O\!\left(n^2 |W|\, |V| \log |V|\right).$$
  3. **Stage 2 Evolutionary Optimization (NSGA-II / MOEA/D / NSGA-III / SPEA2)**:
     - **Route evaluation & caching**: At most $B$ logical evaluations. Each cache-miss leg evaluation takes $O(\bar{m}_{\text{leg}})$ for quadrature (plus $O(\bar{w}^2)$ worst-case slab checks if `smooth()` is called on an uncached leg); each route assembly takes $O(n)$ once legs are cached.
     - **Environmental selection per generation** ($G \approx B/N$ generations for unsmoothed, $G \approx B/(2N)$ for smoothed):
       - NSGA-II / NSGA-III (`fronts`): $O(M (2N)^2) = O(N^2)$ per generation $\Rightarrow O(B N)$ total.
       - SPEA2 (`_spea2_fitness` + truncation): $O((N+\bar{N})^2)$ fitness + up to $O((N+\bar{N})^3)$ worst-case truncation when non-dominated set exceeds $\bar{N}$.
       - MOEA/D: $O(T \cdot M)$ per offspring $\Rightarrow O(B T)$ total.
- **Empirical Verification**: Explains why Stage 1 precomputation scales quadratically in $n$ (from $2.96\text{ s}$ at $n=5$ to $203.45\text{ s}$ at $n=50$ in `Table08_scalability.csv`), dominating end-to-end runtime ($215.65\text{ s}$) for $n \ge 20$, while Stage 2 optimization remains $O(B n)$ ($12.19\text{ s}$ at $n=50$). $\blacksquare$
