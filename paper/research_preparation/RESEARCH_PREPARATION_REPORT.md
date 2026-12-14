# Unified Research Preparation Report (`RESEARCH_PREPARATION_REPORT.md`)

**Date**: 2026-12-13  
**Project**: Multi-Objective Multi-Target UAV Route and Path Planning (Frozen Core `v2.0.0`, GitHub Release `v5.0.1`)  
**Workspace**: `<workspace>`  
**Output Directory**: `paper/research_preparation/` (16 deliverables generated; zero frozen source files, parameters, or Phase 3 data modified).

---

## 1. Executive Verdict on SCI Publication Readiness

**Overall Assessment**: This project already possesses **unusually strong experimental discipline, mathematical verification, statistical honesty, and open-science reproducibility** (40 test maps / 10 generator-seed blocks, 2,657 formal records, 43,329 independently audited routes with 0 violations and max objective error $4.184 \times 10^{-11}$, full GitHub Release `v5.0.1`).  
However, it is **NOT yet ready for direct submission to a Q1 SCI journal** without addressing **3 high-ROI P0 experimental gaps** and **1 critical positioning/naming refinement**:

1. **P0-E1 (Baselines)**: Add 3 canonical modern 3-objective MOEAs (**MOEA/D**, **NSGA-III**, **SPEA2**) on the exact same directed candidate library, dual-layer chromosome, and 4,000-evaluation budget.
2. **P0-E2 (Representation Control)**: Run representation-matched **`M4+S`** across all 40 maps (10 blocks) to cleanly separate *geometric space expansion* from *evolutionary search gain*.
3. **P0-E3 (External IGD Reference)**: Construct an **independent 20,000-evaluation multi-algorithm reference front** $P^*_{\text{ext}}$ per map to eliminate any self-referential bias in IGD.
4. **Positioning & Naming**: Reframe the paper away from generic "Hybrid A* + NSGA-II" (which risks desk-rejection as incremental stacking and collides with Dolgov's kinematic *Hybrid A**) toward **Directed A\*-Assisted NSGA-II with Dual-Layer Encoding for Asymmetric Multi-Objective Multi-Target UAV Route and Path Planning**.

Once P0 (and ideally P1: 10-block ablation `E4` + single-layer encoding control `E5` + tight-battery stress `E6`) are completed in an isolated extension folder, the manuscript will be strongly competitive for **Q1 *Applied Soft Computing* (2025 JIF 7.8)**, **Q1 *Engineering Applications of Artificial Intelligence* (2025 JIF 9.0)**, and potentially **Q1 *Expert Systems with Applications* (2025 JIF 9.4)** or ***Swarm and Evolutionary Computation* (2025 JIF 9.6)**, with ***Journal of Intelligent & Robotic Systems* (2025 JIF 3.1)** as a solid Q2 fallback.

---

## 2. Deliverable Index (`paper/research_preparation/`)

| # | File | Purpose |
|---|---|---|
| 1 | `PROJECT_RESEARCH_AUDIT.md` | Source-to-data audit of problem definition, exact math formulas, algorithms M1–M5, Phase 3 statistics, and supported vs. unsupported claims |
| 2 | `LITERATURE_REVIEW.md` | Thematic SCI literature synthesis across 39 Crossref-verified papers + verification of all 7 candidate papers |
| 3 | `LITERATURE_MATRIX.csv` | Structured 34-column comparison matrix for all 39 verified references (explicitly marking Abstract-only vs. Open-Access) |
| 4 | `CORE_PAPERS.md` | Deep comparative breakdown of the 10 most directly relevant Tier-A papers |
| 5 | `references.bib` | 39 Crossref-verified BibTeX entries with exact DOIs and publisher URLs |
| 6 | `NOVELTY_ANALYSIS.md` | Honest 5-axis originality audit (A*+NSGA-II, dual-layer encoding, directed library, 3-obj model, H/L/S mechanisms) |
| 7 | `CONTRIBUTION_EVIDENCE_MATRIX.csv` | Strict classification into Category A (Supported), Category B (Potential/Needs Exp), and Category C (Do Not Claim) |
| 8 | `SCI_GAP_ANALYSIS.md` | Simulated Q1 peer-review audit across baselines, confounding, ablation, IGD, physics, datasets, and theory |
| 9 | `REVIEWER_RISK_REGISTER.csv` | 10 ranked reviewer risks (Critical / Major / Minor) with concrete mitigation actions |
| 10 | `TARGET_JOURNALS.md` | 3-tier SCI journal recommendations with verified 2024–2025 JCR JIFs and gatekeeper requirements |
| 11 | `TARGET_PAPER_COMPARISON.md` | Structural blueprint comparing 4 verified benchmark papers (Daşdemir 2020, Pehlivanoglu 2021, Zhou 2024, Darlan 2025) |
| 12 | `ADDITIONAL_EXPERIMENT_PLAN.md` | P0 / P1 / P2 pre-registration blueprint (without modifying frozen Phase 3 data) |
| 13 | `PAPER_OUTLINE.md` | Candidate SCI titles + full section-by-section English LaTeX outline with code/data/ref mapping |
| 14 | `PAPER_NARRATIVE.md` | Reviewer-proof scientific storyline and framing guidelines |
| 15 | `FIGURE_TABLE_PLAN.md` | Consolidated 9 main figures, 4 supplementary figures, and 7 main tables |
| 16 | `RESEARCH_PREPARATION_REPORT.md` | This unified executive takeover & decision report |

---

## 3. Top 3 Immediate Next Actions (Awaiting User Approval)

1. **Approve & Execute P0 Experiment Suite (`E1 + E2 + E3`)** in an isolated `results/phase6_sci_extensions/` workspace (~35–50 min total on 16 CPU workers): add MOEA/D, NSGA-III, SPEA2, 40-map `M4+S`, and 20k-eval external IGD reference fronts.
2. **Approve & Execute High-ROI P1 Controls (`E4 + E5`)** (~20–45 min): expand ablation to 10 independent generator blocks (resolving the $n=3$ statistical floor and confirming `A5 vs A7` rigorously) and run single-layer vs. dual-layer encoding control.
3. **Lock Target Journal & Author/Title Decisions**, then begin formal English LaTeX drafting (starting with Section 3 Mathematical Formulation + 4 Propositions and Section 4 Methodology) after P0/P1 numbers are verified.
