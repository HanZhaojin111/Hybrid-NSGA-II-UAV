# AeroOpt AI Web 架构 · Phase 4

2026-12-13，现有研究工程上的独立Web层。数值核心沿用2.0.0 / M3 nn-seeded-v2。

## 运行结构

浏览器 → FastAPI HTTP边界 → 只读科研适配器 / 自定义环境适配器 / 有界作业管理器 → 独立Python进程 → 冻结算法 → 独立物理复核 → Web原子结果 → 共享前端状态。

- 前端：React 19、TypeScript、Vite、Zustand、Three.js / React Three Fiber / Drei、Plotly、Lucide；精确版本见frontend/package-lock.json。使用本地CSS设计系统，没有引入不必要的UI依赖。
- 后端：FastAPI / Pydantic / Uvicorn；版本见requirements-web-lock.txt。结构化本地JSON，无数据库、外部地图、付费API或CDN依赖。
- 正式构建由FastAPI静态托管，统一入口http://127.0.0.1:8000，HTTP接口前缀/api。开发模式为8000后端与5173 Vite代理，前后端均支持热更新。

## 文件职责

| 文件 | 职责 |
|---|---|
| backend/api/webapp.py | HTTP路由、错误、体积限制、CORS、白名单导出、静态页面 |
| web_models.py | 有界Pydantic请求模型；拒绝额外参数与非有限数 |
| web_data.py | 正式数据只读适配、自定义安全栅格、生成环境、派生摘要 |
| web_jobs.py | 2进程并发、8作业队列上限、600秒上限、取消、重启恢复 |
| web_worker.py | 调用五种原算法、采集真实阶段/计数、独立审核、飞行遥测 |
| web_storage.py | Web专用原子写入；Windows读写占用时有限重试 |
| frontend/src/state.ts | 当前环境、档案、solution_id、播放时间、图层及页面共享 |
| Map2D.tsx / Scene.tsx | 真实米制地图；三维栅格实例、纹理标签、轨迹与无人机 |
| Planning / Editor / Analytics / Simulation | 规划、编辑、解集决策、物理时间回放 |
| Lab / Explorer / History | 科研数据、真实教学算法、在线档案与导出重载 |

## 科研保护与数据来源

Phase3完整快照：snapshots/phase3_20261213.zip；逐文件及ZIP SHA256见phase3_manifest.json。此前PROJECT_STATE另存docs/PHASE3_PROJECT_STATE.md。

Web不写results/phase1、phase2或phase3，不修改冻结算法、物理模型或正式参数。results/web_runs包含用户环境、作业、缓存和错误；results/phase4包含测试、日志、截图与交付清单。

来源明确分为：historical_experiment_union（同图正式经验并集）、historical_precomputed（固定历史演示）、live_computation（本次真实求解）、user_history_cache（已保存用户计算）。复用候选库不等于复用优化结果；完整结果缓存命中明确标注来源。

## 在线求解与取消

每次提交分配UUID作业，保存请求、有效选项和完整环境身份。独立进程执行，API线程不执行优化循环。候选库阶段显示实际完成搜索数；优化阶段采集Evaluator实际请求数，M3递归子运行累计计数。只在Web进程中包装观察函数，不修改核心源文件或数值结果；无法提供细分进度时只显示阶段与计时。

最多2个进程、8个等待及运行作业，每进程数值线程数为1，运行上限600秒。取消实际terminate并wait进程，再保存cancelled。服务重启将残留queued/running记录标记interrupted，不伪造恢复进度；重新提交可复用正确缓存。

正式模式固定4000/64与冻结参数；快速模式预算≤800、种群≤64；自定义预算7–4000、种群4–128。M1/M2确定性方法实际评价一次。缓存键含完整环境模型身份、请求、有效选项、种子和算法版本，不跨环境、风、电池、风险或参数混用。冷启动/排队时间与worker内部端到端耗时有区别，性能报告同时测HTTP往返。

## 编辑器、坐标与独立审核

米制XY坐标，栅格中心为合法端点；编辑器吸附到格点。自定义范围12–64格、格长5–20m、1–50任务、最多100矩形/30禁飞/30风险区域、JSON≤2MB。边界为硬占用墙；安全栅格依据距离变换和占用闭方格保守缓冲重建。保存前验证唯一性、边界、占用及去程/返程有向可达性。编辑后产生新的模型身份并清除旧前沿。

所有在线保存路径通过IndependentRouteAudit复核目标、连续碰撞、安全距离、连续风下空速极值、任务、闭环与电池。只有全部通过才序列化为可行非支配解。infeasible表示有限预算内无档案，不能自动称原问题已证明不可行。

三维映射为(X,Y,Z)=(x_m,40,-y_m)，高度仅用于显示。Three.js内存释放由R3F管理，标签用本地CanvasTexture精灵，避免HTML portal卸载冲突；WebGL不可用时降级到二维。所有前沿与路径均来自实际记录，不绘制拟合曲面。

## 飞行遥测

位置按实际轨迹时间插值。能耗和风险按原5m中点积分划分采样区间，在这些区间内累计，而非全程线性分配；连接转弯能耗在新航段开始时作为离散事件计入。正式执行任务依据解码航段事件，不把偶然经过当作执行。最后一帧累计D/E/R与完整解独立核验到1e-9相对、2e-8绝对容差。

## 本轮边界

本地单用户工具，没有公网发布、账号、多租户隔离、硬件控制或真实三维规划。导入规划档案目前支持本机仍保留的完整Web导出，并重新审核路径及与原档案比对，不能导入任意第三方规划文件；自定义环境JSON可独立导入。用户导出档案超过2MB时应保留原档案从历史加载。大规模长任务受600秒上限约束。依赖安装和首次浏览器安装需要联网，完成后基本演示不需要外网。


## Phase5扩展

科研核心保持冻结。backend/api/replanning.py是Web事件开路径适配器，按旧已飞前缀/新未来分别处理版本物理，复用有限候选、非支配排序算子并独立审核。mission_archive.py负责版本化档案的规范化摘要、Schema与物理复算，mission_report.py渲染本地可打印报告。frontend/src/Telemetry.tsx缓存完整曲线并单独移动轻量游标；Scene静态城市场景复用；Plotly.react和图表ResizeObserver在卸载释放。KaTeX随教学模块延迟载入，字体本地打包。

Phase5测试/素材在results/phase5，新用户Web历史仍为results/web_runs；科研40地图/2657记录只读。发布以允许列表复制，不带用户作业或依赖缓存；干净目录验证实际ZIP和RELEASE_MANIFEST。
