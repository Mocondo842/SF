@echo off
rem Start the SF Dash app. SF_ROOT must point at an SF checkout; FIJI is only
rem needed by the ND2 tools, never by Dash.
setlocal
if "%SF_ROOT%"=="" set SF_ROOT=%~dp0..\..
set PY=%SF_ROOT%\.venv\Scripts\python.exe
if not exist "%PY%" set PY=python
"%PY%" "%~dp0run_dash_local.py" --sf-dir "%SF_ROOT%" --host 127.0.0.1 --port %1
