"""Painel do modo empresa: janelinha que mostra o diretor, as equipes e o que cada agente faz.
So le os registros que o Claude Code grava em ~/.claude (nao gasta tokens e nao altera nada).
E um programa proprio (janela do Windows via pywebview, instalado na .venv desta pasta), nao abre navegador.
Uso: .venv\\Scripts\\pythonw painel.pyw   abre a janela (uma so, mesmo com varios claude-empresa)
     python painel.pyw --servidor       so o servidor, sem janela (para testar)"""
import base64, ctypes, hashlib, json, os, re, secrets, sys, threading, time, urllib.error, urllib.request, winreg
from ctypes import wintypes
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

AQUI = Path(__file__).resolve().parent
CLAUDE = Path.home() / '.claude'
PORTA = int(os.environ.get('PAINEL_PORTA') or 4787)    # outra porta so para teste
DADOS = Path(os.environ.get('LOCALAPPDATA', Path.home())) / 'claude-empresa-painel'
JANELA = DADOS / 'janela.json'     # tamanho e posicao
LIMITES = DADOS / 'limites.json'   # gravado pela barra de status (status.py) com os limites da assinatura
PRINTS = Path.home() / 'claude-prints'     # pasta padrao dos prints dos agentes
IMAGEM = {'.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp', '.gif': 'image/gif'}
VOZ = False     # botao de microfone (/voice do Claude Code; precisa de login no claude.ai)
TOKEN = secrets.token_urlsafe(24)  # so a pagina do painel conhece: bloqueia envio vindo de outro site
SEM_NOVIDADE = 300      # segundos sem nenhum registro novo para avisar
ESPERA_ABRIR = 180      # tempo para o claude-empresa aparecer depois que a janela abre
ESPERA_FECHAR = 8       # depois que o ultimo claude-empresa fecha, a janela fecha junto

PAPEIS = {'diretor': 'Diretor', 'tech-lead': 'Tech Lead', 'desenvolvedor': 'Desenvolvedor', 'executor': 'Executor',
          'design-review': 'Design Review', 'qa': 'QA', 'code-review': 'Code Review'}


def curto(t, n=160):
    t = ' '.join(str(t or '').split())
    return t if len(t) <= n else t[:n - 1] + '…'


def nome_modelo(m):
    r = re.search(r'opus|sonnet|haiku|fable', m or '')
    return r.group(0).capitalize() if r else ''


COMANDOS = [(r'\b(npm|pnpm|yarn|bun)\s+(run\s+)?build|build\.py|vite build|tsc\b', 'Rodando o build'),
            (r'\b(npm|pnpm|yarn|bun)\s+(run\s+)?(test|vitest|jest)|pytest|playwright test', 'Rodando os testes'),
            (r'\b(npm|pnpm|yarn|bun)\s+(run\s+)?(dev|start|preview)|http\.server', 'Subindo o servidor local'),
            (r'\b(npm|pnpm|yarn|bun)\s+(i|install|add)\b|pip install', 'Instalando dependências'),
            (r'\bgit\s+(status|diff|log|show)', 'Conferindo as mudanças no git'), (r'\bgit\s+commit', 'Fazendo commit'),
            (r'\bgit\s+push', 'Subindo o código (git push)'), (r'screenshot|playwright|chromium', 'Tirando print da tela'),
            (r'\b(ls|dir|Get-ChildItem|find)\b', 'Olhando as pastas'), (r'\b(cat|head|tail|Get-Content|sed -n)\b', 'Lendo um arquivo'),
            (r'\b(grep|rg|Select-String)\b', 'Procurando no código'), (r'\b(python|py|node)\b', 'Rodando um script')]


def comando(c):
    """Frase simples para um comando sem descricao."""
    return next((frase for padrao, frase in COMANDOS if re.search(padrao, c, re.I)), 'Rodando um comando')


def detalhe(nome, i):
    """O texto tecnico inteiro, para quem abrir o card."""
    for k in ('command', 'file_path', 'notebook_path', 'pattern', 'url', 'query', 'prompt', 'message', 'skill'):
        if i.get(k): return str(i[k])[:2000]
    return ''


def acao(nome, i):
    """Traduz o uso de uma ferramenta para uma frase simples."""
    arq = os.path.basename(str(i.get('file_path') or i.get('notebook_path') or '').replace('\\', '/'))
    papel = PAPEIS.get(i.get('subagent_type'), i.get('subagent_type') or 'um agente')
    if nome == 'Read': return f'Lendo {arq}'
    if nome in ('Edit', 'NotebookEdit'): return f'Editando {arq}'
    if nome == 'Write': return f'Escrevendo {arq}'
    if nome in ('Grep', 'Glob'): return curto(f"Procurando {i.get('pattern', '')}", 90)
    if nome in ('Bash', 'PowerShell'): return curto(i.get('description') or comando(str(i.get('command') or '')), 140)
    if nome in ('Agent', 'Task'): return curto(f"Passando para {papel}: {i.get('description', '')}", 140)
    if nome == 'SendMessage': return curto(f"Mandando recado: {i.get('summary') or ''}", 140)
    if nome == 'SubagentHandback': return 'Entregando o resultado'
    if nome == 'Skill': return f"Usando a skill {i.get('skill', '')}"
    if nome == 'TaskStop': return 'Parando uma tarefa'
    if nome in ('WebSearch', 'WebFetch'): return 'Pesquisando na internet'
    if nome == 'ToolSearch': return 'Escolhendo ferramentas'
    if nome == 'AskUserQuestion': return 'Perguntando para você no terminal'
    return curto('Usando ' + nome.split('__')[-1].replace('_', ' '), 90)


def hora(iso):
    try: return datetime.fromisoformat(iso.replace('Z', '+00:00')).timestamp()
    except Exception: return 0


