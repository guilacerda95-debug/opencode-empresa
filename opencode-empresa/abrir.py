"""Prepara uma sessao nova do OpenCode no diretorio atual, ja com o agente e o modelo pedidos.
Uso: python abrir.py diretor | orquestrador
Imprime so o ID da sessao; o atalho usa esse ID em: opencode --session <id> --auto
"""
import base64, json, os, re, shutil, subprocess, sys, urllib.error, urllib.request
from pathlib import Path

AGENTES = ('diretor', 'orquestrador')
MODELO_PADRAO = 'openrouter/deepseek/deepseek-v4.1-flash-1214#high'
SEM_JANELA = getattr(subprocess, 'CREATE_NO_WINDOW', 0)


def exe():
    for c in (shutil.which('opencode'), str(Path.home() / '.opencode' / 'bin' / 'opencode.exe')):
        try:
            if c and Path(c).is_file(): return c
        except OSError: pass
    return 'opencode'


def modelo_do_agente(agente):
    for base in (Path.home() / '.config' / 'opencode' / 'agents', Path(__file__).resolve().parent.parent / 'agentes'):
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
    agente = (sys.argv[1] if len(sys.argv) > 1 else 'diretor').strip().lower()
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
