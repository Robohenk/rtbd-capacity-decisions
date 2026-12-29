@echo off
setlocal
cd /d "%~dp0"
echo RTBD Plant Simulation ^| full study (overnight)
call run.cmd wizard study
set "rc=%errorlevel%"
if not "%rc%"=="0" echo Stopped with exit code %rc%. Review the messages above before retrying.
pause
exit /b %rc%