class Registro:
    """Le um .jsonl aos poucos: cada chamada pega so o que entrou de novo."""
    def __init__(self, arq):
        self.arq, self.pos, self.resto = arq, 0, b''
        self.inicio = self.ultimo = 0
        self.modelo = self.pedido = self.fala = ''
        self.acoes, self.pendentes, self.entregou, self.encerrou = [], {}, False, False
        self.parou_agindo = False
        self.imagens = []      # (hora, caminho) dos prints que o agente abriu
        self.intencoes = []    # o que o agente disse que ia fazer e por que (frases que ele mesmo escreveu)

    def intencao(self, t, frase):
        frase = curto(str(frase or '').strip().split('\n\n')[0], 240)
        if not frase or (self.intencoes and self.intencoes[-1]['texto'] == frase): return
        self.intencoes.append({'hora': t, 'texto': frase}); del self.intencoes[:-10]

    def ler(self):
        try:
            tam = self.arq.stat().st_size
            if tam < self.pos: self.__init__(self.arq)
            if tam == self.pos: return
            with open(self.arq, 'rb') as f:
                f.seek(self.pos); dados = f.read()
        except OSError: return
        self.pos += len(dados)
        linhas = (self.resto + dados).split(b'\n')
        self.resto = linhas.pop()
        for l in linhas:
            if b'"type":"assistant"' not in l and b'"type":"user"' not in l: continue
            try: self.evento(json.loads(l))
            except (ValueError, KeyError, TypeError, AttributeError): continue

    def evento(self, e):
        tipo = e.get('type')
        if tipo not in ('assistant', 'user'): return
        t = hora(e.get('timestamp') or '')
        if t:
            self.inicio = self.inicio or t
            self.ultimo = max(self.ultimo, t)
        m = e.get('message') or {}
        c = m.get('content')
        if tipo == 'user':
            blocos = c if isinstance(c, list) else [{'type': 'text', 'text': c}]
            for b in blocos:
                if b.get('type') == 'tool_result': self.pendentes.pop(b.get('tool_use_id'), None)
                elif b.get('type') == 'text' and not e.get('isMeta'):
                    txt = str(b.get('text') or '')
                    if txt.startswith('[Request interrupted'): self.pendentes.clear()
                    elif not txt.lstrip().startswith('<') and not txt.startswith('Another Claude session'):
                        self.pedido = self.pedido or txt
                        self.entregou = self.encerrou = False
            return
        if nome_modelo(m.get('model')): self.modelo = nome_modelo(m['model'])
        self.encerrou = m.get('stop_reason') == 'end_turn'      # terminou de falar: livre
        for b in c or []:
            if b.get('type') == 'tool_use':
                self.pendentes[b.get('id')] = b.get('name')
                self.entregou = b.get('name') == 'SubagentHandback'
                self.parou_agindo = True
                self.acoes.append({'hora': t, 'texto': acao(b.get('name') or '', b.get('input') or {}),
                                   'detalhe': detalhe(b.get('name') or '', b.get('input') or {})})
                i, nome = b.get('input') or {}, b.get('name')
                if nome in ('Bash', 'PowerShell') and i.get('description'): self.intencao(t, i['description'])
                elif nome == 'TodoWrite':
                    for todo in i.get('todos') or []:
                        if isinstance(todo, dict) and todo.get('status') == 'in_progress': self.intencao(t, todo.get('activeForm') or todo.get('content'))
                elif nome == 'TaskCreate' or (nome == 'TaskUpdate' and i.get('status') in (None, 'in_progress')):
                    self.intencao(t, i.get('activeForm') or i.get('subject'))
                arq = str((b.get('input') or {}).get('file_path') or '')
                if b.get('name') == 'Read' and Path(arq).suffix.lower() in IMAGEM:
                    self.imagens.append((t, arq)); del self.imagens[:-30]
                del self.acoes[:-10]
            elif b.get('type') == 'text' and (b.get('text') or '').strip():
                self.fala = str(b['text']).strip()[:3000]
                self.intencao(t, b['text'])
                self.parou_agindo = False


class Conversa:
    """Mensagens do Kevin e respostas em texto do diretor (sem chamadas de ferramenta), lidas aos poucos do .jsonl."""
    def __init__(self, arq):
        self.arq, self.pos, self.resto, self.msgs = arq, 0, b'', []

    def ler(self):
        try:
            tam = self.arq.stat().st_size
            if tam < self.pos: self.__init__(self.arq)
            if tam == self.pos: return
            with open(self.arq, 'rb') as f:
                f.seek(self.pos); dados = f.read()
        except OSError: return
        self.pos += len(dados)
        linhas = (self.resto + dados).split(b'\n')
        self.resto = linhas.pop()
        for l in linhas:
            if b'"type":"assistant"' not in l and b'"type":"user"' not in l: continue
            try: self.evento(json.loads(l))
            except (ValueError, KeyError, TypeError, AttributeError): continue
        del self.msgs[:-300]

    def evento(self, e):
        tipo = e.get('type')
        if tipo not in ('assistant', 'user') or e.get('isMeta') or e.get('isSidechain'): return
        c = (e.get('message') or {}).get('content')
        for b in c if isinstance(c, list) else [{'type': 'text', 'text': c}]:
            if not isinstance(b, dict) or b.get('type') != 'text': continue
            txt = str(b.get('text') or '').strip()
            if not txt: continue
            if tipo == 'user' and (txt.startswith('<') or txt.startswith('[Request interrupted') or txt.startswith('Another Claude session')): continue
            self.msgs.append({'quem': 'kevin' if tipo == 'user' else 'diretor', 'hora': hora(e.get('timestamp') or ''), 'texto': txt[:6000]})


conversas = {}


def conversa(sessao):
    achou = next((CLAUDE / 'projects').glob(f"*/{sessao}.jsonl"), None)
    if not achou: return []
    c = conversas.get(achou) or conversas.setdefault(achou, Conversa(achou))
    c.ler()
    return c.msgs[-150:]


regs, trava = {}, threading.Lock()


def registro(arq):
    r = regs.get(arq) or regs.setdefault(arq, Registro(arq))
    r.ler()
    return r


def ler_json(arq):
    try: return json.loads(arq.read_text(encoding='utf-8'))
    except (OSError, ValueError): return None


def vivo(pid):
    k = ctypes.windll.kernel32
    h = k.OpenProcess(0x1000, False, int(pid))
    if not h: return False
    cod = ctypes.c_ulong()
    ok = k.GetExitCodeProcess(h, ctypes.byref(cod))
    k.CloseHandle(h)
    return bool(ok) and cod.value == 259


def sessoes():
    s = []
    for a in (CLAUDE / 'sessions').glob('*.json'):
        d = ler_json(a)
        if d and d.get('agent') == 'diretor' and d.get('sessionId') and vivo(d.get('pid', 0)): s.append(d)
    return sorted(s, key=lambda d: d.get('startedAt', 0))


def ficha(r, papel, tarefa, modelo=''):
    return {'papel': PAPEIS.get(papel, papel), 'tipo': papel, 'modelo': r.modelo or nome_modelo(modelo), 'tarefa': str(tarefa or '')[:500],
            'pedido': str(r.pedido or '').strip()[:6000], 'agora': r.acoes[-1]['texto'] if r.acoes else 'Começando',
            'acoes': r.acoes[::-1][:8], 'inicio': r.inicio, 'ultimo': r.ultimo,
            'demanda': ' + '.join(f'D{n}' for n in demandas_em(tarefa, r.pedido)),
            'intencao': r.intencoes[-1]['texto'] if r.intencoes else '', 'intencoes': r.intencoes[::-1]}


