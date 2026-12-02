# SF 部署执行报告 —— <LAB_HOST> (<LAB_PC>, Windows 11 Pro 10.0.26300)

- 第一轮（部署）：2026-12-01 17:03–17:41，部署目录 `C:\Users\<LAB_USER>\APP`（扁平）
- 第二轮（目录整理 + nd2 实测）：2026-12-01 18:10–18:40，项目统一迁入 `C:\Users\<LAB_USER>\APP\ImageSF`
- 连接方式：WinRM HTTPS 5986 + NTLM（经 remote-connect/scripts/winrm_exec.py --env-file .env.win39 --prefix WIN39）
- 详细测试数据见 `docs\TEST_REPORT_nd2.md`

## 一、步骤结果

| 步骤 | 结果 | 证据 |
| --- | --- | --- |
| R1-1 文件传输 | 通过 | 3 个文件 SHA256 与控制端一致（requirements-sf-win.txt / run_dash_local.py / WINDOWS_DEPLOYMENT_GUIDE.md） |
| R1-2 环境准备 | 通过（winget 不可用，改官方安装包） | git version 2.56.1.windows.2；Python 3.11.9；pip 24.0；py 启动器存在 |
| R1-3 环境隔离与依赖 | 通过 | venv prefix 正确；pip/deps/psf 三步 exit=0；PSF-Extractor-0.2 已安装 |
| R1-3.1 psf_extra 垫片 | 通过（首版有缺陷，已修正） | `get_Daans_special_cmap -> ListedColormap`、`load_stack` 可用；utils exports=18 |
| R1-4 服务启动与验证 | 通过 | 8050 / 8866 / _dash-layout / _dash-dependencies 均 HTTP 200 |
| R2-1 目录整理 | 通过 | `APP\ImageSF\{SF,PSF-Extractor,_pkg,scripts,docs,logs,data\in,data\out\}` 建立；`robocopy` rc=1（有拷贝）且 `.venv` 按设计排除 |
| R2-2 venv 在新路径重建 | 通过 | `sys.prefix=C:\Users\<LAB_USER>\APP\ImageSF\SF\.venv`；deps/psf 安装 rc=0；`voila.exe` 存在 |
| R2-3 垫片重写 | 通过 | `cmap=ListedColormap load_stack=load_stack`；`utils exports=18` |
| R2-4 启动脚本改路径 | 通过 | `scripts\run_dash.cmd` / `run_voila.cmd` 全部指向 `%IMG%`（ImageSF） |
| R2-5 旧服务停用 + 新路径启动 | 通过 | 旧路径 6 个 python 进程已 Stop-Process；新 8050/8866 均 200，`/_dash-layout`、`/_dash-dependencies` 均 200 |
| R2-6 nd2 -> TIFF 转换 | 通过 | Bio-Formats 8.5.0 读通 248 平面（2048×2048 uint16），写出 `data\out\converted_full.tif`（1984.1 MiB） |
| R2-7 深度相关重缩放 | 通过（含一次缺陷修正） | 场景 A（元数据）identity 248→248、NaN=0；场景 B（回退参数）248→216、sf 0.7249–0.8724、NaN=0 |
| R2-8 图表与文档 | 通过 | 4 张图 + `TEST_REPORT_nd2.md` + 本报告 + 指南全部落到 `docs\` 与 `data\out\charts\` |
| R2-9 旧路径清理 | 通过（用户确认后执行） | `APP` 根从 16 项收敛为 `Fiji` + `ImageSF`；清理后 8050/8866 仍 HTTP 200 |

## 二、与原计划的差异（均为实测迫因）

1. **winget 安装失败**：`winget install` 报 `0x8a15000f：缺少源所需的数据`。
   `source update`、`source reset --force`、注册 `Microsoft.Winget.Source` AppxManifest 均无效；
   改用 git-for-windows + python.org 3.11.9 官方安装包（静默参数）完成。
2. **`git clone` 不可用**：目标主机 `github.com:443` 不通；`codeload.github.com:443` 与 `pypi.org:443` 正常，
   改为 codeload 归档下载后本地解压落盘。
3. **PSF-Extractor 安装方式**：改为先下载归档再从本地目录 `pip install .`（其 setup.py 以相对路径读取 README.md）。
4. **psf_extra 垫片首版缺陷**：`from psf_extractor import *` 只拿到 `parallel`（`__all__ = ['parallel']`），
   已改为合并各子模块命名空间。
5. **后台进程存活**：WinRM 会话内 `Start-Process` 的进程随会话结束被终止；`schtasks` 以非交互用户创建的任务不执行
   （Last Result 267011）。改用 `Invoke-CimMethod Win32_Process Create` + `.cmd` 包装脱离会话启动。
6. **venv 不能搬移**：`voila.exe` / `jupyter-lab.exe` 把 venv 绝对路径写死在 exe 内，故在 `ImageSF` 下**重建**而非移动
   （`robocopy` 用 `/XD .venv` 排除旧环境）。
7. **Fiji 无 GUI 转换不可用**：`fiji-windows-x64.exe --headless --console -macro` 立即 exit 0 且无产物；
   `java ... ij.ImageJ -batch` 执行 `run("Bio-Formats Importer")` 必抛 `java.awt.HeadlessException`（`IJ.init` -> `Menus.addMenuBar`）。
   最终用 Fiji 自带 JDK21 + Bio-Formats Java API（`scripts\Nd2Dump.java`）直接导出 248 个平面，再组装 BigTIFF。
8. **上游 `rescale_stack` 在 s(z)≡1 时 0 除**：本数据 n1 = n2 = 1.0，理论上缩放因子恒为 1，
   直接调用会产出整栈 NaN（实测 1,031,798,784 个）。驱动脚本加 identity 分支规避，未修改上游文件。

## 三、组件与版本

- Python 3.11.9（`C:\Program Files\Python311`）
- venv：`C:\Users\<LAB_USER>\APP\ImageSF\SF\.venv`
- numpy 1.26.4 / scipy 1.17.1 / pandas 3.0.6 / dash 2.18.2 / plotly 5.24.1 / tifffile / matplotlib
- PSF-Extractor 0.2（`ImageSF\PSF-Extractor`）+ `psf_extra` 垫片
- SF 源码（codeload master 归档）`ImageSF\SF`
- Fiji（外部工具，未纳入项目）：`C:\Users\<LAB_USER>\APP\Fiji`，Bio-Formats 8.5.0，捆绑 JDK 21.0.7

## 四、运维命令

```powershell
# 查看服务端口
Get-NetTCPConnection -State Listen | Where-Object LocalPort -in 8050,8866

