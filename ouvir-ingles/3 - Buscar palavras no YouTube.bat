@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Procura no YouTube videos com palavras que o site nao achou.
echo Feche o Firefox antes de continuar.
echo.
set /p PAL="Palavras (separadas por virgula): "
if "%PAL%"=="" goto fim
python -m pip install -q -U "yt-dlp[default]" youtube-transcript-api
python baixar_legendas.py --cookies-navegador firefox --palavras "%PAL%"
:fim
echo.
pause
