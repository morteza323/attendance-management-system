@echo off
cd /d "%~dp0"

where py >nul 2>&1
if %ERRORLEVEL% equ 0 (
  py -3 launcher.py
  if %ERRORLEVEL% equ 0 goto :eof
)

where python >nul 2>&1
if %ERRORLEVEL% equ 0 (
  python launcher.py
  if %ERRORLEVEL% equ 0 goto :eof
)

where python3 >nul 2>&1
if %ERRORLEVEL% equ 0 (
  python3 launcher.py
  if %ERRORLEVEL% equ 0 goto :eof
)

echo Python was not found. Install Python 3 and try again.
pause
