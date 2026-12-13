# AeroOpt AI — Web 5.0.0

同济大学《人工智能基础》课程项目：无人机距离、风场能耗及风险三目标路径规划。现有科研工程上完成八页本地Web系统、高级回放、合成事件重求解和可复核交付。冻结算法核心仍为2.0.0。

本机地址：http://127.0.0.1:8000；接口文档：http://127.0.0.1:8000/api/docs。

## 启动

已有依赖的当前机器可双击`Start AeroOpt.bat`，或：

```powershell
powershell -ExecutionPolicy Bypass -File scripts/start_demo.ps1
# 无浏览器自动打开
powershell -ExecutionPolicy Bypass -File scripts/start_web.ps1 -NoBuild
# 停止本项目记录的服务
powershell -ExecutionPolicy Bypass -File scripts/stop_web.ps1
```

首次换机：Python3.13，`scripts/setup_web.ps1 -RuntimeOnly`安装后台依赖后运行已有dist；首次安装需联网或本地wheel库。开发前端需Node与npm ci。运行时字体、图标、Three、Plotly、KaTeX和历史数据全部本地化。交付不是免安装EXE。

## 功能与来源

系统总览、真实在线五算法规划、米制环境编辑、Pareto/平行坐标/双路线对比、三维飞行与真实积分遥测、正式科研中心、算法教学、任务历史与JSON/CSV/HTML。后台实际计算进程支持2并发、8队列、600秒超时、取消和重启恢复。新Web作业独立保存results/web_runs；Phase5验收结果位于results/phase5。

合成事件续程保留已执行任务、当前位置和已耗电，显式使旧未来失效，新未来独立验证。每任务一次、任务完成事件决策点；Web开路径NSGA-II适配器，不属于连续控制。单环境完整档案可独立导入并重算；多版本续程需保留原机历史。

所有显示高度、建筑立面和旋翼均为可视化；模型为二维固定高度、固定地速、代理能耗/风险，不能声称真实三维自主飞行或真实事故概率。

## 科研事实

40正式地图、2417独立作业/2657实验记录、43329独立审核路径、337历史检查点。M5相对M4的HV提高41.76%、IGD降低58.43%；胜平负40/0/0、35/0/5。正式统计和冻结算法保持；不利地图、A5优于A7、单机制未显著均保留。约30.98倍仅为固定染色体评价历史基准。原研究可复现说明见docs/PHASE4_README.md、PHASE3_FINAL_RESULTS.md和FINAL_EXPERIMENT_PROTOCOL.md。

## 验证和交付

```powershell
powershell -ExecutionPolicy Bypass -File scripts/test_web.ps1
python -m scripts.audit_phase5
python -m scripts.build_release_phase5
python -m scripts.verify_release_phase5
```

115 Python、6前端逻辑、18真实浏览器场景；最终记录、性能实测和局限见docs/FINAL_TEST_REPORT.md。轻量演示包`release/AeroOpt-AI-5.0.0.zip`，完整研究源代码包`release/AeroOpt-AI-5.0.0-research-source.zip`，SHA256见results/phase5/reports/release.json。独立目录实跑证据见results/phase5/audit/clean_release.json。

## 接管入口

PROJECT_STATE.md；docs/PHASE5_FINAL_SYSTEM_REPORT.md；ADVANCED_SIMULATION.md；FINAL_DEMO_GUIDE.md；RELEASE_GUIDE.md；WEB_USER_GUIDE.md。Phase6素材索引results/phase5/reports/materials_index.md。Phase4完整快照snapshots/phase4_20261213.zip；Phase3及更早快照继续保留。下一阶段制作正式课程报告与答辩PPT，不在本轮制作最终成稿。
