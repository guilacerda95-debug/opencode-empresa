@echo off
rem Instalador geral: modo empresa (OpenCode + Claude Code) e variante jogos (OpenCode).
rem Uso: instalar.bat [empresa^|jogos^|tudo]   (sem argumento abre o menu)
rem Modo de teste: defina INSTALAR_TESTE=1 e HOME_TESTE=<pasta> antes de rodar.
setlocal EnableDelayedExpansion
chcp 65001 >nul
set "AQUI=%~dp0"
set "HOME_ALVO=%USERPROFILE%"
if defined INSTALAR_TESTE if defined HOME_TESTE set "HOME_ALVO=%HOME_TESTE%"
set "MODO=%~1"
set "ERRO_FINAL=0"

if not defined MODO goto menu
goto escolha

:menu
echo.
echo ===== Instalador OpenCode Empresa + Jogos =====
echo.
echo  [1] Empresa  - OpenCode + Claude Code (Diretor, equipe e painel)
echo  [2] Jogos    - OpenCode (modo jogos com equipe e skills)
echo  [3] Tudo     - Empresa + Jogos
echo  [0] Sair
echo.
set /p "MODO=Opcao [1]: "
if not defined MODO set "MODO=1"

:escolha
if /i "%MODO%"=="1" set "MODO=empresa"
if /i "%MODO%"=="2" set "MODO=jogos"
if /i "%MODO%"=="3" set "MODO=tudo"
if /i "%MODO%"=="0" goto fim
if /i "%MODO%"=="sair" goto fim

if /i "%MODO%"=="empresa" goto empresa
if /i "%MODO%"=="jogos" goto jogos
if /i "%MODO%"=="tudo" goto tudo
echo [erro] Opcao invalida: %MODO%
set "ERRO_FINAL=1"
goto fim

:empresa
if not exist "%AQUI%opencode-empresa\instalar.bat" (
  echo [erro] Nao achei "%AQUI%opencode-empresa\instalar.bat". Extraia o repositorio inteiro.
  set "ERRO_FINAL=1"
  goto fim
)
if not exist "%AQUI%claude-code\instalar-claude.ps1" (
  echo [erro] Nao achei "%AQUI%claude-code\instalar-claude.ps1". Extraia o repositorio inteiro.
  set "ERRO_FINAL=1"
  goto fim
)
echo.
echo ===== [Empresa] OpenCode =====
call "%AQUI%opencode-empresa\instalar.bat"
set "ERRO_OC=%errorlevel%"
if not "%ERRO_OC%"=="0" (
  echo [erro] O instalador do OpenCode terminou com codigo %ERRO_OC%.
  set "ERRO_FINAL=1"
  goto fim
)
echo.
echo ===== [Empresa] Claude Code =====
if defined INSTALAR_TESTE (
  powershell -NoProfile -ExecutionPolicy Bypass -File "%AQUI%claude-code\instalar-claude.ps1" -HomeAlvo "%HOME_ALVO%" -SemPainel
) else (
  powershell -NoProfile -ExecutionPolicy Bypass -File "%AQUI%claude-code\instalar-claude.ps1" -HomeAlvo "%HOME_ALVO%"
)
set "ERRO_CL=%errorlevel%"
if not "%ERRO_CL%"=="0" (
  echo [erro] O instalador do Claude Code terminou com codigo %ERRO_CL%.
  set "ERRO_FINAL=1"
  goto fim
)
goto fim

:jogos
if not exist "%AQUI%opencode-jogos\instalar.bat" (
  echo [erro] Nao achei "%AQUI%opencode-jogos\instalar.bat". Extraia o repositorio inteiro.
  set "ERRO_FINAL=1"
  goto fim
)
echo.
echo ===== [Jogos] OpenCode =====
call "%AQUI%opencode-jogos\instalar.bat"
set "ERRO_JG=%errorlevel%"
if not "%ERRO_JG%"=="0" (
  echo [erro] O instalador do modo jogos terminou com codigo %ERRO_JG%.
  set "ERRO_FINAL=1"
  goto fim
)
goto fim

:tudo
call "%~f0" empresa
set "ERRO_E=%errorlevel%"
if not "%ERRO_E%"=="0" set "ERRO_FINAL=1"
call "%~f0" jogos
set "ERRO_J=%errorlevel%"
if not "%ERRO_J%"=="0" set "ERRO_FINAL=1"
goto fim

:fim
endlocal & exit /b %ERRO_FINAL%
