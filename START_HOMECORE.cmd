@echo off
setlocal
cd /d "%~dp0"
title HOMECORE COMMUNITY 1.0 - LOCAL INFRASTRUCTURE
if /I "%~d0"=="C:" (
  echo WARNING: system disk C: is not recommended for HomeCore data.
  echo Extract the archive onto a drive with enough free space.
  choice /C YN /M "Continue on C:"
  if errorlevel 2 exit /b 1
)
where py >nul 2>nul
if errorlevel 1 goto python
py -3 -c "import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)"
if errorlevel 1 goto python
py -3 "%~dp0server.py" --data "%~dp0data-community"
goto done
:python
where python >nul 2>nul
if errorlevel 1 (
  echo Python 3.10+ is required.
  pause
  exit /b 1
)
python -c "import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)"
if errorlevel 1 (
  echo Python 3.10+ is required.
  pause
  exit /b 1
)
python "%~dp0server.py" --data "%~dp0data-community"
:done
pause
