# 贡献约定

本仓库面向实验室内部使用，接受 PR；提问与缺陷报告走仓库 issue。以下是硬性约定，违反会被挡在合并之前。

## 数据一律不入库

`.gitignore` 覆盖 `*.nd2`、`*.tif`、`*.tiff`、`*.raw`、`*.bin`、`*.npy`、`logs/`、`charts/run-*/`。提交前用 `git status` 确认没有实际数据被 `git add`（单个 ND2 约 2 GB）。

## 脚本约定

* 驱动脚本放 `deploy/scripts/`，一个脚本一件事；`.cmd` 包装按自身位置推路径，不要写死盘符。
* 参数用 `argparse` 定义并带默认值，默认值应当复现实测结果；新增参数必须同步 `docs/reference/scripts.md`。
* 不修改上游文件来绕问题：上游缺陷单独提交、单独可 `git revert`，并在 `CHANGELOG.md` 记录。

## 文档约定

* 唯一文档树是 `deploy/docs/`，按 Diátaxis 四象限落位：教程 / 操作指南 / 参考 / 解释。新增文档必须在 `docs/index.md` 里加一行「我想…… 看这篇」。
* 正文语言为中文；仓库根 `README.md` 保持上游英文原文。
* 只写可验证的事实：命令、路径、版本、数字都必须来自实际仓库或实际运行结果；不确定就先跑一次或标「未验证」。
* 内部标识一律占位符：`<IMG>`、`<SF>`、`<FIJI>`、`<LAB_USER>`、`<LAB_PC>`、`<LAB_HOST>`。
* 每个文件只有一个一级标题，代码块必须标注语言，相对链接必须可达。

## 变更记录

对使用者可感知的变化（新脚本、参数变化、行为变化、文档删除或重写）必须在 `CHANGELOG.md` 的 `[未发布]` 小节按「新增 / 变更 / 弃用 / 移除 / 修复 / 安全」记录。

## 提交前自检

```bash
node ~/.agents/skills/project-documentation/scripts/audit_docs.mjs --root deploy --tier 2 --strict   # 必须 exit 0
git status --porcelain                                                                              # 必须为空
```

流程细节见 [WORKFLOW.md](WORKFLOW.md)，文档入口见 [docs/index.md](docs/index.md)。
