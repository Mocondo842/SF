# v1 归档：2026-12-01 第一、二轮实测稿

本目录保存工作区根目录原有的中文 v1 文档、脚本与产物清单。它们记录的是**第一、二轮**部署与单通道测试，其中关于数据模型的结论已被第三轮取代，仅作历史与溯源之用，**不要按本目录的结论做分析或部署**。

## 归档原因

- 工作区根目录（`Image-SF/`）不在 git 仓库内，文件放那里没有历史可查，且与 `SF-fork/deploy/docs/` 下的 v2 文档并存，形成两套互相矛盾的说法。
- 重构后的唯一文档树是 `SF-fork/deploy/docs/`。为保住「原来写过什么、为什么改口径」这条线索，删改前先归档，再删除根目录原件。

## 与现役文档的对应

| v1 归档件 | 现役文档 | 关系 |
| --- | --- | --- |
| `WINDOWS_DEPLOYMENT_GUIDE.md` | [../../how-to/deploy-windows.md](../../how-to/deploy-windows.md) | 环境准备、`psf_extra` 垫片、脱会话启动、运维命令已并入；v2 的平面导出、多通道与倾角内容替换其第四、五节 |
| `DEPLOYMENT_REPORT.md` | [../../explanation/deployment-history.md](../../explanation/deployment-history.md) | 第一、二轮步骤与偏差已合并进统一历史；其「遗留风险」四条在上游补丁落地后失效 |
| `TEST_REPORT_nd2.md` | [../../explanation/test-report-nd2.md](../../explanation/test-report-nd2.md) | v1 的 248 平面单通道结论被 v2 的 62 Z × 4 C 与 405-DAPI 锚定结论取代 |
| `scripts/run_rescale.py` | `deploy/scripts/rescale_channels.py`、`tilt.py`、`make_charts.py` | v1 单通道驱动，已拆成三个 v2 脚本 |
| `scripts/Nd2Dump.java` | `deploy/scripts/Nd2Dump.java` | v1 版本未写通道索引，v2 改为 `z%03d_c%d.raw` |
| `scripts/run_dash_local.py`、`scripts/requirements-sf-win.txt` | 同名 v2 文件 | 内容有差异的 v1 版本 |
| `scripts/bf_convert.ijm` | 无 | 早期 ImageJ 宏尝试，headless 下不可用，已弃用 |
| `tools/*.py` | 已入库提交 `6fc7a39` | 一次性改 notebook 与冒烟测试的脚本，补丁本身已在 v2 落地 |
| `data/parameters.txt`、`data/rescale_result.json` | [../../reference/evidence/](../../reference/evidence/) 下的 v2 JSON | v1 单通道运行的参数与结果 |

## 未入库的文件

工作区根目录的 4 张图（`chart_dir_layout.png`、`chart_rescale_mip.png`、`chart_rescale_xz.png`、`chart_scaling_factor.png`）与 `deploy/charts/_superseded_v1/` 下的同名文件字节完全相同，因此不重复入库；对应关系与 sha256 见 `MANIFEST.sha256`。

## 脱敏

归档件里的内网地址、主机名与实验室用户名分别替换为 `<LAB_HOST>`、`<LAB_PC>`、`<LAB_USER>`，其余实测数字、命令与日志原样保留。原件 sha256 记在 `MANIFEST.sha256`，可据此判断某个归档件是否被脱敏改动过。

## 恢复方式

归档件是工作区根目录原件的副本：除脱敏替换外，按 `MANIFEST.sha256` 的 sha256 逐件核对即可确认内容一致；需要原样的内网信息时，只能从当时的目标机日志（`logs/`）追溯，仓库内不再保存。
