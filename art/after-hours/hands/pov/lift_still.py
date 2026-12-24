"""Adds the fourth still, lifting the old record, to <work folder>/beats.json: the tested rim grip, 5 cm up and tilted. Run after fit_beats.py, from the worktree root."""
import json,sys,numpy as np; sys.path[:0]=['art/after-hours/hands/pov']
from body import *
D=sys.argv[1]; b=json.load(open(D+'/beats.json')); pv=json.load(open(D+'/pov.json')); R=rot((1,0,0),math.radians(9))@rot((0,0,1),math.radians(-3.5)); p=np.array((-.652,.8463+.052,-1.693))
hands={}
for s in ('left','right'):
    m=np.diag((-1,1,1)) if s=='left' else np.eye(3); g=pv['hands'][s]; x,y,z,w=g['grip']['rotation']; G=np.array(((1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)),(2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)),(2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y))))
    Rm=m@R@m; pm=m@p; hands[s]={'p':(Rm@np.array(g['grip']['position'])+pm).round(6).tolist(),'q':quat(Rm@G),'fingers':g['poses']['hold']}
b['lift-old-record']={'eye':(-.645,1.6,-1.25),'look':(-.645,.885,-1.63),'fov':34,'body':(-.645,1.3,-1.2),'nodes':{'record_test-loop-a':{'p':p.tolist(),'q':quat(R)}},'hands':hands}
json.dump({k:b[k] for k in ('pick-sleeve','slide-record','lift-old-record','move-tonearm')},open(D+'/beats.json','w'),indent=1)
