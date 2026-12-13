# 基于混合 A*–NSGA-II 方法的无人机多任务点多目标路径规划

[English](README.md) | [简体中文](README_CN.md)

科研实现与可复现数值实验。论文状态：准备中（Manuscript in preparation）。英文暂定题目：A hybrid A*–NSGA-II approach for multi-objective multi-target UAV path planning。

## 1. 研究概述

源于同济大学《人工智能基础》课程第七题，研究单架无人机的多任务访问点与多目标路径规划。核心方法为 **Hybrid A*–NSGA-II**，科研核心2.0.0，辅助Web5.0.0。仓库名称Hybrid-NSGA-II-UAV；AeroOpt-AI仅为历史软件工程名称，旧文件名、版本、导入路径不改。主要研究产出为论文，网站只是辅助可视化。暂定题目不表示原创性已通过完整文献综述证明，也不表示论文已经投稿或发表。

## 2. 问题与模型

$$
\min_P \mathbf F(P)=[D(P),E(P),R(P)].
$$
$$
D(P)=\sum_i\|p_{i+1}-p_i\|_2,\quad
E(P)=\frac{\sum_j(P_0+k\|v_g-w_j\|^3)\Delta t_j+\lambda_\theta\sum_i|\Delta\theta_i|}{3600},\quad
R(P)\approx\sum_j\rho_j\Delta s_j.
$$

距离单位m，能耗Wh，无量纲风险场的路径积分单位m，风险不是事故概率。二维固定高度显示、固定地速8m/s，10m栅格；默认基础功率120W、空速立方系数0.08、转角代价4J/rad、电池160Wh、最大空速16m/s。采用不超过5m的复合中点积分与双线性场插值。约束包括指定任务序列完整执行、闭环返航、闭合方格碰撞、安全缓冲、电池和连续空速。途经其他任务坐标不算执行。[数学模型](docs/MATHEMATICAL_MODEL.md)。

## 3. 方法

有向多代价A*为每个有向任务点对生成最多四条去重候选，正反向分别搜索。A*的局部能耗代价为保守空速上界代理，不等同于完整路线积分，也不含连接转弯。双层染色体联合优化任务排列与航段候选编号。NSGA-II包含约束支配、非支配排序、拥挤距离、OX、变异与父子精英保留；混合方法加入启发式初始化、多目标非劣2-opt提案和逐任务航段安全平滑，维护真实可行非支配档案。不声称A*、NSGA-II、OX或2-opt由本项目首创。

![实际算法框架与编码](results/phase3/figures/Figure01_architecture_encoding.png)

M1最近邻+Dijkstra；M2最近邻+A*；M3七权重独立GA+A*；M4标准NSGA-II；M5 Hybrid A*–NSGA-II。[函数级源码索引](docs/ALGORITHM_SOURCE_INDEX.md)。

## 4. 实验设置

四环境Simple/Urban/Dense/Complex Wind，各10张正式地图；生成种子201–210，随机优化种子1000–1009。M1/M2每图各一次，不复制为十个样本。主实验/消融预算4000，请求种群64；规模/鲁棒性预算1000。M4/M5交叉0.9、变异0.4；M3交叉0.7、变异0.4。M5启发式比例向下取整40%、局部提案频率10%、保持事前冻结A7。缓存命中、平滑与局部提案均消耗完整路线逻辑预算，预计算与真实耗时单列。

主实验1280记录、消融960（其中240为A0/A7别名）、规模375、鲁棒性42；合计2657记录、2417独立作业，独立复核43329条保存路径，最大50任务点。详见[正式协议](docs/FINAL_EXPERIMENT_PROTOCOL.md)。

## 5. 正式结果

改善百分比为总体均值之比，不是逐地图百分比的平均。胜平负是地图均值方向，不代表逐图显著。CI为绝对改善的生成种子块95%区间，p为块级双侧Wilcoxon及对应族Holm校正。

|比较|指标|均值比改善|地图胜/平/负|块级95%CI|块级Holm p|
|---|---|---:|---|---|---:|
|M5 vs M4|HV|41.76%|40/0/0|[0.280892, 0.367174]|0.00390625|
|M5 vs M4|IGD|58.43%|35/0/5|[0.070083, 0.120416]|0.00390625|
|M5 vs M3|HV|53.26%|40/0/0|[0.330490, 0.444346]|0.00390625|
|M5 vs M3|IGD|65.68%|38/0/2|[0.096997, 0.164584]|0.00390625|

