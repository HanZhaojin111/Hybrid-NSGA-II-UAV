"""MOEA/D (Zhang & Li, 2007) adapted for discrete dual-layer UAV routing with constraint domination."""
import time
import numpy as np
from backend.optimization.pareto import archive
from experiments.phase6.common import TrackedEvaluator, das_dennis, random_choices, reproduce


def moead(
    city,
    lib,
    seed=0,
    budget=4000,
    divisions=10,
    neighborhood_size=10,
    delta=0.9,
    nr=2,
    crossover_probability=0.9,
    mutation_probability=0.4,
    smoothing=False,
):
    """Canonical Tchebycheff MOEA/D with Deb constraint domination and shared dual-layer operators."""
    t0 = time.perf_counter()
    rng = np.random.default_rng(seed)
    ev = TrackedEvaluator(city, lib, budget)
    n = len(city.points) - 1

    weights = das_dennis(3, divisions)  # 66 uniform weight vectors for H=10
    pop_size = len(weights)
    w_safe = np.maximum(weights, 1e-6)

    # Euclidean neighborhood B(i)
    dist_mat = np.linalg.norm(weights[:, None, :] - weights[None, :, :], axis=2)
    neighbors = np.argsort(dist_mat, axis=1)[:, :neighborhood_size]

    # Physical scale fallback (same as nsga2.py:112)
    phys_span = np.array([city.cell * max(city.blocked.shape) * (n + 1), city.battery, city.cell * max(city.blocked.shape) * (n + 1)], dtype=float)

    # Initialize population
    pop = []
    for _ in range(pop_size):
        if ev.count >= budget:
            break
        order = rng.permutation(np.arange(1, n + 1)).tolist()
        c = random_choices(order, lib, rng)
        ind = ev.evaluate(order, c, smoothing=False)
        if smoothing and ev.count < budget:
            ind_s = ev.evaluate(order, c, smoothing=True)
            # Keep better under constraint domination (or smoothed if non-dominated tie)
            if ind_s['violation'] < ind['violation'] or (
                ind_s['violation'] == ind['violation'] and np.all(np.array(ind_s['f']) <= np.array(ind['f']))
            ):
                ind = ind_s
        pop.append(ind)

    F_pop = np.array([p['f'] for p in pop], dtype=float)
    z_star = F_pop.min(axis=0).copy()
    z_nadir = F_pop.max(axis=0).copy()

    def tchebycheff(f_vec, w_vec):
        span = np.where((z_nadir - z_star) > 1e-9, z_nadir - z_star, phys_span)
        norm_f = np.abs(f_vec - z_star) / span
        return float(np.max(w_vec * norm_f)) + 1e-6 * float(np.sum(w_vec * norm_f))

    def better_for_subproblem(cand, cur, w_vec):
        if cand['violation'] != cur['violation']:
            return cand['violation'] < cur['violation']
        return tchebycheff(np.asarray(cand['f'], float), w_vec) < tchebycheff(np.asarray(cur['f'], float), w_vec)

    generation = 0
    while ev.count < budget:
        perm = rng.permutation(len(pop))
        for i in perm:
            if ev.count >= budget:
                break
            pool = neighbors[i] if rng.random() < delta else np.arange(len(pop))
            p_idx = rng.choice(pool, size=2, replace=len(pool) < 2)
            order, c = reproduce(pop[p_idx[0]], pop[p_idx[1]], lib, rng, crossover_probability, mutation_probability)

            candidates = [ev.evaluate(order, c, smoothing=False)]
            if smoothing and ev.count < budget:
                candidates.append(ev.evaluate(order, c, smoothing=True))

            for cand in candidates:
                f_c = np.asarray(cand['f'], float)
                z_star = np.minimum(z_star, f_c)
                if cand['violation'] == 0:
                    z_nadir = np.maximum(z_nadir, f_c)

                replaced = 0
                for j in rng.permutation(pool):
                    if better_for_subproblem(cand, pop[j], w_safe[j]):
                        pop[j] = cand
                        replaced += 1
                        if replaced >= nr:
                            break
        generation += 1

    return dict(
        version='phase6-moead-1.0',
        solutions=archive(ev.pareto),
        evaluations=ev.count,
        seconds=time.perf_counter() - t0,
        feasibility_rate=sum(p['violation'] == 0 for p in ev.all) / max(1, ev.count),
        task_completion_rate=sum(p['checks']['tasks'] for p in ev.all) / max(1, ev.count),
        first_feasible_eval=ev.first_feasible_eval,
        history=ev.history,
        counters=ev.counters(),
        generations=generation,
        population_size=len(pop),
    )
