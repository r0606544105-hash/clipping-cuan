// Injan Origin — web sinematik: satu biji kopi 3D menemani pengunjung lewat
// bab-bab yang dikunci saat scroll (GSAP ScrollTrigger + Lenis + three.js).
import * as THREE from 'three';
import { RoomEnvironment } from './vendor/addons/RoomEnvironment.js';

const { gsap, ScrollTrigger, SplitText, DrawSVGPlugin } = window;
const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
const mobile = matchMedia('(max-width: 760px)').matches;
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const ease = (t) => t * t * (3 - 2 * t);

if (!gsap || !ScrollTrigger) { document.body.classList.add('ready', 'no-motion'); throw new Error('GSAP gagal dimuat'); }
gsap.registerPlugin(ScrollTrigger, SplitText, DrawSVGPlugin);

/* ---------------- smooth scroll ---------------- */
let lenis = null;
if (!reduce && window.Lenis) {
  lenis = new window.Lenis({ duration: 1.15, smoothWheel: true, anchors: true });
  lenis.on('scroll', ScrollTrigger.update);
  gsap.ticker.add((t) => lenis.raf(t * 1000));
  gsap.ticker.lagSmoothing(0);
}

/* ---------------- three.js ---------------- */
const canvas = $('#gl');
let renderer;
try {
  renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'high-performance' });
} catch (e) { renderer = null; }

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(30, 1, 0.1, 100);
camera.position.set(0, 0, 10);
let halfH = 1, halfW = 1;

