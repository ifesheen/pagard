// Records one continuous, scripted tour of the real app (with visible taps) for the motion.
//   node record.mjs <folder with node_modules/playwright> <frames out dir>     (serve app/ on :8791 first)
// Times below are seconds of recording; video time = recording time + 4 (the hook).
import { createRequire } from 'module';
import fs from 'fs';
import path from 'path';
const { chromium } = createRequire(path.join(process.argv[2], 'x.js'))('playwright');
const OUT = process.argv[3]; fs.mkdirSync(OUT, { recursive: true });
const b = await chromium.launch({ executablePath: process.env.CH || process.env.CHROME_PATH, args: ['--window-size=1000,1900'] });
const ctx = await b.newContext({ viewport: { width: 804, height: 1668 }, deviceScaleFactor: 1, colorScheme: 'light', hasTouch: false });
const p = await ctx.newPage();
await p.addInitScript(() => {
  if (!sessionStorage.getItem('init')) { localStorage.clear(); localStorage.setItem('pagard.theme', 'light'); localStorage.setItem('pagard.hint', 'true'); sessionStorage.setItem('init', '1'); }
  document.addEventListener('DOMContentLoaded', () => {
    const s = document.createElement('style');
    s.textContent = 'html{zoom:2;scrollbar-width:none}::-webkit-scrollbar{display:none}.tabbar{padding-bottom:10px}#tap{position:fixed;z-index:99999;width:56px;height:56px;margin:-28px 0 0 -28px;border-radius:50%;background:rgba(52,82,255,.28);border:2px solid rgba(52,82,255,.75);pointer-events:none;transform:scale(0);opacity:0}';
    document.head.append(s);
  });
});
await p.goto('http://127.0.0.1:8791/?nosplash&now=2026-11-30T08:30:00Z#/'); await p.waitForTimeout(2500);

