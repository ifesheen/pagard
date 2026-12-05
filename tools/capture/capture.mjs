// Captures every screen for the case study: UI (day/night, fa/en), wireframe mode, and layout-grid overlay.
// node capture.mjs <outDir> [mode=ui|wf|grid|all] [only]
import { chromium } from 'playwright';
import fs from 'fs';
const OUT = process.argv[2]; const MODE = process.argv[3] || 'all'; const ONLY = process.argv[4];
fs.mkdirSync(OUT, { recursive: true });
const b = await chromium.launch({ executablePath: process.env.CHROME_PATH });
const screens = [
  ['home', '/'], ['home-exp', '/', 'exp'], ['home-design', '/', 'design'], ['home-en', '/', 'en'], ['event', 'event'], ['places', '/galleries'],
  ['map', '/map'], ['calls', '/calls'], ['call', 'call'], ['news', '/news'], ['article', 'newsitem'], ['foryou', '/foryou'],
  ['festivals', '/festivals'], ['digest', '/digest'], ['about', '/about'], ['place', 'gallery'], ['filters', '/', 'sheet'], ['search', '/', 'search'],
];
const X = encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" preserveAspectRatio="none"><rect width="100" height="100" fill="#E6E6EA"/><path d="M0 0L100 100M100 0L0 100" stroke="#B9B9C2" stroke-width="1" vector-effect="non-scaling-stroke"/></svg>`);
const WF_CSS = `
:root,:root[data-theme]{--tint:#2B2B33!important;--tint-soft:#EFEFF2!important;--coral:#8D8D96!important;--label-2:#7A7A84!important;--tone-blue-bg:#EFEFF2!important;--tone-blue-fg:#55555E!important;--tone-coral-bg:#EFEFF2!important;--tone-coral-fg:#55555E!important;--tone-amber-bg:#EFEFF2!important;--tone-amber-fg:#55555E!important;--tone-green-bg:#EFEFF2!important;--tone-green-fg:#55555E!important;--on-tint:#fff!important}
img{content:url("data:image/svg+xml,${X}")!important;filter:none!important}
.map-crop,.map-canvas,.cover:not(img),.tile,.promo-art{background:url("data:image/svg+xml,${X}") center/100% 100% no-repeat!important}
.map-crop *,.tile *,.promo-art *,.tile svg{visibility:hidden!important}
.map-canvas img,.map-canvas svg{opacity:0!important}
.photo{background:none!important}
.splash{display:none!important}
.dot,.crop-pin{background:#8D8D96!important}
`;
const GRID_JS = () => {
  const g = document.createElement('div');
  g.style.cssText = 'position:fixed;inset:0;pointer-events:none;z-index:99999';
  const W = innerWidth, H = innerHeight, M = 16, cols = 4, gut = 16, cw = (W - 2 * M - (cols - 1) * gut) / cols;
  let h = '';
  for (let i = 0; i < cols; i++) h += `<div style="position:absolute;top:0;bottom:0;left:${M + i * (cw + gut)}px;width:${cw}px;background:rgba(255,64,64,.08)"></div>`;
  for (let y = 0; y < H; y += 8) h += `<div style="position:absolute;left:0;right:0;top:${y}px;height:1px;background:rgba(52,82,255,${y % 32 ? .06 : .16})"></div>`;
  h += `<div style="position:absolute;top:0;bottom:0;left:${M}px;width:1px;background:rgba(255,64,64,.7)"></div><div style="position:absolute;top:0;bottom:0;right:${M}px;width:1px;background:rgba(255,64,64,.7)"></div>`;
  g.innerHTML = h; document.body.append(g);
};
const jobs = [];
for (const theme of ['light', 'dark']) for (const kind of ['ui', 'wf', 'grid']) {
  if (MODE !== 'all' && MODE !== kind) continue;
  if (kind !== 'ui' && theme === 'dark') continue;
  jobs.push([theme, kind]);
}
for (const [theme, kind] of jobs) {
  const ctx = await b.newContext({ viewport: { width: 402, height: 874 }, deviceScaleFactor: 2, colorScheme: theme, locale: 'fa-IR' });
  for (const [name, route, extra] of screens) {
    if (ONLY && !ONLY.split(',').includes(name)) continue;
    const p = await ctx.newPage();
    await p.addInitScript(([t]) => { localStorage.clear(); localStorage.setItem('pagard.theme', t); localStorage.setItem('pagard.hint', 'true'); }, [theme]);
    const go = async h => { await p.goto('http://127.0.0.1:8791/?nosplash&now=2026-11-30T08:30:00Z#' + h); await p.waitForTimeout(1500); };
    const first = async (sel) => p.$eval(sel, a => a.getAttribute('href'));
    try {
      if (route === 'event') { await go('/'); await p.evaluate(h => location.hash = h, await first('a[href^="#/event/"]')); }
      else if (route === 'call') { await go('/calls'); await p.evaluate(h => location.hash = h, await first('a[href^="#/call/"]')); }
      else if (route === 'gallery') { await go('/galleries'); await p.evaluate(h => location.hash = h, await first('a[href^="#/gallery/"]')); }
      else if (route === 'newsitem') { await go('/news'); await p.evaluate(h => location.hash = h, await first('a[href^="#/news/"]')); }
      else { await go(route); if (extra === 'exp') await p.click('[data-tab="experience"]'); if (extra === 'design') await p.click('[data-tab="design"]'); if (extra === 'en') await p.click('[data-act="lang"]'); if (extra === 'sheet') await p.click('[data-act="sheet"]');
        if (extra === 'search') { await p.click('[data-act="search"]').catch(() => {}); await p.waitForTimeout(400); const inp = await p.$('input[type="search"],input'); if (inp) { await inp.type('سفال'); } } }
      await p.waitForTimeout(1600);
      await p.evaluate(async () => { for (let y = 0; y < Math.min(document.body.scrollHeight, 6000); y += 500) { scrollTo(0, y); await new Promise(r => setTimeout(r, 80)); } scrollTo(0, 0); });
      if (kind === 'wf') await p.addStyleTag({ content: WF_CSS });
      if (kind === 'grid') await p.evaluate(GRID_JS);
      await p.waitForTimeout(700);
      const tag = kind === 'ui' ? theme : kind;
      await p.screenshot({ path: `${OUT}/${name}-${tag}.jpg`, type: 'jpeg', quality: 88 });
      if (kind !== 'grid' && ['home', 'event', 'places', 'home-exp', 'news', 'calls', 'place'].includes(name))
        await p.screenshot({ path: `${OUT}/${name}-${tag}-full.jpg`, type: 'jpeg', quality: 82, fullPage: true, clip: { x: 0, y: 0, width: 402, height: Math.min(2600, await p.evaluate(() => document.documentElement.scrollHeight)) } });
      console.log('ok', name, tag);
    } catch (e) { console.log('FAIL', name, kind, theme, e.message.slice(0, 120)); }
    await p.close();
  }
  await ctx.close();
}
await b.close();
