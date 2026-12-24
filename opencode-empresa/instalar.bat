@echo off
rem Instalador do "modo empresa" do OpenCode com OpenRouter direto: DeepSeek V4.1 Flash 1214 como unico modelo, com niveis de raciocinio por agente.
rem Duplo clique para instalar. Pode rodar de novo para atualizar.
rem Modo de teste (nao mexe no PC): defina INSTALAR_TESTE=1 e HOME_TESTE=<pasta> antes de rodar.
rem Automacao: pode definir CHAVE (sk-or-...) antes de rodar.
setlocal EnableDelayedExpansion
chcp 65001 >nul
set "AQUI=%~dp0"
set "HOME_ALVO=%USERPROFILE%"
if defined INSTALAR_TESTE if defined HOME_TESTE set "HOME_ALVO=%HOME_TESTE%"
set "OC_CFG=%HOME_ALVO%\.config\opencode"
set "OC_BIN=%HOME_ALVO%\.opencode\bin"
set "AUTH=%HOME_ALVO%\.local\share\opencode\auth.json"

echo.
echo ===== Instalador do modo empresa (OpenCode + OpenRouter direto) =====
echo.

if not exist "%AQUI%agentes\diretor.md" (
  echo [erro] Nao achei a pasta "agentes". Extraia o ZIP inteiro antes de rodar.
  goto fim
)
if not exist "%AQUI%painel\painel.pyw" (
  echo [erro] Nao achei a pasta "painel". Extraia o ZIP inteiro antes de rodar.
  goto fim
)

rem ---- 1) OpenCode
set "TEM_OC="
where opencode >nul 2>nul
if not errorlevel 1 set "TEM_OC=1"
if exist "%OC_BIN%\opencode.exe" set "TEM_OC=1"
if exist "%USERPROFILE%\.opencode\bin\opencode.exe" set "TEM_OC=1"
if defined TEM_OC (
  echo [1/7] OpenCode ja instalado.
) else if defined INSTALAR_TESTE (
  echo [teste] OpenCode nao encontrado; aqui o pacote oficial do Windows seria baixado e extraido em %OC_BIN%.
) else (
  echo [1/7] OpenCode nao encontrado. Baixando o pacote oficial do Windows...
  set "OC_BIN_TMP=%OC_BIN%"
  powershell -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; $z=Join-Path $env:TEMP 'opencode-win.zip'; $x=Join-Path $env:TEMP 'opencode-win'; if(Test-Path $x){Remove-Item $x -Recurse -Force}; New-Item -ItemType Directory -Force $x | Out-Null; Invoke-WebRequest -Uri 'https://opencode.ai/update/api/latest/cli/opencode/opencode-windows-x64.zip' -OutFile $z -UseBasicParsing; Expand-Archive -Path $z -DestinationPath $x -Force; $e=Get-ChildItem $x -Recurse -Filter 'opencode.exe' | Select-Object -First 1; if(-not $e){throw 'opencode.exe nao veio no pacote'}; New-Item -ItemType Directory -Force $env:OC_BIN_TMP | Out-Null; Copy-Item $e.FullName (Join-Path $env:OC_BIN_TMP 'opencode.exe') -Force"
  if errorlevel 1 (
    echo [erro] Nao consegui baixar o OpenCode. Confira a internet ou instale em https://opencode.ai e rode de novo.
    goto fim
  )
  if not exist "%OC_BIN%\opencode.exe" (
    echo [erro] O OpenCode nao ficou em %OC_BIN%\opencode.exe. Instale manualmente e rode de novo.
    goto fim
  )
  echo [ok] OpenCode instalado em %OC_BIN%\opencode.exe
)

rem ---- 2) Agentes, scripts e painel
echo [2/7] Copiando os agentes, scripts e painel...
if not exist "%OC_CFG%\agents" mkdir "%OC_CFG%\agents"
copy /y "%AQUI%agentes\*.md" "%OC_CFG%\agents\" >nul
if errorlevel 1 (echo [erro] Nao consegui copiar os agentes. & goto fim)
for %%F in (trocar-modelos.bat trocar-modelos.ps1 garantir-config.ps1 abrir.py) do (
  copy /y "%AQUI%%%F" "%OC_CFG%\%%F" >nul
  if errorlevel 1 (echo [erro] Nao consegui copiar %%F. & goto fim)
)
set "PAINEL=%OC_CFG%\painel-empresa"
if not exist "%PAINEL%" mkdir "%PAINEL%"
robocopy "%AQUI%painel" "%PAINEL%" /E /XD __pycache__ /NFL /NDL /NJH /NJS /NP >nul
if errorlevel 8 (echo [erro] Nao consegui copiar o painel. & goto fim)

