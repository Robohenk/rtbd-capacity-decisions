@echo off
setlocal
cd /d "%~dp0"
rem One-click reproduction. Default: regenerate all paper results from data\results.
rem Other levels:  REPRODUCE.cmd analysis   ^|   REPRODUCE.cmd simulate   ^|   REPRODUCE.cmd verify
set "PY=%~dp0.venv\Scripts\python.exe"
if exist "%PY%" goto deps
py -3 -m venv .venv 2>nul || python -m venv .venv
if errorlevel 1 (echo Please install Python 3.10 or later. & pause & exit /b 1)
:deps
"%PY%" -c "import pm4py, pandas, scipy" >nul 2>nul || "%PY%" -m pip install -r requirements.txt
if errorlevel 1 (echo Installing the Python packages failed. & pause & exit /b 1)
"%PY%" -u reproduce.py %*
set "rc=%errorlevel%"
pause
exit /b %rc%
