// Usage: node render.js [fps] [outDir] [onlyTimes(comma list, optional)]
const http = require('http');
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');

const FPS = Number(process.argv[2] || 30);
const OUT = process.argv[3] || path.join(__dirname, 'frames');
const ONLY = process.argv[4] ? process.argv[4].split(',').map(Number) : null;
const ROOT = __dirname;
const types = { '.html': 'text/html', '.js': 'text/javascript' };

const server = http.createServer((req, res) => {
  const p = path.join(ROOT, decodeURIComponent(req.url.split('?')[0]));
  if (!p.startsWith(ROOT) || !fs.existsSync(p)) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'Content-Type': types[path.extname(p)] || 'application/octet-stream' });
  fs.createReadStream(p).pipe(res);
});

(async () => {
  await new Promise(r => server.listen(0, r));
  const port = server.address().port;
  fs.mkdirSync(OUT, { recursive: true });
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  page.on('console', m => console.log('[page]', m.text()));
  page.on('pageerror', e => console.log('[pageerror]', e.message));
  await page.goto(`http://localhost:${port}/scene.html`);
  await page.waitForFunction(() => window.ready === true, null, { timeout: 60000 });
  const dur = await page.evaluate(() => window.DURATION);
  fs.writeFileSync(path.join(ROOT, 'events.json'), JSON.stringify(await page.evaluate(() => window.EVENTS), null, 1));
  const times = ONLY || Array.from({ length: Math.round(dur * FPS) }, (_, i) => i / FPS);
  const t0 = Date.now();
  const [K, NS] = (process.env.SHARD || '0/1').split('/').map(Number);
  for (let i = 0; i < times.length; i++) {
    if (i % NS !== K) continue;
    await page.evaluate(t => window.renderAt(t), times[i]);
    const name = ONLY ? `t${times[i].toFixed(2)}.png` : `f${String(i).padStart(5, '0')}.png`;
    if (!ONLY && fs.existsSync(path.join(OUT, name)) && fs.statSync(path.join(OUT, name)).size > 100000) continue;
    await page.screenshot({ path: path.join(OUT, name), type: 'png' });
    if (i % 60 === 0) console.log(`frame ${i}/${times.length}  ${((Date.now() - t0) / 1000).toFixed(0)}s`);
  }
  await browser.close(); server.close();
})();
