// Full-page screenshots of every screen in Day and Night + automatic layout checks.
import { chromium } from 'playwright';
import fs from 'fs';
const OUT = process.argv[2] || 'shots';
const ONLY = process.argv[3];
fs.mkdirSync(OUT, { recursive: true });
const b = await chromium.launch({ executablePath: process.env.CHROME_PATH }).catch(() => chromium.launch());
const screens = [
  ['01-home', '/'], ['02-home-exp', '/', 'exp'], ['03-home-en', '/', 'en'], ['04-event', 'event'], ['05-places', '/galleries'],
  ['06-map', '/map'], ['07-calls', '/calls'], ['08-call', 'call'], ['09-news', '/news'], ['10-newsitem', 'newsitem'],
  ['11-foryou', '/foryou'], ['12-festivals', '/festivals'], ['13-digest', '/digest'], ['14-about', '/about'],
  ['15-gallery', 'gallery'], ['16-sheet', '/', 'sheet'], ['17-design', '/', 'design'], ['18-event-design', 'event2'],
];
const report = [];
for (const theme of ['light', 'dark']) {
  const ctx = await b.newContext({ viewport: { width: 402, height: 874 }, deviceScaleFactor: 1, colorScheme: theme, locale: 'fa-IR' });
  for (const [name, route, extra] of screens) {
    if (ONLY && !name.includes(ONLY)) continue;
    const p = await ctx.newPage();
    const errs = [];
    p.on('console', m => m.type() === 'error' && errs.push(m.text()));
    p.on('pageerror', e => errs.push('PAGEERR ' + e.message));
    await p.addInitScript(t => { localStorage.clear(); localStorage.setItem('pagard.theme', t); localStorage.setItem('pagard.hint', 'true'); }, theme === 'dark' ? 'dark' : 'light');
    const go = async h => { await p.goto('http://127.0.0.1:8791/?nosplash#' + h); await p.waitForTimeout(1800); };
    const first = async (sel) => p.$eval(sel, a => a.getAttribute('href'));
    try {
      if (route === 'event') { await go('/'); await p.click('[data-tab="visual_art"]').catch(() => {}); await p.waitForTimeout(500); await p.evaluate(h => location.hash = h, await first('a[href^="#/event/"]')); }
      else if (route === 'event2') { await go('/'); await p.click('[data-tab="design"]').catch(() => {}); await p.waitForTimeout(500); const h = await first('a[href^="#/event/"]').catch(() => null); if (h) await p.evaluate(h => location.hash = h, h); }
      else if (route === 'call') { await go('/calls'); await p.evaluate(h => location.hash = h, await first('a[href^="#/call/"]')); }
      else if (route === 'gallery') { await go('/galleries'); await p.evaluate(h => location.hash = h, await first('a[href^="#/gallery/"]')); }
      else if (route === 'newsitem') { await go('/news'); await p.evaluate(h => location.hash = h, await first('a[href^="#/news/"]')); }
      else { await go(route); if (extra === 'exp') await p.click('[data-tab="experience"]'); if (extra === 'en') await p.click('[data-act="lang"]'); if (extra === 'sheet') await p.click('[data-act="sheet"]'); if (extra === 'design') await p.click('[data-tab="design"]'); }
      await p.waitForTimeout(1800);
      // let lazy images load
      await p.evaluate(async () => { for (let y = 0; y < document.body.scrollHeight; y += 600) { scrollTo(0, y); await new Promise(r => setTimeout(r, 120)); } scrollTo(0, 0); });
      await p.waitForTimeout(900);
      const checks = await p.evaluate(() => {
        const W = innerWidth, out = [];
        if (document.documentElement.scrollWidth > W + 1) out.push('page overflows horizontally: ' + document.documentElement.scrollWidth);
        for (const el of document.querySelectorAll('body *')) {
          const r = el.getBoundingClientRect(); const cs = getComputedStyle(el);
          if (!r.width || cs.visibility === 'hidden' || cs.display === 'none') continue;
          if (el.closest('.carousel,.chips,.seg,.scroller,[data-carousel],.tabs,.map-wrap,.map-crop,.crop-layer,.sheet-scroll,nav,.cover,.promo-art')) continue;
          if ((r.right > W + 1 || r.left < -1) && cs.position !== 'fixed') out.push('outside viewport: ' + el.tagName + '.' + el.className + ' ' + Math.round(r.left) + '..' + Math.round(r.right));
          if (el.children.length === 0 && el.textContent.trim() && el.scrollWidth > el.clientWidth + 2 && cs.overflow !== 'visible' && cs.textOverflow !== 'ellipsis') out.push('text clipped: ' + el.className + ' «' + el.textContent.trim().slice(0, 40) + '»');
        }
        for (const im of document.images) if (im.complete && im.naturalWidth === 0 && im.src) out.push('broken img ' + im.src.slice(-50));
        for (const a of document.querySelectorAll('a,button')) { const r = a.getBoundingClientRect(); if (r.width && r.height && r.height < 24 && r.width < 24) out.push('small target ' + (a.getAttribute('aria-label') || a.className) + ' ' + Math.round(r.width) + 'x' + Math.round(r.height)); }
        return [...new Set(out)].slice(0, 25);
      });
      await p.screenshot({ path: `${OUT}/${name}-${theme}.png`, fullPage: true });
      report.push({ name, theme, checks, errs: errs.slice(0, 5), h: await p.evaluate(() => document.documentElement.scrollHeight) });
    } catch (e) { report.push({ name, theme, fail: e.message.slice(0, 200) }); }
    await p.close();
  }
  await ctx.close();
}
fs.writeFileSync(`${OUT}/report.json`, JSON.stringify(report, null, 1));
for (const r of report) console.log(r.name, r.theme, r.h, r.fail || '', JSON.stringify(r.checks || []), r.errs?.length ? 'ERR ' + r.errs.join(' | ') : '');
await b.close();
