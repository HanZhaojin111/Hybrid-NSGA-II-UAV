"""Instrumented NSGA-II (bit-for-bit faithful to frozen v2.0.0) for E4/E2/E6 and Single-Layer controls for E5."""
import time
from itertools import permutations, product
import numpy as np
from backend.algorithms.nsga2 import crossover, mutate, repair, nearest
from backend.optimization.pareto import fronts, crowding, survivors, archive
from backend.optimization.metrics import hypervolume, indicators
from experiments.phase6.common import TrackedEvaluator, fixed_leg_indices, fixed_choices


def nsga2_diagnostic(
    city,
    lib,
    seed=0,
    budget=4000,
    population=64,
    heuristic=False,
    local=False,
    smoothing=False,
    crossover_probability=0.9,
    mutation_probability=0.4,
    heuristic_ratio=0.4,
    local_frequency=0.1,
):
    """Exact replica of frozen nsga2.py:optimize() with full H/L/S mechanism telemetry.

    RNG call order is kept strictly identical to frozen backend/algorithms/nsga2.py so
    all numerical trajectories match frozen Phase 3 runs while recording exact diagnostics.
    """
    t0 = time.perf_counter()
    rng = np.random.default_rng(seed)
    ev = TrackedEvaluator(city, lib, budget)
    n = len(city.points) - 1

    def random_choices(order):
        nodes = [0] + list(order) + [0]
        return [int(rng.integers(len(lib[a, b]))) for a, b in zip(nodes[:-1], nodes[1:])]

    # Telemetry accumulators
    h_diag = dict(heuristic_orders=0, random_orders=0, unique_init_chromosomes=0, init_feasible_rate=0.0, init_archive_size=0, init_obj_std=[0.0, 0.0, 0.0])
    l_diag = dict(triggers=0, evaluations=0, accepted=0, non_worsening_3obj=0, strict_dominating=0, archive_improvements=0)
    s_diag = dict(triggers=0, evaluations=0, feasible=0, both_survived_generations=0, dual_pairs_total=0, delta_d=[], delta_e=[], delta_r=[])

    initial = []
    target = min(population, max(1, budget // (2 if smoothing else 1)))
    seeds = []
    if heuristic:
        for j in range(3):
            seeds.append(nearest(city, lib, j))

    init_keys = set()
    for i in range(target):
        if ev.count >= budget:
            break
        is_h = bool(heuristic and i < int(target * heuristic_ratio))
        order = seeds[i % 3][:] if is_h else rng.permutation(np.arange(1, n + 1)).tolist()
        if is_h:
            h_diag['heuristic_orders'] += 1
        else:
            h_diag['random_orders'] += 1
        if heuristic and 3 <= i < int(target * heuristic_ratio):
            order = mutate(order, rng)
        c = random_choices(order)
        init_keys.add((tuple(order), tuple(c)))
        unsm = ev.evaluate(order, c)
        initial.append(unsm)
        if smoothing and ev.count < budget:
            s_diag['triggers'] += 1
            s_diag['evaluations'] += 1
            sm = ev.evaluate(order, c, True)
            initial.append(sm)
            if sm['violation'] == 0:
                s_diag['feasible'] += 1
            s_diag['delta_d'].append(sm['f'][0] - unsm['f'][0])
            s_diag['delta_e'].append(sm['f'][1] - unsm['f'][1])
            s_diag['delta_r'].append(sm['f'][2] - unsm['f'][2])

    h_diag['unique_init_chromosomes'] = len(init_keys)
    h_diag['init_feasible_rate'] = float(sum(x['violation'] == 0 for x in initial) / max(1, len(initial)))
    init_arc = archive(initial)
    h_diag['init_archive_size'] = len(init_arc)
    if len(initial) > 1:
        h_diag['init_obj_std'] = np.std([x['f'] for x in initial], axis=0, ddof=1).tolist()

    pop = survivors(initial, min(population, len(initial)))
    generation = 0

    while ev.count < budget:
        F = np.array([p['f'] for p in pop])
        rank = np.zeros(len(pop))
        cd = np.zeros(len(pop))
        for r, fr in enumerate(fronts(F, [p['violation'] for p in pop])):
            rank[fr] = r
            cd[fr] = crowding(F[fr])

        def key(i):
            return (rank[i], -cd[i])

        def tournament():
            a, b = rng.integers(len(pop), size=2)
            return pop[min([a, b], key=key)]

        children = []
        gen_pairs = []
        for _ in range(len(pop)):
            if ev.count >= budget:
                break
            a, b = tournament(), tournament()
            order = crossover(a['order'], b['order'], rng) if rng.random() < crossover_probability else a['order'][:]
            c = np.where(rng.random(n + 1) < 0.5, a['choices'], b['choices']).tolist()
            if rng.random() < mutation_probability:
                order = mutate(order, rng)
            c = repair(order, c, lib)
            if rng.random() < mutation_probability:
                j = int(rng.integers(n + 1))
                nodes = [0] + order + [0]
                c[j] = int(rng.integers(len(lib[nodes[j], nodes[j + 1]])))
            unsm = ev.evaluate(order, c)
            child = unsm
            children.append(unsm)
            if smoothing and ev.count < budget:
                s_diag['triggers'] += 1
                s_diag['evaluations'] += 1
                sm = ev.evaluate(order, c, True)
                child = sm
                children.append(sm)
                gen_pairs.append((id(unsm), id(sm)))
                if sm['violation'] == 0:
                    s_diag['feasible'] += 1
                s_diag['delta_d'].append(sm['f'][0] - unsm['f'][0])
                s_diag['delta_e'].append(sm['f'][1] - unsm['f'][1])
                s_diag['delta_r'].append(sm['f'][2] - unsm['f'][2])
            if local and rng.random() < local_frequency and ev.count < budget:
                l_diag['triggers'] += 1
                l_diag['evaluations'] += 1
                prev_pareto_ids = {id(x) for x in ev.pareto}
                trial = ev.evaluate(mutate(order, rng), c, smoothing)
                if any(id(x) == id(trial) for x in ev.pareto) and id(trial) not in prev_pareto_ids:
                    l_diag['archive_improvements'] += 1
                non_worse = bool(trial['violation'] <= child['violation'] and np.all(np.array(trial['f']) <= np.array(child['f'])))
                strict_dom = bool(non_worse and (trial['violation'] < child['violation'] or np.any(np.array(trial['f']) < np.array(child['f']))))
                if non_worse:
                    l_diag['non_worsening_3obj'] += 1
                    l_diag['accepted'] += 1
                    children.append(trial)
                if strict_dom:
                    l_diag['strict_dominating'] += 1

        combined = pop + children
        pop = survivors(combined, population)
        if gen_pairs:
            pop_ids = {id(x) for x in pop}
            s_diag['dual_pairs_total'] += len(gen_pairs)
            s_diag['both_survived_generations'] += sum(1 for u_id, s_id in gen_pairs if u_id in pop_ids and s_id in pop_ids)
        generation += 1

    # Summarize deltas cleanly
    def _summ(arr):
        if not arr:
            return dict(mean=0.0, median=0.0, improved_fraction=0.0)
        a = np.asarray(arr, float)
        return dict(mean=float(a.mean()), median=float(np.median(a)), improved_fraction=float(np.mean(a < -1e-12)))

    diagnostics = dict(
        heuristic=dict(
            **h_diag,
            actual_heuristic_ratio=float(h_diag['heuristic_orders'] / max(1, h_diag['heuristic_orders'] + h_diag['random_orders'])),
        ),
        local_search=dict(
            **l_diag,
            acceptance_rate=float(l_diag['accepted'] / max(1, l_diag['evaluations'])),
            archive_improvement_rate=float(l_diag['archive_improvements'] / max(1, l_diag['evaluations'])),
            budget_fraction=float(l_diag['evaluations'] / max(1, ev.count)),
        ),
        smoothing=dict(
            triggers=s_diag['triggers'],
            evaluations=s_diag['evaluations'],
            feasible_rate=float(s_diag['feasible'] / max(1, s_diag['evaluations'])),
            both_survived_rate=float(s_diag['both_survived_generations'] / max(1, s_diag['dual_pairs_total'])),
            budget_fraction=float(s_diag['evaluations'] / max(1, ev.count)),
            delta_distance=_summ(s_diag['delta_d']),
            delta_energy=_summ(s_diag['delta_e']),
            delta_risk=_summ(s_diag['delta_r']),
        ),
    )

    return dict(
        version='phase6-diag-nsga2-2.0.0',
        solutions=archive(ev.pareto),
        evaluations=ev.count,
        seconds=time.perf_counter() - t0,
        feasibility_rate=sum(p['violation'] == 0 for p in ev.all) / max(1, ev.count),
        task_completion_rate=sum(p['checks']['tasks'] for p in ev.all) / max(1, ev.count),
        first_feasible_eval=ev.first_feasible_eval,
        history=ev.history,
        counters=ev.counters(),
        generations=generation,
        diagnostics=diagnostics,
    )


def nsga2_single_layer(
    city,
    lib,
    mode='distance',
    seed=0,
    budget=4000,
    population=64,
    crossover_probability=0.9,
    mutation_probability=0.4,
):
    """Single-layer permutation-only NSGA-II for E5 (smoothing OFF; fixed leg per directed pair)."""
    t0 = time.perf_counter()
    rng = np.random.default_rng(seed)
    ev = TrackedEvaluator(city, lib, budget)
    n = len(city.points) - 1
    leg_map = fixed_leg_indices(city, lib, mode=mode)

    initial = []
    for _ in range(min(population, budget)):
        order = rng.permutation(np.arange(1, n + 1)).tolist()
        c = fixed_choices(order, leg_map)
        initial.append(ev.evaluate(order, c, smoothing=False))
    pop = survivors(initial, min(population, len(initial)))

    generation = 0
    while ev.count < budget:
        F = np.array([p['f'] for p in pop])
        rank = np.zeros(len(pop))
        cd = np.zeros(len(pop))
        for r, fr in enumerate(fronts(F, [p['violation'] for p in pop])):
            rank[fr] = r
            cd[fr] = crowding(F[fr])

        def tournament():
            a, b = rng.integers(len(pop), size=2)
            ka, kb = (rank[a], -cd[a]), (rank[b], -cd[b])
            return pop[a] if ka <= kb else pop[b]

        children = []
        for _ in range(len(pop)):
            if ev.count >= budget:
                break
            pa, pb = tournament(), tournament()
            order = crossover(pa['order'], pb['order'], rng) if rng.random() < crossover_probability else pa['order'][:]
            if rng.random() < mutation_probability:
                order = mutate(order, rng)
            c = fixed_choices(order, leg_map)
            children.append(ev.evaluate(order, c, smoothing=False))
        pop = survivors(pop + children, population)
        generation += 1

    return dict(
        version=f'phase6-single-layer-{mode}-1.0',
        solutions=archive(ev.pareto),
        evaluations=ev.count,
        seconds=time.perf_counter() - t0,
        feasibility_rate=sum(p['violation'] == 0 for p in ev.all) / max(1, ev.count),
        task_completion_rate=sum(p['checks']['tasks'] for p in ev.all) / max(1, ev.count),
        first_feasible_eval=ev.first_feasible_eval,
        history=ev.history,
        counters=ev.counters(),
        generations=generation,
    )


def exact_encoding_audit(city, lib, max_evals=100000):
    """Exact small-scale enumeration comparing Encoding-1 (distance), Encoding-2 (balanced), and Encoding-3 (dual-layer)."""
    n = len(city.points) - 1
    req = sum(int(np.prod([len(lib[a, b]) for a, b in zip([0] + list(o), list(o) + [0])])) for o in permutations(range(1, n + 1)))
    if req > max_evals:
        raise ValueError(f'Too large for exact enumeration: {req}')

    dist_map = fixed_leg_indices(city, lib, 'distance')
    bal_map = fixed_leg_indices(city, lib, 'balanced')

    ev_dual = TrackedEvaluator(city, lib, req)
    dist_sols, bal_sols = [], []
    for order in permutations(range(1, n + 1)):
        nodes = [0] + list(order) + [0]
        c_dist = tuple(fixed_choices(order, dist_map))
        c_bal = tuple(fixed_choices(order, bal_map))
        for choices in product(*(range(len(lib[a, b])) for a, b in zip(nodes[:-1], nodes[1:]))):
            s = ev_dual.evaluate(list(order), list(choices), smoothing=False)
            if choices == c_dist:
                dist_sols.append(s)
            if choices == c_bal:
                bal_sols.append(s)

    arc_dual = archive(ev_dual.all)
    arc_dist = archive(dist_sols)
    arc_bal = archive(bal_sols)

    # Shared normalization on exact dual-layer Pareto front (reference = exact dual front)
    F_ref = np.array([s['f'] for s in arc_dual], dtype=float)
    F_all = np.array([s['f'] for s in arc_dual + arc_dist + arc_bal], dtype=float)
    lo = F_all.min(axis=0)
    span = np.where(np.ptp(F_all, axis=0) > 1e-12, np.ptp(F_all, axis=0), 1.0)

    def _rec(name, all_s, arc_s):
        ind = indicators(arc_s, F_ref, lo, span)
        # Exact front recovery: how many exact dual-layer front points are matched (within 1e-8)
        ref_keys = {tuple(np.round(s['f'], 8)) for s in arc_dual}
        arc_keys = {tuple(np.round(s['f'], 8)) for s in arc_s}
        return dict(
            encoding=name,
            total_routes=len(all_s),
            feasible_routes=sum(s['violation'] == 0 for s in all_s),
            pareto_size=len(arc_s),
            hv=ind['hv'],
            igd_vs_exact_dual=ind['igd'],
            exact_front_recovery_count=len(ref_keys & arc_keys),
            exact_front_recovery_rate=float(len(ref_keys & arc_keys) / max(1, len(ref_keys))),
        )

    return dict(
        tasks=n,
        exact_dual_front_size=len(arc_dual),
        encodings=[
            _rec('Encoding-1_Distance', dist_sols, arc_dist),
            _rec('Encoding-2_Balanced', bal_sols, arc_bal),
            _rec('Encoding-3_DualLayer', ev_dual.all, arc_dual),
        ],
    )
