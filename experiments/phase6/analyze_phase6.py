"""Comprehensive Phase 6 statistical analysis, external reference front evaluation, and table export."""
import csv
import itertools
from collections import defaultdict
from pathlib import Path
import numpy as np
from scipy.stats import spearmanr

from backend.optimization.artifacts import OUT as PHASE3_OUT, read_json, write_json
from backend.optimization.metrics import hypervolume, indicators
from scripts.phase3_support import nondominated_union
from scripts.statistics_phase3 import describe, holm, rank_test, bootstrap_contrast, bootstrap_blocks, block_evidence, adjust_block_family
from experiments.phase6.common import PHASE6_OUT
from experiments.phase6.runner import get_phase3_formal_maps, BATTERY_TIERS

ENVS = ['Simple', 'Urban', 'Dense', 'Complex Wind']


def _load_stage_jobs(subdir):
    jdir = PHASE6_OUT / subdir / 'jobs'
    if not jdir.exists():
        return []
    out = []
    for jf in sorted(jdir.glob('*.json.gz')):
        out.append(read_json(jf))
    return out


def _load_phase3_formal_jobs():
    m = read_json(PHASE3_OUT / 'manifest.json')
    out = defaultdict(list)
    for rec in m['records']:
        if rec['stage'] != 'formal':
            continue
        p = PHASE3_OUT / 'raw_data/jobs' / f"{rec['job_id']}.json.gz"
        if p.exists():
            payload = read_json(p)
            out[(rec['map_id'], rec['method'])].append(payload)
    return out


def _compute_scale_and_ref(sol_groups):
    pts = [s['f'] for g in sol_groups for s in g if s.get('violation', 0) == 0]
    if not pts:
        return np.zeros(3), np.ones(3), np.empty((0, 3))
    F = np.asarray(pts, float)
    lo = F.min(axis=0)
    span = np.ptp(F, axis=0)
    span = np.where(span > 1e-12, span, 1.0)
    nd = nondominated_union([s for g in sol_groups for s in g if s.get('violation', 0) == 0])
    ref = np.array([s['f'] for s in nd], float) if nd else np.empty((0, 3))
    return lo, span, ref


def _run_paired_suite(map_records, pairs_spec, metric, scope='all'):
    rows = []
    sign = 1.0 if metric == 'hv' else -1.0
    for left, right in pairs_spec:
        pairs = []
        diffs = []
        rels = []
        mids = []
        for mr in map_records:
            if scope != 'all' and mr['env'] != scope:
                continue
            a = [v for v in mr['metrics'][left][metric] if v is not None]
            b = [v for v in mr['metrics'][right][metric] if v is not None]
            if not a or not b:
                continue
            la, lb = float(np.mean(a)), float(np.mean(b))
            diff = sign * (la - lb)
            diffs.append(diff)
            rels.append(float(diff / abs(lb)) if abs(lb) >= 1e-8 else None)
            pairs.append(dict(environment=mr['env'], block=mr['map_seed'], arrays=[a, b]))
            mids.append(dict(map_id=mr['map_id'], env=mr['env'], block=mr['map_seed'], diff=diff, left_mean=la, right_mean=lb))
        left_grand = float(np.mean([x['left_mean'] for x in mids])) if mids else None
        right_grand = float(np.mean([x['right_mean'] for x in mids])) if mids else None
        ratio_impr = float(sign * (left_grand - right_grand) / abs(right_grand)) if (mids and abs(right_grand) >= 1e-8) else None
        row = dict(
            left=left, right=right, metric=metric, scope=scope, maps=len(pairs),
            left_mean=left_grand, right_mean=right_grand,
            mean_abs_improvement=float(np.mean(diffs)) if diffs else None,
            median_abs_improvement=float(np.median(diffs)) if diffs else None,
            ratio_of_means_improvement=ratio_impr,
            map_ci95=bootstrap_contrast(pairs, [sign, -sign]) if pairs else None,
            **rank_test(diffs),
            generator_block_ci95=bootstrap_blocks(pairs, [sign, -sign]) if pairs else None,
            generator_block_test=block_evidence(diffs, [p['block'] for p in pairs]) if pairs else None,
            map_differences=mids,
        )
        rows.append(row)
    rows = holm(rows)
    rows = adjust_block_family(rows)
    return rows


