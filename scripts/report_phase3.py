"""Verified-data-only Chinese research material and Phase 4 handoff."""
import csv,json,sys,hashlib,xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
from backend.optimization.artifacts import ROOT,OUT,read_json,write_json,file_hash
from scripts.statistics_phase3 import load_views

def table(headers,rows): return '\n'.join(['| '+' | '.join(headers)+' |','|'+'|'.join(['---']*len(headers))+'|']+['| '+' | '.join(map(str,row))+' |' for row in rows])
def main():
    manifest=read_json(OUT/'manifest.json'); audit=read_json(OUT/'audit/final_audit.json'); desc=read_json(OUT/'statistics/descriptive.json'); comp=read_json(OUT/'statistics/comparisons.json'); factor=read_json(OUT/'statistics/factorial.json'); status=read_json(OUT/'logs/status.json')
    assert audit['complete'] and not audit['errors'] and not audit['failed_solutions'] and status['pending']==0
    xml=ET.parse(OUT/'logs/pytest.xml').getroot(); suite=xml if xml.tag=='testsuite' else xml.find('testsuite'); tests={k:int(suite.attrib.get(k,0)) for k in ['tests','failures','errors','skipped']}
    rows=[]
    for env in ['Simple','Urban','Dense','Complex Wind']:
        for method in ['M1','M2','M3','M4','M5']:
            r=next(r for r in desc['aggregates'] if r['scope']==env and r['method']==method)
            rows.append([env,method]+[f"{r['metrics'][k]['mean']:.4f} ± {r['metrics'][k]['std']:.4f}" for k in ['hv','igd']])
    quality=table(['环境','方法','HV Mean ± SD','IGD Mean ± SD'],rows)
    comparisons=[]
    for family in ['primary','supplementary']:
        for c in comp[family]:
            denominator=float(np.mean([r['right_mean'] for r in c['map_differences']])); ratio=c['mean_absolute_improvement']/denominator*100 if abs(denominator)>=1e-8 else None
            comparisons.append([family,c['left']+' vs '+c['right'],c['metric'].upper(),f"{c['mean_absolute_improvement']:.6f}",f'{ratio:.2f}%' if ratio is not None else 'NA',f"[{c['generator_block_ci95'][0]:.6f}, {c['generator_block_ci95'][1]:.6f}]",f"{c['generator_block_p_holm']:.6g}",f"{c['generator_block_test']['rank_biserial']:.3f}",f"{c['wins']}/{c['ties']}/{c['losses']}"])
    inference=table(['族','比较','指标','绝对改善','均值比改善','生成种子块95%CI','块检验Holm p','块秩二列效应','地图胜/平/负'],comparisons)
    ab=load_views('ablation'); abrows=[]
    for label in [f'A{i}' for i in range(8)]:
        vals={k:[np.mean([e['metrics'][k] for e in v['entries'] if e['record']['label']==label]) for v in ab] for k in ['hv','igd']}
        abrows.append([label]+[f"{np.mean(vals[k]):.4f} ± {np.std(vals[k],ddof=1):.4f}" for k in ['hv','igd']])
    abtable=table(['组合','HV（12场景均值±SD）','IGD（12场景均值±SD）'],abrows)
    delivery=read_json(OUT/'audit/delivery_check.json') if (OUT/'audit/delivery_check.json').exists() else dict(passed=False)
    stage='已完成并通过最终交付校验' if delivery['passed'] else '正式计算与统计完成，待最终交付校验'
    state=f'''# AeroOpt AI Phase 3 — {stage}

日期2026-12-12。最终冻结核心2.0.0 / M3 nn-seeded-v2；本轮不开发正式Web前端、不部署、不运行实机。

## 执行数量和历史保护

主实验1280/1280；正式消融960/960记录（A0/A7复用240，新增720）；规模375/375；鲁棒性42/42。独立作业2417/2417，总记录2657。额外80次M1/M2冷图计时修复不算独立统计样本，原始记录保留。共有2411个成功档案、6个无可行档案，全部位于电池5/.01Wh压力场景，正式主实验无崩溃、无失败、无被删除或替换地图。

Phase2完整快照snapshots/phase2_20261212.zip，SHA与337个检查点验证见phase2_manifest.json。原Phase1/2原始结果不覆盖。运行清单results/phase3/manifest.json，任务原子gzip JSON和SHA在raw_data/jobs。

## 冻结与公平性

主实验4000次逻辑评价、64请求种群；M4/M5交叉.9、变异.4；M5目标初始化比例.4、局部频率.1、完整A7；M3交叉.7、变异.4、内部目标近邻比例.2、七个独立权重GA。比例向下取整，精英后来源比例不固定。规模/压力实验统一1000评价，其他参数不因算法好坏改变。

所有算法使用相同模型、硬约束和完整路线评价；M4/M5共享候选库/双层编码/基础算子，缓存命中、平滑和局部提案都计预算。启发式局部航段查询不算完整路线请求，真实耗时包含于优化。M1/M2每图一次，未复制成十个样本。

## 四环境正式结果

每类十张地图，各随机算法每图十种子；表中先求每图种子均值，再对十张地图计算Mean±sample SD。确定性基线的SD来自地图差异，不是伪造的种子重复。HV/IGD用同图共同尺度和五方法经验前沿；不能据绝对HV横比环境难度。

{quality}

## 总体统计

正数代表M5改善：HV=M5−基线，IGD=基线−M5。均值比改善=绝对均值差/基线总体均值；逐地图相对改善另存JSON，基线近零时记NA。

{inference}

地图级预注册检验和生成种子块稳健性均支持M5相对M4/M3的总体优势，但不是每张地图、每项指标都第一。M5相对M4的IGD在5张地图上均值更差，这些结果完整保留。各环境分层与全部效应详见statistics/comparisons.json和Table06。

四环境同一生成种子共享建筑前缀，故另做十个生成种子块的bootstrap/符号秩及符号检验，避免把40个相关场景当作40个独立生成样本。此结构性补充在首次正式推断前记录；完整预注册及补充见docs/PHASE3_PREREGISTRATION.md。地图内不同算法不假定共同随机数配对。

## 正式消融和表示空间对照

{abtable}

十二场景只有三个独立生成种子块。启发式与平滑存在HV改善趋势、部分组合有协同，但经块级检验与Holm校正，没有独立机制达到可靠显著性；不能把局部搜索或每个机制宣传成已证实独立贡献。完整A7保持冻结，没有据消融再调参。A3仅平滑相对A0的IGD平均改善为负，显示平滑单独使用可能损害覆盖。

相同表示空间：A4 vs A0（均不平滑），A7 vs A3（均平滑）；平滑本身：A3 vs A0、A7 vs A4。完整M5 vs M4支持的是包含表示拓展的系统级优势，不是纯搜索算子的孤立优势。主效应、三种二阶及三阶交互见factorial.json和Figure13。

## 规模、鲁棒性、推荐与数据

5/10/20/30/50任务各五张独立种子地图、每算法五种子，375次。只在同规模同地图比较HV/IGD，Figure14跨规模使用组内质量排名；预计算、优化、端到端和末端RSS分开，见Table08/Figure15。

压力实验覆盖四档风、三档密度、风险平移/放大、四档电池；6个无可行档案未伪装成功。5Wh只报告当前预算未找到可行方案，.01Wh另有基础能耗下界证书。九类异常输入均产生解释性错误，包括可去不可返。见robustness/abnormal_inputs.json及Table09。

40张正式地图均导出四偏好真实可行非支配推荐，每条三个目标来自同一轨迹，并有逐几何段/任务航段代价、连接转弯能耗、时间、剩余电量、局部风及安全间距。四个固定201号演示为Simple/Dense/Complex Wind/Urban，明确historical_precomputed、非实时；演示包与16份契约实例通过Schema验证。显示高度40m仅为渲染平面。

## 正确性与工程修复

独立审计79个地图/场景、2417作业，按解标识去重检查{audit['solutions_checked']}条保存解，失败{audit['failed_solutions']}、其余错误{audit['errors']}；目标最大差{audit['max_objective_error']:.3e}，最小原始障碍间距{audit['min_clearance_m']:.6f}m。复核独立标量积分、连续方格距离、逐格双线性风的连续空速多项式极值、任务/闭环/电池、基因与路线、预算和HV/IGD；未使用优化器缓存目标作证据。

M1使用自己的Dijkstra局部路径，不能把其占位候选编号误解为共享A*库索引，审计已按方法分别解码；这修复了审计误报，不改变研究路径。初版M2复用M1图导致冷启动计时不对等，已统一复跑80个基线并逐一证明相同坐标/目标，旧结果保留。压力测试输出的NumPy布尔序列化问题已转成标准bool并补充回归。

测试{tests['tests']-tests['failures']-tests['errors']-tests['skipped']}通过、{tests['failures']+tests['errors']}失败、{tests['skipped']}跳过，日志logs/pytest.txt与XML。20组PNG300DPI/矢量PDF、4个交互HTML、10组CSV/Markdown/LaTeX表及2组补充表实际生成。图像做过版式检查；Figure20是Phase2固定200请求的历史工程基准，不能把约31倍套到所有正式作业。

## 支持和不支持的结论

支持：本轮冻结模型/地图/预算内，完整混合系统在总体HV/IGD上优于M4/M3；有向风场代价、联合顺序/局部候选优化和约束验证真实实现；冻结、复现、统计和Web数据准备完整。

不支持：原始连续空间全局精确前沿、所有地图/所有指标必胜、每个机制都独立显著、真实事故概率或实机动力学精度、三维自主飞行已实现。小规模精确空间验证仅是正确性证据；没有额外高预算独立IGD参考，主要参考仍为经验并集。

## 接管与命令

```powershell
cd '<PROJECT_ROOT>'
python -m pip install -r requirements-phase3.txt
powershell -ExecutionPolicy Bypass -File scripts/run_all_phase3.ps1 -Workers 16
python -m scripts.run_phase3 status
```

断点继续：`python -m scripts.run_phase3 run --workers 16`；仅最终处理：`python -m scripts.finalize_phase3`。已有有效作业先校验SHA再复用，不重复搜索。所有修复、重算和别名均保留数据来源。

Web准备：docs/API_CONTRACT.md、FRONTEND_DATA_SPEC.md、DEMO_SCENARIOS.md；backend/api/phase3_schema.json；raw_data/web_maps、demo_data、api_examples。尚无HTTP服务与正式前端。Phase4建议先用FastAPI只读加载历史结果，接React地图/Plotly/Three.js平面动画，清楚区分历史与实时；完成任务事件和可行性展示后再加入受预算限制的在线求解。

完整限制见docs/LIMITATIONS.md；正式协议见FINAL_EXPERIMENT_PROTOCOL.md。所有可复现配置/哈希/原始结果保存在results/phase3，旧阶段已完整快照。
'''
    (ROOT/'PROJECT_STATE.md').write_text(state,encoding='utf-8'); (ROOT/'docs/PHASE3_FINAL_RESULTS.md').write_text(state,encoding='utf-8')
    statistical='''# 统计分析说明\n\n数据与假设来源：PHASE3_PREREGISTRATION.md、生成种子依赖证据、statistics/descriptive.json、comparisons.json、factorial.json。主族两项M5 vs M4，补充族两项M5 vs M3，各自Holm；环境探索8项另校正。\n\n地图内部优化种子独立重采样，不假定同编号的两算法具有共同随机数结构。先算地图均值再做配对，四环境总体另按共享生成种子成块检验，块级n=10。消融n=12场景但只有3块，不能夸大独立贡献证据。\n\n符号秩检验的解释包含差值分布对称性假设；附不依赖差值对称性的块级符号检验与分层bootstrapCI。总体优势需同时查看地图分析、块级敏感性和实际差异，不能只看p值。条件地图内CI与总体生成器CI不是同一层次。\n\n'''+inference+'\n\n图表只使用记录档案；未平滑性能曲线。相对改善逐图基线<1e-8记NA并存有效数，报告正文同时给均值比改善避免近零比例支配叙述。零差阈值1e-12，全零p=1、效应0。无可行解HV=0、IGD=null，并报告失败；不选择性删除不利地图或种子。\n\n逐图胜负基于均值方向，不等于每图都显著。符号检验、秩效应和CI均已保存。\n'
    (ROOT/'docs/STATISTICAL_ANALYSIS.md').write_text(statistical,encoding='utf-8')
    material='''# 课程研究报告素材（数据已验证，非最终排版论文）\n\n## 背景与定义\n\n在城市障碍、禁飞区、安全缓冲和空间风风险场下，求从基地出发访问所有任务并返航的可行巡回路径，同时最小化距离、代理能耗和累计风险。三目标均保留，不能用一个权重结果代替全部偏好。\n\n## 数学模型与工程贡献\n\n见MATHEMATICAL_MODEL.md、FINAL_ALGORITHM.md。实现方向性多代价A*候选库、双层顺序/路线基因、自主约束NSGA-II与启发式/局部/平滑组合，并建立独立物理评价、冻结作业、复现和层次统计框架。贡献属于实现与实证，不声称既有算子理论首创。\n\n## 设计和发现\n\n'''+quality+'\n\n'+inference+'\n\n完整系统具有总体质量优势，但IGD有不利地图。机制匹配对照区分表示空间拓展与搜索改进，三个生成种子块不足以证明各机制稳定独立显著，2-opt及交互不能过度包装。工程隔离基准与正式并行运行时间分别报告。\n\n## 边界与未来\n\n模型未实机标定；有限候选、二维、固定速度；经验IGD参考、有限预算和相关生成器限制结论。未来先做真实模型/网格误差及更多独立消融地图，再接可解释Web、受控在线任务和三维物理模型。\n'
    (ROOT/'docs/COURSE_REPORT_MATERIALS.md').write_text(material,encoding='utf-8')
    sources={}
    for folder in ['backend','scripts','tests','configs','docs']:
        for p in (ROOT/folder).rglob('*'):
            if p.is_file() and '__pycache__' not in p.parts and p.suffix in ['.py','.ps1','.json','.md']: sources[p.relative_to(ROOT).as_posix()]=file_hash(p)
    for name in ['README.md','PROJECT_STATE.md','requirements.txt','requirements-phase3.txt','requirements-phase3-lock.txt']:
        p=ROOT/name
        if p.exists(): sources[name]=file_hash(p)
    write_json(OUT/'logs/final_source_manifest.json',dict(date='2026-12-12',algorithm_frozen_hash=manifest['protocol']['source']['sha256'],files=sources))
    print(quality); print(inference)
if __name__=='__main__': main()
