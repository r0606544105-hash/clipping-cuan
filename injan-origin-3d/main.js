// Injan Origin — scene 3D: biji kopi & kayu manis Kerinci melayang,
// lalu saat scroll kamera terbang keluar ke lereng dan Gunung Kerinci.
import * as THREE from 'three';
import { RoomEnvironment } from './vendor/addons/RoomEnvironment.js';

const $ = (s) => document.querySelector(s);
const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const smooth = (a, b, v) => { const t = clamp((v - a) / (b - a)); return t * t * (3 - 2 * t); };
const lerp = (a, b, t) => a + (b - a) * t;

// seeded RNG: tiap kunjungan sama persis
function rng(seed) { return () => ((seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296); }
const R = rng(20260917);

/* ---------- reveal & UI (jalan walau WebGL gagal) ---------- */
const io = new IntersectionObserver((es) => es.forEach((e) => {
  if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); }
}), { rootMargin: '0px 0px -8% 0px' });
document.querySelectorAll('.rv').forEach((el, i) => {
  el.style.transitionDelay = `${(i % 4) * 70}ms`; io.observe(el);
});
if (!reduce && matchMedia('(hover:hover)').matches) {
  document.querySelectorAll('.tilt').forEach((el) => {
    el.addEventListener('pointermove', (e) => {
      const r = el.getBoundingClientRect();
      const x = (e.clientX - r.left) / r.width - 0.5, y = (e.clientY - r.top) / r.height - 0.5;
      el.style.transform = `perspective(900px) rotateY(${x * 6}deg) rotateX(${-y * 6}deg)`;
    });
    el.addEventListener('pointerleave', () => { el.style.transform = ''; });
  });
}
const film = $('#film');
const lines = [...document.querySelectorAll('.film-line')];
const seeEls = [...document.querySelectorAll('.see')];

/* ---------- renderer ---------- */
const canvas = $('#gl');
let renderer;
try {
  renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
} catch (e) {
  document.body.classList.add('ready');
  $('.hero').style.background = 'linear-gradient(rgba(42,24,16,.78),rgba(42,24,16,.78)),url(img/hero-kiri.jpg) left/50% 100% no-repeat,url(img/hero-kanan.jpg) right/50% 100% no-repeat,#2a1810';
  throw e;
}
const mobile = matchMedia('(max-width: 760px)').matches;
renderer.setPixelRatio(Math.min(devicePixelRatio, mobile ? 1.5 : 2));
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 0.95;
renderer.shadowMap.enabled = !mobile;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;

const scene = new THREE.Scene();
const pmrem = new THREE.PMREMGenerator(renderer);
scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
scene.environmentIntensity = 0.45;

const camera = new THREE.PerspectiveCamera(38, 1, 0.1, 900);
const C = new THREE.Vector3(0, 16, 6); // pusat kumpulan biji

/* ---------- warna suasana: gelap (kopi) -> kabut pagi Kerinci ---------- */
const DARK = { fog: new THREE.Color('#24140d'), top: new THREE.Color('#140b06'), hor: new THREE.Color('#3b2418'), dens: 0.055 };
const GROUND_DAY = new THREE.Color('#455433');
const DAY = { fog: new THREE.Color('#d9dccb'), top: new THREE.Color('#7fa6bf'), hor: new THREE.Color('#f3e2c2'), dens: 0.0055 };
scene.fog = new THREE.FogExp2(DARK.fog.clone(), DARK.dens);

const skyU = { uTop: { value: DARK.top.clone() }, uHor: { value: DARK.hor.clone() }, uSun: { value: new THREE.Vector3(0.35, 0.18, -1).normalize() }, uDay: { value: 0 } };
const sky = new THREE.Mesh(new THREE.SphereGeometry(600, 32, 16), new THREE.ShaderMaterial({
  side: THREE.BackSide, depthWrite: false, fog: false, uniforms: skyU,
  vertexShader: 'varying vec3 vD; void main(){ vD = normalize(position); gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); gl_Position.z = gl_Position.w; }',
  fragmentShader: `varying vec3 vD; uniform vec3 uTop,uHor,uSun; uniform float uDay;
    void main(){ float h = clamp(vD.y*1.6+0.08,0.,1.);
      vec3 c = mix(uHor,uTop,pow(h,0.7));
      float s = max(dot(normalize(vD),uSun),0.);
      c += uDay*(vec3(1.,.82,.55)*pow(s,350.)*2.2 + vec3(1.,.78,.5)*pow(s,8.)*.35);
      gl_FragColor = vec4(c,1.);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }`,
}));
sky.renderOrder = -1;
scene.add(sky);

