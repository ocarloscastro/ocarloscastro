@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Instalando/atualizando os programas necessarios...
python -m pip install -q -U "yt-dlp[default]" youtube-transcript-api
python baixar_legendas.py %*
echo.
pause
