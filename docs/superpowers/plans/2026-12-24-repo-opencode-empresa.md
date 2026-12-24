# Repo OpenCode Empresa + Claude Code Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Publicar um repositório público com os instaladores do `opencode-empresa`, da variante `opencode-jogos` e do modo empresa no Claude Code, sem nenhuma chave de API.

**Architecture:** Copiar os pacotes existentes testados (`opencode-empresa` e `opencode-jogos`) para um repo limpo, adicionar `claude-code/` com agentes adaptados, configuração sem segredo, atalhos e instalador PowerShell, e um `instalar.bat` raiz com menu. Testar em pasta temporária e publicar via API do GitHub.

**Tech Stack:** Windows Batch, PowerShell, Python (painel opcional), Git, GitHub REST API.

**Spec:** `docs/superpowers/specs/2026-12-24-repo-opencode-empresa-design.md`

## Global Constraints

- Nenhuma chave de API no repositório.
- `auth.json` e `~/.claude/settings.json` locais nunca são copiados.
- Backups antes de sobrescrever configurações do usuário.
- Repositório público em `github.com/guilacerda95-debug/opencode-empresa`.

## Review Focus

- `instalar.bat` raiz propagando `INSTALAR_TESTE=1` e `HOME_TESTE` sem tocar no usuário real.
- `instalar-claude.ps1` com `-HomeAlvo` temporário sem alterar o PATH real.
- Instalador do OpenCode mantendo a chave apenas em `auth.json` fora do repo.
- Varredura de segredos antes do primeiro commit.
- Push autenticado usando credencial git existente, sem gravar token no `.git/config`.

---

### Task 1: Montar o conteúdo do repositório

**Files:**
- Create: repositório `C:\Users\Guilherme\OneDrive\Documentos\opencode-empresa`
- Create: `instalar.bat`, `.gitignore`, `README.md`
- Create: `claude-code/instalar-claude.ps1`, `claude-code/agents/explorador.md`, `claude-code/agents/otimizador.md`
- Copy: `opencode-empresa/`, `opencode-jogos/`, `claude-code/agents` (8 arquivos), `claude-code/painel/`, `claude-code/empresa-settings.json`, `claude-code/trocar-modelos.bat`, `claude-code/atalhos/`

- [x] **Step 1:** Copiar pacotes existentes sem `__pycache__`, `.venv` ou backups.
- [x] **Step 2:** Criar o instalador raiz, o instalador Claude Code, os dois agentes que faltavam e a documentação.
- [ ] **Step 3:** Testar os instaladores em pasta temporária.
- [ ] **Step 4:** Varrer segredos e commitar.

### Task 2: Publicar no GitHub

**Files:**
- Create: repositório remoto `guilacerda95-debug/opencode-empresa` (público)

- [ ] **Step 1:** Criar o repositório remoto via API do GitHub com a credencial git existente.
- [ ] **Step 2:** Adicionar `origin`, fazer push da branch `main` e conferir a URL pública.
