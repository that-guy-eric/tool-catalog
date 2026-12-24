@echo off
cd /d %~dp0
where py >nul 2>nul
if %errorlevel%==0 (
  py tool_catalog.py
) else (
  python tool_catalog.py
)
pause
