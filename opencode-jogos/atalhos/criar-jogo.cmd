@echo off
rem Cria um projeto de jogo novo a partir dos modelos da opencode-jogos.
rem Uso: criar-jogo <modelo> <pasta>   (sem argumentos lista os modelos)
setlocal
chcp 65001 >nul
set "SCRIPT=%USERPROFILE%\.config\opencode\criar-jogo.py"
set "PY=python"
where py >nul 2>nul && set "PY=py -3"
%PY% "%SCRIPT%" %*
if errorlevel 1 pause
endlocal
