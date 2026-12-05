// Records the app's real splash at 1080x1920 (viewport 540x960 @2x) via CDP screencast; writes frames + a concat list with real durations.
import { chromium } from 'playwright';
import fs from 'fs';
const OUT = process.argv[2]; fs.mkdirSync(OUT, { recursive: true });
const b = await chromium.launch({ executablePath: process.env.CHROME_PATH });
const ctx = await b.newContext({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1, colorScheme: 'light' });
const p = await ctx.newPage();
await p.addInitScript(() => { localStorage.clear(); localStorage.setItem('pagard.theme', 'light'); document.addEventListener('DOMContentLoaded', () => { const st = document.createElement('style'); st.textContent = 'html{zoom:2}'; document.head.append(st); }); });
const cdp = await ctx.newCDPSession(p);
const frames = [];
cdp.on('Page.screencastFrame', async (f) => { frames.push({ t: f.metadata.timestamp, d: f.data }); await cdp.send('Page.screencastFrameAck', { sessionId: f.sessionId }); });
await p.goto('http://127.0.0.1:8791/?now=2026-11-30T08:30:00Z', { waitUntil: 'commit' });
await cdp.send('Page.startScreencast', { format: 'jpeg', quality: 92, maxWidth: 1080, maxHeight: 1920, everyNthFrame: 1 });
await p.waitForTimeout(5200);
await cdp.send('Page.stopScreencast'); await new Promise(r => setTimeout(r, 300));
let list = '';
frames.forEach((f, i) => {
  const name = `f${String(i).padStart(4, '0')}.jpg`; fs.writeFileSync(`${OUT}/${name}`, Buffer.from(f.d, 'base64'));
  const dur = i < frames.length - 1 ? frames[i + 1].t - f.t : 0.04;
  list += `file '${name}'\nduration ${dur.toFixed(4)}\n`;
});
fs.writeFileSync(`${OUT}/list.txt`, list);
console.log('frames', frames.length, 'span', (frames.at(-1).t - frames[0].t).toFixed(2));
await b.close();
