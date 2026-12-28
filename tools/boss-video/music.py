"""Score, sound effects and mix for one film, timed to its scenes.  python3 music.py <dir> long|short
Reads <dir>/<cut>.json (render.mjs writes it), writes <dir>/<cut>.wav. MUSIC=<name> or "music" in the json plays a track from media-src/video/music. Needs fluidsynth + FluidR3_GM.sf2 (MIT), ffmpeg."""
import json, os, sys, subprocess, numpy as np, mido
from scipy.signal import butter, sosfilt, fftconvolve
from scipy.io import wavfile
OUT, cut = sys.argv[1], sys.argv[2]; ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'); os.chdir(OUT)
SR = 48000; info = json.load(open(f'{cut}.json')); TOT = info['total']; SF = next(p for p in ('/usr/share/sounds/sf2/FluidR3_GM.sf2', '/usr/share/sounds/sf2/default-GM.sf2') if os.path.exists(p))
rng = np.random.default_rng(5)
# ---------- score: D minor, 92 bpm; each scene names a mood ----------
B=60/92; ev=[]  # (time,dur,chan,note,vel)
def n(t,d,c,p,v): ev.append((t,d,c,p,int(max(1,min(127,v)))))
prog={0:48,1:44,2:52,3:43,4:61,5:47,6:89,8:42}  # strings, tremolo, choir, contrabass, brass, timpani, pad, cello
CH=[[38,45,53,57],[34,46,53,58],[41,48,53,57],[36,48,52,55]] # Dm Bb F C
def bars(t0,t1): 
    t=t0;i=0
    while t<t1-.05: yield i,t; t+=B*4; i+=1
def pad(t0,t1,v,ch=(0,3)):
    for i,t in bars(t0,t1):
        c=CH[i%4]; d=min(B*4,t1-t)
        for p in c[1:]: n(t,d*1.02,ch[0],p,v)
        n(t,d*1.02,ch[1],c[0],v+6)
def ost(t0,t1,v,pat=(0,0,1,0,2,0,1,0),oct=12):
    for i,t in bars(t0,t1):
        c=CH[i%4]
        for k in range(8):
            q=t+k*B/2
            if q<t1-.05: n(q,B*.36,8,c[1+pat[k]%3]+oct-12,v+(10 if k%4==0 else 0))
def taiko(t0,t1,v,hits=(0,1.5,2,3,3.5)):
    for i,t in bars(t0,t1):
        for h in hits:
            q=t+h*B
            if q<t1-.05: n(q,.5,9,(41 if h in(0,2) else 43),v+(14 if h==0 else 0))
def choir(t0,t1,v):
    for i,t in bars(t0,t1):
        c=CH[i%4]; d=min(B*4,t1-t); [n(t,d,2,p+12,v) for p in c[2:]]
def brass(t,v,ch=0,d=1.6): [n(t,d,4,p,v) for p in CH[ch][:3]]

def tense(a,b):
    [n(a,b-a,1,x,56) for x in (50,57,58,62)]; n(a,b-a,3,38,80); n(a,b-a,6,38,74); choir(a+1,b,44); t=a+.6
    while t<b-.5: n(t,.4,5,38,62); n(t+.28,.4,5,38,44); t+=B*2 if t<a+(b-a)*.5 else B
for z,s in enumerate(info['segs']):
    a,b,m=s['t0'],s['t0']+s['dur'],s['mood']
    if m=='hook': n(a,b-a+.1,6,38,86);n(a,b-a+.1,3,38,82);[n(a,b-a,1,x,64) for x in(50,57,62)]
    elif m=='calm': pad(a,b,50);ost(a,b,52,(0,0,1,0,0,0,2,0))
    elif m=='tense': tense(a,b)
    elif m=='burn': pad(a,b,62);ost(a,b,76);taiko(a,b,76,(0,1,1.5,2,3,3.5));choir(a+B*4,b,56);brass(a,90,0,2.2)
    elif m=='end': pad(a,min(b,a+B*16),60);ost(a,min(b,a+9.5)-.6,56);choir(a,min(b,a+10),46);taiko(a,min(b,a+9)-.4,58,(0,2));brass(a,78)
    else: pad(a,b,54);ost(a,b,60);taiko(a+(B*4 if z%2 else 0),b,60,(0,1.5,2,3));z%3==1 and brass(a,74)
