"""Cria um projeto de jogo novo a partir dos modelos da opencode-jogos.

Uso:
  criar-jogo                      lista os modelos disponiveis
  criar-jogo <modelo> <pasta>     copia o modelo para <pasta> (nao sobrescreve pasta existente)

Modelos: godot-2d, phaser-vite-ts, phaser-react-ts, pixi-vite-ts, three-vite-ts.
"""
import os, shutil, sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DESCRICAO = {
    'godot-2d': 'Godot 4.7+, plataforma 2D em pixel art (MIT, Windy-Codes)',
    'phaser-vite-ts': 'Phaser 3 + Vite + TypeScript, vazio para comecar (MIT, Phaser Studio)',
    'phaser-react-ts': 'Phaser 3 + React + Vite + TypeScript (MIT, Phaser Studio)',
    'pixi-vite-ts': 'PixiJS 8 + Vite + TypeScript, colete pontos (MIT, opencode-jogos)',
    'three-vite-ts': 'three.js + Vite + TypeScript, cena 3D colete pontos (MIT, opencode-jogos)',
}
IGNORAR = shutil.ignore_patterns('node_modules', 'dist', '__pycache__', '.DS_Store', '*.log')


def pasta_modelos():
    for c in (AQUI / 'modelos-jogos', AQUI / 'modelos'):
        if c.is_dir(): return c
    env = os.environ.get('JOGOS_MODELOS')
    if env and Path(env).is_dir(): return Path(env)
    return None


def main():
    base = pasta_modelos()
    if not base:
        print('Nao achei a pasta de modelos. Rode instalar.bat de novo.', file=sys.stderr)
        return 1
    if len(sys.argv) < 3:
        print('Uso: criar-jogo <modelo> <pasta>')
        print('Modelos:')
        for n in sorted(DESCRICAO):
            if (base / n).is_dir(): print(f'  {n:<18} {DESCRICAO[n]}')
        return 0
    modelo, destino = sys.argv[1].strip(), Path(sys.argv[2]).expanduser()
    if modelo not in DESCRICAO or not (base / modelo).is_dir():
        print(f'modelo invalido: {modelo}. Use um de: {", ".join(sorted(DESCRICAO))}', file=sys.stderr)
        return 2
    if destino.exists() and (not destino.is_dir() or any(destino.iterdir())):
        print(f'destino ja existe e nao esta vazio: {destino}', file=sys.stderr)
        return 2
    shutil.copytree(base / modelo, destino, ignore=IGNORAR, dirs_exist_ok=True)
    print(f'Projeto criado em {destino.resolve()}')
    print('Como rodar:')
    if modelo == 'godot-2d':
        print('  Abra project.godot no Godot 4.7 ou mais novo e aperte F5.')
    else:
        print(f'  cd "{destino}"')
        print('  npm install')
        print('  npm run dev')
        print('  npm run build   (gerar build de producao)')
    print('Depois entre na pasta e rode:  opencode-jogos')
    return 0


if __name__ == '__main__':
    sys.exit(main())
