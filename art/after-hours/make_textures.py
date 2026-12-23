"""Derive the textures that are not used straight from source. Reads and writes AH_ASSETS.
   Needs pillow + numpy: $AH_ASSETS/venv/bin/python make_textures.py [output folder, default $AH_ASSETS/gen]
   rug.jpg      crop of the Met 446636 photograph to the textile edge
   rug_nor.png  woven pile normal; vinyl_*.png groove maps; vu.png meter face; cloth_nor.png grille"""
import os, sys, numpy as np
from paths import ASSETS
from PIL import Image, ImageDraw, ImageFilter
C=ASSETS+'/'; O=(sys.argv[1] if len(sys.argv)>1 else C+'gen')+'/'; os.makedirs(O,exist_ok=True)
rng=np.random.default_rng(7)
def nrm(h,s):
    gx=np.roll(h,-1,1)-np.roll(h,1,1); gy=np.roll(h,-1,0)-np.roll(h,1,0)
    n=np.dstack([-gx*s,gy*s,np.ones_like(h)]); n/=np.linalg.norm(n,axis=2,keepdims=True)
    return Image.fromarray(((n*.5+.5)*255).astype('uint8'))
im=Image.open(C+'rug_full.jpg').convert('RGB'); w,h=im.size
im.crop((int(w*.041),int(h*.012),int(w*.968),int(h*.976))).resize((1448,2048),Image.LANCZOS).save(O+'rug.jpg',quality=90)
n=512; y,x=np.mgrid[0:n,0:n]
weave=np.sin(x*2*np.pi/8)*.5*np.sign(np.sin(y*2*np.pi/16+.01))+np.sin(y*2*np.pi/8)*.5+rng.normal(0,.35,(n,n))
nrm(weave,.35).save(O+'rug_nor.png')
cl=np.sin(x*2*np.pi/8)*np.sin(y*2*np.pi/8)+rng.normal(0,.12,(n,n)); nrm(cl,.6).save(O+'cloth_nor.png')
# vinyl: planar UV over a 30 cm disc
n=2048; y,x=np.mgrid[0:n,0:n]; r=np.hypot(x-n/2+.5,y-n/2+.5)/(n/2)
prof=rng.normal(0,1,4096); prof=np.convolve(prof,np.ones(3)/3,'same')
band=np.interp(r,np.linspace(0,1.5,4096),prof)
gaps=np.zeros_like(r)
for g in (.47,.585,.70,.83): gaps+=np.exp(-((r-g)/.0028)**2)
groove=((r>.40)&(r<.965)).astype(float)
rough=np.where(groove>0,.34+.035*band,.16)-gaps*.16*groove
Image.fromarray((np.dstack([np.full_like(r,255),np.clip(rough,.1,.6)*255,np.zeros_like(r)])).astype('uint8')).resize((1024,1024),Image.LANCZOS).save(O+'vinyl_rough.png')
base=(9+2.2*band*groove+5*gaps*groove).clip(4,20)
Image.fromarray(np.dstack([base,base*.97,base*.95]).astype('uint8')).resize((1024,1024),Image.LANCZOS).save(O+'vinyl_col.png')
# VU meter face
W,Hh=1024,560; im=Image.new('RGB',(W,Hh),(246,205,132)); d=ImageDraw.Draw(im); cx,cy=W/2,Hh*1.02
px=np.asarray(im).astype(float); yy,xx=np.mgrid[0:Hh,0:W]
px*=(1-.42*np.clip(np.hypot((xx-cx)/W,(yy-Hh*.9)/Hh)-.25,0,1))[...,None]; im=Image.fromarray(px.astype('uint8')); d=ImageDraw.Draw(im)
R=Hh*.74; pt=lambda a,r:(cx+r*np.sin(a),cy-r*np.cos(a))
d.arc((cx-R,cy-R,cx+R,cy+R),270-48,270+16,fill=(35,22,12),width=7); d.arc((cx-R,cy-R,cx+R,cy+R),270+16,270+48,fill=(160,30,18),width=16)
for i,a in enumerate(np.radians(np.linspace(-48,48,13))):
    d.line([pt(a,R),pt(a,R+(38 if i%2==0 else 22))],fill=(35,22,12) if a<np.radians(17) else (160,30,18),width=6)
im.filter(ImageFilter.GaussianBlur(.8)).save(O+'vu.png')
print('ok',os.listdir(O))
