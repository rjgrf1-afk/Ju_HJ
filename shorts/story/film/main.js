// 렌더러 약속: window.READY, window.render(t), window.DUR, window.EV
import { textures } from './engine/toon.js';
import * as film from './hinton.js';
const g = document.getElementById('c').getContext('2d');
const lines = await (await fetch('hinton_lines.json')).json();
await Promise.all(['80px "Black Han Sans"', '44px Jua'].map(f => document.fonts.load(f, film.ALL_TEXT(lines))));
textures();
film.setup(lines);
window.DUR = film.DUR(); window.EV = film.events();
const THUMB = new URLSearchParams(location.search).has('thumb'); // 썸네일은 ?thumb=1
window.render = t => { g.setTransform(1, 0, 0, 1, 0, 0); THUMB ? film.thumb(g) : film.render(g, t); };
window.READY = true;
