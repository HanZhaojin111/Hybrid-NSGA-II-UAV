"""SPEA2 (Zitzler et al., 2001) adapted for discrete dual-layer UAV routing with constraint domination."""
import time
import numpy as np
from backend.optimization.pareto import archive
from experiments.phase6.common import TrackedEvaluator, random_choices, reproduce


def _spea2_fitness(items):
    """Compute SPEA2 strength S(i), raw fitness R(i), k-NN density D(i), and F(i) = R(i) + D(i)."""
    n = len(items)
    F = np.array([x['f'] for x in items], dtype=float)
    v = np.array([x['violation'] for x in items], dtype=float)

    # Constraint domination matrix: dom[i, j] = True iff i dominates j
    pareto_dom = np.all(F[:, None] <= F[None, :], axis=2) & np.any(F[:, None] < F[None, :], axis=2)
    dom = np.where(v[:, None] != v[None, :], v[:, None] < v[None, :], pareto_dom)

    strength = dom.sum(axis=1).astype(float)  # S(i) = # solutions dominated by i
    raw = dom.T @ strength                     # R(i) = sum of S(j) for j dominating i

    # Normalized objective distances for k-NN density
    lo = F.min(axis=0)
    span = np.ptp(F, axis=0)
    span = np.where(span > 1e-12, span, 1.0)
    Fn = (F - lo) / span
    dmat = np.linalg.norm(Fn[:, None, :] - Fn[None, :, :], axis=2)
    np.fill_diagonal(dmat, np.inf)

    k = max(1, min(n - 1, int(np.sqrt(n))))
    sorted_d = np.sort(dmat, axis=1)
    sigma_k = sorted_d[:, k - 1]
    density = 1.0 / (sigma_k + 2.0)
    return raw + density, dmat


def _spea2_truncate(indices, dmat, target_size):
    """Iterative SPEA2 truncation removing the individual with minimum distance tuple."""
    active = list(indices)
    while len(active) > target_size:
        sub = dmat[np.ix_(active, active)]
        # Sort each row ascending (self-distance is inf, goes last)
        s = np.sort(sub, axis=1)
        # Lexicographic minimum row
        best = 0
        for i in range(1, len(active)):
            diff = np.flatnonzero(np.abs(s[i] - s[best]) > 1e-12)
            if len(diff) and s[i, diff[0]] < s[best, diff[0]]:
                best = i
        active.pop(best)
    return active


def _spea2_environmental_selection(pool, archive_size):
    fit, dmat = _spea2_fitness(pool)
    nondom = [i for i in range(len(pool)) if fit[i] < 1.0]
    if len(nondom) < archive_size:
        order = np.argsort(fit)
        chosen = list(order[:archive_size])
    elif len(nondom) > archive_size:
        chosen = _spea2_truncate(nondom, dmat, archive_size)
    else:
        chosen = nondom
    return [pool[i] for i in chosen], fit[chosen]


def spea2(
    city,
    lib,
    seed=0,
    budget=4000,
    population=64,
    archive_size=64,
    crossover_probability=0.9,
    mutation_probability=0.4,
    smoothing=False,
):
    """Canonical SPEA2 with constraint domination and shared dual-layer operators."""
    t0 = time.perf_counter()
    rng = np.random.default_rng(seed)
    ev = TrackedEvaluator(city, lib, budget)
    n = len(city.points) - 1

    pop = []
    target = min(population, max(1, budget // (2 if smoothing else 1)))
    for _ in range(target):
        if ev.count >= budget:
            break
        order = rng.permutation(np.arange(1, n + 1)).tolist()
        c = random_choices(order, lib, rng)
        pop.append(ev.evaluate(order, c, smoothing=False))
        if smoothing and ev.count < budget:
            pop.append(ev.evaluate(order, c, smoothing=True))

    arc, arc_fit = _spea2_environmental_selection(pop, min(archive_size, len(pop)))
    generation = 0
    while ev.count < budget:
        def tournament():
            a, b = rng.integers(len(arc), size=2)
            return arc[a] if arc_fit[a] <= arc_fit[b] else arc[b]

        children = []
        for _ in range(population):
            if ev.count >= budget:
                break
            pa, pb = tournament(), tournament()
            order, c = reproduce(pa, pb, lib, rng, crossover_probability, mutation_probability)
            children.append(ev.evaluate(order, c, smoothing=False))
            if smoothing and ev.count < budget:
                children.append(ev.evaluate(order, c, smoothing=True))

        pool = arc + children
        arc, arc_fit = _spea2_environmental_selection(pool, archive_size)
        generation += 1

    return dict(
        version='phase6-spea2-1.0',
        solutions=archive(ev.pareto),
        evaluations=ev.count,
        seconds=time.perf_counter() - t0,
        feasibility_rate=sum(p['violation'] == 0 for p in ev.all) / max(1, ev.count),
        task_completion_rate=sum(p['checks']['tasks'] for p in ev.all) / max(1, ev.count),
        first_feasible_eval=ev.first_feasible_eval,
        history=ev.history,
        counters=ev.counters(),
        generations=generation,
        population_size=population,
    )