/* ---------- cahaya ---------- */
const hemi = new THREE.HemisphereLight('#ffe9d2', '#3a2a1f', 0.5);
scene.add(hemi);
const key = new THREE.DirectionalLight('#ffd9ad', 2.6);
key.position.set(-6, 24, 14);
key.target.position.copy(C);
key.castShadow = true;
key.shadow.mapSize.set(2048, 2048);
Object.assign(key.shadow.camera, { left: -6, right: 6, top: 6, bottom: -6, near: 1, far: 40 });
key.shadow.bias = -0.0004;
scene.add(key, key.target);
const rim = new THREE.DirectionalLight('#ff9a4a', 3.2);
rim.position.set(8, 18, -6);
rim.target.position.copy(C);
scene.add(rim, rim.target);
const glow = new THREE.PointLight('#e8913f', 30, 14, 2);
glow.position.copy(C).add(new THREE.Vector3(1.5, -1, 2));
scene.add(glow);
const sun = new THREE.DirectionalLight('#fff1d8', 0);
sun.position.set(60, 50, -140);
scene.add(sun);

/* ---------- geometri biji kopi (dari kode) ---------- */
function beanGeometry() {
  const g = new THREE.SphereGeometry(1, 56, 40);
  const p = g.attributes.position, v = new THREE.Vector3();
  for (let i = 0; i < p.count; i++) {
    v.fromBufferAttribute(p, i);
    let { x, y, z } = v;
    x *= 0.66; z *= 0.46;
    if (z < 0) z *= 0.5;                     // sisi datar
    const s = 0.07 * Math.sin(y * 3.2);      // alur berbentuk S
    const along = Math.sqrt(Math.max(0, 1 - y * y));
    const groove = Math.exp(-(((x - s) / 0.085) ** 2)) * along;
    if (v.z < 0.05) z += groove * 0.17 * smooth(0.05, -0.25, v.z) - groove * 0.02;
    z += 0.04 * (1 - y * y);                 // sedikit gembung
    p.setXYZ(i, x, y, z);
  }
  g.computeVertexNormals();
  g.scale(0.34, 0.34, 0.34);
  return g;
}

/* ---------- geometri kayu manis: kulit kayu tergulung spiral ---------- */
function cinnamonGeometry(len = 2.6) {
  const pts = [], inner = [], N = 90, turns = 1.65, th = 0.022;
  for (let i = 0; i <= N; i++) {
    const t = i / N, a = t * Math.PI * 2 * turns;
    const r = 0.085 + 0.065 * t + 0.004 * Math.sin(a * 5);
    pts.push(new THREE.Vector2(Math.cos(a) * r, Math.sin(a) * r));
    inner.push(new THREE.Vector2(Math.cos(a) * (r - th), Math.sin(a) * (r - th)));
  }
  const shape = new THREE.Shape([...pts, ...inner.reverse()]);
  const g = new THREE.ExtrudeGeometry(shape, { depth: len, steps: 1, bevelEnabled: false, curveSegments: 1 });
  g.translate(0, 0, -len / 2);
  g.rotateX(Math.PI / 2); // panjang searah sumbu Y
  return g;
}

function canvasTex(w, h, draw) {
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.anisotropy = 4;
  return t;
}
const barkMap = canvasTex(256, 512, (g, w, h) => {
  g.fillStyle = '#a9592a'; g.fillRect(0, 0, w, h);
  for (let i = 0; i < 380; i++) {
    const x = R() * w, l = 40 + R() * 300, y = R() * h;
    g.fillStyle = R() < 0.5 ? `rgba(70,28,10,${0.15 + R() * 0.3})` : `rgba(214,140,80,${0.1 + R() * 0.25})`;
    g.fillRect(x, y, 1 + R() * 3, l);
  }
});
barkMap.colorSpace = THREE.SRGBColorSpace;
barkMap.repeat.set(3, 0.5);

const beanMat = new THREE.MeshPhysicalMaterial({ color: '#ffffff', roughness: 0.42, clearcoat: 0.35, clearcoatRoughness: 0.5, sheen: 0.3, sheenColor: new THREE.Color('#b07040') });
const barkMat = new THREE.MeshStandardMaterial({ color: '#ffffff', map: barkMap, bumpMap: barkMap, bumpScale: 1.4, roughness: 0.78 });

