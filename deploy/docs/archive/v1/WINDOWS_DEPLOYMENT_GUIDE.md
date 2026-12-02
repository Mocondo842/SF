# hoogenboom-group/SF Windows 本地部署指南（实测版）

适用环境：Windows 10 / Windows 11 (x64) + PowerShell + Python 3.11 + 项目级 `venv`。
本指南每一步均已在 `<LAB_HOST>`（`<LAB_PC>`，Windows 11 Pro 10.0.26300）实测通过，安装根目录为 `C:\Users\<LAB_USER>\APP\ImageSF`。

> **为什么用 `venv` 而不是 `pipx`？**
> `hoogenboom-group/SF` 根目录没有 `pyproject.toml` 或 `setup.py`，不是标准可安装 Python 包，
> 因此 `pipx install git+https://github.com/hoogenboom-group/SF` 必然失败；项目级 `venv` 可在隔离环境中
> 直接运行全部笔记本、`utils.py` 与 `dash/app.py`。

---

## 零、目录结构（实测落盘布局）

```text
C:\Users\<LAB_USER>\APP\
  Fiji\                        外部工具，不属于本项目，保持原位
  ImageSF\                     本项目唯一根目录
    SF\                        上游源码（codeload master 归档）
      .venv\                   Python 3.11 虚拟环境（必须在 ImageSF 下重建，不能搬移）
    PSF-Extractor\             上游源码，`pip install .` 安装
    _pkg\                      下载归档（SF.zip / PSF-Extractor.zip）
    scripts\                   启动与测试脚本
      run_dash_local.py         Dash 启动器（替换上游硬编码站点路径）
      run_dash.cmd / run_voila.cmd
      run_pip_install.ps1      依赖安装（后台任务用）
      Nd2Dump.java              Bio-Formats 平面导出（Java API，无需 GUI）
      bf_convert.ijm            早期尝试的 ImageJ 宏（headless 不可用，仅留档）
      run_rescale.py            平面 -> BigTIFF -> 深度相关重缩放 + 出图
    docs\                      本指南、部署报告、nd2 测试报告、依赖清单
    logs\                      dash.log / voila.log / pip_install.log / bf_convert.log / nd2dump.log / rescale.log
    data\in\                    原始 nd2 与转换出的 planes\*.raw
    data\out\                   转换与重缩放产物、charts\*.png
```

> **venv 不能搬移**：`pip` 生成的 `voila.exe`、`jupyter-lab.exe` 把 venv 绝对路径写死在 exe 里，
> 目录一变控制台脚本全部失效。搬迁项目时必须在新路径**重建** venv（流程见第三节）。

---

## 一、环境准备（Python 3.11 与基础工具）

**首选方式（winget）**：

```powershell
winget --version
winget install --id Git.Git --exact --source winget --accept-package-agreements --accept-source-agreements
winget install --id Python.Python.3.11 --exact --source winget --accept-package-agreements --accept-source-agreements
```

**若 winget 报 `0x8a15000f 缺少源所需的数据`（源索引损坏，`source update` / 注册 AppxManifest 均无效）**，改用官方安装包（实测有效）：

```powershell
$tmp = "$env:TEMP\sf_setup"; New-Item -ItemType Directory -Force -Path $tmp | Out-Null

# Git for Windows
$rel = Invoke-RestMethod 'https://api.github.com/repos/git-for-windows/git/releases/latest' -Headers @{'User-Agent'='PowerShell'}
$asset = $rel.assets | Where-Object { $_.name -match '^Git-.*-64-bit\.exe$' } | Select-Object -First 1
Invoke-WebRequest $asset.browser_download_url -OutFile "$tmp\git.exe" -UseBasicParsing
Start-Process "$tmp\git.exe" '/VERYSILENT /NORESTART /NOCANCEL /SP-' -Wait

# Python 3.11（含 py 启动器，机器级安装）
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

---

## 二、项目获取

> **网络限制（实测）**：目标主机 `github.com:443` 不通（`Failed to connect to github.com:443`），
> 但 `codeload.github.com:443` 与 `pypi.org:443` 正常。故 `git clone` 会失败，改用 codeload 归档下载：

```powershell
New-Item -ItemType Directory -Force -Path 'C:\Users\<LAB_USER>\APP\ImageSF\_pkg' | Out-Null
Invoke-WebRequest 'https://codeload.github.com/hoogenboom-group/SF/zip/refs/heads/master' -OutFile 'C:\Users\<LAB_USER>\APP\ImageSF\_pkg\SF.zip' -UseBasicParsing
Invoke-WebRequest 'https://codeload.github.com/hoogenboom-group/PSF-Extractor/zip/refs/heads/master' -OutFile 'C:\Users\<LAB_USER>\APP\ImageSF\_pkg\PSF-Extractor.zip' -UseBasicParsing

