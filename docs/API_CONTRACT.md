# Web 数据接口约定 v1（Phase 3，尚无 HTTP 服务）

机器模式：backend/api/phase3_schema.json，JSON Schema 2020-12；验证器backend/api/contracts.py。所有输出经过标准JSON序列化，拒绝NaN/Infinity。错误信息使用明确代码，不将不可行标为completed。

## 单位与坐标

Environment.map_width/map_height是栅格列/行数（当前32），grid_resolution单位m（当前10）。base/targets与ParetoSolution.trajectory均为物理XY米坐标，原点在栅格(0,0)中心；名义栅格覆盖[-5,315]m，飞行安全还受边界占用限制。风险场为无量纲代理，沿路径积分risk的单位是m，不是事故概率。energy与remaining_battery为Wh，flight_time/execution_time/t_s为s，min_clearance为m，wind_field为m/s。

无高度优化。演示display_altitude_m=40仅为绘制平面，不是实测或优化高度，禁止将其描述为已实现三维避障。

## Environment

environment_id唯一标识地图与变体；map_width、map_height、grid_resolution定义栅格；base是二维米坐标，targets按任务编号1..n排列。obstacles为生成图元，no_fly_zones为禁飞区域生成说明；真正的硬约束以hard_occupancy及包含安全缓冲的safety_occupancy为准，避免将图元轮廓误当作连续模型精确边界。wind_field形状[height][width][2]；risk_field形状[height][width]。battery_capacity为Wh，model_hash验证地图、场和参数。

## PlanningRequest

字段：environment_id、algorithm(M1–M5)、random_seed、evaluation_budget、population_size、objective_preferences（恰好三个非负权重且和>0）、algorithm_options。

正式模式固定本轮预算/种群和超参数。objective_preferences用于结果偏好选择，不把NSGA-II偷偷改为加权单目标。M3内部七个加权GA子运行的近邻目标比例固定0.2，父层记录中的通用heuristic_ratio并不覆盖这一递归规则；公共请求适配层应使用有效参数，不能把M3误标为40%初始化。

M1/M2是确定性方法，不制造随机重复。未来在线请求需要独立作业ID，不能覆盖研究结果。正式实验原始请求、别名与SHA见results/phase3/manifest.json。

## ParetoSolution

solution_id；visit_order为正式任务执行排列（不含基地0）；trajectory为{x_m,y_m,t_s}列表，首尾是基地，时间严格增加；distance、energy、risk来自同一条实际轨迹；flight_time、number_of_turns、min_clearance、remaining_battery及feasibility_checks来自独立复核。

飞经某任务点不自动重复执行。正式执行时刻以推荐路线详情mission_events中的execute_task为准；mission_legs给出每个任务航段的距离、能耗、风险、时间、剩余电量，连接转弯能耗分配给出发的新航段，所有航段求和等于完整路线。禁止前端用第一次经过某坐标代替正式执行顺序。

## PlanningResult

job_id、status(queued/running/completed/infeasible/failed)、execution_time、feasible、task_completion_rate、pareto_solutions、recommended_solutions、convergence_history、error_message。

recommended_solutions使用distance/energy/risk/compromise四个键，值为本结果非支配集内的solution_id。折中解用同地图共同尺度到理想点的距离选取。单次请求示例的推荐范围是该次运行档案；正式地图/演示的推荐范围是同图五方法十种子的经验非支配并集，二者必须清楚区分。

infeasible/failed不可提供虚假路线。公共PlanningResult在无可行路线时task_completion_rate=0；原始优化器的task_completion_rate仅是候选路径任务排列/几何覆盖完整率，不代表可执行任务完成，原始诊断保留在研究文件中。

## ExperimentSummary

algorithm、environment_type、map_id、seed、objective_values（每一行均为真实解的[D,E,R]）、hv、igd、runtime、confidence_intervals、statistical_results。IGD缺失用null，HV无可行解为0。跨图CI按地图层次计算；不把种子当成独立地图。

## 建议服务路由（Phase 4待实现）

GET /environments/{id}；POST /planning/jobs；GET /planning/jobs/{job_id}；GET /experiments/summary；GET /demos/{scene_id}。这些仅是约定，目前没有FastAPI服务。

后端读取.json.gz并解压为标准JSON响应，或正确设置Content-Encoding；不要让前端把压缩字节当成JSON。历史演示必须显示data_source=historical_precomputed与is_realtime=false；实时作业只有真正计算完成才显示completed。

全部feasibility_checks布尔值的true均表示该项检查通过；其中collision=true表示“碰撞检查通过/未碰撞”，不是“发生碰撞”。未来界面请显示“碰撞检查通过”，避免反向解释。公共非支配解必须包含任务、闭环、碰撞、安全距离、空速、电池六项检查且全部通过；可行结果必须有四偏好引用，失败/不可行状态必须带解释。
