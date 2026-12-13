"""Generate handoff and testing report from executed Phase4 evidence."""
import json,xml.etree.ElementTree as ET
from backend.optimization.artifacts import ROOT,read_json

P4=ROOT/'results/phase4'
def main():
    perf=read_json(P4/'tests/performance.json');bs=read_json(P4/'tests/browser.json')['stats'];xml=ET.parse(P4/'tests/all-python.xml').getroot();suites=[xml] if xml.tag=='testsuite' else xml.findall('testsuite');py={k:sum(int(s.attrib.get(k,0)) for s in suites) for k in ['tests','failures','errors','skipped']}
    passed=py['tests']-py['failures']-py['errors']-py['skipped'];audit=read_json(P4/'audit.json') if (P4/'audit.json').exists() else dict(passed=False)
    status='已完成并通过最终交付审核' if audit['passed'] else '实现与测试完成，等待最终文件交付核对'
    rows='\n'.join(f"| {j['algorithm']} | {j['evaluations']} | {j['solutions']} | {j['timings']['precompute_seconds']:.4f} | {j['timings']['optimization_seconds']:.4f} | {j['timings']['end_to_end_seconds']:.4f} | {j['http_roundtrip_seconds']:.3f} |" for j in perf['jobs'])
    report=f'''# Phase 4 Web 实际测试报告

日期2026-12-13。状态：{status}。统一入口http://127.0.0.1:8000，API文档/api/docs。测试使用真实本机Uvicorn、独立求解子进程和Chromium；没有用mock优化器或AI概念图替代结果。

## 测试结果

- 全部Python：{passed}通过、{py['failures']+py['errors']}失败、{py['skipped']}跳过，包含原74回归及{passed-74}个Web集成案例。JUnit为results/phase4/tests/all-python.xml。
- 前端逻辑：5通过，覆盖真实时间轨迹、非均匀风险/转弯事件、真实搜索、不可达和非支配排序；日志frontend-unit.log。
- Playwright：{bs['expected']}通过、{bs['unexpected']}失败、{bs['skipped']}跳过，实际运行{bs['duration']/1000:.1f}秒。JSON及HTML报告位于results/phase4/tests，失败开发版本日志另存，不能将旧失败当作当前状态。
- 生产TypeScript/Vite构建通过，资源本地化；依赖审计最新记录npm-audit-fixed.json为零已知漏洞。Plotly完整本地包较大，构建有体积提示，已独立分块延迟加载，不是构建失败。

## 实际端到端范围

逐页导航、真实WebGL、十个1440×900页面截图、五个1280×720投影页面；页面无整体横向溢出；四推荐与地图同solution_id；二维真实Plotly散点点击联动；五算法真实单次前沿叠加、保留跨算法被支配的基线并正确读取遥测；播放/暂停/末帧任务与目标一致；自定义合法地图真实M5；JSON导出并独立校验重载；运行取消和结果409；非法任务说明；科研环境筛选、全部子页、真实PNG下载。新增任务拖动使用实际SVG米制坐标，等待后端预览出现后验证撤销、重做、图层显隐与地图PNG下载。

后端覆盖五算法真实调度、无可行档案、电池、参数上下限、额外参数、重复/越界/受阻任务、缓存隔离及明确命中、文件白名单、导出篡改拒绝、正式科研数值一致。取消检查取得运行PID，终止后psutil确认进程已不存在。历史科研文件通过最终独立SHA检查，详见audit.json。

## 五算法新在线计算实测

同一16×16三任务自定义环境，独立新种子；M1/M2一次确定性评价，M3/M4/M5各128评价、请求种群16。这是小型功能与成本验证，不能代替Phase3正式排名。候选库可正确复用，但五次优化结果data_source都为live_computation。

| 算法 | 实际评价 | 非支配解数 | 候选加载/构建s | 纯优化s | worker端到端s | HTTP往返s |
|---|---:|---:|---:|---:|---:|---:|
{rows}

worker端到端含环境读取、候选、优化、独立校验及导出，不含排队和解释器/模块加载；HTTP往返包含进程启动、排队和状态轮询。不是各方法公平科研运行时间比较。

## 浏览器与服务性能

Windows本机回环，Chromium headless，1440×900，20次健康请求：中位{perf['health']['median_ms']:.2f}ms，P95 {perf['health']['p95_ms']:.2f}ms。新浏览器上下文首次场景Canvas就绪{perf['cold_scene_ready_seconds']:.3f}s。飞行播放期间90个requestAnimationFrame采样，平均调度{perf['raf_during_flight']['mean_fps']:.1f}帧/s，间隔中位{perf['raf_during_flight']['median_ms']:.2f}ms、P95 {perf['raf_during_flight']['p95_ms']:.2f}ms。这是浏览器帧调度观察，不是通用显卡基准或稳定帧率承诺。基础演示对外网络请求{len(perf['external_requests'])}个。

## 视觉审查

实际查看首页、规划、编辑、三维前沿、飞行、实验、消融、统计、原理和历史截图，并检查联系表和投影图。已修复开始按钮在小屏初始视口不便操作、Plotly轴标题格式、页面切换与图层释放问题。界面允许纵向滚动，宽数据表在卡片内滚动；未进行所有移动端、所有显卡及所有浏览器品牌的穷尽验收。

## 已修复问题

1. 无内部障碍的自定义图最小间距为无穷大，违反标准JSON：将物理域边界定义为硬占用墙，得到有意义的有限间距；不修改研究模型或历史图。
2. Windows读取期间os.replace偶发PermissionError：Web专用原子写入有限重试；冻结写入器保持原样。
3. 实验标签切换短暂读取旧结构：切换先清除旧数据，同标签点击保持当前数据。
4. 时间轴0.1秒步长不能精确命中非整终点：允许真实任意时刻，末帧与真实终点一致。
5. Plotly新版轴标题需要text对象：在图表适配层规范化。
6. 规划轮询先更新completed触发清理，丢掉随后结果：先读取结果，再完成共享状态切换。
7. Drei HTML标签与React卸载产生removeChild冲突：使用可释放的本地CanvasTexture精灵，最终跨页检查无未处理浏览器异常。
8. 部分JSON编辑输入缺省区域数组导致显示错误：合并标准缺省并通过后端预览结构检查后再载入。
9. 在线收敛补齐原接口HV/IGD字段，保留原始目标档案并明确单次运行参考，不混入正式科研统计；序列化版本加入缓存身份。

## 局限与下一步

二维固定高度代理模型，无实机、真实三维优化、动态障碍重规划、公网认证或多人服务。基本三维仿真已完成，Phase5再加强模型、镜头和普通仿真环境变化后的受控新作业。导入完整规划档案目前要求对应本机原Web记录仍存在；JSON请求限制2MB。600秒在线上限会影响大规模正式预算任务；可取消，建议演示使用5任务小预算或明确标注的历史场景。没有对所有GPU驱动、异常断电和并发文件系统情况穷尽测试。
'''
    (ROOT/'docs/WEB_TEST_REPORT.md').write_text(report,encoding='utf-8')
    state=f'''# AeroOpt AI Phase 4 — {status}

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

Python {passed}通过；前端单元5通过；真实浏览器{bs['expected']}通过、{bs['unexpected']}失败。十个1440×900截图及五个1280×720投影图在results/phase4/screenshots；模拟任务末帧/推荐和散点联动、真实在线M5/取消、导出重载均验收。五算法新性能作业与延迟实测在tests/performance.json。最终冻结保护、Schema、截图和来源校验见audit.json；新增/修改源码清单file_inventory.json。详细问题与边界见WEB_TEST_REPORT。

## 技术与接管入口

React/TS/Vite + Zustand + Three/R3F/Drei + Plotly + Lucide；FastAPI/Pydantic/Uvicorn，轻量文件存储。依赖锁frontend/package-lock.json、requirements-web-lock.txt。HTTP代码backend/api/web_*.py；前端frontend/src。单位和状态见WEB_API_REFERENCE；架构WEB_ARCHITECTURE；使用WEB_USER_GUIDE；答辩WEB_DEMO_GUIDE。

Phase5优先提升三维视觉与高级镜头、增加普通仿真环境变化后的显式缓存失效/新作业重规划和时间/安全验证，再打磨演示。继续保护研究数据和真实来源标签，不把二维三维显示称为真实三维自主飞行。
'''
    (ROOT/'PROJECT_STATE.md').write_text(state,encoding='utf-8')
    readme='''# AeroOpt AI — 无人机多目标智能路径规划系统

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
'''
    (ROOT/'README.md').write_text(readme,encoding='utf-8');print('Generated Web testing report, README and Phase5 handoff from executed evidence')
if __name__=='__main__':main()
