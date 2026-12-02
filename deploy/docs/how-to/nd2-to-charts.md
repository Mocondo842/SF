# 从 ND2 到成图：平面导出、多通道重缩放、倾角测量与出图

适用场景：已有一个 Nikon `.nd2` 文件，要得到重缩放后的多通道体数据与配套图表。前置环境见 [Windows 部署](deploy-windows.md)；参数逐项说明见 [脚本参数](../reference/scripts.md)。

下面用 `<IMG>` 表示项目根目录、`<FIJI>` 表示 Fiji 安装目录。

## 1. 导出平面（Bio-Formats Java API）

```powershell
<IMG>\scripts\nd2dump.cmd "D:\path\to\file.nd2"
```

等价于手工两步：

```text
<FIJI>\java\win64\zulu21...\bin\javac.exe -cp "<FIJI>\jars\*" -d scripts scripts\Nd2Dump.java
<FIJI>\java\win64\zulu21...\bin\java.exe  -Xmx16g -cp "scripts;<FIJI>\jars\*" Nd2Dump "<file.nd2>" "<IMG>\data\in\planes_zc" "<IMG>\logs\nd2_channels.txt" 4 62
```

结尾的 `4 62` 只在读取器自身几何与 `imageCount` 不一致时才强制 `sizeC=4`、`sizeZ=62`；本文件读取器一致，这两个值被忽略，元数据写 `geometry_note = reader geometry`。

产物命名规则是本步骤唯一容易踩坏的地方：多通道 ND2 **不是**一个长 Z 栈。Bio-Formats 返回 `dimensionOrder=XYCZT`，即**通道最快**，`index = c + sizeC * z`。因此 `Nd2Dump` v2 写 `z%03d_c%d.raw`，其中 `z = i / sizeC`、`c = i % sizeC`。用文件名顺序拼栈之前先做一次交错校验：按步长 4 取平面，相邻相关性应为 0.92-0.99；把文件切成四段连续 62 平面则不应相关（0.13-0.26）。

读回单通道：

```python
stack_c = np.stack([np.fromfile(f"z{z:03d}_c{c}.raw", np.uint16).reshape(2048, 2048)
                    for z in range(62)])
```

## 2. 多通道重缩放

```powershell
python scripts\rescale_channels.py --planes-dir "<IMG>\data\in\planes_zc" ^
    --sf-dir "<IMG>\SF" --out "<IMG>\data\out\v2" ^
    --size-c 4 --size-z 62 --anchor 0 ^
    --NA 0.45 --n1 1.0 --n2 1.33 --lam 0.461 --crit Lyakin --tilt auto
```

`--anchor 0` 指 DAPI 通道；它的 AFP 网格被其余通道复用，任一通道网格与锚不一致时驱动直接中止。为什么一套映射在本数据上严格成立、什么情况下不成立，见 [多通道重缩放](../explanation/multichannel-rescaling.md)。

期望结果：`rescaled_zc_v2.tif`，形状 `(84, 4, 2048, 2048)`、轴序 `ZCYX`、页序 `z*sizeC + c`，约 2.82 GB。

## 3. 倾角测量

```powershell
python scripts\tilt.py --planes-dir "<IMG>\data\in\planes_zc" --estimate --out "<IMG>\logs"
```

该命令用相邻平面相位相关报告跨平面漂移。实测倾角低于 0.2 度时，重缩放按恒等处理（本文件即如此：-0.011 度，而元数据 `dAngle=-10` 是 `GalvanoScanner` 的扫描场参数）。判据与反例见 [测试报告 v2](../explanation/test-report-nd2.md) 第 4 节。

## 4. 出图

```powershell
python scripts\make_charts.py --out-dir "<IMG>\data\out\v2" ^
    --charts-dir "<IMG>\data\out\v2\charts" --planes-dir "<IMG>\data\in\planes_zc" ^
    --size-c 4 --size-z 62 --layers 84 --tilt-json "<IMG>\logs\tilt_estimate.json"
```

产出 5 张图：通道最大投影、DAPI 前后 XZ 对比、倾角估计、sf 曲线、多通道对齐。图与数字的对应关系见 [测试报告 v2](../explanation/test-report-nd2.md) 第 8 节。

## 5. 验收

* `rescale_v2.json` 里 `anchor_channel = 0`、`sf_min/sf_max` 在 1.3617-1.36318、`layer_ratio = 1.354839`；
* `merge_check.json` 里 `grid_identical = true` 且 `grid_max_abs_diff_um = 0.0`；
* 输出 TIFF 复读 `series_count = 1`（若为 336 个 2-D series，说明写盘方式退化了）。

字段逐项释义见 [证据字段说明](../reference/evidence.md)。

## 6. 常见故障（流水线）

| 症状 | 原因 | 处置 |
| --- | --- | --- |
| 重缩放后整栈 NaN | `rescale_stack` 在 `n1 == n2` 时（AFP 间距为 0，反距离权重除零） | 本 fork 已在上游代码修复，驱动另有一道保护 |
| 读页时 `IndexError: list index out of range` | TIFF 被写成 336 个独立 2-D series | 整个 4-D memmap 用一次 `TiffWriter.write`，带 `metadata={"axes": "ZCYX"}` |
| 驱动在网格断言处中止 | 某通道 AFP 网格与锚不同（光学或波长填错） | 核对 `--anchor` 与 `--NA` / `--n1` / `--n2` / `--lam` / `--crit` |

环境与服务类故障（Java、`HeadlessException`、`pkg_resources`、venv 搬移）见 [Windows 部署](deploy-windows.md) 第 7 节。

## 相关文档

* 为什么一套映射够用：[多通道重缩放](../explanation/multichannel-rescaling.md)
* 数据结论：[测试报告 v2](../explanation/test-report-nd2.md)
* 参数逐项：[脚本参数](../reference/scripts.md)
* 字段释义：[证据字段](../reference/evidence.md)
