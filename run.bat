@echo off
cd /d "%~dp0"
where python >nul 2>&1
if %errorlevel%==0 (
    python nioh2_save_editor.py %*
) else (
    py -3 nioh2_save_editor.py %*
)
if errorlevel 1 pause
