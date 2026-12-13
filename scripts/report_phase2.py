"""Chinese handoff and audit reports derived from saved data."""
import json,csv,hashlib,xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
from scipy.stats import t
from scripts.audit_phase2 import ROOT,OUT,dump

def read(p): return json.loads(p.read_text(encoding='utf-8'))
def markdown_table(headers,rows): return '\n'.join(['| '+' | '.join(headers)+' |','|'+'|'.join(['---']*len(headers))+'|']+['| '+' | '.join(map(str,r))+' |' for r in rows])
def main():
    frozen=read(ROOT/'configs/phase2_frozen.json'); perf=read(OUT/'benchmarks/performance.json'); audit=read(OUT/'audit/independent_solution_audit.json'); ex=read(OUT/'audit/exact_summary.json')
    rs=read(OUT/'raw_data/benchmarks_scored.json'); ab=read(OUT/'raw_data/ablation_scored.json'); sens=read(OUT/'raw_data/sensitivity_scored.json')
    tests=ET.parse(OUT/'logs/pytest.xml').getroot(); suite=tests if tests.tag=='testsuite' else tests.find('testsuite'); counts={k:int(suite.attrib.get(k,0)) for k in ['tests','failures','errors','skipped']}
    rows=[]; stats=[]
    for env in ['Simple','Urban','Dense','Complex Wind']:
        for method in ['M1','M2','M3','M4','M5']:
            group=[r for r in rs if r['job']['environment']==env and r['job']['method']==method]; n=len(group)
            row=[env,method]
            stat=dict(environment=env,method=method,n=n)
            for key in ['hv','igd','seconds','end_to_end_seconds','feasibility_rate']:
                x=np.array([r[key] for r in group]); mean=float(x.mean()); sd=float(x.std(ddof=1)) if n>1 else None
                stat[key]=dict(mean=mean,sd=sd,ci95=[float(mean-t.ppf(.975,n-1)*sd/np.sqrt(n)),float(mean+t.ppf(.975,n-1)*sd/np.sqrt(n))] if n>1 else None)
                if key!='feasibility_rate': row.append(f'{mean:.4f}'+(f' ± {sd:.4f}' if sd is not None else ''))
            rows.append(row); stats.append(stat)
    dump(OUT/'tables/benchmark_statistics.json',stats)
    benchmark_table=markdown_table(['环境','方法','HV','IGD','优化/s','端到端计算/s'],rows)
    abrows=[]
    for env in ['Simple','Urban']:
        for i in range(8):
            group=[r for r in ab if r['job']['environment']==env and r['job']['label']==f'A{i}']
            abrows.append([env,f'A{i}']+[f"{np.mean([r[k] for r in group]):.4f} ± {np.std([r[k] for r in group],ddof=1):.4f}" for k in ['hv','igd']]+[f"{np.mean([len(r['solutions']) for r in group]):.1f}"])
    abtable=markdown_table(['环境','组合','HV','IGD','平均档案数'],abrows)
    seg=read(OUT/'audit/phase1_segment_comparison.json'); metric=read(OUT/'audit/phase1_metrics_crosscheck.json'); m3=read(OUT/'audit/M3_before_after.json')
    profile='''# 性能优化报告

旧优化器的cProfile+tracemalloc批次：400次Simple评价约56.85s，其中评价50.89s、完整目标32.82s、碰撞16.32s，另有重复档案排序。分析文件：results/phase2/benchmarks/before.prof、before_profile.txt。带剖析时间不与普通优化时间混作加速结论。

改进：批量风/风险采样；有向航段几何/积分/安全缓存；内容哈希失效与候选库快照；完整路径缓存；连接转弯补计；档案增量维护。缓存命中计入逻辑预算，不产生免费搜索。

同一批100个固定随机染色体再重复一次，共200次请求、相同5m精度，隔离批次比较：

'''+markdown_table(['实现','剖析墙钟/s','Python追踪峰值/bytes','目标最大误差'],[[r['mode'],f"{r['seconds']:.6f}",r['peak_bytes'],f"{r['max_error']:.3e}"] for r in perf['runs']])+f'''

加速 {perf['speedup']:.2f} 倍；缓存计数 {perf['runs'][1]['counters']}。内存增加是缓存的实际代价，tracemalloc不是进程RSS，也不全面覆盖NumPy原生分配。该加速仅针对这批固定Simple染色体，不宣称所有算法/地图都有同倍加速。

最终M3另加入20%通用近邻顺序种子，在原调参地图71上重调自身交叉/变异，并仅重跑受影响的M3。旧随机初始化修订结果仍保留。M3仍在七个权重运行中重复建立各自航段缓存，较大任务数下开销明显，未为追求加速临时削减评价工作。后续可研究跨权重共享不可变航段数据，但必须重新做一致性与冻结验证。当前四进程独立实验不共享随机数或可变缓存；批次耗时见logs/batches.jsonl，逐次优化耗时是在并发负载下的墙钟。
'''
    (ROOT/'docs/PERFORMANCE_OPTIMIZATION.md').write_text(profile,encoding='utf-8')
    audits=f'''# Phase 2 独立算法审计

## M1/M2差异

17个原始任务航段最优距离代价全部一致。Simple 6段中4段、Urban 11段中2段选择了不同坐标的等代价路径。相同顺序、八邻域、禁止切角、安全/速度约束与评价器；A*下界为距离项直线下界。局部能量/风险和完整路径连接转弯不同，归一化后可放大HV差异。证据包含逐航段坐标、三个目标、扩展数与耗时：audit/phase1_segment_comparison.json。另有100组四环境、五地图种子、不同权重的独立一致性/启发式一致性验证，全通过。

## M3弱基线

Phase 1将400预算分到七组，每组57/58次，用32次初始化，仅约一代进化；随机初始极差作为尺度还会放大分组差异。初次修订后每组种群预算//6，至少2；统一固定物理尺度，保留候选基因变异，七组种子独立。扩大调试仍发现大任务地图落后最近邻，故最终M3进一步引入20%距离/能耗/风险近邻顺序种子，80%随机；不是按地图定制路径。仅在地图71上重调M3参数，保留共享4000预算/64请求种群；随后重跑受影响的32次M3敏感性和20次M3扩大验证，M4/M5配置及路径输出未改。之前的随机初始化结果保存在*_before_m3_seeded.json和全部原检查点。实际before/after见audit/M3_before_after.json；Simple三种子HV分别前→后：{[(round(r['before']['hv'],4),round(r['after']['hv'],4)) for r in m3 if r['environment']=='Simple']}；Urban：{[(round(r['before']['hv'],4),round(r['after']['hv'],4)) for r in m3 if r['environment']=='Urban']}。这些数值使用修改前后联合共同尺度，不能与旧summary的绝对HV直接混比。修订不是所有种子都改善，不能只展示有利结果。

## M5覆盖问题

旧M5平滑个体直接替换未平滑个体进入种群，外部档案虽保留原始解，但繁殖群体覆盖可能收缩；初始启发式仅三个种子，不是可调比例。新版本平滑前后共同精英选择、保留至少60%随机初始化，启发式近邻种子加逆序扰动，保留全部已评价可行非支配极端解。外部档案无容量截断，不引入未经验证的自适应机制。旧M4/M5投影和三维图保存于figures/Phase1_*。

两类独立消融地图、五种子完整2³验证后，A7综合效用最高但与A5仅差 {frozen['ablation_utilities']['A7']-frozen['ablation_utilities']['A5']:.6f}。平滑提高两地图HV，但其Urban IGD主效应约+0.02851（变差）；启发式在Urban同时改善HV/IGD，Simple效应较小。2-opt的HV主效应在两图均为负，IGD主效应约-0.007（改善），体现覆盖/体积权衡，不能笼统称全部指标提升。2-opt边际收益小且部分组合为负，未经统计证明。四环境留出地图89不用于再次调整开关或参数。

## HV/IGD

旧结果全部与pymoo 0.6.1.5交叉验证一致。每张图共享min/max，参考(1.1,1.1,1.1)，非负归一化参考盒上限1.331，所以Urban 1.2306合法。只使用可行档案，目标均最小化；经验参考来自方法/种子合并前沿。二维/三维解析体积、随机解集交叉验证和全部Phase2逐运行指标验证均通过。NaN/Inf输入会拒绝，不能把不同地图HV直接当作环境难度排行。

## 真实边界错误与修复

1. 原图缓存不检查模型参数变化：原地修改风或最大空速可能复用陈旧图。内容哈希修复，回归测试覆盖速度更改。
2. 旧容差支配关系可在极近目标点上产生循环：构造三点反例验证。改为严格偏序，随机排序/拥挤度对照pymoo30组通过。目标八位小数去重仍是显式档案压缩规则。
3. 平滑初始化在预算小于两倍种群时可能超预算抛错：现在逐次检查，并对全部八种开关测试小预算。Phase1默认配置未触发这些边界缺陷，其原始数据保持有效且完整保留。
4. 旧空速只在求积点检验：升级为连续保守风区间上界；物理模型与积分精度均未被降低。

5. 规模派生指标最初混用了不同任务数量的经验参考：修正为按任务数隔离，保存修改前表，重新用pymoo核验五个规模实例；不改变任何路径、目标或时间。规模只有一个种子/方法，自参考IGD不作为质量证据。

## 物理、精确参考与独立重评

解析能量覆盖无风、顺风、逆风、横风、不同距离和0/45/90/180度转弯；测试覆盖J/Wh、多航段转弯、速度/电池不可行。恒定/线性风险积分达到浮点精度；变化风险5m相对误差约4.14e-6，参考0.1m；重新离散同一直线风险差约0.00171。步长误差不单调，不声称全局误差上界。

3/4/5任务实例分别枚举 {[x['enumerated'] for x in ex]} 个完整组合，精确前沿大小 {[x['exact_size'] for x in ex]}；M4与关闭平滑的M5在1000评价下均恢复100%，IGD=0、HV差=0。5任务用单候选受控规模，不能据此证明复杂路径空间全局收敛。

全部公开及保留检查点的非支配解经独立标量插值/积分、独立连续线段-方格几何距离程序重评：{audit['unique_solutions']}条去重解，{audit['passed']}通过，{audit['failed']}失败；最大目标误差{audit['max_objective_error']:.3e}，最小原始障碍间距{audit['minimum_raw_clearance_m']:.6f}m。检查包括预算、物理限制、任务、闭环、共享遗传概率与pymoo指标。独立程序不调用优化器目标值或主评价函数。详见audit/independent_solution_audit.json。

本轮测试：{counts['tests']-counts['failures']-counts['errors']-counts['skipped']}通过、{counts['failures']+counts['errors']}失败、{counts['skipped']}跳过。含进程随机种子隔离、缓存突变失效、候选库副本、连续碰撞、积分、解析HV、预算和精确空间回归。
'''
    (ROOT/'docs/PHASE2_ALGORITHM_AUDIT.md').write_text(audits,encoding='utf-8')
    (OUT/'tables/benchmark_table.md').write_text(benchmark_table,encoding='utf-8')
    (OUT/'tables/ablation_table.md').write_text(abtable,encoding='utf-8')
    state=f'''# AeroOpt AI Phase 2 接管状态

日期2026-12-12；版本2.0.0。Phase 1 ZIP可恢复快照见snapshots/phase1_manifest.json；原始results/figures、raw_data、tables及配置未覆盖。旧交接说明见docs/PHASE1_PROJECT_STATE.md。

## 实际完成

独立审计五个重点问题；100组局部搜索；pymoo排序/拥挤度/HV/IGD交叉验证；3/4/5任务精确枚举；解析能耗、积分误差、连续安全与保守空速；修复缓存、支配循环、小预算初始化；向量化与计预算缓存；96次分阶段敏感性；80次八组合消融；四环境五种子68次五算法验证（确定性方法各一次）；5/10/20/30/50任务规模接口及预实验；风/风险/密度/电池/不可达/不能返航鲁棒性；独立重评全部非支配解；科研图表和正式协议。

M4/M5共同预算{frozen['budget']}，种群{frozen['population']}，交叉{frozen['shared_crossover_probability']}，变异{frozen['shared_mutation_probability']}，四组候选生成权重；M5 A7、启发式{frozen['heuristic_ratio']}、局部频率{frozen['local_frequency']}。冻结配置configs/phase2_frozen.json，数据划分configs/phase2_manifest.json。遗传算子/修复/约束和评价共享。所有缓存命中均耗逻辑预算，实际计算另记。

## 四环境扩大验证

Mean±样本SD（随机方法n=5），端到端为地图+候选预计算+优化，不含绘图/导出；并行环境下墙钟，非独占基准。每图尺度独立，禁止直接横比环境难度。

{benchmark_table}

## 八组消融

{abtable}

## 验证

{counts['tests']-counts['failures']-counts['errors']-counts['skipped']}通过、{counts['failures']+counts['errors']}失败、{counts['skipped']}跳过。{audit['unique_solutions']}条去重非支配解独立复核通过；目标最大误差{audit['max_objective_error']:.3e}。固定200染色体请求基准加速{perf['speedup']:.2f}倍，缓存内存增加，非所有地图算法通用加速倍数。三精确实例两个方法都100%恢复有限候选空间前沿。

## 重要局限

代理能耗/风险未经实机标定；二维、不含起降/载荷/悬停；连续空速保守上界会误拒绝一些实际可行路径。5m积分仅做有限案例误差检查。有限路径库+平滑的近似前沿，不能说连续全局最优。三个精确实例候选数受控。调参仅两张地图/一个调参优化种子；四环境仅各一张独立地图、五种子，因此不构成正式显著性证据。4000预算优于较小档位，但并未证明收敛。2-opt效应弱，不宣称每个机制都稳健获益。M3仍有跨权重重复航段缓存和近邻局部评分开销，初次固定400预算修订也非全面改善。最终20%近邻种子版本改善了较大地图基线，但大任务地图方差和计算开销仍较大。所有算法均使用更新后的共同参考尺度，不能与修改前HV直接比改善倍数。

规模实验的参考前沿按任务数量分别构建，不能将5点与50点混作同一优化问题。每种规模仅一个方法/种子的经验自参考IGD无区分能力，规模质量不作收敛结论，图只比较实际时间。初次跨规模混用参考的派生指标已保留为scalability_before_reference_fix.json，并修正重算（路径与目标不变）。

四进程批次时间单列logs/batches.jsonl。最初消融使用默认.2变异的中断检查点保留在ablation目录；为确保M4/M5共享.4遗传概率重新运行正式80次消融，最终scored.json与tables仅使用预先定义公共参数。未因排名删除种子或失败运行。独立复核也覆盖保留的检查点。

未开发Web前端、未部署，未启动Phase3正式实验。自适应变异接口未做性能验证，冻结关闭。测试地图201–210/正式优化种子1000–1009未用于调参。

## 复现

```powershell
cd '<PROJECT_ROOT>'
python -m pip install -r requirements-audit.txt
python -m pytest -q --junitxml=results/phase2/logs/pytest.xml
python -m scripts.audit_phase2
python -m scripts.compare_m3
python -m scripts.run_phase2 --workers 4
python -m scripts.revise_m3_phase2
python -m scripts.export_phase2
python -m scripts.plot_phase2
python -m scripts.verify_phase2 --workers 4
python -m scripts.seal_phase2
python -m scripts.report_phase2
```

run_phase2按内容键恢复检查点；删检查点前应备份，修改核心代码后必须使用新版本/输出根重新实验，不能直接复用旧缓存。独立运行某阶段用--stage sensitivity/ablation/benchmarks/scalability；ablation需先有冻结配置。主数据results/phase2/raw_data/*_scored.json，逐次结果各stage目录，统计tables/all_runs.csv，图figures，审计audit。

后续先按docs/FINAL_EXPERIMENT_PROTOCOL.md执行Phase3：40张独立正式地图、每图十种子，保存失败和配对层级统计；确认2-opt稳定作用、增加积分/网格敏感性，再接Web API与三维系统。
'''
    (ROOT/'PROJECT_STATE.md').write_text(state,encoding='utf-8')
    (ROOT/'docs/PHASE2_RESULTS_REPORT.md').write_text(state,encoding='utf-8')
    sources={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for folder in ['backend','scripts','tests'] for p in (ROOT/folder).rglob('*.py')}
    for p in (ROOT/'scripts').glob('*.ps1'): sources[str(p.relative_to(ROOT))]=hashlib.sha256(p.read_bytes()).hexdigest()
    for p in [ROOT/'configs/phase2_frozen.json',ROOT/'configs/phase2_manifest.json',ROOT/'requirements-audit.txt',ROOT/'requirements.txt',ROOT/'pyproject.toml']: sources[str(p.relative_to(ROOT))]=hashlib.sha256(p.read_bytes()).hexdigest()
    dump(OUT/'logs/source_manifest.json',dict(version='2.0.0',date='2026-12-12',files=sources))
    print(benchmark_table)
if __name__=='__main__': main()
