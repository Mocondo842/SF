# 部署历史：三轮实测（R1 / R2 / R3）

主机：Windows 11 Pro（`<LAB_PC>`），经 WinRM HTTPS 5986 + NTLM 远程编排。项目根 `<IMG>` = `C:\Users\<LAB_USER>\APP\ImageSF`。

| 轮次 | 内容 | 范围 |
| --- | --- | --- |
| R1 | 首次部署 | 工具链、venv、Dash/Voila、PSF-Extractor、`psf_extra` 垫片 |
| R2 | ND2 测试 | 目录整理、ND2 -> TIFF、单通道重缩放、出图 |
| **R3** | **本轮** | **fork 同步、多通道平面导出、405-DAPI 重缩放、倾角诊断** |

本文是执行记录（做了什么、在哪一步偏离计划、现在还剩什么风险）。操作方法见 [Windows 部署](../how-to/deploy-windows.md) 与 [服务运维](../how-to/operate-services.md)；数据结论见 [测试报告 v2](test-report-nd2.md)。

## R1 - 部署

| 步骤 | 结果 | 证据 |
| --- | --- | --- |
| 文件传输 | 通过 | 3 个文件 SHA256 与控制端一致（`requirements-sf-win.txt` / `run_dash_local.py` / `WINDOWS_DEPLOYMENT_GUIDE.md`） |
| 工具链 | 通过（winget 不可用） | git 2.56.1.windows.2、Python 3.11.9、pip 24.0，均由官方安装包装入；`py` 启动器存在 |
| venv + 依赖 | 通过 | `sys.prefix` 正确；pip / deps / psf 三步 exit 0；PSF-Extractor-0.2 已装 |
| `psf_extra` 垫片 | 首版有缺陷，修正后通过 | `get_Daans_special_cmap`、`load_stack` 可导入；`utils` 导出 18 项 |
| 服务 | 通过 | 8050 / 8866 / `_dash-layout` / `_dash-dependencies` 均 HTTP 200 |

组件与版本（R1 落盘状态）：Python 3.11.9（`C:\Program Files\Python311`）、venv 在 `<IMG>\SF\.venv`、numpy 1.26.4 / scipy 1.17.1 / pandas 3.0.6 / dash 2.18.2 / plotly 5.24.1 / tifffile / matplotlib、PSF-Extractor 0.2 + `psf_extra` 垫片、SF 源码来自 codeload master 归档、Fiji 为外部工具（Bio-Formats 8.5.0，捆绑 JDK 21.0.7，未纳入项目）。

## R2 - ND2 测试（部分结论已被取代）

