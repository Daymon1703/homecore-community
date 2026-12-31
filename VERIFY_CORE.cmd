@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 goto python
py -3 -m unittest discover -s tests -v
goto done
:python
python -m unittest discover -s tests -v
:done
pause