rem ---- 3) Chave da OpenRouter (unica API usada)
echo [3/7] Chave: OpenRouter (unica API usada).
set "EXISTE_CHAVE="
if exist "%AUTH%" findstr /i /c:"openrouter" "%AUTH%" >nul 2>nul && set "EXISTE_CHAVE=1"
if defined INSTALAR_TESTE if defined CHAVE_TESTE set "CHAVE=%CHAVE_TESTE%"
:pedir_chave
if defined CHAVE goto chave_valida
echo.
if defined EXISTE_CHAVE echo Ja existe uma chave do OpenRouter guardada no OpenCode. Deixe vazio e aperte Enter para manter.
if not defined EXISTE_CHAVE echo Cole a chave do OpenRouter ^(comeca com sk-or-^) e aperte Enter.
echo Para pular e configurar depois ^(ou usar /connect no OpenCode^), deixe vazio e aperte Enter.
set /p "CHAVE=Chave: "
:chave_valida
if defined CHAVE set "CHAVE=!CHAVE: =!"
if defined CHAVE set "CHAVE=!CHAVE:"=!"
if defined CHAVE if /i not "!CHAVE:~0,6!"=="sk-or-" (
  echo [erro] Essa chave nao parece do OpenRouter ^(deve comecar com sk-or-^). Tente de novo.
  set "CHAVE="
  goto pedir_chave
)
if not defined CHAVE if defined EXISTE_CHAVE (
  echo [ok] Mantendo a chave do OpenRouter que ja estava configurada.
  goto chave_ok
)
if not defined CHAVE (
  echo [aviso] Sem chave do OpenRouter. Os agentes nao vao funcionar ate conectar ^(rode este instalador de novo ou use /connect no OpenCode^).
  goto chave_ok
)
if defined INSTALAR_TESTE (
  echo [teste] Chave aceita: formato valido ^(comeca com sk-or-^). Aqui ela seria gravada em %AUTH%.
  goto chave_ok
)
powershell -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; $a=Join-Path $env:HOME_ALVO '.local\share\opencode\auth.json'; $k=$env:CHAVE; $d=[ordered]@{}; if(Test-Path $a){ try{ $o=Get-Content -Raw -Encoding UTF8 $a | ConvertFrom-Json; foreach($p in $o.PSObject.Properties){ $d[$p.Name]=$p.Value } }catch{ Copy-Item $a ($a+'.bak-'+(Get-Date -Format 'yyyyMMdd-HHmmss')) -Force } }; $d['openrouter']=[pscustomobject]@{type='api';key=$k}; $pai=Split-Path $a -Parent; if(-not (Test-Path $pai)){New-Item -ItemType Directory -Force $pai|Out-Null}; if(Test-Path $a){Copy-Item $a ($a+'.bak-'+(Get-Date -Format 'yyyyMMdd-HHmmss')) -Force}; [IO.File]::WriteAllText($a, ($d|ConvertTo-Json -Depth 20), (New-Object Text.UTF8Encoding $false)); Write-Host '[ok] Chave gravada em auth.json.'"
if errorlevel 1 (
  echo [aviso] Nao consegui gravar a chave em %AUTH%. Use /connect no OpenCode.
  goto chave_ok
)
echo [ok] Chave do OpenRouter gravada para o OpenCode.
:chave_ok


rem ---- 4) OpenRouter + economia de tokens
echo.
echo [4/7] Configurando o OpenRouter e a economia de tokens...
powershell -NoProfile -ExecutionPolicy Bypass -File "%OC_CFG%\garantir-config.ps1" -HomeAlvo "%HOME_ALVO%"
if errorlevel 1 (
  echo [aviso] O OpenRouter nao foi configurado; os agentes podem nao funcionar ate ajustar o opencode.json.
)

rem ---- 5) Modelos dos agentes (OpenRouter 1214 por nivel de raciocinio)
echo.
echo [5/7] Modelos dos agentes (DeepSeek 1214 direto via OpenRouter):
echo     high = diretor, orquestrador, tech-lead, code-review, diretor-jogos, game-designer  ^(decisao^)
echo     low  = desenvolvedor, designer, programador, qa, brainstorm, arte  ^(trabalho normal^)
echo     none = executor, explorador  ^(trabalho mecanico e leitura^)
set "HOME_TESTE_SALVO=%HOME_TESTE%"
set "HOME_TESTE=%HOME_ALVO%"
call "%OC_CFG%\trocar-modelos.bat" openrouter
set "ERRO_MOD=%errorlevel%"
set "HOME_TESTE=%HOME_TESTE_SALVO%"
if not "!ERRO_MOD!"=="0" (echo [erro] Nao consegui gravar os modelos. & goto fim)

