import * as THREE from 'three';

const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.shadowMap.enabled = true;
document.body.appendChild(renderer.domElement);

const scene = new THREE.Scene();
scene.background = new THREE.Color('#0b1020');
scene.fog = new THREE.Fog('#0b1020', 30, 70);

const camera = new THREE.PerspectiveCamera(55, window.innerWidth / window.innerHeight, 0.1, 200);
camera.position.set(0, 16, 20);
camera.lookAt(0, 0, 0);

const hemi = new THREE.HemisphereLight('#bfdbfe', '#1e293b', 0.9);
const sun = new THREE.DirectionalLight('#fff7ed', 2);
sun.position.set(10, 20, 8);
sun.castShadow = true;
scene.add(hemi, sun);

const ground = new THREE.Mesh(
  new THREE.PlaneGeometry(60, 60),
  new THREE.MeshStandardMaterial({ color: '#1e293b', roughness: 0.95 }),
);
ground.rotation.x = -Math.PI / 2;
ground.receiveShadow = true;
scene.add(ground);

const player = new THREE.Mesh(
  new THREE.BoxGeometry(1.6, 1.6, 1.6),
  new THREE.MeshStandardMaterial({ color: '#38bdf8', roughness: 0.4 }),
);
player.position.y = 0.8;
player.castShadow = true;
scene.add(player);

const coin = new THREE.Mesh(
  new THREE.SphereGeometry(0.55, 24, 16),
  new THREE.MeshStandardMaterial({ color: '#fbbf24', emissive: '#92400e', emissiveIntensity: 0.4 }),
);
coin.position.y = 1;
coin.castShadow = true;
scene.add(coin);

const hud = document.getElementById('hud');
let score = 0;

function placeCoin(): void {
  coin.position.x = (Math.random() - 0.5) * 32;
  coin.position.z = (Math.random() - 0.5) * 32;
}
placeCoin();

const keys = new Set<string>();
window.addEventListener('keydown', (e) => keys.add(e.key.toLowerCase()));
window.addEventListener('keyup', (e) => keys.delete(e.key.toLowerCase()));
window.addEventListener('resize', () => {
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight);
});

const clock = new THREE.Clock();
const speed = 9;

renderer.setAnimationLoop(() => {
  const dt = Math.min(clock.getDelta(), 0.05);
  const dx = (keys.has('arrowright') || keys.has('d') ? 1 : 0) - (keys.has('arrowleft') || keys.has('a') ? 1 : 0);
  const dz = (keys.has('arrowdown') || keys.has('s') ? 1 : 0) - (keys.has('arrowup') || keys.has('w') ? 1 : 0);
  player.position.x = THREE.MathUtils.clamp(player.position.x + dx * speed * dt, -28, 28);
  player.position.z = THREE.MathUtils.clamp(player.position.z + dz * speed * dt, -28, 28);
  player.rotation.y += dx * dt * 3;

  coin.rotation.y += dt * 2;
  coin.position.y = 1 + Math.sin(clock.elapsedTime * 3) * 0.15;

  if (player.position.distanceTo(coin.position) < 1.6) {
    score += 1;
    if (hud) hud.textContent = `Pontos: ${score} — WASD ou setas`;
    placeCoin();
  }

  renderer.render(scene, camera);
});
