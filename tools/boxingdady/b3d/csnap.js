// node csnap.js shotsfile ids times out.jpg  -> grid (rows=shots, cols=times)
const { chromium } = require('playwright'); const path = require('path');
(async () => { const [, , sf, idsS, tsS, out] = process.argv; const ids = idsS.split(',').map(Number), ts = tsS.split(',').map(Number);
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--allow-file-access-from-files'] });
  const files = [];
  for (const N of ids) { const p = await b.newPage({ viewport: { width: 300, height: 533 } }); p.on('pageerror', e => console.log('ERR', N, e.message)); p.on('console', m => { if (m.type() === 'error') console.log('CONSOLE', m.text()); });
    await p.goto('file://' + path.resolve('choreo.html') + `?shots=${sf}&shot=${N}&w=300&h=533`); await p.waitForFunction('window.ready===true', null, { timeout: 120000 });
    for (const t of ts) { await p.evaluate(t => window.renderAt(t), t); const f = `/tmp/cs_${N}_${t}.png`; await p.screenshot({ path: f }); files.push(f); }
    await p.close(); }
  await b.close();
  require('child_process').execSync(`python3 -c "
from PIL import Image
fs='${files.join(' ')}'.split(); n=${ts.length}; rows=len(fs)//n
sh=Image.new('RGB',(300*n,533*rows))
for i,f in enumerate(fs): sh.paste(Image.open(f).convert('RGB'),((i%n)*300,(i//n)*533))
sh.save('${out}',quality=85)"`); console.log('ok'); })();
