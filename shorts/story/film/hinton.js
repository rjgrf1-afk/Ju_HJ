// 한 사람 이야기 1편 '제프리 힌턴' 앞부분. 장면 = [시작, 바뀌는 방식, 그리기(ctx, 장면 안 시각 t, 전체 시각 T)]
import { PAL, setClock, shape, plane, ink, ellipse, spline, rect, rrect, star, sparkle, rays, atom, text, measure, paperFinish, twos, seg, eo, ss, back, lerp, clamp, TAU, path, hash } from './engine/toon.js';
import { person, pram } from './cast.js';
import * as M from './hinton2.js';
const W = 1920, H = 1080, BIG = '"Black Han Sans"', SUB = 'Jua', NIGHT = '#2C3A57', NIGHTL = '#3A4B6E';
const S = 1; // 그림이 움직이는 빠르기(말 빠르기와 같은 비율)
let L = [], SHOTS = [], K = i => 0;
export const ALL_TEXT = l => l.map(x => x.text).join('') + '0123456789노벨물리학상물리학자심리학컴퓨터AI의대부제프리힌턴한사람이야기첫번째월일년영국런던윔블던학자집안조지불참거짓수학자생각하는기계~·?!%→×○' + M.WORDS;
export const DUR = () => L[L.length - 1].t1 + 4.2;
const at0 = i => L[i].t0;
export function setup(lines) {
  L = lines; M.link({ L, pop, at, ground, label, big, medal, neuron, blink, K: i => K(i) });
  const first = [[0, 'cut', stage], [1, 'iris', notPhysicist], [2, 'side', mindMachine], [3, 'iris', godfather], [4, 'up', titleCard], [5, 'side', london], [6, 'up', family], [7, 'iris', boole], [8, 'side', destiny]];
  SHOTS = [...first, ...M.SHOTS].filter(s => s[0] < L.length).map(([i, m, f]) => [i ? at0(i) - (L[i].scene ? 1.3 : .9) : 0, m, f, i]);
}
export function events() {
  const e = SHOTS.slice(1).map(s => ({ t: s[0], type: s[1], line: s[3], scene: L[s[3]].scene ? 1 : 0 })), c = (i, d, type) => i < L.length ? [{ t: at0(i) + d / S, type }] : [];
  return [...e, { t: .5, type: 'thump' }, ...[[0, 1.3, 'ding'], [1, 1.45, 'pop'], [1, 2.2, 'stamp'], [2, .5, 'pop'], [2, 2.3, 'pop'], [3, .8, 'ding'], [3, 3.9, 'stamp'], [4, 1.5, 'pop'], [4, 2.1, 'stamp'], [4, 2.6, 'stamp'], [5, .9, 'pop'], [6, .15, 'pop'], [6, .45, 'pop'], [6, .75, 'pop'], [6, 1.05, 'pop'], [6, 1.35, 'stamp'], [7, 1, 'click'], [7, 1.4, 'click'], [7, 3.2, 'ding'], [8, 2, 'ding'], ...M.CUES].flatMap(x => c(...x))].sort((p, q) => p.t - q.t);
}
const talk = T => { const l = L.find(x => T >= x.t0 && T < x.t1); return l ? clamp((l.env[Math.floor((T - l.t0) * 12)] || 0) * 9) : 0; };
const blink = (T, k = 0) => ((T + k) % 3.7) < .12 ? 1 : 0;
const pop = (t, a, d = .32) => back(seg(t, a, a + d), 2.2);
const at = (g, x, y, s, f, r = 0) => { if (s <= 0.01) return; g.save(); g.translate(x, y); g.rotate(r); g.scale(s, s); f(); g.restore(); };
function ground(g, wall, floor, y = 800) { plane(g, rect(-200, -200, W + 400, H + 400), wall); plane(g, rect(-200, y, W + 400, H), floor); ink(g, [[-100, y], [W + 100, y]], 4, { breaks: .5, seed: 4, taper: false }); }
function label(g, s, x, y, k, o = {}) { // 종이 딱지
  at(g, x, y, k, () => { const px = o.px || 54, w = measure(g, s, `${px}px ${SUB}`) + 74; shape(g, rrect(-w / 2, -px * .82, w, px * 1.64, 18), { fill: o.fill || PAL.paper, line: 4, seed: o.seed || 9, grain: .15 }); text(g, s, 0, px * .36, { font: `${px}px ${SUB}`, align: 'center', fill: o.ink || PAL.ink }); }, o.rot || 0);
}
function big(g, s, x, y, px, k = 1, o = {}) { at(g, x, y, k, () => text(g, s, 0, px * .36, { font: `${px}px ${BIG}`, align: 'center', plate: o.plate || PAL.paper, fill: o.fill || PAL.ink, off: o.off || [8, 7] }), o.rot || 0); }
function medal(g, x, y, r, t) {
  shape(g, [[-r * .5 + x, y - r * 2.4], [x - r * .1, y - r * 2.4], [x + r * .32, y - r * .7], [x - r * .1, y - r * .7]], { fill: PAL.coral, line: 5, seed: 31 }); shape(g, [[x + r * .5, y - r * 2.4], [x + r * .1, y - r * 2.4], [x - r * .32, y - r * .7], [x + r * .1, y - r * .7]], { fill: PAL.blueD, line: 5, seed: 32 });
  const e = []; for (let i = 0; i < 72; i++) { const a = i / 72 * TAU, q = r * (1 + (i % 4 < 2 ? .045 : 0)); e.push([x + Math.cos(a) * q, y + Math.sin(a) * q]); }
  shape(g, e, { fill: PAL.mustardD, line: 6, seed: 33 }); shape(g, ellipse(x, y, r * .82, r * .82, 60), { fill: PAL.mustard, line: 4, seed: 34, shade: [{ pts: ellipse(x + r * .3, y + r * .25, r * .8, r * .8, 40), color: PAL.mustardD, alpha: .35 }] });
  star(g, x, y, r * .55, { n: 5, inner: .45, fill: PAL.mustardL, line: 4.5, seed: 35 });
  for (let i = 0; i < 3; i++) { const u = (t * .7 + i * .37) % 1; sparkle(g, x + [-r * .9, r * 1.05, r * .55][i], y + [-r * .5, r * .1, -r * .95][i], 46 * Math.sin(u * Math.PI), { fill: PAL.white, rot: u }); }
}
function neuron(g, P, T, t, o = {}) { // 신경망: 층별 점, 선, 흐르는 신호
  for (let i = 0; i < P.length - 1; i++) for (const a of P[i]) for (const b of P[i + 1]) { const u = eo(seg(t, i * .22, i * .22 + .5)); if (u > 0) ink(g, [a, [lerp(a[0], b[0], u), lerp(a[1], b[1], u)]], o.w || 3, { color: o.line || PAL.ink, seed: 3 + i, breaks: .12, taper: false, alpha: .55 }); }
  for (let k = 0; k < 9; k++) { const i = k % (P.length - 1), a = P[i][(k * 3) % P[i].length], b = P[i + 1][(k * 5 + 1) % P[i + 1].length], u = (T * .9 + k * .31) % 1; if (t > 1) shape(g, ellipse(lerp(a[0], b[0], u), lerp(a[1], b[1], u), 9, 9, 12), { fill: o.sig || PAL.coral, line: 2.4, seed: 60 + k, grain: 0 }); }
  P.forEach((c, i) => c.forEach((p, j) => at(g, p[0], p[1], pop(t, i * .22 + j * .05), () => shape(g, ellipse(0, 0, o.r || 26, o.r || 26, 28), { fill: [PAL.mustard, PAL.teal, PAL.coral, PAL.paper][(i + j) % 4], line: 4, seed: 40 + i * 5 + j, grain: .2 }))));
}

