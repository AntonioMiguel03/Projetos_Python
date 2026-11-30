@echo off
setlocal
cd /d "%~dp0"

echo == Instalando dependencias ==
python -m pip install --upgrade pillow pyinstaller

echo.
echo == Gerando o executavel ==
python -m PyInstaller --noconfirm --clean --onefile --noconsole ^
  --name HinoNacionalBrasileiro ^
  --add-data "Bandeira_Do_Brasil.gif;." ^
  --add-data "Hino_Nacional_BR.lrc;." ^
  --add-data "Hino_Nacional_Brasileiro.mp3;." ^
  hino_player.py

if errorlevel 1 goto erro

copy /Y "dist\HinoNacionalBrasileiro.exe" "HinoNacionalBrasileiro.exe" >nul
echo.
echo Pronto: HinoNacionalBrasileiro.exe
pause
exit /b 0

:erro
echo.
echo Falha ao gerar o executavel.
pause
exit /b 1
