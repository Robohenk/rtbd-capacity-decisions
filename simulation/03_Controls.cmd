@echo off
setlocal
cd /d "%~dp0"
echo RTBD Plant Simulation ^| controls
call run.cmd wizard controls
set "rc=%errorlevel%"
if not "%rc%"=="0" echo Stopped with exit code %rc%. Review the messages above before retrying.
pause
exit /b %rc%
