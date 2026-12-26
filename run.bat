@echo off
rem Muse memory backup launcher for Windows.
rem Usage: run.bat export   |   run.bat import backup.zip   |   run.bat verify backup.zip
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (
    py -3 muse_backup.py %*
) else (
    where python >nul 2>nul
    if %errorlevel%==0 (
        python muse_backup.py %*
    ) else (
        echo Python 3 not found. Install it from https://www.python.org/downloads/
        echo or run: winget install Python.Python.3.12
        exit /b 1
    )
)
exit /b %errorlevel%
