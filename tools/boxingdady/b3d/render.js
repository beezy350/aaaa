// node render.js page outdir fps w h [t0 t1]   (env Q="shot=N")
const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path');
(async () => {
  const [, , page_, out, fpsS, wS, hS, t0S, t1S] = process.argv;
  const fps = +fpsS || 30, w = +wS || 720, h = +hS || 1280;
  fs.mkdirSync(out, { recursive: true });
  const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--allow-file-access-from-files'] });
  const page = await browser.newPage({ viewport: { width: w, height: h } });
  page.on('pageerror', e => console.log('ERR', e.message));
  await page.goto('file://' + path.resolve(page_) + `?${process.env.Q || ''}&w=${w}&h=${h}`);
  await page.waitForFunction('window.ready === true', null, { timeout: 120000 });
  const dur = await page.evaluate('window.DUR');
  const marks = []; const t0 = t0S ? +t0S : 0, t1 = t1S ? +t1S : dur; const n = Math.round((t1 - t0) * fps);
  for (let i = 0; i < n; i++) {
    const [data, mk] = await page.evaluate(t => { const m = window.renderAt(t); return [document.querySelector('canvas').toDataURL('image/jpeg', 0.92), m || []]; }, t0 + i / fps);
    fs.writeFileSync(path.join(out, String(i).padStart(5, '0') + '.jpg'), Buffer.from(data.split(',')[1], 'base64')); marks.push(mk);
  }
  fs.writeFileSync(path.join(out, 'marks.json'), JSON.stringify(marks)); console.log('frames', n); await browser.close();
})();
