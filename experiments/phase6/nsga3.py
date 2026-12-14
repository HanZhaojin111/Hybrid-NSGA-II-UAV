"""NSGA-III (Deb & Jain, 2014) adapted for discrete dual-layer UAV routing with constraint domination."""
import time
import numpy as np
from backend.optimization.pareto import fronts, archive
from experiments.phase6.common import TrackedEvaluator, das_dennis, random_choices, reproduce


def _normalize_objectives(F):
    """NSGA-III hyperplane normalization with safe fallback when extreme matrix is singular."""
    ideal = F.min(axis=0)
    Fp = F - ideal
    m = F.shape[1]
    extremes = np.zeros((m, m), dtype=float)
    for j in range(m):
        w = np.full(m, 1e-6)
        w[j] = 1.0
        asf = np.max(Fp / w, axis=1)
        extremes[j] = Fp[int(np.argmin(asf))]
    try:
        if np.linalg.cond(extremes) < 1e10:
            coeff = np.linalg.solve(extremes, np.ones(m))
            intercepts = 1.0 / np.where(np.abs(coeff) > 1e-12, coeff, np.nan)
            if np.all(np.isfinite(intercepts)) and np.all(intercepts > 1e-9):
                return Fp / intercepts
    except np.linalg.LinAlgError:
        pass
    max_vals = Fp.max(axis=0)
    max_vals = np.where(max_vals > 1e-12, max_vals, 1.0)
    return Fp / max_vals


def _associate(Fn, ref_dirs):
    """Associate each normalized point to nearest reference line by perpendicular distance."""
    # ref_dirs unit norm
    norms = np.linalg.norm(ref_dirs, axis=1, keepdims=True)
    u = ref_dirs / np.maximum(norms, 1e-12)
    # proj[i, k] = dot(Fn[i], u[k])
    proj = Fn @ u.T
    # d_perp^2 = ||Fn[i]||^2 - proj[i,k]^2
    f_sq = np.sum(Fn ** 2, axis=1, keepdims=True)
    d_sq = np.maximum(0.0, f_sq - proj ** 2)
    d_perp = np.sqrt(d_sq)
    nearest_ref = np.argmin(d_perp, axis=1)
    nearest_dist = d_perp[np.arange(len(Fn)), nearest_ref]
    return nearest_ref, nearest_dist


def _nsga3_survivors(items, n_keep, ref_dirs, rng):
    F = np.array([x['f'] for x in items], dtype=float)
    v = [x['violation'] for x in items]
    fr_list = fronts(F, v)
    selected = []
    last_front = []
    for fr in fr_list:
        if len(selected) + len(fr) <= n_keep:
            selected.extend(fr)
        else:
            last_front = list(fr)
            break
    if len(selected) == n_keep or not last_front:
        return [items[i] for i in selected[:n_keep]]

    combined_idx = selected + last_front
    Fn = _normalize_objectives(F[combined_idx])
    ref_idx, ref_dist = _associate(Fn, ref_dirs)

    n_sel = len(selected)
    niche_count = np.zeros(len(ref_dirs), dtype=int)
    for k in range(n_sel):
        niche_count[ref_idx[k]] += 1

    # Candidates in last_front mapped to local indices [n_sel .. len(combined_idx)-1]
    remaining = set(range(n_sel, len(combined_idx)))
    active_refs = np.ones(len(ref_dirs), dtype=bool)

    while len(selected) < n_keep and remaining:
        avail_refs = np.where(active_refs)[0]
        if not len(avail_refs):
            # Fallback if all refs deactivated
            for loc in list(remaining):
                selected.append(combined_idx[loc])
                if len(selected) == n_keep:
                    break
            break
        min_count = niche_count[avail_refs].min()
        min_refs = avail_refs[niche_count[avail_refs] == min_count]
        j_bar = int(rng.choice(min_refs))
        cands = [loc for loc in remaining if ref_idx[loc] == j_bar]
        if not cands:
            active_refs[j_bar] = False
            continue
        if niche_count[j_bar] == 0:
            chosen = min(cands, key=lambda loc: ref_dist[loc])
        else:
            chosen = int(rng.choice(cands))
        selected.append(combined_idx[chosen])
        remaining.remove(chosen)
        niche_count[j_bar] += 1

    return [items[i] for i in selected[:n_keep]]


def nsga3(
    city,
    lib,
    seed=0,
    budget=4000,
    divisions=10,
    crossover_probability=0.9,
    mutation_probability=0.4,
    smoothing=False,
):
    """Canonical NSGA-III with Das-Dennis reference directions and shared dual-layer operators."""
    t0 = time.perf_counter()
    rng = np.random.default_rng(seed)
    ev = TrackedEvaluator(city, lib, budget)
    n = len(city.points) - 1

    ref_dirs = das_dennis(3, divisions)  # 66 reference points
    pop_size = len(ref_dirs)

    initial = []
    target = min(pop_size, max(1, budget // (2 if smoothing else 1)))
    for _ in range(target):
        if ev.count >= budget:
            break
        order = rng.permutation(np.arange(1, n + 1)).tolist()
        c = random_choices(order, lib, rng)
        initial.append(ev.evaluate(order, c, smoothing=False))
        if smoothing and ev.count < budget:
            initial.append(ev.evaluate(order, c, smoothing=True))
    pop = _nsga3_survivors(initial, min(pop_size, len(initial)), ref_dirs, rng)

    generation = 0
    while ev.count < budget:
        F = np.array([p['f'] for p in pop], dtype=float)
        rank = np.zeros(len(pop), dtype=int)
        for r, fr in enumerate(fronts(F, [p['violation'] for p in pop])):
            rank[fr] = r

        def tournament():
            a, b = rng.integers(len(pop), size=2)
            if pop[a]['violation'] != pop[b]['violation']:
                return pop[a] if pop[a]['violation'] < pop[b]['violation'] else pop[b]
            if rank[a] != rank[b]:
                return pop[a] if rank[a] < rank[b] else pop[b]
            return pop[a] if rng.random() < 0.5 else pop[b]

        children = []
        for _ in range(len(pop)):
            if ev.count >= budget:
                break
            pa, pb = tournament(), tournament()
            order, c = reproduce(pa, pb, lib, rng, crossover_probability, mutation_probability)
            children.append(ev.evaluate(order, c, smoothing=False))
            if smoothing and ev.count < budget:
                children.append(ev.evaluate(order, c, smoothing=True))
        pop = _nsga3_survivors(pop + children, pop_size, ref_dirs, rng)
        generation += 1

    return dict(
        version='phase6-nsga3-1.0',
        solutions=archive(ev.pareto),
        evaluations=ev.count,
        seconds=time.perf_counter() - t0,
        feasibility_rate=sum(p['violation'] == 0 for p in ev.all) / max(1, ev.count),
        task_completion_rate=sum(p['checks']['tasks'] for p in ev.all) / max(1, ev.count),
        first_feasible_eval=ev.first_feasible_eval,
        history=ev.history,
        counters=ev.counters(),
        generations=generation,
        population_size=pop_size,
    )