/* ---------- kumpulan biji & batang (instancing: 2 draw call) ---------- */
const cluster = new THREE.Group();
cluster.position.copy(C);
scene.add(cluster);

const NB = mobile ? 60 : 90, NC = mobile ? 9 : 13;
const beans = new THREE.InstancedMesh(beanGeometry(), beanMat, NB);
const sticks = new THREE.InstancedMesh(cinnamonGeometry(), barkMat, NC);
beans.castShadow = beans.receiveShadow = sticks.castShadow = sticks.receiveShadow = true;
beans.frustumCulled = sticks.frustumCulled = false;
cluster.add(beans, sticks);

const roast = ['#3a1c0f', '#4a2414', '#5b2d18', '#6b3a1e', '#42200f'].map((c) => new THREE.Color(c));
const green = ['#7f8450', '#737a47', '#8a8a5c', '#6b7244'].map((c) => new THREE.Color(c));
function makeItems(n, isStick) {
  const out = [];
  for (let i = 0; i < n; i++) {
    const u = R() * 2 - 1, a = R() * Math.PI * 2;
    const rad = isStick ? 1.3 + R() * 1.3 : 0.5 + Math.pow(R(), 0.7) * 2.3;
    const dir = new THREE.Vector3(Math.sqrt(1 - u * u) * Math.cos(a), u * 0.75, Math.sqrt(1 - u * u) * Math.sin(a));
    out.push({
      dir, rad, ang: Math.atan2(dir.z, dir.x), y: dir.y * rad,
      orbit: (0.05 + R() * 0.08) * (R() < 0.15 ? -1 : 1),
      axis: new THREE.Vector3(R() - 0.5, R() - 0.5, R() - 0.5).normalize(),
      spin: (0.2 + R() * 0.6) * (R() < 0.5 ? -1 : 1), rot0: R() * 6.28,
      scale: isStick ? 0.75 + R() * 0.4 : 0.75 + R() * 0.55,
      fall: 0.6 + R() * 0.8, bob: R() * 6.28,
    });
  }
  return out;
}
const B = makeItems(NB, false), S = makeItems(NC, true);
B.forEach((b, i) => beans.setColorAt(i, (R() < 0.3 ? green : roast)[Math.floor(R() * 4)]));
S.forEach((s, i) => sticks.setColorAt(i, new THREE.Color().setHSL(0.065 + R() * 0.02, 0.45 + R() * 0.15, 0.62 + R() * 0.2)));

const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), q2 = new THREE.Quaternion(), pos = new THREE.Vector3(), scl = new THREE.Vector3();
const yAxis = new THREE.Vector3(0, 1, 0);
function placeItems(mesh, items, t, burst) {
  items.forEach((it, i) => {
    const a = it.ang + t * it.orbit;
    const r = it.rad * (1 + burst * (2.5 + it.fall * 3));
    pos.set(Math.cos(a) * r * Math.sqrt(1 - it.dir.y ** 2) * 1.25,
      it.y * (1 + burst * 2) + Math.sin(t * 0.8 + it.bob) * 0.08 - burst * burst * it.fall * 22,
      Math.sin(a) * r * Math.sqrt(1 - it.dir.y ** 2));
    q.setFromAxisAngle(it.axis, it.rot0 + t * it.spin * (1 + burst * 3));
    q2.setFromAxisAngle(yAxis, a); q.premultiply(q2);
    const s = it.scale * (1 - burst * 0.25);
    m4.compose(pos, q, scl.set(s, s, s));
    mesh.setMatrixAt(i, m4);
  });
  mesh.instanceMatrix.needsUpdate = true;
}

