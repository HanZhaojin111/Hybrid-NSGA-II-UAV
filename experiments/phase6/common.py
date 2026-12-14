"""Shared utilities, Das-Dennis lattice, common operators, and diagnostic evaluator for Phase 6."""
import itertools
import numpy as np
from backend.optimization.artifacts import ROOT, digest, read_json, write_json, write_checked, checked, file_hash
from backend.algorithms.nsga2 import Evaluator, crossover, mutate, repair, nearest
from backend.algorithms.astar import search, WEIGHTS
from backend.optimization.pareto import fronts, crowding, survivors, archive

PHASE6_OUT = ROOT / 'results/phase6_sci_extensions'


def das_dennis(n_obj=3, divisions=10):
    """Generate uniform Das-Dennis simplex lattice vectors (for m=3, H=10 -> 66 vectors)."""
    pts = []
    for comb in itertools.combinations(range(divisions + n_obj - 1), n_obj - 1):
        prev = -1
        vec = []
        for c in comb:
            vec.append((c - prev - 1) / divisions)
            prev = c
        vec.append((divisions + n_obj - 1 - prev - 1) / divisions)
        pts.append(vec)
    return np.asarray(pts, dtype=float)


def random_choices(order, lib, rng):
    nodes = [0] + list(order) + [0]
    return [int(rng.integers(len(lib[a, b]))) for a, b in zip(nodes[:-1], nodes[1:])]


def reproduce(parent_a, parent_b, lib, rng, crossover_prob=0.9, mutation_prob=0.4):
    """Exact shared dual-layer genetic reproduction identical to frozen nsga2.py:124-130."""
    n = len(parent_a['order'])
    order = crossover(parent_a['order'], parent_b['order'], rng) if rng.random() < crossover_prob else parent_a['order'][:]
    c = np.where(rng.random(n + 1) < 0.5, parent_a['choices'], parent_b['choices']).tolist()
    if rng.random() < mutation_prob:
        order = mutate(order, rng)
    c = repair(order, c, lib)
    if rng.random() < mutation_prob:
        j = int(rng.integers(n + 1))
        nodes = [0] + order + [0]
        c[j] = int(rng.integers(len(lib[nodes[j], nodes[j + 1]])))
    return order, c


def fixed_leg_indices(city, lib, mode='distance'):
    """Return fixed candidate index per directed pair (a, b) for single-layer encoding controls.

    mode='distance': index 0 (WEIGHTS[0] = (1,0,0) in build_library).
    mode='balanced': index matching WEIGHTS[3] = (0.34,0.33,0.33) in lib[a,b].
    """
    mapping = {}
    if mode == 'distance':
        for k in lib:
            mapping[k] = 0
        return mapping
    if mode == 'balanced':
        for (a, b), paths in lib.items():
            if len(paths) == 1:
                mapping[(a, b)] = 0
                continue
            p_bal, _ = search(city, city.points[a], city.points[b], WEIGHTS[3])
            key_bal = tuple(map(tuple, p_bal))
            found = 0
            for idx, p in enumerate(paths):
                if tuple(map(tuple, p)) == key_bal:
                    found = idx
                    break
            mapping[(a, b)] = found
        return mapping
    raise ValueError(f'Unknown fixed leg mode: {mode}')


def fixed_choices(order, leg_map):
    nodes = [0] + list(order) + [0]
    return [int(leg_map[(a, b)]) for a, b in zip(nodes[:-1], nodes[1:])]


class TrackedEvaluator(Evaluator):
    """Exact frozen Evaluator subclass that additionally tracks first feasible evaluation."""
    def __init__(self, city, lib, budget):
        super().__init__(city, lib, budget)
        self.first_feasible_eval = None

    def evaluate(self, order, choices, smoothing=False):
        res = super().evaluate(order, choices, smoothing=smoothing)
        if self.first_feasible_eval is None and res['violation'] == 0:
            self.first_feasible_eval = self.count
        return res
