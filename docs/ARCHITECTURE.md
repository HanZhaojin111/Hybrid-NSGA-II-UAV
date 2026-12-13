# 工程与后续接口

backend/environment 只负责地图和物理参数；objectives 只依赖地图，独立进行完整路径评价。algorithms 使用环境与目标接口；optimization 提供不依赖具体优化器的 Pareto 与指标/枚举工具。visualization 只消费真实运行结果。scripts 编排实验；tests 验证核心。

Python 调用入口：generate(name,seed) → build_library(city) → optimize(city,lib,seed,budget,population,heuristic,local,smoothing)；返回 JSON 兼容字典，solutions 中含 order、choices、path、f=[m,Wh,risk_integral]、checks、violation、smoothed。不存在可行解时 solutions=[]，search 无路时抛 ValueError，不忽略电池或速度。

backend/api/schema.json 提供后续服务数据约定，无 Web 服务和正式前端。未来 FastAPI 可将环境和运行配置封装为请求，异步作业存储候选库及结果；当前不引入服务依赖。frontend 为保留目录。