def _write_csv(path, fieldnames, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, '') for k in fieldnames})


def main():
    print('[Analyze] Loading Phase 3 frozen formal jobs & Phase 6 jobs...', flush=True)
    formal_maps = get_phase3_formal_maps()
    p3_jobs = _load_phase3_formal_jobs()

    e1_jobs = _load_stage_jobs('modern_baselines')
    e2_jobs = _load_stage_jobs('representation_matching')
    e3_jobs = _load_stage_jobs('external_reference')
    e4_jobs = _load_stage_jobs('ablation')
    e5_jobs = _load_stage_jobs('encoding_comparison')
    e6_jobs = _load_stage_jobs('battery_constraints')

    # Group by (map_id, method)
    by_mm = defaultdict(list)
    for (mid, m), lst in p3_jobs.items():
        by_mm[(mid, m)].extend(lst)
    for lst in (e1_jobs, e2_jobs, e3_jobs, e5_jobs):
        for p in lst:
            by_mm[(p['config']['map_id'], p['config']['method'])].append(p)
    e4_by_mm = defaultdict(list)
    for p in e4_jobs:
        e4_by_mm[(p['config']['map_id'], p['config']['method'])].append(p)

    # =========================================================================
    # 1. E3: External 20k-eval Reference Fronts (Finite vs Smoothed)
    # =========================================================================
    ext_fin_methods = ['EXT_FIN_M4', 'EXT_FIN_MOEAD', 'EXT_FIN_NSGA3', 'EXT_FIN_SPEA2']
    ext_sm_methods = ['EXT_SM_M4S', 'EXT_SM_M5', 'EXT_SM_MOEADS', 'EXT_SM_NSGA3S']
    ext_refs = {}
    e3_summary_rows = []

    for mid, spec in formal_maps:
        fin_sols = [s for m in ext_fin_methods for p in by_mm[(mid, m)] for s in p['result']['solutions']]
        sm_sols = [s for m in ext_sm_methods for p in by_mm[(mid, m)] for s in p['result']['solutions']]
        nd_fin = nondominated_union(fin_sols)
        nd_sm = nondominated_union(sm_sols)
        nd_both = nondominated_union(fin_sols + sm_sols)

        # Contributor counts
        def _contrib(methods, nd_set):
            nd_keys = {tuple(np.round(s['f'], 8)) for s in nd_set}
            out = {}
            for m in methods:
                m_keys = {tuple(np.round(s['f'], 8)) for p in by_mm[(mid, m)] for s in p['result']['solutions']}
                out[m] = len(nd_keys & m_keys)
            return out

        ext_refs[mid] = dict(
            finite_ref=np.array([s['f'] for s in nd_fin], float),
            smooth_ref=np.array([s['f'] for s in nd_sm], float),
            combined_ref=np.array([s['f'] for s in nd_both], float),
            finite_size=len(nd_fin),
            smooth_size=len(nd_sm),
            contrib_finite=_contrib(ext_fin_methods, nd_fin),
            contrib_smooth=_contrib(ext_sm_methods, nd_sm),
        )
        e3_summary_rows.append(dict(
            map_id=mid, env=spec['environment'], map_seed=spec['map_seed'],
            finite_ref_size=len(nd_fin), smooth_ref_size=len(nd_sm),
            **ext_refs[mid]['contrib_finite'], **ext_refs[mid]['contrib_smooth']
        ))

    write_json(PHASE6_OUT / 'external_reference/external_reference_summary.json', dict(maps=e3_summary_rows))

    # =========================================================================
    # 2. E1 + E2 + E3 Main & Representation-Matched Evaluation (40 maps)
    # =========================================================================
    all_main_methods = ['M3', 'M4', 'M5', 'MOEAD', 'NSGA3', 'SPEA2', 'M4-S', 'M5-NoS', 'MOEAD-S', 'NSGA3-S']
    finite_methods = ['M4', 'MOEAD', 'NSGA3', 'SPEA2', 'M5-NoS', 'ENC1_Dist', 'ENC2_Bal']

    # Extended-space map records (normalized across all_main_methods + smooth_ref)
    ext_map_records = []
    fin_map_records = []
    convergence_curves = defaultdict(lambda: defaultdict(list))  # method -> eval_pt -> list of map means

    for mid, spec in formal_maps:
        # --- Extended-space normalization & internal vs external IGD ---
        sol_groups_ext = [p['result']['solutions'] for m in all_main_methods for p in by_mm[(mid, m)]]
        lo_e, span_e, int_ref_e = _compute_scale_and_ref(sol_groups_ext)
        ext_ref_e = ext_refs[mid]['combined_ref']
        # Ensure lo/span also covers external ref
        all_pts_e = np.vstack([int_ref_e, ext_ref_e]) if len(ext_ref_e) else int_ref_e
        lo_e = np.minimum(lo_e, all_pts_e.min(axis=0))
        hi_e = np.maximum(lo_e + span_e, all_pts_e.max(axis=0))
        span_e = np.where((hi_e - lo_e) > 1e-12, hi_e - lo_e, 1.0)

        m_metrics = {}
        for m in all_main_methods:
            hvs, igd_ext, igd_int, opt_s, e2e_s, psize, feas = [], [], [], [], [], [], []
            conv_seed = defaultdict(list)
            for p in by_mm[(mid, m)]:
                sols = p['result']['solutions']
                ind_ext = indicators(sols, ext_ref_e, lo_e, span_e)
                ind_int = indicators(sols, int_ref_e, lo_e, span_e)
                hvs.append(ind_ext['hv'])
                igd_ext.append(ind_ext['igd'])
                igd_int.append(ind_int['igd'])
                opt_s.append(p['summary']['optimization_seconds'])
                e2e_s.append(p['summary']['end_to_end_seconds'])
                psize.append(p['summary']['pareto_size'])
                feas.append(p['summary']['feasibility_rate'])
                for h in p['result'].get('history', []):
                    ev_pt = h['evaluations']
                    if ev_pt % 400 == 0 or ev_pt in (100, 200, 500, 1000, 2000, 4000):
                        hf = [dict(f=fv, violation=0) for fv in h['front']]
                        conv_seed[ev_pt].append(indicators(hf, ext_ref_e, lo_e, span_e)['hv'])
            for ev_pt, vals in conv_seed.items():
                convergence_curves[m][ev_pt].append(float(np.mean(vals)))
            m_metrics[m] = dict(hv=hvs, igd=igd_ext, igd_internal=igd_int, opt_s=opt_s, e2e_s=e2e_s, pareto_size=psize, feas=feas)
        ext_map_records.append(dict(map_id=mid, env=spec['environment'], map_seed=spec['map_seed'], metrics=m_metrics))

        # --- Finite-space normalization (for E1 pure finite & E5 encoding) ---
        sol_groups_fin = [p['result']['solutions'] for m in finite_methods for p in by_mm[(mid, m)]]
        lo_f, span_f, int_ref_f = _compute_scale_and_ref(sol_groups_fin)
        ext_ref_f = ext_refs[mid]['finite_ref']
        all_pts_f = np.vstack([int_ref_f, ext_ref_f]) if len(ext_ref_f) else int_ref_f
        lo_f = np.minimum(lo_f, all_pts_f.min(axis=0))
        hi_f = np.maximum(lo_f + span_f, all_pts_f.max(axis=0))
        span_f = np.where((hi_f - lo_f) > 1e-12, hi_f - lo_f, 1.0)

        f_metrics = {}
        for m in finite_methods:
            hvs, igd_ext, igd_int, opt_s, psize = [], [], [], [], []
            for p in by_mm[(mid, m)]:
                sols = p['result']['solutions']
                ind_ext = indicators(sols, ext_ref_f, lo_f, span_f)
                ind_int = indicators(sols, int_ref_f, lo_f, span_f)
                hvs.append(ind_ext['hv'])
                igd_ext.append(ind_ext['igd'])
                igd_int.append(ind_int['igd'])
                opt_s.append(p['summary']['optimization_seconds'])
                psize.append(p['summary']['pareto_size'])
            f_metrics[m] = dict(hv=hvs, igd=igd_ext, igd_internal=igd_int, opt_s=opt_s, pareto_size=psize)
        fin_map_records.append(dict(map_id=mid, env=spec['environment'], map_seed=spec['map_seed'], metrics=f_metrics))

    # Descriptive summaries for Extended & Finite suites
    def _summarize_suite(records, methods):
        rows = []
        for scope in ['all'] + ENVS:
            sub = [r for r in records if scope == 'all' or r['env'] == scope]
            for m in methods:
                hv_m = [float(np.mean(r['metrics'][m]['hv'])) for r in sub]
                igd_m = [float(np.mean([v for v in r['metrics'][m]['igd'] if v is not None])) for r in sub]
                igd_i = [float(np.mean([v for v in r['metrics'][m]['igd_internal'] if v is not None])) for r in sub]
                opt_m = [float(np.mean(r['metrics'][m]['opt_s'])) for r in sub]
                ps_m = [float(np.mean(r['metrics'][m]['pareto_size'])) for r in sub]
                d_hv, d_igd, d_igdi, d_opt, d_ps = describe(hv_m), describe(igd_m), describe(igd_i), describe(opt_m), describe(ps_m)
                rows.append(dict(
                    scope=scope, method=m, maps=len(sub),
                    hv_mean=round(d_hv['mean'], 4), hv_sd=round(d_hv['std'], 4), hv_median=round(d_hv['median'], 4), hv_iqr=round(d_hv['iqr'], 4),
                    igd_ext_mean=round(d_igd['mean'], 4), igd_ext_sd=round(d_igd['std'], 4), igd_ext_median=round(d_igd['median'], 4),
                    igd_int_mean=round(d_igdi['mean'], 4), igd_int_sd=round(d_igdi['std'], 4),
                    opt_s_mean=round(d_opt['mean'], 3), pareto_size_mean=round(d_ps['mean'], 2),
                ))
        return rows

    ext_desc = _summarize_suite(ext_map_records, all_main_methods)
    fin_desc = _summarize_suite(fin_map_records, finite_methods)

    # Pre-registered Paired Comparison Families
    e1_pairs = [('M5', 'MOEAD'), ('M5', 'NSGA3'), ('M5', 'SPEA2'), ('M5', 'M4'), ('M5', 'M3')]
    e2_pairs = [('M5', 'M4-S'), ('M5', 'MOEAD-S'), ('M5', 'NSGA3-S'), ('M5-NoS', 'M4'), ('M4-S', 'M4'), ('MOEAD-S', 'MOEAD'), ('NSGA3-S', 'NSGA3')]
    e5_pairs = [('M4', 'ENC1_Dist'), ('M4', 'ENC2_Bal'), ('ENC2_Bal', 'ENC1_Dist')]

    comp_e1 = {met: _run_paired_suite(ext_map_records, e1_pairs, met) for met in ['hv', 'igd']}
    comp_e2 = {met: _run_paired_suite(ext_map_records, e2_pairs, met) for met in ['hv', 'igd']}
    comp_e5 = {met: _run_paired_suite(fin_map_records, e5_pairs, met) for met in ['hv', 'igd']}
    comp_e5_env = {env: {met: _run_paired_suite(fin_map_records, e5_pairs[:2], met, scope=env) for met in ['hv', 'igd']} for env in ENVS}

    # E3 Reference-front sensitivity: Spearman rank correlation of 10 methods' grand mean IGD (ext vs int)
    ext_means = [next(r['igd_ext_mean'] for r in ext_desc if r['scope'] == 'all' and r['method'] == m) for m in all_main_methods]
    int_means = [next(r['igd_int_mean'] for r in ext_desc if r['scope'] == 'all' and r['method'] == m) for m in all_main_methods]
    rho_e3, p_e3 = spearmanr(ext_means, int_means)
    e3_sensitivity = dict(
        methods=all_main_methods, igd_external_20k=ext_means, igd_internal_4k=int_means,
        spearman_rho=float(rho_e3), spearman_p=float(p_e3),
        comp_e1_igd_internal=_run_paired_suite(ext_map_records, e1_pairs, 'igd_internal'),
    )

    # =========================================================================
    # 3. E4: 10-Block (40 Maps) 8-Way Ablation + H/L/S Mechanism Diagnostics
    # =========================================================================
    ab_methods = [f'A{i}' for i in range(8)]
    ab_map_records = []
    diag_agg = defaultdict(lambda: defaultdict(list))

    for mid, spec in formal_maps:
        sol_groups_ab = [p['result']['solutions'] for m in ab_methods for p in e4_by_mm[(mid, m)]]
        lo_a, span_a, ref_a = _compute_scale_and_ref(sol_groups_ab)
        ext_ref_a = ext_refs[mid]['combined_ref']
        all_pts_a = np.vstack([ref_a, ext_ref_a]) if len(ext_ref_a) else ref_a
        lo_a = np.minimum(lo_a, all_pts_a.min(axis=0))
        hi_a = np.maximum(lo_a + span_a, all_pts_a.max(axis=0))
        span_a = np.where((hi_a - lo_a) > 1e-12, hi_a - lo_a, 1.0)

        am = {}
        for m in ab_methods:
            hvs, igds = [], []
            for p in e4_by_mm[(mid, m)]:
                ind = indicators(p['result']['solutions'], ext_ref_a, lo_a, span_a)
                hvs.append(ind['hv'])
                igds.append(ind['igd'])
                d = p['summary'].get('diagnostics') or {}
                if d:
                    hd, ld, sd = d['heuristic'], d['local_search'], d['smoothing']
                    diag_agg[m]['h_ratio'].append(hd['actual_heuristic_ratio'])
                    diag_agg[m]['h_unique'].append(hd['unique_init_chromosomes'])
                    diag_agg[m]['h_init_feas'].append(hd['init_feasible_rate'])
                    diag_agg[m]['h_init_arc'].append(hd['init_archive_size'])
                    diag_agg[m]['l_triggers'].append(ld['triggers'])
                    diag_agg[m]['l_accept_rate'].append(ld['acceptance_rate'])
                    diag_agg[m]['l_arc_impr_rate'].append(ld['archive_improvement_rate'])
                    diag_agg[m]['l_budget_frac'].append(ld['budget_fraction'])
                    diag_agg[m]['s_triggers'].append(sd['triggers'])
                    diag_agg[m]['s_feas_rate'].append(sd['feasible_rate'])
                    diag_agg[m]['s_both_surv_rate'].append(sd['both_survived_rate'])
                    diag_agg[m]['s_budget_frac'].append(sd['budget_fraction'])
                    diag_agg[m]['s_delta_d'].append(sd['delta_distance']['mean'])
                    diag_agg[m]['s_delta_e'].append(sd['delta_energy']['mean'])
                    diag_agg[m]['s_delta_r'].append(sd['delta_risk']['mean'])
                    diag_agg[m]['s_impr_d_frac'].append(sd['delta_distance']['improved_fraction'])
                    diag_agg[m]['s_impr_e_frac'].append(sd['delta_energy']['improved_fraction'])
                    diag_agg[m]['s_impr_r_frac'].append(sd['delta_risk']['improved_fraction'])
            am[m] = dict(hv=hvs, igd=igds)
        ab_map_records.append(dict(map_id=mid, env=spec['environment'], map_seed=spec['map_seed'], metrics=am))

    # 10-block 2^3 factorial effects
    flags = [(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1), (1, 1, 0), (1, 0, 1), (0, 1, 1), (1, 1, 1)]
    ab_factorial = []
    for metric in ['hv', 'igd']:
        family = []
        for k in [1, 2, 3]:
            for bits in itertools.combinations(range(3), k):
                weights = [float(np.prod([2 * f[b] - 1 for b in bits]) * (2 ** k) / 8) for f in flags]
                groups = []
                d_vals = []
                for mr in ab_map_records:
                    arrays = [[v for v in mr['metrics'][f'A{i}'][metric] if v is not None] for i in range(8)]
                    if not all(arrays):
                        continue
                    d_vals.append(float(sum(w * np.mean(x) for w, x in zip(weights, arrays))))
                    groups.append(dict(environment=mr['env'], block=mr['map_seed'], arrays=arrays))
                family.append(dict(
                    metric=metric,
                    mechanism=':'.join(['heuristic', 'local', 'smoothing'][b] for b in bits),
                    effect_order=k,
                    mean_effect=float(np.mean(d_vals)),
                    map_ci95=bootstrap_contrast(groups, weights),
                    maps=len(groups),
                    **rank_test(d_vals),
                    generator_block_ci95=bootstrap_blocks(groups, weights),
                    generator_block_test=block_evidence(d_vals, [g['block'] for g in groups]),
                ))
        family = holm(family)
        family = adjust_block_family(family)
        ab_factorial.extend(family)

    ab_desc = []
    for m in ab_methods:
        hv_m = [float(np.mean(r['metrics'][m]['hv'])) for r in ab_map_records]
        igd_m = [float(np.mean(r['metrics'][m]['igd'])) for r in ab_map_records]
        dh, di = describe(hv_m), describe(igd_m)
        row = dict(combination=m, maps=len(ab_map_records), blocks=10,
                   hv_mean=round(dh['mean'], 4), hv_sd=round(dh['std'], 4), hv_median=round(dh['median'], 4),
                   igd_mean=round(di['mean'], 4), igd_sd=round(di['std'], 4), igd_median=round(di['median'], 4))
        for k_diag, vals in diag_agg[m].items():
            row[k_diag] = round(float(np.mean(vals)), 5)
        ab_desc.append(row)

    ab_matched = {met: _run_paired_suite(ab_map_records, [('A4', 'A0'), ('A7', 'A3'), ('A3', 'A0'), ('A7', 'A4'), ('A5', 'A7'), ('A1', 'A0'), ('A2', 'A0')], met) for met in ['hv', 'igd']}

    # =========================================================================
    # 4. E6: Battery Constraint Stress Analysis (5 unseen maps x 5 tiers x 6 methods)
    # =========================================================================
    e6_by_tm = defaultdict(list)
    for p in e6_jobs:
        tier = p['config']['options']['tier']
        method = p['config']['method']
        e6_by_tm[(tier, method)].append(p['summary'])

    e6_rows = []
    for tier_name, batt in BATTERY_TIERS:
        for method in ['M3', 'M4', 'M5', 'MOEAD', 'NSGA3', 'SPEA2']:
            lst = e6_by_tm[(tier_name, method)]
            n_tot = len(lst)
            n_ok = sum(x['status'] == 'success' for x in lst)
            n_cert = sum(x.get('failure_reason') == 'battery_insufficient_certified' for x in lst)
            n_bud = sum(x.get('failure_reason') == 'algorithm_no_feasible_solution_within_budget' for x in lst)
            ffe = [x['first_feasible_eval'] for x in lst if x.get('first_feasible_eval') is not None]
            margins = [x['battery_margin_Wh'] for x in lst if x.get('battery_margin_Wh') is not None]
            min_es = [x['min_energy_Wh'] for x in lst if x.get('min_energy_Wh') is not None]
            e6_rows.append(dict(
                tier=tier_name, battery_Wh=batt, method=method, runs=n_tot,
                feasible_archive_rate=round(n_ok / max(1, n_tot), 4),
                budget_infeasible_count=n_bud, certified_infeasible_count=n_cert,
                first_feasible_eval_mean=round(float(np.mean(ffe)), 1) if ffe else None,
                min_energy_Wh_mean=round(float(np.mean(min_es)), 3) if min_es else None,
                battery_margin_Wh_mean=round(float(np.mean(margins)), 3) if margins else None,
                mean_eval_feasibility_rate=round(float(np.mean([x['feasibility_rate'] for x in lst])), 4) if lst else 0.0,
            ))

    # =========================================================================
    # 5. Save All Statistics JSONs & Tables CSVs
    # =========================================================================
    stats_dir = PHASE6_OUT / 'statistics'
    tables_dir = PHASE6_OUT / 'tables'

    write_json(stats_dir / 'e1_e2_extended_descriptive.json', ext_desc)
    write_json(stats_dir / 'e1_e5_finite_descriptive.json', fin_desc)
    write_json(stats_dir / 'e1_comparisons.json', comp_e1)
    write_json(stats_dir / 'e2_comparisons.json', comp_e2)
    write_json(stats_dir / 'e3_reference_sensitivity.json', e3_sensitivity)
    write_json(stats_dir / 'e4_ablation_10block.json', dict(descriptive=ab_desc, factorial=ab_factorial, matched=ab_matched))
    write_json(stats_dir / 'e5_encoding_comparisons.json', dict(overall=comp_e5, by_env=comp_e5_env))
    write_json(stats_dir / 'e6_battery_stress.json', e6_rows)
    write_json(stats_dir / 'convergence_curves.json', {m: {str(k): dict(mean=float(np.mean(v)), std=float(np.std(v, ddof=1))) for k, v in sorted(d.items())} for m, d in convergence_curves.items()})

    # CSV Tables
    _write_csv(tables_dir / 'Phase6_Table01_Main_And_Matched_Quality.csv',
               ['scope', 'method', 'maps', 'hv_mean', 'hv_sd', 'hv_median', 'hv_iqr', 'igd_ext_mean', 'igd_ext_sd', 'igd_int_mean', 'opt_s_mean', 'pareto_size_mean'],
               ext_desc)
    _write_csv(tables_dir / 'Phase6_Table02_Finite_And_Encoding_Quality.csv',
               ['scope', 'method', 'maps', 'hv_mean', 'hv_sd', 'hv_median', 'hv_iqr', 'igd_ext_mean', 'igd_ext_sd', 'opt_s_mean', 'pareto_size_mean'],
               fin_desc)

    def _flat_comp(comp_dict, tag):
        out = []
        for met, rows in comp_dict.items():
            for r in rows:
                out.append(dict(
                    family=tag, left=r['left'], right=r['right'], metric=met, maps=r['maps'],
                    left_mean=round(r['left_mean'], 4), right_mean=round(r['right_mean'], 4),
                    abs_impr=round(r['mean_abs_improvement'], 4),
                    ratio_impr_pct=round(100 * r['ratio_of_means_improvement'], 2) if r['ratio_of_means_improvement'] is not None else '',
                    blk_ci_lo=round(r['generator_block_ci95'][0], 4), blk_ci_hi=round(r['generator_block_ci95'][1], 4),
                    map_p_holm=f"{r['p_holm']:.4g}", blk_p_holm=f"{r['generator_block_p_holm']:.6f}",
                    blk_rank_biserial=round(r['generator_block_test']['rank_biserial'], 3),
                    wtl=f"{r['wins']}/{r['ties']}/{r['losses']}",
                    robust_sig_05=r['robust_significant_05'],
                ))
        return out

    all_inf_rows = _flat_comp(comp_e1, 'E1_Modern_MOEA') + _flat_comp(comp_e2, 'E2_Rep_Matched') + _flat_comp(comp_e5, 'E5_Encoding')
    _write_csv(tables_dir / 'Phase6_Table03_Statistical_Inference.csv',
               ['family', 'left', 'right', 'metric', 'maps', 'left_mean', 'right_mean', 'abs_impr', 'ratio_impr_pct', 'blk_ci_lo', 'blk_ci_hi', 'map_p_holm', 'blk_p_holm', 'blk_rank_biserial', 'wtl', 'robust_sig_05'],
               all_inf_rows)

    _write_csv(tables_dir / 'Phase6_Table04_Ablation_10Block_Diagnostics.csv',
               list(ab_desc[0].keys()) if ab_desc else [], ab_desc)

    fact_rows = [dict(
        metric=f['metric'], mechanism=f['mechanism'], order=f['effect_order'],
        mean_effect=round(f['mean_effect'], 4),
        blk_ci_lo=round(f['generator_block_ci95'][0], 4), blk_ci_hi=round(f['generator_block_ci95'][1], 4),
        map_p_holm=f"{f['p_holm']:.4g}", blk_p_holm=f"{f['generator_block_p_holm']:.6f}",
        blk_r=round(f['generator_block_test']['rank_biserial'], 3), robust_sig_05=f['robust_significant_05']
    ) for f in ab_factorial]
    _write_csv(tables_dir / 'Phase6_Table05_Factorial_10Block_Effects.csv',
               ['metric', 'mechanism', 'order', 'mean_effect', 'blk_ci_lo', 'blk_ci_hi', 'map_p_holm', 'blk_p_holm', 'blk_r', 'robust_sig_05'],
               fact_rows)

    _write_csv(tables_dir / 'Phase6_Table06_Battery_Stress.csv',
               ['tier', 'battery_Wh', 'method', 'runs', 'feasible_archive_rate', 'budget_infeasible_count', 'certified_infeasible_count', 'first_feasible_eval_mean', 'min_energy_Wh_mean', 'battery_margin_Wh_mean', 'mean_eval_feasibility_rate'],
               e6_rows)

    print('[Analyze] All Phase 6 statistics & tables generated successfully!', flush=True)


if __name__ == '__main__':
    main()