/* ---------- lanskap Kerinci: lereng, danau, gunung ---------- */
function hash(x, z) { const s = Math.sin(x * 127.1 + z * 311.7) * 43758.5453; return s - Math.floor(s); }
function vnoise(x, z) {
  const xi = Math.floor(x), zi = Math.floor(z), xf = x - xi, zf = z - zi;
  const u = xf * xf * (3 - 2 * xf), v = zf * zf * (3 - 2 * zf);
  return lerp(lerp(hash(xi, zi), hash(xi + 1, zi), u), lerp(hash(xi, zi + 1), hash(xi + 1, zi + 1), u), v);
}
function fbm(x, z) { let s = 0, a = 1, f = 1; for (let i = 0; i < 5; i++) { s += a * vnoise(x * f, z * f); a *= 0.5; f *= 2.03; } return s / 1.94; }
const VOLC = new THREE.Vector2(26, -170), LAKE = new THREE.Vector2(-14, -58);
function height(x, z) {
  let h = fbm(x * 0.035, z * 0.035) * 9 - 2;
  h += Math.max(0, Math.abs(x + Math.sin(z * 0.03) * 12) - 22) * 0.38;            // dinding lembah
  const dv = Math.hypot(x - VOLC.x, z - VOLC.y);
  h += 70 * Math.pow(Math.max(0, 1 - dv / 95), 1.7) - 6 * Math.max(0, 1 - dv / 7); // Gunung Kerinci + kawah
  const dl = Math.hypot((x - LAKE.x) * 0.8, z - LAKE.y);
  h -= 6 * smooth(22, 8, dl);                                                       // Danau Kerinci
  return h;
}
const terrainGeo = new THREE.PlaneGeometry(420, 420, mobile ? 140 : 220, mobile ? 140 : 220);
terrainGeo.rotateX(-Math.PI / 2);
terrainGeo.translate(0, 0, -150);
{
  const p = terrainGeo.attributes.position, col = [];
  const cLow = new THREE.Color('#5d7d3f'), cMid = new THREE.Color('#40603a'), cHigh = new THREE.Color('#33502f'), cRock = new THREE.Color('#6f665c'), cSand = new THREE.Color('#9b9068');
  const c = new THREE.Color();
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i), z = p.getZ(i), h = height(x, z);
    p.setY(i, h);
    const n = hash(x * 3.1, z * 2.7) * 0.12;
    if (h < 0.6) c.copy(cSand); else if (h < 6) c.copy(cLow).lerp(cMid, h / 6); else if (h < 34) c.copy(cMid).lerp(cHigh, (h - 6) / 28); else c.copy(cHigh).lerp(cRock, smooth(34, 48, h));
    c.offsetHSL(0, 0, n - 0.06);
    col.push(c.r, c.g, c.b);
  }
  terrainGeo.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
  terrainGeo.computeVertexNormals();
}
const terrain = new THREE.Mesh(terrainGeo, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 1, flatShading: true }));
terrain.receiveShadow = true;
scene.add(terrain);

const lake = new THREE.Mesh(new THREE.CircleGeometry(30, 48), new THREE.MeshStandardMaterial({ color: '#6f8f96', roughness: 0.12, metalness: 0.1, transparent: true, opacity: 0.92 }));
lake.rotation.x = -Math.PI / 2; lake.position.set(LAKE.x, 0.15, LAKE.y); lake.scale.set(1.25, 1, 1);
scene.add(lake);

// pepohonan: kerucut instanced di lereng (1 draw call)
{
  const geo = new THREE.ConeGeometry(1, 3.2, 6); geo.translate(0, 1.6, 0);
  const NT = mobile ? 900 : 2200;
  const trees = new THREE.InstancedMesh(geo, new THREE.MeshStandardMaterial({ roughness: 0.9, flatShading: true }), NT);
  let n = 0, tries = 0; const tc = new THREE.Color();
  while (n < NT && tries++ < NT * 8) {
    const x = (R() - 0.5) * 400, z = -R() * 330 + 30, h = height(x, z);
    if (h < 1.2 || h > 40 || fbm(x * 0.06 + 9, z * 0.06) < 0.42) continue;
    const s = 0.6 + R() * 0.9;
    m4.compose(pos.set(x, h - 0.2, z), q.identity(), scl.set(s, s * (0.8 + R() * 0.6), s));
    trees.setMatrixAt(n, m4);
    trees.setColorAt(n++, tc.setHSL(0.27 + R() * 0.06, 0.35, 0.16 + R() * 0.1));
  }
  trees.count = n;
  scene.add(trees);
}

/* ---------- kamera: hero -> terbang ke lembah ---------- */
const camA = new THREE.Vector3(), lookA = new THREE.Vector3();
const camB = new THREE.Vector3(-4, 30, 48), lookB = new THREE.Vector3(10, 12, -110);
const camPos = new THREE.Vector3(), camLook = new THREE.Vector3(), tmp = new THREE.Vector3();
let aspect = 1;
function resize() {
  const w = innerWidth, h = innerHeight;
  renderer.setSize(w, h, false);
  aspect = w / h;
  camera.aspect = aspect;
  // layar tegak: lebarkan FOV agar kumpulan biji tidak terpotong
  camera.fov = aspect < 1 ? 2 * Math.atan(Math.tan(THREE.MathUtils.degToRad(19)) / aspect * 0.62) * 180 / Math.PI : 38;
  camera.updateProjectionMatrix();
  const xoff = aspect > 1 ? -Math.min(3.6, (aspect - 0.9) * 2.9) : 0;
  const yoff = aspect < 1 ? -1.9 : 0;
  camA.copy(C).add(tmp.set(0, 0.4, aspect < 1 ? 11.5 : 10.5));
  lookA.copy(C).add(tmp.set(xoff, yoff, 0));
}
addEventListener('resize', resize);
resize();

