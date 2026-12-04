@echo off
rem Genera dist\Probito.exe (un solo archivo, sin necesidad de instalar Python en los equipos del laboratorio).
rem Requiere Python 3.10+ en el equipo donde se construye.
cd /d "%~dp0"
python -m pip install --upgrade pyinstaller
python -m PyInstaller --noconfirm --onefile --windowed --name Probito app.py
echo.
echo Listo: dist\Probito.exe
pause