// 1. 시상 무대: 메달이 내려온다
function stage(g, t, T) {
  ground(g, PAL.teal, PAL.tealD, 850); rays(g, 960, 400, 30, 1500, PAL.tealL, { rot: T * .05, alpha: .38 });
  shape(g, ellipse(960, 400, 335, 335, 70), { fill: PAL.paper, line: 5, seed: 2, grain: .2 });
  const u = back(seg(t, .15, 1), 1.4); medal(g, 960, lerp(-400, 400, u) + Math.sin(T * 2) * 5, 205, T);
  [-1, 1].forEach(d => { // 막
    const q = eo(seg(t, 0, .9)), x = d < 0 ? 0 : W, w = lerp(960, 250, q); const pts = [[x, -20], [x - d * w, -20], ...spline([[x - d * w, 0], [x - d * w * .82, 420], [x - d * w * .45, 760], [x, 900]], false, 8)];
    shape(g, pts, { fill: PAL.coral, line: 6, seed: 8 + d, shade: [1, 2, 3].map(k => ({ pts: [[x - d * w * (.25 * k), -20], [x - d * w * (.25 * k + .09), -20], [x - d * w * .12 * k, 900], [x - d * w * .09 * k, 900]], color: PAL.coralD, alpha: .6 })) }); });
  at(g, 960, 755, pop(t, K(0) + 1.3, .4), () => { shape(g, [[-560, -70], [560, -70], [520, 0], [560, 70], [-560, 70], [-520, 0]], { fill: PAL.mustard, line: 6, seed: 12 }); text(g, '2024 노벨 물리학상', 0, 36, { font: `100px ${BIG}`, align: 'center', plate: PAL.paper, off: [5, 5] }); });
  for (let i = 0; i < 9; i++) { // 객석
    const x = 80 + i * 222, y = 1010 + (i % 2) * 34 - Math.abs(Math.sin(T * 5 + i)) * (t > K(0) + 2.4 ? 14 : 0); shape(g, ellipse(x, y, 74, 82, 34), { fill: [NIGHT, '#4B3A35', '#35505A'][i % 3], line: 4, seed: 20 + i }); shape(g, ellipse(x, y + 150, 130, 92, 34), { fill: ['#4B3A35', '#35505A', NIGHT][i % 3], line: 4, seed: 40 + i }); }
}
// 2. 물리학자가 아니었다
function notPhysicist(g, t, T) {
  ground(g, PAL.mustardL, PAL.mustard); const l = K(1);
  at(g, 560, 420, 1 + .03 * Math.sin(T * 2), () => { shape(g, ellipse(0, 0, 285, 285, 64), { fill: PAL.paper, line: 5, seed: 3 }); atom(g, 0, 0, 215, { w: 6, rot: T * .25 }); });
  label(g, '물리학자', 560, 735, pop(t, l + 1.45), { px: 74, rot: -.03 });
  const k = seg(t, l + 2.2, l + 2.37); if (k > 0) at(g, 560, 450, lerp(2.3, 1, eo(k)), () => { [[[-235, -235], [235, 235]], [[235, -235], [-235, 235]]].forEach((p, i) => { ink(g, p, 62, { seed: 6 + i, taper: false, breaks: 0, wob: .25 }); ink(g, p, 48, { color: PAL.coral, seed: 8 + i, taper: false, breaks: .05, wob: .25 }); }); });
  const shock = k > 0; person(g, { x: 1370, y: 930, s: 1.36, dir: -1, hair: 'silver', glasses: true, suit: 'navy', face: shock ? 'happy' : 'wow', blink: blink(T), A: shock ? [twos(.35 + Math.sin(T * 6) * .05), -.55] : [1.0, 2.75], B: shock ? [2.6, 3.9] : [1.9, 1.7], ha: shock ? 'open' : 'point', tilt: shock ? .05 : -.04 });
  if (!shock) at(g, 1560, 190, pop(t, .8), () => big(g, '?', 0, 0, 200, 1, { plate: PAL.coral })); 
}
// 3. 심리학 + 컴퓨터
function mindMachine(g, t, T) {
  plane(g, rect(-200, -200, 1160, 1500), PAL.pink); plane(g, rect(960, -200, 1200, 1500), PAL.blueL); plane(g, rect(-200, 830, 1160, 600), PAL.pinkD); plane(g, rect(960, 830, 1200, 600), PAL.blue); ink(g, [[-100, 830], [W + 100, 830]], 4, { breaks: .5, taper: false });
  at(g, 400, 400, pop(t, .15), () => { // 뇌
    shape(g, spline([[-210, 20], [-190, -90], [-110, -160], [0, -185], [120, -160], [200, -80], [215, 30], [150, 105], [60, 115], [30, 175], [-30, 170], [-40, 115], [-140, 105]], true, 9), { fill: PAL.coralL, line: 6, seed: 4, shade: [{ pts: [[60, -220], [260, -220], [260, 220], [40, 220]], color: PAL.coral, alpha: .35 }] });
    [[[-186, -20], [-150, -62], [-112, -30], [-128, 14], [-84, 40], [-52, 8]], [[-138, -132], [-92, -96], [-104, -58]], [[-34, -178], [-52, -128], [-12, -98], [-34, -50], [8, -22], [40, -52]], [[70, -166], [46, -118], [92, -92], [80, -46], [128, -28]], [[168, -112], [134, -82], [166, -46], [196, -26]], [[202, 34], [160, 16], [128, 44], [84, 22], [60, 60], [16, 40], [-8, 78]], [[-160, 74], [-120, 70], [-96, 96]], [[96, 96], [120, 72]]].forEach((p, i) => ink(g, spline(p, false, 9), 6, { seed: 12 + i })); });
  at(g, 1520, 400, pop(t, 2.9), () => { // 표정 있는 컴퓨터
    shape(g, rrect(-215, -180, 430, 320, 34), { fill: PAL.paper, line: 6, seed: 5, shade: [{ pts: rect(110, -200, 140, 360), color: PAL.paperD }] }); shape(g, rrect(-170, -140, 340, 215, 24), { fill: PAL.tealDD, line: 5, seed: 6 });
    const on = t > 3.9; [-62, 62].forEach((x, i) => on ? ink(g, [[x - 26, -30], [x, -58], [x + 26, -30]], 11, { color: PAL.mustardL, seed: 7 + i, taper: false }) : shape(g, ellipse(x, -44, 15, 20, 18), { fill: PAL.mustardL, line: 0, grain: 0 })); ink(g, spline(on ? [[-46, 10], [0, 42], [46, 10]] : [[-30, 22], [0, 24], [30, 22]], false, 7), 10, { color: PAL.mustardL, seed: 9, taper: false });
    shape(g, [[-90, 140], [90, 140], [130, 200], [-130, 200]], { fill: PAL.chromeD, line: 5, seed: 10 }); [-150, -110].forEach((x, i) => shape(g, ellipse(x, 108, 13, 13, 16), { fill: [PAL.coral, PAL.mustard][i], line: 3, seed: 11 })); });
  label(g, '심리학', 400, 690, pop(t, 1.4), { px: 66 }); label(g, '컴퓨터', 1520, 690, pop(t, 3.2), { px: 66 });
  const u = eo(seg(t, 3.3, 4)); [0, 1, 2].forEach(i => { const P = spline([[610, 330 + i * 70], [800, 150 + i * 55], [1120, 150 + i * 55], [1300, 330 + i * 70]], false, 14); ink(g, P, 6, { upto: u, seed: 14 + i, breaks: .1 }); if (u >= 1) for (let k = 0; k < 2; k++) { const q = P[Math.floor(((T * .75 + i * .2 + k * .5) % 1) * (P.length - 1))]; shape(g, ellipse(q[0], q[1], 15, 15, 16), { fill: [PAL.mustard, PAL.coral, PAL.teal][i], line: 3.4, seed: 17, grain: 0 }); } });
  person(g, { x: 950, y: 1010, s: 1.12, hair: 'silver', glasses: true, suit: 'green', tie: PAL.mustard, face: 'smile', blink: blink(T, 1), look: [twos(Math.sin(T * 1.6)) * 4, 0], A: [t > 2.9 ? -.35 : 1.2, t > 2.9 ? -.75 : 1.4], B: [t > 1.3 ? 3.5 : 1.9, t > 1.3 ? 3.95 : 1.7] });
}
// 4. AI의 대부
function godfather(g, t, T) {
  const k = K(3);
  plane(g, rect(-200, -200, 2400, 1500), PAL.coral); rays(g, 960, 620, 34, 1600, PAL.coralL, { rot: -T * .06, alpha: .5 });
  person(g, { x: 1390, y: 1360, s: 2.15, dir: -1, bust: true, hair: 'silver', glasses: true, suit: 'navy', tie: PAL.mustard, face: t > k + 2.9 ? 'think' : t > k + .8 ? 'happy' : 'smile', blink: blink(T), A: [.55, twos(-1.15 + Math.sin(T * 5) * .08)], B: [1.9, 1.7], ha: 'open' });
  big(g, 'AI의', 560, 330, 250, pop(t, k), { plate: PAL.mustard, fill: PAL.paper, off: [0, 14], rot: -.04 }); big(g, '대부', 590, 620, 370, pop(t, k + .8, .4), { plate: PAL.ink, fill: PAL.mustardL, off: [12, 14], rot: -.04 });
  [[180, 160, 60], [980, 190, 44], [240, 860, 50], [900, 850, 66]].forEach(([x, y, r], i) => sparkle(g, x, y, r * (.65 + .35 * Math.sin(T * 4 + i * 2)), { fill: PAL.paper, rot: T * .4 }));
  at(g, 1735, 215, .84 * pop(t, k + 3.9), () => { shape(g, [[0, -120], [135, 110], [-135, 110]], { fill: PAL.mustard, line: 9, seed: 5 }); text(g, '!', 0, 84, { font: `170px ${BIG}`, align: 'center' }); }, Math.sin(T * 6) * .05);
}
// 5. 제목
function titleCard(g, t, T) {
  ground(g, PAL.paper, PAL.paperD, 890); rays(g, 560, 500, 28, 1500, PAL.paperD, { rot: T * .04, alpha: .55 });
  at(g, 560, 510, pop(t, .1, .45), () => { shape(g, ellipse(0, 0, 372, 412, 70), { fill: PAL.mustard, line: 7, seed: 3 }); shape(g, ellipse(0, 0, 326, 366, 70), { fill: PAL.teal, line: 5, seed: 4 });
    g.save(); path(g, ellipse(0, 0, 322, 362, 70)); g.clip(); person(g, { x: -14, y: 880, s: 1.72, bust: true, hair: 'silver', glasses: true, suit: 'navy', face: 'smile', blink: blink(T), look: [twos(Math.sin(T * 1.3)) * 4, 0], A: [1.3, 1.5], B: [1.9, 1.7] }); g.restore(); });
  label(g, '한 사람 이야기 · 첫 번째', 1370, 290, pop(t, K(4) + 1.5), { px: 54, fill: PAL.teal, ink: PAL.paper });
  const k = K(4); big(g, '제프리', 1370, 490, 210, pop(t, k + 2.1, .35), { plate: PAL.coral }); big(g, '힌턴', 1370, 720, 260, pop(t, k + 2.6, .35), { plate: PAL.mustard });
}
// 6. 1947년 12월 런던
function london(g, t, T) {
  ground(g, PAL.blueL, PAL.white, 850); shape(g, ellipse(1640, 180, 78, 78, 40), { fill: PAL.paper, line: 4, seed: 2 });
  for (let i = 0; i < 9; i++) { const x = -90 + i * 232 - t * 5, h = 330 + (i * 97) % 90, c = [PAL.coral, PAL.brownL, PAL.mustard, PAL.pinkD][i % 4];
    shape(g, rect(x + 148, 850 - h - 150, 40, 100), { fill: PAL.brown, line: 4, seed: 7 + i }); for (let k = 0; k < 3; k++) { const u = (T * .22 + k * .33 + i * .17) % 1; shape(g, ellipse(x + 168 + Math.sin(u * 5) * 12, 850 - h - 165 - u * 150, 12 + u * 24, 10 + u * 19, 18), { fill: PAL.white, line: 0, alpha: .75 * (1 - u), seed: 3 }); }
    shape(g, [[x - 14, 850 - h], [x + 106, 850 - h - 118], [x + 226, 850 - h]], { fill: PAL.white, line: 5, seed: 20 + i }); shape(g, rect(x, 850 - h, 212, h), { fill: c, line: 5, seed: 30 + i, grain: .4 });
    [[34, 48], [124, 48], [34, 170]].forEach(([a, b], k) => { shape(g, rect(x + a, 850 - h + b, 54, 74), { fill: (i + k) % 3 ? PAL.mustardL : NIGHT, line: 4, seed: 40 + i + k }); ink(g, [[x + a + 27, 850 - h + b], [x + a + 27, 850 - h + b + 74]], 3, { taper: false }); }); shape(g, rrect(x + 126, 850 - 142, 58, 142, 24), { fill: [PAL.tealD, NIGHT, PAL.plum][i % 3], line: 4, seed: 50 + i }); }
  plane(g, spline([[-200, 868], [300, 838], [900, 866], [1500, 836], [2150, 862], [2150, 1200], [-200, 1200]], true, 8), PAL.white);
  person(g, { x: 480, y: 912, s: 1.0, hair: 'dark', suit: 'brown', tie: PAL.teal, face: 'happy', blink: 0, A: [.5, .1], B: [1.9, 1.7], ha: 'open' }); person(g, { x: 1390, y: 912, s: .94, dir: -1, hair: 'brown', long: true, skirt: true, suit: 'plum', tie: null, face: 'smile', blink: blink(T, 2), A: [.6, .1], B: [1.9, 1.7] });
  pram(g, 930, 905, 1.0, T);
  const k = K(5); at(g, 960, 168, pop(t, k + .9, .4), () => { shape(g, rrect(-390, -118, 780, 236, 26), { fill: PAL.paper, line: 6, seed: 5 }); shape(g, rrect(-390, -118, 780, 70, 24), { fill: PAL.coral, line: 5, seed: 6 }); text(g, '영국 런던 · 윔블던', 0, -66, { font: `46px ${SUB}`, align: 'center', fill: PAL.paper }); text(g, '1947년 12월 6일', 0, 70, { font: `96px ${BIG}`, align: 'center', plate: PAL.mustard, off: [5, 5] }); }, -.02);
  for (let i = 0; i < 90; i++) { const v = 60 + hash(i, 2) * 90, y = (hash(i, 3) * 1200 + T * v) % 1150 - 30, x = hash(i, 1) * 2000 - 40 + Math.sin(T + i) * 24; shape(g, ellipse(x, y, 4 + hash(i, 5) * 6, 4 + hash(i, 5) * 6, 10), { fill: PAL.white, line: 0, grain: 0, off: [0, 0] }); }
}
// 7. 학자 집안 액자
function family(g, t, T) {
  ground(g, PAL.avocadoL, PAL.avocado, 900); for (let i = 0; i < 24; i++) sparkle(g, 60 + (i % 8) * 262, 120 + Math.floor(i / 8) * 270 + (i % 2) * 60, 20, { fill: PAL.avocado, alpha: .55 });
  const k = K(6), C = [['dark', 'brown', PAL.teal, 1, 1], ['silver', 'plum', PAL.mustard, 1, 0], ['side', 'grey', PAL.coralL, 0, 1], ['brown', 'green', PAL.blue, 1, 0]];
  C.forEach(([hair, suit, bg, gl, wh], i) => at(g, 300 + i * 440, 440 + (i % 2) * 46, pop(t, k + .15 + i * .3, .4), () => { ink(g, [[0, -330], [0, -262]], 4, { taper: false }); shape(g, rrect(-178, -262, 356, 470, 14), { fill: PAL.mustardD, line: 6, seed: 5 + i }); shape(g, rrect(-142, -226, 284, 398, 8), { fill: bg, line: 4, seed: 15 + i });
    g.save(); path(g, rrect(-140, -224, 280, 394, 8)); g.clip(); person(g, { x: -14 * (i % 2 ? -1 : 1), y: 690, s: 1.5, dir: i % 2 ? -1 : 1, bust: true, hair, suit, long: i === 3, glasses: !!gl, whiskers: !!wh, tie: [PAL.coral, PAL.teal, PAL.mustard, PAL.coral][i], face: ['smile', 'think', 'smile', 'happy'][i], blink: blink(T, i * .9) }); g.restore(); }, Math.sin(T * 1.5 + i) * .012));
  big(g, '학자 집안', 960, 835, 120, pop(t, k + 1.35), { plate: PAL.mustardL });
}
// 8. 조지 불: 참과 거짓 스위치
function boole(g, t, T) {
  ground(g, PAL.blue, PAL.blueD, 900); const k = K(7);
  person(g, { x: 430, y: 1015, s: 1.36, hair: 'side', whiskers: true, suit: 'plum', tie: PAL.ink, face: t > k + 3.2 ? 'happy' : 'smile', blink: blink(T), A: [t > k + .8 ? -.12 : 1.1, t > k + .8 ? twos(-.3 + Math.sin(T * 6) * .07) : 1.4], B: [1.9, 1.7], ha: 'point' });
  shape(g, rrect(800, 90, 1010, 670, 40), { fill: PAL.paper, line: 7, seed: 5, shade: [{ pts: rect(1560, 60, 300, 760), color: PAL.paperD }] });
  [['참', 1050, 1, PAL.teal, '1'], ['거짓', 1540, 1.4, PAL.coral, '0']].forEach(([s, x, d, c, n], i) => { const u = eo(seg(t, k + d, k + d + .14)); big(g, s, x, 225, 110, pop(t, k + .3 + i * .15)); shape(g, rrect(x - 70, 310, 140, 250, 70), { fill: u > .5 ? c : PAL.chromeD, line: 6, seed: 7 + i }); shape(g, ellipse(x, lerp(490, 380, u), 58, 58, 40), { fill: PAL.white, line: 5, seed: 9 + i }); big(g, n, x, 665, 150, pop(t, k + d + .1), { plate: c }); });
  [860, 1750].forEach(x => [130, 715].forEach((y, i) => shape(g, ellipse(x, y, 11, 11, 14), { fill: PAL.chrome, line: 3, seed: 3 + i })));
  label(g, '수학자 조지 불', 430, 120, pop(t, k + 3.2), { px: 62, fill: PAL.mustard }); 
  if (t > k + 1.8) for (let i = 0; i < 22; i++) { const x = (i * 96 + T * 150) % 2110 - 90; text(g, hash(i, 4) > .5 ? '1' : '0', x, 858, { font: `74px ${BIG}`, align: 'center', fill: hash(i, 4) > .5 ? PAL.mustardL : PAL.blueL, alpha: seg(t, k + 1.8, k + 2.4) * (x < 830 ? 0 : .95) }); }
}
// 9. 별자리가 된 신경망을 올려다보는 아이
function destiny(g, t, T) {
  plane(g, rect(-200, -200, 2400, 1500), NIGHT); shape(g, ellipse(1080, 440, 760, 520, 60), { fill: NIGHTL, line: 0, seed: 2, alpha: .7 });
  for (let i = 0; i < 70; i++) { const s = 5 + hash(i, 3) * 13; sparkle(g, hash(i, 1) * W, hash(i, 2) * 820, s * (.6 + .4 * Math.sin(T * 3 + i)), { fill: i % 5 ? PAL.paper : PAL.mustardL }); }
  neuron(g, [[[620, 260], [600, 420], [650, 580]], [[850, 160], [870, 330], [850, 500], [890, 660]], [[1130, 150], [1150, 310], [1130, 480], [1150, 650]], [[1400, 230], [1430, 400], [1400, 570]], [[1640, 400]]], T, t - .3, { line: PAL.mustardL, sig: PAL.coral, r: 34, w: 4 });
  const on = t > 2.9; at(g, 1640, 400, on ? 1 + .05 * Math.sin(T * 6) : 0, () => { rays(g, 0, 0, 16, 210, PAL.mustardL, { rot: T * .5, r0: 80, alpha: .8 }); shape(g, ellipse(0, 0, 74, 74, 40), { fill: PAL.mustard, line: 5, seed: 4 }); ink(g, [[-32, -6], [-20, -22], [-8, -6]], 7, { taper: false }); ink(g, [[8, -6], [20, -22], [32, -6]], 7, { taper: false }); ink(g, spline([[-24, 18], [0, 36], [24, 18]], false, 6), 7, { taper: false }); });
  plane(g, spline([[-200, 960], [400, 860], [1000, 905], [1700, 850], [2200, 920], [2200, 1300], [-200, 1300]], true, 8), PAL.tealDD);
  person(g, { x: 330, y: 955, s: .62, headS: 1.5, hair: 'brown', suit: 'coral', tie: null, pants: '#6A7FA3', face: on ? 'happy' : 'wow', blink: 0, look: [4, -5], tilt: -.16, A: [-.5, twos(-.85 + Math.sin(T * 4) * .05)], B: [1.9, 1.7], ha: 'point' });
}

