@echo off
setlocal
cd /d "%~dp0"
echo RTBD 2404.6 ^| ONE CLICK: pilot, controls, preflight, full study, verification, provenance, process mining
echo Results: %%USERPROFILE%%\RTBD_Study_2404_3   (override with RTBD3_DATA)
echo This runs unattended for many hours. Accepted runs are skipped on restart. Rejected runs are kept, not fatal.
echo Close other Plant Simulation windows. Keep this PC awake (power settings) until it finishes.
call run.cmd wizard all
set "rc=%errorlevel%"
if "%rc%"=="0" echo ALL DONE. Open pm_results\SUMMARY.md and reports\ in the results folder.
if "%rc%"=="3" echo Finished with some rejected runs. Their raw data is in rejected\. Send the error.txt files.
if not "%rc%"=="0" if not "%rc%"=="3" echo Stopped with exit code %rc%. Keep the .log and any Siemens message.
pause
exit /b %rc%
