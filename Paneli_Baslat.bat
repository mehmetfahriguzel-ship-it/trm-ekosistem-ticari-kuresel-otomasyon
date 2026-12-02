@echo off
chcp 65001 >nul
title Sosyal Imece - Streamlit Paneli
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1

set PY=%~dp0venv\Scripts\python.exe
if not exist "%PY%" set PY=python

echo Streamlit paneli baslatiliyor: http://localhost:8501
"%PY%" -m streamlit run run.py
pause
