# Target SCI Journal Evaluation & Recommendations (`TARGET_JOURNALS.md`)

**Date**: 2026-12-13  
**Metric Source Note**: JCR Impact Factors (JIF) below reflect 2024–2025 Clarivate JCR figures verified via public journal metric summaries; CAS (中科院) partitions and exact current APCs should be re-checked on the publisher's official portal immediately before submission (marked `[Unverified]` where not directly pulled from publisher APC tables). Acceptance rates and review durations are **not** fabricated.

---

## 1. Journal Fit by Research Domain

| Domain | Candidate Journals | Fit with Our Study | Key Gatekeeper Expectation |
|---|---|---|---|
| **Evolutionary Computation & Soft Computing** | *Swarm and Evolutionary Computation* (SWEVO), *Applied Soft Computing* (ASOC) | **Very High** | Modern MOEA baselines (MOEA/D, NSGA-III, SPEA2/SMS-EMOA), independent reference front, powered ablation, non-parametric stats |
| **AI Engineering Applications** | *Expert Systems with Applications* (ESWA), *Engineering Applications of Artificial Intelligence* (EAAI) | **High** | Clear engineering problem framing, strong practical/urban scenario motivation (real GIS map helps), reproducible code/data, modern baselines |
| **Operations Research** | *Computers & Operations Research* (COR), *European Journal of Operational Research* (EJOR) | **Moderate–High (COR)** / **Stretch (EJOR)** | Rigorous MIP/OR mathematical formulation, exact or tight-bound comparison on small/medium instances, deep algorithmic novelty |
| **Robotics & UAVs** | *Journal of Intelligent & Robotic Systems* (JINT), *Robotics and Autonomous Systems* (RAS), *Aerospace Science and Technology* (AESCTE) | **Moderate (JINT/RAS)** / **Low (AESCTE)** | AESCTE/RAS expect 3D kinematics/dynamics or real/SITL flight validation; JINT is more receptive to 2D urban risk-aware algorithmic studies (e.g., Primatesta et al., 2019) |

---

## 2. Three-Tier Target Journal Recommendations

### Tier 1: Reach / Sprint Journals (冲刺期刊)
1. ***Swarm and Evolutionary Computation* (Elsevier, Q1; 2024 JIF 8.2 / 2025 JIF 9.6; Hybrid OA)**
   - **Why it fits**: Actively publishes multi-objective UAV path planning and benchmarking papers (Zhou et al., 2024; Darlan et al., 2025; Wang & Tian, 2027). Values statistical rigor, open-science reproducibility, and honest mechanistic analysis.
   - **What is required to reach this bar**: Must complete **all P0 + P1 experiments** — specifically adding MOEA/D, NSGA-III, and SPEA2/SMS-EMOA; running representation-matched M4+S on all 40 maps; building an independent high-budget reference front; expanding ablation to $\ge 10$ independent generator blocks; and resolving/diagnosing the `A5 > A7` (2-opt) mechanism cleanly.
   - **Submission risk**: High bar on algorithmic originality (generic A*+NSGA-II without deep mechanism insight will be rejected).

2. ***Expert Systems with Applications* (Elsevier, Q1; 2024 JIF 7.5 / 2025 JIF 9.4; Hybrid OA)**
   - **Why it fits**: Welcomes applied hybrid intelligent systems combining graph search and multi-objective evolutionary optimization (e.g., Nazarahari et al., 2019). Strong appreciation for end-to-end auditable frameworks, 40-map experiments, and 4-preference decision-support trade-offs.
   - **What is required**: Complete P0 modern MOEA baselines + M4+S matched control + independent reference front, plus a 1–2 real-world 2D urban GIS footprint case study (P1) to demonstrate real-world applicability.
   - **Submission risk**: Reviewers often check whether the method is sufficiently distinct from standard NSGA-II and whether the engineering scenario is realistic.

3. ***Computers & Operations Research* (Elsevier, Q1; 2024 JIF ~4.8 / 2025 JIF 4.6; Hybrid OA)**
   - **Why it fits**: Directly published Daşdemir et al. (2020) on multi-target closed-loop multi-objective UAV route planning. Accepts rigorous heuristic/evolutionary approaches when paired with clean OR problem formulation, exact small-scale verification, and strong statistical discipline.
   - **What is required**: Formal OR framing as Asymmetric Multi-Objective TSP with Path Alternatives (AMO-TSP-PA), 4 rigorous mathematical propositions, P0 modern MOEA baselines, and expanded exact/small-instance validation.
   - **Submission risk**: High expectations for mathematical formulation elegance and OR positioning.

