"""Phase 6 resumable, hash-checked multiprocess experiment runner (E1-E6)."""
import os
for _k in ['OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS']:
    os.environ[_k] = '1'

import argparse
import time
import traceback
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
import numpy as np
import psutil

from backend.environment.city import generate
from backend.algorithms.astar import build_library, WEIGHTS
from backend.algorithms.nsga2 import optimize
from backend.optimization.artifacts import ROOT, OUT as PHASE3_OUT, digest, read_json, write_json, write_checked, checked
from scripts.run_phase3 import load_map as load_phase3_map
from experiments.phase6.common import PHASE6_OUT
from experiments.phase6.moead import moead
from experiments.phase6.nsga3 import nsga3
from experiments.phase6.spea2 import spea2
from experiments.phase6.diagnostics import nsga2_diagnostic, nsga2_single_layer, exact_encoding_audit

FLAGS_8 = [(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1), (1, 1, 0), (1, 0, 1), (0, 1, 1), (1, 1, 1)]
BATTERY_TIERS = [
    ('loose_160Wh', 160.0),
    ('medium_12Wh', 12.0),
    ('tight_8Wh', 8.0),
    ('ultratight_5Wh', 5.0),
    ('certified_1Wh', 1.0),
]

_LOCAL_MAP_CACHE = {}


def get_phase3_formal_maps():
    m = read_json(PHASE3_OUT / 'manifest.json')
    mids = sorted({r['map_id'] for r in m['records'] if r['stage'] == 'formal'})
    return [(mid, m['maps'][mid]) for mid in mids]


def load_or_build_unseen_map(env_name, seed, tasks, battery):
    key = (env_name, seed, tasks, float(battery))
    if key in _LOCAL_MAP_CACHE:
        return _LOCAL_MAP_CACHE[key]
    base_key = (env_name, seed, tasks, 'base')
    if base_key not in _LOCAL_MAP_CACHE:
        t0 = time.perf_counter()
        city_base = generate(env_name, seed=seed, tasks=tasks)
        lib, stats = build_library(city_base, WEIGHTS)
        _LOCAL_MAP_CACHE[base_key] = (city_base, lib, stats['seconds'], time.perf_counter() - t0 - stats['seconds'])
    city_base, lib, pre_s, env_s = _LOCAL_MAP_CACHE[base_key]
    from backend.environment.city import City
    cfg = dict(city_base.config)
    cfg['vehicle'] = dict(cfg['vehicle'], battery_Wh=float(battery))
    city = City(city_base.blocked, city_base.risk, city_base.wind, city_base.points, city_base.raw, cfg,
                cell=city_base.cell, speed=city_base.speed, max_air=city_base.max_air, battery=float(battery),
                p0=city_base.p0, k=city_base.k, turn=city_base.turn, integration_step=city_base.integration_step)
    _LOCAL_MAP_CACHE[key] = (city, lib, pre_s, env_s)
    return city, lib, pre_s, env_s