| 步骤 | 结果 |
| --- | --- |
| 目录整理 | 通过（`.venv` 就地重建，未搬迁）：`APP\ImageSF\{SF,PSF-Extractor,_pkg,scripts,docs,logs,data\in,data\out}` 建立，`robocopy rc=1`（有拷贝）并排除旧环境 |
| venv 在新路径重建 | 通过：`sys.prefix=<IMG>\SF\.venv`，deps/psf 安装 rc=0，`voila.exe` 存在 |
| 垫片重写 | 通过：`cmap=ListedColormap load_stack=load_stack`，`utils exports=18` |
| 启动脚本改路径 | 通过：`scripts\run_dash.cmd` / `run_voila.cmd` 全部指向 `%IMG%` |
| 旧服务停用 + 新路径启动 | 通过：旧路径 6 个 python 进程 Stop-Process；新 8050/8866 与 `/_dash-layout`、`/_dash-dependencies` 均 200 |
| ND2 -> 平面 | 通过，**但平面命名丢了通道索引**：Bio-Formats 8.5.0 读通 248 平面（2048x2048 uint16），写出 `data\out\converted_full.tif`（1984.1 MiB） |
| 重缩放 | 技术通过，**数据模型错误**：场景 A（元数据）identity 248->248、NaN=0；场景 B（回退参数）248->216、sf 0.7249-0.8724、NaN=0 |
| 图表与文档 | 通过：4 张图 + 测试报告 + 部署报告 + 指南落到 `docs\` 与 `data\out\charts\` |
| 旧路径清理 | 通过（用户确认后执行）：`APP` 根从 16 项收敛为 `Fiji` + `ImageSF`；清理后 8050/8866 仍 200 |

**被 R3 取代的部分：** R2 把 248 个平面当作 248 层深的 Z 栈，并据此产出 `converted_full.tif` 与 `rescaled_fallback_*`。文件实际是 62 Z x 4 C。R2 产物保留在 `data\out\` 作为历史并标记**已被取代**，不得用于分析。v1 原文见 [归档](../archive/v1/index.md)。

## R3 - 多通道更正（本轮）

### R3-1 fork 与补丁

Fork `Mocondo842/SF`（父仓库 `hoogenboom-group/SF`，CC-BY-4.0）从上游 `0646583` 快进。三处上游缺陷各自独立提交修复，另加一个只增不改的 `deploy/` 子树；不提交任何显微数据（`.gitignore` 覆盖 `*.nd2`、`*.tif`、`*.raw`、`*.bin`、`*.npy`）。

### R3-2 平面导出 v2

`Nd2Dump.java` v2 用 Fiji 自带 JDK（`zulu21`）编译，再对源 ND2 运行：

| 检查 | 期望 | 实测 |
| --- | --- | --- |
| `sizeC / sizeZ / sizeT` | 4 / 62 / 1 | 4 / 62 / 1 |
| 平面文件数 | 248 | 248 |
| 总字节 | 2,080,374,784 | 2,080,374,784 |
| 命名 | `z000_c0.raw` ... `z061_c3.raw` | 存在 |
| 读取器几何 | 与 `imageCount` 一致 | `geometry_note = reader geometry` |

联调期该类失败过两次，两处原因与处置记在 [Windows 部署](../how-to/deploy-windows.md) 第 7 节。

### R3-3 倾角诊断

跨 61 个连续 Z 步做相位相关：累积漂移 **-0.065 px / +0.087 px**，即 **-0.011 度**——对照真实未补偿 -10 度倾斜应有的 **57.7 px**。元数据 `dAngle` 是 `GalvanoScanner` 的扫描场参数。**倾角校正因此为恒等**（`applied_deg = 0.0`），计划里的「校正倾角」一步变成一次测量加一个书面结论。

### R3-4 405-DAPI 重缩放（全部通道落到同一网格）

| 检查 | 期望 | 实测 |
| --- | --- | --- |
| 每通道层数 | 84 | 84 x 4 |
| AFP 网格一致 | 相同 | `grid_max_abs_diff_um = 0.0` |
| 输出形状 | (84, 4, 2048, 2048) | (84, 4, 2048, 2048)，轴序 `ZCYX` |
| 输出体积 | 约 2.82 GB | 2,818,658,448 字节，336 页 |
| 缩放因子 | 1.3631777 | `sf_at_layer1 = 1.3631776771`，范围 1.3617-1.3632 |
| 运行时间 | 小于 2 分钟 | 30.6 s |

首次写盘产出的是 **336 个独立的 2-D series** 而不是一个 4-D series；改为把整个 memmap 用一次 `TiffWriter.write(..., metadata={"axes": "ZCYX"})` 写出后，复读确认 `series_count = 1`。

### R3-5 图表与回归

五张图按新运行重生成（`chart_channels_mip`、`chart_dapi_before_after_xz`、`chart_tilt_estimate`、`chart_sf_curve`、`chart_multichannel_alignment`）。浏览器端与笔记本未改动，服务检查属 no-op 回归：

| 端点 | 状态 |
| --- | --- |
| `http://127.0.0.1:8050/` | 200 |
| `http://127.0.0.1:8050/_dash-layout` | 200 |
| `http://127.0.0.1:8050/_dash-dependencies` | 200 |
| `http://127.0.0.1:8866/` | 200 |

## 与原计划的偏差（全部由实测迫因）

1. **倾角从「校正」变成「测量」。** 计划预期 -10 度剪切；数据说 0 度。
2. **`merge_check` 重新定义。** 通道间相关峰值 0.007-0.010（噪声），故把「通道偏差 <= 0.5 um」换成网格一致性断言。
3. **内存估算修正。** 四通道同时 float64 是 11.3 GB，不是 22 GB；驱动按通道串行，峰值仍在 2 GB 附近。
4. **通道 2（TRITC）没有明确结构**；如实报告，而不是并进一张「四通道叠加」图上暗示并不存在的一致性。

## 遗留风险与现状

| 风险（v1 记录） | 现状 |
| --- | --- |
| `depth_dependent_rescaling.ipynb` 硬编码作者本机 `D:\axial_scaling\...` | **已处理**：笔记本改为读 `SF_*` 环境变量（提交 `6fc7a39`），默认值复现示例数据 |
| `dash/app.py` 的 CSV 回调引用未声明参数 `critval` | **已修复**：提交 `2765369` 接受 `critval` |
| 载物台 `-10` 度倾角未校正 | **已定性**：实测 -0.011 度，属扫描场参数，无需校正 |
| `winget` 源损坏（`0x8a15000f`） | **仍存**：改用官方安装包；修复可试 `winget source reset --force` 或重装 Desktop App Installer |
| Dash 样式表指向 pythonanywhere（`serve_locally=True` 下告警） | **仍存**：仅影响控件外观 |
| 服务为进程级托管、无开机自启 | **仍存**：需常驻请用可交互登录用户的计划任务或注册服务，见 [服务运维](../how-to/operate-services.md) |

## 回滚

* 上游补丁：对三个 `fix(...)` 提交执行 `git revert <sha>`；`deploy/` 只增不改，与上游路径不重叠。
* 数据：`data\out\_superseded_v1\` 保留 R2 产物；`data\out\v2\` 可删除后重生成，约 31 s 重缩放加约 1 min 平面导出。
* 服务：R3 全程未停未启 Dash/Voila，只发了 HTTP 检查。
