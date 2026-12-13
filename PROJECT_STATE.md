# Hybrid A*–NSGA-II 科研工程接管入口

2026-12-13。暂定题目：A hybrid A*–NSGA-II approach for multi-objective multi-target UAV path planning；中文：基于混合 A*–NSGA-II 方法的无人机多任务点多目标路径规划。论文准备中；作者及顺序尚未确定，无开源许可证，默认私有仓库。

## 定位与稳定性

科研核心2.0.0，辅助Web5.0.0。网站仅为交互与科研可视化工具，不作为主要论文贡献。保留原本地目录、包名、API、组件、历史ZIP名称和实验命令；不开发网站、不重跑大规模正式实验、不修改冻结算法、参数及科研结果。本轮不撰写论文、课程报告或PPT。

原Phase5接管说明和软件README完整备份于docs/PHASE5_PROJECT_STATE.md和PHASE5_SOFTWARE_README.md；此前阶段快照继续保留。新的发布前本地快照及SHA在snapshots/phase5_pre_github_manifest.json，不上传其中的私人元数据。

## 科研事实

事实及统计从原始manifest/comparisons/descriptive/audit读取：40正式地图、1280主实验/960消融/375规模/42鲁棒性记录，2657记录/2417独立作业，43329独立审核路径。M5相对M4的HV提高41.76%、IGD降低58.43%，地图胜平负40/0/0与35/0/5。M5相对M3为53.26%与65.68%，40/0/0与38/0/2。块级Holm p=0.00390625；保留地图级与块级不同推断。A5均值优于A7、单机制未显著、2-opt收益不稳定、经验前沿与代理模型局限都必须保留。约30.98倍仅为固定染色体评价基准。

## 发布与证据

GitHub目标HanZhaojin111/Hybrid-NSGA-II-UAV；本地原工程无Git历史，独立发布副本位于publication/Hybrid-NSGA-II-UAV。只推送经审计的新历史，不使用force push。源码/正式图表/统计表普通Git，必要原始数据Release附件，清单与恢复脚本覆盖全部科研证据。原AeroOpt-AI ZIP与SHA本地不变，因含路径/主机元数据不直接上传，新附件单独命名并生成SHA。

实际远程commit/tag/Release、Actions及独立clone结果以results/github_release/publication_state.json、docs/GITHUB_RELEASE_REPORT.md和REMOTE_REPRODUCTION_REPORT.md为准；没有结果前不视为已发布成功。独立发布副本只去标识化私人元数据，原保护文件6551、历史检查点337和原软件包逐项核验，报告在results/github_release/audit。

## 后续论文入口

README.md / README_CN.md；claim_evidence.csv；figure_index.csv；docs/PAPER_ASSET_INDEX.md；ALGORITHM_SOURCE_INDEX.md；RESULTS_INDEX.md；REPRODUCIBILITY.md；DATA_AVAILABILITY.md；references.bib / REFERENCE_VERIFICATION.md；CITATION_STATUS.md。后续写作须在这些实际证据上进行，不补造原创性、发表状态或定量结论。

轻量验证：python -m scripts.research_smoke；核心测试见README。完整数据：python -m scripts.restore_research_data；随后--verify-only。正式重建命令只在复现clone运行，不能覆盖受保护原始档案。辅助Web仍可按原scripts/start_demo.ps1运行，本轮未修改其源码或功能。

## 实际发布与独立复现已完成

推荐Release：https://github.com/HanZhaojin111/Hybrid-NSGA-II-UAV/releases/tag/v5.0.1；v5.0.1发布提交：0d17001ee82cbaf0d1d9eba495a726244b26808e。v5.0.0保留并标注元数据XML问题，未移动标签；研究核心2.0.0、Web5.0.0不变。修订CI成功：https://github.com/HanZhaojin111/Hybrid-NSGA-II-UAV/actions/runs/49112150291。实际GitHub独立clone完成新venv安装、81项核心/档案测试、6项前端测试、五算法smoke、6335文件下载校验、统计读取、官方图件重建、独立8003服务/浏览器及全部Release附件下载SHA/CRC。当前main另含发布后证据记录，最新SHA以git rev-parse HEAD/本地publication_state.json为准。原始6551文件及337检查点均无变化。作者/CITATION及公开授权/许可证仍待用户确认。