mid=mido.MidiFile(ticks_per_beat=960);tr=mido.MidiTrack();mid.tracks.append(tr);tr.append(mido.MetaMessage('set_tempo',tempo=1000000))
for c,pg in prog.items(): tr.append(mido.Message('program_change',channel=c,program=pg))
tr.append(mido.Message('program_change',channel=9,program=48))
al=[]
for t,d,c,p,v in ev: al+= [(t,1,c,p,v),(t+d,0,c,p,0)]
al.sort(key=lambda x:(x[0],x[1]));last=0
for t,on,c,p,v in al:
    tk=int(round(t*960));tr.append(mido.Message('note_on' if on else 'note_off',channel=c,note=p,velocity=v,time=max(0,tk-last)));last=max(last,tk)
mid.save(f'{cut}.mid')
bed=os.environ.get('MUSIC') or info.get('music')  # a finished track from media-src/video/music (tools/music) takes the place of the score above
if bed:
    r=subprocess.run(['ffmpeg','-v','error','-i',f'{ROOT}/media-src/video/music/{bed}.ogg','-f','f32le','-ac','2','-ar',str(SR),'-'],capture_output=True,check=True).stdout;mu=np.frombuffer(r,np.float32).reshape(-1,2).copy()
    x=2*SR;k=np.sqrt(np.linspace(0,1,x,dtype=np.float32))[:,None];one=mu
    while len(mu)<(TOT+8)*SR: mu=np.concatenate([mu[:-x],mu[-x:]*k[::-1]+one[:x]*k,one[x:]])  # longer film: go round again with a 2 second crossfade