def montar_sessao(s, prints):
    achou = next((CLAUDE / 'projects').glob(f"*/{s['sessionId']}.jsonl"), None)
    saida = {'id': s['sessionId'], 'projeto': os.path.basename(s.get('cwd', '').rstrip('\\/')) or s.get('cwd', ''), 'equipes': []}
    if not achou:
        saida['diretor'] = {**ficha(Registro(Path('-')), 'diretor', '', 'opus'), 'estado': 'livre', 'agora': 'Livre. Pode pedir.'}
        return saida
    rd = registro(achou)
    prints += [(t, a, 'Diretor') for t, a in rd.imagens]
    d = ficha(rd, 'diretor', '', 'opus')
    st = s.get('status')
    if st == 'waiting': d.update(estado='atencao', agora='Esperando você responder no terminal')
    elif st in ('busy', 'shell') and not rd.encerrou: d['estado'] = 'trabalhando'      # com equipe na rua o status segue busy
    else: d.update(estado='livre', agora='Livre. Pode pedir.')
    d['fala'] = rd.fala
    d['pedido'] = d['demanda'] = ''
    saida['diretor'] = d

    agentes = {}
    for m in (achou.with_suffix('') / 'subagents').glob('agent-*.meta.json'):
        meta = ler_json(m)
        if not meta: continue
        r = registro(m.with_name(m.name.replace('.meta.json', '.jsonl')))
        a = ficha(r, meta.get('agentType') or 'agente', meta.get('description'), meta.get('model'))
        prints += [(t, i, a['papel']) for t, i in r.imagens]
        a.update(id=m.name[6:-10], pai=meta.get('parentAgentId'), nivel=meta.get('spawnDepth', 1))
        a['inicio'] = a['inicio'] or m.stat().st_mtime
        a['ultimo'] = a['ultimo'] or a['inicio']
        a['_pendentes'] = set(r.pendentes.values())
        if meta.get('finished') and not r.entregou and r.parou_agindo and d['estado'] == 'trabalhando':
            a.update(estado='parado', agora='Pausou no limite de passos. O diretor está vendo')
        elif meta.get('finished') or r.entregou: a.update(estado='pronto', agora='Entregou')
        elif a['ultimo'] < s.get('startedAt', 0) / 1000: a.update(estado='parado', agora='Interrompido quando o Claude fechou')
        else: a['estado'] = 'trabalhando'
        agentes[a['id']] = a
    agora = time.time()
    for a in sorted(agentes.values(), key=lambda x: -x['nivel']):     # do mais fundo para cima: o filho decide antes do pai
        filhos = [f for f in agentes.values() if f['pai'] == a['id'] and f['estado'] in ('trabalhando', 'esperando', 'atencao')]
        if a['estado'] == 'pronto' and filhos:      # lider que encerrou o turno mas tem gente rodando: a equipe fica, ele volta quando o filho entregar
            a.update(estado='esperando', agora='Esperando ' + ', '.join(dict.fromkeys('o ' + f['papel'] for f in filhos)))
        elif a['estado'] == 'trabalhando':
            if filhos and a['_pendentes'] <= {'Agent', 'Task'}:
                a.update(estado='esperando', agora='Esperando ' + ', '.join(dict.fromkeys('o ' + f['papel'] for f in filhos)))
            elif agora - a['ultimo'] > SEM_NOVIDADE:
                a['estado'] = 'atencao'
                a['agora'] += f" (sem novidade há {int((agora - a['ultimo']) // 60)} min)"
    for a in agentes.values(): del a['_pendentes']
    for a in sorted(agentes.values(), key=lambda x: x['nivel']):     # quem nao cita D<n> herda do chefe
        if not a['demanda'] and a['pai'] in agentes: a['demanda'] = agentes[a['pai']]['demanda']

    n = 0
    for chefe in sorted((a for a in agentes.values() if not a['pai'] or a['pai'] not in agentes), key=lambda a: a['inicio']):
        membros, fila = [], [chefe['id']]
        while fila:
            p = fila.pop(0)
            for f in sorted((x for x in agentes.values() if x['pai'] == p), key=lambda x: x['inicio']):
                membros.append(f); fila.append(f['id'])
        lidera = chefe['tipo'] == 'tech-lead'
        n += lidera
        saida['equipes'].append({'nome': f'Equipe {n}' if lidera else 'Pedido rápido', 'titulo': chefe['tarefa'],
                                 'pronta': chefe['estado'] == 'pronto', 'chefe': chefe, 'membros': membros})
    return saida


imagens = {}     # id -> caminho: /img so entrega o que esta nesta lista


def lista_prints(vistos, pasta=True):
    """Imagens que os agentes abriram (Read) + as da pasta claude-prints, mais novas primeiro."""
    achados = {}
    for t, arq, quem in vistos: achados[os.path.normcase(arq)] = (t, arq, quem)
    try:
        for f in (PRINTS.rglob('*') if pasta else ()):
            if f.suffix.lower() in IMAGEM and 'colados' not in f.relative_to(PRINTS).parts[:-1]: achados.setdefault(os.path.normcase(str(f)), (f.stat().st_mtime, str(f), ''))
    except OSError: pass
    saida = []
    for t, arq, quem in sorted(achados.values(), key=lambda x: -x[0]):
        if len(saida) >= 24: break
        if not os.path.isfile(arq): continue
        i = hashlib.sha1(os.path.normcase(arq).encode()).hexdigest()[:12]
        imagens[i] = arq
        saida.append({'id': i, 'nome': os.path.basename(arq), 'hora': t or os.path.getmtime(arq), 'agente': quem})
    return saida


def estado():
    with trava:
        vistos = []
        s = [montar_sessao(x, vistos) for x in sessoes()]
        return {'agora': time.time(), 'sessoes': s, 'prints': lista_prints(vistos)}


# ---- Historico das demandas: quadro.md + D<n>.md + transcricoes do diretor e das equipes
FERRAMENTAS = (b'"name":"Agent"', b'"name":"Task"', b'"name":"SendMessage"', b'"name":"SubagentHandback"',
               b'"name":"Edit"', b'"name":"Write"', b'"name":"NotebookEdit"', b'"name":"Read"')
