@echo off
setlocal
cd /d "%~dp0" || exit /b 1
echo Ocelote - Comunidad CETis 15
echo Computadora: http://127.0.0.1:8000
echo Celular en el mismo Wi-Fi: usa la direccion de tu red de esta lista:
for /f "tokens=2 delims=:" %%I in ('ipconfig ^| findstr /i /c:"IPv4"') do (
    for /f "tokens=1" %%A in ("%%I") do echo   http://%%A:8000
)
echo.
echo Manten esta ventana abierta. Para detener el foro: Ctrl+C.
python server.py --host 0.0.0.0 --port 8000
pause
