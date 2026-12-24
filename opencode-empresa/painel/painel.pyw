"""Painel do modo empresa para OpenCode: janelinha que mostra o diretor, as equipes e o que cada agente faz.
Le os dados do servico local do OpenCode (API HTTP em 127.0.0.1, sem gastar tokens) e os arquivos
memoria/empresa do projeto. Nao altera nada no projeto.
E um programa proprio (janela do Windows via pywebview, instalado na .venv desta pasta), nao abre navegador.
Uso: .venv\\Scripts\\pythonw painel.pyw   abre a janela (uma so, mesmo com varios opencode-empresa)
     python painel.pyw --servidor       so o servidor, sem janela (para testar)"""
import base64, ctypes, hashlib, json, os, re, secrets, shutil, subprocess, sys, threading, time, urllib.error, urllib.parse, urllib.request, winreg
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

AQUI = Path(__file__).resolve().parent
BASE_HOME = Path(os.environ.get('PAINEL_HOME') or Path.home())      # PAINEL_HOME so para teste
OC_CFG = BASE_HOME / '.config' / 'opencode'
OC_AUTH = BASE_HOME / '.local' / 'share' / 'opencode' / 'auth.json'
PORTA = int(os.environ.get('PAINEL_PORTA') or 4787)    # outra porta so para teste
DADOS = Path(os.environ.get('LOCALAPPDATA', str(BASE_HOME))) / 'opencode-empresa-painel'
JANELA = DADOS / 'janela.json'     # tamanho e posicao
PRINTS = BASE_HOME / 'opencode-prints'     # pasta padrao dos prints dos agentes
IMAGEM = {'.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp', '.gif': 'image/gif'}
ATIVOS_TIPO = {'.js': 'text/javascript; charset=utf-8', '.obj': 'text/plain; charset=utf-8', '.mtl': 'text/plain; charset=utf-8', '.png': 'image/png', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml', '.json': 'application/json; charset=utf-8'}
VOZ = False
TOKEN = secrets.token_urlsafe(24)  # so a pagina do painel conhece: bloqueia envio vindo de outro site
SEM_NOVIDADE = 300      # segundos sem nenhum registro novo para avisar
SESSAO_VALIDA = 24 * 3600   # sessoes principais atualizadas nas ultimas 24h aparecem no painel
MAX_SESSOES = 12
PRIMARIOS = ('diretor', 'orquestrador')
DEMANDA = re.compile(r'\bD(\d{1,4})\b')

PAPEIS = {'diretor': 'Diretor', 'orquestrador': 'Orquestrador', 'tech-lead': 'Tech Lead', 'desenvolvedor': 'Desenvolvedor',
          'executor': 'Executor', 'explorador': 'Explorador', 'design-review': 'Design Review', 'qa': 'QA', 'code-review': 'Code Review',
          'otimizador': 'Otimizador'}

SEM_JANELA = getattr(subprocess, 'CREATE_NO_WINDOW', 0)


def curto(t, n=160):
    t = ' '.join(str(t or '').split())
    return t if len(t) <= n else t[:n - 1] + '…'


def rotulo_modelo(m, papel=''):
    """(rotulo curto, nivel) do modelo da sessao. nivel pinta o card: topo, medio, barato ou outro."""
    m = m or {}
    mid = str(m.get('id') or '')
    prov = str(m.get('providerID') or '')
    ident = mid.lower()
    rotulo, nivel = os.path.basename(mid.replace('\\', '/')) or '?', 'outro'
    if 'deepseek-v4.1-flash-1214' in ident:
        rotulo = 'DeepSeek 4.1 Flash'
        variante = str(m.get('variant') or '').strip().lower()
        if variante in ('none', 'minimal'):
            nivel = 'barato'
        elif variante == 'low':
            nivel = 'medio'
        elif variante in ('high', 'max'):
            nivel = 'topo'
        elif papel in ('executor', 'explorador', 'cavecrew-investigator'):
            nivel = 'barato'
        elif papel in ('desenvolvedor', 'otimizador', 'qa', 'design-review', 'designer', 'programador',
                       'programador-jogos', 'qa-jogos', 'brainstorm', 'ideias', 'cetico',
                       'arte', 'artista-jogos', 'audio-jogos', 'cavecrew-builder', 'cavecrew-reviewer'):
            nivel = 'medio'
        else:
            nivel = 'topo'
        if variante in ('none', 'low', 'high', 'max'):
            rotulo = f'{rotulo} ({variante})'
    if prov and prov != 'openrouter' and nivel == 'outro':
        rotulo = f'{prov}/{rotulo}'
    return curto(rotulo, 26), nivel


COMANDOS = [(r'\b(npm|pnpm|yarn|bun)\s+(run\s+)?build|build\.py|vite build|tsc\b', 'Rodando o build'),
            (r'\b(npm|pnpm|yarn|bun)\s+(run\s+)?(test|vitest|jest)|pytest|playwright test', 'Rodando os testes'),
            (r'\b(npm|pnpm|yarn|bun)\s+(run\s+)?(dev|start|preview)|http\.server', 'Subindo o servidor local'),
            (r'\b(npm|pnpm|yarn|bun)\s+(i|install|add)\b|pip install', 'Instalando dependências'),
            (r'\bgit\s+(status|diff|log|show)', 'Conferindo as mudanças no git'), (r'\bgit\s+commit', 'Fazendo commit'),
            (r'\bgit\s+push', 'Subindo o código (git push)'), (r'screenshot|playwright|chromium', 'Tirando print da tela'),
            (r'\b(ls|dir|Get-ChildItem|find)\b', 'Olhando as pastas'), (r'\b(cat|head|tail|Get-Content|sed -n)\b', 'Lendo um arquivo'),
            (r'\b(grep|rg|Select-String)\b', 'Procurando no código'), (r'\b(python|py|node|opencode)\b', 'Rodando um script')]


def comando(c):
    """Frase simples para um comando sem descricao."""
    return next((frase for padrao, frase in COMANDOS if re.search(padrao, c, re.I)), 'Rodando um comando')


def detalhe(nome, i):
    """O texto tecnico inteiro, para quem abrir o card."""
    for k in ('command', 'path', 'file_path', 'notebook_path', 'pattern', 'url', 'query', 'prompt', 'description', 'message', 'skill'):
        if i.get(k): return str(i[k])[:2000]
    return ''


def acao(nome, i):
    """Traduz o uso de uma ferramenta do OpenCode para uma frase simples."""
    n = str(nome or '').lower()
    p = str(i.get('path') or i.get('file_path') or i.get('notebook_path') or '')
    arq = os.path.basename(p.replace('\\', '/')) if p else ''
    alvo = i.get('agent') or i.get('subagent_type') or ''
    papel = PAPEIS.get(alvo, alvo or 'um agente')
    if n in ('read', 'read_file'): return f'Lendo {arq}' if arq else 'Lendo um arquivo'
    if n in ('edit', 'patch', 'notebookedit', 'multiedit', 'apply_patch'): return f'Editando {arq}' if arq else 'Editando um arquivo'
    if n in ('write', 'write_file'): return f'Escrevendo {arq}' if arq else 'Escrevendo um arquivo'
    if n in ('grep', 'glob'): return curto(f"Procurando {i.get('pattern', '')}", 90)
    if n in ('shell', 'bash', 'powershell'): return curto(i.get('description') or comando(str(i.get('command') or '')), 140)
    if n in ('subagent', 'agent', 'task'):
        if i.get('sessionID'): return curto(f"Mandando recado para {papel}: {i.get('description', '')}", 140)
        return curto(f"Passando para {papel}: {i.get('description', '')}", 140)
    if n == 'question': return 'Perguntando para você'
    if n == 'skill': return f"Usando a skill {i.get('skill', '')}"
    if n in ('webfetch', 'websearch'): return 'Pesquisando na internet'
    if n == 'todowrite': return 'Organizando as tarefas'
    if n == 'execute': return 'Usando ferramentas em conjunto'
    return curto('Usando ' + str(n).replace('__', ' ').replace('_', ' '), 90)


# ---- Cliente da API local do OpenCode
oc = {'url': '', 'pw': '', 'em': 0, 'trava': threading.Lock()}


def _oc_exe():
    for c in (shutil.which('opencode'), str(BASE_HOME / '.opencode' / 'bin' / 'opencode.exe'), str(Path.home() / '.opencode' / 'bin' / 'opencode.exe')):
        try:
            if c and Path(c).is_file(): return c
        except OSError: pass
    return 'opencode'


def _senha_oc():
    try: return str(json.loads((OC_CFG / 'service.json').read_text(encoding='utf-8')).get('password') or '')
    except (OSError, ValueError): return ''


def _url_oc(force=False):
    with oc['trava']:
        if not force and oc['url'] and time.time() - oc['em'] < 60: return oc['url']
        url, exe = '', _oc_exe()
        try:
            r = subprocess.run([exe, 'service', 'status'], capture_output=True, text=True, timeout=8, creationflags=SEM_JANELA, encoding='utf-8', errors='replace')
            m = re.search(r'http://127\.0\.0\.1:\d+', (r.stdout or '') + (r.stderr or ''))
            if m: url = m.group(0)
        except Exception: pass
        if not url:
            try:      # inicia/consulta o servico em segundo plano
                r = subprocess.run([exe, 'api', 'get', '/api/info'], capture_output=True, text=True, timeout=25, creationflags=SEM_JANELA, encoding='utf-8', errors='replace')
                url = str((json.loads(r.stdout or '{}').get('urls') or [''])[0])
            except Exception: pass
        oc.update(url=url.rstrip('/'), pw=_senha_oc(), em=time.time())
        return oc['url']


def oc_req(path, method='GET', body=None, timeout=10):
    """Chamada a API do OpenCode. Devolve (dados, erro)."""
    for tentativa in (0, 1):
        url = _url_oc(force=tentativa == 1)
        if not url: return None, 'Serviço do OpenCode não encontrado. Abra o opencode-empresa.'
        pw = oc['pw'] or _senha_oc()
        auth = base64.b64encode(('opencode:' + pw).encode('utf-8')).decode('ascii')
        dados = json.dumps(body).encode('utf-8') if body is not None else None
        req = urllib.request.Request(url + path, data=dados, method=method, headers={
            'Authorization': 'Basic ' + auth, 'Content-Type': 'application/json', 'Accept': 'application/json'})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp: bruto = resp.read()
            if not bruto: return {}, None
            try: return json.loads(bruto), None
            except ValueError: return None, 'Resposta inválida do OpenCode.'
        except urllib.error.HTTPError as e:
            try: msg = json.loads(e.read() or b'{}').get('message') or f'erro {e.code}'
            except Exception: msg = f'erro {e.code}'
            return None, str(msg)
        except (urllib.error.URLError, OSError):
            if tentativa == 0: continue
            return None, 'Sem resposta do OpenCode agora.'
    return None, 'Sem resposta do OpenCode agora.'


def _lista_sessoes(**params):
    q = urllib.parse.urlencode({k: v for k, v in params.items() if v is not None})
    d, _ = oc_req('/api/session' + ('?' + q if q else ''))
    return (d or {}).get('data') or [] if isinstance(d, dict) else []


def ativos():
    d, _ = oc_req('/api/session/active')
    x = (d or {}).get('data') if isinstance(d, dict) else None
    if isinstance(x, dict): return set(x.keys())
    if isinstance(x, list): return {i.get('id') for i in x if isinstance(i, dict) and i.get('id')}
    return set()


_msg_cache = {}
_trava_cache = threading.Lock()


def mensagens(s, limite=120):
    """Mensagens em ordem cronologica (mais antigas primeiro), cacheadas enquanto a sessao nao muda."""
    sid = s.get('id')
    if not sid: return []
    ts = ((s.get('time') or {}).get('updated') or 0)
    chave = (sid, int(limite))
    with _trava_cache:
        c = _msg_cache.get(chave)
        if c and c[0] == ts: return c[1]
    d, _ = oc_req(f"/api/session/{sid}/message?order=desc&limit={int(limite)}")
    msgs = (d or {}).get('data') or [] if isinstance(d, dict) else []
    msgs = list(reversed(msgs))
    with _trava_cache:
        _msg_cache[chave] = (ts, msgs)
        if len(_msg_cache) > 400:
            for k in list(_msg_cache)[:200]: _msg_cache.pop(k, None)
    return msgs


def _pct(ts):
    try: return float(ts or 0) / 1000.0
    except (TypeError, ValueError): return 0.0


def resumir(msgs):
    """Tira das mensagens o que o painel mostra: pedido, fala, acoes, intencoes, prints, arquivos e recados."""
    acoes, intencoes, imagens, arquivos, recados = [], [], [], [], []
    pedido = fala = ''

    def intencao(t, frase):
        frase = curto(str(frase or '').strip().split('\n\n')[0], 240)
        if not frase or (intencoes and intencoes[-1]['texto'] == frase): return
        intencoes.append({'hora': t, 'texto': frase}); del intencoes[:-10]

    for m in msgs:
        if not isinstance(m, dict): continue
        tipo, t = m.get('type'), _pct((m.get('time') or {}).get('created'))
        if tipo == 'user':
            txt = str(m.get('text') or '').strip()
            if txt and not txt.startswith('<') and not txt.startswith('[Request interrupted') and not txt.startswith('Another '):
                pedido = pedido or txt
            continue
        if tipo != 'assistant': continue
        for b in m.get('content') or []:
            if not isinstance(b, dict): continue
            bt = b.get('type')
            if bt == 'text':
                txt = str(b.get('text') or '').strip()
                if txt: fala = txt[:3000]; intencao(t, txt)
            elif bt == 'tool':
                nome = str(b.get('name') or '')
                est = b.get('state') if isinstance(b.get('state'), dict) else {}
                inp = est.get('input') if isinstance(est.get('input'), dict) else {}
                acoes.append({'hora': t, 'texto': acao(nome, inp), 'detalhe': detalhe(nome, inp)})
                del acoes[:-10]
                n = nome.lower()
                if n in ('shell', 'bash', 'powershell') and inp.get('description'): intencao(t, inp['description'])
                elif n == 'todowrite':
                    for todo in inp.get('todos') or []:
                        if isinstance(todo, dict) and todo.get('status') == 'in_progress': intencao(t, todo.get('activeForm') or todo.get('content'))
                elif n in ('subagent', 'agent', 'task') and inp.get('sessionID'):
                    recados.append((t, inp, str(inp.get('sessionID'))))
                arq = str(inp.get('path') or inp.get('file_path') or inp.get('notebook_path') or '')
                if n in ('read', 'read_file') and Path(arq).suffix.lower() in IMAGEM:
                    imagens.append((t, arq)); del imagens[:-30]
                if n in ('edit', 'write', 'patch', 'notebookedit', 'multiedit', 'apply_patch'):
                    if arq: arquivos.append((t, arq))
                    elif inp.get('patchText'):
                        for m2 in re.finditer(r'\*\*\* (?:Update|Add|Move to) File:\s*(.+)', str(inp.get('patchText'))): arquivos.append((t, m2.group(1).strip()))
    return {'pedido': pedido, 'fala': fala, 'acoes': acoes, 'intencoes': intencoes, 'imagens': imagens,
            'arquivos': arquivos, 'recados': recados, 'agora': acoes[-1]['texto'] if acoes else 'Começando'}


def sessoes_filhas(pid, limite_total=200):
    """Todas as subagentes (descendentes) de uma sessao, em largura; marca _pai e _nivel."""
    todas, fila, vistos = [], [(pid, 0)], {pid}
    while fila and len(todas) < limite_total:
        pai, nivel = fila.pop(0)
        for s in _lista_sessoes(parentID=pai, limit=100, order='asc'):
            sid = s.get('id')
            if not sid or sid in vistos: continue
            vistos.add(sid); s['_pai'] = pai; s['_nivel'] = nivel + 1
            todas.append(s); fila.append((sid, nivel + 1))
    return todas


def sessoes_abertas(ats=None):
    """Sessoes principais (diretor/orquestrador) rodando agora ou atualizadas recentemente."""
    ats = ativos() if ats is None else ats
    todas = _lista_sessoes(limit=80, order='desc', parentID='null', archived='false')
    agora, saida = time.time(), []
    for s in todas:
        if s.get('agent') not in PRIMARIOS or s.get('parentID'): continue
        atualizado = _pct((s.get('time') or {}).get('updated'))
        if s.get('id') in ats or agora - atualizado <= SESSAO_VALIDA: saida.append(s)
    saida.sort(key=lambda s: (s.get('time') or {}).get('created') or 0)
    return saida[-MAX_SESSOES:]


def formularios(cwd, papeis):
    """Perguntas pendentes (forms) das sessoes do projeto, com quem perguntou."""
    if not cwd: return []
    q = urllib.parse.urlencode({'location[directory]': cwd})
    d, _ = oc_req('/api/form?' + q)
    saida = []
    for f in ((d or {}).get('data') or []) if isinstance(d, dict) else []:
        if not isinstance(f, dict) or f.get('sessionID') not in papeis: continue
        campos = [c for c in (f.get('fields') or []) if isinstance(c, dict) and not c.get('hidden')]
        if not campos: continue
        saida.append({'id': f.get('id'), 'sessao': f.get('sessionID'), 'titulo': f.get('title') or 'Pergunta',
                      'quem': papeis[f['sessionID']], 'campos': campos})
    return saida


def montar_ficha(s, papel, ats, eh_raiz=False):
    ts = s.get('time') or {}
    r = resumir(mensagens(s, 100))
    rotulo, nivel = rotulo_modelo(s.get('model'), papel)
    tarefa = str(s.get('title') or '')[:500]
    if not eh_raiz and not tarefa and r['pedido']: tarefa = curto(r['pedido'], 80)
    return {'papel': PAPEIS.get(papel, papel), 'tipo': papel, 'modelo': rotulo, 'nivel': nivel,
            'tarefa': tarefa, 'pedido': '' if eh_raiz else str(r['pedido'] or '').strip()[:6000],
            'agora': r['agora'], 'acoes': r['acoes'][::-1][:8], 'inicio': _pct(ts.get('created')), 'ultimo': _pct(ts.get('updated')) or _pct(ts.get('created')),
            'intencao': r['intencoes'][-1]['texto'] if r['intencoes'] else '', 'intencoes': r['intencoes'][::-1],
            'demanda': '', '_res': r, '_ativo': s.get('id') in ats, '_outcome': s.get('outcome'), '_idle': ts.get('idle'),
            '_id': s.get('id'), '_pai': s.get('_pai'), '_nivel': s.get('_nivel') or (0 if eh_raiz else 1)}


def demandas_em(*textos):
    """Numeros D<n> citados no primeiro texto que tiver algum (olha so o começo)."""
    for t in textos:
        achou = list(dict.fromkeys(int(n) for n in DEMANDA.findall(str(t or '')[:300])))
        if achou: return achou
    return []


def montar_sessao(root, ats, vistos):
    rid = root.get('id')
    cwd = str((root.get('location') or {}).get('directory') or '')
    saida = {'id': rid, 'projeto': os.path.basename(cwd.rstrip('\\/')) or cwd, 'caminho': cwd, 'equipes': []}
    kids = sessoes_filhas(rid or '')
    mapa, fichas, filhos = {}, {}, {}
    for s in kids:
        mapa[s['id']] = s
        fils = s.get('_pai')
        filhos.setdefault(fils, []).append(s['id'])
        fichas[s['id']] = montar_ficha(s, s.get('agent') or 'agente', ats)
    agora = time.time()
    for fid, f in fichas.items():
        if f['_ativo']:
            f['estado'], f['agora'] = 'trabalhando', f['agora'] or 'Começando'
        elif f['_outcome'] == 'interrupted':
            f['estado'], f['agora'] = 'parado', 'Interrompido'
        elif f['_outcome'] == 'failed':
            f['estado'], f['agora'] = 'atencao', 'Falhou. O líder está vendo'
        elif f['_idle'] or f['_outcome'] == 'succeeded':
            f['estado'], f['agora'] = 'pronto', 'Entregou'
        elif agora - f['ultimo'] > 60:
            f['estado'], f['agora'] = 'parado', 'Pausou. O líder está vendo'
        else:
            f['estado'], f['agora'] = 'trabalhando', f['agora'] or 'Começando'
    for fid in sorted(fichas, key=lambda i: -(mapa[i].get('_nivel') or 1)):     # do mais fundo para cima
        f = fichas[fid]
        rodando = [c for c in filhos.get(fid, []) if fichas[c]['estado'] in ('trabalhando', 'esperando', 'atencao')]
        if f['estado'] == 'pronto' and rodando:
            f['estado'] = 'esperando'
            f['agora'] = 'Esperando ' + ', '.join(dict.fromkeys('o ' + fichas[c]['papel'] for c in rodando))
    for f in fichas.values():
        if f['estado'] == 'trabalhando' and agora - f['ultimo'] > SEM_NOVIDADE:
            f['estado'] = 'atencao'
            f['agora'] += f" (sem novidade há {int((agora - f['ultimo']) // 60)} min)"
        if not f['demanda']: f['demanda'] = ' + '.join(f'D{n}' for n in demandas_em(f['tarefa'], f['_res']['pedido']))
    for fid in sorted(fichas, key=lambda i: (mapa[i].get('_nivel') or 1)):     # quem nao cita D<n> herda do chefe
        if not fichas[fid]['demanda'] and mapa[fid].get('_pai') in fichas:
            fichas[fid]['demanda'] = fichas[mapa[fid]['_pai']]['demanda']

    d = montar_ficha(root, root.get('agent') or 'diretor', ats, eh_raiz=True)
    d['pedido'] = d['demanda'] = ''
    d['fala'] = d['_res']['fala']
    rodando = [c for c in filhos.get(rid, []) if fichas[c]['estado'] in ('trabalhando', 'esperando', 'atencao')]
    if rid in ats:
        d.update(estado='trabalhando', agora=d['agora'] or 'Começando')
    elif rodando:
        d.update(estado='esperando', agora='Esperando ' + ', '.join(dict.fromkeys('o ' + fichas[c]['papel'] for c in rodando)))
    else:
        d.update(estado='livre', agora='Livre. Pode pedir.')
    saida['diretor'] = d
    vistos += [(t, a, d['papel']) for t, a in d['_res']['imagens']]

    n = 0
    for top in sorted(filhos.get(rid, []), key=lambda i: fichas[i]['inicio']):
        membros, fila = [], list(filhos.get(top, []))
        while fila:
            m = fila.pop(0)
            if m in [x['_id'] for x in membros]: continue
            membros.append(fichas[m]); fila += filhos.get(m, [])
        chefe = fichas[top]
        lidera = chefe['tipo'] == 'tech-lead'
        if lidera: n += 1
        saida['equipes'].append({'nome': f'Equipe {n}' if lidera else 'Pedido rápido', 'titulo': chefe['tarefa'],
                                 'pronta': chefe['estado'] == 'pronto', 'chefe': chefe, 'membros': membros})
    papeis = {fid: f['papel'] for fid, f in fichas.items()}
    papeis[rid] = d['papel']
    saida['perguntas'] = formularios(cwd, papeis)
    if any(p['sessao'] == rid for p in saida['perguntas']):
        d['estado'], d['agora'] = 'esperando', 'Perguntando para você'
    for f in [d] + [x for e in saida['equipes'] for x in [e['chefe'], *e['membros']]]:
        vistos += [(t, a, f['papel']) for t, a in f['_res']['imagens']]
        for k in ('_res', '_ativo', '_outcome', '_idle', '_id', '_pai', '_nivel'): f.pop(k, None)
    return saida


imag_rec = {}     # id -> caminho: /img so entrega o que esta nesta lista
imagens = {}


def lista_prints(vistos, pasta=True):
    """Imagens que os agentes abriram (read) + as da pasta opencode-prints, mais novas primeiro."""
    achados = {}
    for t, arq, quem in vistos: achados[os.path.normcase(arq)] = (t, arq, quem)
    try:
        for f in (PRINTS.rglob('*') if pasta else ()):
            if f.suffix.lower() in IMAGEM and 'colados' not in f.relative_to(PRINTS).parts[:-1]:
                achados.setdefault(os.path.normcase(str(f)), (f.stat().st_mtime, str(f), ''))
    except OSError: pass
    saida = []
    for t, arq, quem in sorted(achados.values(), key=lambda x: -x[0]):
        if len(saida) >= 24: break
        if not os.path.isfile(arq): continue
        i = hashlib.sha1(os.path.normcase(arq).encode()).hexdigest()[:12]
        imagens[i] = arq
        saida.append({'id': i, 'nome': os.path.basename(arq), 'hora': t or os.path.getmtime(arq), 'agente': quem})
    return saida


trava = threading.Lock()


def estado():
    with trava:
        vistos, sessoes, ats, perguntas = [], [], ativos(), []
        for root in sessoes_abertas(ats):
            try:
                s = montar_sessao(root, ats, vistos)
                perguntas += s.pop('perguntas', [])
                sessoes.append(s)
            except Exception: continue
        return {'agora': time.time(), 'sessoes': sessoes, 'prints': lista_prints(vistos), 'perguntas': perguntas}


# ---- Conversa e envio pelo servidor do OpenCode
def achar_sessao(sessao):
    if not re.fullmatch(r'[\w-]{4,80}', str(sessao or '')): return None
    d, _ = oc_req('/api/session/' + sessao)
    s = (d or {}).get('data') if isinstance(d, dict) else None
    if not isinstance(s, dict) or s.get('parentID') or s.get('agent') not in PRIMARIOS: return None
    return s


def conversa(sessao):
    s = achar_sessao(sessao)
    if not s: return []
    saida = []
    for m in mensagens(s, 150):
        if not isinstance(m, dict): continue
        t = _pct((m.get('time') or {}).get('created'))
        if m.get('type') == 'user':
            txt = str(m.get('text') or '').strip()
            if not txt or txt.startswith('<') or txt.startswith('[Request interrupted') or txt.startswith('Another '): continue
            saida.append({'quem': 'kevin', 'hora': t, 'texto': txt[:6000]})
        elif m.get('type') == 'assistant':
            ag = m.get('agent') or s.get('agent') or ''
            autor = PAPEIS.get(ag, ag) or 'Diretor'
            for b in m.get('content') or []:
                if isinstance(b, dict) and b.get('type') == 'text':
                    txt = str(b.get('text') or '').strip()
                    if txt: saida.append({'quem': 'diretor', 'autor': autor, 'hora': t, 'texto': txt[:6000]})
    return saida[-150:]


def salvar_colados(lista):
    """Grava os anexos (print colado em data URL ou arquivo {nome, dados}) em opencode-prints/colados e devolve (caminho, e_imagem)."""
    caminhos, pasta = [], PRINTS / 'colados'
    for n, d in enumerate((lista or [])[:5]):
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
    try: fs = sorted((f for f in (PRINTS / 'colados').iterdir() if f.is_file()), key=lambda f: -f.stat().st_mtime)[:60]
    except OSError: return saida
    for f in fs:
        i = hashlib.sha1(os.path.normcase(str(f)).encode()).hexdigest()[:12]
        img = f.suffix.lower() in IMAGEM
        if img: imagens[i] = str(f)
        saida.append({'id': i, 'nome': f.name, 'hora': f.stat().st_mtime, 'img': img})
    return saida


def enviar(sessao, texto, imagens=None):
    texto = str(texto or '').strip()
    if not texto and not imagens: return 'Mensagem vazia.'
    if len(texto) > 8000: return 'Mensagem longa demais (máximo 8000 letras).'
    s = achar_sessao(sessao)
    if not s: return 'Essa sessão não está mais aberta.'
    arquivos_anexo = []
    if imagens:
        try: arqs = salvar_colados(imagens)
        except (ValueError, OSError): return 'Anexo inválido ou grande demais.'
        for caminho, _ in arqs:
            p = Path(caminho)
            arquivos_anexo.append({'uri': p.as_uri(), 'name': p.name})
        if not texto: texto = 'Veja o anexo.'
    corpo = {'text': texto}
    if arquivos_anexo: corpo['files'] = arquivos_anexo
    _, erro = oc_req(f"/api/session/{s['id']}/prompt", method='POST', body=corpo, timeout=20)
    return '' if not erro else erro


def responder_form(sessao, form, respostas, acao='responder'):
    """Responde (ou pula) uma pergunta (form) pendente de uma sessao."""
    if not re.fullmatch(r'[\w-]{4,80}', str(sessao or '')) or not re.fullmatch(r'[\w-]{4,80}', str(form or '')):
        return 'Pergunta inválida.'
    if acao == 'pular':
        msg = urllib.parse.quote('O usuário preferiu não responder agora.')
        _, erro = oc_req(f'/api/session/{sessao}/form/{form}?message={msg}', method='DELETE', timeout=15)
        return '' if not erro else erro
    if not isinstance(respostas, dict): return 'Resposta inválida.'
    _, erro = oc_req(f'/api/session/{sessao}/form/{form}/reply', method='POST', body={'answer': respostas}, timeout=15)
    return '' if not erro else erro


# ---- Escolher projeto: lista recentes, seletor de pasta e abertura de nova janela do OpenCode
def python_console():
    """python.exe da mesma pasta, para rodar scripts com stdout capturado mesmo a partir do pythonw."""
    py = Path(sys.executable)
    if py.name.lower() == 'pythonw.exe':
        alt = py.with_name('python.exe')
        if alt.is_file(): return str(alt)
    return str(py)


def pasta_sistema(caminho):
    """True para pastas do Windows/Program Files: nao sao projetos."""
    try:
        c = os.path.normcase(os.path.normpath(str(caminho or '')))
        raizes = [os.environ.get('SystemRoot') or r'C:\Windows', r'C:\Windows',
                  os.environ.get('ProgramFiles') or r'C:\Program Files',
                  os.environ.get('ProgramFiles(x86)') or r'C:\Program Files (x86)']
        for raiz in raizes:
            r = os.path.normcase(os.path.normpath(raiz))
            if c == r or c.startswith(r + os.sep): return True
    except (OSError, ValueError): pass
    return False


def projetos_recentes(limite=15):
    """Pastas de projetos ja abertos no OpenCode, mais recentes primeiro."""
    ats, achados = ativos(), {}
    for s in _lista_sessoes(limit=250, order='desc', parentID='null', archived='false'):
        cwd = str((s.get('location') or {}).get('directory') or '').strip()
        if not cwd: continue
        chave = os.path.normcase(os.path.normpath(cwd))
        if chave in (os.path.normcase(os.path.normpath(str(BASE_HOME))), os.path.normcase(os.path.normpath(str(BASE_HOME / 'ww')))): continue   # pasta pessoal nao e projeto
        if pasta_sistema(cwd): continue   # System32/Windows nunca sao projetos
        try:
            if not os.path.isdir(cwd): continue
        except OSError: continue
        ts = s.get('time') or {}
        t = _pct(ts.get('updated')) or _pct(ts.get('created'))
        atual = achados.get(chave)
        if not atual:
            achados[chave] = {'caminho': os.path.normpath(cwd), 'nome': os.path.basename(cwd.rstrip('\\/')) or cwd,
                              'ultimo': t, 'aberto': s.get('id') in ats}
        else:
            atual['ultimo'] = max(atual['ultimo'], t)
            atual['aberto'] = atual['aberto'] or s.get('id') in ats
    return sorted(achados.values(), key=lambda p: -p['ultimo'])[:limite]


def escolher_pasta(inicial=''):
    """Abre o seletor de pastas do Windows (tkinter em processo proprio) e devolve o caminho escolhido."""
    ini = str(inicial or '')
    if not os.path.isdir(ini): ini = str(BASE_HOME)
    script = ("import sys, tkinter as tk\n"
              "from tkinter import filedialog\n"
              "r = tk.Tk()\n"
              "r.withdraw()\n"
              "r.attributes('-topmost', True)\n"
              "r.update()\n"
              "p = filedialog.askdirectory(parent=r, title='Escolha o projeto', initialdir=sys.argv[1], mustexist=True)\n"
              "sys.stdout.write(p or '')\n"
              "r.destroy()\n")
    try:
        r = subprocess.run([python_console(), '-X', 'utf8', '-c', script, ini], capture_output=True, text=True,
                           timeout=900, creationflags=SEM_JANELA, encoding='utf-8', errors='replace')
    except subprocess.TimeoutExpired: return {'ok': False, 'erro': 'Tempo esgotado para escolher a pasta.'}
    except OSError as e: return {'ok': False, 'erro': f'Nao consegui abrir o seletor de pastas: {e}'}
    caminho = (r.stdout or '').strip()
    if not caminho: return {'ok': False, 'erro': ''}      # cancelado pelo usuario
    caminho = os.path.normpath(caminho)
    if not os.path.isdir(caminho): return {'ok': False, 'erro': 'Pasta nao encontrada.'}
    return {'ok': True, 'erro': None, 'caminho': caminho}


def sessao_do_projeto(cwd, ats=None):
    """Sessao ativa/recente do Diretor ou Orquestrador na pasta, para reutilizar em vez de criar outra."""
    alvo = os.path.normcase(os.path.normpath(cwd))
    ats = ativos() if ats is None else ats
    achadas = []
    for s in _lista_sessoes(limit=250, order='desc', parentID='null', archived='false'):
        if s.get('agent') not in PRIMARIOS or s.get('parentID'): continue
        d = str((s.get('location') or {}).get('directory') or '').strip()
        if not d or os.path.normcase(os.path.normpath(d)) != alvo: continue
        t = s.get('time') or {}
        ts = _pct(t.get('updated')) or _pct(t.get('created')) or 0
        ativo = s.get('id') in ats
        if not ativo and time.time() - ts > SESSAO_VALIDA: continue
        achadas.append((0 if ativo else 1, -ts, str(s.get('id') or '')))
    achadas.sort()
    return achadas[0][2] if achadas and achadas[0][2] else ''


def abrir_projeto(caminho, nova=False):
    """Abre o OpenCode na pasta escolhida; reutiliza a sessao ativa, salvo se nova=True."""
    cwd = os.path.normpath(str(caminho or '').strip().strip('"'))
    if not cwd or not os.path.isdir(cwd): return {'ok': False, 'erro': 'Pasta nao encontrada.'}
    if pasta_sistema(cwd): return {'ok': False, 'erro': 'Essa e uma pasta do Windows, nao um projeto. Escolha a pasta do projeto.'}
    sid = '' if nova else sessao_do_projeto(cwd)
    reusou = bool(sid)
    if not sid:
        abrir = OC_CFG / 'abrir.py'
        if not abrir.is_file(): return {'ok': False, 'erro': 'Nao achei o abrir.py em ~/.config/opencode. Rode o instalar.bat de novo.'}
        try:
            r = subprocess.run([python_console(), str(abrir), 'diretor'], cwd=cwd, capture_output=True, text=True,
                               timeout=55, creationflags=SEM_JANELA, encoding='utf-8', errors='replace')
        except subprocess.TimeoutExpired: return {'ok': False, 'erro': 'O OpenCode demorou demais para criar a sessao.'}
        except OSError as e: return {'ok': False, 'erro': f'Nao consegui preparar a sessao: {e}'}
        sid = next((l.strip() for l in (r.stdout or '').splitlines() if re.fullmatch(r'[\w-]+', l.strip())), '')
        if not sid:
            linhas = [l.strip() for l in ((r.stderr or '') + '\n' + (r.stdout or '')).splitlines() if l.strip()]
            return {'ok': False, 'erro': linhas[-1] if linhas else 'Nao consegui criar a sessao do Diretor.'}
    try:
        subprocess.Popen([_oc_exe(), '--session', sid, '--auto'], cwd=cwd,
                         creationflags=getattr(subprocess, 'CREATE_NEW_CONSOLE', 0))
    except OSError as e:
        return {'ok': False, 'erro': f'A sessao foi criada, mas nao consegui abrir o terminal: {e}'}
    return {'ok': True, 'erro': None, 'sessao': sid, 'projeto': cwd, 'reusou': reusou}


# ---- Limites da conta OpenRouter
def chave_openrouter():
    try:
        a = json.loads(OC_AUTH.read_text(encoding='utf-8'))
        k = (a.get('openrouter') or {}).get('key') if isinstance(a, dict) else ''
        if k: return str(k)
    except (OSError, ValueError, AttributeError): pass
    return os.environ.get('OPENROUTER_API_KEY') or ''


cache_or = {'em': 0, 'dados': None}


def openrouter():
    if time.time() - cache_or['em'] < 60 and cache_or['dados'] is not None: return cache_or['dados']
    chave = chave_openrouter()
    r = {'usado': None, 'limite': None, 'restante': None, 'hoje': None, 'semana': None, 'mes': None, 'free_tier': None, 'erro': None}
    if not chave: r['erro'] = 'Chave do OpenRouter não encontrada (rode o instalador de novo ou use /connect no OpenCode).'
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
    return {'claude': None, 'openrouter': o,
            'avisos': ['Quantos pedidos :free você já usou hoje a OpenRouter não informa pela API.']}


class Pagina(BaseHTTPRequestHandler):
    def local(self):
        return self.headers.get('Host') in (f'127.0.0.1:{PORTA}', f'localhost:{PORTA}')

    def do_GET(self):
        if not self.local(): return self.send_error(403)
        if self.path == '/':
            corpo = (AQUI / 'painel.html').read_bytes().replace(b'__TOKEN__', TOKEN.encode()).replace(b'__VOZ__', b'1' if VOZ else b'')
            tipo = 'text/html; charset=utf-8'
        elif self.path == '/dados': corpo, tipo = json.dumps(estado(), ensure_ascii=False).encode(), 'application/json; charset=utf-8'
        elif self.path.startswith('/conversa/') and self.path.count('/') == 2:
            corpo = json.dumps({'msgs': conversa(self.path[10:])}, ensure_ascii=False).encode(); tipo = 'application/json; charset=utf-8'
        elif self.path == '/limites': corpo, tipo = json.dumps(limites(), ensure_ascii=False).encode(), 'application/json; charset=utf-8'
        elif self.path == '/enviados': corpo, tipo = json.dumps(enviados(), ensure_ascii=False).encode(), 'application/json; charset=utf-8'
        elif self.path == '/projetos': corpo, tipo = json.dumps({'projetos': projetos_recentes()}, ensure_ascii=False).encode(), 'application/json; charset=utf-8'
        elif self.path.startswith('/img/') and self.path[5:] in imagens:
            arq = imagens[self.path[5:]]
            try: corpo, tipo = Path(arq).read_bytes(), IMAGEM[Path(arq).suffix.lower()]
            except (OSError, KeyError): return self.send_error(404)
        elif self.path.startswith('/ativos/') or self.path.startswith('/vendor/'):
            rel = urllib.parse.unquote(self.path[8:] if self.path.startswith('/ativos/') else 'vendor/' + self.path[8:])
            base = (AQUI / 'ativos').resolve()
            try: alvo = (base / rel).resolve()
            except (OSError, ValueError): return self.send_error(404)
            if base not in alvo.parents or not alvo.is_file(): return self.send_error(404)
            tipo = ATIVOS_TIPO.get(alvo.suffix.lower())
            if not tipo: return self.send_error(404)
            try: corpo = alvo.read_bytes()
            except OSError: return self.send_error(404)
        else: return self.send_error(404)
        self.responder(corpo, tipo)

    def do_POST(self):
        origem = self.headers.get('Origin')
        if not self.local() or self.path not in ('/enviar', '/form', '/projeto', '/pasta') or self.headers.get('X-Token') != TOKEN \
                or (origem and origem not in (f'http://127.0.0.1:{PORTA}', f'http://localhost:{PORTA}')): return self.send_error(403)
        try:
            tam = int(self.headers.get('Content-Length') or 0)
            d = json.loads(self.rfile.read(min(tam, 40_000_000)) or b'{}')
            if self.path == '/enviar':
                erro = enviar(d.get('sessao'), d.get('texto'), d.get('imagens'))
                r = {'ok': not erro, 'erro': erro or None}
            elif self.path == '/form':
                erro = responder_form(d.get('sessao'), d.get('formulario'), d.get('respostas'), d.get('acao') or 'responder')
                r = {'ok': not erro, 'erro': erro or None}
            elif self.path == '/projeto':
                r = abrir_projeto(d.get('caminho'), bool(d.get('nova')))
            else:
                r = escolher_pasta(d.get('inicial'))
        except (ValueError, AttributeError):
            r = {'ok': False, 'erro': 'Pedido inválido.'}
        self.responder(json.dumps(r, ensure_ascii=False).encode(), 'application/json; charset=utf-8')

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


def ler_json(arq):
    try: return json.loads(arq.read_text(encoding='utf-8'))
    except (OSError, ValueError): return None


def main():
    try: srv = Servidor(('127.0.0.1', PORTA), Pagina)
    except OSError: return          # ja tem um painel aberto, ele mostra esta sessao tambem
    if '--servidor' in sys.argv: return srv.serve_forever()
    import webview
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('OpenCodeEmpresa')    # icone proprio na barra
    jan = webview.create_window('OpenCode Empresa', f'http://127.0.0.1:{PORTA}/', min_size=(560, 420), background_color='#0b0b14', **lugar())
    jan.events.closing += lambda: guardar_lugar(jan)
    webview.start(icon=str(AQUI / 'painel.ico'))
    os._exit(0)                     # janela fechada: encerra o servidor


def main_seguro():
    """Com pythonw o erro some sem aviso: grava em erro.log (pasta de dados) para achar a causa."""
    try: main()
    except Exception:
        import traceback
        DADOS.mkdir(parents=True, exist_ok=True)
        (DADOS / 'erro.log').write_text(datetime.now().isoformat() + '\n' + traceback.format_exc(), encoding='utf-8')


if __name__ == '__main__': main_seguro()