|环境|M4 HV均值±SD|M5 HV均值±SD|M4 IGD均值±SD|M5 IGD均值±SD|
|---|---:|---:|---:|---:|
|Simple|0.8457 ± 0.1720|1.0335 ± 0.1732|0.0448 ± 0.0284|0.0155 ± 0.0153|
|Urban|0.8150 ± 0.2096|1.1028 ± 0.1278|0.1201 ± 0.0783|0.0887 ± 0.0752|
|Dense|0.7475 ± 0.1813|1.1398 ± 0.1039|0.1819 ± 0.0749|0.0855 ± 0.0608|
|Complex Wind|0.7184 ± 0.2135|1.1561 ± 0.1599|0.3010 ± 0.1528|0.0797 ± 0.0903|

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

```bash
git clone https://github.com/HanZhaojin111/Hybrid-NSGA-II-UAV.git
cd Hybrid-NSGA-II-UAV
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
python -m pip install -r requirements-phase3-lock.txt
python -m scripts.research_smoke --output results/reproduction_smoke
python -m pytest -q tests/test_core.py tests/test_phase2.py tests/test_phase3.py tests/test_phase3_analysis.py
```

小实验产生真实可行非支配路线、独立审核和实际前沿图，明确不进入正式统计。

## 10. 科研复现

仓库默认私有，需获授权并通过GitHub登录后获取完整数据：

```bash
# Private repository: authenticate to GitHub first (gh auth login).
python -m scripts.restore_research_data
python -m scripts.restore_research_data --verify-only
python -m scripts.run_phase3 status
```

```bash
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
```

完整计算涉及2417作业；不要用完整实验代替smoke。已有SHA有效的记录会校验复用，同一命令可断点续跑。`scripts.finalize_phase3`还包括历史计时修复，只在独立复现副本使用，不对原始档案执行。本轮没有重新跑大规模正式实验。[复现指南](docs/REPRODUCIBILITY.md)、[数据可用性](docs/DATA_AVAILABILITY.md)。

## 11. 辅助系统

保留现有FastAPI/React辅助可视化工具，不作为主要科研贡献。恢复数据后安装requirements-web-lock.txt，在frontend执行npm ci、npm run build，回根目录执行python -m backend.api.webapp；访问http://127.0.0.1:8000。Windows可用scripts/start_demo.ps1。[仿真边界](docs/ADVANCED_SIMULATION.md)。

## 12. 局限

二维固定地速代理模型；能耗未实机标定，风险不是事故概率；有限候选及平滑不证明连续空间全局最优；IGD为经验参考前沿；结论限于实际模型与预算。相关生成器结构和3块消融限制独立机制推断。历史约30.98倍仅为固定染色体评价基准，不是端到端提速。辅助续程每合成任务一次，仅任务完成栅格位置；非连续实时控制，多版本续程独立导入尚未实现。旧阶段文档的“尚无Web”等说明只代表当时阶段。

## 13. 参考文献

- Hart, Nilsson and Raphael (1968), *A Formal Basis for the Heuristic Determination of Minimum Cost Paths*. [DOI](https://doi.org/10.1109/TSSC.1968.300136).
- Deb, Pratap, Agarwal and Meyarivan (2002), *A fast and elitist multiobjective genetic algorithm: NSGA-II*. [DOI](https://doi.org/10.1109/4235.996017).
- Zeng, Xu and Zhang (2019), *Energy Minimization for Wireless Communication With Rotary-Wing UAV*. [DOI](https://doi.org/10.1109/TWC.2019.2902559). Background only: its full rotorcraft propulsion model is not implemented here.

See [verified bibliography](references.bib) and [metadata verification](docs/REFERENCE_VERIFICATION.md).

## 14. 引用与授权

当前仅引用代码仓库题名、URL及版本：https://github.com/HanZhaojin111/Hybrid-NSGA-II-UAV，v5.0.0；不提供虚假论文DOI或期刊信息。作者顺序经用户确认尚未确定，暂不伪造CITATION.cff，见[Citation状态](docs/CITATION_STATUS.md)。默认私有，未选择开源许可证；私有上传不构成开源授权。