USADAS = ('Agent', 'Task', 'SendMessage', 'SubagentHandback', 'Edit', 'Write', 'NotebookEdit', 'Read')
DEMANDA = re.compile(r'\bD(\d{1,4})\b')


def demandas_em(*textos):
    """Numeros D<n> citados no primeiro texto que tiver algum (olha so o comeco)."""
    for t in textos:
        achou = list(dict.fromkeys(int(n) for n in DEMANDA.findall(str(t or '')[:300])))
        if achou: return achou
    return []


class Transcricao:
    """Le aos poucos so o que o historico usa: chamadas de agente, recados, relatos, edicoes e prints."""
    def __init__(self, arq):
        self.arq, self.pos, self.resto = arq, 0, b''
        self.usos, self.ultimo_texto = {}, ('', 0)

    def ler(self):
        try:
            tam = self.arq.stat().st_size
            if tam < self.pos: self.__init__(self.arq)
            if tam == self.pos: return self
            with open(self.arq, 'rb') as f:
                f.seek(self.pos); dados = f.read()
        except OSError: return self
        self.pos += len(dados)
        linhas = (self.resto + dados).split(b'\n')
        self.resto = linhas.pop()
        for l in linhas:
            if b'"type":"assistant"' not in l: continue
            tem_uso = b'"tool_use"' in l and any(n in l for n in FERRAMENTAS)
            if not tem_uso and b'"type":"text"' not in l: continue
            try: e = json.loads(l)
            except ValueError: continue
            t = hora(e.get('timestamp') or '')
            for b in (e.get('message') or {}).get('content') or []:
                if not isinstance(b, dict): continue
                if b.get('type') == 'tool_use':
                    i, nome = b.get('input') or {}, b.get('name')
                    if nome not in USADAS: continue
                    if nome == 'Read' and Path(str(i.get('file_path') or '')).suffix.lower() not in IMAGEM: continue
                    velho = self.usos.get(b.get('id'))       # a mesma chamada aparece repetida no registro
                    if velho: velho['hora'] = velho['hora'] or t
                    else: self.usos[b.get('id')] = {'nome': nome, 'hora': t, 'input': i}
                elif b.get('type') == 'text' and (b.get('text') or '').strip():
                    self.ultimo_texto = (b['text'], t)
        return self


transcricoes, cabecas, trava_hist = {}, {}, threading.Lock()


def transcricao(arq):
    return (transcricoes.get(arq) or transcricoes.setdefault(arq, Transcricao(arq))).ler()


def cabeca(arq):
    """(e sessao do diretor?, cwd), lidos do comeco do arquivo; o comeco nao muda, entao fica guardado."""
    if arq not in cabecas:
        try:
            with open(arq, 'rb') as f: ini = f.read(65536)
        except OSError: return False, ''
        achou = re.search(rb'"cwd":("(?:[^"\\]|\\.)*")', ini)
        try: cwd = json.loads(achou.group(1)) if achou else ''
        except ValueError: cwd = ''
        if not cwd and len(ini) < 65536: return False, ''      # arquivo ainda comecando: tenta de novo depois
        cabecas[arq] = (b'"agentSetting":"diretor"' in ini[:8192], cwd)
    return cabecas[arq]


def tem_quadro(cwd):
    return (Path(cwd) / 'memoria' / 'empresa' / 'quadro.md').is_file()


def projetos_empresa():
    """Projetos com sessoes do diretor e quadro em memoria/empresa."""
    achados = {}
    for pasta in (CLAUDE / 'projects').glob('*'):
        for arq in pasta.glob('*.jsonl'):
            diretor, cwd = cabeca(arq)
            if diretor and cwd and tem_quadro(cwd): achados.setdefault(cwd, []).append(arq)
    for s in sessoes():
        cwd = s.get('cwd') or ''
        if cwd and cwd not in achados and tem_quadro(cwd): achados[cwd] = []
    return {hashlib.sha1(os.path.normcase(c).encode()).hexdigest()[:10]: (c, arqs) for c, arqs in achados.items()}


def ler_quadro(cwd):
    """Linhas D<n> da tabela do quadro.md: pedido, responsavel, area, situacao."""
    try: texto = (Path(cwd) / 'memoria' / 'empresa' / 'quadro.md').read_text(encoding='utf-8', errors='replace')
    except OSError: return {}
    colunas, linhas = [], {}
    for l in texto.splitlines():
        if not l.strip().startswith('|'): continue
        cel = [c.strip() for c in l.strip().strip('|').split('|')]
        if not colunas and any(c.lower().startswith('pedido') for c in cel):
            colunas = [c.lower() for c in cel]; continue
        m = re.fullmatch(r'D(\d+)', cel[0]) if cel else None
        if not m or not colunas: continue

        def campo(*nomes):
            return next((cel[i] for i, c in enumerate(colunas) if i < len(cel) and any(c.startswith(n) for n in nomes)), '')
        linhas[int(m.group(1))] = {'pedido': campo('pedido').strip('"“” '), 'responsavel': campo('respons'),
                                   'area': campo('área', 'area', 'arquivo'), 'situacao': campo('situa')}
    return linhas


def ler_andamento(cwd, n):
    try: return (Path(cwd) / 'memoria' / 'empresa' / f'D{n}.md').read_text(encoding='utf-8', errors='replace')
    except OSError: return ''


def titulo_md(andamento, d):
    m = re.search(r'^#\s+(.+)$', andamento, re.M)
    return re.sub(rf'^D{d}\s*[-–:—]?\s*', '', m.group(1)).strip() if m else ''


def pedido_md(andamento):
    m = re.search(r'Pedido do Kevin:\s*(.+)', andamento)
    return m.group(1).strip() if m else ''


def pendencias(andamento, situacao):
    """Secoes do D<n>.md sobre pendencias e proximo passo; senao o 'Falta' do quadro."""
    partes, pegar = [], False
    for l in andamento.splitlines():
        if l.startswith('#'):
            pegar = bool(re.search(r'pend|n[aã]o testad|falta|pr[oó]ximo', l, re.I))
            if pegar: partes.append(l.lstrip('# ').strip() + ':')
        elif pegar and l.strip(): partes.append(l)
    achou = re.search(r'falta|pend', situacao, re.I)
    if not partes and achou: partes.append(situacao[achou.start():])
    return '\n'.join(partes)


