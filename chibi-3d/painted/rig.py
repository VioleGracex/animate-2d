"""Celesia on the female base skeleton: same bones and names as base/chibi_female.glb, joints moved to her own arms and legs.
weigh(name, points, triangles) -> 4 bones and weights per point, used by glb.py. Units as in sdf.py."""
import numpy as np,base,wear as W
from scipy.spatial import cKDTree
from sdf import *
class Her(base.Body):
    def __init__(s):
        super().__init__('female');s.arm=np.vstack([W.ARM[:2],W.ARM[2:]]).astype(float);s.q={**s.q,'legx':88};s.leg=s.leg.copy();s.leg[3,:3]=[90,up(1425),4]
    def hand(s,p):         # her own hand (wear.hand_field) and where its fingers bend
        P=W.ARM[-1,:3];d=unit(np.array([.40,-.9,.02]));t=unit(np.array([-.62,-.27,.74]));t=unit(t-d*(t@d));J=[]
        for z,l,b in((21,43,.03),(7.5,50,.05),(-6.5,47,.07),(-19,37,.10)): k=P+d*68+t*z;m=k+d*l*.55+t*z*.16;J.append((k,m,m+unit(d+t*z*.012-np.cross(t,d)*b*3)*l*.5))
        k=P+d*30+t*19;m=k+d*20+t*17;s.fingers=J+[(k,m,m+d*20+t*5)];return W.hand_field(p)
B=Her();J=B.joints();NAMES=[j[0] for j in J];IX=NAMES.index
step=lambda v:(lambda t:t*t*(3-2*t))(np.clip(v,0,1))
def pack(d,n):
    M=np.zeros((n,len(J)))
    for k,v in d.items(): M[:,IX(k)]+=v
    return four(M)
def four(M): o=np.argsort(-M,1)[:,:4];v=np.take_along_axis(M,o,1);return o,v/v.sum(1,keepdims=True)
def full(ov): M=np.zeros((len(ov[0]),len(J)));np.put_along_axis(M,ov[0],ov[1],1);return M
def near(p,name,k=6):
    q,ov=DONE[name];d,i=cKDTree(q).query(p,k);w=1/(d+2)**2;return four((full(ov)[i]*w[...,None]).sum(1)/w.sum(1)[:,None])
DONE={}
def weigh(name,p,t):
    n=len(p);y=1710-p[:,1];x,z=p[:,0],p[:,2]
    if name.startswith(('Face','Hair')): r=pack({'head':1.},n)
    elif name=='Neck': h=step((705-y)/50);r=pack({'head':h,'neck':(1-h)},n)
    elif name in('Collar','Bow'): r=near(p,'Jacket' if name=='Collar' else 'Shirt')
    elif name.startswith('Cuff'): r=pack({('left' if name[-1]=='l' else 'right')+'LowerArm':1.},n)
    elif name.startswith('Hand'): r=base.weights(p,t,J,B,np.ones(n,bool))
    elif name=='Shirt': r=base.weights(p,t,J,B,np.zeros(n,bool))
    elif name=='Jacket': r=base.weights(p,t,J,B,(W.j_sleeve(p)<W.j_torso(p))&(np.abs(x)>B.arm[0,0]-14))
    elif name=='Skirt':        # hangs on the hips, follows each thigh more towards the hem, and more in front than behind
        w=step((y-1050)/170)*(.36+.10*step((z+60)/160));l=step((x+110)/220);r=pack({'hips':1-w,'leftUpperLeg':w*l,'rightUpperLeg':w*(1-l)},n)
    elif name.startswith('Leg'):
        s=name[4:];k,a=1710-J[IX(s+'LowerLeg')][2][1],1710-J[IX(s+'Foot')][2][1];lo=step((y-k+38)/76);ft=step((y-a+16)/34);to=step((z-J[IX(s+'Toes')][2][2]+12)/26)*ft;r=pack({s+'UpperLeg':1-lo,s+'LowerLeg':lo-ft,s+'Foot':ft-to,s+'Toes':to},n)
    else: raise KeyError(name)
    DONE[name]=(p,r);return r
