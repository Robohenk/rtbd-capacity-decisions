@echo off
setlocal
cd /d "%~dp0"
set "PY=%~dp0.venv\Scripts\python.exe"
if exist "%PY%" goto deps
py -3 -c "import sys; sys.exit(sys.version_info[:2] < (3,10))" >nul 2>nul
if errorlevel 1 goto fallback
py -3 -m venv ".venv"
if errorlevel 1 goto failed
goto deps
:fallback
python -c "import sys; sys.exit(sys.version_info[:2] < (3,10))" >nul 2>nul
if errorlevel 1 goto missing
python -m venv ".venv"
if errorlevel 1 goto failed
:deps
"%PY%" -c "import win32com.client" >nul 2>nul
if not errorlevel 1 goto launch
"%PY%" -m pip install -r requirements.txt
if errorlevel 1 goto failed
:launch
if /I "%~1"=="wizard" goto wizard
"%PY%" -u runner.py %*
exit /b %errorlevel%
:wizard
"%PY%" -u wizard.py "%~2"
exit /b %errorlevel%
:missing
echo Please install Python 3.10 or later with venv and pip for this user, then retry.
exit /b 1
:failed
echo Setup failed. Check folder permissions, the Python installation and pip network access.
exit /b 1
