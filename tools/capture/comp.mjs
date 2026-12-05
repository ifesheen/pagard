import { chromium } from 'playwright';
const b = await chromium.launch({ executablePath: process.env.CHROME_PATH });
for (const [n, u] of [['gi', 'https://galleryinfo.ir/'], ['tiwall', 'https://www.tiwall.com/'], ['pg', 'http://127.0.0.1:8791/?nosplash&now=2026-11-30T08:30:00Z']]) {
  const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true, locale: 'fa-IR', userAgent: 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1' });
  const p = await ctx.newPage(); const t = Date.now();
  try {
    const r = await p.goto(u, { waitUntil: 'domcontentloaded', timeout: 90000 }); await p.waitForTimeout(n === 'pg' ? 3000 : 15000);
    await p.screenshot({ path: `../comp/${n}.png` });
    const m = await p.evaluate(() => {
      const els = [...document.querySelectorAll('a,button,input,select,[role=button]')].filter(e => { const r = e.getBoundingClientRect(); return r.width && r.height; });
      const txt = document.body.innerText;
      return { targets: els.length, small: els.filter(e => { const r = e.getBoundingClientRect(); return r.height < 44; }).length, scrollW: document.documentElement.scrollWidth, h: document.documentElement.scrollHeight,
        openNow: /الان باز|امروز باز|باز است/.test(txt), map: /نقشه/.test(txt), hours: /ساعت/.test(txt), workshop: /کارگاه/.test(txt), design: /دیزاین|طراحی/.test(txt), competition: /مسابقه|فراخوان/.test(txt), nav: [...document.querySelectorAll('nav a, header a')].map(a => a.innerText.trim()).filter(Boolean).slice(0, 14) };
    });
    console.log(n, r.status(), JSON.stringify(m));
  } catch (e) { console.log(n, 'FAIL', e.message.slice(0, 150)); }
  await ctx.close();
}
await b.close();
