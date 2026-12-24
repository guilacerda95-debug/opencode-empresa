# Repo: instaladores do modo empresa (OpenCode + Claude Code) e variante jogos

## Intenção

Publicar no GitHub um repositório com os instaladores do `opencode-empresa` e das suas variantes (`opencode-jogos`), sem nenhuma chave de API, e com instalação também do modo empresa no Claude Code.

## Objetivos

- Instalador único na raiz (`instalar.bat`) com menu: Empresa (OpenCode + Claude Code) e Jogos (OpenCode).
- Empresa no OpenCode: mantém `opencode-empresa/instalar.bat`, agentes, painel e atalhos atuais.
- Empresa no Claude Code: copia agentes adaptados, `empresa-settings.json` sem segredo, `trocar-modelos.bat` e atalhos `claude-empresa`, `claude-deus`, `claude-modelos` para `~/bin`.
- Jogos: mantém `opencode-jogos/instalar.bat`, agentes, skills, painel e atalhos atuais.
- README em português com requisitos, instalação, uso, modelos e aviso sobre chaves.
- Nenhuma chave no repositório: `auth.json` e `~/.claude/settings.json` nunca são copiados; `.gitignore` cobre segredos, `.venv`, `__pycache__` e backups; varredura antes do commit.

## Fora de escopo

- Reescrever os instaladores existentes.
- Configurar gateway/proxy do Claude Code. O instalador usa o que já estiver em `~/.claude/settings.json`; o README explica `ANTHROPIC_BASE_URL`/`ANTHROPIC_AUTH_TOKEN`.
- Publicar segredos ou backups locais.

## Abordagens

1. **Escolhida: copiar os pacotes e adicionar `claude-code/` + `instalar.bat` raiz.** Mantém instaladores testados e adiciona a parte Claude Code isolada.
2. Refatorar tudo em um instalador único em Python: mais trabalho e mais risco de regressão.
3. Monorepo com gerenciador de pacotes: complexidade desnecessária para scripts `.bat`/`.ps1`.

## Desenho

```
README.md
.gitignore
instalar.bat
opencode-empresa/        (cópia limpa: sem __pycache__)
opencode-jogos/          (cópia limpa: sem __pycache__)
claude-code/
  agents/                (diretor, orquestrador, tech-lead, desenvolvedor, executor,
                          explorador, otimizador, code-review, design-review, qa)
  empresa-settings.json  (modelos free por padrão; sem chave)
  trocar-modelos.bat     (free | pago -> edita empresa-settings.json)
  atalhos/               (claude-empresa.cmd, claude-deus.cmd, claude-modelos.cmd)
  instalar-claude.ps1    (copia com backup, cria atalhos e PATH, painel/VENV opcional)
```

## Instalação

- `instalar.bat` pergunta o modo:
  - Empresa: chama `opencode-empresa\instalar.bat` e depois `claude-code\instalar-claude.ps1`.
  - Jogos: chama `opencode-jogos\instalar.bat`.
- O instalador do OpenCode continua pedindo a chave OpenRouter (opcional). A chave vai só para `~/.local/share/opencode/auth.json`.
- O instalador Claude Code não grava chave. Faz backup dos arquivos existentes em `~/.claude/agents` antes de sobrescrever. Copia `empresa-settings.json`, `trocar-modelos.bat` e atalhos. O painel é copiado para `~/.claude/painel-empresa` com `.venv` quando houver Python.

## Agentes Claude Code

- Adaptados do OpenCode: `diretor`, `orquestrador`, `tech-lead`, `code-review`, `desenvolvedor`, `executor`, `explorador`, `otimizador`, `design-review`, `qa`.
- Modelos: `opus` para diretor/orquestrador/tech-lead/code-review; `sonnet` para desenvolvedor/otimizador/design-review/qa; `haiku` para executor/explorador.
- `claude-empresa.cmd`: `claude --agent diretor --permission-mode auto --settings ~/.claude/empresa-settings.json`.
- `claude-deus.cmd`: `claude --agent orquestrador ...`.
- `claude-modelos.cmd`: chama `trocar-modelos.bat`.

## Verificação

- Teste do instalador OpenCode em `INSTALAR_TESTE=1 HOME_TESTE=<temp>`.
- Teste do instalador Claude Code com `-HomeAlvo <temp>`, conferindo agentes, settings, atalhos e backups.
- Varredura por segredos (`sk-or-`, `sk-ant-`, `sk-proj-`, `AIza`, `ANTHROPIC_AUTH_TOKEN`) no conteúdo rastreado.
- `git status` limpo e push para `github.com/guilacerda95-debug/opencode-empresa`.

## Publicação

- Repositório novo no GitHub via API com a credencial git já configurada.
- Público (ou privado se o usuário preferir). Sem chaves.