def build_jobs(stages=None):
    """Construct complete deterministic job list for requested Phase 6 stages."""
    formal_maps = get_phase3_formal_maps()
    jobs = []
    all_stages = set(stages) if stages else {'E1', 'E2', 'E3', 'E4', 'E5', 'E6'}

    def add(stage, subdir, map_id, env, map_seed, method, seed, budget, options=None, unseen=None):
        cfg = dict(stage=stage, map_id=map_id, env=env, map_seed=map_seed, method=method, seed=seed, budget=budget, options=options or {}, unseen=unseen)
        jid = digest(cfg)[:24]
        jobs.append(dict(job_id=jid, stage=stage, subdir=subdir, config=cfg, config_hash=digest(cfg)))

    # E1: Modern 3-obj MOEAs on 40 formal maps x 10 seeds (4000 budget, finite space)
    if 'E1' in all_stages:
        for mid, spec in formal_maps:
            for method in ['MOEAD', 'NSGA3', 'SPEA2']:
                for s in range(1000, 1010):
                    add('E1', 'modern_baselines', mid, spec['environment'], spec['map_seed'], method, s, 4000, dict(smoothing=False))

    # E2: Representation-space matching on 40 formal maps x 10 seeds (4000 budget)
    # M4-S (=A3), M5-NoS (=A4), MOEA/D-S, NSGA-III-S
    if 'E2' in all_stages:
        for mid, spec in formal_maps:
            for method, opts in [
                ('M4-S', dict(heuristic=False, local=False, smoothing=True)),
                ('M5-NoS', dict(heuristic=True, local=True, smoothing=False)),
                ('MOEAD-S', dict(smoothing=True)),
                ('NSGA3-S', dict(smoothing=True)),
            ]:
                for s in range(1000, 1010):
                    add('E2', 'representation_matching', mid, spec['environment'], spec['map_seed'], method, s, 4000, opts)

    # E3: Independent 20,000-eval external reference fronts (finite space & smoothed space)
    if 'E3' in all_stages:
        for mid, spec in formal_maps:
            # Finite-space external pool
            for method, opts in [
                ('EXT_FIN_M4', dict(heuristic=False, local=False, smoothing=False)),
                ('EXT_FIN_MOEAD', dict(smoothing=False)),
                ('EXT_FIN_NSGA3', dict(smoothing=False)),
                ('EXT_FIN_SPEA2', dict(smoothing=False)),
            ]:
                add('E3', 'external_reference', mid, spec['environment'], spec['map_seed'], method, 9901, 20000, opts)
            # Smoothed-space external pool
            for method, opts in [
                ('EXT_SM_M4S', dict(heuristic=False, local=False, smoothing=True)),
                ('EXT_SM_M5', dict(heuristic=True, local=True, smoothing=True)),
                ('EXT_SM_MOEADS', dict(smoothing=True)),
                ('EXT_SM_NSGA3S', dict(smoothing=True)),
            ]:
                add('E3', 'external_reference', mid, spec['environment'], spec['map_seed'], method, 9901, 20000, opts)

    # E4: Expanded 10-block 8-way ablation with full H/L/S diagnostics across ALL 40 formal maps x 10 seeds
    if 'E4' in all_stages:
        for mid, spec in formal_maps:
            for i, (h, l, sm) in enumerate(FLAGS_8):
                for s in range(1000, 1010):
                    add('E4', 'ablation', mid, spec['environment'], spec['map_seed'], f'A{i}', s, 4000,
                        dict(heuristic=bool(h), local=bool(l), smoothing=bool(sm)))

    # E5: Dual-layer vs Single-layer encoding on 40 formal maps x 10 seeds (smoothing OFF)
    if 'E5' in all_stages:
        for mid, spec in formal_maps:
            for method, mode in [('ENC1_Dist', 'distance'), ('ENC2_Bal', 'balanced')]:
                for s in range(1000, 1010):
                    add('E5', 'encoding_comparison', mid, spec['environment'], spec['map_seed'], method, s, 4000, dict(mode=mode))

    # E6: Battery constraint stress suite on 5 unseen Urban maps (seeds 601-605) x 5 tiers x 6 methods x 5 seeds
    if 'E6' in all_stages:
        for mseed in range(601, 606):
            for tier_name, batt in BATTERY_TIERS:
                mid = f'unseen_Urban_{mseed}_n10_{tier_name}'
                for method in ['M3', 'M4', 'M5', 'MOEAD', 'NSGA3', 'SPEA2']:
                    for s in range(1200, 1205):
                        add('E6', 'battery_constraints', mid, 'Urban', mseed, method, s, 2000,
                            dict(tier=tier_name, battery=batt), unseen=dict(env='Urban', seed=mseed, tasks=10, battery=batt))

    return jobs


def job_path(job):
    return PHASE6_OUT / job['subdir'] / 'jobs' / f"{job['job_id']}.json.gz"


