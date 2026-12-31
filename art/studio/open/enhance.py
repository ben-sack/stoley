"""Stage 1 of the opening clip at higher resolution: every frame is laid over its neighbours (the camera only drifts, so they show the same
stage at other sub-pixel places) and averaged where they agree, which removes the source's compression; then a 2x upscaler works from that.
usage: up.py SRC OUT.npy shot(0|1) [only-frame]"""
import subprocess as sp, sys, time
import numpy as np, torch, torch.nn.functional as F
from spandrel import ModelLoader
W,H,FPS=1080,1350,24
SHOTS=[(42.9,74),(68.9,83)]
src,out,which=sys.argv[1],sys.argv[2],int(sys.argv[3]); only=int(sys.argv[4]) if len(sys.argv)>4 else None
start,n=SHOTS[which]
raw=sp.run(['ffmpeg','-v','error','-ss',str(start),'-i',src,'-an','-r',str(FPS),'-frames:v',str(n),'-vf','scale=in_color_matrix=bt709:in_range=tv:flags=accurate_rnd+full_chroma_int+bicubic','-f','rawvideo','-pix_fmt','rgb48le','-'],stdout=sp.PIPE,check=True).stdout
X=np.frombuffer(raw,'<u2').reshape(-1,H,W,3); n=len(X); D='mps'
f=lambda i:torch.from_numpy(X[i].astype(np.float32)/65535).permute(2,0,1)[None].to(D)
gray=lambda t:(t*torch.tensor([.3,.59,.11],device=D).view(1,3,1,1)).sum(1,keepdim=True)
yy,xx=torch.meshgrid(torch.linspace(-1,1,H,device=D),torch.linspace(-1,1,W,device=D),indexing='ij'); G=torch.stack([xx,yy,torch.ones_like(xx)],-1)
def warp(t,p): # small affine, six numbers
    A=torch.eye(2,3,device=D)+p.view(2,3); return F.grid_sample(t,(G@A.T)[None],mode='bicubic',padding_mode='border',align_corners=True)
blur=lambda t,k:F.avg_pool2d(t,k,1,k//2,count_include_pad=False)
def hp(t): g=gray(t).clamp_min(1e-4).sqrt(); return blur(g,3)-blur(g,31)
def align(ref,mov,p):
    # Gauss-Newton on the high-passed picture, lights and beams weigh little
    r=hp(ref)
    for it in range(8):
        m=warp(hp(mov),p); gx=torch.zeros_like(m);gy=torch.zeros_like(m)
        gx[...,1:-1]=(m[...,2:]-m[...,:-2])/2*(W/2); gy[...,1:-1,:]=(m[...,2:,:]-m[...,:-2,:])/2*(H/2)
        e=(r-m)[0,0]; w=1/(1+(e/.02)**2); B=torch.stack([gx[0,0]*xx,gx[0,0]*yy,gx[0,0],gy[0,0]*xx,gy[0,0]*yy,gy[0,0]],-1).view(-1,6); wv=w.view(-1,1)
        A=(B*wv).T@B; b=(B*wv).T@e.view(-1,1); d=torch.linalg.solve(A.cpu().double()+1e-6*torch.eye(6),b.cpu().double()).float().to(D).view(-1); p=p+d
        if d.abs().max()<2e-5: break
    return p
net=ModelLoader(device='cpu').load_from_file('w/x2.pth').model.to(D).eval()
rng=range(n) if only is None else [only]
R=6; res=None; t0=time.time(); step={}
def pair(i,j):
    if (i,j) not in step: step[(i,j)]=align(f(i),f(j),torch.zeros(6,device=D)) if abs(i-j)==1 else None
    return step[(i,j)]
for k,i in enumerate(rng):
    ref=f(i); lum=blur(ref,5); acc=ref.clone(); ws=torch.ones_like(ref[:,:1])
    for s in (1,-1):
        p=torch.zeros(6,device=D)
        for q in range(1,R+1):
            j=i+s*q
            if not 0<=j<n: break
            p=align(ref,f(j),p); m=warp(f(j),p)
            # the lights change: take the neighbour's detail at this frame's brightness, only where the two agree
            low=blur(m,9); m2=m*(blur(ref,9)+.004)/(low+.004); d=(blur((m2-ref).abs(),5)).mean(1,keepdim=True); w=torch.exp(-(d/.012)**2); acc+=m2*w; ws+=w
    st=(acc/ws).clamp(0,1)
    with torch.no_grad():
        y=st[:,:,:1000] # nothing below matters for the wide one, but the tall one wants all
        y=st; pad=F.pad(y,(8,8,9,9),mode='reflect'); o=[]
        T=340; 
        O=torch.zeros(1,3,pad.shape[2]*2,pad.shape[3]*2,device=D)
        for a in range(0,pad.shape[2],T):
            a0=max(0,a-12);a1=min(pad.shape[2],a+T+12); a0-=a0%2; a1-=(a1-a0)%2
            z=net(pad[:,:,a0:a1]); b1=min(pad.shape[2],a+T); O[:,:,a*2:b1*2]=z[:,:,(a-a0)*2:(b1-a0)*2]
        gan=O[:,:,18:18+2*H,16:16+2*W].clamp(0,1)
        plain=F.interpolate(st,scale_factor=2,mode='bicubic',align_corners=False).clamp(0,1)
        # the upscaler gives edges; tone and colour stay the source's
        gan=gan+F.interpolate(st-F.interpolate(gan,scale_factor=.5,mode='area'),scale_factor=2,mode='bicubic',align_corners=False)
        y=(.75*gan+.25*plain).clamp(0,1)
    a=(y[0].permute(1,2,0).cpu().numpy()*65535+.5).astype('<u2')
    if only is not None:
        from PIL import Image
        for nm,t in (('src',F.interpolate(ref,scale_factor=2,mode='bicubic')),('stack',plain),('gan',gan),('mix',y)): Image.fromarray((t[0].clamp(0,1).permute(1,2,0).cpu().numpy()*255+.5).astype(np.uint8)).save(f'{out}-{nm}.png')
        print('one frame',time.time()-t0,'s'); break
    if res is None: res=np.lib.format.open_memmap(out,'w+','<u2',(n,H*2,W*2,3))
    res[i]=a
    if k%10==0: print(i,round(time.time()-t0),flush=True)
