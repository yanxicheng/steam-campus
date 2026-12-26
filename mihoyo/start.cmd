@echo off
setlocal
cd /d "%~dp0" || exit /b 1
python -B -X utf8 hyp_daily.py
if errorlevel 1 pause
