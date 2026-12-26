// The ask at the end of a Short, as one small video per kind.   node tools/site-shorts/ask.mjs <follow|subscribe> <boss|site> <out-dir> [stills]
// Writes ask-<ask>-<kind>.mp4 (picture only) and .json; ask.py adds the sound and puts it behind the Shorts.
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import { spawn } from 'node:child_process'; import { createRequire } from 'node:module'; import { fileURLToPath } from 'node:url';
const [ask, kind, out, mode] = process.argv.slice(2), ROOT = path.join(path.dirname(fileURLToPath(import.meta.url)), '../..'), { chromium } = createRequire(path.join(ROOT, 'web/package.json'))('playwright'), local = '/opt/pw-browsers/chromium_headless_shell'; fs.mkdirSync(out, { recursive: true });
const TYPE = { '.html': 'text/html', '.json': 'application/json', '.svg': 'image/svg+xml', '.woff2': 'font/woff2' };
const srv = http.createServer((q, r) => { const f = path.join(ROOT, decodeURIComponent(new URL(q.url, 'http://x').pathname)); fs.readFile(f, (e, d) => { r.writeHead(e ? 404 : 200, { 'content-type': TYPE[path.extname(f)] ?? 'application/octet-stream' }); r.end(e ? '' : d); }); }); await new Promise(r => srv.listen(0, '127.0.0.1', r));
const b = await chromium.launch(fs.existsSync(local) ? { executablePath: fs.realpathSync(local) } : {}), p = await b.newPage(); p.on('pageerror', e => { console.error(e.message); process.exit(1); });
await p.goto(`http://127.0.0.1:${srv.address().port}/tools/site-shorts/ask.html?ask=${ask}&for=${kind}`); await p.waitForFunction(() => !!window.ask, null, { timeout: 30000 });
const info = await p.evaluate(() => window.ask.info), name = `${out}/ask-${ask}-${kind}`, shot = async f => Buffer.from((await p.evaluate(f => window.ask.frame(f), f)).slice(23), 'base64');
if (mode === 'stills') for (const [i, t] of [.05, info.like + .1, info.tap - .05, info.total - .1].entries()) fs.writeFileSync(`${name}-${i}.jpg`, await shot(Math.round(t * 30)));
else {
  fs.writeFileSync(`${name}.json`, JSON.stringify(info));
  // The same encoder settings as the Shorts (render.mjs), so the two can be joined without drawing anything again. The boss
  // Shorts are encoded on GitHub, whose older ffmpeg writes another start quality in the header: stitchable=0 matches it.
  // Set ASK_LOCAL=1 for a boss Short that was encoded here.
  const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-c:v', 'mjpeg', '-framerate', '30', '-i', '-', '-vf', 'scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:v', 'libx264', '-crf', '17', '-preset', 'veryfast', '-g', '30', ...(kind === 'boss' && !process.env.ASK_LOCAL ? ['-x264-params', 'stitchable=0'] : []), '-video_track_timescale', '15360', `${name}.tmp.mp4`], { stdio: ['pipe', 'inherit', 'inherit'] }), done = new Promise((r, j) => ff.on('exit', c => (c ? j(new Error(`ffmpeg ${c}`)) : r())));
  for (let f = 0; f < info.frames; f++) if (!ff.stdin.write(await shot(f))) await new Promise(r => ff.stdin.once('drain', r));
  ff.stdin.end(); await done; fs.renameSync(`${name}.tmp.mp4`, `${name}.mp4`);
}
console.log(ask, kind, info); await b.close(); srv.close();
