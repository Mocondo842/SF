# SF 部署包（deploy bundle）

把 hoogenboom-group/SF 的深度相关重缩放做成可在 Windows 上一键跑通、并带完整文档的部署包。

## 背景

[hoogenboom-group/SF](https://github.com/hoogenboom-group/SF) 是论文《Depth-dependent scaling of axial distances in light microscopy》（Loginov 等，[OPTICA 520595](https://doi.org/10.1364/OPTICA.520595)）的配套软件，提供折射率失配下随深度变化的轴向重缩放。上游仓库不是可安装的 Python 包，也没有操作文档，直接照论文跑会撞上若干环境与数据模型问题。

本目录是本 fork 唯一新增的子树 `deploy/`：脚本、图表、机器可读结果与全部文档。它只增不改——除了下面「上游修复」列出的三处缺陷，不修改也不遮蔽任何上游文件。仓库根目录的 `README.md` 是上游原文（英文），有意保持不动。

## 安装

先备好 Python 3.11 与一份 SF 检出，然后在仓库内跑安装脚本（幂等，可重跑）：

```powershell
powershell -ExecutionPolicy Bypass -File deploy\scripts\run_pip_install.ps1
```

脚本会给 `<SF>\.venv` 建环境并装 [requirements-sf-win.txt](requirements-sf-win.txt)。装完还要写一个 `psf_extra` 兼容垫片，否则 SF 的 `utils.py` 导入失败。完整步骤（含 winget 不可用时的官方安装包路径、PSF-Extractor 本地安装）见 [Windows 部署](docs/how-to/deploy-windows.md)。

## 使用

最短路径是起服务并确认页面能打开：

```powershell
deploy\scripts\run_dash.cmd 8050
deploy\scripts\run_voila.cmd 8866
# 期望 http://127.0.0.1:8050/ 与 http://127.0.0.1:8866/ 均 200
```

要把 `.nd2` 变成重缩放后的多通道体数据与图表，见 [从 ND2 到成图](docs/how-to/nd2-to-charts.md)。

## 目录结构

```text
deploy/
  requirements-sf-win.txt        依赖清单（Windows venv，Python 3.11）
  scripts/
    run_pip_install.ps1          建/更新 venv 并装依赖
    run_dash_local.py            Dash 启动器（替换上游硬编码的 PythonAnywhere 路径）
    run_dash.cmd  run_voila.cmd  两个服务的脱会话启动包装
    Nd2Dump.java                 Bio-Formats 平面导出，写 z###_c###.raw
    nd2dump.cmd                  编译并调用 Nd2Dump（用 Fiji 自带 JDK）
    rescale_channels.py          多通道重缩放；全部通道共用一个 AFP 网格
    tilt.py                      相位相关倾角测量（另有 apply_tilt 函数做刚性剪切）
    make_charts.py               5 张图的生成器
  docs/                          唯一文档树，入口是 docs/index.md
  charts/                        实测产出的图（_superseded_v1/ 为已取代的 v1 图）
```

## 上游修复

三处缺陷各自独立提交，可单独 `git revert`：

1. `rescaling_of_microscopy_data/utils.py`——`n1 == n2` 时 `rescale_stack` 返回全 NaN（恒等缩放下 AFP 间距为 0，反距离权重除零）。现在返回恒等结果，插值循环也容忍退化间距。
2. `rescaling_of_microscopy_data/depth_dependent_rescaling.ipynb`——数据路径与光学参数改为读 `SF_DATA_DIR`、`SF_N1`、`SF_N2`、`SF_NA`、`SF_LAMBDA_UM`、`SF_PS_XY_UM`、`SF_PS_Z_UM`、`SF_STACK_NAME`，默认值复现示例数据。
3. `dash/app.py`——CSV 导出回调声明了 `critval` 输入却未接收该参数，导出时抛 `NameError`。

## 数据策略

不提交任何显微数据：`.gitignore` 排除 `*.nd2`、`*.tif`、`*.tiff`、`*.raw`、`*.bin`、`*.npy`、`logs/` 与 `charts/run-*/`。入库内容体积可用 `git ls-files -z | xargs -0 du -cb | tail -1` 复核。

## 文档

文档全部位于 [docs/](docs/index.md)，按 Diátaxis 四象限组织：

| 想知道什么 | 从哪开始 |
| --- | --- |
| 第一次跑起来 | [教程](docs/tutorials/first-run.md) |
| 部署、处理数据、运维服务 | [操作指南](docs/how-to/deploy-windows.md) |
| 参数、字段、依赖版本 | [参考](docs/reference/scripts.md) |
| 为什么这样设计、结论从哪来 | [解释](docs/explanation/multichannel-rescaling.md) |
| v1 时代的旧文档 | [归档](docs/archive/v1/index.md) |

## 参与贡献

数据不入库、脚本放 `deploy/scripts`、文档改动同步 `CHANGELOG.md`、提交前文档审计必须 exit 0。细则见 [CONTRIBUTING.md](CONTRIBUTING.md)，分支与发布约定见 [WORKFLOW.md](WORKFLOW.md)。

## 许可证

CC BY 4.0（Attribution 4.0 International），见仓库根目录 `LICENSE`。上游软件与论文版权归 Ernest van der Wee、Daan Boltje、Sergey Loginov。
