# 显微数据测试报告：nd2 -> TIFF -> 深度相关重缩放

执行时间：2026-12-01 18:10–18:40（目标主机本地时间）
执行方式：WinRM HTTPS 5986 + NTLM 远程编排；全部命令与日志落盘于 `C:\Users\<LAB_USER>\APP\ImageSF\logs`
执行环境：`<LAB_PC>` / Windows 11 Pro 10.0.26300 / 32 逻辑核 / 253.6 GB RAM

---

## 一、测试对象与真实元数据

| 项目 | 值 | 来源 |
| --- | --- | --- |
| 源文件 | `b3bupai  0.418um 2048 -10degree - Deconvolved 20 iterations, Type Richardson-Lucy.nd2` | `data\in\` |
| 文件大小 | 1984.6 MB | 文件系统 |
| 容器格式 | `Nikon ND2`（Bio-Formats 8.5.0 原样识别，无需修复） | `logs\bf_metadata.txt` |
| Series | 1 | 同上 |
| 平面数（Z） | 248 | 同上（`imageCount=248`） |
| XY 尺寸 | 2048 x 2048 | 同上 |
| 像素类型 | uint16（`bitsPerPixel=16`, `pixelType=3`, littleEndian） | 同上 |
| XY 像素尺寸 | 0.417745 µm | `G.dCalibration` |
| Z 步进 | 2.241875 µm | `G.dZStep` / `G.dZAxisCalibration`（与文件名 `0.418um` 不同：0.418 是 XY 像素尺寸） |
| 物镜 | `PLAN APO λD 10x OFN25 DIC N1`（10x） | `G.sObjective` / `G.dMagnification` |
| 数值孔径 | NA 0.45 | `G.dObjectiveNA` |
| 折射率 | n1 = 1.0，n2 = 1.0（干燥，无介质失配） | `G.dRefractIndex1` / `G.dRefractIndex2` |
| 激发波长 | 640 nm（发射 699 nm） | `G.ExWavelength` / `G.EmWavelength` |
| 载物台倾角 | -10°（`dAngle=-10`） | `Configuration #1...GalvanoScanner` |
| 灰度范围 | min 0 / max 7324（远未用满 16 bit） | 实测 stack |

---

## 二、格式兼容性结论

1. **`.nd2` 本身没有格式兼容问题**：Bio-Formats 8.5.0 直接读通 248 个平面，无截断、无丢平面（`DONE planes=248`）。
2. 仍按要求用本机 Fiji（`C:\Users\<LAB_USER>\APP\Fiji`，内含 Bio-Formats 8.5.0）完成格式转换，为 SF 管线的
   `utils.load_stack`（TIFF/多页）准备可用输入。
3. **Fiji 无 GUI 转换的三次尝试（实测）**：

| 方案 | 结果 | 关键报错 |
| --- | --- | --- |
| `fiji-windows-x64.exe --headless --console -macro bf_convert.ijm` | 失败 | 启动器立即退出（exit 0），日志只有 `EXITCODE=0`，0 个产物；`--version` 也无任何输出 |
| `java -cp "Fiji\jars\*;Fiji\plugins\*" ij.ImageJ -batch bf_convert.ijm` | 失败 | `java.awt.HeadlessException`，栈：`IJ.init -> Menus.addMenuBar -> java.awt.Menu.<init>`（宏内执行 `run("Bio-Formats Importer")` 必然初始化 AWT 菜单） |
| `java -cp "ImageSF\scripts;Fiji\jars\*" Nd2Dump`（直接调 Bio-Formats Java API） | **成功** | 无（不触碰 AWT） |

> 说明：Fiji 中**没有** `loci/formats/tools/ImageConverter`、`ImageInfo`、`ShowInf` 类（`jars\formats-gpl-8.5.0.jar` /
> `formats-bsd` / `formats-api` / `plugins\bio-formats_plugins-8.5.0.jar` 均无），因此 bftools 命令行转换器不可用；
> 最终采用 Bio-Formats Java API（`loci.formats.ImageReader`）自行导出平面。