Expand-Archive 'C:\Users\<LAB_USER>\APP\ImageSF\_pkg\SF.zip' -DestinationPath 'C:\Users\<LAB_USER>\APP\ImageSF\_pkg' -Force
Move-Item 'C:\Users\<LAB_USER>\APP\ImageSF\_pkg\SF-master' 'C:\Users\<LAB_USER>\APP\ImageSF\SF' -Force

Expand-Archive 'C:\Users\<LAB_USER>\APP\ImageSF\_pkg\PSF-Extractor.zip' -DestinationPath 'C:\Users\<LAB_USER>\APP\ImageSF\_pkg' -Force
Move-Item 'C:\Users\<LAB_USER>\APP\ImageSF\_pkg\PSF-Extractor-master' 'C:\Users\<LAB_USER>\APP\ImageSF\PSF-Extractor' -Force
```

> 若 GitHub 可达，也可直接 `git clone https://github.com/hoogenboom-group/SF.git C:\Users\<LAB_USER>\APP\ImageSF\SF`。

---

## 三、venv 隔离环境与依赖安装

```powershell
# 1. 创建 venv（换路径必须重建）
& 'C:\Program Files\Python311\python.exe' -m venv 'C:\Users\<LAB_USER>\APP\ImageSF\SF\.venv'

# 2. 升级打包工具（setuptools<81 才保留 pkg_resources，PSF-Extractor 依赖它）
$py = 'C:\Users\<LAB_USER>\APP\ImageSF\SF\.venv\Scripts\python.exe'
& $py -m pip install --upgrade pip "setuptools>=68,<81" wheel

# 3. 安装全量依赖（清单见 docs\requirements-sf-win.txt）
& $py -m pip install -r 'C:\Users\<LAB_USER>\APP\ImageSF\docs\requirements-sf-win.txt'

# 4. 从本地源码安装 PSF-Extractor（其 setup.py 以相对路径读取 README.md，必须在源码目录内执行）
Push-Location 'C:\Users\<LAB_USER>\APP\ImageSF\PSF-Extractor'
& $py -m pip install .
Pop-Location
```

### 3.1 psf_extra 兼容垫片（关键）

SF 的 `utils.py` 与对比笔记本导入的是 `psf_extra`，而 PSF-Extractor 的包名是 `psf_extractor`；
且 `psf_extractor/__init__.py` 设置了 `__all__ = ['parallel']`，因此 `from psf_extractor import *`
**只会拿到 `parallel`**（实测报 `AttributeError: module 'psf_extra' has no attribute 'get_Daans_special_cmap'`）。
必须合并各子模块命名空间：

```powershell
Set-Content -Path 'C:\Users\<LAB_USER>\APP\ImageSF\SF\.venv\Lib\site-packages\psf_extra.py' -Encoding UTF8 -Value @'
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

---

## 四、启动与验证

### 4.1 前台启动（调试用）

```powershell
& 'C:\Users\<LAB_USER>\APP\ImageSF\SF\.venv\Scripts\python.exe' 'C:\Users\<LAB_USER>\APP\ImageSF\scripts\run_dash_local.py' --sf-dir 'C:\Users\<LAB_USER>\APP\ImageSF\SF' --host 127.0.0.1 --port 8050
& 'C:\Users\<LAB_USER>\APP\ImageSF\SF\.venv\Scripts\voila.exe' 'C:\Users\<LAB_USER>\APP\ImageSF\SF\notebook.ipynb' --no-browser --Voila.ip=127.0.0.1 --port=8866
```

`run_dash_local.py` 把 `dash/app.py` 中硬编码的 `/home/axialscaling/mysite/` 替换为本地 `dash/` 目录后启动，不修改上游文件。

### 4.2 远程脱会话启动（推荐）

WinRM 会话里用 `Start-Process` 启动的进程会随会话结束被终止（Job Object 回收）；需用 WMI 创建真正脱离的进程：

```powershell
Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{ CommandLine = 'cmd.exe /c "C:\Users\<LAB_USER>\APP\ImageSF\scripts\run_dash.cmd"' }
Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{ CommandLine = 'cmd.exe /c "C:\Users\<LAB_USER>\APP\ImageSF\scripts\run_voila.cmd"' }
```

`scripts\run_dash.cmd`：

```bat
@echo off
set IMG=C:\Users\<LAB_USER>\APP\ImageSF
cd /d %IMG%\SF
"%IMG%\SF\.venv\Scripts\python.exe" "%IMG%\scripts\run_dash_local.py" --sf-dir "%IMG%\SF" --host 127.0.0.1 --port 8050 >> "%IMG%\logs\dash.log" 2>&1
```

`scripts\run_voila.cmd`：

```bat
@echo off
set IMG=C:\Users\<LAB_USER>\APP\ImageSF
cd /d %IMG%\SF
"%IMG%\SF\.venv\Scripts\voila.exe" "%IMG%\SF\notebook.ipynb" --no-browser --Voila.ip=127.0.0.1 --port=8866 >> "%IMG%\logs\voila.log" 2>&1
```

### 4.3 验证清单（实测通过）

```powershell
$py = 'C:\Users\<LAB_USER>\APP\ImageSF\SF\.venv\Scripts\python.exe'

