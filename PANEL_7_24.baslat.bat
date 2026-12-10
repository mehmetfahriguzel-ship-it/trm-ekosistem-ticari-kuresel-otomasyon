@echo off
chcp 65001 >nul
cd /d "%~dp0"
rem 7/24 panel watchdog — oturum acilisinda gorev zamanlayici tarafindan cagrilir
start "" /min "C:\Users\Habitat\AppData\Local\Programs\Python\Python311\pythonw.exe" panel_watchdog.py
exit
