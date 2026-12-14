# Deep Analysis of Core Tier-A Papers (`CORE_PAPERS.md`)

This document provides a structured comparative analysis of the **10 most directly relevant Tier-A papers** from our verified corpus (`LITERATURE_MATRIX.csv`), explicitly noting access status (`Abstract-only (paywalled)` vs. `Open-Access/Summary-verified`).

---

### 1. Daşdemir, Köksalan, & Tezcaner Öztürk (2025) — *EJOR*
- **Citation**: *Multi-objective route planning of an unmanned air vehicle in continuous terrain: An exact and an approximation algorithm*, *European Journal of Operational Research*, 322(3): 960–977. DOI: `10.1016/j.ejor.2024.11.015`.
- **Access Status**: Abstract-only (paywalled).
- **Problem & Method**: Single-UAV, multi-target, closed-loop route planning in continuous protected terrain with **three conflicting objectives** and time-dependent information availability. Develops an exact MIP formulation and a guaranteed approximation algorithm.
- **Comparison with Our Study**: Closest OR formulation to our problem (single UAV, multi-target, 3 objectives, joint sequencing + local trajectory). **Key Differences**: They solve continuous terrain with exact/approx MIP without directional urban wind fields, wind-coupled cubic propulsion energy, airspeed bounds, or dense polygonal urban obstacles; we use a directed multi-cost A* candidate library + dual-layer NSGA-II + collision-aware smoothing to handle non-additive inter-leg turns and wind asymmetry at scale (up to 50 targets).
- **Takeaway**: Must be our primary benchmark citation in Introduction and Problem Formulation to justify calling our problem *multi-target UAV route/path planning* and explaining why heuristic hybrid MOEAs complement exact MIPs on obstacle-dense asymmetric wind maps.

### 2. Daşdemir, Köksalan, & Tezcaner Öztürk (2020) — *COR*
- **Citation**: *A flexible reference point-based multi-objective evolutionary algorithm: An application to the UAV route planning problem*, *Computers & Operations Research*, 2020. DOI: `10.1016/j.cor.2019.104811`.
- **Access Status**: Abstract-only (paywalled).
- **Problem & Method**: Single-UAV multi-target closed-loop route planning minimizing total distance and radar threat using a reference-point-guided MOEA.
- **Comparison**: Closest **evolutionary** multi-target closed-loop UAV routing paper. **Differences**: Bi-objective without wind-coupled energy or urban obstacle corridors; uses interactive reference-point preference guidance during search, whereas we approximate the full 3D Pareto front and extract 4 post-hoc preference recommendations.
- **Takeaway**: Ideal structural reference for how an OR/MOEA journal expects problem formulation, encoding description, and Pareto trade-off discussion to be written.

### 3. Tezcaner Öztürk, Köksalan, & Daşdemir (2023) — *TRB*
- **Citation**: *Biobjective route planning of an unmanned air vehicle in continuous space*, *Transportation Research Part B: Methodological*, 2023. DOI: `10.1016/j.trb.2023.01.001`.
- **Access Status**: Abstract-only (paywalled).
- **Problem & Method**: Continuous-space bi-objective UAV routing demonstrating how grid discretization introduces geometric suboptimality.
- **Comparison**: Directly supports our discussion of why our 8-connected A* candidate library benefits from continuous line-of-sight smoothing (`S`), and why we honestly frame our method as discrete-library + post-smoothing rather than continuous global optimization.

### 4. Darlan, Ajani, Paul, & Mallipeddi (2025) — *SWEVO*
- **Citation**: *A multi-objective benchmark for UAV path planning with baseline results*, *Swarm and Evolutionary Computation*, 2025. DOI: `10.1016/j.swevo.2025.101968`.
- **Access Status**: Abstract-only (paywalled; public GitHub metadata verified).
- **Problem & Method**: Standardized 14-scenario 3D benchmark (urban, suburban, mountainous, NFZs) for **single-origin-to-single-destination** UAV path planning, benchmarking 7 MOEAs (NSGA-II, NSGA-II/SDR, MOEA/D, MOEA/D-AWA, HypE, ISDE+, MOEA-2DE) with HV/IGD and non-parametric tests.
- **Comparison**: Crucial **non-compatibility finding**: Their benchmark is single-O–D 3D waypoint planning without multi-target permutations or directional wind fields, so we cannot run our multi-target TSP-layer planner on their suite without fundamentally altering either their benchmark or our problem. However, their **baseline selection (MOEA/D, indicator-based MOEAs)** sets the exact reviewer bar for *SWEVO*/*ASOC*/*ESWA*.

