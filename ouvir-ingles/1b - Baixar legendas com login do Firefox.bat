@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Usando o login do YouTube do Firefox.
echo Feche o Firefox antes de continuar.
echo.
pause
python -m pip install -q -U "yt-dlp[default]" youtube-transcript-api
python baixar_legendas.py --cookies-navegador firefox %*
echo.
pause
