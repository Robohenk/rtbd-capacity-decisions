@echo off
setlocal
cd /d "%~dp0"
echo RTBD Plant Simulation ^| preflight
call run.cmd wizard preflight
set "rc=%errorlevel%"
if not "%rc%"=="0" echo Stopped with exit code %rc%. Review the messages above before retrying.
pause
exit /b %rc%
