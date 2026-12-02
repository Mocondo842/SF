# 依赖说明

运行环境是 Windows 上的项目级 venv（Python 3.11）。依赖清单是 [requirements-sf-win.txt](../../requirements-sf-win.txt)，安装脚本是 [run_pip_install.ps1](../../scripts/run_pip_install.ps1)。

## 清单结构

| 分组 | 内容 |
| --- | --- |
| 打包 | `setuptools>=68,<81`、`wheel` |
| 科学计算 | `numpy<2`、`scipy`、`pandas`、`matplotlib`、`scikit-image`、`tifffile`、`tqdm` |
| 笔记本 | `jupyterlab`、`voila`、`ipywidgets`、`ipympl`、`mpl_interactions` |
| Dash 前端 | `dash>=2.14,<3`、`plotly>=5.18,<6` |

清单只对少数几项做硬约束，其余依赖取安装时的最新兼容版本；实测跑通的组合见下一节。

## 实测版本（2026-12-01，Windows 11 + Python 3.11.9）

| 包 | 版本 |
| --- | --- |
| numpy | 1.26.4 |
| scipy | 1.17.1 |
| pandas | 3.0.6 |
| tifffile | 2026.3.3 |
| scikit-image | 0.26.0 |
| dash | 2.18.2 |
| plotly | 5.24.1 |

另有 PSF-Extractor 0.2（从源码目录 `pip install .` 安装）与一个 `psf_extra` 垫片，见 [Windows 部署](../how-to/deploy-windows.md) 第 3、4 节。

## 为什么这几条是硬约束

* `numpy<2`：固定的 scipy、scikit-image、PSF-Extractor 组合在 numpy 2 上会崩，升 numpy 必须同时升三者。
* `setuptools<81`：PSF-Extractor 仍在 `import pkg_resources`，该模块在 setuptools 81 被移除，装不上或用不了。
* `dash>=2.14,<3` 与 `plotly>=5.18,<6`：上游 `dash/app.py` 用的是 `app.run_server` 与 `go.Line`，Dash 3 / Plotly 6 已移除这些 API。
* venv 不可搬移：`voila.exe`、`jupyter-lab.exe` 把 venv 绝对路径写死在 exe 内，目录一变就得重建。

## 相关文档

* 从零装一遍：[第一次跑起来](../tutorials/first-run.md)
* 安装步骤与排障：[Windows 部署](../how-to/deploy-windows.md)
