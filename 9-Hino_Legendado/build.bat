@echo off
setlocal
cd /d "%~dp0"

echo == Instalando dependencias ==
python -m pip install --upgrade --quiet pillow pyinstaller
if errorlevel 1 goto erro

echo.
echo == Otimizando as midias (mp3 320 -> 128 kbps) ==
python tools\optimize_assets.py
if errorlevel 1 echo   (aviso: otimizacao falhou - seguindo com os arquivos originais)

echo.
echo == Gerando o executavel ==
python -m PyInstaller --noconfirm --clean HinoNacionalBrasileiro.spec
if errorlevel 1 goto erro

copy /Y "dist\HinoNacionalBrasileiro.exe" "HinoNacionalBrasileiro.exe" >nul
echo.
for %%f in ("HinoNacionalBrasileiro.exe") do echo Pronto: %%~nxf  (%%~zf bytes^)
pause
exit /b 0

:erro
echo.
echo Falha ao gerar o executavel.
pause
exit /b 1