& $py -c "import sys; print(sys.prefix)"            # C:\Users\<LAB_USER>\APP\ImageSF\SF\.venv

& $py -W ignore -c "import numpy, scipy, pandas, matplotlib, skimage, tifffile, tqdm, dash, plotly, voila, jupyterlab, psf_extractor, psf_extra as psfe; print(type(psfe.get_Daans_special_cmap()).__name__, psfe.load_stack.__name__)"
                                                      # ListedColormap load_stack

& $py -W ignore -c "import sys; sys.path.insert(0,'C:\Users\<LAB_USER>\APP\ImageSF\SF\rescaling_of_microscopy_data'); import utils; print(len(utils.__all__))"
                                                      # 18

(Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8050/).StatusCode                  # 200
(Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8050/_dash-layout).StatusCode       # 200
(Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8050/_dash-dependencies).StatusCode # 200（8 个回调）
(Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8866/).StatusCode                  # 200
```

---

## 五、显微数据处理：nd2 -> TIFF -> 深度相关重缩放（实测）

本机 Fiji 在 `C:\Users\<LAB_USER>\APP\Fiji`（Bio-Formats 8.5.0），用于把 Nikon `.nd2` 转成 SF 管线可用的 TIFF。

### 5.1 Fiji 无 GUI 转换的正确姿势

| 尝试 | 结果 | 结论 |
| --- | --- | --- |
| `fiji-windows-x64.exe --headless --console -macro x.ijm` | 立即 exit 0，无输出、无产物 | Jaunch 启动器在 WinRM 会话内静默失效，不可用 |
| `java ... ij.ImageJ -batch x.ijm` 内执行 `run("Bio-Formats Importer", ...)` | `java.awt.HeadlessException`（`IJ.init` -> `Menus.addMenuBar`） | ImageJ1 宏里跑插件必然初始化 AWT 菜单，headless 下必崩 |
| `java -cp <Fiji jars> Nd2Dump`（直接调 Bio-Formats Java API） | 成功，248 平面导出 | **采用此方案**，完全不依赖 AWT |

`scripts\Nd2Dump.java` 用 Fiji 自带 JDK 编译（`javac -cp "Fiji\jars\*"`），运行：

```bat
"%FIJI%\java\win64\zulu21.42.19-ca-jdk21.0.7-win_x64\bin\java.exe" -Xmx24g -cp "%IMG%\scripts;%FIJI%\jars\*" ^
  Nd2Dump "%IMG%\data\in\<file>.nd2" "%IMG%\data\in\planes" "%IMG%\logs\bf_metadata.txt"
```

### 5.2 重缩放与出图

```powershell
& 'C:\Users\<LAB_USER>\APP\ImageSF\SF\.venv\Scripts\python.exe' -W ignore 'C:\Users\<LAB_USER>\APP\ImageSF\scripts\run_rescale.py' `
  --planes-dir 'C:\Users\<LAB_USER>\APP\ImageSF\data\in\planes' `
  --meta 'C:\Users\<LAB_USER>\APP\ImageSF\logs\bf_metadata.txt' `
  --out-dir 'C:\Users\<LAB_USER>\APP\ImageSF\data\out' `
  --sf-dir 'C:\Users\<LAB_USER>\APP\ImageSF\SF'
```

该驱动会：读平面 -> 写 BigTIFF `converted_full.tif` -> 按元数据光学参数跑 `utils.rescale_stack`（场景 A）
-> 按回退光学参数再跑一次做对照（场景 B）-> 输出 TIFF/8bit/parameters.txt/JSON 与 3 张数据图表。
当 `n1 == n2`（`sf ≡ 1`）时走 identity 分支，避免上游 `rescale_stack` 的 0 除（见 `docs\TEST_REPORT_nd2.md`）。

---

## 六、已知限制与清理回滚

- **`depth_dependent_rescaling.ipynb` 数据路径**：硬编码 `D:\axial_scaling\data_dieletal\...`，运行显微图像重缩放时需把 `location` 改成本地 `.tif` 目录（或直接用 `scripts\run_rescale.py`）。
- **`dash/app.py` 上游瑕疵**：`func()` 回调引用未声明参数 `critval`，点击 “Download CSV data” 可能报错；不影响绘图与 Measurements 对比。
- **Dash 样式告警**：`app.css.append_css` 指向 pythonanywhere 的 `bWLwgP.css`，`serve_locally=True` 下打印 UserWarning，仅影响控件外观。
- **winget 源损坏**：本机 `winget install` 报 `0x8a15000f`，已改用官方安装包；修复可试 `winget source reset --force` 或重装 Desktop App Installer。
- **服务无常驻**：Dash/Voila 仅为进程级托管，重启主机不自动拉起；需要常驻请用可交互登录用户的计划任务或注册 Windows 服务。
- **回滚/清理**：停止 Dash/Voila 进程后删除 `C:\Users\<LAB_USER>\APP\ImageSF` 即可（`Fiji` 独立，不受影响）；全局 Python 不动。
