# Phase 2 修改文件清单

与snapshots/phase1_20261212.zip逐文件比较。原始results/datasets共44个文件字节一致；Phase 2结果独立保存在results/phase2。

## 修改

- `PROJECT_STATE.md`
- `README.md`
- `backend/algorithms/astar.py`
- `backend/algorithms/nsga2.py`
- `backend/environment/city.py`
- `backend/objectives/evaluator.py`
- `backend/optimization/metrics.py`
- `backend/optimization/pareto.py`
- `docs/ALGORITHM_DESIGN.md`
- `docs/MATHEMATICAL_MODEL.md`

## 新增源文件与文档

- `backend/environment/identity.py`
- `backend/objectives/independent.py`
- `backend/objectives/reference_phase1.py`
- `backend/optimization/provenance.py`
- `configs/phase2_frozen.json`
- `configs/phase2_manifest.json`
- `docs/FINAL_EXPERIMENT_PROTOCOL.md`
- `docs/PERFORMANCE_OPTIMIZATION.md`
- `docs/PHASE1_PROJECT_STATE.md`
- `docs/PHASE2_ALGORITHM_AUDIT.md`
- `docs/PHASE2_RESULTS_REPORT.md`
- `requirements-audit.txt`
- `scripts/audit_phase2.py`
- `scripts/compare_m3.py`
- `scripts/export_phase2.py`
- `scripts/plot_phase2.py`
- `scripts/report_phase2.py`
- `scripts/revise_m3_phase2.py`
- `scripts/run_all_phase2.ps1`
- `scripts/run_phase2.py`
- `scripts/seal_phase2.py`
- `scripts/verify_phase2.py`
- `tests/test_phase2.py`

完整代码/配置SHA256见results/phase2/logs/source_manifest.json；337个作业检查点的校验见checkpoint_manifest.json。
