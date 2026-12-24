@echo off
rem Reaplica o DeepSeek 1214 direto via OpenRouter nos agentes do OpenCode.
rem Uso: trocar-modelos.bat openrouter   (aliases antigos deepseek, router, misto, free tambem aplicam)
rem (teste: defina HOME_TESTE=<pasta> para nao mexer no seu usuario)
setlocal
set "HOME_ALVO=%USERPROFILE%"
if defined HOME_TESTE set "HOME_ALVO=%HOME_TESTE%"
set "PS1=%~dp0trocar-modelos.ps1"
if not exist "%PS1%" set "PS1=%HOME_ALVO%\.config\opencode\trocar-modelos.ps1"
powershell -NoProfile -ExecutionPolicy Bypass -File "%PS1%" -Modo "%~1" -HomeAlvo "%HOME_ALVO%"
exit /b %errorlevel%
