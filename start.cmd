@echo off
cd /d "%~dp0"
set "PY=python"
for /d %%D in ("%ProgramFiles%\WindowsApps\OpenAI.CodexPrimaryRuntime.*") do if exist "%%D\dependencies\python\python.exe" set "PY=%%D\dependencies\python\python.exe"
if not exist ".deps\yt_dlp\__init__.py" "%PY%" -m pip install --target .deps "yt-dlp[default]"
"%PY%" app.py
pause