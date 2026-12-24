r"""Prepara uma sessao nova do modo jogos do OpenCode no diretorio atual, ja com o agente e o modelo pedidos.
Uso: python abrir-jogos.py orquestrador | brainstorm
Antes de abrir a sessao, sincroniza os agentes do estudio com .opencode\agents do projeto (copia os que faltam e atualiza os desatualizados).
Tambem sincroniza as skills de jogo com .opencode\skills, escolhendo pelo motor detectado: project.godot -> Godot; phaser/pixi.js/three no package.json -> Web; senao -> comuns + Godot + Web.
Imprime so o ID da sessao; o atalho usa esse ID em: opencode --session <id> --auto
"""
import base64, json, os, re, shutil, subprocess, sys, urllib.error, urllib.request
from pathlib import Path

AGENTES = ('orquestrador', 'brainstorm')
MODELO_PADRAO = 'openrouter/deepseek/deepseek-v4.1-flash-1214#high'
MESTRA = Path.home() / '.config' / 'opencode' / 'agentes-jogos'     # copia mestre dos agentes do estudio
MESTRA_SKILLS = Path.home() / '.config' / 'opencode' / 'skills-jogos'  # copia mestre das skills
SKILLS_GODOT = ('godot-',)
SKILLS_WEB = ('phaser-', 'pixijs-', 'threejs-', 'web-game-playtest')
DEPS_WEB = ('phaser', 'pixi.js', 'pixi.js-legacy', 'three')
SEM_JANELA = getattr(subprocess, 'CREATE_NO_WINDOW', 0)


def exe():
    for c in (shutil.which('opencode'), str(Path.home() / '.opencode' / 'bin' / 'opencode.exe')):
        try:
            if c and Path(c).is_file(): return c
        except OSError: pass
    return 'opencode'


def garantir_agentes():
    """Sincroniza os agentes do estudio com .opencode\\agents do projeto, atualizando os desatualizados."""
    if not MESTRA.is_dir(): return
    alvo = Path.cwd() / '.opencode' / 'agents'
    alvo.mkdir(parents=True, exist_ok=True)
    for f in MESTRA.glob('*.md'):
        d = alvo / f.name
        if not d.is_file() or d.read_bytes() != f.read_bytes(): shutil.copy2(f, d)


def detectar_engine():
    """'godot', 'web' ou None (pasta sem motor reconhecido)."""
    pasta = Path.cwd()
    if (pasta / 'project.godot').is_file(): return 'godot'
    try: pkg = json.loads((pasta / 'package.json').read_text(encoding='utf-8-sig', errors='replace'))
    except (OSError, ValueError): pkg = {}
    deps = {}
    if isinstance(pkg, dict):
        for k in ('dependencies', 'devDependencies'):
            if isinstance(pkg.get(k), dict): deps.update(pkg[k])
    if any(d in deps for d in DEPS_WEB): return 'web'
    return None


def skills_permitidas(engine):
    if engine == 'godot': return lambda n: not n.startswith(SKILLS_WEB)
    if engine == 'web': return lambda n: not n.startswith(SKILLS_GODOT)
    return lambda n: True


def garantir_skills():
    """Sincroniza as skills do jogo com .opencode\\skills do projeto, conforme o motor detectado."""
    if not MESTRA_SKILLS.is_dir(): return
    permitir = skills_permitidas(detectar_engine())
    alvo = Path.cwd() / '.opencode' / 'skills'
    for pasta in sorted(MESTRA_SKILLS.iterdir()):
        if not pasta.is_dir() or not permitir(pasta.name) or not (pasta / 'SKILL.md').is_file(): continue
        for f in pasta.rglob('*'):
            if not f.is_file(): continue
            d = alvo / pasta.name / f.relative_to(pasta)
            try:
                if d.is_file() and d.read_bytes() == f.read_bytes(): continue
                d.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, d)
            except OSError: pass


def modelo_do_agente(agente):
    for base in (Path.cwd() / '.opencode' / 'agents', MESTRA, Path(__file__).resolve().parent.parent / 'agentes'):
        try: txt = (base / f'{agente}.md').read_text(encoding='utf-8', errors='replace')
        except OSError: continue
        m = re.search(r'^model:\s*["\']?([^\s"\']+)', txt, re.M)
        if m: return m.group(1)
    return MODELO_PADRAO


def separar_modelo(ref):
    prov, _, mid = str(ref or '').strip().partition('/')
    if not prov or not mid: prov, _, mid = MODELO_PADRAO.partition('/')
    base, _, variante = mid.partition('#')
    return prov, base, variante.strip()


def main():
    agente = (sys.argv[1] if len(sys.argv) > 1 else 'orquestrador').strip().lower()
    if agente not in AGENTES:
        print('agente invalido', file=sys.stderr); return 2
    ex = exe()
    cfg = Path.home() / '.config' / 'opencode'
    url = ''
    try:        # inicia/consulta o servico em segundo plano e pega a URL
        r = subprocess.run([ex, 'api', 'get', '/api/info'], capture_output=True, text=True, timeout=25,
                           creationflags=SEM_JANELA, encoding='utf-8', errors='replace')
        url = str((json.loads(r.stdout or '{}').get('urls') or [''])[0]).rstrip('/')
    except Exception: pass
    if not url:
        try:
            r = subprocess.run([ex, 'service', 'status'], capture_output=True, text=True, timeout=8,
                               creationflags=SEM_JANELA, encoding='utf-8', errors='replace')
            m = re.search(r'http://127\.0\.0\.1:\d+', (r.stdout or '') + (r.stderr or ''))
            if m: url = m.group(0)
        except Exception: pass
    if not url:
        print('servico do OpenCode nao encontrado', file=sys.stderr); return 1
    try: pw = str(json.loads((cfg / 'service.json').read_text(encoding='utf-8')).get('password') or '')
    except (OSError, ValueError): pw = ''
    garantir_agentes()
    garantir_skills()
    prov, mid, variante = separar_modelo(modelo_do_agente(agente))
    modelo = {'providerID': prov, 'id': mid}
    if variante: modelo['variant'] = variante
    corpo = {'agent': agente, 'model': modelo, 'location': {'directory': os.getcwd()}}
    auth = base64.b64encode(('opencode:' + pw).encode('utf-8')).decode('ascii')
    req = urllib.request.Request(url + '/api/session', data=json.dumps(corpo).encode('utf-8'), method='POST',
                                 headers={'Authorization': 'Basic ' + auth, 'Content-Type': 'application/json', 'Accept': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp: d = json.loads(resp.read() or b'{}')
        sid = str((d.get('data') or {}).get('id') or '')
    except urllib.error.HTTPError as e:
        try: msg = json.loads(e.read() or b'{}').get('message') or f'erro {e.code}'
        except Exception: msg = f'erro {e.code}'
        print(msg, file=sys.stderr); return 1
    except Exception as e:
        print(f'falha ao falar com o OpenCode: {e}', file=sys.stderr); return 1
    if not re.fullmatch(r'[\w-]+', sid):
        print('resposta sem id de sessao', file=sys.stderr); return 1
    print(sid)
    return 0


if __name__ == '__main__':
    sys.exit(main())
