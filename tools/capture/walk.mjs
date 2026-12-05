// Scripted cognitive walkthrough on the real app: each task as the shortest sensible path, with a screenshot per step.
import { chromium } from 'playwright';
import fs from 'fs';
const OUT = process.argv[2]; fs.mkdirSync(OUT, { recursive: true });
const b = await chromium.launch({ executablePath: process.env.CHROME_PATH });
const base = 'http://127.0.0.1:8791/?nosplash&now=2026-11-30T08:30:00Z';
const tasks = {
  t1_open_now: ['[data-act="chip"][data-f="open"], .filter-bar button:nth-child(1)', 'a[href^="#/event/"]'],
  t2_save_remind: ['a[href^="#/event/"]', '[data-act="save"]', 'button:has-text("یادآوری کن")', 'a:has-text("برای شما"), .tabbar a[href="#/foryou"]'],
  t3_design_call: ['.tabbar a[href="#/calls"]', '[data-okind="free"], button:has-text("رایگان")', 'a[href^="#/call/"]'],
  t4_gallery_map: ['.tabbar a[href="#/galleries"]', 'a[href="#/map"]', 'button.pin >> nth=3', '.peek a[href^="#/gallery/"], a[href^="#/gallery/"]'],
  t5_pottery: ['[data-act="search"]', 'TYPE:سفال'],
  t6_design_events: ['[data-tab="design"]'],
};
for (const [name, steps] of Object.entries(tasks)) {
  const ctx = await b.newContext({ viewport: { width: 402, height: 874 }, deviceScaleFactor: 1 });
  const p = await ctx.newPage(); await p.goto(base + '#/'); await p.waitForTimeout(1500);
  await p.screenshot({ path: `${OUT}/${name}-0.png` });
  let i = 0, log = [];
  for (const s of steps) {
    i++;
    try {
      if (s.startsWith('TYPE:')) await p.keyboard.type(s.slice(5), { delay: 40 });
      else { const l = p.locator(s).first(); const bb = await l.boundingBox({ timeout: 4000 }); const label = (await l.innerText().catch(() => '')) || (await l.getAttribute('aria-label')) || ''; log.push({ i, label: label.replace(/\s+/g, ' ').slice(0, 40), y: bb && Math.round(bb.y), h: bb && Math.round(bb.height), belowFold: bb ? bb.y > 874 - 83 : null }); await l.click({ timeout: 4000 }); }
      await p.waitForTimeout(1300); await p.screenshot({ path: `${OUT}/${name}-${i}.png` });
    } catch (e) { log.push({ i, step: s, fail: e.message.slice(0, 90) }); break; }
  }
  console.log(name, JSON.stringify(log), await p.evaluate(() => location.hash));
  await ctx.close();
}
await b.close();