def execute_one(job):
    path = job_path(job)
    if checked(path, job['config_hash']):
        return read_json(path)['summary']

    c = job['config']
    t_wall = time.perf_counter()
    try:
        if c['unseen']:
            u = c['unseen']
            city, lib, pre_s, env_s = load_or_build_unseen_map(u['env'], u['seed'], u['tasks'], u['battery'])
        else:
            city, lib, meta = load_phase3_map(c['map_id'])
            pre_s = meta['library_stats']['seconds']
            env_s = meta['environment_seconds']

        m = c['method']
        opts = c['options']
        seed = c['seed']
        budget = c['budget']

        if m in ('MOEAD', 'MOEAD-S', 'EXT_FIN_MOEAD', 'EXT_SM_MOEADS'):
            r = moead(city, lib, seed=seed, budget=budget, smoothing=opts.get('smoothing', False))
        elif m in ('NSGA3', 'NSGA3-S', 'EXT_FIN_NSGA3', 'EXT_SM_NSGA3S'):
            r = nsga3(city, lib, seed=seed, budget=budget, smoothing=opts.get('smoothing', False))
        elif m in ('SPEA2', 'EXT_FIN_SPEA2'):
            r = spea2(city, lib, seed=seed, budget=budget, smoothing=opts.get('smoothing', False))
        elif m == 'M3':
            r = optimize(city, lib, seed=seed, budget=budget, population=64, weighted=True, weighted_seeded=True,
                         crossover_probability=0.7, mutation_probability=0.4)
            r['first_feasible_eval'] = 1 if r['solutions'] else None
        elif m == 'M4':
            r = nsga2_diagnostic(city, lib, seed=seed, budget=budget, population=64, heuristic=False, local=False, smoothing=False)
        elif m == 'M5':
            r = nsga2_diagnostic(city, lib, seed=seed, budget=budget, population=64, heuristic=True, local=True, smoothing=True)
        elif m in ('M4-S', 'M5-NoS', 'EXT_FIN_M4', 'EXT_SM_M4S', 'EXT_SM_M5') or m.startswith('A'):
            r = nsga2_diagnostic(city, lib, seed=seed, budget=budget, population=64,
                                 heuristic=opts.get('heuristic', False), local=opts.get('local', False),
                                 smoothing=opts.get('smoothing', False))
        elif m in ('ENC1_Dist', 'ENC2_Bal'):
            r = nsga2_single_layer(city, lib, mode=opts['mode'], seed=seed, budget=budget, population=64)
        else:
            raise ValueError(f'Unknown Phase 6 method: {m}')

        status = 'success' if r['solutions'] else 'no_feasible_solution'
        d_lb = 2.0 * float(np.max(np.linalg.norm((city.points[1:] - city.points[0]) * city.cell, axis=1)))
        e_lb = float(city.p0 * d_lb / city.speed / 3600.0)
        reason = None if status == 'success' else ('battery_insufficient_certified' if city.battery < e_lb else 'algorithm_no_feasible_solution_within_budget')

        # Strip full paths from E3/E4 non-pareto to keep storage compact; keep exact paths for all Pareto archive solutions
        summary = dict(
            job_id=job['job_id'],
            stage=job['stage'],
            status=status,
            config_hash=job['config_hash'],
            map_id=c['map_id'],
            env=c['env'],
            map_seed=c['map_seed'],
            method=m,
            seed=seed,
            budget=budget,
            evaluations=r['evaluations'],
            optimization_seconds=r['seconds'],
            precompute_seconds=pre_s,
            end_to_end_seconds=env_s + pre_s + r['seconds'],
            feasibility_rate=r['feasibility_rate'],
            task_completion_rate=r['task_completion_rate'],
            first_feasible_eval=r.get('first_feasible_eval'),
            pareto_size=len(r['solutions']),
            failure_reason=reason,
            battery_Wh=float(city.battery),
            battery_energy_lower_bound_Wh=e_lb,
            min_energy_Wh=float(min(s['f'][1] for s in r['solutions'])) if r['solutions'] else None,
            battery_margin_Wh=float(city.battery - min(s['f'][1] for s in r['solutions'])) if r['solutions'] else None,
            diagnostics=r.get('diagnostics'),
            rss_bytes=psutil.Process().memory_info().rss,
        )
        payload = dict(job_id=job['job_id'], config_hash=job['config_hash'], config=c, result=r, summary=summary)
    except Exception as e:
        summary = dict(job_id=job['job_id'], stage=job['stage'], status='failed', config_hash=job['config_hash'],
                       map_id=c['map_id'], env=c['env'], map_seed=c['map_seed'], method=c['method'], seed=c['seed'],
                       error=str(e))
        payload = dict(job_id=job['job_id'], config_hash=job['config_hash'], config=c, summary=summary,
                       error=str(e), traceback=traceback.format_exc())

    payload['worker_wall_seconds'] = time.perf_counter() - t_wall
    write_checked(path, payload)
    return summary


