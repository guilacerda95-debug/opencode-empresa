@echo off
rem Troca o conjunto de modelos do modo empresa: free (gratis) ou pago (barato).
rem Uso: trocar-modelos.bat free   |   trocar-modelos.bat pago
rem (teste: defina HOME_TESTE=<pasta> para nao mexer no seu usuario)
setlocal
set "MODO=%~1"
if /i "%MODO%"=="gratis" set "MODO=free"
if /i not "%MODO%"=="free" if /i not "%MODO%"=="pago" (
  echo Uso: claude-modelos free    ou    claude-modelos pago
  exit /b 1
)
set "HOME_ALVO=%USERPROFILE%"
if defined HOME_TESTE set "HOME_ALVO=%HOME_TESTE%"
set "ARQ=%HOME_ALVO%\.claude\empresa-settings.json"
if not exist "%ARQ%" (
  echo Nao achei %ARQ%. Rode o instalar.bat primeiro.
  exit /b 1
)
set "ARQ_PS=%ARQ%"
set "MODO_PS=%MODO%"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$a=$env:ARQ_PS; $m=$env:MODO_PS.ToLower(); $j=Get-Content -Raw -Encoding UTF8 $a | ConvertFrom-Json; if($m -eq 'free'){$o='nvidia/nemotron-3-ultra-550b-a55b:free';$s='z-ai/glm-5.3:free';$h='nvidia/nemotron-3.5-lightning:free'}else{$o='deepseek/deepseek-v4-pro';$s='qwen/qwen3-coder-next';$h='deepseek/deepseek-v4-flash'}; foreach($p in @(@('ANTHROPIC_DEFAULT_OPUS_MODEL',$o),@('ANTHROPIC_DEFAULT_SONNET_MODEL',$s),@('ANTHROPIC_DEFAULT_HAIKU_MODEL',$h))){ $j.env | Add-Member -NotePropertyName $p[0] -NotePropertyValue $p[1] -Force }; $t=$j | ConvertTo-Json -Depth 10; [IO.File]::WriteAllText($a,$t,(New-Object Text.UTF8Encoding $false)); Write-Host ('Modelos: '+$m); Write-Host (' opus   (diretor, tech-lead, revisao): '+$o); Write-Host (' sonnet (desenvolvedor, qa, design):   '+$s); Write-Host (' haiku  (executor):                    '+$h)"
exit /b %errorlevel%
