"""Original synthetic test loops. Not Stoley's music; generated from sine/noise here so rights are clear."""
import numpy as np, subprocess, os, sys
SR=44100; O=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../public/after-hours/audio/'); os.makedirs(O,exist_ok=True)
def loop(name,bpm,chords,bass,seed,swing):
    beat=60/bpm; N=int(SR*beat*32); L=np.zeros(N); R=np.zeros(N); rng=np.random.default_rng(seed)
    def add(b,sig,g=1,pan=0):
        i=(int(b*beat*SR)+np.arange(len(sig)))%N
        np.add.at(L,i,sig*g*(1-max(pan,0))); np.add.at(R,i,sig*g*(1+min(pan,0)))
    t=np.arange(int(SR*2.2))/SR; f=lambda m:440*2**((m-69)/12)
    k=np.arange(int(SR*.3))/SR; kick=np.sin(2*np.pi*(48*k+9*(1-np.exp(-k*28))/2.2))*np.exp(-k*11)
    h=np.arange(int(SR*.07))/SR
    for b in range(32):
        add(b,kick,.55); hh=np.diff(rng.normal(0,1,len(h)+1))*np.exp(-h*70); add(b+.5,hh,.05,.25)
        if b%2: add(b,np.diff(rng.normal(0,1,int(SR*.12)+1))*np.exp(-np.arange(int(SR*.12))/SR*34),.07,-.15)
    for c,(ch,ba) in enumerate(zip(chords,bass)):
        for rep in range(2):
            for off in (0,1.5+swing,2.5):
                for j,m in enumerate(ch):
                    s=sum(np.sin(2*np.pi*f(m)*n*t+j)*a for n,a in ((1,1),(2,.28),(3,.08)))*np.exp(-t*2.6)*(1-np.exp(-t*220))
                    add(c*8+rep*4+off,s,.052,(-.35,.3,-.15,.4)[j])
            for off in (0,.75,2.5,3.25):
                q=t[:int(SR*.42)]; add(c*8+rep*4+off,np.sin(2*np.pi*f(ba)*q)*np.exp(-q*5)*(1-np.exp(-q*300)),.30)
    x=np.stack([L,R],1); x=np.tanh(x*1.1); x*=.7/abs(x).max()
    p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','s16le','-ar',str(SR),'-ac','2','-i','-','-c:a','aac','-b:a','128k','-metadata','title='+name+' (synthetic test loop, not Stoley)',O+name+'.m4a'],stdin=subprocess.PIPE)
    p.communicate((x*32767).astype('<i2').tobytes())
loop('test-loop-a',118,[(57,60,64,67),(53,57,60,64),(50,53,57,60),(52,56,59,62)],[33,29,38,28],1,0)
loop('test-loop-b',104,[(62,65,69,72),(60,64,67,71),(58,62,65,69),(57,61,64,67)],[38,36,34,33],2,.08)
