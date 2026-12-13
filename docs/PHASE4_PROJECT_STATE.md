# AeroOpt AI Phase 4 — 已完成并通过最终交付审核

2026-12-13。现有工程上完成本地全栈Web系统。网站http://127.0.0.1:8000；API http://127.0.0.1:8000/api/docs。无公网发布。

## 启动与验证

```powershell
cd '<PROJECT_ROOT>'
powershell -ExecutionPolicy Bypass -File scripts/start_web.ps1
# 开发模式，先停止已有服务
powershell -ExecutionPolicy Bypass -File scripts/stop_web.ps1
powershell -ExecutionPolicy Bypass -File scripts/start_web.ps1 -Dev
# 构建、全部测试
powershell -ExecutionPolicy Bypass -File scripts/build_web.ps1
powershell -ExecutionPolicy Bypass -File scripts/test_web.ps1
```

当前使用已有Python + .vendor、Node24与已安装前端依赖。新机setup_web.ps1 -WithBrowserTests建立.venv并安装，启动优先.venv。生产统一8000，开发Vite5173代理8000；服务只绑定本机。构建不依赖CDN，首次安装需联网。

## 八页实际实现

系统总览、三栏智能规划、米制二维编辑、三维/二维Pareto决策、三维轨迹与遥测回放、科研中心七个子页、真实算法教学、用户历史与导出均实现。页面共享环境、解集、solution_id、图层和播放时间。四推荐可同解，权重只做已有解集决策。正式数据、历史演示、在线新计算与用户缓存明确区分。

真实五算法调用原冻结核心，后台独立可终止进程；最多2并发/8队列/600秒。真实候选搜索数和评价次数，不虚构百分比。新作业记录有效配置、完整模型身份、序列化版本与缓存来源；结果持久化到results/web_runs。异常返回明确说明，无档案不伪装成功。动态障碍重规划尚未实现。

## 科研保护

Phase3完整ZIP及SHA清单位于snapshots/phase3_20261213.zip、phase3_manifest.json；旧接管状态docs/PHASE3_PROJECT_STATE.md。Phase1/2/3结果、冻结核心与配置不覆盖。正式40地图、2417独立作业/2657记录、43329条审核路径和74原测试由适配器实际读取。HV/IGD改善由比较JSON推导，A5优于A7、5张IGD不利地图、6个电池压力无档案均保留。

## 验证证据

Python 108通过；前端单元5通过；真实浏览器10通过、0失败。十个1440×900截图及五个1280×720投影图在results/phase4/screenshots；模拟任务末帧/推荐和散点联动、真实在线M5/取消、导出重载均验收。五算法新性能作业与延迟实测在tests/performance.json。最终冻结保护、Schema、截图和来源校验见audit.json；新增/修改源码清单file_inventory.json。详细问题与边界见WEB_TEST_REPORT。

## 技术与接管入口

React/TS/Vite + Zustand + Three/R3F/Drei + Plotly + Lucide；FastAPI/Pydantic/Uvicorn，轻量文件存储。依赖锁frontend/package-lock.json、requirements-web-lock.txt。HTTP代码backend/api/web_*.py；前端frontend/src。单位和状态见WEB_API_REFERENCE；架构WEB_ARCHITECTURE；使用WEB_USER_GUIDE；答辩WEB_DEMO_GUIDE。

Phase5优先提升三维视觉与高级镜头、增加普通仿真环境变化后的显式缓存失效/新作业重规划和时间/安全验证，再打磨演示。继续保护研究数据和真实来源标签，不把二维三维显示称为真实三维自主飞行。