else:
    subprocess.run(['fluidsynth','-ni','-g','0.7','-r',str(SR),'-R','1','-C','0','-o','synth.reverb.room-size=0.8','-o','synth.reverb.level=0.75','-F',f'{cut}-m.wav',SF,f'{cut}.mid'],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    _,mu=wavfile.read(f'{cut}-m.wav');mu=mu.astype(np.float32)/32768
tail=mu[int(TOT*SR):int((TOT+8)*SR)] if bed else None;N=int(TOT*SR);mu=np.pad(mu,((0,max(0,N-len(mu))),(0,0)))[:N]
# ---------- sound effects, all synthesised ----------
fx=np.zeros((N+SR*4,2),np.float32)
def T(d): return np.arange(int(d*SR))/SR
def bp(x,lo,hi): return sosfilt(butter(2,[lo,hi],'band',fs=SR,output='sos'),x)
def lpf(x,f): return sosfilt(butter(2,f,'low',fs=SR,output='sos'),x)
def put(t,x,g=1,pan=0): 
    i=int(max(0,t)*SR); x=x[:len(fx)-i]*g; fx[i:i+len(x),0]+=x*np.sqrt((1-pan)/2)*1.41; fx[i:i+len(x),1]+=x*np.sqrt((1+pan)/2)*1.41
def boom(d=1.8,f=48): t=T(d);return np.sin(2*np.pi*(f*t+22*(1-np.exp(-t*14))/14*3))*np.exp(-t*3.2)+lpf(rng.standard_normal(len(t)),500)*np.exp(-t*9)*.5
def whoosh(d=.7,lo=300,hi=3800,up=True): 
    t=T(d);e=np.sin(np.pi*(t/d)**(1.6 if up else .7))**2;x=rng.standard_normal(len(t));a=bp(x,lo,hi*.5);b=bp(x,hi*.4,hi);k=t/d if up else 1-t/d;return (a*(1-k)+b*k)*e
def riser(d): t=T(d);return (bp(rng.standard_normal(len(t)),500,6000)*(t/d)**3*.7+np.sin(2*np.pi*(90*t+110*t*t/d))*(t/d)**2*.25)
def clang(): t=T(.8);return sum(np.sin(2*np.pi*f*t)*np.exp(-t*k) for f,k in((1870,9),(2810,12),(4230,16),(6100,24)))*.25+bp(rng.standard_normal(len(t)),2500,9000)*np.exp(-t*40)*.8
def ping(f=880,d=.5): t=T(d);return (np.sin(2*np.pi*f*t)+.4*np.sin(4*np.pi*f*t))*np.exp(-t*9)*np.minimum(1,t*300)
def ghost(d=1.1): t=T(d);x=sum(np.sin(2*np.pi*(f*t+3*np.sin(2*np.pi*5*t)/5)) for f in(196,233,277,370));return (x*.22+bp(rng.standard_normal(len(t)),600,2600)*.5)*np.sin(np.pi*(t/d)**.4)
def zap(d): t=T(d);return (np.sign(np.sin(2*np.pi*73*t))*.25+np.sin(2*np.pi*146*t+3*np.sin(2*np.pi*37*t))*.5+bp(rng.standard_normal(len(t)),2000,7000)*.18)*(1+.25*np.sin(2*np.pi*13*t))*np.minimum(1,t*6)*np.minimum(1,(d-t)*8)
def slash(): return whoosh(.28,900,7000,False)*1.3
# a few sillier ones, for the story Shorts (D268)
def sweep(f0,f1,d,shape=1): t=T(d);k=(t/d)**shape;return np.sin(2*np.pi*np.cumsum(f0+(f1-f0)*k)/SR)
def bonk(f=480): t=T(.28);return (np.sin(2*np.pi*(f*t-f*.9*t*t))+.5*np.sin(2*np.pi*f*2.76*t)*np.exp(-t*30))*np.exp(-t*16)
def scream(d): t=T(d);v=1+.05*np.sin(2*np.pi*9*t);p=2*np.pi*np.cumsum((760-330*t/d)*v)/SR;x=sum(np.sin(p*h)/h for h in range(1,9));return bp(x,600,3000)*np.minimum(1,t*30)*np.minimum(1,(d-t)*14)*.8
def flame(d): t=T(d);return (lpf(rng.standard_normal(len(t)),900)*1.6+bp(rng.standard_normal(len(t)),900,5000)*.35)*(1+.35*np.sin(2*np.pi*11*t)*np.sin(2*np.pi*3.7*t))*np.minimum(1,t*9)*np.minimum(1,(d-t)*4)
def bell(): t=T(3);return sum(np.sin(2*np.pi*f*t)*np.exp(-t*k)*g for f,k,g in((587,1.4,.5),(1174,2,.3),(880,1.7,.35),(1761,2.6,.18)))
for i,t in enumerate(info['shots']):
    if i and all(abs(t-s['t0'])>.05 for s in info['segs']): put(t-.3,whoosh(.55),.15,(-1)**i*.3)
for s in info['segs'][1:]: put(s['t0']-.42,whoosh(.8,200,5000),.32);put(s['t0'],boom(1.2,55),.3)
put(0,boom(2.2,42),.75);put(1.75 if cut=='long' else 1.25,boom(1.8,46),.65);h=info['segs'][1]['t0'];put(h-1.3,riser(1.3),.32)
busy={}
def some(k,t,gap): # a volley is a few sounds, not thirty at once
    if t-busy.get(k,-9)<gap: return False
    busy[k]=t; return True
for q in sorted(info['sounds'],key=lambda q:q['t']):
    k,t,g=q['k'],q['t'],q.get('g',.3)
    if k=='boom' and some(k,t,.12): put(t,boom(1.7,42),g*.8)
    elif k=='thump': put(t,boom(.6,70),g)
    elif k=='low': put(t,ping(330,.8),g)
    elif k=='ping': put(t,ping(q.get('f',700),.5),g)
    elif k=='warn' and some(k,t,.5): put(t,riser(.6),g*.7)
    elif k in('ghost','fx:puff') and some('ghost',t,.5): put(t,ghost(.9),.24 if k!='ghost' else g)
    elif k=='fx:shock' and some(k,t,.3): put(t,boom(.8,72),.26)
    elif k=='fx:slash' and some(k,t,.17): put(t,slash(),.2,rng.uniform(-.6,.6))
    elif k=='fx:knives': put(t,slash(),.5);put(t+.06,clang(),.18)
    elif k=='fx:arc' and some(k,t,.4): put(t,whoosh(.9,600,5000),.24)
    elif k=='fx:column' and some(k,t,.4): put(t,bell(),.12)
    elif k=='fx:beam': put(t,zap(max(.6,q['t1']-t)),.13)
    elif k=='fx:bubble' and some(k,t,.4): put(t,ping(440,.9),.2)
    elif k=='fx:stars' and some(k,t,.6): put(t,ping(740,.9),.2)
    elif k=='tap': put(t,bp(rng.standard_normal(int(.03*SR)),1500,6000)*np.exp(-T(.03)*160),g*1.6);put(t,ping(1320,.12),g*.35)  # a finger on glass (site-shorts)
    elif k=='clang': put(t,clang(),g)
    elif k=='whip': put(t,whoosh(.2,900,9000),g*.8);put(t+.08,bp(rng.standard_normal(int(.09*SR)),700,7000)*np.exp(-T(.09)*45),g*2.2)
    elif k=='stop': put(t,sweep(900,55,.75,.45)*np.exp(-T(.75)*2.2),g*.6);put(t,whoosh(.7,200,3000,False),g*.5)
    elif k=='scream': put(t,scream(q.get('d',1)),g)
    elif k=='bonk': put(t,bonk(q.get('f',480)),g,rng.uniform(-.4,.4))
    elif k=='chirp': put(t,sweep(q.get('f',1000),q.get('f',1000)*1.7,.11,.6)*np.sin(np.pi*T(.11)/.11),g,rng.uniform(-.7,.7))
    elif k=='poof': put(t,whoosh(.4,500,4500,False),g*.7)
    elif k=='flame': put(t,flame(q.get('d',1)),g*.7)
    elif k=='chime': [put(t+i*.06,ping(784*q.get('f',1)*r,.9),g*.5) for i,r in enumerate((1,1.25,1.5,2))]
    elif k=='pop': put(t,sweep(300,1100,.09)*np.sin(np.pi*T(.09)/.09),g)
    elif k=='bell': put(t,bell(),g)
    elif k=='roar': put(t,lpf(ghost(1.6),900)*2.2,g)
put(info['segs'][-1]['t0']+.1,bell(),.2)
# room for the effects
t=T(1.6);ir=np.stack([rng.standard_normal(len(t))*np.exp(-t*4.2) for _ in(0,1)],1);ir/=np.sqrt((ir**2).sum(0));wet=np.stack([fftconvolve(fx[:,c],lpf(ir[:,c],4200))[:len(fx)] for c in(0,1)],1);fx=(fx+wet*.28)[:N].astype(np.float32)
# ---------- voice + duck + master ----------
def load(f):
    r=subprocess.run(['ffmpeg','-v','error','-i',f,'-f','f32le','-ac','1','-ar',str(SR),'-'],capture_output=True,check=True).stdout;return np.frombuffer(r,np.float32).copy()
import pyloudnorm as pyln
meter=pyln.Meter(SR);vo=np.zeros(N+SR,np.float32)
for c in info['audio']:
    x=load(os.path.normpath(f"{ROOT}/web/public/voice/{c['file']}") if 'file' in c else f'{ROOT}/media-src/video/voice/11-outro.mp3');x=sosfilt(butter(2,75,'high',fs=SR,output='sos'),x);x*=10**((-17-meter.integrated_loudness(x))/20);x=np.tanh(x*1.05)/1.05
    i=int(c['t']*SR);x=x[:len(vo)-i];vo[i:i+len(x)]+=x
vo=vo[:N];env=np.sqrt(np.maximum(0,lpf(vo**2,6)));env=np.clip(env/.05,0,1);win=int(.25*SR);env=np.maximum(env,np.roll(env,-win//3));env=np.clip(lpf(env,2.5),0,1)
lift=10**((-19-meter.integrated_loudness(mu))/20);mu*=lift
mix=mu*(1-.6*env)[:,None]+fx*.62*(1-.3*env)[:,None]+vo[:,None]*1.0
f=int(.03*SR);mix[:f]*=np.linspace(0,1,f)[:,None];g=int((2.2 if cut=='long' else .6)*SR)
if not os.environ.get('MUSIC_TAIL'): mix[-g:]*=(np.linspace(1,0,g)**1.5)[:,None]
wavfile.write(f'{cut}-x.wav',SR,mix.astype(np.float32))
l=meter.integrated_loudness(mix);print(cut,'lufs',round(l,2),'peak',abs(mix).max(),'len',len(mix)/SR)
subprocess.run(['ffmpeg','-v','error','-y','-i',f'{cut}-x.wav','-af',f'volume={-14-l+.3}dB,alimiter=limit=0.84:level=0:attack=3:release=60','-ar','48000','-c:a','pcm_s16le',f'{cut}.wav'],check=True)
if bed: wavfile.write(f'{cut}-tail.wav',SR,(tail*lift*10**((-14-l+.3)/20)).astype(np.float32))  # the track goes on under the spoken ending (site-shorts/ask.py)
for nm,x in(('music under voice',mu*(1-.6*env)[:,None]),('voice',np.stack([vo,vo],1)),('fx',fx*.62)): 
    z=env>.6;print(nm,round(20*np.log10(np.sqrt((x[z]**2).mean())+1e-9),1),'dB while he talks')

