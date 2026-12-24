param(
  [string]$HomeAlvo = $env:USERPROFILE,
  [switch]$SemPainel
)
# Instala o "modo empresa" no Claude Code: agentes adaptados, empresa-settings.json
# (sem nenhuma chave), trocar-modelos.bat, atalhos e painel opcional.
# Nao grava chave de API. Preserva configuracoes existentes com backup.
$ErrorActionPreference = 'Stop'

$origem = $PSScriptRoot
$claude = Join-Path $HomeAlvo '.claude'
$agentesDest = Join-Path $claude 'agents'
$binDest = Join-Path $HomeAlvo 'bin'
$painelDest = Join-Path $claude 'painel-empresa'
$teste = ($HomeAlvo.TrimEnd('\') -ne $env:USERPROFILE.TrimEnd('\'))
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$backupRaiz = Join-Path $claude ("backups\instalador-claude-" + $stamp)
$utf8 = New-Object Text.UTF8Encoding $false

function Garantir-Pasta([string]$p) {
  if (-not (Test-Path -LiteralPath $p)) { New-Item -ItemType Directory -Force -Path $p | Out-Null }
}

function Fazer-Backup([string]$arquivo) {
  if (-not (Test-Path -LiteralPath $arquivo)) { return }
  $rel = $arquivo.Substring($claude.Length).TrimStart('\')
  $dest = Join-Path $backupRaiz $rel
  Garantir-Pasta (Split-Path $dest -Parent)
  Copy-Item -LiteralPath $arquivo -Destination $dest -Force
}

function Copiar-ComBackup([string]$de, [string]$para, [string]$baseBackup) {
  if (Test-Path -LiteralPath $para) {
    $rel = $para.Substring($baseBackup.Length).TrimStart('\')
    $dest = Join-Path $backupRaiz $rel
    Garantir-Pasta (Split-Path $dest -Parent)
    Copy-Item -LiteralPath $para -Destination $dest -Force
  }
  Garantir-Pasta (Split-Path $para -Parent)
  Copy-Item -LiteralPath $de -Destination $para -Force
}

if (-not (Test-Path -LiteralPath (Join-Path $origem 'agents'))) {
  throw "Nao achei a pasta agents em $origem"
}

Write-Host "[claude 1/4] Copiando os agentes para $agentesDest ..."
Garantir-Pasta $agentesDest
$nAgentes = 0
foreach ($f in Get-ChildItem -LiteralPath (Join-Path $origem 'agents') -Filter '*.md' -File) {
  Copiar-ComBackup $f.FullName (Join-Path $agentesDest $f.Name) $claude
  $nAgentes++
}
if ($nAgentes -eq 0) { throw 'Nenhum agente encontrado em claude-code\agents' }

Write-Host '[claude 2/4] Copiando configuracao de modelos e troca de modelos...'
Copiar-ComBackup (Join-Path $origem 'empresa-settings.json') (Join-Path $claude 'empresa-settings.json') $claude
Copiar-ComBackup (Join-Path $origem 'trocar-modelos.bat') (Join-Path $claude 'trocar-modelos.bat') $claude

Write-Host '[claude 3/4] Copiando atalhos...'
Garantir-Pasta $binDest
$nAtalhos = 0
foreach ($f in Get-ChildItem -LiteralPath (Join-Path $origem 'atalhos') -Filter '*.cmd' -File) {
  $destino = Join-Path $binDest $f.Name
  if (Test-Path -LiteralPath $destino) {
    $rel = 'bin\' + $f.Name
    $dest = Join-Path $backupRaiz $rel
    Garantir-Pasta (Split-Path $dest -Parent)
    Copy-Item -LiteralPath $destino -Destination $dest -Force
  }
  Copy-Item -LiteralPath $f.FullName -Destination $destino -Force
  $nAtalhos++
}
if (-not $teste) {
  $p = [Environment]::GetEnvironmentVariable('Path', 'User')
  if (-not $p) { $p = '' }
  $lista = $p -split ';'
  if ($lista -notcontains $binDest) {
    $novo = ($p.TrimEnd(';') + ';' + $binDest).TrimStart(';')
    [Environment]::SetEnvironmentVariable('Path', $novo, 'User')
    Write-Host "adicionado ao PATH do usuario: $binDest"
  }
} else {
  Write-Host "[teste] PATH do usuario nao foi alterado."
}

if ($SemPainel) {
  Write-Host '[claude 4/4] Painel pulado (-SemPainel).'
} else {
  Write-Host '[claude 4/4] Preparando o painel (telinha) do Claude Code...'
  $painelOrigem = Join-Path $origem 'painel'
  foreach ($n in @('painel.html', 'painel.pyw', 'painel.ico')) {
    $de = Join-Path $painelOrigem $n
    if (Test-Path -LiteralPath $de) {
      Copiar-ComBackup $de (Join-Path $painelDest $n) $claude
    }
  }
  $py = $null
  $pyArgs = @()
  $cmdPy = Get-Command py -ErrorAction SilentlyContinue
  if ($cmdPy) {
    & $cmdPy.Source -3 -c 'import venv, ssl' 2>$null | Out-Null
    if ($LASTEXITCODE -eq 0) { $py = $cmdPy.Source; $pyArgs = @('-3') }
  }
  if (-not $py) {
    $cmdPython = Get-Command python -ErrorAction SilentlyContinue
    if ($cmdPython -and ($cmdPython.Source -notmatch 'WindowsApps')) {
      & $cmdPython.Source -c 'import venv, ssl' 2>$null | Out-Null
      if ($LASTEXITCODE -eq 0) { $py = $cmdPython.Source }
    }
  }
  if (-not $py -and -not $teste) {
    $cmdWinget = Get-Command winget -ErrorAction SilentlyContinue
    if ($cmdWinget) {
      Write-Host 'Python nao encontrado. Instalando Python 3.12 pelo winget...'
      & $cmdWinget.Source install -e --id Python.Python.3.12 --scope user --accept-package-agreements --accept-source-agreements | Out-Null
      $cand = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python312\python.exe'
      if (Test-Path -LiteralPath $cand) { $py = $cand }
    }
  }
  if (-not $py) {
    Write-Host '[aviso] Sem Python o painel nao sera instalado. O modo empresa funciona sem ele.'
  } else {
    $venvPy = Join-Path $painelDest '.venv\Scripts\python.exe'
    if (-not (Test-Path -LiteralPath $venvPy)) {
      & $py @pyArgs -m venv (Join-Path $painelDest '.venv')
    }
    if (Test-Path -LiteralPath $venvPy) {
      & $venvPy -m pip install --quiet --disable-pip-version-check pywebview
      if ($LASTEXITCODE -eq 0) { Write-Host "[ok] Painel instalado em $painelDest" }
      else { Write-Host '[aviso] Nao consegui instalar pywebview. O resto do modo empresa funciona igual.' }
    } else {
      Write-Host '[aviso] Nao consegui criar a .venv do painel.'
    }
  }
}

Write-Host ''
Write-Host "[ok] Claude Code: $nAgentes agentes, $nAtalhos atalhos, configuracao em $claude"
Write-Host 'Nenhuma chave de API foi gravada por este instalador.'
Write-Host 'O Claude Code usa o gateway configurado em ~/.claude/settings.json (ANTHROPIC_BASE_URL e ANTHROPIC_AUTH_TOKEN).'
if (-not (Get-Command claude -ErrorAction SilentlyContinue)) {
  Write-Host '[aviso] O comando claude nao foi encontrado no PATH. Instale o Claude Code antes de usar os atalhos.'
}
if (Test-Path -LiteralPath $backupRaiz) {
  Write-Host "Backup dos arquivos substituidos: $backupRaiz"
}
Write-Host 'Atalhos: claude-empresa (Diretor), claude-deus (Orquestrador), claude-modelos free|pago'
exit 0
