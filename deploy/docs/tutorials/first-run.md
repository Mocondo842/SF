# 第一次跑起来：从零到一个可用的 Dash 页面

本教程只走一条最短路径：装好环境、起两个服务、确认页面能打开。数据处理先不管——那是 [从 ND2 到成图](../how-to/nd2-to-charts.md) 的事。

## 你会得到什么

主机上两个本地服务：`http://127.0.0.1:8050`（Dash 绘图工具）与 `http://127.0.0.1:8866`（Voila 笔记本），四个健康端点全为 200。

## 前提

* Windows 10 / 11 x64，PowerShell。
* 下文用 `<IMG>` 表示项目根、`<SF>` 表示 SF 检出目录。
* ND2 转换才需要 Fiji，本教程不需要。

## 第 1 步：装工具链

```powershell
winget install --id Git.Git --exact --source winget --accept-package-agreements --accept-source-agreements
winget install --id Python.Python.3.11 --exact --source winget --accept-package-agreements --accept-source-agreements
```

若报 `0x8a15000f`，说明 winget 的源索引坏了，改用官方安装包（命令见 [Windows 部署](../how-to/deploy-windows.md) 第 1 节）。

验证：`git --version` 与 `py -3.11 --version` 都有输出。

## 第 2 步：拿到代码

目标机连不上 github.com 时用 codeload 归档（命令见 [Windows 部署](../how-to/deploy-windows.md) 第 2 节）；能连就直接 clone 本 fork：

```powershell
git clone https://github.com/Mocondo842/SF.git '<SF>'
```

## 第 3 步：建 venv 并装依赖

```powershell
cd '<SF>'
powershell -ExecutionPolicy Bypass -File deploy\scripts\run_pip_install.ps1
```

脚本会打印 `venv ready: <SF>\.venv`。这一步最容易失败的两处：`numpy` 必须小于 2、`setuptools` 必须小于 81（安装脚本里已经固定）。

## 第 4 步：装 psf_extra 垫片

SF 的 `utils.py` 导入 `psf_extra`，PSF-Extractor 的包却叫 `psf_extractor`。不装垫片，第 5 步服务能起来，但点进绘图会报 `AttributeError`。垫片脚本见 [Windows 部署](../how-to/deploy-windows.md) 第 4 节。

验证：

```powershell
& '<SF>\.venv\Scripts\python.exe' -W ignore -c "import psf_extra as p; print(type(p.get_Daans_special_cmap()).__name__, p.load_stack.__name__)"
```

期望输出 `ListedColormap load_stack`。

## 第 5 步：起服务

```powershell
cd '<SF>'
deploy\scripts\run_dash.cmd 8050
deploy\scripts\run_voila.cmd 8866
```

## 第 6 步：确认

```powershell
foreach ($u in @('http://127.0.0.1:8050/','http://127.0.0.1:8050/_dash-layout','http://127.0.0.1:8050/_dash-dependencies','http://127.0.0.1:8866/')) {
  '{0} {1}' -f (Invoke-WebRequest -UseBasicParsing $u).StatusCode, $u
}
```

四行都是 200 就完成了。若 `/_dash-layout` 或 `/_dash-dependencies` 不是 200，问题在应用本身而不是端口，看 `logs\dash.log`。

## 接下来

* 服务怎么停、怎么重启、怎么常驻：[服务运维](../how-to/operate-services.md)
* 把 `.nd2` 变成重缩放后的体数据与图：[从 ND2 到成图](../how-to/nd2-to-charts.md)
* 为什么这样组织、踩过哪些坑：[部署历史](../explanation/deployment-history.md)
