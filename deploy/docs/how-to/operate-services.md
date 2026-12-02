# 运维：Dash 与 Voila 的启停、状态与日志

适用场景：服务已在 Windows 目标机上部署完成，需要查看状态、停止、重启或排查。首次部署见 [Windows 部署](deploy-windows.md)。

以下命令在目标机的 PowerShell 中执行，`<IMG>` 为项目根目录。

## 端口与进程

```powershell
Get-NetTCPConnection -State Listen | Where-Object LocalPort -in 8050,8866
```

8050 是 Dash 图形界面，8866 是 Voila 笔记本服务。

## 停止

按命令行特征停止本项目启动的两个进程，不误伤同机其他 Python 进程：

```powershell
Get-CimInstance Win32_Process -Filter "Name='python.exe'" |
  Where-Object { $_.CommandLine -like '*ImageSF*' -and ($_.CommandLine -like '*run_dash_local*' -or $_.CommandLine -like '*voila*') } |
  ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
```

`voila.exe` 是 venv 的控制台脚本，进程名仍可能显示为 `python.exe`，因此按命令行匹配，不按进程名。

## 启动（推荐：脱会话）

在远程会话（WinRM / SSH）里用 `Start-Process` 启动的进程会随会话结束被回收。要真正脱离会话，用 WMI 创建进程：

```powershell
Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{ CommandLine = 'cmd.exe /c "<IMG>\scripts\run_dash.cmd"' }
Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{ CommandLine = 'cmd.exe /c "<IMG>\scripts\run_voila.cmd"' }
```

`schtasks` 为**非交互**用户创建的任务不会实际运行（Last Result `267011`），不要用它绕这一步。

## 日志

```powershell
Get-Content '<IMG>\logs\dash.log'  -Tail 30
Get-Content '<IMG>\logs\voila.log' -Tail 30
```

启动脚本把 stdout/stderr 都重定向到这两个文件；`logs\` 下还有 `pip_install.log`、`nd2dump.log` 与处理流水线的日志。

## 健康判据

```powershell
foreach ($u in @('http://127.0.0.1:8050/','http://127.0.0.1:8050/_dash-layout','http://127.0.0.1:8050/_dash-dependencies','http://127.0.0.1:8866/')) {
  '{0} {1}' -f (Invoke-WebRequest -UseBasicParsing $u).StatusCode, $u
}
```

四个端点全为 200 才算健康：`/_dash-layout` 与 `/_dash-dependencies` 失败通常意味着 Dash 应用本身报错，而不只是端口没起来。

## 常驻与重启

* 服务是**进程级托管**，主机重启不会自动拉起。需要常驻时装成可交互登录用户的计划任务，或注册为 Windows 服务。
* 停止与启动可以分开执行；重启即「停止」+「启动」两段命令依次跑。
* 卸载：停进程后删除 `<IMG>` 目录即可，Fiji 独立安装、不受影响；系统 Python 不动。

## 已知告警

* `serve_locally=True` 下 Dash 会打印指向 pythonanywhere 样式表的 `UserWarning`，只影响控件外观。
* 若点「Download CSV data」无响应，见 [部署历史](../explanation/deployment-history.md) 中对 `critval` 回调缺陷的记录（已在提交 `2765369` 修复）。
