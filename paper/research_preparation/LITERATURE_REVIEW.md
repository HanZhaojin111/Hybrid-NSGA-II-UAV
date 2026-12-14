# Structured Literature Review (`LITERATURE_REVIEW.md`)

**Prepared**: 2026-12-13  
**Verified Corpus**: 39 peer-reviewed references verified via Crossref REST API (`paper/research_preparation/references.bib`, `LITERATURE_MATRIX.csv`), comprising **12 Tier-A core papers**, **21 Tier-B supporting papers**, and **6 Tier-C foundational classics**.  
**Access Transparency**: Where publisher full texts are behind paywalls (Elsevier, IEEE, Springer), entries are explicitly marked `Abstract-only (paywalled)` or `Abstract/Metadata-only` in `LITERATURE_MATRIX.csv`; no paywall was bypassed and no unread body detail was invented.

---

## 1. Taxonomy of the Literature by Scientific Problem

A core finding of this review is that "UAV path planning" encompasses **two structurally distinct research communities** that rarely meet cleanly:

1. **Single-Origin-to-Single-Destination (O–D) Geometric Path Planning** (Robotics / Swarm Intelligence): Finds a collision-free trajectory between one start and one goal in 2D/3D cluttered terrain. Examples include Primatesta et al. (2019, *JINT*), Ghambari et al. (2020, *IEEE ICTAI*), Nazarahari et al. (2019, *ESWA*), Zhou et al. (2024, *SWEVO*), Darlan et al. (2025, *SWEVO*), and Wang & Tian (2027, *SWEVO*). Benchmarks in this community (such as Darlan et al., 2025) optimize 3D waypoint coordinates for a single O–D pair and do **not** include combinatorial target-visiting permutations.
2. **Multi-Target Combinatorial Routing (TSP/VRP for Drones)** (Operations Research / Transportation): Determines visit sequences (and fleet assignments) across multiple customer/target nodes under battery/payload constraints, typically assuming straight-line Euclidean edges without obstacle avoidance or spatially varying risk/wind fields. Examples include Dorling et al. (2017, *IEEE TSMC*), Chiang et al. (2019, *Applied Energy*), Khoufi et al. (2019, *Drones* survey), Cheng et al. (2020, *TRB*), and Deng et al. (2022, *Sensors*).

### The Intersection: Joint Multi-Target Sequencing and Obstacle-Constrained Local Path Planning
Only a narrow, high-impact stream of literature jointly solves **both** target visiting order and obstacle/threat-aware local trajectories under multiple conflicting objectives:
- **Daşdemir, Köksalan, & Tezcaner Öztürk** (*COR* 2020; *TRB* 2023; *EJOR* 2025) established the flagship OR formulation for **single-UAV, multi-target, closed-loop, multi-objective route planning** in continuous terrain, balancing distance and radar/threat exposure (and a third time-dependent information criterion in *EJOR* 2025). However, their models do not incorporate directional urban wind fields, wind-coupled propulsion energy, continuous airspeed constraints, or dense urban building corridors.
- **Pehlivanoglu & Pehlivanoglu** (*ASOC* 2021, 265 citations) used Voronoi/clustering heuristic initialization to accelerate GA for multi-target UAV coverage, showing that domain-informed initialization is critical in combinatorial UAV routing—yet solved a single/weighted objective without Pareto front metrics or wind asymmetry.
- **Zhang et al.** (*Annals of Nuclear Energy* 2024) tackled joint multi-objective path-order planning under spatial radiation risk (non-UAV domain), confirming that dual path-order optimization is an active cross-domain paradigm.
- **Nosrati & Arshadi Khamseh** (*Decision Science Letters* 2020) studied bi-objective VRP with alternative paths between node pairs on road networks—the closest OR structural analog to our directed multi-cost candidate path library.

**Terminology Finding ("Path Planning" vs. "Route Planning")**: In Operations Research (*EJOR*, *TRB*, *COR*), multi-target closed-loop missions are consistently called **UAV route planning** (Daşdemir et al., 2020, 2023, 2025), whereas Robotics/EC venues (*SWEVO*, *ASOC*, *ESWA*) use **UAV path planning** (Jiang et al., 2024; Darlan et al., 2025). Because our work jointly optimizes the **high-level mission route (target sequence)** and **low-level obstacle-avoiding paths (leg selection + smoothing)**, framing the problem as **multi-objective multi-target UAV route and path planning** (or **multi-target UAV route planning with wind-aware path alternatives**) accurately bridges both communities.

---

## 2. Wind-Aware Energy Modeling & Urban Risk Modeling