function caption(g, T) {
  const i = L.findIndex(l => T >= l.t0 - .1 && T < l.t1 + .55); if (i < 0) return; const l = L[i], f = `50px ${SUB}`;
  let ls = [l.text]; if (measure(g, l.text, f) > 1330) { const w = l.text.split(' '); let b = 1e9; for (let k = 1; k < w.length; k++) { const a = w.slice(0, k).join(' '), c = w.slice(k).join(' '), m = Math.max(measure(g, a, f), measure(g, c, f)); if (m < b) { b = m; ls = [a, c]; } } }
  const w = Math.max(...ls.map(s => measure(g, s, f))) + 130, h = ls.length * 64 + 40, u = eo(seg(T, l.t0 - .1, l.t0 + .18)), y = 1048 - h + (1 - u) * 16;
  g.save(); g.globalAlpha = u; shape(g, rrect(960 - w / 2, y, w, h, 22), { fill: PAL.paper, line: 4, seed: 77, grain: .1, off: [5, 5] });
  [-1, 1].forEach(d => star(g, 960 + d * (w / 2 - 34), y + h / 2, 15, { n: 8, rot: T * d, fill: PAL.coral, off: [0, 0] })); ls.forEach((s, k) => text(g, s, 960, y + 68 + k * 64, { font: f, align: 'center' })); g.restore();
}
export function render(g, T) {
  setClock(T); let i = 0; while (i < SHOTS.length - 1 && T >= SHOTS[i + 1][0]) i++;
  const draw = n => { const st = SHOTS[n][0], t = T - st, len = (SHOTS[n + 1]?.[0] ?? DUR()) - st, z = 1 + .045 * ss(clamp(t / len)); K = j => (L[j].t0 - st) * S; g.save(); g.translate(960, 520); g.scale(z, z); g.translate(-960, -520); SHOTS[n][2](g, t * S, T * .85); g.restore(); };
  const D = .72, t = T - SHOTS[i][0];
  if (i && t < D) { draw(i - 1); const u = ss(t / D), m = SHOTS[i][1]; g.save(); let edge;
    if (m === 'iris') edge = ellipse(960, 520, u * 1160 + 2, u * 1160 + 2, 70); else if (m === 'side') { const x = lerp(W + 260, -260, u); edge = [[x + 130, -20], [W + 400, -20], [W + 400, H + 20], [x - 130, H + 20]]; } else { const y = lerp(H + 60, -60, u); edge = [[-20, y], [W + 20, y - 40], [W + 20, H + 60], [-20, H + 60]]; }
    path(g, edge); g.clip(); draw(i); g.restore(); ink(g, edge, 16, { closed: true, color: PAL.paper, taper: false, breaks: 0 });
  } else draw(i);
  caption(g, T); paperFinish(g, W, H);
  const o = seg(T, DUR() - 1.1, DUR() - .1), a = 1 - seg(T, 0, .5); if (o > 0) { g.save(); g.fillStyle = PAL.ink; g.beginPath(); g.rect(0, 0, W, H); g.arc(960, 520, Math.max(0, (1 - ss(o)) * 1200), 0, TAU, true); g.fill(); g.restore(); } if (a > 0) { g.fillStyle = `rgba(43,36,32,${a})`; g.fillRect(0, 0, W, H); }
}
export const thumb = g => { setClock(1); M.thumb(g); paperFinish(g, W, H); };
