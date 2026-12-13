# 前端数据规范

主契约见API_CONTRACT.md与phase3_schema.json。前端可以使用React、Three.js和Plotly，但本轮没有开发这些界面。

1. **地图**：按grid_resolution把栅格中心转换成米。hard_occupancy绘制实体占用，safety_occupancy与其差集绘制安全缓冲，risk_field连续色带，wind_field绘制方向/强度。原始生成图元只做辅助说明。
2. **路径**：trajectory已经是米坐标，禁止再乘一次分辨率。t_s决定播放时刻，使用线性插值播放；若Three.js使用Y向上，应显式映射(x_m,y_m,display_altitude)到(X,Z,Y)，不要误把地面Y坐标当高度。
3. **任务**：基地编号0，任务编号从1开始；按visit_order与mission_events更新执行状态，偶然穿越不重复执行。任务航段数据包含连接处转弯能耗。
4. **帕累托图**：三轴分别m/Wh/风险积分m；支持三个二维投影。点击solution_id关联同一条路线和三个目标，不能组合三条路径的独立最小值。
5. **推荐**：四个偏好可能指向同一solution_id，这是实际结果，不应人为复制成不同路线。折中解采用共同尺度，不应为每条路线独自归一化。
6. **收敛**：横轴逻辑完整路线评价次数；缓存命中也计数。M3各权重的记录合并为累计预算。绘图采用记录状态或上一已记录档案，不能插值虚构更好性能。
7. **状态**：infeasible与failed必须显示error_message，不播放成功动画。历史预计算数据与实时作业分开标签，历史execution_time是研究计算耗时，不是当前加载时间。
8. **可追溯性**：demo_data中source_job_id、source_algorithm、source_seed说明推荐来源；可能来自任意比较方法，不能统一包装成M5成果。原始基因与完整配置留在研究档案，不必塞入普通用户流程。
9. **存储**：raw_data/jobs为内部gzip完整结果；statistics/map_views为共同尺度、指标与推荐；raw_data/web_maps为标准前端地图及地图经验档案；demo_data为四个历史场景包；api_examples为未压缩契约示例。

默认显示物理目标和可行性。将统计p值、Holm校正、源代码哈希放到研究/详情视图，不能让这些实现细节阻碍普通选路线流程。
