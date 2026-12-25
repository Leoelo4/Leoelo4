// Draws the "From idea to live" panel: a few lines of code, each one building its part of a website beside it.
//   node tools/code.mjs <output folder>
// Runs in .github/workflows/snake.yml, so the line at the bottom always says whether my sites are really online.
import fs from 'node:fs';

const out = process.argv[2];
const L = JSON.parse(fs.readFileSync(new URL('./letters.json', import.meta.url), 'utf8'));
const wait = JSON.parse(fs.readFileSync(new URL('./flow.json', import.meta.url), 'utf8')).code; // its turn as the page opens, see build.py
const enter = `.enter{animation:enter .75s cubic-bezier(.16,1,.3,1) ${wait}s backwards}@keyframes enter{from{opacity:0;transform:translateY(56px)}}`;

// ── are they online? each site gets three tries before it is marked as not answering ──
const SITES = [['xleo.dev', 'https://xleo.dev'], ['portal.xleo.dev', 'https://portal.xleo.dev'], ['mmmbacon.co.uk', 'https://mmmbacon.co.uk'], ['studiotwenty.co.uk', 'https://www.studiotwenty.co.uk']];
async function online(url) {
  for (let go = 1; go <= 3; go += 1) {
    if (go > 1) await new Promise((r) => setTimeout(r, 5000));
    const ok = await fetch(url, { headers: { 'User-Agent': 'Mozilla/5.0 (profile status check)' }, signal: AbortSignal.timeout(15000) }).then((r) => r.ok, () => false);
    if (ok) return true;
  }
  return false;
}
const status = await Promise.all(SITES.map(async ([name, url]) => [name, await online(url)]));
const up = status.filter(([, ok]) => ok).length;
const today = new Intl.DateTimeFormat('en-GB', { timeZone: 'Europe/London', day: 'numeric', month: 'long', year: 'numeric' }).format(new Date());
const said = up === SITES.length ? `All ${up} of my sites are online` : `${up} of my ${SITES.length} sites are online`;

// ── drawing ──
const [INK, GROUND, B1, B2, B3, SKY, DIM, WHITE, PAPER] = ['#04121d', '#061824', '#0a5296', '#0b6bbe', '#1976c9', '#7acaff', '#a9bccb', '#fff', '#f4f8fb'];
const TONE = { f: WHITE, s: SKY, p: '#7f97a8', v: '#5aaef0' };
const f = (v) => Number(v.toFixed(1));
const used = new Set(); const id = (c) => `m${c.charCodeAt(0).toString(36)}`; const ADV = L.mono.a[0] / 100;
function text(s, size, x, y, fill, face = 'bold', track = size > 40 ? -0.05 : size > 19 ? -0.035 : -0.015) {
  let cx = x; let o = `<g fill="${fill}">`;
  for (const c of s) { const g = L[face][c]; if (!g) throw new Error(`no shape for "${c}"`); if (g[1]) o += `<path transform="translate(${f(cx)} ${y}) scale(${size / 100})" d="${g[1]}"/>`; cx += g[0] * size / 100 + track * size; }
  return { svg: `${o}</g>`, wide: cx - x - track * size };
}
const T = (...a) => text(...a).svg;
function mono(parts, size, x, y) {
  let at = x; let o = '';
  for (const [tone, s] of parts) { o += `<g fill="${TONE[tone]}">`; for (const c of s) { if (c !== ' ') { used.add(c); o += `<use href="#${id(c)}" transform="translate(${f(at)} ${y}) scale(${size / 100})"/>`; } at += ADV * size; } o += '</g>'; }
  return o;
}
const box = (x, y, w, h, fill, r = 0, more = '') => `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${fill}" ${more}/>`;

const CODE = [
  [['f', 'website'], ['p', '('], ['v', 'yourIdea'], ['p', ')']],
  [['p', '  .'], ['f', 'design'], ['p', '('], ['s', '"made for you"'], ['p', ')']],
  [['p', '  .'], ['f', 'photo'], ['p', '('], ['v', 'yourShop'], ['p', ')']],
  [['p', '  .'], ['f', 'button'], ['p', '('], ['s', '"Order now"'], ['p', ')']],
  [['p', '  .'], ['f', 'phones'], ['p', '()']],
  [['p', '  .'], ['f', 'launch'], ['p', '()']],
];
const long = (l) => l.reduce((n, [, s]) => n + s.length, 0);

