# 证据字段

本页释义 `deploy/docs/reference/evidence/` 下三个机器可读结果文件的字段。它们是三份 JSON 的原样落盘，正文里的数字以它们为准。

## 产物命名

| 文件 | 位置 | 内容 |
| --- | --- | --- |
| `rescaled_zc_v2.tif` | `data\out\v2\` | 84 x 4 x 2048 x 2048 uint16 BigTIFF，轴序 ZCYX，页序 `z*sizeC + c` |
| `rescaled_ch0..3_float32.tif` | `data\out\v2\` | 单通道 float32 版本 |
| `rescale_v2.json` | `data\out\v2\` | 参数、AFP 网格、缩放因子、倾角决策、耗时 |
| `merge_check.json` | `data\out\v2\` | 网格一致性证明与逐通道统计 |
| `parameters.txt` | `data\out\v2\` | 上游约定的栈参数（X/Y/Z nm、NA、n1、n2、lambda、crit、层数） |
| `per_z_mean.npy` | `data\out\v2\` | 每层每通道均值 |
| `tilt_estimate.json` | 日志目录 | 倾角测量结果 |

仓库里的三份 JSON 是本次实测副本，位于 [evidence/](evidence/)。

## rescale_v2.json

| 字段 | 本数据取值 | 含义 |
| --- | --- | --- |
| `version` | 2 | 结果格式版本 |
| `anchor_channel` | 0 | 锚通道索引（DAPI） |
| `tiff_page_order` | Z-major then channel (page index = z*sizeC + c) | 页序约定 |
| `input_shape_CZHW` | [4, 62, 2048, 2048] | 输入形状（通道、Z、Y、X） |
| `output_shape_ZCHW` | [84, 4, 2048, 2048] | 输出形状（Z、通道、Y、X） |
| `params` | NA 0.45 / n1 1.0 / n2 1.33 / lambda 0.461 um / crit Lyakin / ps_z 2.241875 um / ps_xy 0.417745 um | 重缩放所用光学参数 |
| `afp_grid_um` | 84 个采样点，从 0.0 到 186.0756 | 真实焦面位置网格，所有通道共用 |
| `afp_end_um` | 186.07562430433896 | 网格终点 |
| `layer_ratio` | 1.354839 | 层比 = 84 / 62 |
| `sf_at_layer1`、`sf_min`、`sf_max` | 1.3631776771322204 | 缩放因子；整栈恒定（Lyakin 截断全程生效） |
| `tilt.request`、`tilt.applied_deg`、`tilt.note` | auto / 0.0 / 实测 -0.011 度，低于 0.2 度按恒等 | 倾角决策 |
| `seconds` | 30.7 | 重缩放耗时 |

## merge_check.json

| 字段 | 本数据取值 | 含义 |
| --- | --- | --- |
| `grid_identical` | true | 四通道 AFP 网格逐元素一致 |
| `grid_max_abs_diff_um` | 0.0 | 网格最大绝对差 |
| `layers` | 84 | 每通道层数 |
| `channels` | 4 | 通道数 |
| `shape_per_channel` | [84, 2048, 2048] | 每通道形状 |
| `cross_channel_correlation` | not measurable: the four channels carry different structures | 通道间相关不可测的说明 |
| `stats.ch0..ch3` | mean、max、nonzero_fraction、centroid_xy_um | 逐通道统计，数值见 [测试报告 v2](../explanation/test-report-nd2.md) 的 5.2 节 |

## tilt_estimate.json

| 字段 | 本数据取值 | 含义 |
| --- | --- | --- |
| `channel` | 0 | 参与测量的通道 |
| `steps` | 61 | 相邻平面步数（62 层） |
| `depth_um` | 136.75437448873103 | 名义栈深 |
| `total_dx_px`、`total_dy_px` | -0.0647、0.0869 | 跨 61 步累积漂移 |
| `angle_deg`、`angle_deg_y` | -0.0113、0.0152 | 由漂移换算的倾角 |
| `expected_shift_px_if_10deg_uncompensated` | 57.7229 | 若 -10 度确为未补偿倾斜应有的位移 |
| `per_step`、`sharpness_peak_map`、`sharpness_fit_residual_layers` | 逐层明细；残差 22.2 | 锐度法的明细与残差（用于说明其不可信） |
| `metadata_tilt_deg`、`deviation_from_metadata_deg` | -10.0、9.9887 | 与元数据角度的差 |
| `verdict` | measured drift is ~0: ... | 判词；英文原串来自脚本逻辑 |

## 怎么用这三个文件验收

```powershell
python -c "import json; d=json.load(open('rescale_v2.json')); print(d['anchor_channel'], d['layer_ratio'], d['sf_min'], d['sf_max'])"
python -c "import json; d=json.load(open('merge_check.json')); print(d['grid_identical'], d['grid_max_abs_diff_um'], d['layers'])"
```

期望输出：`0 1.354839 1.3631776771322204 1.3631776771322204` 与 `True 0.0 84`。

## 相关文档

* 数字背后的结论：[测试报告 v2](../explanation/test-report-nd2.md)
* 参数怎么给：[脚本参数](scripts.md)
* 归档的 v1 单通道 JSON：[v1 归档](../archive/v1/index.md)
