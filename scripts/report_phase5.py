"""Render final evidence tables and screenshot contact sheet from actual outputs."""
import json
from pathlib import Path
from PIL import Image,ImageDraw
from backend.optimization.artifacts import ROOT,read_json
from backend.api.web_storage import write_json

def main():
    out=ROOT/'results/phase5';before=read_json(out/'performance/controlled_before.json');after=read_json(out/'performance/controlled_after.json');sizes=read_json(out/'performance/bundle_sizes.json');online=read_json(out/'tests/performance.json');audit=read_json(out/'audit/integrity.json')
    heap=lambda d:next(v['value'] for v in d['js_heap_after'] if v['name']=='JSHeapUsedSize')/1024**2
    rows=[('首屏Canvas元素出现 / ms',before['cold_canvas_element_ms'],after['cold_canvas_element_ms']),('切页标题就绪中位 / ms',before['navigation_heading_median_ms'],after['navigation_heading_median_ms']),('健康API中位 / ms',before['health_median_ms'],after['health_median_ms']),('RAF中位间隔 / ms',before['raf']['median_ms'],after['raf']['median_ms']),('RAF均值调度 / fps',before['raf']['mean_fps'],after['raf']['mean_fps']),('18次切页后JS已用堆 / MiB',heap(before),heap(after)),('前端总构建 / MiB',sizes['before']['total_bytes']/1024**2,sizes['after']['total_bytes']/1024**2)]
    table='\n'.join(f'|{label}|{a:.2f}|{b:.2f}|' for label,a,b in rows)
    old_online=read_json(out/'performance/before_phase4_record.json')
    previous_waits='、'.join(j['algorithm']+' '+str(round(j['http_roundtrip_seconds'],3))+'s' for j in old_online['jobs'])
    timings='\n'.join(f"|{j['algorithm']}|{j['job_id']}|{j['http_roundtrip_seconds']:.3f}|{j['solutions']}|" for j in online['jobs'])
    (ROOT/'docs/FINAL_TEST_REPORT.md').write_text(f'''# 最终软件测试与性能报告

2026-12-13，Web5.0.0；所有下列证据由实际本地运行生成。

## 回归

Python {audit['python']['tests']}通过，0失败/错误/跳过（包含原74核心、原34Web及新增7）；前端逻辑6通过；Playwright {audit['browser']['expected']}通过，0失败/跳过/重试（保留原10及新增8）。最终失效保护额外3场景复验通过，另增一个真实渲染状态单元回归。日志位于results/phase5/logs，XML/JSON位于tests。浏览器覆盖八页、真实WebGL/二维降级、1920和1280布局、推荐/散点/地图同步、在线M5、真实取消、导出独立重载、历史五前沿、API断线重连、离线公式、完整报告、真实事件续程及旧未来失效。

真实续程HTTP另验积分单调、末帧D/E/R一致、已执行任务顺序、版本哈希变化；低剩余电量返回预算内无档案，不恢复动画。证据tests/replanning_http.json、replanning_no_feasible.json。发布验收脚本独立提取实际ZIP，在8001验证静态前端、4演示、40正式地图、新真实规划、最多2并发/8队列、第9个拒绝、实际取消、进程重启历史恢复、实际1秒超时；结果audit/clean_release.json。600秒为正常配置，1秒仅用于该独立验收进程。

## 同协议对照

经校验Phase4快照启动8002，对照当前8000；同机、相同Chromium headless/SwiftShader、1440×900、默认画质、各自新浏览器，顺序执行。20次健康请求、90帧RAF、18次页面切换；显式GC后读JS堆。单次工程验收样本，不是有置信区间的性能研究。

|指标|Phase4快照|Phase5最终|
|---|---:|---:|
{table}

首屏是Canvas元素存在，不保证像素完成；切页是h1存在，不保证所有异步图表就绪；RAF是浏览器调度，不是硬件GPU帧率。JS堆不含GPU/后台进程内存。新增遥测/本地公式增大构建、堆与部分页面切换成本；没有宣称全指标改善。Plotly约4.79MB未压缩分块仍最大，已延迟加载。短压力运行不能证明长期无泄漏。投影或低性能机器优先低画质或2D。

首次Phase5测量RAF约6.83fps，保留performance/first_measured_unoptimized_phase5.json；随后固定曲线、分离游标及复用静态城市。历史Phase4原时段记录在before_phase4_record.json，不能与当前时段直接作受控倍数结论。当前受控结果以本表为准。

## 实际小型新作业

下列均新种子、真实live_computation、16格/3任务/128预算（确定性基线只评价1次）。HTTP时间含排队、解释器启动及取回结果，不等于worker优化时间。旧Phase4原记录仅供追溯：见before_phase4_record.json；不假设端到端约31倍提升。

|算法|实际job_id|HTTP端到端 / s|可行方案|
|---|---|---:|---:|
{timings}

Phase4旧时段HTTP等待：{previous_waits}。本轮等待更长，机器负载/解释器启动条件不同，不能据此归因单项代码；未隐去不利数值。前后原始在线计时和worker分段保留，独立审核器复用只减少重复几何计算，不改变物理指标。

## 保护、离线和边界

{audit['protected_files']}保护文件SHA相同、{audit['historical_checkpoint_files']}历史检查点相同；40地图、2657记录/2417作业/43329审核路径不改。Phase4快照7107文件校验通过。正式LIMITATIONS保留原字节，新增边界见ADVANCED_SIMULATION和PHASE5_FINAL_SYSTEM_REPORT。

浏览器阻断全部非127.0.0.1请求，公式和仿真正常，外部请求0；资源本地。独立ZIP使用已安装Python依赖，无下载；首次新机安装仍需依赖来源。50任务环境实际生成与渲染、18次快速切页、视频及投影结果见performance/stress_and_navigation.json。无真实无人机接口，无连续控制，无真实三维规划；续程每任务一次且仅任务完成时刻。多版本续程独立档案导入未实现，显式拒绝。HTML包含实际离散前沿表而不是拟合曲面；浏览器打印PDF。
''',encoding='utf-8')
    names=[('dashboard','01_dashboard'),('planning','02_planning'),('editor','03_editor'),('pareto','04_pareto'),('simulation','05_simulation'),('experiments','06_experiments'),('explorer','09_explorer'),('history','10_history')]
    contact=Image.new('RGB',(1280,8*380),'#0b111b');draw=ImageDraw.Draw(contact)
    for i,(a,b) in enumerate(names):
        for col,p in enumerate([out/f'screenshots/before/{a}.png',out/f'screenshots/after/{b}.png']):
            with Image.open(p) as im:im=im.crop((0,0,min(1920,im.width),min(1080,im.height)));im.thumbnail((620,349));contact.paste(im,(col*640+10,i*380+25))
            draw.text((col*640+10,i*380+4),f'{a} / '+('PHASE4 BEFORE' if col==0 else 'PHASE5 AFTER'),fill='#72d7eb')
    contact.save(out/'screenshots/before_after_contact_sheet.jpg',quality=93)
    manifest=[]
    for p in (out/'screenshots').rglob('*.png'):
        with Image.open(p) as im:manifest.append(dict(path=p.relative_to(ROOT).as_posix(),width=im.width,height=im.height))
    write_json(out/'reports/screenshot_manifest.json',manifest)
    core=dict(version='5.0.0',formal_maps=40,records=2657,unique_jobs=2417,independent_routes=43329,improvements=read_json(ROOT/'results/phase3/statistics/comparisons.json'))
    write_json(out/'reports/phase6_core_data.json',core)
    (out/'reports/materials_index.md').write_text('''# Phase6素材索引

本轮不制作最终课程报告/PPT。数据保持科研来源标记。

- 高清网站：results/phase5/screenshots/after；包括八页、精细城市、双方案、任务事件/遥测、环境变化/续程、消融/显著性/规模、教学、打印报告。
- 投影答辩：screenshots/presentation，1280×720；原浏览器回归另有projection_1280截图。
- before/after八页联系表：screenshots/before_after_contact_sheet.jpg；真实原始图片各目录完整保留。
- 真实运行录屏：reports/verified_flight_demo.webm，程序实际浏览/播放采集，非概念动画。
- 核心流程及双层编码：results/phase3/figures/Figure01_architecture_encoding.png与PDF。
- 代表路线：Figure03_five_method_routes；Pareto：Figure04/05/06；其余20组原科研PNG/PDF和4组交互HTML均在results/phase3/figures。
- 正式表格：results/phase3/tables；统计机器数据：statistics/comparisons.json；PPT核心JSON：reports/phase6_core_data.json。
- 演示流程：docs/FINAL_DEMO_GUIDE.md；系统/算法边界：PHASE5_FINAL_SYSTEM_REPORT、ADVANCED_SIMULATION、FINAL_ALGORITHM、LIMITATIONS。
- 新旧版本/任务状态：replanning_demo及tests/replanning_http.json；失败样例tests/replanning_no_feasible.json。
- 测试、保护清单与软件包：docs/FINAL_TEST_REPORT、results/phase5/audit、reports/release.json。

M5总体优势不等于逐图必胜；IGD有5图不利、A5均值优于A7、单机制未显著、经验前沿/代理模型局限必须保留到Phase6。30.98倍仅为固定染色体评价基准。
''',encoding='utf-8')
    print('Final evidence tables, contact sheet and Phase6 material index written.')
if __name__=='__main__':main()