// The loop, in seconds. It opens on the finished site, clears, then builds it again line by line.
const LOOP = 20; const CLEAR = 4.5; const START = [5.6, 7.6, 9.6, 11.2, 13, 14.4]; const TYPE = 0.045; const SPRING = 'cubic-bezier(.3,1.5,.5,1)'; const SMOOTH = 'cubic-bezier(.25,.8,.2,1)';
let css = ''; const pc = (s) => `${f(s / LOOP * 100 * 10) / 10}%`;
const rule = (name, stops) => { css += `.${name}{animation:${name} ${LOOP}s linear infinite}@keyframes ${name}{${stops.map(([s, c]) => `${s.map(pc).join()}{${c}}`).join('')}}`; };
const done = (i) => START[i] + long(CODE[i]) * TYPE; // when line i has been typed
// something that arrives after its line of code: from = how it looks before
const arrive = (name, i, from, to, wait = 0.05, takes = 0.7, ease = SMOOTH, leave = 0) => rule(name, [[[0, CLEAR + leave], `${to};animation-timing-function:ease-in`], [[CLEAR + leave + 0.35], `${from};animation-timing-function:step-end`], [[done(i) + wait], `${from};animation-timing-function:${ease}`], [[done(i) + wait + takes, LOOP], to]]);

// the picture of the shop, 130 x 150
const shop = () => {
  let o = box(0, 0, 130, 150, '#bfe3fb') + `<circle cx="104" cy="26" r="11" fill="#fff"/><path fill="#8fd0fb" d="M0 60l30-22 26 20 34-30 40 32v90H0z"/>` + box(16, 42, 98, 92, B1) + box(24, 50, 82, 14, INK) + box(38, 55, 54, 4, SKY, 2);
  for (let i = 0; i < 7; i += 1) o += `<path fill="${i % 2 ? '#fff' : B3}" d="M${9 + i * 16} 68h16v15a8 8 0 0 1-16 0z"/>`;
  return o + box(24, 94, 46, 30, '#d9f0ff') + `<path fill="#fff" d="M30 124l18-30h9l-18 30z"/>` + box(78, 94, 28, 40, INK) + box(82, 98, 20, 22, SKY) + `<circle cx="101" cy="126" r="2" fill="#fff"/>` + box(0, 134, 130, 16, INK);
};

function site(x, y, k) { // 330 x 300 before it is scaled
  const line = (a, b, w, c = '#c8d6e0') => box(a, b, w, 6, c, 3);
  const shape = 'M0 0H330V276L306 300H0Z';
  let o = `<g class="frame"><path fill="#0b2738" stroke="#2f5d78" stroke-width="1.5" stroke-dasharray="6 5" d="${shape}"/>${box(20, 14, 34, 9, '#234a61', 3)}${box(22, 62, 122, 24, '#1a3d52', 4)}${box(22, 96, 92, 24, '#1a3d52', 4)}${box(22, 172, 128, 36, '#1a3d52', 4)}${box(178, 56, 130, 150, '#1a3d52', 4)}${[0, 1, 2].map((i) => box(22 + i * 98, 230, 90, 46, '#1a3d52', 4)).join('')}</g>`;
  // the design washes down over the plan
  o += `<g class="look"><path fill="${PAPER}" d="${shape}"/>${box(0, 0, 330, 36, INK)}<path stroke="${SKY}" stroke-width="3.500" d="M20 11l11 14M31 11L20 25"/>${[0, 1, 2].map((i) => box(214 + i * 34, 16, 24, 4, '#8fa6b5', 2)).join('')}`
    + T('Your shop,', 30, 21, 86, INK) + T('online.', 34, 21, 119, B2, 'slant', -0.03) + line(22, 138, 128) + line(22, 151, 96) + box(178, 56, 130, 150, '#dbe7ef', 0)
    + [B3, B2, B1].map((c, i) => box(22 + i * 98, 230, 90, 46, '#fff', 0, 'stroke="#dbe7ef"') + box(30 + i * 98, 238, 14, 14, c, 3) + line(30 + i * 98, 260, 56)).join('') + '</g>';
  o += `<g transform="translate(178 56)"><g class="pic">${shop()}</g></g>`;
  o += `<g class="btn">${box(22, 170, 130, 38, B2, 0)}${T('Order now', 15.5, 50, 194.5, WHITE)}</g>`;
  // one sweep of light as it goes live
  o += `<defs><clipPath id="page"><path d="${shape}"/></clipPath><linearGradient id="shine"><stop stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".75"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient></defs><g clip-path="url(#page)"><g class="shine"><path fill="url(#shine)" d="M-190 0h120l-60 300h-120z"/></g></g>`;
  // the same site on a phone
  o += `<g class="ph"><g transform="translate(262 128)">${box(0, 0, 94, 186, INK, 15)}${box(0.75, 0.75, 92.5, 184.5, 'none', 14.5, 'stroke="#3b6780" stroke-width="1.500"')}<path fill="${PAPER}" d="M6 18a11 11 0 0 1 11-11h60a11 11 0 0 1 11 11v150a11 11 0 0 1-11 11H17A11 11 0 0 1 6 168z"/><path stroke="${B2}" stroke-width="2.500" d="M14 15l7 9M21 15l-7 9"/>${box(72, 18, 9, 3, INK, 1)}<svg x="6" y="32" width="82" height="66" viewBox="0 34 130 104" preserveAspectRatio="xMidYMid slice">${shop()}</svg>${T('Your shop,', 14, 13, 116, INK)}${T('online.', 15.5, 13, 131, B2, 'slant', -0.03)}${box(13, 142, 68, 22, B2)}${T('Order now', 9.6, 26, 156.3, WHITE)}</g></g>`;
  // live
  o += `<g class="live"><path fill="${SKY}" d="M264 -24h80v24l-10 10h-70z"/><circle class="ring" cx="281" cy="-7" r="5" fill="${INK}"/><circle cx="281" cy="-7" r="5" fill="${INK}"/>${T('Live', 18, 294, -1, INK)}</g>`;
  return `<g transform="translate(${x} ${y}) scale(${k})"><g class="lift">${o}</g></g>`;
}