### 2.1 实际使用的转换方式与参数

| 参数 | 取值 |
| --- | --- |
| 读取器 | `loci.formats.ImageReader`（自动探测 -> `Nikon ND2`） |
| series | 0（共 1 个） |
| 裁剪 / 降采样 | 无（全幅 2048 x 2048） |
| 通道拆分 | 不拆分（`interleaved=false`, `rgb=false`） |
| 位深 | 保持 uint16（无缩放、无 8bit 归一化） |
| 压缩 | 无（原始平面落盘） |
| 输出粒度 | 逐平面 `.raw`（`slice_0001.raw` … `slice_0248.raw`，每平面 8,388,608 字节） |
| 输出目录 | `C:\Users\<LAB_USER>\APP\ImageSF\data\in\planes\`（248 个文件，合计 1984.0 MB，实测） |
| 元数据转储 | `C:\Users\<LAB_USER>\APP\ImageSF\logs\bf_metadata.txt`（2532 行，含全部 Nikon 全局/Series 元数据） |
| 二次组装 | `run_rescale.py` 用 `tifffile` 写多页 BigTIFF：`data\out\converted_full.tif`（1984.1 MiB，`axes=ZYX`, minisblack） |

耗时：Java 进程读入 248 平面并落盘在 60 秒内完成（`logs\nd2dump.log` 的 `PROGRESS 225/248 -> DONE`，首次轮询即已完成）。

---

## 三、深度相关重缩放执行结果

驱动：`C:\Users\<LAB_USER>\APP\ImageSF\scripts\run_rescale.py`（调用上游 `SF\rescaling_of_microscopy_data\utils.py` 的
`rescale_stack(stack, NA, n1, n2, lam_0, ps_z, crit='Lyakin')`，未修改任何上游文件）。

### 3.1 场景 A —— 元数据真实光学（n1 == n2）

| 指标 | 结果 |
| --- | --- |
| 参数 | 取实测元数据：NA 0.45 / n1 1.0 / n2 1.0 / λ 0.64 µm / ps_z 2.241875 µm / crit Lyakin |
| 理论 | n2/n1 = 1 ⇒ 缩放因子 s(z) ≡ 1 |
| 输入/输出 | (248, 2048, 2048) -> (248, 2048, 2048)（identity，直接复用输入数组） |
| 缩放因子范围 | 1.0000 – 1.0000 |
| 名义/视在深度 | 553.74 µm -> 551.50 µm |
| NaN 单元 | 0 |
| 耗时 | 2.4 s |

### 3.2 场景 B —— 回退光学参数（对照演示，非该数据真实参数）

| 指标 | 结果 |
| --- | --- |
| 参数 | NA 1.4 / n1 1.51（油）/ n2 1.33（水）/ λ 0.51 µm / ps_z 2.241875 µm / crit Lyakin |
| 输入/输出 | (248, 2048, 2048) -> **(216, 2048, 2048)** |
| 缩放因子范围 | 0.7249 – 0.8724（近表面 0.7249 快速上升，>100 µm 后稳定在 0.87 附近） |
| 名义/视在深度 | 553.74 µm -> 483.08 µm（重采样到 482.00 µm 覆盖） |
| NaN 单元 | 0 |
| 均值/最大值 | 9.638 / 6364.3 |
| 耗时 | 8.5 s |

### 3.3 产物清单（`data\out\`）

| 文件 | 大小 | 说明 |
| --- | --- | --- |
| `converted_full.tif` | 1984.1 MiB | 248 平面 uint16 多页 BigTIFF（转换结果） |
| `rescaled_metadata_identity_uint16.tif` | 1984.1 MiB | 场景 A（与转换结果同数据） |
| `rescaled_fallback_float32.tif` | 3456.1 MiB | 场景 B 原始 float32（216 平面） |
| `rescaled_fallback_8bit.tif` | 864 MiB | 场景 B 的 8bit 版本（上游 `save_stack` 写出的 `eight_bit_as(..., uint8)`） |
| `parameters.txt` | 254 B | 上游约定的栈参数（X/Y/Z nm、NA、n1、n2、λ、crit） |
| `rescale_result.json` | 1941 B | 全流程结构化结果（元数据、两场景参数/形状/因子/耗时） |
| `charts\*` | 4 张 | 见第四节 |

全流程（读平面 -> BigTIFF -> 两场景重缩放 -> 3 张数据图）总计 22.8 s；峰值内存约 11 GB（uint16 栈 2.08 GB + float64 输出 8.5 GB）。

---

## 四、图表（均来自本次真实运行数据）

| 图 | 内容 | 文件 |
| --- | --- | --- |
| 目录整理图 | 整理前（APP 下代码/脚本/文档/日志混放） vs 整理后（统一 `APP\ImageSF\` + 子目录） | `data\out\charts\chart_dir_layout.png`（69.8 KB） |
| 缩放因子曲线 | 两场景 s(z) 随名义焦深变化（场景 A 恒 1.0；场景 B 0.72->0.87） | `...\chart_scaling_factor.png`（39.3 KB） |
| XY 最大强度投影 | 原始 248 平面 vs 场景 B 216 平面的 MIP 对比 | `...\chart_rescale_mip.png`（483.4 KB） |
| 中央 XZ 切面 | 原始 vs 场景 B（aspect 按 z/xy = 5.37 校正，可见层间距被压缩） | `...\chart_rescale_xz.png`（288.6 KB） |

---

## 五、本次发现的问题与处置

| 问题 | 处置 | 证据 |
| --- | --- | --- |
| Fiji Jaunch 启动器 headless 静默失效（exit 0、无日志、无产物） | 弃用启动器，改直接调用捆绑 JDK21 + Bio-Formats Java API | `logs\bf_convert.log` 仅 `EXITCODE=0`；`fiji-windows-x64.exe --version` 无输出 |
| ImageJ1 宏执行 BF 导入必崩（`java.awt.HeadlessException`，`IJ.init` 建菜单） | 同上，绕开 ImageJ1 与 AWT | `logs\bf_convert.log` 栈首行 `java.awt.HeadlessException` |
| **上游 `rescale_stack` 在 s(z)≡1 时 0 除** | 驱动脚本加 `abs(n1-n2)<1e-9` identity 分支（不改上游文件） | 首版运行场景 A 产出 NaN 单元 1,031,798,784（≈247×2048×2048 全部为 NaN）；修正后 NaN=0 |
| `parameters.txt` 中形状字段标签错位（写成 input shape=216 / output shape=2048） | 重写为 `output z-slices: 216` / `XY size: 2048 x 2048` | 当前 `data\out\parameters.txt` |
| 二进制回传：60000 字节 base64 分块被 WinRM 输出截断 | 改用 20000 字节分块 + 段校验（大小比对） | 3 张图 + JSON 全部 `size == got` |

---

## 六、限制与未做的事（如实说明）

- **未做倾角校正**：载物台 `-10°` 倾斜未补偿（上游无此功能），本测试按常规 Z 栈处理。
- **场景 A 是 identity**：该数据为干燥 10x NA 0.45、n1 = n2 = 1.0，物理上不存在折射率失配，
  因此 SF 的深度相关重缩放在此数据上是恒等变换——这是正确结果，不是失败。场景 B 仅用于展示方法在
  失配条件下的实际行为。
- **单通道 / 单 series**：只处理 series 0；该文件本身只有 1 个 series、1 通道。
- **`-10degree` 与 `Deconvolved 20 iterations`** 属采集/上游处理属性，未重复反卷积。
