# AeroOpt AI Phase 5 — 最终软件接管入口

2026-12-13。Web版本5.0.0；科研核心2.0.0 / M3 nn-seeded-v2。工程仍为<PROJECT_ROOT>。网站http://127.0.0.1:8000，API/api/docs，只绑定本机，无公网发布。

## 当前成果

八页保留并精修：总览、真实五算法规划、环境编辑、多目标决策、飞行仿真、正式科研、算法教学、任务历史。新增程序化精确栅格建筑立面/屋顶/道路装饰、三档画质、五视角和重置、四曲线积分遥测、实际任务事件、合成环境事件续程、双方案地图叠加/差值和平行坐标、本地KaTeX与算子教学、独立物理复核档案、打印报告。

续程为Web专用OpenRoute NSGA-II，保留已执行任务/旧环境前缀积分、当前栅格中心、已耗电和剩余电池；新环境有独立模型哈希，重建候选库、新未来独立验证。旧未来失效后锁定播放；预算内无解不伪装成功。每合成任务支持一次环境变化，仅任务完成事件时刻，不是连续实时控制。多版本续程暂不接受独立档案导入，原Web历史完整保存。

## 启动、停止和验证

```powershell
powershell -ExecutionPolicy Bypass -File scripts/start_demo.ps1
powershell -ExecutionPolicy Bypass -File scripts/start_web.ps1 -NoBuild
powershell -ExecutionPolicy Bypass -File scripts/stop_web.ps1
powershell -ExecutionPolicy Bypass -File scripts/test_web.ps1
python -m scripts.audit_phase5
```

双击Start AeroOpt.bat可启动答辩。本机已有依赖和dist；新机先setup_web.ps1 -RuntimeOnly（首次安装需网络/本地依赖库），之后运行无需Node或互联网。版本不是免安装EXE。2并发/8队列/600秒，取消真实计算进程；记录在results/web_runs，日志results/phase5/logs。

## 正式科研保护

Phase4完整快照snapshots/phase4_20261213.zip，7107文件；SHA256 bff6ce4920bd4aab20ddff04361ca3b9f0290cfd18876cddc4a5bc267fc1188c。Phase3保护6551文件与337历史检查点逐文件不变，冻结核心、40地图、2657记录/2417作业、43329审核路径及统计不改。原LIMITATIONS.md受保护保持原字节，当前新增限制见ADVANCED_SIMULATION和PHASE5_FINAL_SYSTEM_REPORT。

M5相对M4：HV提高41.76%、40/0/0；IGD降低58.43%、35/0/5。A5均值优于A7、单机制未显著等保留。约30.98倍只对应历史固定染色体评价基准，不代表全系统。新增Web结果和Phase5实测不进入正式统计。

## 验收证据

Python115、前端逻辑6、Playwright18实际通过，包含原有全部测试。另有真实HTTP续程与预算内无档案、低电量停止、末帧/积分单调性；离线阻断外部请求；真实ZIP干净目录启动/新规划/队列/并发/取消/重启/超时。详见docs/FINAL_TEST_REPORT及results/phase5/{tests,audit,logs}。

性能按同机同协议启动Phase4快照8002与当前8000测量：首屏Canvas约3167→1024ms；健康API约9.58→7.13ms；切页标题中位约677→871ms；18次切页后JS堆约29.25→31.61MiB；软件渲染RAF均值14.80→14.92fps。构建增加本地公式/字体与遥测，不宣称所有指标改善；低性能现场选低画质或2D。前后原始数据和首次不利记录均保留在performance目录。

## 交付和Phase6

演示包release/AeroOpt-AI-5.0.0.zip；研究源代码包release/AeroOpt-AI-5.0.0-research-source.zip。最终SHA及大小看results/phase5/reports/release.json；实际最终ZIP独立验收看audit/clean_release.json。完整原工程及所有快照继续保留。

文档：PHASE5_FINAL_SYSTEM_REPORT、ADVANCED_SIMULATION、FINAL_DEMO_GUIDE、FINAL_TEST_REPORT、RELEASE_GUIDE、WEB_USER_GUIDE；旧Phase4状态和README副本在docs/PHASE4_PROJECT_STATE.md、PHASE4_README.md。本轮源码清单audit/changed_files.json。

素材：results/phase5/screenshots/before、after、presentation，before_after_contact_sheet.jpg，reports/verified_flight_demo.webm及materials_index.md、phase6_core_data.json；原科研20组PNG/PDF/交互图在results/phase3/figures，流程编码Figure01、代表路线Figure03、全部正式表statistics/tables保留。

下一阶段制作最终课程报告和答辩PPT，不再无限扩展软件。必须保留二维/固定高度/代理模型、经验前沿、统计层级和不利结果说明；不能称真实三维自主飞行、实机控制或真实事故概率。
