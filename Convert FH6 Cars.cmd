@echo off
rem The FH6 car converter's page (tools\converter_page.py): opens in your browser. Close this window to stop it.
cd /d "%~dp0"
python tools\converter_page.py
if errorlevel 1 pause
