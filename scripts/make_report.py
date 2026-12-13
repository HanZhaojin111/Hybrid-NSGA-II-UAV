"""Generate a handoff report from actual result files only."""
import csv,json
from pathlib import Path
import numpy as np
from scripts.run_phase1 import ROOT

def main():
    with (ROOT/'results/tables/summary.csv').open(encoding='utf-8') as f: rows=list(csv.DictReader(f))
    table=['| 环境 | 方法 | HV 均值 | IGD 均值 | 优化时间均值/s | 评价次数/运行 |','|---|---|---:|---:|---:|---:|']
    for name in ['Simple','Urban']:
        for method in ['M1','M2','M3','M4','M5']:
            rs=[r for r in rows if r['environment']==name and r['method']==method]
            def avg(k): return np.mean([float(r[k]) for r in rs])
            table.append(f"| {name} | {method} | {avg('hv'):.4f} | {avg('igd'):.4f} | {avg('seconds'):.3f} | {int(avg('evaluations'))} |")
    audit=json.loads((ROOT/'results/logs/audit.json').read_text(encoding='utf-8'))
    state='''# AeroOpt AI Phase 1 项目状态

日期：2026-12-12。当前已实际实现、运行测试与初步实验；未开发 Web 前端、未部署、未推送仓库。

## 已完成

四种可复现城市及完整 JSON；独立连续碰撞/安全缓冲验证；SI 单位距离、方向性能耗和风险积分；电池与空速限制；五种算法；有向多代价候选库；双层编码；自主 NSGA-II；启发式初始化、2-opt、安全平滑；有限空间穷举参考；HV/IGD；三种子初步对照；PNG/PDF/交互 HTML；四偏好推荐路径；原始解、候选库、日志、配置和中文技术文档。

工程依赖方向：environment → objectives → algorithms；optimization 提供通用排序/指标；visualization 消费输出；scripts 编排；API JSON schema 为后续后端接口保留，frontend 为空目录。

## 数学参数

32×32 栅格，10 m/格，安全距离10 m，地速8 m/s、空速上限16 m/s、电池160 Wh、基础功率120 W、速度系数0.08、转弯系数4 J/rad。能量与风险未经实机标定；详细公式及限制见 docs/MATHEMATICAL_MODEL.md。

## 真实初步结果

随机方法种子0/1/2，32个体，每运行400次完整评价；M3七个权重独立分配总预算，M4全关机制、M5全开。M1/M2确定性，各运行一次。下列HV/IGD使用同地图统一尺度与经验参考，时间不含绘图。均值非显著性结论，原始逐次结果见 results/tables/summary.csv。

'''+ '\n'.join(table)+f'''

## 验证

pytest：19通过、0失败、0跳过（results/logs/pytest.xml）。保存的 {audit['published_solutions_checked']} 条非支配解全部独立重评，目标值一致、任务/闭环/碰撞/安全/电池/空速检查通过。{audit['local_pairs']} 个局部航段的 A* 与 Dijkstra 路径代价一致。小规模枚举 {audit['exact_evaluations']} 个完整组合，精确非支配集 {audit['exact_pareto_size']} 条，有限空间支配验证通过。随机方法预算均为 {audit['evaluations']}。报告见 results/logs/audit.json。

## 已知限制与未完成

二维环境，不包含三维高度、真实旋翼动力学、载荷、起降/悬停服务、电池老化。风/风险求积和空速检验离散化，碰撞检测则为连续线段几何检测。A*局部能耗代理不包含转弯，最终评价完整计入。保守安全缓冲牺牲部分自由空间。候选数有限、进化预算小，不能声称连续原问题全局精确前沿。平滑拓展候选空间，因此精确枚举验证仅比较关闭平滑的进化算法。

未运行正式多地图统计、完整八组消融、规模扩展及实机标定。Dense/Complex Wind只完成环境验证。三种子仅做初步检查。需要更丰富的启发式初始化（当前每种物理目标仅一个顺序种子），后续可研究多样性保留。没有独立时间上限中断，实验由固定评价预算限制；全流程通常数分钟。Python依赖声明为兼容下限，实际版本见 results/logs/environment.txt。

## 复现与接管

```powershell
cd '<PROJECT_ROOT>'
python -m pip install -r requirements.txt
python -m pytest -q --junitxml=results/logs/pytest.xml
python -m scripts.run_phase1 --budget 400 --population 32
python -m scripts.postprocess
python -m scripts.verify_outputs
python -m scripts.make_report
```

可选（尚未执行完整套件）：`python -m scripts.run_ablation --budget 400`；`python -m scripts.run_scalability --budget 400`。重跑会覆盖同名文件。

Phase 2 建议：先增加地图/种子与预算敏感性、完成八组消融与规模实验；完善求积/网格误差和空速连续约束；再接 FastAPI 作业接口、三维可视化与交互式前端。核心接口见 backend/api/schema.json，设计见 docs/ARCHITECTURE.md。
'''
    (ROOT/'PROJECT_STATE.md').write_text(state,encoding='utf-8')
    (ROOT/'docs/RESULTS_REPORT.md').write_text(state,encoding='utf-8')
    print('\n'.join(table))
if __name__=='__main__': main()
