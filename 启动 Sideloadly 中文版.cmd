@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"

set "PYW="
for /f "delims=" %%P in ('where pyw 2^>nul') do if not defined PYW set "PYW=%%P"
if not defined PYW if exist "%LOCALAPPDATA%\Programs\Python\Launcher\pyw.exe" set "PYW=%LOCALAPPDATA%\Programs\Python\Launcher\pyw.exe"
if not defined PYW for /f "delims=" %%P in ('where pythonw 2^>nul') do if not defined PYW set "PYW=%%P"
if not defined PYW (
  for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python*") do (
    if exist "%%~fD\pythonw.exe" if not defined PYW set "PYW=%%~fD\pythonw.exe"
  )
)
if not defined PYW (
  echo 未找到 Python 3。请先安装 Python 3，并在安装时勾选 "Add python.exe to PATH"。
  pause
  exit /b 1
)

for %%F in ("%PYW%") do set "PYEXE=%%~nxF"
if /i "%PYEXE%"=="pyw.exe" (
  start "" "%PYW%" -3 "%~dp0sideloadly_zh.py" %*
) else (
  start "" "%PYW%" "%~dp0sideloadly_zh.py" %*
)
exit /b 0