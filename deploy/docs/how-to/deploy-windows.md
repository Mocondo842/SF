# SF 在 Windows 上部署（实测）

适用：Windows 10 / Windows 11 (x64) + PowerShell + Python 3.11。不要求系统级 Java（Fiji 自带 JDK），也不要求目标机连得上 github.com。

占位符：`<IMG>` 为项目根（实测 `C:\Users\<LAB_USER>\APP\ImageSF`），`<SF>` 为 SF 检出目录（实测 `<IMG>\SF`），`<FIJI>` 为 Fiji 安装目录。

## 0. 目录布局

```text
<IMG>\
  SF\                     hoogenboom-group/SF 的检出（本 fork）
    .venv\                Python venv（<SF> 搬家后必须重建）
    deploy\               本仓库的部署包（scripts\ / docs\ / requirements）
  scripts\                从 deploy\scripts 拷上来的驱动脚本
  data\in\                源 .nd2 与导出的平面
    planes_zc\            Nd2Dump v2 写出的 z###_c###.raw
  data\out\v2\            重缩放后的体数据与图表
  logs\                   每条命令的输出都落这里
```

驱动脚本按自身位置推断路径：放在 `<IMG>\scripts\` 时把 `<IMG>` 当项目根、`<IMG>\SF` 当检出；留在 `<SF>\deploy\scripts\` 时按仓库内布局工作。两种放法选一种，不要混用。

## 1. 工具链（winget 优先，失败改官方安装包）

首选：

```powershell
winget --version
winget install --id Git.Git --exact --source winget --accept-package-agreements --accept-source-agreements
winget install --id Python.Python.3.11 --exact --source winget --accept-package-agreements --accept-source-agreements
```

若报 `0x8a15000f 缺少源所需的数据`（源索引损坏；`source update`、`source reset --force`、注册 `Microsoft.Winget.Source` AppxManifest 均无效），改用官方安装包（实测有效）：

```powershell
$tmp = "$env:TEMP\sf_setup"; New-Item -ItemType Directory -Force -Path $tmp | Out-Null

# Git for Windows：取最新 64 位安装包
$rel = Invoke-RestMethod 'https://api.github.com/repos/git-for-windows/git/releases/latest' -Headers @{'User-Agent'='PowerShell'}
$asset = $rel.assets | Where-Object { $_.name -match '^Git-.*-64-bit\.exe$' } | Select-Object -First 1
Invoke-WebRequest $asset.browser_download_url -OutFile "$tmp\git.exe" -UseBasicParsing
Start-Process "$tmp\git.exe" '/VERYSILENT /NORESTART /NOCANCEL /SP-' -Wait

# Python 3.11：含 py 启动器，机器级安装
Invoke-WebRequest 'https://www.python.org/ftp/python/3.11.9/python-3.11.9-amd64.exe' -OutFile "$tmp\python.exe" -UseBasicParsing
Start-Process "$tmp\python.exe" '/quiet InstallAllUsers=1 PrependPath=1 Include_launcher=1 Include_test=0' -Wait
Remove-Item -Recurse -Force $tmp
```

验证（重开终端或刷新 PATH）：

```powershell
git --version                                          # 期望 git version 2.x
& 'C:\Program Files\Python311\python.exe' --version    # 期望 Python 3.11.9
py -3.11 --version
```

## 2. 取得代码（目标机连不上 github.com 时）

实测目标机 `github.com:443` 不通（`Failed to connect to github.com:443`），而 `codeload.github.com:443` 与 `pypi.org:443` 正常，因此 `git clone` 会失败，改用 codeload 归档：

```powershell
New-Item -ItemType Directory -Force -Path '<IMG>\_pkg' | Out-Null
Invoke-WebRequest 'https://codeload.github.com/hoogenboom-group/SF/zip/refs/heads/master' -OutFile '<IMG>\_pkg\SF.zip' -UseBasicParsing
Invoke-WebRequest 'https://codeload.github.com/hoogenboom-group/PSF-Extractor/zip/refs/heads/master' -OutFile '<IMG>\_pkg\PSF-Extractor.zip' -UseBasicParsing

Expand-Archive '<IMG>\_pkg\SF.zip' -DestinationPath '<IMG>\_pkg' -Force
Move-Item '<IMG>\_pkg\SF-master' '<IMG>\SF' -Force

Expand-Archive '<IMG>\_pkg\PSF-Extractor.zip' -DestinationPath '<IMG>\_pkg' -Force
Move-Item '<IMG>\_pkg\PSF-Extractor-master' '<IMG>\PSF-Extractor' -Force
```

GitHub 可达时直接 `git clone` 即可；要用本 fork 的三处上游修复，改 clone `Mocondo842/SF`。

## 3. Python 环境与依赖

在仓库内跑安装脚本。它按自身位置推路径：`deploy\scripts` 的上一级是 `deploy`、再上一级是仓库根，venv 建在 `<SF>\.venv`，所以**必须在 `<SF>\deploy\scripts\` 下执行**，拷到别处再跑会算错父目录。

```powershell
powershell -ExecutionPolicy Bypass -File deploy\scripts\run_pip_install.ps1
```

脚本幂等，可重跑。等价的手工步骤：

```powershell
& 'C:\Program Files\Python311\python.exe' -m venv '<SF>\.venv'
$py = '<SF>\.venv\Scripts\python.exe'
& $py -m pip install --upgrade pip "setuptools>=68,<81" wheel
& $py -m pip install -r '<SF>\deploy\requirements-sf-win.txt'

