import { Application, Graphics, Text, TextStyle } from 'pixi.js';

const app = new Application();
await app.init({ background: '#101425', resizeTo: window, antialias: true });
document.body.appendChild(app.canvas);

const player = new Graphics().roundRect(-18, -18, 36, 36, 6).fill('#38bdf8');
player.x = app.screen.width / 2;
player.y = app.screen.height / 2;

const coin = new Graphics().circle(0, 0, 12).fill('#fbbf24');
const scoreText = new Text({
  text: 'Pontos: 0',
  style: new TextStyle({ fill: '#e2e8f0', fontSize: 22, fontFamily: 'system-ui' }),
});
scoreText.position.set(16, 14);

app.stage.addChild(player, coin, scoreText);

let score = 0;
const keys = new Set<string>();

function placeCoin(): void {
  coin.x = 40 + Math.random() * Math.max(80, app.screen.width - 80);
  coin.y = 70 + Math.random() * Math.max(80, app.screen.height - 110);
}
placeCoin();

window.addEventListener('keydown', (e) => keys.add(e.key.toLowerCase()));
window.addEventListener('keyup', (e) => keys.delete(e.key.toLowerCase()));

const speed = 4;
app.ticker.add(() => {
  const dx = (keys.has('arrowright') || keys.has('d') ? 1 : 0) - (keys.has('arrowleft') || keys.has('a') ? 1 : 0);
  const dy = (keys.has('arrowdown') || keys.has('s') ? 1 : 0) - (keys.has('arrowup') || keys.has('w') ? 1 : 0);
  player.x = Math.min(app.screen.width - 18, Math.max(18, player.x + dx * speed));
  player.y = Math.min(app.screen.height - 18, Math.max(18, player.y + dy * speed));

  if (Math.hypot(player.x - coin.x, player.y - coin.y) < 30) {
    score += 1;
    scoreText.text = `Pontos: ${score}`;
    placeCoin();
  }
});
