"""Data-derived academic documentation; does not change frozen research files."""
import csv,json,re,math,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
TITLE='A hybrid A*–NSGA-II approach for multi-objective multi-target UAV path planning'
CN='基于混合 A*–NSGA-II 方法的无人机多任务点多目标路径规划'
URL='https://github.com/HanZhaojin111/Hybrid-NSGA-II-UAV'
def read(name):return json.loads((ROOT/name).read_text(encoding='utf-8'))
def write(name,value):
    p=ROOT/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(value,encoding='utf-8')
def main():
    if not (ROOT/'snapshots/phase5_pre_github_manifest.json').exists():raise RuntimeError('Complete the pre-publication snapshot first')
    manifest=read('results/phase3/manifest.json');config=read('configs/phase3_frozen.json');comparison=read('results/phase3/statistics/comparisons.json');descriptive=read('results/phase3/statistics/descriptive.json');audit=read('results/phase3/audit/final_audit.json');figures=read('results/phase3/figures/figure_manifest.json')['figures'];counts=manifest['counts']
    aggregates={(r['scope'],r['method']):r for r in descriptive['aggregates']};pairs=comparison['primary']+comparison['supplementary'];result_rows=[];claims=[]
    fields=['claim_id','research_claim','metric','value','unit','algorithm','comparator','experiment_id','source_file','configuration','statistical_method','figure_reference','applicable_conditions','limitations']
    def claim(cid,text,metric,value,unit='',method='M5',baseline='',source='results/phase3/statistics/comparisons.json',stat='map means; 10 generator-seed blocks; within-map optimizer seeds are replicates',figure='Figure07; Figure11',scope='Frozen 2D proxy model and the stated budget',limits='Not a continuous-space global optimum or real-flight safety guarantee'):
        claims.append(dict(zip(fields,[cid,text,metric,str(value),unit,method,baseline,'formal',source,'configs/phase3_frozen.json',stat,figure,scope,limits])))
    for row in pairs:
        metric=row['metric'];left=aggregates['all','M5']['metrics'][metric]['mean'];right=aggregates['all',row['right']]['metrics'][metric]['mean'];percent=(left/right-1)*100 if metric=='hv' else (1-left/right)*100
        ci=row['generator_block_ci95'];w=f"{row['wins']}/{row['ties']}/{row['losses']}";label=f"M5 vs {row['right']}"
        result_rows.append(f"|{label}|{metric.upper()}|{percent:.2f}%|{w}|[{ci[0]:.6f}, {ci[1]:.6f}]|{row['generator_block_p_holm']:.8f}|")
        prefix=f"{row['right']}_{metric}"
        for suffix,text,value,unit in [('relative','Ratio-of-grand-means improvement',percent,'%'),('absolute','Mean absolute improvement',row['mean_absolute_improvement'],metric),('wins','Map wins/ties/losses',w,'maps'),('block_ci95','Generator-block bootstrap confidence interval',ci,metric),('block_holm','Block Wilcoxon Holm-adjusted p',row['generator_block_p_holm'],'p'),('map_holm','Map Wilcoxon Holm-adjusted p',row['p_holm'],'p'),('block_effect','Block rank-biserial effect',row['generator_block_test']['rank_biserial'],'')]:claim(prefix+'_'+suffix,text,metric,value,unit,baseline=row['right'])
    env_rows=[]
    for env in ['Simple','Urban','Dense','Complex Wind']:
        vals=[]
        for method,metric in [('M4','hv'),('M5','hv'),('M4','igd'),('M5','igd')]:
            x=aggregates[env,method]['metrics'][metric];vals.append(f"{x['mean']:.4f} ± {x['std']:.4f}")
        env_rows.append('|'+env+'|'+'|'.join(vals)+'|')
    for item in descriptive['aggregates']:
        for metric in ['hv','igd']:
            for statistic in ['mean','std']:
                claim(f"{item['scope']}_{item['method']}_{metric}_{statistic}",f"{item['scope']} map-level {metric} {statistic}",metric,item['metrics'][metric][statistic],metric,item['method'],source='results/phase3/statistics/descriptive.json',scope=item['scope']+'; means across actual maps, not independent optimizer runs')
    for key,value in [('formal_records',counts['by_stage']['formal']),('ablation_records',counts['by_stage']['ablation']),('scalability_records',counts['by_stage']['scalability']),('robustness_records',counts['by_stage']['robustness']),('total_records',counts['records']),('unique_jobs',counts['unique_jobs']),('independently_audited_routes',audit['solutions_checked'])]:claim('COUNT_'+key,'Actual research evidence count',key,value,'count','all',source='results/phase3/manifest.json; results/phase3/audit/final_audit.json',stat='Exact manifest/audit count',figure='Figure01')
    # Index every finite numeric cell of the official paper tables, without recomputing outcomes.
    for table in sorted((ROOT/'results/phase3/tables').glob('*.csv')):
        with table.open(encoding='utf-8-sig',newline='') as stream:
            for index,row in enumerate(csv.DictReader(stream),1):
                for key,value in row.items():
                    try:number=float(value)
                    except (ValueError,TypeError):continue
                    if not math.isfinite(number):continue
                    claim(f"{table.stem}_{index}_{key}",f"Official table row {index}, {key}; context: "+'; '.join(f'{k}={v}' for k,v in row.items() if k in ['environment','method','combination','tasks','metric','comparison','scope']),key,value,method=row.get('method',row.get('combination','all')),source=table.relative_to(ROOT).as_posix(),stat='Use the column definition and experiment-specific protocol; not every cell is a hypothesis test',figure=table.stem,scope='The exact row and stage; scalability uses 1000 evaluations, main study 4000')
    for c in claims:
        n=c['source_file']
        if 'Table08_' in n:c['experiment_id']='scalability'
        elif 'Table09_' in n:c['experiment_id']='robustness'
        elif 'Table07_' in n or 'Supplement_' in n:c['experiment_id']='ablation'
        elif c['claim_id'].startswith('COUNT_'):c['experiment_id']='Phase3 campaign'
    with (ROOT/'claim_evidence.csv').open('w',encoding='utf-8',newline='') as f:w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(claims)
    results_table='\n'.join(result_rows);environment_table='\n'.join(env_rows)
    formula=r'''$$
\min_P \mathbf F(P)=[D(P),E(P),R(P)].
$$
$$
D(P)=\sum_i\|p_{i+1}-p_i\|_2,\quad
E(P)=\frac{\sum_j(P_0+k\|v_g-w_j\|^3)\Delta t_j+\lambda_\theta\sum_i|\Delta\theta_i|}{3600},\quad
R(P)\approx\sum_j\rho_j\Delta s_j.
$$'''
    reproducible='''```bash
git clone https://github.com/HanZhaojin111/Hybrid-NSGA-II-UAV.git
cd Hybrid-NSGA-II-UAV
python -m venv .venv
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
# Linux/macOS: source .venv/bin/activate
python -m pip install -r requirements-phase3-lock.txt
python -m scripts.research_smoke --output results/reproduction_smoke
python -m pytest -q tests/test_core.py tests/test_phase2.py tests/test_phase3.py tests/test_phase3_analysis.py
```'''
    restore='''```bash
# Private repository: authenticate to GitHub first (gh auth login).
python -m scripts.restore_research_data
python -m scripts.restore_research_data --verify-only
python -m scripts.run_phase3 status
```'''
    rerun='''```bash
# These commands are for a separate reproduction clone, not the preserved local archive.
python -m scripts.run_phase3 run --stage formal --workers 4
python -m scripts.run_phase3 run --stage ablation --workers 4
python -m scripts.run_phase3 run --stage scalability --workers 4
python -m scripts.run_phase3 run --stage robustness --workers 4
# Resume: the same commands verify and reuse completed checkpoints.
python -m scripts.analyze_phase3 --workers 4
python -m scripts.statistics_phase3
python -m scripts.tables_phase3
python -m scripts.plot_phase3
```'''
    overview=f'''Five methods, {sum(v['stage']=='formal' for v in manifest['maps'].values())} formal maps in four synthetic environments, {len(config['main_seeds'])} optimizer seeds for stochastic methods, {counts['records']} experiment records / {counts['unique_jobs']} distinct jobs, and {audit['solutions_checked']} independently audited saved routes. The study originates from Tongji University's *Fundamentals of Artificial Intelligence* course. Its intended research output is a manuscript; the Web interface is supplementary. The title is provisional and the novelty of the integration has not been established by a comprehensive literature review.'''
    limits='''The vehicle model is two-dimensional at fixed visualization height and constant 8 m/s ground speed. Energy is an uncalibrated proxy; risk is not accident probability. Candidate paths and smoothing define a finite/limited representation, not a proof of continuous-space global Pareto optimality. IGD uses a same-map empirical reference front. Related environments share generator structure: maps, optimizer seeds and generator blocks are different statistical units. Results are conditional on this model and budget. Supplementary event replanning supports one synthetic change per mission at an actual task-completion grid position; it is not continuous control or real-flight avoidance. Multi-version continuation archives are not independently importable.'''
    references='''- Hart, Nilsson and Raphael (1968), *A Formal Basis for the Heuristic Determination of Minimum Cost Paths*. [DOI](https://doi.org/10.1109/TSSC.1968.300136).
- Deb, Pratap, Agarwal and Meyarivan (2002), *A fast and elitist multiobjective genetic algorithm: NSGA-II*. [DOI](https://doi.org/10.1109/4235.996017).
- Zeng, Xu and Zhang (2019), *Energy Minimization for Wireless Communication With Rotary-Wing UAV*. [DOI](https://doi.org/10.1109/TWC.2019.2902559). Background only: its full rotorcraft propulsion model is not implemented here.

See [verified bibliography](references.bib) and [metadata verification](docs/REFERENCE_VERIFICATION.md).'''
    write('README.md',f'''# {TITLE}

[English](README.md) | [简体中文](README_CN.md)

Research implementation and reproducible numerical experiments.  
Publication status: Manuscript in preparation.

## 1. Overview

{overview}

Core method: **Hybrid A*–NSGA-II**. Research core **2.0.0**, supplementary Web **5.0.0**. The former software engineering name was AeroOpt-AI; historical package names and code imports are deliberately retained. This is a **single-UAV, multi-target, multi-objective route-planning** study, not a multi-UAV or validated dynamics-based trajectory-planning system.

## 2. Problem Formulation

{formula}

Distance is in metres, energy in Wh, and accumulated dimensionless-field risk in metres. The numerical model uses composite midpoint integration at at most 5 m and bilinear field interpolation. Defaults: 10 m cells, 120 W baseline power, 0.08 cubic-air-speed coefficient, 4 J/rad turn cost, 160 Wh battery and 16 m/s maximum air speed. Constraints enforce one execution of each task in the designated order, return to base, closed-cell collision avoidance, conservative safety clearance, battery capacity and continuous air-speed bounds. Passing another task coordinate is not executing that task. See [frozen model](docs/MATHEMATICAL_MODEL.md) and [current algorithm clarification](docs/FINAL_ALGORITHM.md).

## 3. Methodology

Directed multi-cost A* builds up to four distinct local candidates per directed task pair; reverse legs are searched separately. The additive search energy is an upper-bound-based proxy, without complete-route connection turns. Final physical objectives are independently integrated on the full decoded route. The dual-layer chromosome combines a task permutation with local candidate indices. NSGA-II uses constraint dominance, nondominated sorting, crowding, OX, mutation and elitist survival. The hybrid adds heuristic initialization, Pareto-nonworsening multi-objective 2-opt proposals and collision-aware per-leg smoothing. All evaluated feasible nondominated solutions enter the archive. This is an implemented integration, not a claim that A*, NSGA-II or 2-opt was invented here.

![Implemented framework and actual chromosome example](results/phase3/figures/Figure01_architecture_encoding.png)

[Source/function index](docs/ALGORITHM_SOURCE_INDEX.md). Baselines: M1 NN+Dijkstra; M2 NN+A*; M3 seven-weight GA+A*; M4 standard NSGA-II; M5 Hybrid A*–NSGA-II.

## 4. Experimental Setup

Simple, Urban, Dense and Complex Wind; generator seeds 201–210; optimizer seeds 1000–1009. M1/M2 run once per map, not ten duplicate deterministic samples. Main/ablation budget {config['main_budget']}, requested population {config['population']}; scalability/robustness budget {config['scale_budget']}. M4/M5 share 0.9 crossover and 0.4 mutation; M3 uses 0.7/0.4. M5 uses floor(40% × population) heuristic starts, 10% local proposals and frozen A7. Cache hits, smoothing and local proposals consume full-route logical evaluations. Precomputation and genuine wall time are recorded separately.

Record counts: main {counts['by_stage']['formal']}; ablation {counts['by_stage']['ablation']} (A0/A7 include 240 aliases, not extra jobs); scalability {counts['by_stage']['scalability']}; robustness {counts['by_stage']['robustness']}. [Protocol](docs/FINAL_EXPERIMENT_PROTOCOL.md).

![Actual formal environments](results/phase3/figures/Figure02_formal_environments.png)

## 5. Main Results

Ratios below use grand means, not the mean of per-map percentages. Positive values favour M5. W/T/L refers to actual map means, not individual-map significance. CI is the absolute-improvement generator-block bootstrap interval; p is the block-level, within-family Holm-adjusted two-sided Wilcoxon result.

|Comparison|Metric|Mean-ratio improvement|Map W/T/L|Block 95% CI|Block Holm p|
|---|---|---:|---|---|---:|
{results_table}

|Environment|M4 HV mean ± SD|M5 HV mean ± SD|M4 IGD mean ± SD|M5 IGD mean ± SD|
|---|---:|---:|---:|---:|
{environment_table}

Within-map optimizer replicates are not independent maps. Related environments share generator seeds, so the ten generator blocks are also analysed. HV uses common same-map normalization and reference (1.1,1.1,1.1); IGD uses the empirical union. Unfavourable IGD maps remain included. [Statistics](docs/STATISTICAL_ANALYSIS.md), [machine-readable claim evidence](claim_evidence.csv).

## 6. Pareto Front Visualization

![Actual three-objective fronts](results/phase3/figures/Figure04_pareto3d.png)
![Three two-objective projections](results/phase3/figures/Figure05_pareto_projections.png)
![Representative preference trade-offs](results/phase3/figures/Figure06_preferences_tradeoffs.png)

Saved feasible routes, not fitted surfaces. Full PNG/PDF originals, provenance and data sources are indexed in [paper assets](docs/PAPER_ASSET_INDEX.md).

## 7. Ablation Study

All eight H/L/S combinations, twelve scenarios but only three generator-seed blocks. A5 has a better mean than A7 in the formal ablation; individual mechanisms have not established block-level, multiplicity-corrected significance. Standalone 2-opt gains are unstable. Frozen A7 is retained rather than selected after inspecting outcomes. M5 versus M4 includes representation expansion by smoothing; A4/A0 and A7/A3 provide matched-representation controls. See [factorial evidence](results/phase3/statistics/factorial.json).

## 8. Repository Structure

```text
backend/             frozen algorithms, model, metrics and supplementary API
frontend/            supplementary React/TypeScript source and lockfile
configs/, datasets/  frozen experiment settings and baseline environments
scripts/, tests/     experiment, analysis, restoration and validation tools
results/phase3/      tracked figures, tables and statistical summaries
data/                complete external-evidence manifest (Release companion)
docs/                model, protocol, provenance and reproduction indices
.github/workflows/   lightweight validation; no full experiment per push
```

Actual stable imports and paths are preserved; large evidence is restored to its original relative locations, not moved into a new experiment framework.

## 9. Installation

Python 3.13 was used; create an isolated environment. Node 24 is needed only to build/test the supplementary frontend.

{reproducible}

The new small smoke is explicitly separate from the formal results and generates actual feasible fronts and independent audits. There is no real UAV interface.

## 10. Reproducibility

The repository is private. Authorized readers obtain the full raw evidence using the Release companion, including per-job solutions, maps, candidate libraries, checksums, failed cases and historical checkpoints:

{restore}

{rerun}

Completed jobs are hash-checked and resumed; a complete fresh run involves {counts['unique_jobs']} jobs and substantial CPU time. Do not run the full study for a smoke test. `python -m scripts.finalize_phase3` is the historical all-derived-output pipeline and also performs timing repairs; use it only in a reproduction clone, never on the preserved original archive. Read [reproduction guide](docs/REPRODUCIBILITY.md) and [data availability](docs/DATA_AVAILABILITY.md) before running. No formal experiment was rerun for this publication task.

## 11. Supplementary Visualization

The existing FastAPI/React interface supports local inspection and interaction, not the principal paper contribution. After restoring data: install `requirements-web-lock.txt`, run `npm ci` and `npm run build` in `frontend`, then `python -m backend.api.webapp` from the repository root; open http://127.0.0.1:8000. Windows also supports `scripts/start_demo.ps1`. [Software boundaries](docs/ADVANCED_SIMULATION.md).

## 12. Limitations

{limits}

The historical approximately 30.98× engineering speedup is only a fixed-chromosome evaluator benchmark, not end-to-end planning speed. Historical documents are stage-specific: old statements that no Web interface existed refer to that stage, not current software.

## 13. References

{references}

## 14. Citation

Cite the repository title, URL and version/tag, not a nonexistent journal paper or DOI: {URL}, v5.0.1. Team authorship is explicitly not yet confirmed; no author-bearing CITATION.cff is fabricated. [Citation status](docs/CITATION_STATUS.md). No open-source licence has been selected; this private deposit does not grant a licence.
''')
    write('README_CN.md',f'''# {CN}

[English](README.md) | [简体中文](README_CN.md)

科研实现与可复现数值实验。论文状态：准备中（Manuscript in preparation）。英文暂定题目：{TITLE}。

## 1. 研究概述

源于同济大学《人工智能基础》课程第七题，研究单架无人机的多任务访问点与多目标路径规划。核心方法为 **Hybrid A*–NSGA-II**，科研核心2.0.0，辅助Web5.0.0。仓库名称Hybrid-NSGA-II-UAV；AeroOpt-AI仅为历史软件工程名称，旧文件名、版本、导入路径不改。主要研究产出为论文，网站只是辅助可视化。暂定题目不表示原创性已通过完整文献综述证明，也不表示论文已经投稿或发表。

## 2. 问题与模型

{formula}

距离单位m，能耗Wh，无量纲风险场的路径积分单位m，风险不是事故概率。二维固定高度显示、固定地速8m/s，10m栅格；默认基础功率120W、空速立方系数0.08、转角代价4J/rad、电池160Wh、最大空速16m/s。采用不超过5m的复合中点积分与双线性场插值。约束包括指定任务序列完整执行、闭环返航、闭合方格碰撞、安全缓冲、电池和连续空速。途经其他任务坐标不算执行。[数学模型](docs/MATHEMATICAL_MODEL.md)。

## 3. 方法

有向多代价A*为每个有向任务点对生成最多四条去重候选，正反向分别搜索。A*的局部能耗代价为保守空速上界代理，不等同于完整路线积分，也不含连接转弯。双层染色体联合优化任务排列与航段候选编号。NSGA-II包含约束支配、非支配排序、拥挤距离、OX、变异与父子精英保留；混合方法加入启发式初始化、多目标非劣2-opt提案和逐任务航段安全平滑，维护真实可行非支配档案。不声称A*、NSGA-II、OX或2-opt由本项目首创。

![实际算法框架与编码](results/phase3/figures/Figure01_architecture_encoding.png)

M1最近邻+Dijkstra；M2最近邻+A*；M3七权重独立GA+A*；M4标准NSGA-II；M5 Hybrid A*–NSGA-II。[函数级源码索引](docs/ALGORITHM_SOURCE_INDEX.md)。

## 4. 实验设置

四环境Simple/Urban/Dense/Complex Wind，各10张正式地图；生成种子201–210，随机优化种子1000–1009。M1/M2每图各一次，不复制为十个样本。主实验/消融预算{config['main_budget']}，请求种群{config['population']}；规模/鲁棒性预算{config['scale_budget']}。M4/M5交叉0.9、变异0.4；M3交叉0.7、变异0.4。M5启发式比例向下取整40%、局部提案频率10%、保持事前冻结A7。缓存命中、平滑与局部提案均消耗完整路线逻辑预算，预计算与真实耗时单列。

主实验{counts['by_stage']['formal']}记录、消融{counts['by_stage']['ablation']}（其中240为A0/A7别名）、规模{counts['by_stage']['scalability']}、鲁棒性{counts['by_stage']['robustness']}；合计{counts['records']}记录、{counts['unique_jobs']}独立作业，独立复核{audit['solutions_checked']}条保存路径，最大50任务点。详见[正式协议](docs/FINAL_EXPERIMENT_PROTOCOL.md)。

## 5. 正式结果

改善百分比为总体均值之比，不是逐地图百分比的平均。胜平负是地图均值方向，不代表逐图显著。CI为绝对改善的生成种子块95%区间，p为块级双侧Wilcoxon及对应族Holm校正。

|比较|指标|均值比改善|地图胜/平/负|块级95%CI|块级Holm p|
|---|---|---:|---|---|---:|
{results_table}

|环境|M4 HV均值±SD|M5 HV均值±SD|M4 IGD均值±SD|M5 IGD均值±SD|
|---|---:|---:|---:|---:|
{environment_table}

四环境同一生成种子共享部分结构，优化种子不能当独立地图，另按10个生成种子块推断。HV同图共同归一化，参考点(1.1,1.1,1.1)；IGD参照经验并集，不是真实全局前沿。不利地图均保留。[统计说明](docs/STATISTICAL_ANALYSIS.md)、[论文证据表](claim_evidence.csv)。

## 6. 帕累托与偏好

![实际三维前沿](results/phase3/figures/Figure04_pareto3d.png)
![三组二维投影](results/phase3/figures/Figure05_pareto_projections.png)

真实可行解与不同偏好代表路线见[科研图件索引](docs/PAPER_ASSET_INDEX.md)，保留全部PNG、矢量PDF、原数据与绘图脚本，不用拟合曲面冒充前沿。

## 7. 消融

八组H/L/S组合、12场景仅3个独立生成块。A5均值优于A7，2-opt独立收益不稳定，单机制块级多重校正显著性尚未建立，保留事前冻结A7。M5/M4为包含平滑表示拓展的系统比较；A4/A0、A7/A3为匹配表示空间控制。[因子与匹配结果](results/phase3/statistics/factorial.json)。

## 8. 仓库结构

保留backend、frontend、configs、datasets、scripts、tests和results/phase3的稳定结构。Git跟踪源码、正式图件/表格/统计摘要；data清单与Release附件提供完整原始证据，恢复到原相对目录。没有为形式重构Python导入或实验路径。

## 9. 安装与轻量验证

Python3.13为已验证环境；研究核心不需要Node，辅助前端构建需要Node24。

{reproducible}

小实验产生真实可行非支配路线、独立审核和实际前沿图，明确不进入正式统计。

## 10. 科研复现

仓库默认私有，需获授权并通过GitHub登录后获取完整数据：

{restore}

{rerun}

完整计算涉及{counts['unique_jobs']}作业；不要用完整实验代替smoke。已有SHA有效的记录会校验复用，同一命令可断点续跑。`scripts.finalize_phase3`还包括历史计时修复，只在独立复现副本使用，不对原始档案执行。本轮没有重新跑大规模正式实验。[复现指南](docs/REPRODUCIBILITY.md)、[数据可用性](docs/DATA_AVAILABILITY.md)。

## 11. 辅助系统

保留现有FastAPI/React辅助可视化工具，不作为主要科研贡献。恢复数据后安装requirements-web-lock.txt，在frontend执行npm ci、npm run build，回根目录执行python -m backend.api.webapp；访问http://127.0.0.1:8000。Windows可用scripts/start_demo.ps1。[仿真边界](docs/ADVANCED_SIMULATION.md)。

## 12. 局限

二维固定地速代理模型；能耗未实机标定，风险不是事故概率；有限候选及平滑不证明连续空间全局最优；IGD为经验参考前沿；结论限于实际模型与预算。相关生成器结构和3块消融限制独立机制推断。历史约30.98倍仅为固定染色体评价基准，不是端到端提速。辅助续程每合成任务一次，仅任务完成栅格位置；非连续实时控制，多版本续程独立导入尚未实现。旧阶段文档的“尚无Web”等说明只代表当时阶段。

## 13. 参考文献

{references}

## 14. 引用与授权

当前仅引用代码仓库题名、URL及版本：{URL}，v5.0.1；不提供虚假论文DOI或期刊信息。作者顺序经用户确认尚未确定，暂不伪造CITATION.cff，见[Citation状态](docs/CITATION_STATUS.md)。默认私有，未选择开源许可证；私有上传不构成开源授权。
''')
    write('docs/CITATION_STATUS.md','''# Citation and authorship status

The user explicitly confirmed on 2026-12-13 that the project author list/order is not yet determined. No author-bearing CITATION.cff is issued. The authenticated repository maintainer is not automatically a paper author. Cite the repository title, URL, version and access date until authorship is confirmed. There is no journal publication or DOI for this project, and no open-source licence has been selected.
''')
    write('CHANGELOG.md','''# Research repository changelog

## Research deposit v5.0.1 — 2026-12-13

- Adopt the provisional academic title and Hybrid A*–NSGA-II method name.
- Preserve the frozen 2.0.0 numerical core, parameters and all adverse results.
- Retain supplementary Web 5.0.0 without UI development or Pages deployment.
- Add bilingual research README, function/data/figure indices, claim evidence and lightweight CI.
- Distribute byte-preserved numerical evidence with checksums; exclude or deidentify private local metadata in the publishing copy only.
- Legacy AeroOpt-AI ZIPs and their original checksums remain unchanged locally. Publication attachments use explicit academic names and separate digests.

Phase1–5 historical provenance remains in the existing stage documents and local snapshots. This deposit is not a claim of paper acceptance, theoretical novelty or real-UAV validation.
''')
    source_rows=[('model/grid/vehicle','backend/environment/city.py','City; generate'),('wind/risk fields','backend/environment/city.py','generate'),('distance/energy/risk','backend/objectives/evaluator.py','objectives'),('continuous air-speed bound','backend/objectives/evaluator.py','airspeed_bound'),('constraints','backend/objectives/evaluator.py','validate'),('continuous closed-cell collision','backend/environment/city.py','City.line_safe'),('directed A* and Dijkstra','backend/algorithms/astar.py','graph; search'),('candidate library','backend/algorithms/astar.py','build_library; WEIGHTS'),('dual-layer decoder/cache/budget','backend/algorithms/nsga2.py','Evaluator.leg; Evaluator.evaluate; repair'),('heuristic initialization','backend/algorithms/nsga2.py','nearest; optimize'),('OX and mutation','backend/algorithms/nsga2.py','crossover; mutate'),('NSGA-II / 2-opt proposal','backend/algorithms/nsga2.py','optimize'),('sorting/crowding/elitism/archive','backend/optimization/pareto.py','fronts; crowding; survivors; archive'),('safe smoothing','backend/objectives/evaluator.py','smooth'),('HV/IGD','backend/optimization/metrics.py','hypervolume; indicators'),('finite candidate exact search','backend/optimization/exact.py','exhaustive'),('independent scalar integration','backend/objectives/independent.py','independent_objectives; rectangle_clearance; audit_solution'),('independent continuous wind/route audit','scripts/phase3_support.py','IndependentRouteAudit.exact_air; segment; evaluate'),('frozen experiment manifest','scripts/run_phase3.py','make_manifest; frozen_source; execute_job; status'),('statistical inference','scripts/statistics_phase3.py','rank_test; holm; bootstrap_contrast; bootstrap_blocks; compare'),('derived map-level evidence','scripts/analyze_phase3.py','analyze_map'),('figure production','scripts/plot_phase3.py','main; save')]
    write('docs/ALGORITHM_SOURCE_INDEX.md','# Algorithm-to-source index\n\nThe frozen core remains 2.0.0. Entries describe actual code, not new theoretical claims. The current upper-bound local energy-proxy clarification in FINAL_ALGORITHM.md supersedes older historical wording.\n\n|Concept|File|Actual function/class|\n|---|---|---|\n'+'\n'.join('|'+ '|'.join(x)+'|' for x in source_rows)+'\n')
    figure_rows=[]
    for f in sorted(figures,key=lambda d:d['figure']):
        name=f['figure'];number=int(name[6:8]);section='Method' if number==1 else 'Experimental setup' if number==2 else 'Results / analysis'
        figure_rows.append(dict(figure=name,png='results/phase3/figures/'+f['png'],pdf='results/phase3/figures/'+f['pdf'],raw_sources='; '.join(f['sources']),plotting_script='scripts/plot_phase3.py:main',configuration='configs/phase3_frozen.json' if number!=20 else 'configs/phase2_frozen.json',supports='Stored simulation outcomes under the figure-specific experimental stage',does_not_support='Continuous global optimality, real-flight calibration, or universal superiority'+('; Figure20 is fixed-evaluator performance only' if number==20 else ''),suggested_paper_section=section))
    with (ROOT/'figure_index.csv').open('w',encoding='utf-8',newline='') as f:w=csv.DictWriter(f,fieldnames=list(figure_rows[0]));w.writeheader();w.writerows(figure_rows)
    write('docs/PAPER_ASSET_INDEX.md',f'''# Paper evidence assets (not a manuscript)

Title: {TITLE}. Manuscript in preparation; originality assessment and authorship remain open.

`claim_evidence.csv` contains {len(claims)} source-linked claims/table cells. `figure_index.csv` indexes all {len(figures)} official PNG/PDF families, raw plotting inputs, scripts, settings, suggested sections and unsupported inferences. Canonical figures remain in results/phase3/figures; no synthetic artwork is substituted.

Method: Figure01 architecture/encoding, FINAL_ALGORITHM and ALGORITHM_SOURCE_INDEX. Setup: Figure02 and FINAL_EXPERIMENT_PROTOCOL. Qualitative routes: Figure03 (not a universal performance proof). Pareto: Figures04–06. Numerical comparisons/convergence/ablations/statistics/scaling: inspect the figure-specific index and the corresponding table files. Figure20 is only the historical evaluator microbenchmark. Complete vector PDFs remain alongside PNGs.

Formal raw jobs, per-seed/map statistics, failures and audit records are indexed in RESULTS_INDEX and the external-evidence manifest. Some evidence paths require data restoration before local access. The auxiliary website and screenshots are not the central paper contribution. No paper text, course report or slides are produced in this task.
''')
    write('docs/RESULTS_INDEX.md','''# Formal and historical evidence index

|Evidence|Canonical path|Meaning|
|---|---|---|
|Frozen run matrix and aliases|results/phase3/manifest.json|2417 unique jobs, 2657 records; A0/A7 reuse explicit IDs|
|Map arrays / candidate libraries|results/phase3/raw_data/maps/<map_id>/|environment.npz, library.npz, metadata and checksums|
|Per-job/per-seed complete solutions|results/phase3/raw_data/jobs/<job_id>.json.gz|Config, objectives, paths, history, counters and status; SHA sidecar|
|Per-stage/per-map statistics|results/phase3/statistics/map_views/|Shared scales, empirical fronts, per-seed metrics and recommendations|
|Descriptive/map statistics|results/phase3/statistics/descriptive.json|Map means, within-map replication and mean ± sample SD|
|Main/supplementary/exploratory tests|results/phase3/statistics/comparisons.json|Map and generator-block CI, Wilcoxon, Holm, rank effects and adverse maps|
|Eight-way ablation / controls|results/phase3/statistics/factorial.json|Three generator blocks; standalone significance not established|
|Scalability|manifest.json records with stage=scalability; Table08|5/10/20/30/50 tasks, 1000 budget|
|Robustness / failure cases|manifest.json stage=robustness; results/phase3/robustness/|Six no-feasible archives retained; distinguish budget failure from certificates|
|Convergence|Each job result.history and map_views|Actual recorded fronts at logical evaluation counts|
|Independent audits|results/phase3/audit/maps/; audit/final_audit.json|43329 unique saved routes, objective/geometry/budget checks|
|Parameter sensitivity / exact finite search|results/phase2/sensitivity/; results/phase2/audit/|Historical tuning and finite-space correctness only|
|Phase1 outcomes|results/raw_data/|Original preliminary outcomes, not pooled into confirmatory Phase3 inference|
|Historical Phase2 checkpoints|results/phase2/logs/checkpoint_manifest.json|337 sealed checkpoints preserved and individually verified|
|Scientific figures/tables|results/phase3/figures/; results/phase3/tables/|20 figure families and original tabulations|
|Supplementary system tests|results/phase5/tests/; docs/FINAL_TEST_REPORT.md|Historical 115 Python / 6 frontend / 18 browser checks; separate from research sample size|

Raw-evidence data is not replaced by summaries. Restore the companion Release archive with scripts/restore_research_data.py; its manifest enumerates exact byte counts and SHA256 values. Local-path and host metadata are excluded/deidentified in the publishing copy with an explicit transformation record; numerical observations, job IDs, frozen configurations, original failures and all 337 checkpoint payloads are preserved. Local Phase1–5 originals and legacy ZIPs are never rewritten.
''')
    write('docs/REPRODUCIBILITY.md',f'''# Reproducibility

## Verified environment and lightweight validation

Use Python3.13, requirements-phase3-lock.txt; additional API dependencies are in requirements-web-lock.txt. The installed-version and hardware record is results/github_release/reproducibility/environment.json (deidentified: no hostname or user directories). Original machine CPU: Intel Core i9-14900HX, 24 cores/32 logical processors, about32GiB installed RAM. No pymoo solver is substituted for the implemented NSGA-II; pymoo supports the independent metric validation tests. Frontend versions are locked in frontend/package-lock.json. Original performance measurements are machine/load dependent.

{reproducible}

The small experiment uses a new map/seed, all five actual methods and IndependentRouteAudit. It writes only its requested output directory and actual Pareto PNG/PDF, not formal results. Lightweight CI runs the four existing core test modules plus this experiment and frontend tests/type/build. Full Web integration additionally requires the actual local service and restored evidence. CI does not schedule the2417-job study.

## Data, frozen protocol and reruns

{restore}

The complete restoration manifest is data/RESEARCH_DATA_MANIFEST.json. Private Release access requires GitHub authorization; a manually downloaded archive can be supplied with --archive. --verify-only checks every restored byte. Existing different files are never silently overwritten. Preserve the archive for offline verification.

Main budget4000/population64; optimizer seeds1000–1009, generator seeds201–210. M4/M5 crossover0.9/mutation0.4; M3 crossover0.7/mutation0.4 and seven independent weights; M5 floor40% heuristic,0.1 local proposals,A7. Scale/robustness budget1000. The frozen source hashes and exact settings are in configs/phase3_frozen.json; do not replace them with generic defaults. A* minimizes a local additive proxy; final route energy includes all turns and uses independent midpoint integration. Ordinary Git attributes disable newline normalization to preserve the frozen byte hashes on Windows/Linux.

{rerun}

`python -m scripts.run_phase3 smoke --workers 2` is a historical formal-budget subset and can still cost substantial time; the new research_smoke is the lightweight alternative. `python -m scripts.run_phase3 status` verifies checkpoints and reports progress. A truly fresh full experiment should be isolated in another clone/output copy; preserve the original evidence first. The historical all-stage wrapper exists at scripts/run_all_phase3.ps1. `finalize_phase3` includes legacy baseline timing repairs and writes derived results, so it is not a read-only integrity command. Do not execute it on the protected original workspace.

## Statistics and figures

The canonical pipeline is analyze_phase3 -> statistics_phase3 -> tables_phase3 -> plot_phase3. Normalization and empirical fronts are stage/map specific. Ten generator blocks address shared environment structure; ablations have only three blocks. Run derived rebuilding only in the remote reproduction clone. Plotting can select one figure, e.g. `python -m scripts.plot_phase3 Figure04_pareto3d`; full source and original plotting inputs are retained. Frozen formal outcomes are not recomputed or edited for publication.

## Supplementary Web

After restoring data and installing both dependency locks, run npm ci and npm run build in frontend, then python -m backend.api.webapp. It listens on127.0.0.1:8000. Full integration command: python -m pytest -q after that service is genuinely running; otherwise the Web module intentionally skips and is not a full pass. Historical software test records are distinguished from the new clone/CI validation. No GitHub Pages deployment is configured.
''')
    write('docs/DATA_AVAILABILITY.md',f'''# Data availability

Repository: {URL}, private by explicit default. The manuscript is in preparation; there is no dataset DOI or public licence. Authorized readers can access the v5.0.1 Release.

Ordinary Git contains the frozen core, stable supplementary sources, settings, baseline datasets, formal figures/PDFs/tables and statistical summaries. The companion `Hybrid-NSGA-II-UAV-research-data-v5.0.1.zip` contains full per-job/map/library evidence, hierarchical map views, independent route audits and historical Phase1/2 outcomes, including all337 checkpoint payloads. Each file has path, byte size, SHA256, original SHA256 where relevant, stage, purpose and publication treatment in data/RESEARCH_DATA_MANIFEST.json. Download, archive hash and restore directory are specified there; no LFS or paid external storage is used.

```bash
python -m scripts.restore_research_data
# Or: python -m scripts.restore_research_data --archive /path/to/downloaded.zip
python -m scripts.restore_research_data --verify-only
```

Restoration places files under their declared repository-relative results/ or datasets/ locations, rejects unsafe ZIP paths and mismatched hashes, and refuses to overwrite changed local files. All data required by the formal analyses is present across ordinary Git and the companion archive; metadata exclusions are explicitly listed, not silently treated as full original byte identity.

The legacy AeroOpt-AI5.0.0 ZIP files and SHA256SUMS remain unchanged locally. They contain local machine/path metadata and are not uploaded unchanged. New attachments use academic names and independent checksums. Browser/dependency caches, local user Web histories, duplicate extracted copies, local backup snapshots and unrelated generated logs are excluded. The full original research workspace, historical snapshots and original evidence remain intact locally. Private path/host deidentification never modifies the local originals or numerical experimental outcomes. See the publication treatment manifest and release report for exact exclusions.
''')
    write('docs/REFERENCE_VERIFICATION.md','''# Verified references

Metadata was checked on2026-12-13 against the DOI registry Crossref and, for foundational entries, DBLP/IEEE DOI targets. Exact metadata is recorded at results/github_release/audit/reference_metadata.json. references.bib is generated from the returned author/title/year/journal/DOI fields. The existing protected REFERENCES.md is retained as a historical document; no unverified survey bibliography or novelty claim is added. Zeng et al. is contextual energy-model background, not a claim of implementing its full rotorcraft model.
''')
    refs=read('results/github_release/audit/reference_metadata.json');bib=[]
    for i,row in enumerate(refs,1):
        if row.get('error'):continue
        authors=' and '.join('{}, {}'.format(a.get('family',''),a.get('given','')) for a in row.get('author',[]));year=row['published']['date-parts'][0][0];title=row['title'][0];journal=(row.get('container-title')or[''])[0]
        bib.append('@article{reference'+str(i)+',\n'+',\n'.join('  '+k+' = {'+str(v)+'}' for k,v in dict(author=authors,title=title,year=year,journal=journal,volume=row.get('volume',''),number=row.get('issue',''),pages=row.get('page',''),doi=row['DOI']).items())+'\n}')
    write('references.bib','\n\n'.join(bib)+'\n')
    write('docs/GITHUB_RELEASE_REPORT.md',f'''# Academic repository publication report

Target: {URL}. Academic title: {TITLE}. Chinese title: {CN}. Method: Hybrid A*–NSGA-II. Core2.0.0, auxiliaryWeb5.0.0; manuscript in preparation. Authors/order are not determined; no licence selected. Private repository required. No force push, Pages, new algorithm, UI redesign, full formal rerun or paper drafting.

The original workspace had no Git repository/history/remotes. A separate deidentified publication copy is used; original imports, frozen source, all historical data, local backups and legacy ZIPs remain unchanged. The local pre-publication snapshot and protected-file validation are in results/github_release/audit. Actual remote commit/tag/Release, asset checksums, CI conclusion and independent clone validation will be recorded in publication_state.json and REMOTE_REPRODUCTION_REPORT.md after executing them; this initial report is not a success assertion.

GitHub storage constraints verified in official documentation on2026-12-13: ordinary Git blocks files above100MiB and warns above50MiB; repositories should ideally stay below1GB. Release assets must be below2GiB, with at most1000 assets per release. Sources: https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github and https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases . No paid storage or LFS is configured.

Publication excludes unchanged legacy ZIPs because they contain local metadata. New academic-named source/data/auxiliary attachments and their manifests are audited separately. Formal numerical payloads and checkpoints are kept byte-identical wherever no metadata treatment is needed; exact treatment and original/published hashes are recorded. Original paper statistics, adverse maps, A5/A7 differences and mechanism-significance limitations are retained.
''')
    print('Academic README and evidence indices generated from actual formal files:',len(claims),'claims,',len(figure_rows),'figures')
if __name__=='__main__':main()
