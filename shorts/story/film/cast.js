// '한 사람 이야기' 등장인물과 소품. 50년대 평면 만화 느낌. 몸은 멈춰 있고 팔·손·눈·입만 움직인다.
// 단위: 발이 (0,0), 머리 꼭대기 약 -570. 각도 0 = 오른쪽, π/2 = 아래.
import { PAL, shape, ink, ellipse, spline, xform, move, rrect, rect, TAU, reg, path } from './engine/toon.js';

export const SUIT = { navy: ['#3B4766', '#2A3350'], brown: ['#8A5A3C', '#6A4229'], green: ['#5E7A5A', '#465E43'], plum: ['#6E4A6B', '#523550'], grey: ['#8E9894', '#6E7874'], coral: [PAL.coral, PAL.coralD] };
const SILVER = '#D9D6CC', SILVERD = '#B4B0A6';

export function hand(ctx, x, y, a, kind = 'open', side = 1, skin = PAL.skin) {
  const parts = [], seps = [], E = (cx, cy, rx, ry, r = 0) => parts.push(ellipse(cx, cy, rx, ry, 18, 0, TAU, r));
  E(13, 0, 16, 14.5);
  if (kind === 'open') { [-0.62, 0, 0.62].forEach(r => E(13 + Math.cos(r) * 26, Math.sin(r) * 26, 13, 5.6, r)); E(4, -16 * side, 11, 5.6, -1.35 * side); }
  else if (kind === 'point') { E(40, -5 * side, 20, 5.2); E(26, 5 * side, 7.5, 6.5); E(20, 12 * side, 6.5, 6); E(8, -15 * side, 9, 5.4, -side); }
  else { E(27, -8, 7, 7); E(29, 2, 7, 7); E(26, 11, 6.5, 6.5); E(12, -15 * side, 9.5, 6, -0.4 * side); seps.push([[23, -3], [31, -3]], [[23, 6.5], [30, 6.5]]); }
  const P = parts.map(p => xform(p, x, y, a));
  ctx.save(); ctx.strokeStyle = PAL.ink; ctx.lineWidth = 6.4; ctx.lineJoin = 'round';
  for (const p of P) { path(ctx, p); ctx.stroke(); }
  const o = reg(77, 0.4); ctx.fillStyle = skin;
  for (const p of P) { path(ctx, move(p, o[0] * 0.4, o[1] * 0.4)); ctx.fill(); }
  ctx.lineWidth = 2.6; ctx.lineCap = 'round';
  for (const s of seps) { const q = xform(s, x, y, a); ctx.beginPath(); ctx.moveTo(...q[0]); ctx.lineTo(...q[1]); ctx.stroke(); }
  ctx.restore();
}
function arm(ctx, sh, A, col, kind, side, seed) {
  const el = [sh[0] + Math.cos(A[0]) * 104, sh[1] + Math.sin(A[0]) * 104], ha = [el[0] + Math.cos(A[1]) * 94, el[1] + Math.sin(A[1]) * 94];
  const mid = (a, b) => [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2], P = spline([sh, mid(sh, el), el, mid(el, ha), ha], false, 7), o = reg(seed, 0.6);
  const cu = [ha[0] - Math.cos(A[1]) * 2, ha[1] - Math.sin(A[1]) * 2];
  ink(ctx, P, 37, { seed, taper: false, wob: 0.06 });
  ink(ctx, move(P, o[0] * 0.5, o[1] * 0.5), 28, { seed: seed + 1, taper: false, wob: 0.04, color: col });
  ink(ctx, [[cu[0] + Math.cos(A[1] + 1.57) * 15, cu[1] + Math.sin(A[1] + 1.57) * 15], [cu[0] - Math.cos(A[1] + 1.57) * 15, cu[1] - Math.sin(A[1] + 1.57) * 15]], 11, { seed: seed + 2, taper: false, color: PAL.white });
  hand(ctx, ha[0], ha[1], A[1], kind, side);
}
// P: {x,y,s,dir, suit, tie, hair:'silver'|'dark'|'brown'|'side', glasses, whiskers, face, talk 0..1, blink, look, A:[앞팔],B:[뒷팔], ha, hb, bust}
export function person(ctx, P) {
  const [c, cd] = SUIT[P.suit || 'navy'], s = P.s ?? 1;
  ctx.save(); ctx.translate(P.x, P.y); ctx.scale(s * (P.dir ?? 1), s);
  if (!P.bust) { ctx.save(); ctx.globalAlpha *= 0.17; ctx.fillStyle = PAL.ink; ctx.beginPath(); ctx.ellipse(6, 3, 104, 12, 0, 0, TAU); ctx.fill(); ctx.restore(); }
  arm(ctx, [-50, -378], P.B || [1.86, 1.68], cd, P.hb || 'open', 1, 70);
  if (P.skirt) { [-20, 24].forEach((fx, i) => { shape(ctx, rect(fx - 8, -70, 16, 56), { fill: PAL.skin, line: 3, seed: 40 + i, grain: 0 }); shape(ctx, spline([[fx - 16, -18], [fx + 6, -22], [fx + 30, -8], [fx + 26, 0], [fx - 16, 0]], true, 5), { fill: PAL.ink, line: 0, off: [0, 0], grain: 0 }); });
    shape(ctx, [[-52, -246], [54, -246], [92, -62], [-88, -62]], { fill: cd, line: 4.4, seed: 44, grain: 0.35 }); }
  else if (P.walk != null) [1, -1].forEach((d, i) => { const w = Math.sin(P.walk) * .42 * d, kx = Math.sin(w) * 120, fx = Math.sin(w * 1.15) * 235, lift = Math.max(0, Math.cos(P.walk) * d) * 26, hx = i ? 20 : -18, Q = spline([[hx, -246], [hx + kx + 10, -130], [hx + fx, -26 - lift]], false, 8);
      ink(ctx, Q, 47, { seed: 42 + i, taper: false, wob: .05 }); ink(ctx, move(Q, 3, 2), 39, { seed: 44 + i, taper: false, wob: .04, color: i ? (P.pants || '#4A4038') : '#3A312B' }); const u = hx + fx; shape(ctx, move(spline([[-20, -20], [6, -24], [36, -9], [32, 0], [-20, 0]], true, 5), u, -lift), { fill: PAL.ink, line: 0, off: [0, 0], grain: 0 }); });
  else if (!P.bust) [[[-48, -250], [2, -250], [-4, -24], [-40, -24]], [[-2, -250], [50, -250], [42, -24], [8, -24]]].forEach((L, i) => {
    shape(ctx, L, { fill: P.pants || '#4A4038', line: 4, seed: 42 + i, grain: 0.3, breaks: 0.14 });
    const fx = (L[2][0] + L[3][0]) / 2; shape(ctx, spline([[fx - 20, -20], [fx + 6, -24], [fx + 36, -9], [fx + 32, 0], [fx - 20, 0]], true, 5), { fill: PAL.ink, line: 0, off: [0, 0], grain: 0 });
  });
  const torso = spline([[-66, -372], [-46, -398], [46, -398], [66, -372], [62, -300], [60, -222], [-60, -222], [-60, -300]], true, 7);
  shape(ctx, torso, { fill: c, line: 4.6, seed: 50, grain: 0.35, breaks: 0.16, shade: [{ pts: [[30, -410], [90, -410], [90, -210], [34, -210]], color: cd, alpha: 0.55 }] });
  shape(ctx, [[-20, -400], [32, -400], [10, -296]], { fill: PAL.white, line: 3, seed: 51, grain: 0.1 });
  if (P.tie !== null) shape(ctx, [[0, -394], [16, -394], [20, -330], [9, -306], [-1, -330]], { fill: P.tie || PAL.coral, line: 2.8, seed: 52, grain: 0.2 });
  shape(ctx, [[-22, -402], [-38, -352], [-20, -346], [10, -290], [-6, -368]], { fill: cd, line: 3, seed: 53, grain: 0.2 });
  shape(ctx, [[34, -402], [48, -352], [32, -346], [10, -290], [22, -368]], { fill: c, line: 3, seed: 54, grain: 0.2 });
  [-262, -236].forEach((y, i) => shape(ctx, ellipse(14, y, 5, 5, 10), { fill: PAL.ink, line: 0, seed: 55 + i, grain: 0, off: [0, 0] }));
  shape(ctx, rrect(-15, -424, 34, 34, 8), { fill: PAL.skinD, line: 3, seed: 56, grain: 0.1 });
  head(ctx, P);
  arm(ctx, [56, -374], P.A || [1.28, 1.5], c, P.ha || 'open', -1, 60);
  ctx.restore();
}
function head(ctx, P) {
  const old = P.hair === 'silver', col = { silver: SILVER, mid: '#7C7168', dark: PAL.hair, brown: PAL.brown, side: '#5A3B2A' }[P.hair || 'dark'], cd = old ? SILVERD : PAL.ink;
  ctx.save(); ctx.translate(0, -418); ctx.rotate(P.tilt || 0); ctx.scale(P.headS || 1, P.headS || 1); ctx.translate(0, 418);
  // 뒷머리
  shape(ctx, spline(P.long ? [[-8, -582], [-62, -562], [-86, -510], [-84, -440], [-100, -392], [-62, -384], [-36, -420], [-34, -500], [20, -540], [44, -560]]
    : [[-8, -580], [-54, -566], [-76, -520], [-75, -480], [-64, -452], [-44, -454], [-34, -500], [20, -540], [44, -560]], true, 7), { fill: col, line: old ? 3.4 : 0, seed: 65, grain: 0.3 });
  const chain = [[56, -494], [55, -520], [40, -552], [-4, -568], [-46, -550], [-64, -504], [-60, -456], [-40, -422], [-6, -406], [26, -408], [44, -422], [50, -442], [58, -460]];
  shape(ctx, [...spline(chain, false, 7), [84, -472]], { fill: PAL.skin, line: 4.4, seed: 66, grain: 0.15, breaks: 0.1 });
  // 귀
  shape(ctx, ellipse(-50, -480, 12, 17, 18), { fill: PAL.skin, line: 3.2, seed: 67, grain: 0.1 });
  if (P.whiskers) shape(ctx, spline([[-52, -470], [-40, -468], [-28, -446], [-10, -432], [-14, -414], [-34, -420], [-50, -440]], true, 7), { fill: col, line: 2.6, seed: 74, grain: 0.3 });
  // 앞머리
  if (old) {
    shape(ctx, spline([[-62, -508], [-58, -560], [-14, -594], [38, -584], [56, -556], [34, -560], [4, -552], [-26, -536], [-46, -500]], true, 7), { fill: col, line: 3.4, seed: 68, grain: 0.3 });
    ink(ctx, spline([[-44, -536], [-14, -566], [26, -574]], false, 6), 3, { color: cd, seed: 69 }); ink(ctx, spline([[-50, -520], [-26, -550], [6, -562]], false, 6), 2.6, { color: cd, seed: 73 });
    ink(ctx, [[14, -528], [42, -531]], 2.2, { seed: 71, color: PAL.skinD }); ink(ctx, [[18, -538], [38, -540]], 2, { seed: 72, color: PAL.skinD });
  } else shape(ctx, spline([[-60, -500], [-60, -552], [-10, -588], [48, -574], [66, -536], [40, -530], [10, -540], [-22, -526], [-44, -494]], true, 7), { fill: col, line: 0, seed: 68, grain: 0.3 });
  const L = P.look || [0, 0], E = [[6, -494], [42, -496]];
  E.forEach(([x, y], i) => eye(ctx, x + L[0], y + L[1], P, i, i ? 0.84 : 1));
  if (P.glasses) {
    ink(ctx, ellipse(5, -492, 21, 20, 34), 4, { closed: true, seed: 120, breaks: 0, wob: 0.15 }); ink(ctx, ellipse(46, -494, 16, 19, 34), 4, { closed: true, seed: 121, breaks: 0, wob: 0.15 });
    ink(ctx, [[25, -495], [31, -496]], 4, { seed: 122, taper: false }); ink(ctx, [[-16, -494], [-46, -490]], 4, { seed: 123, taper: false });
  }
  mouth(ctx, 30, -434, P);
  shape(ctx, ellipse(-14, -458, 13, 8.5, 14), { fill: PAL.pink, line: 0, grain: 0, seed: 101, alpha: 0.8 });
  if (old) ink(ctx, spline([[2, -454], [8, -444], [6, -434]], false, 5), 2.2, { color: PAL.skinD, seed: 102 });
  ctx.restore();
}
function eye(ctx, x, y, P, i, k) {
  const f = P.face;
  if (f === 'happy' || (P.blink ?? 0) > 0.5) ink(ctx, f === 'happy' ? [[x - 9 * k, y + 3], [x, y - 6], [x + 9 * k, y + 3]] : [[x - 9 * k, y], [x + 9 * k, y]], 4.2, { seed: 80 + i, taper: false });
  else { const r = f === 'wow' ? 9 : 7; shape(ctx, ellipse(x, y, r * 0.8 * k, r * 1.25, 16), { fill: PAL.ink, line: 0, grain: 0, off: [0, 0] }); shape(ctx, ellipse(x + 1.6, y - 3.6, 2.3, 2.7, 8), { fill: PAL.white, line: 0, grain: 0, off: [0, 0] }); }
  const by = f === 'wow' ? y - 34 : y - 26, tl = f === 'think' ? (i ? 4 : -3) : 0;
  ink(ctx, [[x - 11 * k, by + tl], [x + 11 * k, by - tl - 2]], P.hair === 'silver' ? 5 : 4.4, { seed: 90 + i, color: P.hair === 'silver' ? SILVERD : PAL.ink });
}
function mouth(ctx, x, y, P) {
  const f = P.face, o = P.talk || 0;
  if (o > 0.15) shape(ctx, ellipse(x - 2, y, 10, 4 + o * 9, 16), { fill: PAL.coralD, line: 3.2, seed: 95, grain: 0, breaks: 0 });
  else if (f === 'wow') shape(ctx, ellipse(x - 2, y + 2, 8, 11, 16), { fill: PAL.coralD, line: 3.2, seed: 96, grain: 0, breaks: 0 });
  else if (f === 'happy') shape(ctx, spline([[x - 18, y - 6], [x + 13, y - 8], [x + 5, y + 11], [x - 11, y + 9]], true, 6), { fill: PAL.coralD, line: 3.2, seed: 97, grain: 0, breaks: 0 });
  else ink(ctx, spline(f === 'think' ? [[x - 12, y + 2], [x - 1, y], [x + 9, y + 1]] : [[x - 14, y - 2], [x - 1, y + 5], [x + 10, y - 3]], false, 5), 3.6, { seed: 100 });
}
// 유모차와 아기
export function pram(ctx, x, y, s, t) {
  const bob = Math.round(Math.sin(t * 3) * 3), wave = Math.sin(t * 7) * 0.4;
  ctx.save(); ctx.translate(x, y); ctx.scale(s, s);
  ctx.save(); ctx.globalAlpha = 0.16; ctx.fillStyle = PAL.ink; ctx.beginPath(); ctx.ellipse(0, 4, 230, 14, 0, 0, TAU); ctx.fill(); ctx.restore();
  // 아기
  ctx.save(); ctx.translate(20, -262 + bob);
  ink(ctx, [[46, 52], [86, 10 + wave * 40]], 26, { taper: false, seed: 5 }); ink(ctx, [[46, 52], [86, 10 + wave * 40]], 18, { taper: false, seed: 6, color: PAL.white }); hand(ctx, 86, 10 + wave * 40, -0.9 + wave, 'open', -1);
  shape(ctx, spline([[-54, 40], [54, 40], [70, 120], [-70, 120]], true, 6), { fill: PAL.white, line: 4, seed: 7 });
  shape(ctx, ellipse(0, -18, 74, 70, 44), { fill: PAL.skin, line: 4.4, seed: 8, grain: 0.15 });
  ink(ctx, spline([[-2, -86], [10, -112], [30, -104], [18, -90]], false, 7), 6, { seed: 9 });
  [-22, 26].forEach((ex, i) => { shape(ctx, ellipse(ex, -20, 6.5, 9, 14), { fill: PAL.ink, line: 0, grain: 0, off: [0, 0] }); shape(ctx, ellipse(ex + 2, -24, 2.4, 3, 8), { fill: PAL.white, line: 0, grain: 0, off: [0, 0] }); });
  [-46, 50].forEach((ex, i) => shape(ctx, ellipse(ex, 4, 13, 9, 14), { fill: PAL.pink, line: 0, grain: 0, seed: 20 + i }));
  shape(ctx, spline([[-14, 14], [18, 13], [10, 30], [-6, 30]], true, 6), { fill: PAL.coralD, line: 3, seed: 21, grain: 0 });
  ctx.restore();
  // 몸통·덮개·바퀴
  shape(ctx, spline([[-210, -200], [210, -200], [180, -110], [90, -66], [-90, -66], [-180, -110]], true, 8), { fill: PAL.teal, line: 5, seed: 22, grain: 0.35, shade: [{ pts: [[70, -220], [240, -220], [240, -50], [40, -50]], color: PAL.tealD, alpha: 0.5 }] });
  shape(ctx, [[-60, -200], ...ellipse(-60, -200, 152, 150, 30, Math.PI, Math.PI * 1.5), [-60, -200]], { fill: PAL.mustard, line: 5, seed: 23, grain: 0.3 });
  [0.33, 0.66].forEach((k, i) => ink(ctx, [[-60, -200], [-60 - Math.cos(k * 1.57) * 152, -200 - Math.sin(k * 1.57) * 150]], 3, { seed: 24 + i }));
  ink(ctx, spline([[206, -200], [256, -240], [270, -300]], false, 7), 9, { seed: 26, taper: false });
  ink(ctx, [[-130, -84], [-110, -54]], 7, { seed: 27, taper: false }); ink(ctx, [[130, -84], [110, -54]], 7, { seed: 28, taper: false });
  [-112, 112].forEach((wx, i) => { shape(ctx, ellipse(wx, -44, 46, 46, 36), { fill: PAL.paper, line: 7, seed: 29 + i, grain: 0.1, breaks: 0 }); for (let k = 0; k < 6; k++) ink(ctx, [[wx, -44], [wx + Math.cos(k * 1.047) * 42, -44 + Math.sin(k * 1.047) * 42]], 2.6, { seed: 31 + k, taper: false }); shape(ctx, ellipse(wx, -44, 8, 8, 12), { fill: PAL.coral, line: 2.6, seed: 38 }); });
  ctx.restore();
}

