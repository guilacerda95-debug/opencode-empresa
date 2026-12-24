@echo off
rem Modo jogos pelo OpenCode: orquestrador + equipe do estudio + painel.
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
set "PYW=%USERPROFILE%\.config\opencode\painel-jogos\.venv\Scripts\pythonw.exe"
if exist "%PYW%" if exist "%USERPROFILE%\.config\opencode\painel-jogos\painel.pyw" start "" "%PYW%" "%USERPROFILE%\.config\opencode\painel-jogos\painel.pyw"
set "SES="
for /f "usebackq delims=" %%S in (`python "%USERPROFILE%\.config\opencode\abrir-jogos.py" orquestrador 2^>nul`) do set "SES=%%S"
if defined SES (
  "%OC%" --session "%SES%" --auto
) else (
  echo [aviso] Nao consegui preparar a sessao com o Orquestrador. Abrindo o OpenCode normal...
  echo Escolha o agente "Orquestrador" com /agents ^(ou Shift+Tab^) e o modelo no /models.
  "%OC%" --auto
)
endlocal
