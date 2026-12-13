# 5.0.0 本地交付与换机

本项目不是免安装EXE。交付为Python源代码、构建后的前端、本地正式数据和依赖锁文件。已装Python依赖后，运行不需要Node或互联网。

## 两类包

`release/AeroOpt-AI-5.0.0.zip`是演示交付包，含Phase3正式数据、前端dist、后台与脚本、文档、清单；不含用户Web作业、密钥、node_modules或.vendor。`release/AeroOpt-AI-5.0.0-research-source.zip`额外保留Phase1/2/3/4证据、测试和前端源码；完整原工程及snapshots持续保留。两包SHA256/大小见`results/phase5/reports/release.json`，独立目录实跑见`results/phase5/audit/clean_release.json`。

## 首次安装与运行

Windows，建议与验收一致的Python3.13。解压到普通可写目录，然后执行：

```powershell
powershell -ExecutionPolicy Bypass -File scripts/setup_web.ps1 -RuntimeOnly
powershell -ExecutionPolicy Bypass -File scripts/start_demo.ps1
```

首次安装Python/依赖需要互联网或提前准备的本地wheel库。包中已有前端dist；仅运行时无需npm。开发改动需Node和`npm ci`后执行build_web.ps1；浏览器测试另需Playwright浏览器，见setup_web.ps1 -WithBrowserTests。离线条件是完成依赖安装，不是一个任意新系统都能直接运行的二进制包。

```powershell
powershell -ExecutionPolicy Bypass -File scripts/start_web.ps1 -NoBuild
powershell -ExecutionPolicy Bypass -File scripts/stop_web.ps1
powershell -ExecutionPolicy Bypass -File scripts/build_web.ps1
powershell -ExecutionPolicy Bypass -File scripts/test_web.ps1
```

只绑定127.0.0.1:8000。端口已被其他程序占用时读日志并解决占用，不终止无关进程。服务日志和记录在results/phase5/logs，用户新作业在results/web_runs。启动核验正式文件；RELEASE_MANIFEST逐文件SHA可以复核。

## 发布验收复现

工程根执行`python -m scripts.build_release_phase5`生成两包；`python -m scripts.verify_release_phase5`解压实际ZIP到新的clean_verify目录，在8001实跑静态前端、正式数据、四演示、新规划、队列/并发/取消、服务重启和真实1秒超时。验收使用机器上已安装的Python依赖，不下载资源。新目录中的Web历史从空目录建立。校验记录SHA对应最终ZIP；不要修改ZIP后沿用旧SHA。
