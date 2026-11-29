@echo off
python "%~dp0run.py" --open %*
if errorlevel 1 pause
