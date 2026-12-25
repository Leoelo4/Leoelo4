// Draws the "A year of building" panel from the public contribution calendar.   node tools/activity.mjs <github name> <output folder>
// Runs every night in .github/workflows/snake.yml. If GitHub can't be read it stops, and the last picture stays up.
import fs from 'node:fs';

const [user, out] = process.argv.slice(2);
const read = (name) => JSON.parse(fs.readFileSync(new URL(`./${name}.json`, import.meta.url), 'utf8'));
const L = read('letters'); const languages = Object.entries(read('languages').share);
let page; // GitHub is sometimes too busy to answer, so ask up to three times
for (let go = 1; go <= 3 && !page?.ok; go += 1) {
  if (go > 1) await new Promise((r) => setTimeout(r, 4000));
  page = await fetch(`https://github.com/users/${user}/contributions`, { headers: { 'User-Agent': 'profile-readme' }, signal: AbortSignal.timeout(20000) }).catch((e) => ({ ok: false, status: e.message }));
}
if (!page.ok) throw new Error(`GitHub answered: ${page.status}`);
const src = await page.text();

const count = new Map([...src.matchAll(/<tool-tip[^>]*\bfor="([^"]+)"[^>]*>\s*([\d,]+|No) contribution/g)].map((m) => [m[1], m[2] === 'No' ? 0 : Number(m[2].replace(/,/g, ''))]));
const days = [...src.matchAll(/<td[^>]*\bdata-date="([\d-]+)"[^>]*\bid="([^"]+)"/g)].map((m) => ({ date: m[1], n: count.get(m[2]) })).filter((d) => d.n !== undefined).sort((a, b) => (a.date < b.date ? -1 : 1));
if (days.length < 350) throw new Error(`Only ${days.length} days found - the page may have changed`);

const total = days.reduce((s, d) => s + d.n, 0);
const active = days.filter((d) => d.n).length;
let run = 0; let best = 0;
for (const d of days) { run = d.n ? run + 1 : 0; best = Math.max(best, run); }
const past = days.at(-1).n ? days : days.slice(0, -1); // today still counts as going if nothing has happened yet
let now = 0; while (now < past.length && past.at(-1 - now).n) now += 1;
const weeks = [];
for (const d of days) { if (!weeks.length || new Date(d.date).getUTCDay() === 0) weeks.push({ from: d.date, n: 0 }); weeks.at(-1).n += d.n; }
const top = weeks.reduce((a, b) => (b.n > a.n ? b : a));
const fmt = (iso, o) => new Intl.DateTimeFormat('en-GB', { timeZone: 'UTC', ...o }).format(new Date(iso));

const text = (s, size, x, y, fill, face = 'bold', track = size > 40 ? -0.05 : size > 19 ? -0.035 : -0.015, end = false) => {
  const wide = [...s].reduce((w, c) => w + (L[face][c]?.[0] ?? 28) * size / 100 + track * size, 0) - track * size;
  let cx = end ? x - wide : x;
  const paths = [...s].map((c) => { const g = L[face][c]; const at = cx; cx += (g?.[0] ?? 28) * size / 100 + track * size; return g?.[1] ? `<path transform="translate(${at.toFixed(1)} ${y}) scale(${size / 100})" d="${g[1]}"/>` : ''; });
  return { svg: `<g fill="${fill}">${paths.join('')}</g>`, wide };
};
const T = (...a) => text(...a).svg;

// One loop: a finished picture, everything winds back, then the year is drawn again. All times in seconds.
const LOOP = 18; const BACK = 6; const GO = 7; const END = 13.5; const pc = (s) => `${(s / LOOP * 100).toFixed(2)}%`; const part = (s) => (s / LOOP).toFixed(4);
let css = ''; let wheels = 0;
// text whose digits are little wheels that roll round to their number
function roll(s, size, x, y, fill, track) {
  let cx = x; let o = `<g fill="${fill}">`; const high = size * 1.15;
  for (const ch of s) {
    const g = L.bold[ch]; const wide = g[0] * size / 100;
    if (!/\d/.test(ch)) { if (g[1]) o += `<path transform="translate(${cx.toFixed(1)} ${y}) scale(${size / 100})" d="${g[1]}"/>`; cx += wide + track * size; continue; }
    const n = Number(ch); const id = `w${wheels += 1}`; const to = `transform:translateY(${(-(n + 10) * high).toFixed(1)}px)`; const start = GO + 0.15 * wheels;
    css += `.${id}{${to};animation:${id} ${LOOP}s infinite}@keyframes ${id}{0%,${pc(BACK)}{${to};animation-timing-function:ease-in}${pc(BACK + 0.6)}{transform:none;animation-timing-function:step-end}${pc(start)}{transform:none;animation-timing-function:cubic-bezier(.3,0,.1,1)}${pc(start + 3.2)},to{${to}}}`;
    const strip = Array.from({ length: n + 11 }, (_, i) => { const d = L.bold[i % 10]; return `<use href="#d${i % 10}" transform="translate(${((g[0] - d[0]) * size / 200 + 4).toFixed(1)} ${(size * 0.9 + i * high).toFixed(1)}) scale(${size / 100})"/>`; }).join('');
    o += `<svg x="${(cx - 4).toFixed(1)}" y="${(y - size * 0.9).toFixed(1)}" width="${(wide + 8).toFixed(1)}" height="${(size * 1.08).toFixed(1)}"><g class="${id}">${strip}</g><rect width="100%" height="100%" fill="url(#e)"/></svg>`; cx += wide + track * size;
  }
  return `${o}</g>`;
}
const INK = '#04121d'; const DIM = '#4b5f6e';

function panel(name, w, h, phone) {
  css = ''; wheels = 0; const m = phone ? 20 : 42; const c = phone ? 30 : 46;
  let b = `<path fill="#f4f8fb" d="M0 0H${w}V${h - c}L${w - c} ${h}H0Z"/>`;
  if (phone) b += T('A year of', 44, m, 64, INK) + T('building.', 49, m, 112, '#0b6bbe', 'slant', -0.03);
  else { const a = text('A year of', 52, m, 90, INK); b += a.svg + T('building.', 57, m + a.wide + 12, 90, '#0b6bbe', 'slant', -0.03); }
  // a run of one or none isn't worth shouting about, so the busiest week takes its place
  const streak = now > 1 ? [`${now} days`, 'current streak'] : [String(top.n), 'in the best week'];
  const facts = [[total.toLocaleString('en-GB'), 'contributions'], [String(active), 'days spent building'], streak, [`${best} days`, 'longest streak']];
  b += '<defs><linearGradient id="e" x1="0" x2="0" y1="0" y2="1"><stop stop-color="#f4f8fb"/><stop offset=".17" stop-color="#f4f8fb" stop-opacity="0"/><stop offset=".84" stop-color="#f4f8fb" stop-opacity="0"/><stop offset="1" stop-color="#f4f8fb"/></linearGradient></defs>'; const big = phone ? 38 : 44;
  facts.forEach(([a, label], i) => {
    const x = phone ? m + (i % 2) * 166 : m + i * 196; const y = phone ? 178 + (i >> 1) * 84 : 168;
    b += roll(a, big, x, y, INK, phone ? -0.035 : -0.05) + T(label, 16, x, y + 25, DIM, 'body');
  });

  // the year as one curve, a point for each week, running edge to edge
  const show = phone ? weeks.slice(-27) : weeks; const base = phone ? 446 : 402; const tall = phone ? 120 : 150; const max = Math.max(1, ...show.map((k) => k.n));
  const step = w / (show.length - 1); const p = show.map((k, i) => [i * step, base - 4 - k.n / max * tall]);
  // gentle in-between points that never rise above or dip below the real ones
  const slope = p.map((q, i) => { if (!i || i === p.length - 1) return 0; const d0 = (q[1] - p[i - 1][1]) / step; const d1 = (p[i + 1][1] - q[1]) / step; return d0 * d1 <= 0 ? 0 : 2 * d0 * d1 / (d0 + d1); });
  const f = (v) => v.toFixed(1);
  const line = `M${f(p[0][0])} ${f(p[0][1])}` + p.slice(1).map((q, i) => `C${f(p[i][0] + step / 3)} ${f(p[i][1] + slope[i] * step / 3)} ${f(q[0] - step / 3)} ${f(q[1] - slope[i + 1] * step / 3)} ${f(q[0])} ${f(q[1])}`).join('');
  b += `<defs><linearGradient id="a" x1="0" x2="0" y1="0" y2="1"><stop stop-color="#1976c9" stop-opacity=".55"/><stop offset="1" stop-color="#7acaff" stop-opacity=".12"/></linearGradient></defs><path class="under" fill="url(#a)" d="${line}V${base}H0Z"/><path fill="none" stroke="#c9dfef" stroke-width="3" stroke-linejoin="round" d="${line}"/>`;
  const beat = `dur="${LOOP}s" repeatCount="indefinite" calcMode="spline" keyTimes="0;${part(BACK)};${part(BACK + 0.8)};${part(GO)};${part(END)};1" keySplines="0 0 1 1;.6 0 .4 1;0 0 1 1;.4 0 .6 1;0 0 1 1"`; // the line and the dot share this, so they stay together
  b += `<path class="ln" pathLength="1" stroke-dasharray="1 1" fill="none" stroke="#0b6bbe" stroke-width="3.5" stroke-linejoin="round" d="${line}"><animate attributeName="stroke-dashoffset" values="0;0;1;1;0;0" ${beat}/></path>`;
  css += `.under{animation:under ${LOOP}s infinite linear}@keyframes under{0%,${pc(BACK)}{opacity:1}${pc(BACK + 0.6)},${pc(GO + 3)}{opacity:.25}${pc(END + 0.3)},to{opacity:1}}`;
  b += `<g class="go"><circle r="12" fill="#7acaff" opacity=".35"/><circle r="6" fill="#0a5296"/><animateMotion ${beat} keyPoints="1;1;0;0;1;1" path="${line}"/></g>`; // a dot riding along the year
  const peak = show.findIndex((k) => k.n === max); const [px, py] = p[peak]; const left = px > w / 2;
  // how far along the line the best week is, so its label pops up as the dot gets there
  const bits = p.slice(1).map((q, i) => { const P = p[i]; const a = [P[0] + step / 3, P[1] + slope[i] * step / 3]; const z = [q[0] - step / 3, q[1] - slope[i + 1] * step / 3]; let len = 0; let was = P; for (let k = 1; k <= 20; k += 1) { const t = k / 20; const u = 1 - t; const at = [0, 1].map((j) => u ** 3 * P[j] + 3 * u * u * t * a[j] + 3 * u * t * t * z[j] + t ** 3 * q[j]); len += Math.hypot(at[0] - was[0], at[1] - was[1]); was = at; } return len; });
  const share = bits.slice(0, peak).reduce((x, y) => x + y, 0) / bits.reduce((x, y) => x + y, 0); let t = 0; while (t < 1 && 3 * (1 - t) * t * t + t ** 3 < share) t += 0.002; // undo the easing of the draw
  const pop = GO + (3 * (1 - t) ** 2 * t * 0.4 + 3 * (1 - t) * t * t * 0.6 + t ** 3) * (END - GO);
  css += `.pk{transform-origin:${f(px)}px ${f(py)}px;animation:pk ${LOOP}s infinite}@keyframes pk{0%,${pc(BACK)}{transform:none;opacity:1;animation-timing-function:ease-in}${pc(BACK + 0.3)}{transform:scale(0);opacity:0;animation-timing-function:step-end}${pc(pop)}{transform:scale(0);opacity:0;animation-timing-function:cubic-bezier(.3,1.7,.5,1)}${pc(pop + 0.6)},to{transform:none;opacity:1}}`;
  b += `<g class="pk"><circle class="v" cx="${f(px)}" cy="${f(py)}" r="8" fill="#0b6bbe"/><circle cx="${f(px)}" cy="${f(py)}" r="7" fill="#fff" stroke="#0b6bbe" stroke-width="3.500"/>`;
  b += `${text(`${max} in one week`, 16, px + (left ? -20 : 20), py + 6, INK, 'bold', -0.015, left).svg}</g>`;
  let month = fmt(show[0].from, { month: 'short' }); let last = -99;
  show.forEach((k, i) => {
    const x = Math.max(m, i * step); const mo = fmt(k.from, { month: 'short' });
    const stays = i + 2 >= show.length || fmt(show[i + 2].from, { month: 'short' }) === mo; // skip a month that only shows its last few days
    if (mo !== month && stays && x - last > 44 && x < w - m - 26) { b += T(mo, 15, x, base + 26, DIM, 'body'); last = x; }
    month = mo;
  });

  // the languages, as one ribbon
  const ink = ['#0b2540', '#0b6bbe', '#3b92dd', '#7acaff', '#b9c9d4']; const ry = base + (phone ? 98 : 92); const rw = w - 2 * m; const all = languages.reduce((n, [, v]) => n + v, 0); let at = m;
  b += T('Code by language', 19, m, ry - 16, INK);
  b += `<defs><clipPath id="r"><rect x="${m}" y="${ry}" width="${rw}" height="16" rx="8"/></clipPath></defs><rect x="${m}" y="${ry}" width="${rw}" height="16" rx="8" fill="#dbe7ef"/><g clip-path="url(#r)"><g class="rb">${languages.map(([, v], i) => { const x = at; at += v / all * rw; return `<rect x="${f(x)}" y="${ry}" width="${f(v / all * rw - (i < languages.length - 1 ? 3 : 0))}" height="16" fill="${ink[i]}"/>`; }).join('')}</g></g>`;
  css += `.rb{transform-origin:${m}px 0;animation:rb ${LOOP}s infinite}@keyframes rb{0%,${pc(BACK)}{transform:none;animation-timing-function:ease-in}${pc(BACK + 0.6)},${pc(GO + 1.5)}{transform:scaleX(0);animation-timing-function:cubic-bezier(.3,0,.1,1)}${pc(GO + 5)},to{transform:none}}`;
  let lx = m; let ly = ry + 45;
  languages.forEach(([name, v], i) => {
    const a = text(name, 16, lx + 18, ly, INK, 'body'); const c2 = text(`${v}%`, 16, lx + 18 + a.wide + 7, ly, DIM, 'body'); const size = 18 + a.wide + 7 + c2.wide;
    if (phone && i && i % 2 === 0) { ly += 29; }
    const x = phone ? m + (i % 2) * 166 : lx;
    b += `<circle cx="${f(x + 6)}" cy="${ly - 5.5}" r="6" fill="${ink[i]}"/>` + T(name, 16, x + 18, ly, INK, 'body') + T(`${v}%`, 16, x + 18 + a.wide + 7, ly, DIM, 'body');
    lx += size + 30;
  });

  const alt = `A year of building: ${total} contributions in the last 12 months, on ${active} days. ${streak[0]} ${streak[1]}, longest streak ${best} days. Languages in my projects: ${languages.map(([n, v]) => `${n} ${v}%`).join(', ')}.`;
  fs.writeFileSync(`${out}/${name}.svg`, `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${w} ${h}" width="${w}" height="${h}" role="img" aria-label="${alt}"><title>${alt}</title><style>${css}.v{transform-box:fill-box;transform-origin:center;animation:v 2.6s ease-out infinite}@keyframes v{0%{transform:none;opacity:.5}80%,to{transform:scale(3.2);opacity:0}}@media (prefers-reduced-motion:reduce){*{animation:none!important}.go{display:none}.ln{stroke-dashoffset:0!important}}</style><defs>${Array.from({ length: 10 }, (_, i) => `<path id="d${i}" d="${L.bold[i][1]}"/>`).join('')}</defs>${b}</svg>\n`);
}
fs.mkdirSync(out, { recursive: true });
panel('activity', 846, 582, false);
panel('activity-phone', 360, 682, true);
console.log({ total, active, now, best, weeks: weeks.length, top });