function panel(name, w, h, phone) {
  used.clear(); css = '';
  const m = phone ? 20 : 42; const size = phone ? 17.5 : 21; const step = phone ? 33 : 41; const top = phone ? 116 : 154; const adv = size * ADV; const c = phone ? 30 : 46;
  const shape = `M0 0H${w}V${h}H${c}L0 ${h - c}Z`;
  let b = `<defs><clipPath id="panel"><path d="${shape}"/></clipPath><radialGradient id="glow"><stop stop-color="${B2}" stop-opacity=".5"/><stop offset="1" stop-color="${B2}" stop-opacity="0"/></radialGradient></defs><g clip-path="url(#panel)"><path fill="${GROUND}" d="M0 0h${w}v${h}H0z"/><ellipse cx="${phone ? 180 : 626}" cy="${phone ? 500 : 250}" rx="${phone ? 260 : 330}" ry="${phone ? 260 : 300}" fill="url(#glow)"/>`;
  const head = text('From idea', phone ? 41 : 52, m, phone ? 66 : 90, WHITE); b += head.svg + T('to live.', phone ? 45 : 57, m + head.wide + (phone ? 10 : 12), phone ? 66 : 90, SKY, 'slant', -0.03);

  // the line being typed has a soft band behind it, and the typing mark runs along it
  const bandH = step - 5; const wideBand = phone ? w : 402; const at = (i) => `transform:translateY(${i * step}px)`;
  b += `<g class="band" style="${at(5)}"><rect y="${top - size * 0.35 - bandH / 2}" width="${wideBand}" height="${bandH}" fill="#123247"/><rect y="${top - size * 0.35 - bandH / 2}" width="4" height="${bandH}" fill="${SKY}"/></g>`;
  rule('band', [[[0, CLEAR + 0.4], `${at(5)};animation-timing-function:ease-in-out`], ...START.map((s, i) => [[i ? s - 0.05 : s - 0.3, ...(i < 5 ? [START[i + 1] - 0.4] : [LOOP])], `${at(i)};animation-timing-function:ease-in-out`])]);
  CODE.forEach((l, i) => {
    b += `<g class="l${i}">${mono(l, size, m, top + i * step)}</g>`; const gone = 'clip-path:inset(-9px 100% -9px 0)'; const here = 'clip-path:inset(-9px 0 -9px 0)'; const off = CLEAR + (5 - i) * 0.09;
    rule(`l${i}`, [[[0, off], `${here};animation-timing-function:ease-in`], [[off + 0.3], `${gone};animation-timing-function:step-end`], [[START[i]], `${gone};animation-timing-function:steps(${long(l)})`], [[done(i), LOOP], here]]);
  });
  const spot = (i, n) => `transform:translate(${f(m + n * adv + 3)}px,${i * step}px)`;
  b += `<g class="mark" style="${spot(5, long(CODE[5]))}"><rect class="blink" y="${f(top - size * 0.82)}" width="${f(adv * 0.82)}" height="${f(size * 1.06)}" fill="${SKY}"/></g>`;
  rule('mark', [[[0], `${spot(5, long(CODE[5]))};animation-timing-function:step-end`], [[CLEAR + 0.4], `${spot(0, 0)};animation-timing-function:step-end`], ...START.flatMap((s, i) => [[[s], `${spot(i, 0)};animation-timing-function:steps(${long(CODE[i])})`], [[done(i)], `${spot(i, long(CODE[i]))};animation-timing-function:step-end`]]), [[LOOP], spot(5, long(CODE[5]))]]);

  // each part of the site, waiting for its line
  arrive('frame', 0, 'opacity:0;transform:translateY(26px)', 'opacity:1;transform:none', 0.05, 0.7, SMOOTH, 0.75);
  arrive('look', 1, 'clip-path:inset(0 0 100% 0)', 'clip-path:inset(0 0 0 0)', 0.05, 1, 'cubic-bezier(.6,0,.2,1)', 0.45);
  arrive('pic', 2, 'clip-path:inset(100% 0 0 0);transform:translateY(24px)', 'clip-path:inset(0 0 0 0);transform:none', 0.05, 0.8, SMOOTH, 0.3);
  arrive('btn', 3, 'opacity:0;transform:scale(.4)', 'opacity:1;transform:none', 0.05, 0.55, SPRING, 0.2);
  arrive('ph', 4, 'opacity:0;transform:translate(70px,60px) rotate(12deg)', 'opacity:1;transform:none', 0.05, 0.8, 'cubic-bezier(.3,1.250,.5,1)', 0.1);
  arrive('live', 5, 'opacity:0;transform:scale(0) rotate(20deg)', 'opacity:1;transform:none', 0.15, 0.6, SPRING);
  rule('lift', [[[0, CLEAR], 'transform:translateY(-8px);animation-timing-function:ease-in-out'], [[CLEAR + 0.6, done(5) + 0.1], `transform:none;animation-timing-function:${SPRING}`], [[done(5) + 0.9, LOOP], 'transform:translateY(-8px)']]);
  rule('shine', [[[0, done(5) + 0.2], 'transform:none;animation-timing-function:ease-in-out'], [[done(5) + 1.6, LOOP], 'transform:translateX(650px)']]);
  css += `.btn,.live,.ph{transform-box:fill-box;transform-origin:center}.live{transform-origin:100% 100%}.ring{transform-box:fill-box;transform-origin:center;animation:ring 2.4s ease-out infinite}@keyframes ring{0%{opacity:.6}80%,to{opacity:0;transform:scale(3)}}.blink{animation:blink 1s steps(1) infinite}@keyframes blink{55%{opacity:0}}`;
  b += phone ? site(24, 346, 0.9) : site(450, 86, 1);

  // are they online right now?
  const ty = h - (phone ? 46 : 42); const tick = `<path fill="none" stroke="${SKY}" stroke-width="2.600" stroke-linecap="round" stroke-linejoin="round" d="M${m + (phone ? 8 : 0)} ${ty - 5}l5 5 9-11"/>`;
  b += tick + (phone ? T(said, 16, m + 32, ty, WHITE, 'body') + T(`Checked ${today}`, 15, m + 32, ty + 23, DIM, 'body') : (() => { const a = text(`${said}.`, 16.5, m + 25, ty, WHITE, 'body'); return a.svg + T(`Checked ${today}`, 16.5, m + 25 + a.wide + 8, ty, DIM, 'body'); })());
  const glyphs = [...used].map((ch) => `<path id="${id(ch)}" d="${L.mono[ch][1]}"/>`).join('');
  const alt = `From idea to live. A few lines of code build a website piece by piece: the design, a photo, a button and the phone version, then it goes live. ${said}, checked ${today}.`;
  fs.writeFileSync(`${out}/${name}.svg`, `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${w} ${h}" width="${w}" height="${h}" role="img" aria-label="${alt}"><title>${alt}</title><style>${css}${enter}@media (prefers-reduced-motion:reduce){*{animation:none!important}.shine{display:none}}</style><defs>${glyphs}</defs><g class="enter">${b}</g></g></svg>\n`);
  return `${w}x${h}`;
}
fs.mkdirSync(out, { recursive: true });
console.log(panel('code', 846, 470, false), panel('code-phone', 360, 716, true), status.map(([n, ok]) => `${n} ${ok ? 'online' : 'NOT ANSWERING'}`).join(', '));
