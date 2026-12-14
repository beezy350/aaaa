const { chromium } = require('playwright'); const path = require('path');
(async () => { const ids = process.argv[2].split(',').map(Number); const frac = (process.argv[3]||'0.5').split(',').map(Number);
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--allow-file-access-from-files'] });
  for (const N of ids) { const p = await b.newPage({ viewport: { width: 360, height: 640 } }); p.on('pageerror', e => console.log('ERR', N, e.message));
    await p.goto('file://' + path.resolve('prod.html') + '?shot=' + N + '&w=360&h=640'); await p.waitForFunction('window.ready===true', null, { timeout: 120000 });
    const dur = await p.evaluate('window.DUR');
    for (const fr of frac) { await p.evaluate(t => window.renderAt(t), dur*fr); await p.screenshot({ path: `/tmp/sa_${N}_${fr}.png` }); }
    await p.close(); console.log('done', N); }
  await b.close(); })();
