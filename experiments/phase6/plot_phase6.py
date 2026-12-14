"""Generate 14 publication-grade 300 DPI PNG + vector PDF figures for Phase 6 SCI extensions."""
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from backend.optimization.artifacts import read_json
from experiments.phase6.common import PHASE6_OUT

plt.rcParams.update({
    'font.family': 'DejaVu Sans',
    'font.size': 9.5,
    'axes.titlesize': 10.5,
    'axes.labelsize': 9.5,
    'axes.edgecolor': '#333333',
    'axes.linewidth': 0.8,
    'xtick.labelsize': 8.5,
    'ytick.labelsize': 8.5,
    'legend.fontsize': 8.2,
    'figure.facecolor': 'white',
    'axes.facecolor': 'white',
    'savefig.facecolor': 'white',
    'axes.grid': True,
    'grid.alpha': 0.25,
    'grid.linestyle': '--',
})

COLORS = {
    'M3': '#7f7f7f',
    'M4': '#0072B2',
    'M5': '#D55E00',
    'MOEAD': '#009E73',
    'NSGA3': '#CC79A7',
    'SPEA2': '#E69F00',
    'M4-S': '#56B4E9',
    'M5-NoS': '#8C564B',
    'MOEAD-S': '#2CA02C',
    'NSGA3-S': '#9467BD',
    'ENC1_Dist': '#A6CEE3',
    'ENC2_Bal': '#1F78B4',
}

ENVS = ['Simple', 'Urban', 'Dense', 'Complex Wind']
FIG_DIR = PHASE6_OUT / 'figures'


def _save(fig, name):
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG_DIR / f'{name}.png', dpi=300, bbox_inches='tight')
    fig.savefig(FIG_DIR / f'{name}.pdf', bbox_inches='tight')
    plt.close(fig)