Push-Location '<IMG>\PSF-Extractor'
& $py -m pip install .
Pop-Location
```

PSF-Extractor 必须在源码目录内 `pip install .`：它的 `setup.py` 以相对路径读取 `README.md`。

已验证版本：numpy 1.26.4、scipy 1.17.1、pandas 3.0.6、tifffile 2026.3.3、scikit-image 0.26.0、dash 2.18.2、plotly 5.24.1。

三条反复踩的坑（理由见 [依赖说明](../reference/requirements.md)）：

* `numpy<2` 强制——固定的 scipy/skimage/PSF-Extractor 组合在 numpy 2 上崩。
* `setuptools<81` 强制——PSF-Extractor 仍在 `import pkg_resources`。
* venv **不能搬移**：`voila.exe` / `jupyter-lab.exe` 把绝对前缀写死在 exe 内，`<SF>` 一搬家就得重建。

## 4. psf_extra 垫片（关键）

SF 的 `utils.py` 与对比笔记本导入的是 `psf_extra`，而 PSF-Extractor 的包名是 `psf_extractor`，且其 `__init__.py` 设了 `__all__ = ['parallel']`——所以 `from psf_extractor import *` 只拿到 `parallel`（实测报 `AttributeError: module 'psf_extra' has no attribute 'get_Daans_special_cmap'`）。必须合并各子模块命名空间：

```powershell
Set-Content -Path '<SF>\.venv\Lib\site-packages\psf_extra.py' -Encoding UTF8 -Value @'
"""Compatibility shim: hoogenboom-group/SF imports psf_extra, provided by PSF-Extractor."""
import psf_extractor as _base
from psf_extractor import extractor as _extractor, gauss as _gauss, plotting as _plotting, util as _util, parallel as _parallel

for _mod in (_extractor, _gauss, _plotting, _util, _parallel):
    _names = getattr(_mod, "__all__", [n for n in vars(_mod) if not n.startswith("_")])
    for _name in _names:
        if hasattr(_mod, _name):
            globals()[_name] = getattr(_mod, _name)

__version__ = _base.__version__
'@
```

验证：`get_Daans_special_cmap()` 返回 `ListedColormap`、`load_stack` 可调用、`utils` 导出 18 项。

## 5. 启动服务与验收

```powershell
deploy\scripts\run_dash.cmd 8050
deploy\scripts\run_voila.cmd 8866
```

健康部署的验收是四个 URL 全 200：

```text
http://127.0.0.1:8050/                  200
http://127.0.0.1:8050/_dash-layout      200
http://127.0.0.1:8050/_dash-dependencies 200
http://127.0.0.1:8866/                  200
```

远程脱会话启动用 `Invoke-CimMethod Win32_Process Create` 加 `.cmd` 包装：`Start-Process` 会随 WinRM 会话结束而死，为非交互用户建的 `schtasks` 任务不会执行（Last Result `267011`）。日常启停、日志与常驻见 [服务运维](operate-services.md)。

前台调试：

```powershell
& '<SF>\.venv\Scripts\python.exe' deploy\scripts\run_dash_local.py --sf-dir '<SF>' --host 127.0.0.1 --port 8050
& '<SF>\.venv\Scripts\voila.exe' '<SF>\notebook.ipynb' --no-browser --Voila.ip=127.0.0.1 --port=8866
```

`run_dash_local.py` 把 `dash/app.py` 里硬编码的 PythonAnywhere 路径替换成本地 `dash\` 后启动，不改上游文件。

## 6. 显微数据处理

平面导出 → 多通道重缩放 → 倾角测量 → 出图是一条任务流水线，见 [从 ND2 到成图](nd2-to-charts.md)。

## 7. 排障（环境与服务）

| 症状 | 原因 | 处置 |
| --- | --- | --- |
| `javac: file not found` | 系统无 Java | 用 `<FIJI>\java\win64\...\bin\javac.exe` |
| 转换报 `HeadlessException` | Fiji 宏路径要 AWT | 改用 `Nd2Dump`（Bio-Formats API） |
| `pkg_resources` 弃用崩溃 | setuptools >= 81 | 固定 `setuptools<81` |
| `Nd2Dump` v2 联调期启动即失败（共两次） | 元数据存储在 `setId` 之前被查询；直接对 `ImageReader` 返回值做 `IMetadata` 强转并不可靠 | 先 `setId` 再读元数据存储，改用读取器保证可用的元数据接口 |
| `winget install` 报 `0x8a15000f` | 源索引损坏 | 走第 1 节的官方安装包路径 |
| 8050 / 8866 不通 | 进程未起或应用报错 | 看 `logs\dash.log`、`logs\voila.log`；`/_dash-layout` 也失败说明是应用错误 |
| `voila.exe` / `jupyter-lab.exe` 报路径不存在 | venv 被搬移过 | 在新路径重建 venv |

## 相关文档

* 启停、日志与常驻：[服务运维](operate-services.md)
* 数据处理流水线：[从 ND2 到成图](nd2-to-charts.md)
* 三轮实测记录：[部署历史](../explanation/deployment-history.md)
* v1 原文：[归档](../archive/v1/index.md)
