"""Sound, the ask, captions and texts for a drawn daily Short (D260).   python3 finish.py <slug> <dir> <ask-dir> [release-dir]
<dir> holds short-00.mp4 and short.json (render.mjs). Writes, in <release-dir> (default <dir>): <slug>-short.mp4 for YouTube (asks to subscribe),
<slug>-ig-short.mp4 for Instagram and TikTok (asks to follow), <slug>-captions.srt, <slug>-youtube.json, <slug>-instagram.txt, <slug>-short-sheet.jpg."""
import hashlib, json, os, subprocess, sys
slug, d, askd = sys.argv[1:4]; rel = sys.argv[4] if len(sys.argv) > 4 else d; HERE = os.path.dirname(os.path.abspath(__file__)); run = lambda *a: subprocess.run(a, check=True, stdout=subprocess.DEVNULL); os.makedirs(rel, exist_ok=True); os.makedirs(askd, exist_ok=True)
info = json.load(open(f'{d}/short.json')); T = json.load(open(f'{HERE}/../../media-src/video/daily/{slug}.json')); y = T['youtube']
# the backing track: the one the topic file names, else the one that was used longest ago
M = f'{HERE}/../../media-src/video'; lib = sorted(f[:-4] for f in (os.listdir(f'{M}/music') if os.path.isdir(f'{M}/music') else []) if f.endswith('.ogg')); track = T.get('music')
if lib and track not in lib:
    used = [t.get('music') for t in sorted((json.load(open(f'{M}/daily/{f}')) for f in os.listdir(f'{M}/daily') if f.endswith('.json')), key=lambda t: (t['date'], t['slug']))]
    track = min(lib, key=lambda n: (max((i for i, u in enumerate(used) if u == n), default=-1), hashlib.md5((slug + n).encode()).hexdigest()))
print(slug, 'music:', track if lib else 'the old score'); subprocess.run([sys.executable, f'{HERE}/../boss-video/music.py', d, 'short'], check=True, env={**os.environ, 'MUSIC': track if lib else '', 'MUSIC_TAIL': '1' if lib else ''}); tail = f'{d}/short-tail.wav' if lib else ''
raw = f'{d}/{slug}-short.mp4'; run('ffmpeg', '-v', 'error', '-y', '-i', f'{d}/short-00.mp4', '-i', f'{d}/short.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', raw)
for ask, name in (('subscribe', 'short'), ('follow', 'ig-short')):
    if not os.path.exists(f'{askd}/ask-{ask}-site.mp4'): run('node', f'{HERE}/../site-shorts/ask.mjs', ask, 'site', askd)
    subprocess.run([sys.executable, f'{HERE}/../site-shorts/ask.py', ask, 'site', askd, f'{d}/{ask}', raw], check=True, stdout=subprocess.DEVNULL, env={**os.environ, 'TAIL': tail}); os.replace(f'{d}/{ask}/{slug}-short.mp4', f'{rel}/{slug}-{name}.mp4')
stamp = lambda t: f'{int(t//3600):02}:{int(t%3600//60):02}:{int(t%60):02},{int(round(t%1*1000))%1000:03}'; L = info['lines'] + [dict(a=info['total'] + .1, b=info['total'] + 3.1, s='Like and subscribe, for more WoW Forever tips.')]
open(f'{rel}/{slug}-captions.srt', 'w').write('\n'.join(f"{i+1}\n{stamp(x['a'])} --> {stamp(min(x['b'] + .25, L[i+1]['a']) if i + 1 < len(L) else x['b'])}\n{x['s']}\n" for i, x in enumerate(L)))
foot = 'Infinity Sims is a fan project and is not affiliated with or endorsed by Blizzard Entertainment. World of Warcraft and Warcraft are trademarks of Blizzard Entertainment, Inc. Narration uses an AI voice.'
text = f"{y['text']}\n\nFree, no account needed: https://infinitysims.org{y.get('path', '/')}\n\n{y['question']}\n\n{foot}\n\n#WoWForever #WorldofWarcraft #Shorts"; assert len(y['title']) <= 100, 'title over 100 characters'
json.dump(dict(shortTitle=y['title'], shortDescription=text, tags=(y.get('tags', []) + ['wow forever', 'world of warcraft', 'wow classic plus', 'infinity sims'])[:15], playlist='WoW Forever News, Gold and DPS', playlistText='What WoW Forever players are talking about, checked with real sims and live auction house prices. Free tools at https://infinitysims.org', comment=y.get('comment', '')), open(f'{rel}/{slug}-youtube.json', 'w'), indent=1, ensure_ascii=False)
open(f'{rel}/{slug}-instagram.txt', 'w').write(f"{y.get('hook', y['title'].split(' | ')[0])}\n\n{y['text']} Free at infinitysims.org\n\n{y['question']}\n\nLike and follow @infinitysimsforever for more WoW Forever tips.\n\nFan project, not affiliated with Blizzard Entertainment. AI voice.\n\n{' '.join(['#WoWForever', '#WorldofWarcraft', '#WoW'] + y['hashtags'][:2])}\n")
run('ffmpeg', '-v', 'error', '-y', '-i', f'{rel}/{slug}-short.mp4', '-vf', 'fps=1,scale=180:-1,tile=10x5', '-frames:v', '1', '-q:v', '5', f'{rel}/{slug}-short-sheet.jpg'); os.remove(raw); print(slug, 'finished')
