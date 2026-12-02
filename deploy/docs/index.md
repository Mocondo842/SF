# 文档索引

| 我想…… | 看这篇 |
| --- | --- |
| 第一次把这套东西跑起来 | [教程：第一次跑起来](tutorials/first-run.md) |
| 在 Windows 上完整部署一遍 | [操作指南：Windows 部署](how-to/deploy-windows.md) |
| 把 `.nd2` 处理成体数据和图 | [操作指南：从 ND2 到成图](how-to/nd2-to-charts.md) |
| 停服务、看日志、让它常驻 | [操作指南：服务运维](how-to/operate-services.md) |
| 查脚本参数 | [参考：脚本参数](reference/scripts.md) |
| 查 JSON 字段含义 | [参考：证据字段](reference/evidence.md) |
| 查依赖版本与锁定的理由 | [参考：依赖说明](reference/requirements.md) |
| 理解为什么四个通道能共用一套映射 | [解释：多通道重缩放](explanation/multichannel-rescaling.md) |
| 看数据层面的结论与证据 | [解释：测试报告 v2](explanation/test-report-nd2.md) |
| 看三轮实测做了什么、偏离了什么 | [解释：部署历史](explanation/deployment-history.md) |
| 找回 v1 时代的文档与脚本 | [归档：v1](archive/v1/index.md) |

## 文档四象限

| 象限 | 回答什么 | 目录 |
| --- | --- | --- |
| Tutorials 教程 | 教我入门，带我走一遍 | `tutorials/` |
| How-to 操作指南 | 怎么解决某个具体任务 | `how-to/` |
| Reference 参考 | 参数、字段、版本这类查表信息 | `reference/` |
| Explanation 解释 | 为什么这样设计、结论从哪来 | `explanation/` |

## 仓库级文档

都在 `deploy/` 目录下：[README](../README.md)（概览与快速开始）、`CHANGELOG.md`（变更记录）、`WORKFLOW.md`（工作流）、`CONTRIBUTING.md`（贡献约定）。