*(Note: **EJOR** [2025 JIF 7.0] and **IEEE TEVC** / **TRB** are not recommended as first targets without either an exact MIP/branch-and-cut formulation or a genuinely new theoretical MOEA operator.)*

---

### Tier 2: Realistic Primary Target Journals (合理目标期刊 — Best ROI)
1. ***Applied Soft Computing* (Elsevier, Q1; 2024 JIF 7.2 / 2025 JIF 7.8; Hybrid OA)** — **#1 Recommended Primary Target**
   - **Why it fits**: Flagship venue for hybrid evolutionary/soft-computing optimization applied to real engineering problems (e.g., Pehlivanoglu & Pehlivanoglu, 2021, 265 citations). Explicitly welcomes well-engineered hybrid frameworks with thorough statistical testing, ablation studies, and reproducibility packages, without demanding real UAV hardware flights.
   - **What is required**: Complete P0 experiments (MOEA/D, NSGA-III, SPEA2/SMS-EMOA; M4+S on 40 maps; independent high-budget reference front) + P1 dual-layer encoding test & expanded 10-block ablation.
   - **Submission risk**: Moderate; main rejection trigger is insufficient modern baselines or overclaiming novelty.

2. ***Engineering Applications of Artificial Intelligence* (Elsevier, Q1; 2024 JIF 8.0 / 2025 JIF 9.0; Hybrid OA)** — **#2 Recommended Primary Target**
   - **Why it fits**: Strong emphasis on AI search + optimization in autonomous systems and urban engineering, with high tolerance for 2D surrogate models when constraints (collision, airspeed, battery) and verification audits are rigorously proved.
   - **What is required**: Same P0 package + clear engineering narrative + 4 mathematical propositions + tight-battery constraint test.
   - **Submission risk**: Moderate; requires crisp engineering relevance and clean comparison against modern MOEAs.

3. ***Robotics and Autonomous Systems* (Elsevier, Q1/Q2; 2024 JIF 4.3 / 2025 JIF 6.0; Hybrid OA)**
   - **Why it fits**: Covers autonomous navigation, path planning, and obstacle avoidance.
   - **What is required**: Must emphasize geometric safety (exact slab intersection, continuous airspeed bounds, post-smoothing vs. Theta*) and clearly justify the 2D fixed-altitude cruise abstraction; adding a real city-block 2D map helps significantly.
   - **Submission risk**: Moderate–High if a robotics reviewer insists on 3D kinematics/Gazebo simulation.

---

### Tier 3: Solid Fallback Journals (相对稳妥的备选期刊)
1. ***Journal of Intelligent & Robotic Systems* (Springer, Q2; 2024 JIF ~3.2 / 2025 JIF 3.1; Hybrid OA)**
   - **Why it fits**: Directly published Primatesta et al. (2019) on 2D urban risk-aware A* UAV path planning. Very receptive to rigorous algorithmic + simulation studies on UAV routing/path planning with honest physical assumptions.
   - **What is required**: P0 modern MOEA baselines (at least MOEA/D + NSGA-III) and M4+S matched control; strong reproducibility and statistical rigor will stand out positively here.
   - **Submission risk**: Low–Moderate.

2. ***Drones* (MDPI, Q1/Q2; Open Access — APC applies, verify current CHF fee on mdpi.com)**
   - **Why it fits**: Publishes extensively on multi-target/multi-objective UAV routing, two-layer encodings, and wind/energy modeling (Khoufi et al., 2019; Yang et al., 2025; Büyüksan et al., 2026). Fast turnaround.
   - **What is required**: Even current evidence + P0 baselines would be highly competitive.
   - **Submission risk**: Low; note that MDPI OA requires an APC and some Chinese university evaluation lists scrutinize MDPI venues—confirm institutional policy before selecting.

3. ***Scientific Reports* (Springer Nature, Q1/Q2; Open Access — APC applies)**
   - **Why it fits**: Publishes rigorous, reproducible, technically sound computational studies without requiring breakthrough theoretical novelty (e.g., Qi et al., 2025 on multi-energy UAV path planning).
   - **What is required**: P0 baselines + clean technical soundness; our 43,329-route independent audit and block-level statistical honesty align strongly with *Scientific Reports*' technical-soundness criterion.
