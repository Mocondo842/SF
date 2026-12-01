@echo off
rem Start the Voila view of notebook.ipynb.
setlocal
if "%SF_ROOT%"=="" set SF_ROOT=%~dp0..\..
set VOILA=%SF_ROOT%\.venv\Scripts\voila.exe
"%VOILA%" "%SF_ROOT%\notebook.ipynb" --no-browser --Voila.ip=127.0.0.1 --port=%1