def eventos_projeto(arqs):
    """Junta as transcricoes das sessoes do diretor e das equipes, ligando cada coisa a uma demanda D<n>."""
    linha, arquivos, prints, titulos = [], {}, [], {}
    for arq in arqs:
        metas = {}
        for m in (arq.with_suffix('') / 'subagents').glob('agent-*.meta.json'):
            meta = ler_json(m)
            if meta: metas[m.name[6:-10]] = (meta, m.with_name(m.name.replace('.meta.json', '.jsonl')))
        trans = {'': transcricao(arq), **{i: transcricao(j) for i, (_, j) in metas.items()}}
        usos = {k: u for t in trans.values() for k, u in t.usos.items()}
        por_uso = {meta.get('toolUseId'): i for i, (meta, _) in metas.items()}
        agentes = {'': {'papel': 'Diretor', 'ds': [], 'pai': None}}
        falta = list(metas)
        while falta:            # do diretor para baixo: quem nao cita D<n> herda a demanda do pai
            prox = []
            for i in falta:
                meta = metas[i][0]
                pai = meta.get('parentAgentId') or ''
                if pai not in agentes and pai in metas: prox.append(i); continue
                uso = usos.get(meta.get('toolUseId')) or {}
                ds = demandas_em(meta.get('description'), (uso.get('input') or {}).get('prompt')) or agentes.get(pai, agentes[''])['ds']
                agentes[i] = {'papel': PAPEIS.get(meta.get('agentType'), meta.get('agentType') or 'Agente'), 'ds': ds,
                              'pai': pai, 'fim': meta.get('finished')}
            if len(prox) == len(falta): break
            falta = prox
        for quem, t in trans.items():
            a = agentes.get(quem)
            if not a: continue
            chefe = agentes.get(a.get('pai') or '', agentes[''])['papel']
            entregou = False
            for uid, u in t.usos.items():
                i, nome = u['input'], u['nome']
                if nome in ('Agent', 'Task'):
                    filho = agentes.get(por_uso.get(uid)) or {}
                    ds = filho.get('ds') or demandas_em(i.get('description'), i.get('prompt')) or a['ds']
                    para = filho.get('papel') or PAPEIS.get(i.get('subagent_type'), i.get('subagent_type') or 'Agente')
                    for d in ds:
                        linha.append((d, u['hora'], a['papel'], para, 'pedido', str(i.get('prompt') or ''), arq.stem))
                        if quem == '' and d not in titulos: titulos[d] = re.sub(r'^\s*(D\d+\W*)+', '', str(i.get('description') or ''))
                elif nome == 'SendMessage':
                    alvo = agentes.get(str(i.get('to') or i.get('recipient') or '')) or {}
                    texto = str(i.get('message') or i.get('content') or '')
                    ds = demandas_em(i.get('summary'), texto) or alvo.get('ds') or a['ds']
                    for d in ds: linha.append((d, u['hora'], a['papel'], alvo.get('papel') or str(i.get('to') or ''), 'recado', texto, arq.stem))
                elif nome == 'SubagentHandback':
                    entregou = True
                    for d in a['ds']: linha.append((d, u['hora'], a['papel'], chefe, 'relato', str(i.get('message') or ''), arq.stem))
                elif nome == 'Read':
                    for d in a['ds']: prints.append((d, u['hora'], str(i.get('file_path')), a['papel'], arq.stem))
                elif quem:      # edicoes so das equipes (o diretor so anota o quadro)
                    caminho = str(i.get('file_path') or i.get('notebook_path') or '')
                    for d in a['ds']:
                        c = arquivos.setdefault((d, os.path.normcase(caminho)), {'caminho': caminho, 'agentes': [], 'vezes': 0, 'sessoes': set()})
                        c['vezes'] += 1
                        c['sessoes'].add(arq.stem)
                        if a['papel'] not in c['agentes']: c['agentes'].append(a['papel'])
            if quem and not entregou and a.get('fim') and t.ultimo_texto[0]:    # agente que terminou sem SubagentHandback
                for d in a['ds']: linha.append((d, t.ultimo_texto[1], a['papel'], chefe, 'relato', t.ultimo_texto[0], arq.stem))
    return linha, arquivos, prints, titulos


def sessoes_da(linha, d, pedido):
    """Sessoes em que o D<n> e o do quadro atual: o pedido do Kevin aparece no prompt ou recado.
    Evita misturar um D3 antigo (quadro de outra epoca) com o D3 de agora. Sem pista: vale tudo."""
    norm = lambda x: re.sub(r'\W+', '', str(x).lower())
    trecho = norm(pedido)[:30]
    if len(trecho) < 12: return None
    achou = {e[6] for e in linha if e[0] == d and e[4] in ('pedido', 'recado') and trecho in norm(e[5])}
    return achou or None


def historico(pid=None, n=None):
    with trava_hist:
        projs = projetos_empresa()
        if pid is None:
            saida = []
            for i, (cwd, arqs) in sorted(projs.items(), key=lambda x: -max([a.stat().st_mtime for a in x[1][1]] or [0])):
                quadro = ler_quadro(cwd)
                linha, _, _, titulos = eventos_projeto(arqs)
                inicio = {}
                validas = {d: sessoes_da(linha, d, q.get('pedido')) for d, q in quadro.items()}
                for d, t, *_, ses in linha:
                    if t and (validas.get(d) is None or ses in validas[d]): inicio[d] = min(inicio.get(d, t), t)
                pasta = Path(cwd) / 'memoria' / 'empresa'
                nums = set(quadro) | {int(f.stem[1:]) for f in pasta.glob('D*.md') if f.stem[1:].isdigit()}
                dem = []
                for d in sorted(nums, reverse=True):
                    q, arq = quadro.get(d, {}), pasta / f'D{d}.md'
                    dem.append({'n': f'D{d}', 'titulo': titulo_md(ler_andamento(cwd, d), d) or titulos.get(d) or curto(q.get('pedido'), 90),
                                'situacao': q.get('situacao', ''), 'responsavel': q.get('responsavel', ''),
                                'data': inicio.get(d) or (arq.stat().st_mtime if arq.is_file() else None)})
                saida.append({'id': i, 'nome': os.path.basename(cwd.rstrip('\\/')) or cwd, 'demandas': dem})
            return {'projetos': saida}
        if pid not in projs or not re.fullmatch(r'D\d{1,4}', n or ''): return None
        cwd, arqs = projs[pid]
        d = int(n[1:])
        q = ler_quadro(cwd).get(d, {})
        andamento = ler_andamento(cwd, d)
        linha, arquivos, vistos, titulos = eventos_projeto(arqs)
        validas = sessoes_da(linha, d, q.get('pedido'))
        vale = lambda ses: validas is None or ses in validas
        itens = sorted(((t or 0, de, para, tipo, txt) for dd, t, de, para, tipo, txt, ses in linha if dd == d and vale(ses)), key=lambda x: x[0])
        lista = [{'hora': t or None, 'de': de, 'para': para, 'tipo': tipo, 'texto': txt[:20000]} for t, de, para, tipo, txt in itens]
        fotos = [(t, a, quem) for dd, t, a, quem, ses in vistos if dd == d and vale(ses)]
        for f in (PRINTS / os.path.basename(cwd.rstrip('\\/')) / f'D{d}').glob('*'):
            if f.suffix.lower() in IMAGEM: fotos.append((f.stat().st_mtime, str(f), ''))
        return {'n': n, 'titulo': titulo_md(andamento, d) or titulos.get(d) or curto(q.get('pedido'), 90),
                'pedido': q.get('pedido', '') or pedido_md(andamento), 'responsavel': q.get('responsavel', ''), 'area': q.get('area', ''),
                'situacao': q.get('situacao', ''), 'data': next((x['hora'] for x in lista if x['hora']), None),
                'pendencias': pendencias(andamento, q.get('situacao', '')), 'andamento': andamento, 'linha': lista,
                'prints': lista_prints(fotos, pasta=False),
                'arquivos': [{'caminho': c['caminho'], 'agente': ', '.join(c['agentes']), 'vezes': c['vezes']}
                             for (dd, _), c in arquivos.items() if dd == d and (validas is None or c['sessoes'] & validas)]}