const mouse = { x: 0, y: 0, sx: 0, sy: 0 };
addEventListener('pointermove', (e) => { mouse.x = e.clientX / innerWidth - 0.5; mouse.y = e.clientY / innerHeight - 0.5; });

let sp = { hero: 0, film: 0 }, ss = { hero: 0, film: 0 };
function readScroll() {
  sp.hero = clamp(scrollY / innerHeight);
  const r = film.getBoundingClientRect();
  sp.film = clamp(-r.top / (r.height - innerHeight));
}
addEventListener('scroll', readScroll, { passive: true });
readScroll(); ss = { ...sp };

function visible() {
  return seeEls.some((el) => { const r = el.getBoundingClientRect(); return r.bottom > 0 && r.top < innerHeight; });
}

/* ---------- frame loop ---------- */
const clock = new THREE.Clock();
let t = 0, wasVisible = true;
function frame() {
  requestAnimationFrame(frame);
  const dt = Math.min(clock.getDelta(), 0.05);
  const vis = visible();
  if (!vis) { wasVisible = false; return; }
  if (!wasVisible) { ss = { ...sp }; wasVisible = true; }
  if (!reduce) t += dt;
  const k = reduce ? 1 : 1 - Math.pow(0.0015, dt);       // scroll halus
  ss.hero = lerp(ss.hero, sp.hero, k); ss.film = lerp(ss.film, sp.film, k);
  mouse.sx = lerp(mouse.sx, mouse.x, 1 - Math.pow(0.02, dt)); mouse.sy = lerp(mouse.sy, mouse.y, 1 - Math.pow(0.02, dt));

  const f = ss.film, burst = smooth(0.02, 0.7, f), fly = smooth(0.0, 0.85, f), day = smooth(0.05, 0.5, f);

  // biji & batang
  placeItems(beans, B, t + ss.hero * 4, burst);
  placeItems(sticks, S, t * 0.7 + ss.hero * 3, burst);
  cluster.rotation.set(mouse.sy * 0.25 + 0.15, t * 0.06 + ss.hero * 1.4 + mouse.sx * 0.4, 0.1);

  // kamera
  camPos.copy(camA).add(tmp.set(0, -ss.hero * 0.8, -ss.hero * 1.6));
  camLook.copy(lookA);
  // naik melengkung di tengah penerbangan
  const arc = Math.sin(fly * Math.PI) * 10;
  camPos.lerp(camB, fly).y += arc;
  camLook.lerp(lookB, smooth(0.0, 0.7, f));
  camPos.x += mouse.sx * (0.6 + fly * 3); camPos.y -= mouse.sy * (0.4 + fly * 2);
  camera.position.copy(camPos);
  camera.lookAt(camLook);

  // suasana
  scene.fog.color.copy(DARK.fog).lerp(DAY.fog, day);
  scene.fog.density = lerp(DARK.dens, DAY.dens, Math.pow(day, 0.6));
  skyU.uTop.value.copy(DARK.top).lerp(DAY.top, day);
  skyU.uHor.value.copy(DARK.hor).lerp(DAY.hor, day);
  skyU.uDay.value = day;
  sky.position.copy(camera.position);
  hemi.intensity = lerp(0.5, 1.5, day);
  hemi.groundColor.set('#3a2a1f').lerp(GROUND_DAY, day);
  key.intensity = lerp(2.6, 1.2, day);
  rim.intensity = lerp(3.2, 0.6, day);
  glow.intensity = lerp(30, 0, day);
  sun.intensity = lerp(0, 2.4, day);
  renderer.toneMappingExposure = lerp(0.95, 1.0, day);
  scene.environmentIntensity = lerp(0.45, 0.7, day);

  // teks film
  lines.forEach((el) => { const a = +el.dataset.at; el.classList.toggle('on', f > a && f < a + 0.26 || (a > 0.6 && f >= a)); });

  renderer.render(scene, camera);
}
renderer.compile(scene, camera);
frame();
requestAnimationFrame(() => document.body.classList.add('ready'));
window.__app = { renderer, scene, camera };
window.__ready = true;