# 停止服务
Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object { $_.CommandLine -like '*ImageSF*' -and ($_.CommandLine -like '*run_dash_local*' -or $_.CommandLine -like '*voila*') } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }

# 重启
Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{ CommandLine = 'cmd.exe /c "C:\Users\<LAB_USER>\APP\ImageSF\scripts\run_dash.cmd"' }
Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{ CommandLine = 'cmd.exe /c "C:\Users\<LAB_USER>\APP\ImageSF\scripts\run_voila.cmd"' }

# 日志
Get-Content 'C:\Users\<LAB_USER>\APP\ImageSF\logs\dash.log' -Tail 30
Get-Content 'C:\Users\<LAB_USER>\APP\ImageSF\logs\voila.log' -Tail 30
```

## 五、遗留风险

- `depth_dependent_rescaling.ipynb` 需要外部 `.tif` 数据，且 `location` 仍是作者本机路径 `D:\axial_scaling\...`；
   本次改用 `scripts\run_rescale.py` 跑通，笔记本仍未改造。
- `dash/app.py` 的 CSV 下载回调引用未声明参数 `critval`（上游缺陷），未修复、未触碰上游文件。
- 服务为进程级托管（无开机自启）；如需常驻，应改用可交互登录用户的计划任务或注册为服务。
- Dash 样式表仍指向 pythonanywhere（`serve_locally=True` 下打印 UserWarning），仅影响控件外观。
- 旧路径已清理：经用户确认后删除 `APP\SF`、`APP\PSF-Extractor`、`APP\_pkg` 与 11 个旧脚本/文档/日志，
  `C:\Users\<LAB_USER>\APP` 现仅剩 `Fiji`（外部工具）与 `ImageSF`（本项目）；C 盘可用空间由 6981.9 GB 增至 6969.8 GB。
- nd2 的 `-10°` 载物台倾角未做校正；场景 A 因 n1 = n2 = 1.0 属于数学上的恒等变换（正确结果，非失败）。
