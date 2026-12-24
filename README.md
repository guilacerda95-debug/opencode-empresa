# OpenCode Empresa + Jogos (instaladores para Windows)

Instaladores dos modos **empresa** e **jogos** do OpenCode, com o modo empresa também configurado para o **Claude Code**.

Nenhuma chave de API fica neste repositório. O instalador do OpenCode pergunta a chave da OpenRouter na sua máquina e grava apenas em `~/.local/share/opencode/auth.json`. O instalador do Claude Code não grava chave nenhuma.

## Conteúdo

```
instalar.bat              menu principal (Empresa, Jogos ou Tudo)
opencode-empresa/         modo empresa do OpenCode (Diretor, equipe, painel e atalhos)
opencode-jogos/           variante jogos do OpenCode (equipe, skills, painel e atalhos)
claude-code/              modo empresa para Claude Code (agentes, configuração e atalhos)
  agents/                 10 agentes adaptados para Claude Code
  empresa-settings.json   modelos free/pago e ajustes de contexto (sem chave)
  trocar-modelos.bat      troca modelos: free | pago
  atalhos/                claude-empresa, claude-deus, claude-modelos
  painel/                 telinha do modo empresa no Claude Code
  instalar-claude.ps1     instalador do lado Claude Code
docs/                     desenho e plano de implementação
```

## Requisitos

- Windows 10/11.
- OpenCode: o instalador baixa o pacote oficial do Windows se não encontrar.
- Python 3 (opcional): necessário só para a telinha (o instalador tenta instalar pelo winget).
- Claude Code (opcional): instale e autentique antes de usar os atalhos `claude-*`.
- Conta na OpenRouter com créditos para o OpenCode: https://openrouter.ai/settings/keys

## Instalar

1. Extraia o repositório inteiro (não rode de dentro do ZIP).
2. Dê duplo clique em `instalar.bat`.
3. Escolha:
   - `1` Empresa: instala o OpenCode (modo empresa) e o Claude Code (modo empresa).
   - `2` Jogos: instala o OpenCode (modo jogos).
   - `3` Tudo: os dois.

Também dá para chamar direto: `instalar.bat empresa`, `instalar.bat jogos` ou `instalar.bat tudo`.

Para o OpenCode, o instalador pede a chave da OpenRouter (começa com `sk-or-`). Pode deixar vazio para configurar depois com `/connect` no OpenCode. A chave é gravada localmente em `%USERPROFILE%\.local\share\opencode\auth.json` e nunca vai para este repositório.

Depois de instalar, feche e abra um terminal novo.

## Atalhos

OpenCode:

- `opencode-empresa`: Diretor + equipe + painel.
- `opencode-deus`: Orquestrador + equipe menor, sem painel.
- `opencode-modelos openrouter`: reaplica o modelo nos agentes.
- Modo jogos: `opencode-jogos`, `opencode-brainstorm`, `criar-jogo`.

Claude Code:

- `claude-empresa`: Diretor + equipe + painel.
- `claude-deus`: Orquestrador + equipe menor.
- `claude-modelos free` ou `claude-modelos pago`: troca o conjunto de modelos.

## Modelos

OpenCode: todos os agentes usam `deepseek/deepseek-v4.1-flash-1214` via OpenRouter, variando o nível de raciocínio (`high`, `low`, `none`). Roteamento na OpenRouter: Fireworks (`fireworks/spot/flex`) como principal e Cloudflare como fallback.

Claude Code: os agentes usam os aliases `opus`, `sonnet` e `haiku`, mapeados em `%USERPROFILE%\.claude\empresa-settings.json`:

- `free` (padrão): modelos gratuitos da OpenRouter (`nvidia/nemotron-3-ultra-550b-a55b:free`, `z-ai/glm-5.3:free`, `nvidia/nemotron-3.5-lightning:free`).
- `pago`: `deepseek/deepseek-v4-pro`, `qwen/qwen3-coder-next`, `deepseek/deepseek-v4-flash`.

O Claude Code precisa de um gateway compatível com a API Anthropic configurado no seu `%USERPROFILE%\.claude\settings.json`, por exemplo com `ANTHROPIC_BASE_URL` e `ANTHROPIC_AUTH_TOKEN` apontando para o seu gateway/provedor. Esse arquivo é local, não é copiado nem sobrescrito por este repositório, e não deve ser commitado.

Exemplo de configuração local (não use chave real em arquivo versionado):

```json
{
  "env": {
    "ANTHROPIC_BASE_URL": "https://seu-gateway-compativel-com-anthropic",
    "ANTHROPIC_AUTH_TOKEN": "<sua-chave-local>"
  }
}
```

## O que o instalador do Claude Code faz

- Faz backup dos arquivos existentes em `%USERPROFILE%\.claude\backups\instalador-claude-<data>`.
- Copia 10 agentes para `%USERPROFILE%\.claude\agents`: `diretor`, `orquestrador`, `tech-lead`, `code-review`, `desenvolvedor`, `executor`, `explorador`, `otimizador`, `design-review`, `qa`.
- Copia `empresa-settings.json` e `trocar-modelos.bat` para `%USERPROFILE%\.claude`.
- Copia os atalhos para `%USERPROFILE%\bin` e adiciona essa pasta ao PATH do usuário.
- Copia o painel para `%USERPROFILE%\.claude\painel-empresa` e cria a `.venv` com `pywebview` quando há Python.
- Não grava nenhuma chave de API.

## Teste sem mexer no PC

```bat
set INSTALAR_TESTE=1
set HOME_TESTE=C:\temp\teste-opencode
instalar.bat empresa
```

No modo de teste o instalador não altera o PATH real nem grava chaves de verdade.

## Segurança

- Nunca commite `auth.json`, `.env`, `settings.json` local, `.venv`, backups ou logs.
- O `.gitignore` cobre esses arquivos.
- Antes de publicar, rode uma varredura por `sk-or-`, `sk-ant-`, `sk-proj-`, `AIza` e tokens locais.

## Licenças de terceiros

- `opencode-jogos/LICENCAS.md` e `opencode-jogos/LICENCAS/` trazem os avisos das skills de terceiros.
- `opencode-empresa/painel/ativos/moveis/LICENCA-Kenney.txt` traz a licença dos modelos 3D (Kenney).
- `opencode-empresa/painel/ativos/vendor/` inclui Three.js e loaders com seus avisos originais.
