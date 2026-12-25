param(
  [string]$HomeAlvo = $env:USERPROFILE,
  [string]$CompactionModel = 'openrouter/deepseek/deepseek-v4.1-flash-1214#low'
)
# Garante no OpenCode o uso direto do OpenRouter com o DeepSeek V4.1 Flash 1214:
#  - provedor openrouter com roteamento fixo: Fireworks (fireworks/spot/flex) principal e Cloudflare como fallback;
#  - remove qualquer configuracao antiga do provedor local e do plugin dele;
#  - modelo padrao e build no nivel low, plan no high e compactacao no low;
#  - economia de tokens: cap de saida de ferramentas e compactacao automatica.
# Preserva o resto do opencode.json e faz backup antes de alterar.
$ErrorActionPreference = 'Stop'
try {
  $dir = Join-Path $HomeAlvo '.config\opencode'
  New-Item -ItemType Directory -Force -Path $dir | Out-Null
  $arq = Join-Path $dir 'opencode.json'
  $jsonc = Join-Path $dir 'opencode.jsonc'
  if ((-not (Test-Path $arq)) -and (Test-Path $jsonc)) {
    Write-Host "[aviso] Existe $jsonc (com comentarios); nao vou reescrever. Adicione manualmente o provedor openrouter."
    exit 2
  }
  $bruto = ''
  if (Test-Path $arq) {
    $bruto = Get-Content -Raw -Encoding UTF8 $arq
    $j = $bruto | ConvertFrom-Json
    if (($null -eq $j) -or (-not ($j -is [pscustomobject]))) { throw 'o conteudo nao e um objeto JSON' }
  } else { $j = [pscustomobject]@{} }
  function Set-Prop($obj, $nome, $valor) {
    if ($obj.PSObject.Properties.Name -contains $nome) { $obj.$nome = $valor }
    else { $obj | Add-Member -NotePropertyName $nome -NotePropertyValue $valor -Force }
  }
  function Get-Obj($obj, $nome) {
    if (($obj.PSObject.Properties.Name -contains $nome) -and ($obj.$nome -is [pscustomobject])) { return $obj.$nome }
    $o = [pscustomobject]@{}; Set-Prop $obj $nome $o; return $o
  }

  $base = 'openrouter/deepseek/deepseek-v4.1-flash-1214'
  $modeloLow = $base + '#low'
  $modeloHigh = $base + '#high'
  if (-not $CompactionModel) { $CompactionModel = $modeloLow }

  # 1) Provedor openrouter: DeepSeek 1214 direto, sem intermediario local
  $providers = Get-Obj $j 'providers'
  if ($providers.PSObject.Properties.Name -contains 'router') {
    $providers.PSObject.Properties.Remove('router')
  }
  $openrouter = Get-Obj $providers 'openrouter'
  $modelos = Get-Obj $openrouter 'models'
  $modeloId = 'deepseek/deepseek-v4.1-flash-1214'
  $modelo = Get-Obj $modelos $modeloId
  $body = Get-Obj $modelo 'body'
  $provider = Get-Obj $body 'provider'
  Set-Prop $provider 'order' @('fireworks/spot/flex', 'cloudflare')
  Set-Prop $provider 'allow_fallbacks' $false
  foreach ($n in @('sort', 'only')) {
    if ($provider.PSObject.Properties.Name -contains $n) {
      $provider.PSObject.Properties.Remove($n)
    }
  }
  $limit = Get-Obj $modelo 'limit'
  Set-Prop $limit 'input' 200000

  # 2) Modelo padrao e agentes internos do OpenCode
  Set-Prop $j 'model' $modeloLow
  $agents = Get-Obj $j 'agents'
  foreach ($par in @(@('build', $modeloLow), @('plan', $modeloHigh), @('compaction', $CompactionModel))) {
    $ag = Get-Obj $agents $par[0]
    Set-Prop $ag 'model' $par[1]
  }

  # 3) Remove o plugin antigo do proxy local e preserva os demais plugins
  $plugins = @()
  if ($j.PSObject.Properties.Name -contains 'plugin') {
    foreach ($p in @($j.plugin)) {
      if (-not $p) { continue }
      $ps = [string]$p
      if ($ps -eq './plugins/local-router') { continue }
      $plugins += $ps
    }
  }
  Set-Prop $j 'plugin' $plugins

  # 4) Cap global de saida das ferramentas (o restante fica salvo em arquivo pelo OpenCode)
  $toolOutput = Get-Obj $j 'tool_output'
  Set-Prop $toolOutput 'max_lines' 500
  Set-Prop $toolOutput 'max_bytes' 20000

  # 5) Compactacao automatica ligada e sem poda de saidas antigas (prune quebra o cache)
  $compaction = Get-Obj $j 'compaction'
  Set-Prop $compaction 'auto' $true
  if (($compaction.PSObject.Properties.Name -contains 'prune') -and ($compaction.prune -eq $true)) { Set-Prop $compaction 'prune' $false }

  # 6) Trava de acoes sem volta: negadas mesmo com --auto (PowerShell, cmd e bash)
  $regras = @(
    '*git push*', '& *git* push*', '*git -* push*', '*git.exe push*',
    '*git reset*--hard*', '*git -* reset*--hard*', '& *git* reset*--hard*', '*git.exe reset*--hard*',
    '*git clean*', '*git -* clean*', '& *git* clean*', '*git.exe clean*',
    '*rm -*r*', '*rd */s*', '*rmdir */s*', '*del */s*', '*erase */s*', '*deltree*',
    '*remove-item *-rec*', '*ri *-rec*', '*rm *-rec*', '*del *-rec*', '*erase *-rec*', '*rmdir *-rec*', '*rd *-rec*',
    'vercel*', '* vercel*', '*vercel *', 'npx *vercel*', 'pnpm *vercel*', 'yarn *vercel*', 'bunx *vercel*',
    '*\vercel.cmd*', '*\vercel.exe*', '*\vercel.ps1*'
  )
  $perms = @()
  if ($j.PSObject.Properties.Name -contains 'permissions') {
    foreach ($p in @($j.permissions)) { if ($null -ne $p) { $perms += $p } }
  }
  foreach ($r in $regras) {
    $existe = $false
    foreach ($p in @($perms)) {
      if (([string]$p.action -eq 'shell') -and ([string]$p.resource -eq $r) -and ([string]$p.effect -eq 'deny')) { $existe = $true; break }
    }
    if (-not $existe) { $perms += [pscustomobject]@{ action = 'shell'; resource = $r; effect = 'deny' } }
  }
  Set-Prop $j 'permissions' $perms

  $novo = $j | ConvertTo-Json -Depth 100
  if ($novo -ne $bruto) {
    if (Test-Path $arq) {
      $bak = $arq + '.bak-openrouter-' + (Get-Date -Format 'yyyyMMdd-HHmmss')
      Copy-Item $arq $bak -Force
      Write-Host "[ok] Backup da configuracao anterior: $bak"
    }
    [IO.File]::WriteAllText($arq, $novo, (New-Object Text.UTF8Encoding $false))
  }

  Write-Host "[ok] Configuracao OpenRouter garantida em $arq"
  Write-Host '     modelo: DeepSeek V4.1 Flash 1214 direto via OpenRouter (sem intermediario local)'
  Write-Host '     roteamento: Fireworks (fireworks/spot/flex) principal, Cloudflare como fallback'
  Write-Host ("     padrao/build: $modeloLow | plan: $modeloHigh | compactacao: $CompactionModel")
  Write-Host '     tool_output: max_lines 500, max_bytes 20000'
  Write-Host '     compactacao automatica: ligada (prune desligado)'
  exit 0
} catch {
  Write-Host "[erro] Nao consegui ajustar o opencode.json: $($_.Exception.Message)"
  exit 1
}
