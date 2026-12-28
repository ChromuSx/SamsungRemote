@echo off
setlocal
cd /d "%~dp0"
".venv\Scripts\python.exe" -m PyInstaller --clean --noconfirm --onefile --windowed --noupx --name SamsungRemote --icon SamsungRemote.ico --add-data "SamsungRemote.ico:." --add-data "LICENSE:." remote.py
exit /b %errorlevel%
