@echo off
cd /d "%~dp0"
set "PY=python"
for /f "delims=" %%D in ('powershell.exe -NoProfile -Command "(Get-AppxPackage *CodexPrimaryRuntime*).InstallLocation"') do (
  if exist "%%D\dependencies\python\python.exe" (
    set "PY=%%D\dependencies\python\python.exe"
    set "PATH=%%D\dependencies\node\bin;%PATH%"
  )
)
if not exist ".deps\yt_dlp\__init__.py" "%PY%" -m pip install --target .deps "yt-dlp[default]"
"%PY%" app.py
if errorlevel 1 pause

