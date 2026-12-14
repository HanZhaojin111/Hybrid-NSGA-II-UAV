"""Independent route, budget, non-dominance, and frozen-file integrity audit for Phase 6."""
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
import numpy as np
from backend.optimization.artifacts import ROOT, read_json, write_json, file_hash
from backend.optimization.pareto import fronts
from scripts.run_phase3 import load_map as load_phase3_map
from scripts.phase3_support import IndependentRouteAudit
from experiments.phase6.common import PHASE6_OUT
from experiments.phase6.runner import load_or_build_unseen_map


def verify_frozen_baseline():
    base = read_json(PHASE6_OUT / 'audit/frozen_baseline_hashes.json')
    mismatches = []
    for rel, expected in base['hashes'].items():
        p = ROOT / rel
        if not p.exists():
            mismatches.append(dict(file=rel, error='missing'))
        else:
            actual = file_hash(p)
            if actual != expected:
                mismatches.append(dict(file=rel, expected=expected, actual=actual))
    return dict(checked=len(base['hashes']), mismatches=mismatches, intact=len(mismatches) == 0)


def _audit_map_group(args):
    map_id, unseen_spec, job_files = args
    if unseen_spec:
        city, _, _, _ = load_or_build_unseen_map(unseen_spec['env'], unseen_spec['seed'], unseen_spec['tasks'], unseen_spec['battery'])
    else:
        city, _, _ = load_phase3_map(map_id)
    auditor = IndependentRouteAudit(city)

    jobs_ok = 0
    jobs_no_feas = 0
    jobs_failed = 0
    sols_checked = 0
    sols_failed = 0
    budget_errors = 0
    nondom_errors = 0
    max_obj_err = 0.0
    min_clearance = float('inf')
    failures = []
    seen_sol = set()

    for jf in job_files:
        payload = read_json(jf)
        s = payload['summary']
        if s['status'] == 'failed':
            jobs_failed += 1
            failures.append(dict(job_id=s['job_id'], stage=s['stage'], method=s['method'], reason=s.get('error')))
            continue
        if s['status'] == 'no_feasible_solution':
            jobs_no_feas += 1
        else:
            jobs_ok += 1

        c = payload['config']
        r = payload['result']
        if r['evaluations'] != c['budget'] or r['counters']['logical_evaluations'] != c['budget']:
            budget_errors += 1
            failures.append(dict(job_id=s['job_id'], reason=f"budget_mismatch:{r['evaluations']}!={c['budget']}"))

        sols = r['solutions']
        if len(sols) > 1:
            F = np.array([x['f'] for x in sols], float)
            if len(fronts(F, [0] * len(sols))[0]) != len(sols):
                nondom_errors += 1
                failures.append(dict(job_id=s['job_id'], reason='dominated_solution_in_archive'))

        for sol in sols:
            key = (tuple(sol['order']), tuple(np.round(sol['f'], 8)), len(sol['path']))
            if key in seen_sol:
                continue
            seen_sol.add(key)
            sols_checked += 1
            chk = auditor.evaluate(sol)
            max_obj_err = max(max_obj_err, chk['objective_max_error'])
            min_clearance = min(min_clearance, chk['min_clearance_m'])
            if not chk['passed']:
                sols_failed += 1
                failures.append(dict(job_id=s['job_id'], method=s['method'], checks=chk['checks']))

    return dict(
        map_id=map_id,
        jobs_checked=len(job_files),
        jobs_ok=jobs_ok,
        jobs_no_feas=jobs_no_feas,
        jobs_failed=jobs_failed,
        unique_solutions_checked=sols_checked,
        solutions_failed=sols_failed,
        budget_errors=budget_errors,
        nondom_errors=nondom_errors,
        max_obj_err=max_obj_err,
        min_clearance=min_clearance if np.isfinite(min_clearance) else None,
        failures=failures[:20],
    )


def main(workers=16):
    t0 = time.perf_counter()
    frozen_check = verify_frozen_baseline()
    print(f"[Audit] Frozen baseline intact={frozen_check['intact']} ({frozen_check['checked']} files)", flush=True)

    subdirs = ['modern_baselines', 'representation_matching', 'external_reference', 'ablation', 'encoding_comparison', 'battery_constraints']
    groups = {}
    stage_counts = Counter()
    for sd in subdirs:
        jdir = PHASE6_OUT / sd / 'jobs'
        if not jdir.exists():
            continue
        for jf in sorted(jdir.glob('*.json.gz')):
            meta_side = read_json(str(jf) + '.sha256.json')
            # Read lightweight config map_id
            payload = read_json(jf)
            c = payload['config']
            stage_counts[c['stage']] += 1
            key = c['map_id']
            if key not in groups:
                groups[key] = (c['unseen'], [])
            groups[key][1].append(str(jf))

    tasks = [(mid, u, files) for mid, (u, files) in groups.items()]
    print(f"[Audit] Auditing {sum(stage_counts.values())} jobs across {len(tasks)} maps with {workers} workers...", flush=True)

    results = []
    with ProcessPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(_audit_map_group, t) for t in tasks]
        for fut in as_completed(futs):
            results.append(fut.result())

    tot_jobs = sum(r['jobs_checked'] for r in results)
    tot_ok = sum(r['jobs_ok'] for r in results)
    tot_nofeas = sum(r['jobs_no_feas'] for r in results)
    tot_fail = sum(r['jobs_failed'] for r in results)
    tot_sols = sum(r['unique_solutions_checked'] for r in results)
    tot_sol_fail = sum(r['solutions_failed'] for r in results)
    tot_bud_err = sum(r['budget_errors'] for r in results)
    tot_nd_err = sum(r['nondom_errors'] for r in results)
    max_err = max((r['max_obj_err'] for r in results), default=0.0)
    clears = [r['min_clearance'] for r in results if r['min_clearance'] is not None]
    min_clr = min(clears) if clears else None

    report = dict(
        frozen_integrity=frozen_check,
        jobs_by_stage=dict(stage_counts),
        total_jobs_audited=tot_jobs,
        jobs_success=tot_ok,
        jobs_no_feasible_archive=tot_nofeas,
        jobs_runtime_failed=tot_fail,
        unique_solutions_audited=tot_sols,
        solutions_failed=tot_sol_fail,
        budget_errors=tot_bud_err,
        nondominance_errors=tot_nd_err,
        max_objective_error=max_err,
        min_raw_clearance_m=min_clr,
        audit_seconds=time.perf_counter() - t0,
        passed_all=bool(frozen_check['intact'] and tot_fail == 0 and tot_sol_fail == 0 and tot_bud_err == 0 and tot_nd_err == 0),
        sample_failures=[f for r in results for f in r['failures']][:30],
    )
    write_json(PHASE6_OUT / 'audit/phase6_audit_report.json', report)
    print(f"[Audit] DONE in {report['audit_seconds']:.1f}s | jobs={tot_jobs} (ok={tot_ok}, no_feas={tot_nofeas}, fail={tot_fail}) | unique_sols={tot_sols} (fail={tot_sol_fail}) | max_err={max_err:.3e} | min_clr={min_clr:.4f}m | passed={report['passed_all']}", flush=True)


if __name__ == '__main__':
    main()
