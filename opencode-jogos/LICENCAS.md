# Licenças dos componentes vendorizados

Este pacote inclui skills e modelos de projetos externos, copiados sem alteração de conteúdo, com versão fixa.
Os textos completos das licenças ficam na pasta `LICENCAS/` e dentro de cada modelo.

## Skills (`skills/`)

| Origem | Commit | Licença | O que foi usado |
|---|---|---|---|
| [gamedev-skills/awesome-gamedev-agent-skills](https://github.com/gamedev-skills/awesome-gamedev-agent-skills) | `2edd54a` | Apache-2.0 | `router/` + 13 skills de `workflows/` e `disciplines/` + 16 de `godot/` + 7 de `web-engines/` |
| [Xyloforge/claude-game-skills](https://github.com/Xyloforge/claude-game-skills) | `e5ef9c2` | MIT | `game-detail-bar`, `game-asset-pipeline` |

- Texto Apache-2.0: `LICENCAS/awesome-gamedev-agent-skills-LICENSE.txt`
- Aviso (NOTICE) Apache-2.0: `LICENCAS/awesome-gamedev-agent-skills-NOTICE.txt`
- Texto MIT: `LICENCAS/claude-game-skills-LICENSE.txt`

Skills da base Apache-2.0 (diretório original → nome instalado):

- `router` → `router`
- `workflows/`: `game-loop`, `game-docs`
- `disciplines/`: `game-feel`, `game-ui-ux`, `camera-systems`, `audio-design`, `create-game-assets`, `game-visuals`, `game-ai`, `save-systems`, `level-design`, `procedural-gen`, `performance-optimization`
- `godot/`: `godot-gdscript`, `godot-nodes-scenes`, `godot-signals-groups`, `godot-2d-movement`, `godot-tilemap`, `godot-physics`, `godot-ui-control`, `godot-animation`, `godot-shaders`, `godot-3d-essentials`, `godot-resources`, `godot-audio`, `godot-multiplayer`, `godot-export`, `godot-csharp`, `godot-gdscript-headless-testing`
- `web-engines/`: `web-game-playtest`, `phaser-core`, `phaser-arcade-physics`, `pixijs-rendering`, `threejs-scene-setup`, `threejs-gltf-loading`, `threejs-materials-lighting`

Skills complementares MIT: `game-detail-bar`, `game-asset-pipeline`.

## Modelos (`modelos/`)

| Modelo | Origem | Commit | Licença |
|---|---|---|---|
| `godot-2d` | [Windy-Codes/2d-platformer-template](https://github.com/Windy-Codes/2d-platformer-template) | `7d7aa62` | MIT (cópia em `modelos/godot-2d/LICENSE`) |
| `phaser-vite-ts` | [phaserjs/template-vite-ts](https://github.com/phaserjs/template-vite-ts) | `d1d7d58` | MIT (cópia em `modelos/phaser-vite-ts/LICENSE`) |
| `phaser-react-ts` | [phaserjs/template-react-ts](https://github.com/phaserjs/template-react-ts) | `c726597` | MIT (cópia em `modelos/phaser-react-ts/LICENSE`) |
| `pixi-vite-ts` | opencode-jogos (próprio) | — | MIT |
| `three-vite-ts` | opencode-jogos (próprio) | — | MIT |

Os modelos externos foram copiados sem alteração de código; pastas de CI, `.vscode` e artefatos de build foram removidas.

## Dependências baixadas pelo npm nos modelos web

Não são redistribuídas neste pacote; cada projeto baixa ao rodar `npm install`:

- Phaser — MIT
- PixiJS — MIT
- three.js — MIT
- Vite — MIT
- TypeScript — Apache-2.0
- React — MIT (somente `phaser-react-ts`)

## Regra para assets dentro dos jogos

Assets externos usados em um jogo (imagens, sons, fontes) são registrados pelo Artista em
`memoria/jogos/LICENCAS.md` do projeto, com nome, origem, autor, licença e link.
Licença desconhecida não entra em release.
