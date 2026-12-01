@echo off
rem Dump an ND2 into per-plane z###_c###.raw using Bio-Formats from a Fiji install.
rem Fiji ships its own JDK; no system-wide Java is needed.
rem Usage:  set FIJI=C:\\Fiji  &&  nd2dump.cmd [path\\to\\file.nd2]
setlocal enabledelayedexpansion
set IMG=%~dp0..

if "%FIJI%"=="" set FIJI=C:\Fiji
if "%FIJI_JDK%"=="" set FIJI_JDK=%FIJI%\java\win64
set JAVABIN=
for /d %%D in ("%FIJI_JDK%\zulu*") do set JAVABIN=%%~fD\bin

if not exist "%JAVABIN%\java.exe" (
  echo MISSING_JAVA "%JAVABIN%\java.exe" - set FIJI and FIJI_JDK
  exit /b 1
)

set ND2=%~1
if "%ND2%"=="" (
  for %%F in ("%IMG%\data\in\*.nd2") do set ND2=%%~fF
)
if "%ND2%"=="" ( echo NO_ND2_FOUND & exit /b 1 )
echo INPUT="%ND2%"

"%JAVABIN%\javac.exe" -cp "%FIJI%\jars\*" -d "%IMG%\scripts" "%IMG%\scripts\Nd2Dump.java" || exit /b 1
"%JAVABIN%\java.exe" -Xmx16g -cp "%IMG%\scripts;%FIJI%\jars\*" Nd2Dump "%ND2%" "%IMG%\data\in\planes_zc" "%IMG%\logs\nd2_channels.txt" 4 62 > "%IMG%\logs\nd2dump.log" 2>&1
set RC=%ERRORLEVEL%
echo EXITCODE=%RC% >> "%IMG%\logs\nd2dump.log"
exit /b %RC%
