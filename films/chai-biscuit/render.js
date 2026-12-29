// node render.js            -> chai-biscuit.mp4 (needs sfx.wav from sfx.py)
// VARIANT=script node ... -> the written-script version (needs sfx_script.py)
// node render.js sheet DIR  -> still frames every 0.4 s, for review
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const fs = require('fs'), path = require('path');
const SCRIPT = process.env.VARIANT === 'script';

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  page.on('pageerror', e => { console.error(e.message); process.exit(1); });
  await page.goto('file://' + path.join(__dirname, 'film.html') + (SCRIPT ? '#script' : ''));
  const frame = async t => Buffer.from((await page.evaluate(t => {
    draw(t); return document.getElementById('c').toDataURL('image/png');
  }, t)).split(',')[1], 'base64');

  if (process.argv[2] === 'sheet') {
    const dir = process.argv[3];
    fs.mkdirSync(dir, { recursive: true });
    for (let i = 0; i < 32; i++) fs.writeFileSync(path.join(dir, `f${String(i).padStart(2, '0')}.png`), await frame(i * 0.4 + 0.05));
  } else {
    const fps = 30;
    const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(fps), '-i', '-',
      '-i', path.join(__dirname, SCRIPT ? 'sfx-script.wav' : 'sfx.wav'), '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p',
      '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', path.join(__dirname, SCRIPT ? 'chai-biscuit-script.mp4' : 'chai-biscuit.mp4')],
      { stdio: ['pipe', 'inherit', 'inherit'] });
    for (let i = 0; i < Math.round((SCRIPT ? 12.3 : 12.8) * fps); i++)
      if (!ff.stdin.write(await frame(i / fps))) await new Promise(r => ff.stdin.once('drain', r));
    ff.stdin.end();
    await new Promise((ok, no) => ff.on('close', c => c ? no(new Error('ffmpeg ' + c)) : ok()));
  }
  await browser.close();
})();