const cdp = await ctx.newCDPSession(p);
const frames = []; let on = true;
cdp.on('Page.screencastFrame', async (f) => { frames.push({ t: f.metadata.timestamp, d: f.data }); if (on) await cdp.send('Page.screencastFrameAck', { sessionId: f.sessionId }).catch(() => {}); });
const t0 = Date.now() / 1000;
await cdp.send('Page.startScreencast', { format: 'jpeg', quality: 92, maxWidth: 804, maxHeight: 1668, everyNthFrame: 1 });
const now = () => Date.now() / 1000 - t0;
const at = async (t) => { const w = t - now(); if (w > 0) await p.waitForTimeout(w * 1000); else if (w < -0.8) console.log('late', t, (-w).toFixed(1)); };
const log = [];
async function tap(t, sel, name) {
  await at(t - 0.35);
  try {
    const l = p.locator(sel).first(); const bb = await l.boundingBox({ timeout: 1500 });
    await p.evaluate(([x, y]) => { let d = document.getElementById('tap'); if (!d) { d = document.createElement('div'); d.id = 'tap'; document.documentElement.append(d); }
      d.style.left = x / 2 + 'px'; d.style.top = y / 2 + 'px';
      d.animate([{ transform: 'scale(.3)', opacity: 0 }, { transform: 'scale(1)', opacity: 1, offset: .45 }, { transform: 'scale(1.5)', opacity: 0 }], { duration: 650, easing: 'ease-out' }); }, [bb.x + bb.width / 2, bb.y + bb.height / 2]);
    await at(t); await l.click({ timeout: 1500 }); log.push([name || sel, +now().toFixed(1)]);
  } catch (e) { console.log('FAIL', name || sel, e.message.split('\n')[0]); }
}
// eased scroll to y (in app points), over `dur` seconds
async function scroll(t, y, dur) {
  await at(t);
  await p.evaluate(([y, dur]) => new Promise((res) => { const el = document.scrollingElement, from = el.scrollTop, to = y * (el.scrollHeight / document.documentElement.offsetHeight || 1), s = performance.now();
    const step = (n) => { const k = Math.min(1, (n - s) / (dur * 1000)), e = k < .5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2; el.scrollTop = from + (to - from) * e; k < 1 ? requestAnimationFrame(step) : res(); }; requestAnimationFrame(step); }), [y, dur]);
}
const tabbar = (h) => `.tabbar a[href="#${h}"]`;
// 0-6 home
await scroll(1.2, 620, 2.2); await scroll(4.2, 0, 1.4);
// 6-10 quick filter + filter sheet
await tap(6.5, '.filter-bar button >> nth=0', 'open-now'); await tap(7.7, '[data-act="sheet"]', 'filters'); await tap(9.4, '.sheet-done', 'close');
await tap(10.2, '.filter-bar button >> nth=0', 'open-now-off');
// 10-16 event detail, save, remind
await tap(11.1, 'a.feature >> nth=0', 'event'); await tap(12.6, '[data-act="save"] >> nth=-1', 'save'); await tap(13.7, 'button:has-text("یادآوری کن") >> nth=-1', 'remind');
await scroll(14.6, 420, 1.2); await tap(16.1, '.nav-back', 'back');
// 16-22 new experiences, theatre
await tap(17.0, '[data-tab="experience"]', 'experience'); await scroll(17.8, 700, 2.0); await scroll(20.0, 0, .7); await tap(21.2, '[data-tab="theater"]', 'theatre');
// 22-26 design tab (honest empty state)
await tap(22.4, '[data-tab="design"]', 'design'); await scroll(23.4, 430, 1.8); await scroll(25.4, 0, .5);
// 26-30 search
await tap(26.2, '[data-tab="theater"]', 'theatre-again'); await tap(27.0, '[data-act="search"]', 'search'); await at(27.7); await p.keyboard.type('تئاتر شهر', { delay: 110 });
await scroll(29.0, 260, .8);
// 30-38 places, map, pin, walks
await tap(30.4, tabbar('/galleries'), 'places'); await scroll(31.2, 360, 1.2); await scroll(32.6, 0, .6); await tap(33.7, 'a[href="#/map"]', 'map');
await tap(35.2, '[data-act="zoom"] >> nth=0', 'zoom'); await tap(36.3, 'button.pin.has >> nth=0', 'pin'); await scroll(37.0, 620, .9);
// 38-44 competitions
await tap(38.4, tabbar('/calls'), 'calls'); await tap(39.7, 'button:has-text("رایگان")', 'free'); await tap(41.0, 'a[href^="#/call/"] >> nth=0', 'call'); await scroll(42.0, 330, 1.3);
// 44-48 news and festivals
await tap(44.4, tabbar('/news'), 'news'); await scroll(45.0, 480, 1.0); await scroll(46.1, 0, .5); await tap(46.9, 'a[href="#/festivals"]', 'festivals');
// 48-54 for you and weekly digest
await tap(48.5, tabbar('/foryou'), 'foryou'); await scroll(49.4, 330, 1.0); await scroll(50.6, 0, .5); await tap(51.7, 'a[href="#/digest"]', 'digest'); await scroll(52.4, 520, 1.4);
// 54-60 home, night, English
await tap(54.4, tabbar('/'), 'home'); await tap(55.2, '[data-tab="visual_art"]', 'visual'); await tap(56.3, '.theme-btn', 'night'); await tap(58.1, '[data-act="lang"]', 'english'); await scroll(59.0, 300, 1.0);
await at(60.6);
on = false; await cdp.send('Page.stopScreencast');
frames.sort((a, b) => a.t - b.t);
let list = ''; const rel = frames.map((f) => Math.max(0, f.t - t0));
frames.forEach((f, i) => { const name = `f${String(i).padStart(5, '0')}.jpg`; fs.writeFileSync(`${OUT}/${name}`, Buffer.from(f.d, 'base64'));
  const start = i === 0 ? 0 : rel[i], end = i < frames.length - 1 ? rel[i + 1] : 60.6; list += `file '${name}'\nduration ${Math.max(0.001, end - start).toFixed(4)}\n`; });
list += `file 'f${String(frames.length - 1).padStart(5, '0')}.jpg'\n`;
fs.writeFileSync(`${OUT}/list.txt`, list);
console.log('frames', frames.length, JSON.stringify(log.map((x) => x.join('@'))));
await b.close();
