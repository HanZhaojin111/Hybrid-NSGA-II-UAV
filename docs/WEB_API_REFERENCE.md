# Web HTTP API · v4

统一地址http://127.0.0.1:8000/api，交互文档/api/docs，OpenAPI为/openapi.json。Phase3原机器契约继续保存于/api/schema；Web增加来源、遥测、计时、作业状态等字段，详细请求模型以实际OpenAPI为准。

## 路由

| 方法 | 路由（省略/api） | 内容 |
|---|---|---|
| GET | /health | 版本、2进程并发、队列/超时上限、科研只读状态 |
| GET | /project/summary、/experiments/summary | 从正式文件推导的计数、改善、统计与协议 |
| GET | /environments | 40正式地图及已保存自定义环境 |
| GET | /environments/{id} | 完整标准环境 |
| GET | /environments/{id}/archive | 同图正式经验并集、来源算法及四推荐 |
| GET | /environments/{id}/comparison | 五算法各自的真实单次运行前沿，随机方法固定种子1000；保留被合并前沿支配的基线 |
| GET | /environments/{id}/solutions/{solution_id} | 所选正式解的独立遥测与任务事件 |
| POST | /environments/preview | 有界输入生成显示栅格；不声称任务已合法 |
| POST | /environments/validate | 校验点、安全缓冲与双向可达性 |
| POST | /environments/custom | 验证并独立保存自定义环境 |
| POST | /environments/generate | 指定四类环境、地图种子、任务数生成新环境 |
| GET | /algorithms | 五算法名称与确定性标记 |
| POST | /planning/jobs | 返回202与唯一作业，异步真实计算 |
| GET | /planning/jobs/{id} | queued/running/completed/infeasible/failed/cancelled/interrupted；真实阶段、计数与计时 |
| GET | /planning/jobs/{id}/result | 完成/无可行档案结果；其他状态409 |
| POST | /planning/jobs/{id}/cancel | 实际终止进程，等待退出，保存cancelled |
| DELETE | /planning/jobs/{id} | 仅删除合法UUID对应Web任务目录 |
| GET | /planning/history | 用户在线任务，包含请求、版本、来源、状态及新记录摘要 |
| GET | /planning/jobs/{id}/export?format=json/csv/html | 完整可重载档案、解集表、可打印HTML报告 |
| POST | /imports/validate | 审核本机完整导出文件；独立重算路径并与原存档核对 |
| GET | /demo/scenarios、/demo/scenarios/{id} | 四个固定历史演示与其完整档案 |
| GET | /experiments/benchmark?environment=all | 四环境/总体表、地图分布、运行时间与可行率 |
| GET | /experiments/convergence?map_id=… | 单张地图的全部真实HV/IGD历史 |
| GET | /experiments/ablation | 八组正式消融、运行耗时、因子/匹配对照 |
| GET | /experiments/statistics | 地图与生成种子块推断、效应、CI、Holm、胜平负 |
| GET | /experiments/scalability | 375次规模记录的正式汇总，预算1000 |
| GET | /experiments/robustness | 42次压力记录及9类异常检查 |
| GET | /exports、/exports/{白名单键} | 正式图、表、协议与局限的目录和文件下载；受白名单约束的PNG/PDF/HTML支持?inline=true预览 |
| GET | /schema | 原Phase3 JSON Schema |

## 在线请求示例

```json
{
  "environment_id": "使用环境列表中的实际id",
  "algorithm": "M5",
  "mode": "quick",
  "random_seed": 42,
  "evaluation_budget": 400,
  "population_size": 32,
  "crossover_probability": 0.9,
  "mutation_probability": 0.4,
  "objective_preferences": [1, 1, 1]
}
```

mode为quick/formal/custom。formal固定4000、64、M4/M5交叉.9/变异.4、M3交叉.7/变异.4。M5仅在Web适配层配置现有H/L/S开关；M3真实内部近邻目标比例为.2。quick预算≤800、请求种群≤64；custom上限4000/128。M1/M2实际完成一次确定性评价，不制造随机重复。objective_preferences用于偏好决策，不修改NSGA-II目标。

## 环境格式

自定义编辑输入与Phase3展示Environment分开。编辑输入包含width/height（格数）、cell（m）、base/targets（m）、obstacles矩形{x,y,width,height}、no_fly及risk_zones圆{x,y,radius,strength}、safety_distance、battery_capacity、wind_speed、wind_direction、risk_strength。可导入精确hard_occupancy/wind_field/risk_field，尺寸必须匹配；安全缓冲不接受客户端直接指定。边界是硬墙，端点必须为合法栅格中心。

上限：2MB JSON、64×64格、50任务、100障碍、30禁飞和30风险区；非有限数、额外字段、负权重、非法算法、错误尺寸均被拒绝。保存会验证实际有向去程和返程，不能用无向连通性代替。

## 结果与遥测

pareto_solutions中的三个目标来自同一路径，feasibility_checks各项true均表示通过；collision=true表示碰撞检查通过。recommended_solutions为四偏好到本档案solution_id的引用。details按solution_id提供独立segments、mission_legs、mission_events、积分samples。

convergence_history保持evaluations/hv/igd/hv_excluded字段；另保留raw_convergence_history的实际目标档案。在线指标使用本次运行最终经验前沿作为参考，indicator_reference明确说明；不能将这些数值与Phase3不同参考尺度的正式统计混比。新序列化格式隔离旧结果缓存；早期Web开发记录的原始格式保留，不改写历史科研数据。

历史五算法叠加是单次前沿对照：每条路线在所属算法运行内非支配，并不声称所有点在跨算法合并后仍非支配。source_algorithms保留同一实际方案的多个来源，comparison_scope说明范围。共同经验前沿与对照视图可显式切换，所有点都能读取独立遥测并回放。

timings含候选库加载/构建、纯优化、worker端到端（含独立审核和导出）秒数；不包含排队与Python解释器加载，客户端总等待可能更长。进度中的elapsed_seconds用于显示进程已经过时间。数据源缓存命中会明确标为user_history_cache、is_realtime=false。

## 错误与边界

错误JSON：`{"error":{"code":"VALIDATION_ERROR","message":"具体说明"}}`。400为模型/参数错误，404为未知ID或非白名单文件，409为结果尚不可读，413为体积超限，422为Pydantic边界校验。无可行档案是正常研究结果，不返回虚假路线；检查status和error_message。

只提供本机单用户访问；CORS仅允许localhost/127.0.0.1:5173开发来源。同源生产访问无需跨域。无任意文件路径输入、无代码执行接口，导出路径必须在服务白名单，删除必须对应Web UUID。Web结果和缓存仅写results/web_runs，正式研究目录不参与删除。


## Phase5补充

- POST /api/simulation/replan：parent_job_id、solution_id、pause_time、environment(CustomEnvironment)、evaluation_budget、random_seed；仅合成Web任务完成事件，单次事件续程，返回真实排队作业。
- POST /api/imports/validate：版本化完整environment/archive/job，20MiB内，重新Schema/物理/事件/指标审核；外部导入标识。单环境任务支持，多版本续程明确拒绝。
- POST /api/reports/render：独立档案重算后返回可打印HTML；可选selected_solution_id必须属于解集。
- GET /api/planning/jobs/{id}/export?format=html&solution_id={sid}：当前方案报告；JSON导出含版本2及规范化SHA。

实际字段约束以/api/docs为准。普通环境提交2MiB上限；独立档案及报告20MiB。所有新结果不写入Phase3正式数据。
