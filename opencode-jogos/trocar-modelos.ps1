param([string]$Modo = 'openrouter', [string]$HomeAlvo = $env:USERPROFILE)
# Aplica o DeepSeek V4.1 Flash 1214 direto via OpenRouter nos agentes do OpenCode.
# Variantes de raciocinio por nivel:
#   high = diretor, diretor-jogos, orquestrador, tech-lead, code-review, game-designer
#   low  = desenvolvedor, designer, programador, programador-jogos, qa, qa-jogos,
#          design-review, brainstorm, ideias, cetico, arte, artista-jogos, audio-jogos,
#          cavecrew-builder, cavecrew-reviewer, otimizador
#   none = executor, explorador, cavecrew-investigator
# Chave em %USERPROFILE%\.local\share\opencode\auth.json: "openrouter".
# Argumentos antigos (deepseek, router, misto, free, solar, hibrido, gratis) sao aceitos
# e todos aplicam o mesmo modelo direto.
$ErrorActionPreference = 'Stop'
$m = ("$Modo").Trim().ToLower()
if ($m -eq '') { $m = 'openrouter' }
$validos = @('openrouter', '1214', 'deepseek', 'deepseek-v4.1-flash-1214', 'pago', 'router', 'misto', 'hybrid', 'hibrido', 'free', 'gratis', 'gratuito', 'gratuitos')
if ($validos -notcontains $m) {
  Write-Host 'Uso: opencode-modelos openrouter   (aliases aceitos: 1214, deepseek, router, misto, free)'
  exit 1
}
$base = 'openrouter/deepseek/deepseek-v4.1-flash-1214'
$mapa = @{
  'diretor'              = $base + '#high'
  'diretor-jogos'        = $base + '#high'
  'orquestrador'         = $base + '#high'
  'tech-lead'            = $base + '#high'
  'code-review'          = $base + '#high'
  'game-designer'        = $base + '#high'
  'desenvolvedor'        = $base + '#low'
  'designer'             = $base + '#low'
  'programador'          = $base + '#low'
  'programador-jogos'    = $base + '#low'
  'qa'                   = $base + '#low'
  'qa-jogos'             = $base + '#low'
  'design-review'        = $base + '#low'
  'otimizador'           = $base + '#low'
  'brainstorm'           = $base + '#low'
  'ideias'               = $base + '#low'
  'cetico'               = $base + '#low'
  'arte'                 = $base + '#low'
  'artista-jogos'        = $base + '#low'
  'audio-jogos'          = $base + '#low'
  'cavecrew-builder'     = $base + '#low'
  'cavecrew-reviewer'    = $base + '#low'
  'executor'             = $base + '#none'
  'explorador'           = $base + '#none'
  'cavecrew-investigator' = $base + '#none'
}
$temOpenrouter = $false
$auth = Join-Path $HomeAlvo '.local\share\opencode\auth.json'
if (Test-Path $auth) {
  try {
    $aj = Get-Content -Raw -Encoding UTF8 $auth | ConvertFrom-Json
    if (($aj.PSObject.Properties.Name -contains 'openrouter') -and $aj.openrouter.key) { $temOpenrouter = $true }
  } catch {}
}
$dirs = @(
  (Join-Path $HomeAlvo '.config\opencode\agents'),
  (Join-Path $HomeAlvo '.config\opencode\agentes-jogos')
)
$achou = $false
foreach ($d in $dirs) {
  if (-not (Test-Path $d)) { continue }
  foreach ($ag in $mapa.Keys) {
    if (Test-Path (Join-Path $d ($ag + '.md'))) { $achou = $true; break }
  }
  if ($achou) { break }
}
if (-not $achou) {
  Write-Host "Nao achei os agentes em $($dirs -join ' ou '). Rode o instalar.bat primeiro."
  exit 1
}
$utf8 = New-Object Text.UTF8Encoding $false
$mudou = 0
foreach ($d in $dirs) {
  if (-not (Test-Path $d)) { continue }
  foreach ($ag in $mapa.Keys) {
    $arq = Join-Path $d ($ag + '.md')
    if (-not (Test-Path $arq)) { continue }
    $txt = [IO.File]::ReadAllText($arq)
    $novoTxt = [regex]::Replace($txt, '(?m)^model:[ \t]*[^\r\n]*', ('model: ' + $mapa[$ag]))
    if ($novoTxt -ne $txt) { [IO.File]::WriteAllText($arq, $novoTxt, $utf8); $mudou++ }
  }
}
$cfg = Join-Path $PSScriptRoot 'garantir-config.ps1'
if (Test-Path $cfg) {
  & $cfg -HomeAlvo $HomeAlvo -CompactionModel ($base + '#low') | Out-Host
  if ($LASTEXITCODE -and ($LASTEXITCODE -ne 0)) { exit $LASTEXITCODE }
} else {
  Write-Host "[aviso] Nao achei garantir-config.ps1 em $PSScriptRoot."
}
Write-Host ("Modelos: OpenRouter 1214 direto ($mudou arquivo(s) atualizado(s))")
if ($temOpenrouter) { Write-Host ' OpenRouter: chave encontrada.' }
else { Write-Host '[aviso] OpenRouter: sem chave em auth.json (entrada "openrouter"); os agentes nao vao funcionar ate configurar (rode o instalar.bat ou /connect no OpenCode).' }
Write-Host (" high  (diretor, diretor-jogos, orquestrador, tech-lead, code-review, game-designer): ${base}#high")
Write-Host (" low   (desenvolvedor, designer, programador, programador-jogos, qa, qa-jogos, design-review, brainstorm, ideias, cetico, arte, artista-jogos, audio-jogos, cavecrew-builder, cavecrew-reviewer, otimizador): ${base}#low")
Write-Host (" none  (executor, explorador, cavecrew-investigator): ${base}#none")
Write-Host (" compactacao (resumo automatico): ${base}#low")
exit 0