function beanGeometry(ws = 96, hs = 64) {
  const g = new THREE.SphereGeometry(1, ws, hs);
  const p = g.attributes.position, v = new THREE.Vector3();
  for (let i = 0; i < p.count; i++) {
    v.fromBufferAttribute(p, i);
    let { x, y, z } = v;
    x *= 0.66; z *= 0.48;
    if (z < 0) z *= 0.45;                        // sisi datar
    const s = 0.08 * Math.sin(y * 3.1);          // alur berbentuk S
    const along = Math.pow(Math.max(0, 1 - y * y), 0.35);
    const groove = Math.exp(-(((x - s) / 0.075) ** 2)) * along;
    if (v.z < 0.1) z += groove * 0.2 * ease(clamp((0.1 - v.z) / 0.35)) - groove * 0.015;
    z += 0.05 * (1 - y * y);
    x *= 1 + 0.03 * Math.sin(y * 2.0);           // sedikit tidak simetris, seperti biji asli
    p.setXYZ(i, x, y, z);
  }
  g.computeVertexNormals();
  return g;
}
function cinnamonGeometry(len = 3.4) {
  const pts = [], inner = [], N = 120, turns = 1.7, th = 0.03;
  for (let i = 0; i <= N; i++) {
    const t = i / N, a = t * Math.PI * 2 * turns;
    const r = 0.1 + 0.09 * t + 0.005 * Math.sin(a * 6);
    pts.push(new THREE.Vector2(Math.cos(a) * r, Math.sin(a) * r));
    inner.push(new THREE.Vector2(Math.cos(a) * (r - th), Math.sin(a) * (r - th)));
  }
  const g = new THREE.ExtrudeGeometry(new THREE.Shape([...pts, ...inner.reverse()]), { depth: len, steps: 1, bevelEnabled: false });
  g.translate(0, 0, -len / 2);
  g.rotateX(Math.PI / 2);
  return g;
}
function canvasTex(w, h, draw) {
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; return t;
}
let seed = 7; const R = () => ((seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296);

const bean = new THREE.Group(), quill = new THREE.Group(), glow = new THREE.Group();
let beanMat, wireMat, barkMat, glowMat;
if (renderer) {
  renderer.setPixelRatio(Math.min(devicePixelRatio, mobile ? 1.5 : 2));
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environmentIntensity = 0.55;

  scene.add(new THREE.HemisphereLight('#ffe7cf', '#2a1208', 0.6));
  const key = new THREE.DirectionalLight('#ffe0bd', 3.2); key.position.set(-4, 6, 6); scene.add(key);
  const rim = new THREE.DirectionalLight('#ff8a3d', 5); rim.position.set(5, 2, -4); scene.add(rim);
  const under = new THREE.DirectionalLight('#d9662a', 1.6); under.position.set(-2, -5, 2); scene.add(under);

  const bump = canvasTex(512, 512, (g, w, h) => {
    g.fillStyle = '#808080'; g.fillRect(0, 0, w, h);
    for (let i = 0; i < 9000; i++) { g.fillStyle = `rgba(${R() < 0.5 ? 0 : 255},${R() < 0.5 ? 0 : 255},0,${R() * 0.08})`; g.fillRect(R() * w, R() * h, 1 + R() * 3, 1 + R() * 3); }
  });
  beanMat = new THREE.MeshPhysicalMaterial({ color: '#5c2c14', roughness: 0.36, clearcoat: 0.55, clearcoatRoughness: 0.35, sheen: 0.4, sheenColor: new THREE.Color('#c27a43'), bumpMap: bump, bumpScale: 0.6, transparent: true });
  const solid = new THREE.Mesh(beanGeometry(), beanMat);
  wireMat = new THREE.MeshBasicMaterial({ color: '#ffffff', wireframe: true, transparent: true, opacity: 0, depthWrite: false });
  const wire = new THREE.Mesh(beanGeometry(28, 18), wireMat); wire.scale.setScalar(1.004);
  bean.add(solid, wire);

  const barkMap = canvasTex(256, 512, (g, w, h) => {
    g.fillStyle = '#b0602c'; g.fillRect(0, 0, w, h);
    for (let i = 0; i < 420; i++) {
      g.fillStyle = R() < 0.55 ? `rgba(80,30,10,${0.15 + R() * 0.3})` : `rgba(226,150,90,${0.1 + R() * 0.25})`;
      g.fillRect(R() * w, R() * h, 1 + R() * 3, 40 + R() * 300);
    }
  });
  barkMap.colorSpace = THREE.SRGBColorSpace; barkMap.repeat.set(16, 0.4);
  barkMat = new THREE.MeshStandardMaterial({ map: barkMap, bumpMap: barkMap, bumpScale: 1.5, roughness: 0.8, transparent: true });
  quill.add(new THREE.Mesh(cinnamonGeometry(), barkMat));

  const glowTex = canvasTex(256, 256, (g, w) => {
    const gr = g.createRadialGradient(w / 2, w / 2, 0, w / 2, w / 2, w / 2);
    gr.addColorStop(0, 'rgba(255,170,90,1)'); gr.addColorStop(0.35, 'rgba(230,120,50,.45)'); gr.addColorStop(1, 'rgba(200,90,30,0)');
    g.fillStyle = gr; g.fillRect(0, 0, w, w);
  });
  glowMat = new THREE.SpriteMaterial({ map: glowTex, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, opacity: 0 });
  const sprite = new THREE.Sprite(glowMat); sprite.scale.set(5, 5, 1); sprite.position.z = -1.5;
  glow.add(sprite);
  scene.add(glow, bean, quill);
}

function resize() {
  const w = innerWidth, h = innerHeight;
  camera.aspect = w / h; camera.updateProjectionMatrix();
  halfH = Math.tan(THREE.MathUtils.degToRad(15)) * 10; halfW = halfH * camera.aspect;
  if (renderer) renderer.setSize(w, h, false);
}
resize();

/* ---------------- intro & helpers ---------------- */
const intro = gsap.timeline({ paused: true });
intro.from('.hero-l', { yPercent: 40, opacity: 0, duration: 1.2, ease: 'power3.out' })
  .from('.hero-r, .hero-tag', { y: 30, opacity: 0, duration: 1, ease: 'power3.out', stagger: 0.1 }, '-=0.8')
  .from('.top, .progress', { opacity: 0, duration: 0.8 }, '-=0.8');

ScrollTrigger.batch('.rv', { start: 'top 88%', onEnter: (els) => gsap.to(els, { opacity: 1, y: 0, duration: 1, ease: 'power3.out', stagger: 0.08 }) });

const chapter = (sel, end, build) => {
  const sec = $(sel);
  const tl = gsap.timeline({ defaults: { ease: 'none' }, scrollTrigger: { trigger: sec, start: 'top top', end, pin: true, scrub: reduce ? true : 0.8, invalidateOnRefresh: true } });
  build(tl, sec);
  return tl.scrollTrigger;
};

/* ---------------- bab-bab ---------------- */
const ST = {};
ST.hero = chapter('.hero', '+=90%', (tl) => {
  tl.to('.hero-l', { x: () => -innerWidth * 0.08, opacity: 0, duration: 0.5 }, 0.45)
    .to('.hero-r', { x: () => innerWidth * 0.08, opacity: 0, duration: 0.5 }, 0.45)
    .to('.hero-tag', { opacity: 0, duration: 0.3 }, 0.5);
});

ST.headline = chapter('.headline', '+=140%', (tl, sec) => {
  const split = new SplitText($('.big-split', sec), { type: 'words,chars', wordsClass: 'w', charsClass: 'c' });
  tl.from(split.chars, { opacity: 0, yPercent: 60, filter: 'blur(8px)', stagger: 0.025, duration: 0.25 }, 0)
    .from('.mini', { opacity: 0, y: 10, duration: 0.15 }, 0.35)
    .from('.corner-r', { opacity: 0, y: 24, duration: 0.2 }, 0.45)
    .to(sec.querySelectorAll('.big-split, .mini, .corner-r'), { opacity: 0, y: -40, duration: 0.2 }, 0.85);
});

ST.grown = chapter('.grown', '+=320%', (tl, sec) => {
  const gt = $('.glow-title', sec), reel = $('.reel', sec);
  tl.from(gt, { scale: 0.7, opacity: 0, filter: 'blur(14px)', duration: 0.18 }, 0)
    .to(gt, { scale: 0.24, x: () => -innerWidth * (mobile ? 0.28 : 0.37), y: () => -innerHeight * 0.33, duration: 0.14 }, 0.24)
    .fromTo(reel, { x: () => innerWidth * 0.6 }, { x: () => -(reel.scrollWidth - innerWidth * 0.62), duration: 0.62 }, 0.3)
    .to(gt, { opacity: 0, duration: 0.06 }, 0.94);
  $$('.card', sec).forEach((c, i) => tl.from(c, { yPercent: i % 2 ? 14 : -10, rotate: i % 2 ? 3 : -3, duration: 0.3 }, 0.3 + i * 0.05));
});

ST.cine = chapter('.cine', '+=140%', (tl, sec) => {
  tl.fromTo($('.cine-img img', sec), { scale: 1.4 }, { scale: 1.02, duration: 1 }, 0)
    .from($('.cine-t', sec), { yPercent: 50, opacity: 0, duration: 0.3 }, 0.15)
    .from($('.cine-r', sec), { opacity: 0, y: 20, duration: 0.25 }, 0.3)
    .to(sec.querySelectorAll('.cine-t, .cine-r'), { opacity: 0, duration: 0.15 }, 0.85);
});

ST.thermal = chapter('.thermal', '+=180%', (tl, sec) => {
  const temp = $('.th-temp', sec), t = { v: 24 };
  tl.fromTo($$('.th-img img', sec), { scale: 1.3 }, { scale: 1.05, duration: 1 }, 0)
    .to($('.th-img.heat', sec), { clipPath: 'inset(0 0 0% 0)', duration: 0.45 }, 0.15)
    .fromTo($('.th-scan', sec), { top: '0%', opacity: 1 }, { top: '100%', duration: 0.45 }, 0.15)
    .to($('.th-scan', sec), { opacity: 0, duration: 0.04 }, 0.6)
    .to(t, { v: 47.6, duration: 0.45, onUpdate: () => { temp.textContent = `IR · ${t.v.toFixed(1)}°`; } }, 0.15)
    .from($('.th-t', sec), { opacity: 0, y: 40, duration: 0.2 }, 0.4)
    .from($('.th-tag', sec), { opacity: 0, duration: 0.15 }, 0.5)
    .to(sec.querySelectorAll('.th-t, .th-tag, .th-hud'), { opacity: 0, duration: 0.12 }, 0.88);
});

ST.blueprint = chapter('.blueprint', '+=200%', (tl, sec) => {
  tl.from($('.mat', sec), { opacity: 0, scale: 1.6, duration: 0.2 }, 0)
    .from($('.bp-head', sec), { opacity: 0, x: -40, duration: 0.15 }, 0.1)
    .from(sec.querySelectorAll('.dl'), { drawSVG: '0%', stagger: 0.04, duration: 0.3 }, 0.18)
    .from(sec.querySelectorAll('.pts circle'), { scale: 0, transformOrigin: '50% 50%', stagger: 0.02, duration: 0.1 }, 0.42)
    .from(sec.querySelectorAll('.specs li'), { opacity: 0, y: 20, stagger: 0.06, duration: 0.12 }, 0.5)
    .to(sec.querySelectorAll('.bp, .specs, .bp-head'), { opacity: 0, duration: 0.12 }, 0.88);
});

ST.macro = chapter('.macro', '+=140%', (tl, sec) => {
  tl.fromTo($('.macro-img img', sec), { scale: 1.7 }, { scale: 1.1, duration: 1 }, 0)
    .fromTo($('.floor', sec), { backgroundPosition: '0px 0px' }, { backgroundPosition: '0px 560px', duration: 1 }, 0)
    .from($('.macro-t', sec), { opacity: 0, y: 40, duration: 0.25 }, 0.15)
    .to($('.macro-t', sec), { opacity: 0, duration: 0.15 }, 0.85);
});

ST.cassia = chapter('.cassia', '+=240%', (tl, sec) => {
  const word = $('.cassia-word', sec);
  tl.fromTo($('.cassia-img img', sec), { scale: 1.25 }, { scale: 1, duration: 0.6 }, 0)
    .fromTo(word, { x: () => innerWidth }, { x: () => (innerWidth - word.offsetWidth) / 2, duration: 0.5 }, 0)
    .to($('.cassia-light', sec), { opacity: 1, duration: 0.12 }, 0.56)
    .to(word, { color: '#2a1810', duration: 0.12 }, 0.56)
    .to(sec.querySelectorAll('.cassia-eb, .cassia-p'), { opacity: 1, duration: 0.12, stagger: 0.04 }, 0.62)
    .to('.top', { color: '#2a1810', duration: 0.08 }, 0.56)
    .to('.top', { color: '#f4ede4', duration: 0.004 }, 0.996);
});

ST.lineup = chapter('.lineup', '+=160%', (tl, sec) => {
  tl.from($('.lu-word', sec), { yPercent: 60, opacity: 0, duration: 0.2 }, 0)
    .fromTo($('.lu-word span + span', sec), { x: 0, y: 0 }, { x: '0.12em', y: '-0.1em', duration: 0.6 }, 0.2)
    .from($('.lu-shelf', sec), { yPercent: 100, duration: 0.2 }, 0.05)
    .from(sec.querySelectorAll('.lu-labels p, .lu-foot'), { opacity: 0, y: 20, stagger: 0.06, duration: 0.15 }, 0.25)
    .to({}, { duration: 0.3 }, 0.7);
});

$$('.stack li').forEach((li) => gsap.to(li, { backgroundPosition: '0% 0', ease: 'none', scrollTrigger: { trigger: li, start: 'top 82%', end: 'top 42%', scrub: true } }));

ST.facts = chapter('.facts', '+=200%', (tl, sec) => {
  const row = $('.facts-row', sec);
  tl.fromTo(row, { x: () => innerWidth * 0.35 }, { x: () => -(row.scrollWidth - innerWidth), duration: 1 }, 0);
});

ST.final = chapter('.final', '+=110%', (tl, sec) => {
  tl.from($('.eyebrow', sec), { opacity: 0, y: 20, duration: 0.15 }, 0)
    .from($('.final-word', sec), { opacity: 0, scale: 0.82, filter: 'blur(16px)', duration: 0.35 }, 0.05)
    .from($('.final-cta', sec), { opacity: 0, y: 30, duration: 0.2 }, 0.3)
    .to({}, { duration: 0.5 });
});
ST.foot = ScrollTrigger.create({ trigger: '.foot', start: 'top bottom', end: 'top 55%' });

/* ---------------- keyframe biji & kayu manis ----------------
   Tiap keyframe: [bab, progres 0..1, nilai]. x,y = posisi dalam setengah layar (-1..1),
   s = ukuran relatif sisi layar terpendek. Nilai boleh berupa fungsi (dihitung ulang saat resize). */
const bpFit = () => {
  const el = $('.bp ellipse'); const r = el.getBoundingClientRect(), pin = el.closest('.pin').getBoundingClientRect();
  const cy = r.top - pin.top + r.height / 2;
  return { s: (r.height / innerHeight) * 2 * halfH / Math.min(halfW, halfH), y: -(cy / innerHeight * 2 - 1) };
};
const D = { x: 0, y: 0, s: 1, rx: 0.35, ry: 0, rz: -0.35, op: 1, wire: 0, glow: 0.55, spin: 1 };
const beanKeys = [
  ['hero', 0, { x: 0, y: mobile ? 0.04 : -0.02, s: mobile ? 1.75 : 1.5, rx: 0.25, ry: 2.5, rz: -0.45 }],
  ['hero', 1, { y: -0.05, s: mobile ? 1.5 : 1.2, rx: 0.6 }],
  ['headline', 0.15, { y: mobile ? -0.02 : -0.4, s: mobile ? 1.4 : 1.0, rx: 0.9, rz: 0.2 }],
  ['headline', 0.85, { y: mobile ? -0.05 : -0.42, s: mobile ? 1.5 : 1.12, rx: 1.4, rz: 0.4 }],
  ['grown', 0.04, { y: 0.5, s: 0.62, rx: 0.3, rz: -0.2, glow: 0.8 }],
  ['grown', 0.22, { y: 0.52, s: 0.58, glow: 0.8 }],
  ['grown', 0.34, { x: 0.15, y: 1.4, s: 0.4, op: 0, glow: 0 }],
  ['blueprint', 0.15, { x: 0, y: () => bpFit().y, s: () => bpFit().s, rx: 0, ry: Math.PI, rz: 0, op: 0, wire: 1, glow: 0, spin: 0 }],
  ['blueprint', 0.3, { op: 1, wire: 1 }],
  ['blueprint', 0.62, { op: 1, wire: 0.15, ry: Math.PI - 0.55 }],
  ['blueprint', 0.88, { op: 1, wire: 0.1, rx: 0.3, ry: Math.PI - 0.8 }],
  ['blueprint', 1, { op: 0, s: () => bpFit().s * 0.7, y: 0.5, rx: 0.8 }],
  ['lineup', 0, { x: -0.42, y: -0.6, s: 0.5, rx: 0.3, ry: 2.2, rz: -0.35, op: 0, wire: 0, glow: 0, spin: 1 }],
  ['lineup', 0.2, { y: 0.0, s: mobile ? 0.8 : 0.7, op: 1 }],
  ['lineup', 0.85, { y: 0.03, op: 1 }],
  ['lineup', 1, { y: 0.4, op: 0 }],
  ['final', 0, { x: 0, y: 0.6, s: 0.6, op: 0, rx: 0.25, ry: 2.5, rz: -0.35, wire: 0, glow: 0, spin: 1 }],
  ['final', 0.3, { y: 0.02, s: mobile ? 1.3 : 1.7, op: 1, glow: 1 }],
  ['final', 1, { y: 0, s: mobile ? 1.35 : 1.8, op: 1, glow: 1 }],
  ['foot', 1, { y: 0.9, s: 1.2, op: 0, glow: 0 }],
];
const Q0 = { x: 0.9, y: 0, s: 0, rx: 0, ry: 0, rz: 0.9, op: 0, spin: 0.6 };
const quillKeys = [
  ['cassia', 0.55, { x: 0.25, y: -0.05, s: 0.85, rx: 0.5, rz: 1.25, op: 0 }],
  ['cassia', 0.68, { x: 0.05, y: 0.0, s: 1.05, rz: 1.15, op: 1 }],
  ['cassia', 1, { x: -0.1, y: 0.05, s: 1.1, rz: 1.05, op: 1 }],
  ['lineup', 0.2, { x: 0.42, y: 0.02, s: mobile ? 0.6 : 0.5, rx: 0.2, rz: 1.0, op: 1 }],
  ['lineup', 0.85, { y: -0.05, op: 1 }],
  ['lineup', 1, { y: 0.4, op: 0 }],
];

function resolveKeys(keys, base) {
  let prev = { ...base };
  return keys.map(([ch, p, v]) => {
    const st = ST[ch];
    const at = st.start + (st.end - st.start) * p;
    const val = { ...prev };
    for (const k in v) val[k] = typeof v[k] === 'function' ? v[k]() : v[k];
    prev = val;
    return { at, val };
  });
}
let BK = [], QK = [];
function rebuild() { BK = resolveKeys(beanKeys, D); QK = resolveKeys(quillKeys, Q0); }
ScrollTrigger.addEventListener('refresh', () => { resize(); rebuild(); });

function sample(keys, y, out, base) {
  if (!keys.length) return Object.assign(out, base);
  if (y <= keys[0].at) return Object.assign(out, keys[0].val);
  for (let i = 1; i < keys.length; i++) {
    if (y <= keys[i].at) {
      const a = keys[i - 1], b = keys[i], t = ease(clamp((y - a.at) / (b.at - a.at || 1)));
      for (const k in b.val) out[k] = a.val[k] + (b.val[k] - a.val[k]) * t;
      return out;
    }
  }
  return Object.assign(out, keys[keys.length - 1].val);
}

/* ---------------- UI tetap & loop ---------------- */
const bar = $('.progress i');
const B = { ...D }, Q = { ...Q0 };
let spinB = 0, spinQ = 0, mx = 0, my = 0, sx = 0, sy = 0;
addEventListener('pointermove', (e) => { mx = e.clientX / innerWidth - 0.5; my = e.clientY / innerHeight - 0.5; });

function apply(obj, S, spin, extraRy) {
  const base = Math.min(halfW, halfH);
  obj.position.set(S.x * halfW, S.y * halfH, 0);
  obj.scale.setScalar(Math.max(0.0001, S.s * base * 0.5));
  obj.rotation.set(S.rx + sy * 0.3, S.ry + spin + extraRy, S.rz);
  obj.visible = S.op > 0.01 && S.s > 0.01;
}
gsap.ticker.add((time, dtMs) => {
  const dt = Math.min(dtMs / 1000, 0.05);
  const y = window.scrollY;
  const max = ScrollTrigger.maxScroll(window);
  bar.style.transform = `scaleY(${max ? y / max : 0})`;
  document.body.classList.toggle('scrolled', y > 40);
  // di bab penutup, biji berada di belakang tulisan
  canvas.style.zIndex = ST.final && y > ST.final.start - innerHeight * 0.5 ? 0 : 3;
  if (!renderer) return;
  sample(BK, y, B, D); sample(QK, y, Q, Q0);
  if (!reduce) { spinB += dt * 0.4 * B.spin; spinQ += dt * 0.5 * Q.spin; }
  sx += (mx - sx) * Math.min(1, dt * 3); sy += (my - sy) * Math.min(1, dt * 3);
  apply(bean, B, spinB, sx * 0.6);
  apply(quill, Q, spinQ, 0);
  beanMat.opacity = B.op; beanMat.depthWrite = B.op > 0.98;
  wireMat.opacity = B.wire * B.op * 0.85;
  beanMat.opacity = B.op * (1 - B.wire * 0.75);
  barkMat.opacity = Q.op; barkMat.depthWrite = Q.op > 0.98;
  glow.position.copy(bean.position); glow.scale.setScalar(Math.max(0.01, B.s) * 0.9);
  glowMat.opacity = B.glow * B.op * 0.75;
  if (bean.visible || quill.visible) renderer.render(scene, camera);
  else renderer.clear();
});

/* ---------------- mulai ---------------- */
function start() {
  ScrollTrigger.refresh();
  rebuild();
  if (renderer) renderer.compile(scene, camera);
  document.body.classList.add('ready');
  if (reduce) intro.progress(1); else intro.play(0.0);
  window.__app = { renderer, scene, camera, lenis, ST };
  window.__ready = true;
}
(document.fonts ? document.fonts.ready : Promise.resolve()).then(() => requestAnimationFrame(start));
