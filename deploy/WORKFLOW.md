# 工作流

本仓库是单人维护、单一远端（`origin` = `Mocondo842/SF`）的分支模型，取 GitLab Flow 的简化形态：主干一条、功能分支短命、发布靠 tag。

## 分支

| 分支 | 用途 | 规则 |
| --- | --- | --- |
| `master` | 主干，始终可运行 | 只接受通过文档审计与实跑的合并 |
| `feat/<slug>` | 新功能（脚本、图表、文档新增） | 从 `master` 切出，合并后删除 |
| `fix/<slug>` | 缺陷修复（含上游缺陷） | 每处上游改动一个独立提交，便于 `git revert` |
| `docs/<slug>` | 纯文档改动 | 不夹带代码改动 |

单人维护期允许直接在 `master` 上提交小改动，但上游文件改动必须单独成一个提交并写明理由。

## 提交

前缀固定为 `feat|fix|docs|chore|deploy|test(scope): summary`，正文写「为什么」而不是「改了什么」。示例：`fix(rescale): guard rescale_stack against n1==n2`。

## 推送与发布

* 推送前自查：`git status` 干净、文档审计 exit 0、`git diff` 未触碰上游文件（`README.md`、`dash/`、`rescaling_of_microscopy_data/`、`notebook.ipynb`、`LICENSE`、`CITATION.cff`、`environment.yml`）。
* 对外可见的行为变化必须同步 `CHANGELOG.md` 的 `[未发布]` 小节。
* 推送与打 tag 属人工决定：本仓库的远端是公开 fork，推送前确认内容不含内网地址、主机名、实验室用户名（文档里一律用 `<IMG>`、`<SF>`、`<FIJI>`、`<LAB_USER>` 占位）。

## 文档审计门禁

改动文档后必须通过审计（在本仓库根目录执行，审计单元是 `deploy/`）：

```bash
node ~/.agents/skills/project-documentation/scripts/audit_docs.mjs --root deploy --tier 2 --strict
```

要求 exit 0：单 H1、README 段序与短描述、`CHANGELOG` 的 `[未发布]`、四象限目录齐全、代码块有语言标注、相对链接可达、无模板占位符。仓库根目录的 `README.md` 是上游原文，不纳入本审计单元。

## 执行时间线

| 轮次 | 内容 | 记录 |
| --- | --- | --- |
| R1 | 工具链、venv、Dash/Voila、PSF-Extractor、`psf_extra` 垫片 | [部署历史](docs/explanation/deployment-history.md) |
| R2 | 目录整理、ND2 -> TIFF、单通道重缩放（结论后被取代） | 同上，及 [v1 归档](docs/archive/v1/index.md) |
| R3 | fork 同步、多通道平面导出、405-DAPI 重缩放、倾角诊断 | [部署历史](docs/explanation/deployment-history.md) |

## 回滚

* 上游补丁：对三个 `fix(...)` 提交执行 `git revert`；`deploy/` 与上游路径不重叠，删掉整棵子树即可回到上游状态。
* 数据产物：`data\out\v2\` 可删除后重生成，约 31 s 重缩放加约 1 min 平面导出。
* 文档：一次提交一次回滚，归档件与 `MANIFEST.sha256` 保留原件指纹。
