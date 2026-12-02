# 脚本参数

本页是 `deploy/scripts/` 下各脚本的参数表，取值直接取自各脚本的 `argparse` 定义与 `.cmd` 包装里的实际逻辑。用法示例见 [从 ND2 到成图](../how-to/nd2-to-charts.md)。

## rescale_channels.py

多通道深度相关重缩放：以锚通道为基准，其余通道复用同一 AFP 网格并断言一致。

```powershell
python deploy/scripts/rescale_channels.py --planes-dir <planes_zc> --out <out dir> [选项]
```

| 参数 | 默认 | 说明 |
| --- | --- | --- |
| `--planes-dir` | 必需 | 平面目录，文件名形如 `z###_c###.raw` |
| `--out` | 必需 | 输出目录，写 `rescaled_zc_v2.tif`、`rescale_v2.json`、`merge_check.json` 等 |
| `--sf-dir` | 无 | SF 检出目录（导入 `rescaling_of_microscopy_data/utils.py` 用） |
| `--size-c` | 4 | 通道数 |
| `--size-z` | 62 | 每通道 Z 层数 |
| `--size-xy` | 2048 | 平面边长 |
| `--anchor` | 0 | 锚通道索引（本数据 0 = DAPI）；其余通道网格必须与它一致，否则中止 |
| `--NA` | 0.45 | 数值孔径 |
| `--n1` | 1.0 | 物镜侧折射率 |
| `--n2` | 1.33 | 样品侧折射率 |
| `--lam` | 0.461 | 波长（um），取锚通道发射带中心 |
| `--crit` | Lyakin | 临界值模型，可选 Lyakin / Loginov / None |
| `--ps-z` | 2.2418749916185416 | Z 步长（um） |
| `--ps-xy` | 0.41774548302639974 | XY 像素（um） |
| `--tilt` | auto | 倾角策略；auto 下实测倾角低于 0.2 度即按恒等处理，并在 JSON 里写 `applied_deg` |

退出行为：任一通道 AFP 网格与锚不一致时直接中止，不写半成品。

## tilt.py

用相邻平面相位相关测量跨平面漂移，并把它与元数据里的角度对照。

```powershell
python deploy/scripts/tilt.py --planes-dir <planes_zc> --estimate --out <log dir> [选项]
```

| 参数 | 默认 | 说明 |
| --- | --- | --- |
| `--planes-dir` | 必需 | 平面目录 |
| `--size-c` | 4 | 通道数 |
| `--size-z` | 62 | 每通道 Z 层数 |
| `--channel` | 0 | 参与测量的通道 |
| `--estimate` | 关闭 | 测量模式；结果写 `<out>/tilt_estimate.json` |
| `--out` | . | 输出目录 |
| `--metadata-tilt` | -10.0 | 元数据记录的倾角，用于算 `deviation_from_metadata_deg` |

注意：`apply_tilt()` 是脚本内的函数（刚性剪切），不是命令行参数；要施加剪切需要在代码里调用。

## make_charts.py

从重缩放产物出 5 张图。

```powershell
python deploy/scripts/make_charts.py --out-dir <v2 out> --charts-dir <charts> --planes-dir <planes_zc> [选项]
```

| 参数 | 默认 | 说明 |
| --- | --- | --- |
| `--out-dir` | 必需 | 含 `rescaled_zc_v2.tif` 与 `rescale_v2.json` 的目录 |
| `--charts-dir` | 必需 | 图输出目录 |
| `--planes-dir` | 必需 | 原始平面，用于重缩放前的对照图 |
| `--size-c` | 4 | 通道数 |
| `--size-z` | 62 | 每通道 Z 层数 |
| `--layers` | 84 | 重缩放后的层数 |
| `--size-xy` | 2048 | 平面边长 |
| `--tilt-json` | 无 | `tilt_estimate.json` 路径；不给则倾角对比图降级 |

## Nd2Dump.java

Bio-Formats 平面导出器，由 `nd2dump.cmd` 编译并调用。

```text
Nd2Dump <input.nd2> <outDir> <metaTxt> [sizeC] [sizeZ]
```

* `outDir` 写出 `z%03d_c%d.raw`（`z = i / sizeC`、`c = i % sizeC`，即 Bio-Formats 的 `XYCZT` 通道最快顺序）；
* `metaTxt` 记录 `sizeC/sizeZ/sizeT/dimensionOrder`、每通道名称与发射波长；
* `sizeC` / `sizeZ` 只在读取器自身几何与 `imageCount` 不一致时才生效，一致时忽略并写 `geometry_note = reader geometry`。

## .cmd 包装

| 脚本 | 用法 | 关键行为 |
| --- | --- | --- |
| `run_dash.cmd` | `run_dash.cmd <port>` | 用 venv 里的 `python.exe` 跑 `run_dash_local.py --host 127.0.0.1 --port <port>`；`SF_ROOT` 默认脚本上两级，venv python 缺失时回退系统 `python` |
| `run_voila.cmd` | `run_voila.cmd <port>` | 用 venv 里的 `voila.exe` 跑 `notebook.ipynb`，`--Voila.ip=127.0.0.1` |
| `nd2dump.cmd` | `nd2dump.cmd [file.nd2]` | 环境变量 `FIJI`（默认 `C:\Fiji`）与 `FIJI_JDK`（默认 `%FIJI%\java\win64`）；无参数时取 `<IMG>\data\in\*.nd2` 的第一个；编译 `Nd2Dump.java` 到 `<IMG>\scripts`，日志落 `<IMG>\logs\nd2dump.log` |
| `run_pip_install.ps1` | 无参数 | 按自身位置推路径，建或更新 venv，装 `pip`、`setuptools>=68,<81`、`wheel` 与 `deploy\requirements-sf-win.txt`；幂等，可重跑 |

`.cmd` 里的 `<IMG>` 与 `SF_ROOT` 都按脚本位置推出来：脚本放在 `<IMG>\scripts\` 时 `<IMG>` 为项目根、`SF_ROOT` 为其上两级；ND2 与图表输出落在 `<IMG>\data\` 与 `<IMG>\logs\`。

## 相关文档

* 参数含义背后的原理：[多通道重缩放](../explanation/multichannel-rescaling.md)
* 产物与 JSON 字段：[证据字段](evidence.md)
* 依赖与版本：[依赖说明](requirements.md)
