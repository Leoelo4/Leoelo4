// Works out the "Code by language" figures from all of my own repositories, private ones included.   node tools/languages.mjs
// It needs a read-only token saved in this repository as the secret PROFILE_TOKEN. Without one, or if GitHub can't be read,
// the last figures in tools/languages.json are kept. Only totals are saved or printed, never a repository's name.
import fs from 'node:fs';

const token = process.env.PROFILE_TOKEN; const API = process.env.GITHUB_API_URL || 'https://api.github.com'; const FILE = new URL('./languages.json', import.meta.url);
const get = async (path) => {
  const r = await fetch(API + path, { headers: { Authorization: `Bearer ${token}`, Accept: 'application/vnd.github+json', 'User-Agent': 'profile-readme' }, signal: AbortSignal.timeout(20000) });
  if (!r.ok) throw new Error(`GitHub answered ${r.status}`);
  return r.json();
};

export function shares(totals, keep = 4) {
  const all = Object.values(totals).reduce((a, b) => a + b, 0); if (!all) throw new Error('No code found');
  const top = Object.entries(totals).sort((a, b) => b[1] - a[1]).slice(0, keep).map(([n, v]) => [n, Math.round(v / all * 100)]).filter(([, v]) => v > 0);
  const rest = 100 - top.reduce((a, [, v]) => a + v, 0);
  return Object.fromEntries(rest > 0 ? [...top, ['Other', rest]] : top);
}

if (!token) console.log('No PROFILE_TOKEN, so the last language figures are kept');
else try {
  const repos = [];
  for (let page = 1; page <= 10; page += 1) { const some = await get(`/user/repos?affiliation=owner&per_page=100&page=${page}`); repos.push(...some); if (some.length < 100) break; }
  const mine = repos.filter((r) => !r.fork); const totals = {};
  for (const r of mine) for (const [name, bytes] of Object.entries(await get(`/repos/${r.full_name}/languages`))) totals[name] = (totals[name] || 0) + bytes;
  const share = shares(totals);
  fs.writeFileSync(FILE, `${JSON.stringify({ measured: new Date().toISOString().slice(0, 10), note: 'share of the code in my own projects, public and private', share }, null, 2)}\n`);
  console.log(`Languages measured across ${mine.length} projects`);
} catch (e) { console.log(`Kept the last language figures: ${e.message}`); }