# ---- Escrever para o diretor: digita no console do claude (como se fosse o teclado)
class _Tecla(ctypes.Structure):
    _fields_ = [('desce', wintypes.BOOL), ('repete', wintypes.WORD), ('vk', wintypes.WORD),
                ('scan', wintypes.WORD), ('letra', wintypes.WORD), ('ctrl', wintypes.DWORD)]


class _Evento(ctypes.Structure):
    _fields_ = [('tipo', wintypes.WORD), ('tecla', _Tecla)]


k32 = ctypes.WinDLL('kernel32', use_last_error=True)
k32.CreateFileW.restype = wintypes.HANDLE
k32.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
k32.WriteConsoleInputW.argtypes = [wintypes.HANDLE, ctypes.POINTER(_Evento), wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
k32.CloseHandle.argtypes = [wintypes.HANDLE]
trava_console = threading.Lock()


def _teclas(h, pares):
    ev = (_Evento * (len(pares) * 2))()
    for n, (vk, c) in enumerate(pares):
        for j, desce in enumerate((True, False)):
            ev[n * 2 + j] = _Evento(1, _Tecla(desce, 1, vk, 0, c, 0))
    feito = wintypes.DWORD()
    return k32.WriteConsoleInputW(h, ev, len(ev), ctypes.byref(feito)) and feito.value == len(ev)


def no_console(pid, fazer):
    """Entra no console do processo, abre a entrada e roda fazer(h). Devolve '' ou o erro."""
    with trava_console:
        k32.FreeConsole()
        if not k32.AttachConsole(int(pid)):
            time.sleep(0.3)
            if not k32.AttachConsole(int(pid)): return 'Não consegui entrar no terminal do Claude.'
        try:
            h = k32.CreateFileW('CONIN$', 0xC0000000, 3, None, 3, 0, None)
            if not h or h == wintypes.HANDLE(-1).value: return 'Não consegui abrir a entrada do terminal.'
            try: return fazer(h) or ''
            finally: k32.CloseHandle(h)
        finally: k32.FreeConsole()


def digitar(pid, texto):
    """Escreve o texto no console do processo e aperta Enter. Devolve '' ou o erro."""
    u16 = texto.encode('utf-16-le')
    letras = [int.from_bytes(u16[i:i + 2], 'little') for i in range(0, len(u16), 2)]

    def fazer(h):
        if not _teclas(h, [(0, c) for c in letras]): return 'O terminal recusou o texto.'
        time.sleep(0.25)        # separado do texto: o Claude nao confunde o Enter com parte de uma colagem
        if not _teclas(h, [(0x0D, 13)]): return 'O texto foi, mas o Enter falhou.'
    return no_console(pid, fazer)


class _Info(ctypes.Structure):
    _fields_ = [('lar', wintypes.SHORT), ('alt', wintypes.SHORT), ('cx', wintypes.SHORT), ('cy', wintypes.SHORT), ('cor', wintypes.WORD),
                ('esq', wintypes.SHORT), ('topo', wintypes.SHORT), ('dir', wintypes.SHORT), ('base', wintypes.SHORT), ('mx', wintypes.SHORT), ('my', wintypes.SHORT)]


def tela(pid):
    """Texto das ultimas linhas visiveis do terminal ('' se nao der para ler)."""
    def ler(_):
        h = k32.CreateFileW('CONOUT$', 0xC0000000, 3, None, 3, 0, None)
        if not h or h == wintypes.HANDLE(-1).value: return ''
        try:
            i = _Info()
            if not k32.GetConsoleScreenBufferInfo(wintypes.HANDLE(h), ctypes.byref(i)) or i.lar <= 0: return ''
            linhas = 30; buf = ctypes.create_unicode_buffer(i.lar * linhas); n = wintypes.DWORD()
            k32.ReadConsoleOutputCharacterW(wintypes.HANDLE(h), buf, i.lar * linhas, wintypes.DWORD(max(0, i.base - linhas + 1) << 16), ctypes.byref(n))
            return '\x00' + buf[:n.value]       # marca: devolveu texto, nao erro
        finally: k32.CloseHandle(h)
    r = no_console(pid, ler)
    return r[1:] if r.startswith('\x00') else ''


def texto_voz(sessao):
    """Texto que esta no campo de escrever do terminal (o que o /voice ditou), para espelhar no painel."""
    s = next((x for x in sessoes() if x.get('sessionId') == sessao), None)
    if not s: return ''
    m = re.findall(r'─\s*❯[\s\xa0]?(.*?)─{10,}', tela(s['pid']), re.S)
    return ' '.join(m[-1].replace('\xa0', ' ').split()) if m else ''


def voz(sessao, acao):
    """Microfone do /voice no modo tap: Espaco com o campo vazio comeca, Espaco de novo para e envia, Esc cancela."""
    if not VOZ: return 'Microfone desligado neste painel.'
    s = next((x for x in sessoes() if x.get('sessionId') == sessao), None)
    if not s: return 'Essa sessão do diretor não está mais aberta.'
    pid = s['pid']
    gravando = lambda: '● REC' in tela(pid)
    t = tela(pid)
    if acao in ('parar', 'enviar') and t and '● REC' not in t: return ''     # ja parou: Esc interromperia o Claude e Espaco comecaria outra gravacao
    if acao == 'gravar':
        if '● REC' in t: return ''
        erro = no_console(pid, lambda h: None if _teclas(h, [(0x20, 32)]) else 'O terminal recusou a tecla.')
        if erro: return erro
        time.sleep(0.8)
        t = tela(pid)
        if t and '● REC' not in t:        # campo do terminal com texto: o Espaco virou um espaco, entao apaga
            no_console(pid, lambda h: _teclas(h, [(0x08, 8)]))
            return 'Não começou a gravar: o campo do terminal precisa estar vazio (e o /voice ligado).'
        return ''
    if acao == 'parar':
        erro = no_console(pid, lambda h: None if _teclas(h, [(0x1B, 27)]) else 'O terminal recusou a tecla.')
        fim = time.time() + 3
        while not erro and time.time() < fim and gravando(): time.sleep(0.3)
        return erro
    if acao == 'enviar':
        erro = no_console(pid, lambda h: None if _teclas(h, [(0x20, 32)]) else 'O terminal recusou a tecla.')
        if erro: return erro
        fim = time.time() + 15
        while time.time() < fim and gravando(): time.sleep(0.4)     # espera terminar de transcrever
        time.sleep(1)
        no_console(pid, lambda h: _teclas(h, [(0x0D, 13)]))     # fala curta (menos de 3 palavras) nao vai sozinha; Enter com campo vazio nao faz nada
        return ''
    return 'Ação inválida.'


def salvar_colados(imagens):
    """Grava os anexos (print colado em data URL ou arquivo {nome, dados}) em claude-prints/colados e devolve (caminho, e_imagem)."""
    caminhos = []
    pasta = PRINTS / 'colados'
    for n, d in enumerate(list(imagens or [])[:5]):
        nome = ''
        if isinstance(d, dict):
            nome = re.sub(r'[^\w.\- ]', '_', os.path.basename(str(d.get('nome') or 'arquivo')))[-80:] or 'arquivo'
            m = re.fullmatch(r'data:[^,]*;base64,([A-Za-z0-9+/=]*)', str(d.get('dados')))
            if not m: raise ValueError('arquivo')
            dados, ext = base64.b64decode(m.group(1)), ''
        else:
            m = re.fullmatch(r'data:image/(png|jpeg|webp|gif);base64,([A-Za-z0-9+/=]+)', str(d))
            if not m: raise ValueError('imagem')
            dados, ext = base64.b64decode(m.group(2)), 'jpg' if m.group(1) == 'jpeg' else m.group(1)
        if len(dados) > 20_000_000: raise ValueError('arquivo grande')
        pasta.mkdir(parents=True, exist_ok=True)
        arq = pasta / (f"colado-{datetime.now():%Y%m%d-%H%M%S}-{n}" + (f'.{ext}' if ext else f'-{nome}'))
        arq.write_bytes(dados)
        caminhos.append((str(arq), arq.suffix.lower() in IMAGEM))
    return caminhos


def enviados():
    """Arquivos e prints que o usuario ja mandou (pasta colados), mais novos primeiro."""
    saida = []
    try:
        fs = sorted((f for f in (PRINTS / 'colados').iterdir() if f.is_file()), key=lambda f: -f.stat().st_mtime)[:60]
    except OSError: return saida
    for f in fs:
        i = hashlib.sha1(os.path.normcase(str(f)).encode()).hexdigest()[:12]
        img = f.suffix.lower() in IMAGEM
        if img: imagens[i] = str(f)
        saida.append({'id': i, 'nome': f.name, 'hora': f.stat().st_mtime, 'img': img})
    return saida


def enviar(sessao, texto, imagens=None):
    texto = ' '.join(str(texto or '').split())     # uma linha so: quebra de linha no terminal envia antes da hora
    if not texto and not imagens: return 'Mensagem vazia.'
    if len(texto) > 4000: return 'Mensagem longa demais (máximo 4000 letras).'
    s = next((x for x in sessoes() if x.get('sessionId') == sessao), None)
    if not s: return 'Essa sessão do diretor não está mais aberta.'
    if imagens:
        try: arqs = salvar_colados(imagens)
        except (ValueError, OSError): return 'Anexo inválido ou grande demais.'
        texto = (texto + ' ' if texto else 'Veja o anexo: ') + ' '.join(f'[{"print colado" if im else "arquivo anexado"}: {a}]' for a, im in arqs)
    return digitar(s['pid'], texto)


# ---- Limites da conta
def variavel(nome):
    """Variavel do processo ou, se o painel abriu antes do setx valer, a gravada no usuario."""
    v = os.environ.get(nome)
    if v is not None: return v
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, 'Environment') as k: return str(winreg.QueryValueEx(k, nome)[0])
    except OSError: return ''


