# AeroOpt AI — 无人机多目标智能路径规划系统

同济大学《人工智能基础》课程项目。Phase4已实现React全栈工作台、真实五算法在线求解、二维地图编辑、三维轨迹回放、帕累托决策和正式科研数据中心。

## 一键打开

```powershell
cd '<PROJECT_ROOT>'
powershell -ExecutionPolicy Bypass -File scripts/start_web.ps1
```

网站：http://127.0.0.1:8000　API文档：http://127.0.0.1:8000/api/docs

当前机器依赖已安装；新机执行scripts/setup_web.ps1 -WithBrowserTests。停止scripts/stop_web.ps1；开发scripts/start_web.ps1 -Dev（5173+8000）；正式构建scripts/build_web.ps1；全部验证scripts/test_web.ps1。启动优先采用项目.venv，否则使用当前Python和已有.vendor。安装需要网络，安装后基本演示使用本地资源。

## 查看与接管

- [PROJECT_STATE](PROJECT_STATE.md)：当前接管、证据和Phase5边界。
- [使用指南](docs/WEB_USER_GUIDE.md)、[架构](docs/WEB_ARCHITECTURE.md)、[API](docs/WEB_API_REFERENCE.md)、[测试与性能报告](docs/WEB_TEST_REPORT.md)、[答辩路线](docs/WEB_DEMO_GUIDE.md)。
- results/phase4：实际截图、日志、测试、性能与最终交付核验；results/web_runs：独立用户作业/环境/缓存。
- frontend：React/TypeScript/Vite、Three.js/R3F、Plotly、Zustand；backend/api/web_*：FastAPI和有界后台求解。依赖精确锁定，原核心未改动。

## 科研结果与复现

原始Phase1/2/3保持原目录；Phase3完整快照在snapshots。正式研究见[PHASE3_FINAL_RESULTS](docs/PHASE3_FINAL_RESULTS.md)、[统计解释](docs/STATISTICAL_ANALYSIS.md)、[最终算法](docs/FINAL_ALGORITHM.md)。40地图、2657记录、2417独立作业、43329条独立复核路径；参数和源哈希见configs/phase3_frozen.json。

```powershell
python -m scripts.run_phase3 status
python -m scripts.run_phase3 run --workers 16
# 完整科研流程（已有作业通过SHA后复用）
powershell -ExecutionPolicy Bypass -File scripts/run_all_phase3.ps1 -Workers 16
```

Web接口只读正式科研数据，在线任务不覆盖正式结果。历史演示、当前计算和用户缓存明确区分，不伪造前沿、进度、收益或实机能力。当前为二维固定高度代理模型的三维可视化；没有公网发布、真实无人机控制或动态障碍重规划。