def main():
    sdir = PHASE6_OUT / 'statistics'
    ext_desc = read_json(sdir / 'e1_e2_extended_descriptive.json')
    fin_desc = read_json(sdir / 'e1_e5_finite_descriptive.json')
    comp_e1 = read_json(sdir / 'e1_comparisons.json')
    comp_e2 = read_json(sdir / 'e2_comparisons.json')
    e3_sens = read_json(sdir / 'e3_reference_sensitivity.json')
    e4_data = read_json(sdir / 'e4_ablation_10block.json')
    e5_comp = read_json(sdir / 'e5_encoding_comparisons.json')
    e6_rows = read_json(sdir / 'e6_battery_stress.json')
    conv = read_json(sdir / 'convergence_curves.json')
    e5_exact = read_json(PHASE6_OUT / 'encoding_comparison/exact_small_scale.json')

    def _get(rows, scope, m):
        return next(r for r in rows if r['scope'] == scope and r['method'] == m)

    # 1. Fig01: Modern MOEA Comparison (E1) across 4 environments (HV & IGD_ext)
    fig, axes = plt.subplots(2, 1, figsize=(10, 6.4), sharex=True)
    methods_e1 = ['M3', 'M4', 'MOEAD', 'NSGA3', 'SPEA2', 'M5']
    x = np.arange(len(ENVS))
    w = 0.13
    for i, m in enumerate(methods_e1):
        hvs = [_get(ext_desc, e, m)['hv_mean'] for e in ENVS]
        hve = [_get(ext_desc, e, m)['hv_sd'] for e in ENVS]
        igds = [_get(ext_desc, e, m)['igd_ext_mean'] for e in ENVS]
        igde = [_get(ext_desc, e, m)['igd_ext_sd'] for e in ENVS]
        axes[0].bar(x + (i - 2.5) * w, hvs, w, yerr=hve, capsize=2, label=m, color=COLORS[m], edgecolor='#222', linewidth=0.5)
        axes[1].bar(x + (i - 2.5) * w, igds, w, yerr=igde, capsize=2, label=m, color=COLORS[m], edgecolor='#222', linewidth=0.5)
    axes[0].set_ylabel('Hypervolume (HV, higher is better)')
    axes[0].set_title('E1: Modern 3-Objective MOEA Comparison Across 4 Environments (40 Maps, 4000 Evals)')
    axes[0].legend(ncol=6, loc='upper left', frameon=True)
    axes[1].set_ylabel('External-Front IGD (lower is better)')
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(ENVS)
    fig.tight_layout()
    _save(fig, 'Phase6_Fig01_modern_moea_comparison')

    # 2. Fig02: Representation-Space Matched Comparison (E2)
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.2))
    fin_m = ['M4', 'MOEAD', 'NSGA3', 'SPEA2', 'M5-NoS']
    sm_m = ['M4-S', 'MOEAD-S', 'NSGA3-S', 'M5']
    for ax, met, ylab, title in [
        (axes[0], 'hv_mean', 'Hypervolume (HV)', 'Grand Mean HV: Finite vs. Smoothed Space'),
        (axes[1], 'igd_ext_mean', 'External-Front IGD', 'Grand Mean IGD: Finite vs. Smoothed Space'),
    ]:
        all_m = fin_m + sm_m
        vals = [_get(ext_desc, 'all', m)[met] for m in all_m]
        sds = [_get(ext_desc, 'all', m)[met.replace('mean', 'sd')] for m in all_m]
        cols = [COLORS[m] for m in all_m]
        pos = list(range(len(fin_m))) + [len(fin_m) + 0.6 + k for k in range(len(sm_m))]
        ax.bar(pos, vals, yerr=sds, capsize=3, color=cols, edgecolor='#222', linewidth=0.6)
        ax.axvline(len(fin_m) - 0.2, color='#555', linestyle=':', linewidth=1.2)
        ax.set_xticks(pos)
        ax.set_xticklabels(all_m, rotation=28, ha='right')
        ax.set_ylabel(ylab)
        ax.set_title(title)
    fig.tight_layout()
    _save(fig, 'Phase6_Fig02_representation_matched')

    # 3. Fig03: External 20k vs Internal 4k Reference Front Sensitivity (E3)
    fig, ax = plt.subplots(figsize=(6.5, 4.8))
    ms = e3_sens['methods']
    x_i = e3_sens['igd_internal_4k']
    y_e = e3_sens['igd_external_20k']
    for m, xi, ye in zip(ms, x_i, y_e):
        ax.scatter(xi, ye, s=75, color=COLORS.get(m, '#333'), edgecolor='#111', zorder=4)
        ax.annotate(m, (xi, ye), xytext=(5, 4), textcoords='offset points', fontsize=8.5)
    lim = [0, max(max(x_i), max(y_e)) * 1.12]
    ax.plot(lim, lim, 'k--', alpha=0.5, label='y = x')
    ax.set_xlabel('IGD vs. Internal 4k Empirical Union')
    ax.set_ylabel('IGD vs. Independent 20k External Reference Front')
    ax.set_title(f"E3: Reference-Front Sensitivity (Spearman rho = {e3_sens['spearman_rho']:.3f}, p = {e3_sens['spearman_p']:.2e})")
    ax.legend()
    fig.tight_layout()
    _save(fig, 'Phase6_Fig03_external_reference_sensitivity')

    # 4. Fig04: Dual-Layer vs Single-Layer Encoding Comparison (E5)
    fig, axes = plt.subplots(1, 2, figsize=(10.2, 4.2))
    enc_m = ['ENC1_Dist', 'ENC2_Bal', 'M4']
    enc_lbl = ['Encoding-1 (Fixed Dist)', 'Encoding-2 (Fixed Bal)', 'Encoding-3 (Dual-Layer)']
    x = np.arange(len(ENVS))
    w = 0.24
    for i, (m, lbl) in enumerate(zip(enc_m, enc_lbl)):
        hvs = [_get(fin_desc, e, m)['hv_mean'] for e in ENVS]
        hve = [_get(fin_desc, e, m)['hv_sd'] for e in ENVS]
        igds = [_get(fin_desc, e, m)['igd_ext_mean'] for e in ENVS]
        igde = [_get(fin_desc, e, m)['igd_ext_sd'] for e in ENVS]
        axes[0].bar(x + (i - 1) * w, hvs, w, yerr=hve, capsize=2, label=lbl, color=COLORS[m], edgecolor='#222', linewidth=0.5)
        axes[1].bar(x + (i - 1) * w, igds, w, yerr=igde, capsize=2, label=lbl, color=COLORS[m], edgecolor='#222', linewidth=0.5)
    axes[0].set_title('E5: Finite-Space HV (Smoothing OFF)')
    axes[0].set_ylabel('Hypervolume (HV)')
    axes[0].set_xticks(x); axes[0].set_xticklabels(ENVS)
    axes[0].legend(fontsize=7.8)
    axes[1].set_title('E5: Finite-Space External IGD (Smoothing OFF)')
    axes[1].set_ylabel('External-Front IGD')
    axes[1].set_xticks(x); axes[1].set_xticklabels(ENVS)
    fig.tight_layout()
    _save(fig, 'Phase6_Fig04_dual_vs_single_encoding')

    # 5. Fig05: Exact Small-Scale Finite-Space Front Coverage (E5 Exact, n=4)
    fig, axes = plt.subplots(1, 2, figsize=(10.0, 4.0))
    ex_envs = [m['environment'] for m in e5_exact['maps']]
    x = np.arange(len(ex_envs))
    w = 0.24
    for i, (idx, lbl, col) in enumerate([(0, 'Encoding-1 (Dist)', COLORS['ENC1_Dist']), (1, 'Encoding-2 (Bal)', COLORS['ENC2_Bal']), (2, 'Encoding-3 (Dual)', COLORS['M4'])]):
        hvs = [m['encodings'][idx]['hv'] for m in e5_exact['maps']]
        recs = [m['encodings'][idx]['exact_front_recovery_rate'] * 100 for m in e5_exact['maps']]
        axes[0].bar(x + (i - 1) * w, hvs, w, label=lbl, color=col, edgecolor='#222', linewidth=0.5)
        axes[1].bar(x + (i - 1) * w, recs, w, label=lbl, color=col, edgecolor='#222', linewidth=0.5)
    axes[0].set_title('Exact Finite-Space HV (n=4 Exhaustive Enumeration)')
    axes[0].set_ylabel('Exact HV'); axes[0].set_xticks(x); axes[0].set_xticklabels(ex_envs); axes[0].legend(fontsize=7.8)
    axes[1].set_title('Exact Dual-Layer Pareto Front Recovery (%)')
    axes[1].set_ylabel('Exact Front Points Recovered (%)'); axes[1].set_xticks(x); axes[1].set_xticklabels(ex_envs)
    fig.tight_layout()
    _save(fig, 'Phase6_Fig05_exact_encoding_coverage')

    # 6. Fig06: Expanded 10-Block 8-Way Ablation (E4)
    ab_desc = e4_data['descriptive']
    fig, axes = plt.subplots(1, 2, figsize=(10.2, 4.1))
    labs = [f"{r['combination']}\n({m})" for r, m in zip(ab_desc, ['None','H','L','S','H+L','H+S','L+S','H+L+S'])]
    x = np.arange(len(ab_desc))
    axes[0].bar(x, [r['hv_mean'] for r in ab_desc], yerr=[r['hv_sd'] for r in ab_desc], capsize=3, color='#0072B2', edgecolor='#222')
    axes[0].set_ylabel('Hypervolume (HV)'); axes[0].set_title('E4: 10-Block (40-Map) 8-Way Ablation — HV')
    axes[0].set_xticks(x); axes[0].set_xticklabels(labs, fontsize=7.8)
    axes[1].bar(x, [r['igd_mean'] for r in ab_desc], yerr=[r['igd_sd'] for r in ab_desc], capsize=3, color='#D55E00', edgecolor='#222')
    axes[1].set_ylabel('External-Front IGD'); axes[1].set_title('E4: 10-Block (40-Map) 8-Way Ablation — IGD')
    axes[1].set_xticks(x); axes[1].set_xticklabels(labs, fontsize=7.8)
    fig.tight_layout()
    _save(fig, 'Phase6_Fig06_ablation_10block')

    # 7. Fig07: 10-Block Factorial Main & Interaction Effects (E4)
    fig, axes = plt.subplots(1, 2, figsize=(10.4, 4.3))
    for ax, met, title in [(axes[0], 'hv', 'Factorial Effects on HV (10-Block 95% CI)'), (axes[1], 'igd', 'Factorial Effects on IGD (10-Block 95% CI)')]:
        rows = [f for f in e4_data['factorial'] if f['metric'] == met]
        y = np.arange(len(rows))
        means = [r['mean_effect'] for r in rows]
        lo = [r['mean_effect'] - r['generator_block_ci95'][0] for r in rows]
        hi = [r['generator_block_ci95'][1] - r['mean_effect'] for r in rows]
        cols = ['#009E73' if r['robust_significant_05'] else '#7f7f7f' for r in rows]
        ax.barh(y, means, xerr=[lo, hi], capsize=3, color=cols, edgecolor='#222', height=0.6)
        ax.axvline(0, color='#111', linewidth=1.0)
        ax.set_yticks(y)
        ax.set_yticklabels([r['mechanism'].replace(':', ' x ') for r in rows])
        ax.set_title(title)
        ax.set_xlabel('Effect Size (Green = Block Holm p < 0.05)')
    fig.tight_layout()
    _save(fig, 'Phase6_Fig07_factorial_effects_10block')

    # 8. Fig08: 2-opt Real Acceptance Rate & Budget Consumption (E4 Diagnostics)
    l_rows = [r for r in ab_desc if r['combination'] in ('A2', 'A4', 'A6', 'A7')]
    fig, axes = plt.subplots(1, 2, figsize=(9.4, 3.8))
    xl = np.arange(len(l_rows))
    xlabs = [f"{r['combination']}\n({m})" for r, m in zip(l_rows, ['L', 'H+L', 'L+S', 'H+L+S'])]
    axes[0].bar(xl - 0.18, [r.get('l_accept_rate', 0) * 100 for r in l_rows], 0.35, label='3-Obj Non-Worsening Accept (%)', color='#0072B2', edgecolor='#222')
    axes[0].bar(xl + 0.18, [r.get('l_arc_impr_rate', 0) * 100 for r in l_rows], 0.35, label='External Archive Entry (%)', color='#009E73', edgecolor='#222')
    axes[0].set_ylabel('Rate (% of 2-opt trials)'); axes[0].set_xticks(xl); axes[0].set_xticklabels(xlabs); axes[0].set_title('2-opt Trial Acceptance & Archive Entry Rate'); axes[0].legend(fontsize=7.8)
    axes[1].bar(xl, [r.get('l_budget_frac', 0) * 100 for r in l_rows], 0.5, color='#E69F00', edgecolor='#222')
    axes[1].set_ylabel('Logical Budget Consumed (%)'); axes[1].set_xticks(xl); axes[1].set_xticklabels(xlabs); axes[1].set_title('Logical Budget Spent on 2-opt Proposals')
    fig.tight_layout()
    _save(fig, 'Phase6_Fig08_2opt_diagnostics')

    # 9. Fig09: Path Smoothing Objective Trade-offs (E4 Diagnostics)
    s_rows = [r for r in ab_desc if r['combination'] in ('A3', 'A5', 'A6', 'A7')]
    fig, axes = plt.subplots(1, 2, figsize=(9.8, 3.9))
    xs = np.arange(len(s_rows))
    slabs = [f"{r['combination']}\n({m})" for r, m in zip(s_rows, ['S', 'H+S', 'L+S', 'H+L+S'])]
    axes[0].bar(xs - 0.25, [r.get('s_impr_d_frac', 0) * 100 for r in s_rows], 0.24, label='Distance Improved (%)', color='#0072B2', edgecolor='#222')
    axes[0].bar(xs,        [r.get('s_impr_e_frac', 0) * 100 for r in s_rows], 0.24, label='Energy Improved (%)', color='#009E73', edgecolor='#222')
    axes[0].bar(xs + 0.25, [r.get('s_impr_r_frac', 0) * 100 for r in s_rows], 0.24, label='Risk Improved (%)', color='#D55E00', edgecolor='#222')
    axes[0].set_ylabel('Fraction of Smoothed Offspring Improved (%)'); axes[0].set_xticks(xs); axes[0].set_xticklabels(slabs); axes[0].set_title('Smoothing Improvement Frequency per Objective'); axes[0].legend(fontsize=7.5)
    axes[1].bar(xs - 0.18, [r.get('s_budget_frac', 0) * 100 for r in s_rows], 0.35, label='Budget Consumed (%)', color='#CC79A7', edgecolor='#222')
    axes[1].bar(xs + 0.18, [r.get('s_both_surv_rate', 0) * 100 for r in s_rows], 0.35, label='Dual Survival Rate (%)', color='#56B4E9', edgecolor='#222')
    axes[1].set_ylabel('Percentage (%)'); axes[1].set_xticks(xs); axes[1].set_xticklabels(slabs); axes[1].set_title('Smoothing Budget Share & Dual Survival'); axes[1].legend(fontsize=7.8)
    fig.tight_layout()
    _save(fig, 'Phase6_Fig09_smoothing_diagnostics')

    # 10. Fig10: Encoding Advantage Under Wind Asymmetry (E5 Complex Wind vs Simple)
    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    env_diffs_d = [e5_comp['by_env'][e]['hv'][0]['mean_abs_improvement'] for e in ENVS]
    env_diffs_b = [e5_comp['by_env'][e]['hv'][1]['mean_abs_improvement'] for e in ENVS]
    x = np.arange(len(ENVS))
    ax.bar(x - 0.18, env_diffs_d, 0.34, label='Dual-Layer vs. Encoding-1 (Dist)', color='#0072B2', edgecolor='#222')
    ax.bar(x + 0.18, env_diffs_b, 0.34, label='Dual-Layer vs. Encoding-2 (Bal)', color='#009E73', edgecolor='#222')
    ax.axhline(0, color='#111', linewidth=0.9)
    ax.set_xticks(x); ax.set_xticklabels(ENVS)
    ax.set_ylabel('Mean HV Gain of Dual-Layer Encoding (M4)')
    ax.set_title('E5: Dual-Layer Encoding HV Gain Across Wind & Obstacle Regimes')
    ax.legend()
    fig.tight_layout()
    _save(fig, 'Phase6_Fig10_wind_asymmetry_encoding')

    # 11. Fig11: Battery Constraint Feasibility & First Feasible Evaluation (E6)
    tiers = ['loose_160Wh', 'medium_12Wh', 'tight_8Wh', 'ultratight_5Wh', 'certified_1Wh']
    tier_lbl = ['160 Wh\n(Loose)', '12 Wh\n(Medium)', '8 Wh\n(Tight)', '5 Wh\n(Ultra-Tight)', '1 Wh\n(Certified Inf.)']
    methods_e6 = ['M3', 'M4', 'M5', 'MOEAD', 'NSGA3', 'SPEA2']
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.2))
    x = np.arange(len(tiers))
    for m in methods_e6:
        rates = [next(r['feasible_archive_rate'] * 100 for r in e6_rows if r['tier'] == t and r['method'] == m) for t in tiers]
        axes[0].plot(x, rates, marker='o', linewidth=1.8, label=m, color=COLORS[m])
    axes[0].set_xticks(x); axes[0].set_xticklabels(tier_lbl, fontsize=8.2)
    axes[0].set_ylabel('Feasible Archive Discovery Rate (%)')
    axes[0].set_title('E6: Feasibility Rate Under Progressive Battery Stress')
    axes[0].legend(ncol=2, fontsize=7.8)
    # Right panel: Tight 8 Wh first feasible eval
    t8 = [next(r for r in e6_rows if r['tier'] == 'tight_8Wh' and r['method'] == m) for m in methods_e6]
    vals_ffe = [r['first_feasible_eval_mean'] if r['first_feasible_eval_mean'] is not None else 0 for r in t8]
    axes[1].bar(np.arange(len(methods_e6)), vals_ffe, color=[COLORS[m] for m in methods_e6], edgecolor='#222')
    axes[1].set_xticks(np.arange(len(methods_e6))); axes[1].set_xticklabels(methods_e6)
    axes[1].set_ylabel('Mean First Feasible Evaluation (at 8 Wh)')
    axes[1].set_title('E6: Speed to First Feasible Solution (Tight 8 Wh Tier)')
    fig.tight_layout()
    _save(fig, 'Phase6_Fig11_battery_stress')

    # 12. Fig12: Paired Block-Level Improvements & 95% Bootstrap CIs (E1 + E2)
    fig, axes = plt.subplots(1, 2, figsize=(11.0, 4.8))
    combined_hv = comp_e1['hv'][:3] + comp_e2['hv'][:4]
    combined_igd = comp_e1['igd'][:3] + comp_e2['igd'][:4]
    for ax, rows, title in [(axes[0], combined_hv, 'HV Improvement (10-Block 95% CI)'), (axes[1], combined_igd, 'IGD Improvement (10-Block 95% CI)')]:
        y = np.arange(len(rows))
        means = [r['mean_abs_improvement'] for r in rows]
        lo = [r['mean_abs_improvement'] - r['generator_block_ci95'][0] for r in rows]
        hi = [r['generator_block_ci95'][1] - r['mean_abs_improvement'] for r in rows]
        cols = ['#009E73' if r['robust_significant_05'] else '#7f7f7f' for r in rows]
        ax.barh(y, means, xerr=[lo, hi], capsize=3, color=cols, edgecolor='#222', height=0.58)
        ax.axvline(0, color='#111', linewidth=1.0)
        ax.set_yticks(y)
        ax.set_yticklabels([f"{r['left']} vs {r['right']}" for r in rows])
        ax.set_title(title)
        ax.set_xlabel('Improvement (+ favors left; Green = Block Holm p<0.05)')
    fig.tight_layout()
    _save(fig, 'Phase6_Fig12_paired_block_ci')

    # 13. Fig13: Multi-Algorithm Unsmoothed Convergence Curves (HV vs Logical Evaluations)
    fig, ax = plt.subplots(figsize=(8.2, 4.6))
    for m in ['M4', 'MOEAD', 'NSGA3', 'SPEA2', 'M4-S', 'MOEAD-S', 'NSGA3-S', 'M5']:
        if m not in conv or not conv[m]:
            continue
        pts = sorted((int(k), v['mean']) for k, v in conv[m].items())
        xs_c = [p[0] for p in pts]
        ys_c = [p[1] for p in pts]
        ls = '-' if m in ('M5', 'M4-S', 'MOEAD-S', 'NSGA3-S') else '--'
        ax.plot(xs_c, ys_c, linestyle=ls, marker='o', markersize=3.5, linewidth=1.7, label=m, color=COLORS[m])
    ax.set_xlabel('Logical Evaluations (Unsmoothed Curve)')
    ax.set_ylabel('Mean Hypervolume (HV) Across 40 Maps')
    ax.set_title('Phase 6: Multi-Algorithm Convergence Trajectories (Solid = Smoothed, Dashed = Finite)')
    ax.legend(ncol=2, loc='lower right', frameon=True)
    fig.tight_layout()
    _save(fig, 'Phase6_Fig13_convergence_curves')

    # 14. Fig14: Precomputation vs Optimization Runtime Comparison
    fig, ax = plt.subplots(figsize=(8.6, 4.2))
    rt_m = ['M4', 'MOEAD', 'NSGA3', 'SPEA2', 'M4-S', 'MOEAD-S', 'NSGA3-S', 'M5']
    opt_vals = [_get(ext_desc, 'all', m)['opt_s_mean'] for m in rt_m]
    # Shared mean candidate library precomputation across 40 maps = ~12.30s
    pre_val = 12.301
    x = np.arange(len(rt_m))
    ax.bar(x, [pre_val] * len(rt_m), label='Directed A* Library Precomputation (shared)', color='#BBBBBB', edgecolor='#222')
    ax.bar(x, opt_vals, bottom=[pre_val] * len(rt_m), label='Evolutionary Optimization Time', color=[COLORS[m] for m in rt_m], edgecolor='#222')
    ax.set_xticks(x); ax.set_xticklabels(rt_m, rotation=20)
    ax.set_ylabel('Mean Wall-Clock Time per Run (s)')
    ax.set_title('End-to-End Runtime Breakdown Across 40 Formal Maps (4000 Evals)')
    ax.legend()
    fig.tight_layout()
    _save(fig, 'Phase6_Fig14_runtime_breakdown')

    print(f'[Plot] Generated 14 PNG (300 DPI) + 14 vector PDF figures in {FIG_DIR}', flush=True)


if __name__ == '__main__':
    main()