cache_or = {'em': 0, 'dados': None}


def openrouter():
    if 'openrouter' not in (variavel('ANTHROPIC_BASE_URL') or '').lower(): return None
    if time.time() - cache_or['em'] < 60: return cache_or['dados']
    chave = variavel('ANTHROPIC_AUTH_TOKEN') or ''
    r = {'usado': None, 'limite': None, 'restante': None, 'hoje': None, 'semana': None, 'mes': None, 'free_tier': None, 'erro': None}
    if not chave: r['erro'] = 'Chave do OpenRouter não encontrada (rode o instalador de novo).'
    else:
        try:
            req = urllib.request.Request('https://openrouter.ai/api/v1/key', headers={'Authorization': 'Bearer ' + chave})
            with urllib.request.urlopen(req, timeout=8) as resp: d = json.loads(resp.read()).get('data') or {}
            r.update(usado=d.get('usage'), limite=d.get('limit'), restante=d.get('limit_remaining'), hoje=d.get('usage_daily'),
                     semana=d.get('usage_weekly'), mes=d.get('usage_monthly'), free_tier=d.get('is_free_tier'))
        except urllib.error.HTTPError as e: r['erro'] = f'OpenRouter recusou a consulta (erro {e.code}). Confira a chave.'
        except (OSError, ValueError): r['erro'] = 'Sem resposta do OpenRouter agora. Tento de novo em 1 minuto.'
    cache_or.update(em=time.time(), dados=r)
    return r


