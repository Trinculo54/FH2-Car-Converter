@echo off
rem The FH6 car converter's page (tools\converter_page.py): opens in your browser. Close this window to stop it.
cd /d "%~dp0"
python --version >nul 2>nul
if errorlevel 1 (
  echo Python was not found. Install Python 3.11 or newer from https://www.python.org/downloads/
  echo and tick "Add python.exe to PATH" in its installer, then run this again. See docs\own-copy.md.
  pause
  exit /b 1
)
python -c "import sys; sys.exit(sys.version_info < (3, 11))"
if errorlevel 1 (
  echo The converter needs Python 3.11 or newer; this one is older:
  python --version
  pause
  exit /b 1
)
python -c "import numpy, PIL, scipy" >nul 2>nul
if errorlevel 1 (
  echo The converter needs the Python libraries numpy, Pillow and scipy, and some are missing.
  choice /m "Install them now with pip"
  if errorlevel 2 exit /b 1
  python -m pip install -r requirements.txt
  if errorlevel 1 (
    echo pip could not install them. Try "python -m pip install -r requirements.txt" yourself.
    pause
    exit /b 1
  )
)
python tools\converter_page.py
if errorlevel 1 pause