def run_exact_e5():
    """Run small-scale exact enumeration for E5 on 4 unseen n=4 maps (seeds 701-704)."""
    out_file = PHASE6_OUT / 'encoding_comparison' / 'exact_small_scale.json'
    results = []
    for env, seed in [('Simple', 701), ('Urban', 702), ('Dense', 703), ('Complex Wind', 704)]:
        city = generate(env, seed=seed, tasks=4)
        lib, _ = build_library(city, WEIGHTS)
        res = exact_encoding_audit(city, lib)
        res['environment'] = env
        res['map_seed'] = seed
        results.append(res)
    write_json(out_file, dict(maps=results))
    print(f'[E5 Exact] Completed 4 unseen n=4 maps -> {out_file.name}', flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--stages', nargs='+', default=['E1', 'E2', 'E3', 'E5', 'E4', 'E6'])
    ap.add_argument('--workers', type=int, default=16)
    ap.add_argument('--exact-only', action='store_true')
    args = ap.parse_args()

    if args.exact_only:
        run_exact_e5()
        return

    if 'E5' in args.stages:
        run_exact_e5()

    jobs = build_jobs(args.stages)
    manifest_path = PHASE6_OUT / 'protocols' / f"manifest_{'_'.join(args.stages)}.json"
    write_json(manifest_path, dict(stages=args.stages, total_jobs=len(jobs), by_stage=dict(Counter(j['stage'] for j in jobs))))

    pending = [j for j in jobs if not checked(job_path(j), j['config_hash'])]
    print(f"[Phase6] Stages={args.stages} | Total={len(jobs)} | Cached={len(jobs)-len(pending)} | Pending={len(pending)} | Workers={args.workers}", flush=True)

    t0 = time.perf_counter()
    done = 0
    failed = 0
    if pending:
        with ProcessPoolExecutor(max_workers=args.workers) as ex:
            futs = [ex.submit(execute_one, j) for j in pending]
            for fut in as_completed(futs):
                s = fut.result()
                done += 1
                if s['status'] == 'failed':
                    failed += 1
                    print(f"  [FAILED] {s['stage']} {s['method']} {s['map_id']} s={s['seed']}: {s.get('error')}", flush=True)
                if done % 100 == 0 or done == len(pending):
                    elapsed = time.perf_counter() - t0
                    rate = done / max(elapsed, 1e-6)
                    eta = (len(pending) - done) / max(rate, 1e-6)
                    print(f"  Progress: {done}/{len(pending)} ({elapsed:.1f}s, {rate:.2f} jobs/s, ETA {eta:.0f}s, failed={failed})", flush=True)
    print(f"[Phase6] Finished {args.stages} in {time.perf_counter()-t0:.1f}s (failed={failed})", flush=True)


if __name__ == '__main__':
    main()
