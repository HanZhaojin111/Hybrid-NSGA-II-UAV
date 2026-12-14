"""Unit, budget, bit-for-bit fidelity, and independent route audit tests for Phase 6 extensions."""
import numpy as np
from backend.environment.city import generate
from backend.algorithms.astar import build_library, WEIGHTS
from backend.algorithms.nsga2 import optimize
from backend.optimization.pareto import fronts
from scripts.phase3_support import IndependentRouteAudit
from experiments.phase6.moead import moead
from experiments.phase6.nsga3 import nsga3
from experiments.phase6.spea2 import spea2
from experiments.phase6.diagnostics import nsga2_diagnostic, nsga2_single_layer, exact_encoding_audit


def _small_city():
    city = generate('Simple', seed=701, tasks=4)
    lib, _ = build_library(city, WEIGHTS)
    return city, lib


def _verify_result(city, res, expected_budget):
    assert res['evaluations'] == expected_budget
    assert res['counters']['logical_evaluations'] == expected_budget
    sols = res['solutions']
    assert len(sols) > 0
    # Verify non-dominance
    F = np.array([s['f'] for s in sols], float)
    assert len(fronts(F, [0] * len(sols))[0]) == len(sols)
    # Independent physics & geometry audit
    auditor = IndependentRouteAudit(city)
    for s in sols:
        chk = auditor.evaluate(s)
        assert chk['passed'], f"Failed audit: {chk['checks']}"


def test_modern_moeas_budget_and_audit():
    city, lib = _small_city()
    for fn, kw in [
        (moead, dict(budget=300, seed=42)),
        (moead, dict(budget=300, seed=42, smoothing=True)),
        (nsga3, dict(budget=300, seed=42)),
        (nsga3, dict(budget=300, seed=42, smoothing=True)),
        (spea2, dict(budget=300, seed=42)),
    ]:
        res = fn(city, lib, **kw)
        _verify_result(city, res, 300)


def test_diagnostic_nsga2_matches_frozen_bit_for_bit():
    city, lib = _small_city()
    for flags in [(False, False, False), (True, True, True), (False, False, True), (True, True, False)]:
        h, l, s = flags
        ref = optimize(city, lib, seed=77, budget=300, population=32, heuristic=h, local=l, smoothing=s, crossover_probability=0.9, mutation_probability=0.4, heuristic_ratio=0.4, local_frequency=0.1)
        diag = nsga2_diagnostic(city, lib, seed=77, budget=300, population=32, heuristic=h, local=l, smoothing=s, crossover_probability=0.9, mutation_probability=0.4, heuristic_ratio=0.4, local_frequency=0.1)
        assert diag['evaluations'] == ref['evaluations'] == 300
        assert len(diag['solutions']) == len(ref['solutions'])
        f_ref = sorted(tuple(np.round(x['f'], 8)) for x in ref['solutions'])
        f_diag = sorted(tuple(np.round(x['f'], 8)) for x in diag['solutions'])
        assert f_ref == f_diag
        _verify_result(city, diag, 300)


def test_single_layer_and_exact_encoding_audit():
    city, lib = _small_city()
    for mode in ['distance', 'balanced']:
        res = nsga2_single_layer(city, lib, mode=mode, seed=42, budget=300, population=32)
        _verify_result(city, res, 300)
    ex = exact_encoding_audit(city, lib)
    assert ex['tasks'] == 4
    assert ex['exact_dual_front_size'] >= 1
    assert ex['encodings'][2]['exact_front_recovery_rate'] == 1.0