- **Propulsion Energy Models**: High-fidelity analytical models include Zeng et al. (2019, *IEEE TWC*, three-term blade-profile + induced + parasitic rotary-wing power), Stolaroff et al. (2018, *Nature Communications*, empirical/aerodynamic headwind impact), Kirschstein (2020, *TRD*, climb/hover/cruise/wind parcel delivery model), and Thibbotuwawa et al. (2019, *ISAT* review). Recent urban wind studies (Chan et al., 2023, *SETA*; Veiga-Piñeiro et al., 2025, *Drones* CFD-DL) emphasize that spatially non-uniform urban winds induce **directional cost asymmetry** ($E(i \to j) \neq E(j \to i)$). Our code's energy model $P(v_{\text{air}}) = P_0 + k \|\mathbf{v}_g - \mathbf{w}\|^3$ plus turning penalty $\lambda_\theta |\Delta\theta|$ (consistent with Qi et al., 2025, *Scientific Reports*, which explicitly models turning energy) is a **computationally tractable surrogate** capturing parasitic cubic-drag wind asymmetry and inter-leg turn costs, while omitting induced-power velocity dependence, vertical motion, and payload mass.
- **Urban Risk Modeling**: Primatesta et al. (2019, *JINT*) pioneered urban risk-map + RiskA* + post-smoothing for single O–D UAV flight. Our spatial risk field (exponential obstacle proximity + Gaussian weather/ground hotspots) follows the same spatial risk-map paradigm as a **deterministic exposure surrogate** (risk-weighted path length in meters), rather than a calibrated fatality probability model.

---

## 3. Hybrid Graph-Search + Evolutionary Optimization & Path Smoothing

- **Survey Consensus**: Jiang et al. (2024, *Artificial Intelligence Review*) identify **hybridization** (combining heuristic search/initialization, evolutionary multi-objective search, and path smoothing) as the dominant trend to overcome slow convergence and constraint violation in cluttered UAV spaces, while highlighting scalability, constraint repair, and sim-to-real fidelity as persistent open challenges.
- **Any-Angle vs. Post-Smoothing**: Daniel et al. (2010, *JAIR*, Theta*) formally distinguish between integrating line-of-sight checks *during* graph search (Theta*) versus greedy post-smoothing (`A* + PS`). Our M5 smoothing operator (`evaluator.py:55-61`) is an **A*+PS-style greedy collision-aware shortcutting operator** applied per task leg during evolutionary evaluation, which expands the path representation space beyond the 8-connected grid library—explaining why M5 vs. M4 must be analyzed as a **system-level** comparison alongside representation-matched ablations (A4 vs. A0, A7 vs. A3).
- **Modern MOEA Benchmarking Standards**: Recent *SWEVO*/*ASOC*/*ESWA* papers (e.g., Darlan et al., 2025; Zhou et al., 2024) routinely benchmark against **MOEA/D** (Zhang & Li, 2007), **NSGA-III** (Deb & Jain, 2014), **SPEA2** (Zitzler et al., 2001), or **SMS-EMOA** (Beume et al., 2007), using Pareto-compliant **Hypervolume (HV)** and **IGD** (Zitzler et al., 2003) with non-parametric statistical tests across multiple seeds. This directly informs our SCI Gap Analysis.

---

## 4. Verification of the 7 Candidate Papers (Section 19.3)

All 7 candidate titles were verified via Crossref REST API with zero fabricated records:
1. **Daşdemir, Köksalan, & Tezcaner Öztürk (2025)**, *European Journal of Operational Research*, 322(3): 960–977, `10.1016/j.ejor.2024.11.015` — **Verified (Tier A)**. Exact MIP & approximation for 3-obj multi-target UAV routing in continuous terrain.
2. **Tezcaner Öztürk, Köksalan, & Daşdemir (2023)**, *Transportation Research Part B: Methodological*, `10.1016/j.trb.2023.01.001` — **Verified (Tier A)**. Note exact first author is Tezcaner Öztürk. Bi-objective continuous-space UAV route planning.
3. **Daşdemir, Köksalan, & Tezcaner Öztürk (2020)**, *Computers & Operations Research*, `10.1016/j.cor.2019.104811` — **Verified (Tier A)**. Note print year is 2020 (DOI 2019). Flexible reference-point MOEA for multi-target UAV routing.
4. **Darlan, Ajani, Paul, & Mallipeddi (2025)**, *Swarm and Evolutionary Computation*, `10.1016/j.swevo.2025.101968` — **Verified (Tier A)**. 14-scenario 3D single-O–D UAV MOEA benchmark.
5. **Zhou, Zhou, Qiu, Niu, Yue, & Pedrycz (2024)**, *Swarm and Evolutionary Computation*, 90: 101680, `10.1016/j.swevo.2024.101680` — **Verified (Tier A)**. Multi-UAV bi-objective coevolutionary NSGA-II.
6. **Jiang, Xu, Zheng, & Zhan (2024)**, *Artificial Intelligence Review*, `10.1007/s10462-024-10913-0` — **Verified (Tier A)**. Authoritative survey on EC for UAV path planning.
7. **Chan, Ng, & Lee (2023)**, *Sustainable Energy Technologies and Assessments*, `10.1016/j.seta.2023.103202` — **Verified (Tier A)**. Wind-dynamic energy-efficient urban UAV path planning.