rem ---- 6) Painel (telinha da empresa): precisa de Python + pywebview
echo.
echo [6/7] Preparando a telinha da empresa...
if defined INSTALAR_TESTE (
  echo [teste] Aqui o Python seria conferido/instalado pelo winget e a .venv com pywebview criada em %PAINEL%.
  goto atalhos
)
set "PY="
set "PYA="
for /f "delims=" %%P in ('where py 2^>nul') do if not defined PY set "PY=%%P" & set "PYA=-3"
if not defined PY for /f "delims=" %%P in ('where python 2^>nul ^| findstr /v /i "WindowsApps"') do if not defined PY set "PY=%%P"
if defined PY ("!PY!" !PYA! -c "import venv, ssl" >nul 2>nul || set "PY=")
if not defined PY (
  echo Python nao encontrado. Instalando o Python 3.12 pelo winget...
  winget install -e --id Python.Python.3.12 --scope user --accept-package-agreements --accept-source-agreements
  if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set "PY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
  set "PYA="
)
if not defined PY (
  echo [aviso] Sem Python o painel nao sera instalado. O modo empresa funciona sem ele.
  echo         Instale o Python em https://www.python.org/downloads/ e rode este instalador de novo.
  goto atalhos
)
if not exist "%PAINEL%\.venv\Scripts\pythonw.exe" "!PY!" !PYA! -m venv "%PAINEL%\.venv"
if not exist "%PAINEL%\.venv\Scripts\python.exe" (
  echo [aviso] Nao consegui criar a .venv do painel.
  goto atalhos
)
"%PAINEL%\.venv\Scripts\python.exe" -m pip install --quiet --disable-pip-version-check pywebview
if errorlevel 1 (
  echo [aviso] Nao consegui instalar as dependencias do painel. Confira a internet e rode de novo.
) else (
  echo [ok] Painel instalado em %PAINEL%
)

:atalhos
rem ---- 7) Atalhos e PATH
echo [7/7] Criando os atalhos...
set "BIN=%HOME_ALVO%\bin"
if not exist "%BIN%" mkdir "%BIN%"
for %%F in (opencode-empresa.cmd opencode-deus.cmd opencode-modelos.cmd) do (
  copy /y "%AQUI%atalhos\%%F" "%BIN%\%%F" >nul
  if errorlevel 1 (echo [erro] Nao consegui criar o atalho %%F. & goto fim)
)
if defined INSTALAR_TESTE (
  echo [teste] Aqui %BIN% e %OC_BIN% seriam adicionados ao PATH do usuario.
) else (
  set "OC_BIN_PATH=%OC_BIN%"
  powershell -NoProfile -ExecutionPolicy Bypass -Command "$p=[Environment]::GetEnvironmentVariable('Path','User'); if(-not $p){$p=''}; $lista=$p -split ';'; foreach($b in @((Join-Path $env:HOME_ALVO 'bin'), $env:OC_BIN_PATH)){ if($b -and (Test-Path $b) -and ($lista -notcontains $b)){ $p=($p.TrimEnd(';')+';'+$b).TrimStart(';'); $lista=$p -split ';'; Write-Host ('adicionado ao PATH: '+$b) } }; [Environment]::SetEnvironmentVariable('Path',$p,'User')"
)

echo.
echo ================== PRONTO ==================
echo.
echo Como abrir:
echo  1. FECHE esta janela e abra um terminal NOVO ^(Prompt de Comando ou PowerShell^).
echo  2. Entre na pasta do seu projeto, por exemplo:  cd C:\meus-projetos\meu-site
echo  3. Digite:  opencode-empresa
echo.
echo O Diretor abre com o DeepSeek 1214 direto via OpenRouter (nivel high) e a equipe usa niveis conforme a tarefa.
echo A telinha "OpenCode Empresa" abre junto e mostra a equipe trabalhando ^(feche a janela quando quiser^).
echo Para o modo menor ^(sem Tech Leads^):  opencode-deus
echo Para reaplicar os modelos depois:  opencode-modelos openrouter
echo Roteamento: Fireworks ^(fireworks/spot/flex^) principal, Cloudflare como fallback na propria OpenRouter.
echo Economia: nivel high nas decisoes, low no trabalho normal, none no executor/explorador e compactacao no low.
echo.
:fim
if not defined INSTALAR_TESTE pause
endlocal
