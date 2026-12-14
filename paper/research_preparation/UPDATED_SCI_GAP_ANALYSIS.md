# Updated SCI Submission Gap Analysis (`UPDATED_SCI_GAP_ANALYSIS.md`)

**Date**: 2026-12-14 (Post-Phase 6 status; historical `SCI_GAP_ANALYSIS.md` preserved unchanged.)

---

## 1. Status of Previously Identified Gaps

| Prior Risk | Severity (Pre-Phase 6) | Post-Phase 6 Status | Evidence |
|---|---|---|---|
| **R1: Missing Modern MOEA Baselines** | Critical | **RESOLVED** | MOEA/D, NSGA-III, SPEA2 (+ MOEA/D-S, NSGA-III-S) run on all 40 maps × 10 seeds (`Phase6_Table01`, `Table03`). |
| **R2: "Hybrid A*" Naming & Stacking Framing** | Critical | **RESOLVED (Positioning)** | Renamed to *Directed A\*-assisted NSGA-II* / *Joint target sequencing and wind-aware path selection*; backed by 4 distinct evidence-backed contributions. |
| **R3: Smoothing Representation Confounding** | Major | **RESOLVED** | Full 40-map representation-matched `M4-S`, `MOEA/D-S`, `NSGA-III-S`, and `M5-NoS` completed (`E2`). |
| **R4: Underpowered 3-Block Ablation & L Diagnosis** | Major | **RESOLVED** | Expanded to 10 blocks / 40 maps (`E4`); H, S, H×S all block-significant ($p=0.0137$); 2-opt `6.56%` acceptance & `0.54%` archive entry empirically proved. |
| **R5: Self-Referential Empirical IGD Front** | Major | **RESOLVED** | Independent 20,000-eval external reference fronts (`E3`) confirm $\rho = 1.000$ rank invariance. |
| **R6: Untested Dual-Layer vs. Single-Layer Encoding** | Major | **RESOLVED** | Exact $n=4$ enumeration + 40-map `ENC1_Dist` & `ENC2_Bal` controls completed (`E5`). |
| **R7: Slack 160 Wh Battery Constraint** | Major | **PARTIALLY RESOLVED** | Active 8 Wh tight-battery stress on 5 unseen maps (`E6`) proves ~200× faster feasibility discovery; 2D surrogate energy/risk scope remains an inherent model boundary (honestly framed, supported by Stolaroff 2018 & Zeng 2019). |
| **R8: Synthetic Maps Only** | Major | **OPEN (Optional P2)** | Justified via Darlan (2025) benchmark mismatch; 1–2 real 2D OSM city-block footprints remain optional for *ESWA*/*SWEVO* revision. |
| **R9: Missing Mathematical Propositions** | Minor | **RESOLVED** | 7 code-verified propositions derived in `THEORETICAL_ANALYSIS.md`. |
| **R10: Runtime Fairness Disclosure** | Minor | **RESOLVED** | M3 cache artifact and $O(n^2)$ precomputation bottleneck explicitly decomposed in `Phase6_Fig14` and Proposition 7. |

---

## 2. Remaining SCI Gaps & Manuscript-Readiness Verdict

**Verdict: READY TO BEGIN FORMAL ENGLISH LaTeX MANUSCRIPT WRITING** for **Tier-2 Primary Q1 Targets (*Applied Soft Computing*, *Engineering Applications of Artificial Intelligence*)** and **Tier-3 Fallback (*Journal of Intelligent & Robotic Systems*)**, with strong competitiveness for **Tier-1 Reach (*Expert Systems with Applications*, *Swarm and Evolutionary Computation*)**.

**Remaining Honest Limitations to Manage in Writing (or Optional Pre-Submission Polish)**:
1. **2D Fixed-Altitude Surrogate Physics**: Must remain transparently framed as a tractable 2D cruise surrogate (referencing Stolaroff 2018 for $V_\infty^3$ parasitic drag and Zeng 2019 for omitted induced-power/3D climb terms).
2. **Synthetic 32×32 Maps**: Sufficient for *ASOC* / *EAAI* / *JINT* (with Darlan 2025 mismatch explanation), though adding 1–2 abstract 2D real-city raster footprints during revision would further strengthen *ESWA*/*SWEVO* appeal.
3. **Paywalled Full-Text Access**: 30/39 verified references remain `Abstract-only (paywalled)` due to lack of institutional PDF access in this environment; user should review campus-accessible PDFs of the 4 benchmark papers (Daşdemir 2020/2025, Pehlivanoglu 2021, Zhou 2024, Darlan 2025) during final manuscript polishing.
4. **Authorship, Title Finalization, and Public License**: Must be confirmed by the user before journal submission and before making the GitHub repository public.
