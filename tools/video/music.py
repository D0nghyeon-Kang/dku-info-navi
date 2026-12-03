# 배경음: 잔잔한 패드 + 아르페지오 + 첫 장면 카드 '톡' 소리. 결과 music.wav (48kHz 스테레오)
import numpy as np, wave, random, math, sys
SR=48000; DUR=float(sys.argv[1]); N=int(SR*DUR); t=np.arange(N)/SR
out=np.zeros((N,2))
def note(f): return 440*2**((f-69)/12)
BEAT=60/100; BAR=BEAT*4
chords=[[53,57,60,64],[55,59,62,67],[52,55,59,62],[57,60,64,67]]  # Fmaj7 G Em7 Am
roots=[41,43,40,45]
def env(n,a,r):
    e=np.ones(n); A=int(a*SR); R=int(r*SR); e[:A]=np.linspace(0,1,A); e[-R:]*=np.linspace(1,0,R); return e
i=0; start=0.0
while start<DUR:
    ch=chords[i%4]; s=int(start*SR); e=min(N,int((start+BAR+0.6)*SR)); n=e-s
    tt=np.arange(n)/SR; en=env(n,0.5,0.9)
    for k,m in enumerate(ch):
        f=note(m)
        for det,pan in ((-0.12,0.3),(0.12,0.7)):
            w=np.sin(2*np.pi*(f+det)*tt)+0.25*np.sin(4*np.pi*(f+det)*tt)
            out[s:e,0]+=w*en*0.020*(1-pan); out[s:e,1]+=w*en*0.020*pan
    f=note(roots[i%4]); w=np.sin(2*np.pi*f*tt)*en*0.05; out[s:e]+=w[:,None]
    # 아르페지오 (8분음표), 로고 장면부터
    if start>=11.5:
        for j in range(8):
            ts=start+j*BEAT/2
            if ts>=DUR: break
            m=ch[[0,1,2,3,2,1,2,3][j]]+12; s2=int(ts*SR); n2=min(int(0.5*SR),N-s2); t2=np.arange(n2)/SR
            w=(np.sin(2*np.pi*note(m)*t2)+0.3*np.sin(4*np.pi*note(m)*t2))*np.exp(-t2*7)*0.045
            pan=0.35 if j%2 else 0.65
            out[s2:s2+n2,0]+=w*(1-pan); out[s2:s2+n2,1]+=w*pan
    start+=BAR; i+=1
# 카드 '톡' (장면 1)
rnd=random.Random(7); Ncard=112
for k in range(Ncard):
    ts=0.25+5.0*(k/Ncard)**0.5
    if ts>5.4: break
    vol=0.10*(1-0.75*k/Ncard); s=int(ts*SR); n=int(0.08*SR); t2=np.arange(n)/SR
    f=rnd.uniform(1400,2200); w=np.sin(2*np.pi*f*t2*(1-2*t2))*np.exp(-t2*60)*vol
    pan=rnd.uniform(0.2,0.8); out[s:s+n,0]+=w*(1-pan); out[s:s+n,1]+=w*pan
# 112 강조 '띵' (5.8s)
s=int(5.8*SR); n=int(1.5*SR); t2=np.arange(n)/SR
for m in (72,76,79): out[s:s+n]+= (np.sin(2*np.pi*note(m)*t2)*np.exp(-t2*3)*0.05)[:,None]
fade=np.ones(N); fade[:int(0.4*SR)]=np.linspace(0,1,int(0.4*SR)); fade[-int(2.5*SR):]=np.linspace(1,0,int(2.5*SR))
out*=fade[:,None]; out/=max(1e-9,np.abs(out).max()/0.7)
w=wave.open('music.wav','wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((out*32767).astype(np.int16).tobytes()); w.close(); print('music', DUR)
