import { chromium } from 'playwright';
import fs from 'fs';
const DIR = process.argv[2], ONLY = process.argv[3];
const b = await chromium.launch({ executablePath: process.env.CHROME_PATH });
for (const lang of ['fa', 'en']) {
  const p = await b.newPage({ viewport: { width: 1600, height: 1000 }, deviceScaleFactor: 1 });
  await p.goto('file://' + DIR + `/pagard-case-study-${lang}.html`); await p.waitForTimeout(1500);
  await p.evaluate(() => document.fonts.ready);
  const over = await p.evaluate(() => [...document.querySelectorAll('.board')].map((bd, i) => { const r = bd.getBoundingClientRect(); let worst = 0; bd.querySelectorAll('*').forEach(e => { const q = e.getBoundingClientRect(); if (q.height && q.bottom > r.bottom - 34) worst = Math.max(worst, q.bottom - r.bottom + 34); }); return worst > 2 ? `${i}:${Math.round(worst)}` : null; }).filter(Boolean));
  console.log(lang, 'overflow', JSON.stringify(over));
  const out = `${DIR}/boards-${lang}`; fs.mkdirSync(out, { recursive: true });
  const boards = await p.$$('.board');
  for (let i = 0; i < boards.length; i++) { if (ONLY && !ONLY.split(',').includes(String(i))) continue; await boards[i].screenshot({ path: `${out}/${String(i).padStart(2, '0')}.jpg`, type: 'jpeg', quality: 86 }); }
  if (!ONLY) await p.pdf({ path: `${DIR}/Pagard-CaseStudy-${lang.toUpperCase()}.pdf`, width: '1600px', height: '1000px', printBackground: true, margin: { top: 0, bottom: 0, left: 0, right: 0 } });
  await p.close();
}
await b.close();
