const { chromium } = require('playwright'); const path = require('path');
(async () => { const ids = process.argv[2].split(',').map(Number); const fr = +(process.argv[3] || 0.5);
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--allow-file-access-from-files'] });
  for (const N of ids) { const p = await b.newPage({ viewport: { width: 360, height: 640 } }); p.on('pageerror', e => console.log('ERR', N, e.message));
    await p.goto('file://' + path.resolve('choreo.html') + '?shot=' + N + '&w=360&h=640'); await p.waitForFunction('window.ready===true', null, { timeout: 120000 });
    const dur = await p.evaluate('window.DUR'); await p.evaluate(t => window.renderAt(t), dur * fr); await p.screenshot({ path: `/tmp/sb_${N}.png` }); await p.close(); }
  await b.close();
  require('child_process').execSync(`python3 -c "
from PIL import Image,ImageDraw
ids=[${ids}]; sh=Image.new('RGB',(360*8,640*((len(ids)+7)//8)))
for k,i in enumerate(ids):
  im=Image.open(f'/tmp/sb_{i}.png').convert('RGB'); ImageDraw.Draw(im).text((8,8),str(i+1),fill='yellow'); sh.paste(im,((k%8)*360,(k//8)*640))
sh.save('/tmp/sb.jpg',quality=85)"`); })();
