# 变更记录

本文件记录用户可感知的变化，格式遵循 [Keep a Changelog 1.1.0](https://keepachangelog.com/zh-CN/1.1.0/)。仓库当前没有打 tag，历史按日期分节；接入 tag 后改为版本号。

## [未发布]

### 新增

- 四象限文档树：`docs/index.md` 索引、`docs/tutorials/first-run.md`、`docs/how-to/`（部署、从 ND2 到成图、服务运维）、`docs/reference/`（脚本参数、证据字段、依赖说明）、`docs/explanation/`（多通道重缩放、测试报告 v2、部署历史）。
- `CHANGELOG.md`、`WORKFLOW.md`、`CONTRIBUTING.md`。
- `docs/archive/v1/`：v1 中文文档、遗留脚本与 v1 结果 JSON 的归档，附 `MANIFEST.sha256` 供核对原件。

### 变更

- v2 报告由英文改写为中文并迁入四象限：`MULTICHANNEL_RESCALING.md` 改为 `explanation/multichannel-rescaling.md`；`TEST_REPORT_nd2.md` 改为 `explanation/test-report-nd2.md`；`DEPLOYMENT_REPORT.md` 改为 `explanation/deployment-history.md`（并入 v1 中文报告的步骤、组件版本与遗留风险，并逐条标注现状）。
- `WINDOWS_DEPLOYMENT_GUIDE.md` 改为 `how-to/deploy-windows.md`，并入 v1 独有的 winget 回退安装、PSF-Extractor 本地安装、`psf_extra` 垫片与运维命令；失效路径 `docs\requirements-sf-win.txt` 改指 `deploy\requirements-sf-win.txt`。
- 三个机器可读结果迁到 `docs/reference/evidence/`，字段释义集中在 `reference/evidence.md`。
- 本 README 重写为中文 Standard Readme；「仓库体积小于 10 MB」改为可复现的实测口径。

### 移除

- 工作区根目录的 v1 副本（3 篇中文文档、4 张与 `charts/_superseded_v1/` 字节相同的图、5 个陈旧脚本、`parameters.txt`、`rescale_result.json`、5 个一次性工具脚本、`__pycache__`）在归档并记录 sha256 后删除；根目录现在只留入口 README。

### 修复

- 文档内耗时口径不一致（30.6 s 与 `rescale_v2.json` 落盘的 30.7 s 已并记）。
- `tilt.py` 的 `apply_tilt` 被误写成命令行参数，实为模块内函数，已在文档更正。

## [2026-12-01]

### 新增

- `deploy/` 子树：依赖清单、脚本、图表与文档。
- 三处上游缺陷的独立修复提交：`utils.py` 恒等缩放下除零、notebook 改读 `SF_*` 环境变量、`dash/app.py` 的 `critval` 回调。
- 多通道平面导出（`Nd2Dump` v2 写 `z###_c###.raw`）、`rescale_channels.py` 共网格重缩放、`tilt.py` 倾角测量、`make_charts.py` 出图。

### 变更

- 数据模型更正：该 ND2 是 62 Z x 4 C（通道最快交错），不是 248 层单通道 Z 栈；重缩放锚定 405/DAPI 通道，四通道落到同一 AFP 网格。v1 的 248 -> 216 层与 sf 0.7249-0.8724 作废。
- 倾角处理从「校正 -10 度」改为「测量」：实测 -0.011 度，元数据 `dAngle` 是 `GalvanoScanner` 的扫描场参数。
- 通道间一致性从「质心/相关偏差不超过 0.5 um」改为网格一致性断言（互相关峰值仅 0.007-0.010，不可测）。