// 손끝이 화면 어디에 있는지 (소품을 쥐여 줄 때)
export function handAt(P, which = 'A') { const A = P[which] || (which === 'A' ? [1.28, 1.5] : [1.86, 1.68]), sh = which === 'A' ? [56, -374] : [-50, -378], s = P.s ?? 1, x = sh[0] + Math.cos(A[0]) * 104 + Math.cos(A[1]) * 116, y = sh[1] + Math.sin(A[0]) * 104 + Math.sin(A[1]) * 116; return [P.x + x * s * (P.dir ?? 1), P.y + y * s]; }
// 표정 있는 컴퓨터. mood: 'plain'|'happy'|'sad'|'evil'
export function computer(ctx, x, y, s, mood = 'plain', o = {}) {
  const c = o.face || PAL.mustardL; ctx.save(); ctx.translate(x, y); ctx.scale(s, s);
  shape(ctx, rrect(-215, -180, 430, 320, 34), { fill: o.body || PAL.paper, line: 6, seed: 5, shade: [{ pts: rect(110, -200, 140, 360), color: PAL.paperD }] }); shape(ctx, rrect(-170, -140, 340, 215, 24), { fill: o.screen || PAL.tealDD, line: 5, seed: 6 });
  if (o.draw) o.draw(ctx); else {
    [-62, 62].forEach((ex, i) => mood === 'happy' ? ink(ctx, [[ex - 26, -30], [ex, -58], [ex + 26, -30]], 11, { color: c, seed: 7 + i, taper: false }) : mood === 'evil' ? shape(ctx, [[ex - 30, -62 + (i ? 22 : 0)], [ex + 30, -62 + (i ? 0 : 22)], [ex + 18, -20], [ex - 18, -20]], { fill: c, line: 0, grain: 0 }) : shape(ctx, ellipse(ex, -44, 15, 20, 18), { fill: c, line: 0, grain: 0 }));
    ink(ctx, spline(mood === 'happy' ? [[-46, 10], [0, 42], [46, 10]] : mood === 'sad' || mood === 'evil' ? [[-40, 38], [0, 14], [40, 38]] : [[-30, 22], [0, 24], [30, 22]], false, 7), 10, { color: c, seed: 9, taper: false }); }
  shape(ctx, [[-90, 140], [90, 140], [130, 200], [-130, 200]], { fill: PAL.chromeD, line: 5, seed: 10 }); [-150, -110].forEach((bx, i) => shape(ctx, ellipse(bx, 108, 13, 13, 16), { fill: [PAL.coral, PAL.mustard][i], line: 3, seed: 11 }));
  ctx.restore();
}
export function trophy(ctx, x, y, s, fill = PAL.mustard) {
  ctx.save(); ctx.translate(x, y); ctx.scale(s, s);
  [-1, 1].forEach(d => ink(ctx, spline([[d * 70, -210], [d * 128, -200], [d * 116, -120], [d * 52, -96]], false, 9), 17, { seed: 3 + d, taper: false })); shape(ctx, spline([[-86, -240], [86, -240], [78, -130], [28, -78], [-28, -78], [-78, -130]], true, 7), { fill, line: 6, seed: 5, shade: [{ pts: rect(26, -260, 90, 200), color: PAL.mustardD, alpha: .6 }] });
  shape(ctx, [[-16, -80], [16, -80], [22, -34], [-22, -34]], { fill: PAL.mustardD, line: 5, seed: 6 }); shape(ctx, rrect(-74, -36, 148, 40, 8), { fill: PAL.brown, line: 5, seed: 7 }); ctx.restore();
}
export function gradCap(ctx, x, y, s, r = 0) { ctx.save(); ctx.translate(x, y); ctx.rotate(r); ctx.scale(s, s); shape(ctx, [[-62, 0], [62, 0], [54, 50], [-54, 50]], { fill: '#2A3350', line: 5, seed: 3 }); shape(ctx, [[-130, -6], [0, -52], [130, -6], [0, 40]], { fill: '#3B4766', line: 5, seed: 4 }); ink(ctx, spline([[0, -8], [80, 8], [96, 62]], false, 8), 6, { color: PAL.mustard, seed: 5, taper: false }); shape(ctx, [[86, 60], [108, 60], [114, 102], [80, 102]], { fill: PAL.mustard, line: 4, seed: 6 }); ctx.restore(); }
