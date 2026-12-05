// Screenshots each real component from the running app, Day and Night.
import { chromium } from 'playwright';
import fs from 'fs';
const OUT = process.argv[2]; fs.mkdirSync(OUT, { recursive: true });
const b = await chromium.launch({ executablePath: process.env.CHROME_PATH });
const list = [
  ['app-header', '/', '.nav-row'], ['icon-buttons', '/', '.nav-tools'], ['large-title', '/', '.large-title'], ['tabs', '/', '.home-tabs'],
  ['chips', '/', '.filter-bar'], ['section-head', '/', '.sec-head'], ['feature-card', '/', '.carousel .feature'], ['row', '/', '.group .cell'],
  ['tab-bar', '/', '.tabbar'], ['callout', '/calls', '.callout'], ['call-row', '/calls', '.group .cell'], ['month-row', '/festivals', '.fest'],
  ['promo', '/news', '.promo'], ['news-card', '/news', '.news.big'], ['news-type', '/news', '.news .tile.type'], ['search-field', '/galleries', 'input[type="search"], .search'],
  ['buttons', 'EVENT', '.actions, .quick-actions'], ['fact-row', 'EVENT', '.detail-facts, .facts, dl'], ['sheet', 'SHEET', '.sheet'], ['map', '/map', '.map-shell'],
  ['exp-tile', '/', 'EXP'], ['tags', '/calls', '.cell-meta'],
];
for (const theme of ['light', 'dark']) {
  const ctx = await b.newContext({ viewport: { width: 402, height: 874 }, deviceScaleFactor: 3, colorScheme: theme });
  for (const [name, route, sel] of list) {
    if (process.argv[3] && !process.argv[3].split(',').includes(name)) continue;
    const p = await ctx.newPage();
    await p.addInitScript(t => { localStorage.clear(); localStorage.setItem('pagard.theme', t); localStorage.setItem('pagard.hint', 'true'); }, theme);
    const base = 'http://127.0.0.1:8791/?nosplash&now=2026-11-30T08:30:00Z#';
    try {
      if (route === 'EVENT') { await p.goto(base + '/'); await p.waitForTimeout(1200); const h = await p.$eval('a[href^="#/event/"]', a => a.getAttribute('href')); await p.evaluate(h => location.hash = h, h); }
      else if (route === 'SHEET') { await p.goto(base + '/'); await p.waitForTimeout(1200); await p.click('[data-act="sheet"]'); }
      else { await p.goto(base + route); }
      await p.waitForTimeout(1500);
      let s = sel;
      if (sel === 'EXP') { await p.click('[data-tab="experience"]'); await p.waitForTimeout(1200); s = '.group .cell:has(.tile.exp)'; }
      if (name !== 'tab-bar') await p.addStyleTag({ content: '.tabbar{display:none!important}' });
      const loc = p.locator(s).first(); await loc.scrollIntoViewIfNeeded(); await p.waitForTimeout(400);
      await loc.screenshot({ path: `${OUT}/${name}-${theme}.png`, animations: 'disabled' });
      console.log('ok', name, theme);
    } catch (e) { console.log('FAIL', name, theme, e.message.slice(0, 90)); }
    await p.close();
  }
  await ctx.close();
}
await b.close();
