// node tools/daily-shorts/render.mjs <slug> <out-dir> [stills]    draws one daily Short (daily.js); finish.py adds the sound
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import { spawn } from 'node:child_process'; import { createRequire } from 'node:module'; import { fileURLToPath } from 'node:url';
const [slug, out, mode] = process.argv.slice(2), ROOT = path.join(path.dirname(fileURLToPath(import.meta.url)), '../..'), { chromium } = createRequire(path.join(ROOT, 'web/package.json'))('playwright'), local = '/opt/pw-browsers/chromium_headless_shell', T = Date.now(); fs.mkdirSync(out, { recursive: true });
const TYPE = { '.jpg': 'image/jpeg', '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.svg': 'image/svg+xml', '.webp': 'image/webp', '.woff2': 'font/woff2' };
const srv = http.createServer((q, r) => { const f = path.join(ROOT, decodeURIComponent(new URL(q.url, 'http://x').pathname)); fs.readFile(f, (e, d) => { r.writeHead(e ? 404 : 200, { 'content-type': TYPE[path.extname(f)] ?? 'application/octet-stream' }); r.end(e ? '' : d); }); }); await new Promise(r => srv.listen(0, '127.0.0.1', r));
const b = await chromium.launch(fs.existsSync(local) ? { executablePath: fs.realpathSync(local) } : {}), p = await b.newPage({ viewport: { width: 1080, height: 1920 } }); p.on('pageerror', e => { console.error(`${slug}: ${e.message}`); process.exit(1); });
await p.goto(`http://127.0.0.1:${srv.address().port}/tools/daily-shorts/daily.html?short=${slug}`); await p.waitForFunction(() => !!window.film, null, { timeout: 60000 });
const info = await p.evaluate(() => film.info), shot = async f => Buffer.from((await p.evaluate(f => film.frame(f), f)).slice(23), 'base64');
if (mode === 'stills') { // the fullest moment of the hook, of every scene and of the end
  const e = info.segs[2].t0, times = [info.scenes[0] - .15, ...info.scenes.map(t => t + .9), ...info.scenes.map((t, i) => (info.scenes[i + 1] ?? e) - .15), info.total - .4]; for (const [i, t] of times.entries()) fs.writeFileSync(`${out}/${slug}-${String(i).padStart(2, '0')}.jpg`, await shot(Math.round(t * 30))); console.log(slug, info.total.toFixed(1), 's', times.length, 'stills');
} else {
  fs.writeFileSync(`${out}/short.json`, JSON.stringify(info));
  const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-c:v', 'mjpeg', '-framerate', '30', '-i', '-', '-vf', 'scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:v', 'libx264', '-crf', '17', '-preset', 'veryfast', '-g', '30', '-video_track_timescale', '15360', `${out}/short.tmp.mp4`], { stdio: ['pipe', 'inherit', 'inherit'] }), done = new Promise((r, j) => ff.on('exit', c => (c ? j(new Error(`ffmpeg ${c}`)) : r())));
  for (let f = 0; f < info.frames; f++) if (!ff.stdin.write(await shot(f))) await new Promise(r => ff.stdin.once('drain', r));
  ff.stdin.end(); await done; fs.renameSync(`${out}/short.tmp.mp4`, `${out}/short-00.mp4`); console.log(slug, info.frames, 'frames', Math.round((Date.now() - T) / 1000), 's');
}
await b.close(); srv.close();
