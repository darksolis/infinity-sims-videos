"""Puts the spoken "like and follow" (or subscribe) behind finished Shorts, without drawing or squeezing the picture again.
python3 ask.py <follow|subscribe> <boss|site> <ask-dir> <out-dir> <short.mp4>...
<ask-dir> holds what ask.mjs wrote. Writes <out-dir>/<same name>. Needs ffmpeg, fluidsynth and FluidR3_GM.sf2 (MIT)."""
import json, os, subprocess, sys
import mido, numpy as np
from scipy.io import wavfile
ask, kind, d, out = sys.argv[1:5]; shorts = sys.argv[5:]; SR = 48000; HERE = os.path.dirname(os.path.abspath(__file__)); os.makedirs(out, exist_ok=True)
run = lambda *a: subprocess.run(a, check=True, stdout=subprocess.DEVNULL); base = f'{d}/ask-{ask}-{kind}'; info = json.load(open(base + '.json')); N = round(info['frames'] / 30 * SR)
def pcm(f, *flt): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, *flt, '-ar', str(SR), '-ac', '2', '-f', 'f32le', '-'], check=True, capture_output=True).stdout, np.float32).reshape(-1, 2).copy()
fit = lambda x, n: np.pad(x[:n], ((0, max(0, n - len(x))), (0, 0)))
# the voice, as loud as in the Shorts
v = pcm(f'{HERE}/../../media-src/video/shorts/voice/cta-{ask}-{kind}.mp3', '-af', 'loudnorm=I=-14.5:TP=-1.5:LRA=7'); mix = np.zeros((N, 2), np.float32); mix += fit(np.pad(v, ((round(info['lead'] * SR), 0), (0, 0))), N)
# a soft held chord: strings, pad and a low drum on the first beat
m = mido.MidiFile(ticks_per_beat=960); t = mido.MidiTrack(); m.tracks.append(t); t.append(mido.MetaMessage('set_tempo', tempo=1000000)); T = int(info['total'] * 960)
for c, p in ((0, 48), (1, 89), (2, 47)): t.append(mido.Message('program_change', channel=c, program=p))
notes = [(0, x, 58) for x in (50, 57, 62, 66)] + [(1, x, 60) for x in (38, 45, 54)] + [(2, 38, 84)]
for c, n, vel in notes: t.append(mido.Message('note_on', channel=c, note=n, velocity=vel, time=0))
for i, (c, n, _) in enumerate(notes): t.append(mido.Message('note_off', channel=c, note=n, velocity=0, time=T if i == 0 else 0))
m.save(base + '.mid'); sf = next(p for p in ('/usr/share/sounds/sf2/FluidR3_GM.sf2', '/usr/share/sounds/sf2/default-GM.sf2') if os.path.exists(p))
subprocess.run(['fluidsynth', '-ni', '-g', '0.7', '-r', str(SR), '-F', base + '-m.wav', sf, base + '.mid'], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
mu = fit(pcm(base + '-m.wav'), N); mix += mu * (.11 / max(1e-6, np.abs(mu).max()))
# a Short with a backing track (TAIL): the track plays on instead, quieter under the voice, and fades out
if os.environ.get('TAIL'):
    mix -= mu * (.11 / max(1e-6, np.abs(mu).max())); g = np.interp(np.arange(N) / SR, [0, .25, info['total'] - .9, info['total']], [1, .5, .5, .1]).astype(np.float32); mix += fit(pcm(os.environ['TAIL']), N) * g[:, None]
# a pop on the like, a click on the button
def hit(at, f0, f1, dur, a):
    x = np.arange(round(dur * SR)) / SR; y = (a * np.sin(2 * np.pi * (f0 * x + (f1 - f0) * x * x / (2 * dur))) * np.exp(-x * 5 / dur)).astype(np.float32); i = round(at * SR); mix[i:i + len(y)] += y[:N - i, None]
hit(info['like'], 420, 980, .13, .22); hit(info['tap'], 1500, 900, .05, .2); hit(info['tap'] + .07, 1100, 1700, .09, .12)
e = round(.3 * SR); mix[-e:] *= np.linspace(1, 0, e, dtype=np.float32)[:, None]; mix = np.clip(mix, -.95, .95)
head = lambda x: subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=extradata_hash', '-show_data_hash', 'md5', '-of', 'csv=p=0', x], check=True, capture_output=True, text=True).stdout.strip()
for f in shorts:
    assert head(f) == head(base + '.mp4'), f'{f}: its video header differs from the ending, so some players would garble it. Match the encoder settings in ask.mjs.'
    n, o = os.path.basename(f), f'{out}/{os.path.basename(f)}'; fr = lambda x: int(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-count_packets', '-show_entries', 'stream=nb_read_packets', '-of', 'csv=p=0', x], check=True, capture_output=True, text=True).stdout.strip().strip(','))
    a = fr(f); wavfile.write(f'{out}/{n}.wav', SR, np.concatenate([fit(pcm(f, '-vn'), round(a / 30 * SR)), mix])); open(f'{out}/{n}.txt', 'w').write(f"file '{os.path.abspath(f)}'\nfile '{os.path.abspath(base)}.mp4'\n")
    run('ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', f'{out}/{n}.txt', '-i', f'{out}/{n}.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', '-f', 'mp4', o + '.tmp'); os.rename(o + '.tmp', o); os.remove(f'{out}/{n}.wav'); os.remove(f'{out}/{n}.txt')
    assert fr(o) == a + info['frames'], n; print(n, a, '+', info['frames'], 'frames')
