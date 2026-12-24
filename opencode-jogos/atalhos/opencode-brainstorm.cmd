@echo off
rem Brainstorm do modo jogos pelo OpenCode: sala de ideias (sem painel).
setlocal
if /i "%CD%"=="%SystemRoot%\System32" (
  if exist "%USERPROFILE%\ww" (
    echo [aviso] Pasta do sistema detectada. Usando o projeto padrao: %USERPROFILE%\ww
    cd /d "%USERPROFILE%\ww"
  ) else (
    echo [erro] Nao rode da pasta System32. Entre na pasta do projeto primeiro.
    pause
    exit /b 1
  )
)
set "OC=opencode"
where opencode >nul 2>nul || if exist "%USERPROFILE%\.opencode\bin\opencode.exe" set "OC=%USERPROFILE%\.opencode\bin\opencode.exe"
set "SES="
for /f "usebackq delims=" %%S in (`python "%USERPROFILE%\.config\opencode\abrir-jogos.py" brainstorm 2^>nul`) do set "SES=%%S"
if defined SES (
  "%OC%" --session "%SES%" --auto
) else (
  echo [aviso] Nao consegui preparar a sessao com o Brainstorm. Abrindo o OpenCode normal...
  echo Escolha o agente "Brainstorm" com /agents ^(ou Shift+Tab^) e o modelo no /models.
  "%OC%" --auto
)
endlocal