def limites():
    o = openrouter()
    avisos = []
    if o is not None:
        avisos.append('Quantos pedidos :free você já usou hoje a OpenRouter não informa pela API.')
        return {'claude': None, 'openrouter': o, 'avisos': avisos}
    c = ler_json(LIMITES)
    if c: c = {k: c.get(k) for k in ('cinco_horas', 'sete_dias', 'custo_sessao', 'atualizado')}
    if not c or not (c.get('cinco_horas') or c.get('sete_dias')):
        avisos.append('Os limites da assinatura aparecem depois da primeira resposta do diretor (vêm da barra de status do Claude Code).')
    avisos.append('A Anthropic só informa a % usada das janelas de 5 h e 7 dias; o custo é a estimativa da sessão a preço de API.')
    return {'claude': c, 'openrouter': None, 'avisos': avisos}


class Pagina(BaseHTTPRequestHandler):
    def local(self):
        return self.headers.get('Host') in (f'127.0.0.1:{PORTA}', f'localhost:{PORTA}')

    def do_GET(self):
        if not self.local(): return self.send_error(403)
        if self.path == '/': corpo, tipo = (AQUI / 'painel.html').read_bytes().replace(b'__TOKEN__', TOKEN.encode()).replace(b'__VOZ__', b'1' if VOZ else b''), 'text/html; charset=utf-8'
        elif self.path == '/dados': corpo, tipo = json.dumps(estado(), ensure_ascii=False).encode(), 'application/json; charset=utf-8'
        elif self.path.startswith('/vozlinha/') and self.path.count('/') == 2: corpo, tipo = json.dumps({'texto': texto_voz(self.path[10:])}, ensure_ascii=False).encode(), 'application/json; charset=utf-8'
        elif self.path.startswith('/conversa/') and self.path.count('/') == 2: corpo, tipo = json.dumps({'msgs': conversa(self.path[10:]) if re.fullmatch(r'[\w-]+', self.path[10:]) else []}, ensure_ascii=False).encode(), 'application/json; charset=utf-8'
        elif self.path == '/limites': corpo, tipo = json.dumps(limites(), ensure_ascii=False).encode(), 'application/json; charset=utf-8'
        elif self.path == '/enviados': corpo, tipo = json.dumps(enviados(), ensure_ascii=False).encode(), 'application/json; charset=utf-8'
        elif self.path == '/historico': corpo, tipo = json.dumps(historico(), ensure_ascii=False).encode(), 'application/json; charset=utf-8'
        elif self.path.startswith('/historico/') and self.path.count('/') == 3:
            r = historico(*self.path.split('/')[2:])
            if r is None: return self.send_error(404)
            corpo, tipo = json.dumps(r, ensure_ascii=False).encode(), 'application/json; charset=utf-8'
        elif self.path.startswith('/img/') and self.path[5:] in imagens:
            arq = imagens[self.path[5:]]
            try: corpo, tipo = Path(arq).read_bytes(), IMAGEM[Path(arq).suffix.lower()]
            except (OSError, KeyError): return self.send_error(404)
        else: return self.send_error(404)
        self.responder(corpo, tipo)

    def do_POST(self):
        origem = self.headers.get('Origin')
        if not self.local() or self.path not in ('/enviar', '/voz') or self.headers.get('X-Token') != TOKEN \
                or (origem and origem not in (f'http://127.0.0.1:{PORTA}', f'http://localhost:{PORTA}')): return self.send_error(403)
        try:
            tam = int(self.headers.get('Content-Length') or 0)
            d = json.loads(self.rfile.read(min(tam, 40_000_000)) or b'{}')
            erro = voz(d.get('sessao'), d.get('acao')) if self.path == '/voz' else enviar(d.get('sessao'), d.get('texto'), d.get('imagens'))
        except (ValueError, AttributeError): erro = 'Pedido inválido.'
        self.responder(json.dumps({'ok': not erro, 'erro': erro or None}, ensure_ascii=False).encode(), 'application/json; charset=utf-8')

    def responder(self, corpo, tipo):
        self.send_response(200)
        self.send_header('Content-Type', tipo)
        self.send_header('Content-Length', str(len(corpo)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(corpo)

    def log_message(self, *a): pass


class Servidor(ThreadingHTTPServer):
    allow_reuse_address = False     # no Windows, True deixaria dois paineis na mesma porta
    daemon_threads = True


def lugar():
    """Tamanho e posicao da ultima vez, se ainda couber na tela."""
    j = ler_json(JANELA) or {}
    try: larg, alt, x, y = (int(j[k]) for k in ('width', 'height', 'x', 'y'))
    except (KeyError, TypeError, ValueError): return {'width': 880, 'height': 880}
    u = ctypes.windll.user32
    x0, y0, w, h = (u.GetSystemMetrics(k) for k in (76, 77, 78, 79))
    cabe = x0 - 20 <= x <= x0 + w - 120 and y0 - 20 <= y <= y0 + h - 80
    return {'width': max(larg, 560), 'height': max(alt, 420), **({'x': x, 'y': y} if cabe else {})}


def guardar_lugar(jan):
    try:
        d = {'width': jan.width, 'height': jan.height, 'x': jan.x, 'y': jan.y}
        if d['x'] < -10000: return      # estava minimizada
        JANELA.parent.mkdir(parents=True, exist_ok=True)
        JANELA.write_text(json.dumps(d), encoding='utf-8')
    except Exception: pass


def vigiar(jan):
    """Fecha a janela junto com o ultimo claude-empresa."""
    limite = time.time() + ESPERA_ABRIR
    while True:
        time.sleep(2)
        if sessoes(): limite = time.time() + ESPERA_FECHAR
        elif time.time() > limite: return jan.destroy()


def main():
    try: srv = Servidor(('127.0.0.1', PORTA), Pagina)
    except OSError: return          # ja tem um painel aberto, ele mostra esta sessao tambem
    if '--servidor' in sys.argv: return srv.serve_forever()
    import webview
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('ClaudeEmpresa')    # icone proprio na barra
    jan = webview.create_window('Claude Empresa', f'http://127.0.0.1:{PORTA}/', min_size=(560, 420), background_color='#0b0b14', **lugar())
    jan.events.closing += lambda: guardar_lugar(jan)
    webview.start(vigiar, jan, icon=str(AQUI / 'painel.ico'))
    os._exit(0)                     # janela fechada: encerra o servidor e a vigia


def main_seguro():
    """Com pythonw o erro some sem aviso: grava em erro.log (pasta de dados) para achar a causa."""
    try: main()
    except Exception:
        import traceback
        DADOS.mkdir(parents=True, exist_ok=True)
        (DADOS / 'erro.log').write_text(datetime.now().isoformat() + '\n' + traceback.format_exc(), encoding='utf-8')


if __name__ == '__main__': main_seguro()
