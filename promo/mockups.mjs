// Renders 3 presentation mockups (2400x1600 PNG) from the real app screenshots. node mockups.mjs <playwright dir>
import { createRequire } from 'module';
import fs from 'fs';
import path from 'path';
import { fileURLToPath, pathToFileURL } from 'url';
const HERE = path.dirname(fileURLToPath(import.meta.url));
const { chromium } = createRequire(path.join(process.argv[2], 'x.js'))('playwright');
const OUT = path.join(HERE, 'mockups'); fs.mkdirSync(OUT, { recursive: true });
const img = (n) => pathToFileURL(path.join(HERE, 'assets', n)).href;
const phone = (n, x, y, w, r = 0, night = false) => `<div class="ph ${night ? 'n' : ''}" style="left:${x}px;top:${y}px;width:${w}px;transform:rotate(${r}deg)"><div class="st"><b></b></div><img src="${img(n + '.jpg')}"></div>`;
const text = (html, css) => `<div class="t" style="${css}">${html}</div>`;
const logo = (n, css) => `<img src="${img(n)}" style="position:absolute;${css}">`;
const pages = {
  '1-hero': `<body style="background:#3452FF">${logo('pagard-logo-fa-light.svg', 'right:150px;top:150px;width:430px')}${text('راهنمای هفتگی<br>هنر و تجربه‌ی<br>تهران', 'right:150px;top:560px;font-size:112px;color:#fff')}${phone('home-exp-light', 150, 330, 600, -6)}${phone('home-light', 640, 160, 640, 0)}`,
  '2-day-night': `<body style="background:linear-gradient(90deg,#0B0B0F 50%,#F4F6FD 50%)">${phone('event-dark', 330, 170, 600, 0, true)}${phone('event-light', 1470, 170, 600)}`,
  '3-screens': `<body style="background:#F4F6FD">${text('این هفته، مکان‌ها، <span style="color:#3452FF">مسابقه‌ها</span>', 'left:0;right:0;text-align:center;top:90px;font-size:96px')}${['foryou-light', 'calls-light', 'home-light', 'places-light', 'map-light'].map((n, i) => phone(n, 90 + i * 452, i % 2 ? 460 : 340, 410)).join('')}`,
};
const css = `@font-face{font-family:E;src:url(${pathToFileURL(path.join(HERE, 'assets/fonts/estedad-arabic-wght-normal.woff2')).href});font-weight:100 900}*{margin:0;padding:0;box-sizing:border-box}body{width:2400px;height:1600px;overflow:hidden;position:relative;direction:rtl;font-family:E}
.ph{position:absolute;aspect-ratio:402/920;border:14px solid #0B0B0F;border-radius:86px;background:#fff;overflow:hidden;box-shadow:0 60px 110px rgba(10,16,60,.32)}.ph .st{height:5%;position:relative;background:#fff}.ph .st b{position:absolute;left:35%;width:30%;top:22%;height:64%;border-radius:40px;background:#000}.ph img{display:block;width:100%}.ph.n{border-color:#26272F;background:#0B0B0F}.ph.n .st{background:#0B0B0F}.t{position:absolute;font-weight:800;line-height:1.55;color:#0B0B0F}`;
const b = await chromium.launch({ executablePath: process.env.CHROME_PATH });
const p = await b.newPage({ viewport: { width: 2400, height: 1600 } });
for (const [name, body] of Object.entries(pages)) {
  const f = path.join(OUT, name + '.html'); fs.writeFileSync(f, `<!doctype html><html lang="fa"><meta charset="utf-8"><style>${css}</style>${body}</body></html>`);
  await p.goto(pathToFileURL(f).href); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(400);
  await p.screenshot({ path: path.join(OUT, name + '.png') }); fs.unlinkSync(f);
}
await b.close(); console.log('ok');