### 5. Zhou, Zhou, Qiu, Niu, Yue, & Pedrycz (2024) — *SWEVO*
- **Citation**: *Two-stage knowledge-assisted coevolutionary NSGA-II for bi-objective path planning of multiple unmanned aerial vehicles*, *Swarm and Evolutionary Computation*, 90: 101680, 2024. DOI: `10.1016/j.swevo.2024.101680`.
- **Access Status**: Abstract-only (paywalled).
- **Problem & Method**: Multi-UAV bi-objective (length/cost + threat/safety) path planning using two-stage knowledge-assisted coevolutionary NSGA-II.
- **Comparison**: Demonstrates how *SWEVO* evaluates "enhanced NSGA-II" papers: reviewers expect clear domain-specific knowledge injection, rigorous ablation, and comparison against multiple modern MOEAs (not just vanilla NSGA-II and weighted GA).

### 6. Jiang, Xu, Zheng, & Zhan (2024) — *Artificial Intelligence Review*
- **Citation**: *Evolutionary computation for unmanned aerial vehicle path planning: a survey*, *Artificial Intelligence Review*, 2024. DOI: `10.1007/s10462-024-10913-0`.
- **Access Status**: Abstract-only (paywalled).
- **Problem & Method**: Comprehensive 2024 survey of EC/MOEA UAV path planning covering continuous/discrete modeling, hybridization, constraint handling, scalability, and sim-to-real gaps.
- **Comparison**: Anchors our Introduction motivation: pure EC suffers from slow convergence and infeasible solutions in dense obstacles, motivating hybrid graph-search + MOEA architectures, while emphasizing rigorous constraint verification and honest sim-to-real framing.

### 7. Chan, Ng, & Lee (2023) — *SETA*
- **Citation**: *Wind dynamic and energy-efficiency path planning for unmanned aerial vehicles in the lower-level airspace and urban air mobility context*, *Sustainable Energy Technologies and Assessments*, 2023. DOI: `10.1016/j.seta.2023.103202`.
- **Access Status**: Abstract-only (paywalled).
- **Problem & Method**: Integrates spatially varying lower-level urban wind dynamics into energy-efficient UAV path planning.
- **Comparison**: Validates our core physical motivation—spatial wind fields make leg energy directional and non-symmetric—while our work extends this into **tri-objective, multi-target closed-loop Pareto routing** with distance and risk trade-offs.

### 8. Primatesta, Guglieri, & Rizzo (2019) — *JINT*
- **Citation**: *A Risk-Aware Path Planning Strategy for UAVs in Urban Environments*, *Journal of Intelligent & Robotic Systems*, 2019. DOI: `10.1007/s10846-018-0924-3`.
- **Access Status**: Abstract-only (paywalled).
- **Problem & Method**: Builds an urban ground-risk map and runs RiskA* + path smoothing for single-O–D urban UAV flights.
- **Comparison**: Direct ancestor of our urban risk-field + A* + smoothing concept, but restricted to single-O–D scalarized risk/length without multi-target sequencing, wind-coupled energy, or 3D Pareto fronts.

### 9. Pehlivanoglu & Pehlivanoglu (2021) — *Applied Soft Computing*
- **Citation**: *An enhanced genetic algorithm for path planning of autonomous UAV in target coverage problems*, *Applied Soft Computing*, 2021. DOI: `10.1016/j.asoc.2021.107796`.
- **Access Status**: Abstract-only (paywalled).
- **Problem & Method**: Uses Voronoi/clustering heuristic initialization to accelerate GA for multi-target UAV coverage in 3D terrain (265 citations).
- **Comparison**: Strongly corroborates our finding that heuristic initialization (`H`) is a major driver of convergence in multi-target UAV routing, especially as target count scales. Unlike their single-objective GA, we solve a tri-objective Pareto problem with directional wind asymmetry.

### 10. Nazarahari, Khanmirza, & Doostie (2019) — *ESWA*
- **Citation**: *Multi-objective multi-robot path planning in continuous environment using an enhanced genetic algorithm*, *Expert Systems with Applications*, 2019. DOI: `10.1016/j.eswa.2018.08.008`.
- **Access Status**: Abstract-only (paywalled).
- **Problem & Method**: Hybridizes collision-free graph initialization with an enhanced multi-objective GA for continuous 2D obstacle environments.
- **Comparison**: Important novelty check—shows that hybrid graph-search + enhanced GA for multi-objective 2D obstacle path planning already exists for single O–D per robot. Our distinct positioning lies in **joint multi-target sequencing + directed wind-asymmetric path alternatives + inter-leg turn-coupled tri-objective evaluation + rigorous statistical/verification auditing**.
