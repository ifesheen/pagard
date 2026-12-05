// Full-page captures without the fixed tab bar (it is overlaid separately in the motion), plus the tab bar itself.
import { chromium } from 'playwright';
const OUT = process.argv[2];
const b = await chromium.launch({ executablePath: process.env.CHROME_PATH });
const jobs = [['home', '/', 'light'], ['home', '/', 'dark'], ['exp', '/', 'light', 'exp'], ['calls', '/calls', 'light'], ['event', 'EVENT', 'light'], ['places', '/galleries', 'light']];
for (const [name, route, theme, extra] of jobs) {
  const ctx = await b.newContext({ viewport: { width: 402, height: 874 }, deviceScaleFactor: 2, colorScheme: theme });
  const p = await ctx.newPage();
  await p.addInitScript(t => { localStorage.clear(); localStorage.setItem('pagard.theme', t); localStorage.setItem('pagard.hint', 'true'); }, theme);
  const base = 'http://127.0.0.1:8791/?nosplash&now=2026-11-30T08:30:00Z#';
  if (route === 'EVENT') { await p.goto(base + '/'); await p.waitForTimeout(1200); const h = await p.$eval('a[href^="#/event/"]', a => a.getAttribute('href')); await p.evaluate(h => location.hash = h, h); }
  else await p.goto(base + route);
  await p.waitForTimeout(1500);
  if (extra === 'exp') { await p.click('[data-tab="experience"]'); await p.waitForTimeout(1200); }
  await p.evaluate(async () => { for (let y = 0; y < 3600; y += 400) { scrollTo(0, y); await new Promise(r => setTimeout(r, 90)); } scrollTo(0, 0); });
  await p.waitForTimeout(600);
  await p.locator('.tabbar').screenshot({ path: `${OUT}/tab-${name}-${theme}.png` });
  await p.addStyleTag({ content: '.tabbar{display:none!important}.mini-bar{display:none!important}' });
  await p.waitForTimeout(200);
  const h = Math.min(3600, await p.evaluate(() => document.documentElement.scrollHeight));
  await p.screenshot({ path: `${OUT}/f-${name}-${theme}.jpg`, type: 'jpeg', quality: 90, fullPage: true, clip: { x: 0, y: 0, width: 402, height: h } });
  console.log(name, theme, h);
  await ctx.close();
}
await b.close();
