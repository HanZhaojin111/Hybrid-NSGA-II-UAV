# Formal and historical evidence index

|Evidence|Canonical path|Meaning|
|---|---|---|
|Frozen run matrix and aliases|results/phase3/manifest.json|2417 unique jobs, 2657 records; A0/A7 reuse explicit IDs|
|Map arrays / candidate libraries|results/phase3/raw_data/maps/<map_id>/|environment.npz, library.npz, metadata and checksums|
|Per-job/per-seed complete solutions|results/phase3/raw_data/jobs/<job_id>.json.gz|Config, objectives, paths, history, counters and status; SHA sidecar|
|Per-stage/per-map statistics|results/phase3/statistics/map_views/|Shared scales, empirical fronts, per-seed metrics and recommendations|
|Descriptive/map statistics|results/phase3/statistics/descriptive.json|Map means, within-map replication and mean ± sample SD|
|Main/supplementary/exploratory tests|results/phase3/statistics/comparisons.json|Map and generator-block CI, Wilcoxon, Holm, rank effects and adverse maps|
|Eight-way ablation / controls|results/phase3/statistics/factorial.json|Three generator blocks; standalone significance not established|
|Scalability|manifest.json records with stage=scalability; Table08|5/10/20/30/50 tasks, 1000 budget|
|Robustness / failure cases|manifest.json stage=robustness; results/phase3/robustness/|Six no-feasible archives retained; distinguish budget failure from certificates|
|Convergence|Each job result.history and map_views|Actual recorded fronts at logical evaluation counts|
|Independent audits|results/phase3/audit/maps/; audit/final_audit.json|43329 unique saved routes, objective/geometry/budget checks|
|Parameter sensitivity / exact finite search|results/phase2/sensitivity/; results/phase2/audit/|Historical tuning and finite-space correctness only|
|Phase1 outcomes|results/raw_data/|Original preliminary outcomes, not pooled into confirmatory Phase3 inference|
|Historical Phase2 checkpoints|results/phase2/logs/checkpoint_manifest.json|337 sealed checkpoints preserved and individually verified|
|Scientific figures/tables|results/phase3/figures/; results/phase3/tables/|20 figure families and original tabulations|
|Supplementary system tests|results/phase5/tests/; docs/FINAL_TEST_REPORT.md|Historical 115 Python / 6 frontend / 18 browser checks; separate from research sample size|

Raw-evidence data is not replaced by summaries. Restore the companion Release archive with scripts/restore_research_data.py; its manifest enumerates exact byte counts and SHA256 values. Local-path and host metadata are excluded/deidentified in the publishing copy with an explicit transformation record; numerical observations, job IDs, frozen configurations, original failures and all 337 checkpoint payloads are preserved. Local Phase1–5 originals and legacy ZIPs are never rewritten.
