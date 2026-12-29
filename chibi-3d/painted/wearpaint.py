"""Puts her painted layers onto the clothes from wear.py -> work/wearpaint.pkl: list of finished meshes for glb.py"""
import numpy as np,pickle,cv2,xatlas,os
from scipy import ndimage as N
from build import P,edges,at,O,Q
from scipy.spatial import cKDTree
from sdf import *
from look import raster
import wear as W
SIZE=int(2048*Q)
def flat(p,t,size):
    """its own flat layout, and for every texel where it is on the model"""
    m,i,uv=xatlas.parametrize(p.astype(np.float32),t.astype(np.uint32));i=i.astype(int);q=p[m];n=vnormals(p,t)[m];r=np.c_[uv*(size-1),np.zeros(len(uv))];I,B,_=raster(r,i,size,size);ok=I>=0;k=i[I[ok]]
    pos=(q[k]*B[ok][...,None]).sum(1);nn=unit((n[k]*B[ok][...,None]).sum(1));return q,i,uv,n,ok,pos,nn,m
def fill(img,ok): i=N.distance_transform_edt(~ok,return_distances=False,return_indices=True);return img[i[0],i[1]]
class Rows:
    """outline of the model per height, seen from one side"""
    def __init__(s,p,a):
        a=np.radians(a);x=p[:,0]*np.cos(a)-p[:,2]*np.sin(a);y=p[:,1];s.y=np.arange(y.min(),y.max()+5,5.);k=((y-s.y[0])/5).astype(int).clip(0,len(s.y)-1);lo=np.full(len(s.y),1e9);hi=-lo;np.minimum.at(lo,k,x);np.maximum.at(hi,k,x);g=lo<1e8
        s.lo,s.hi=[N.gaussian_filter1d(np.interp(s.y,s.y[g],v[g]),2,mode='nearest') for v in(lo,hi)]
    def __call__(s,y): return np.interp(y,s.y,s.lo),np.interp(y,s.y,s.hi)
def project_paint(pos,nn,whole,views,inset=6,rowfix=None,split=None,sharp=7.,bias={}):
    """each point takes the view that faces it; painted outline is stretched to the model's outline"""
    A=np.zeros((len(pos),3));T=np.zeros(len(pos));ang=np.degrees(np.arctan2(nn[:,0],nn[:,2]))
    for a,im in views.items():
        if im is None: continue
        d=np.abs((ang-a+180)%360-180);w=np.exp(-(d-bias.get(a,0))/sharp)+1e-12;r=np.radians(a);x=pos[:,0]*np.cos(r)-pos[:,2]*np.sin(r);y=1710-pos[:,1];y=rowfix(a,y,pos) if rowfix else y
        lo,hi=Rows(whole,a)(pos[:,1]);l,q=at(edges(im,7,3),y);l=l-O+inset;q=q-O-inset
        if split and a==0:                       # open front: each half keeps its own edge
            ol,or_=split(pos[:,1]);L=x<(ol+or_)/2;pl,pr=split(1710-y);f=np.where(L,(x-lo)/np.maximum(ol-lo,1),(x-or_)/np.maximum(hi-or_,1)).clip(0,1);sx=np.where(L,l+f*(pl-3-l),pr+3+f*(q-pr-3))
        else: sx=l+((x-lo)/np.maximum(hi-lo,1)).clip(0,1)*(q-l)
        c=bled(im);v=pick(c,sx+O,y);A+=v*w[:,None];T+=w
    return (A/T[:,None]).clip(0,255)
_c={}
def pick(c,x,y):         # OpenCV wants a picture, not one long row
    n=len(x);k=-n%2048;f=lambda a:np.pad(a,(0,k)).astype(np.float32).reshape(-1,2048);return cv2.remap(c,f(x),f(y),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).reshape(-1,3)[:n]
def bled(im):
    if id(im) not in _c: m=im[...,3]>200;m=N.binary_erosion(m,iterations=6);i=N.distance_transform_edt(~m,return_distances=False,return_indices=True);_c[id(im)]=(im[i[0],i[1],:3].astype(np.float32),im)
    return _c[id(im)][0]
def done(name,q,i,uv,n,tex,**k): return dict(name=name,p=q,t=i,uv=uv,n=n,tex=tex.clip(0,255).astype(np.uint8),**k)
def bake(name,p,t,colour,size=SIZE,**k):
    q,i,uv,n,ok,pos,nn,m=flat(p,t,size);im=np.zeros((size,size,3));im[ok]=colour(pos,nn);return done(name,q,i,uv,n,fill(im,ok),**k)
def cuffpaint(pos,s):
    """her side view shows the whole cuff cleanly, so it is wrapped round, front and back alike"""
    A,B=W.SLEEVE[-2,:3],W.SLEEVE[-1,:3];ax=unit(B-A);q=pos*[s,1,1]-B;k=np.clip((q@ax+66)/74,0,1);e=unit(np.cross(ax,[0,0,1.]));e=e if e[0]>0 else -e;th=np.arctan2(q[:,2],q@e);f=.5+.20*np.sin(th)
    im,l,r=(P(4,'arm_l_near'),36,132) if s>0 else (P(12,'arm_r_near'),-132,-36);x=(r-f*(r-l)) if s>0 else l+f*(r-l);c=pick(bled(im),x+O,1033+34*k);return c
DENIM=np.array([124,166,194.]);DARK=np.array([72,103,140.]);INKB=np.array([44,62,92.]);SKIN=np.array([253,231,203.]);BLUSH=np.array([238,187,162.])
if __name__=='__main__':
    o=pickle.load(open('work/wear.pkl','rb'));out=[];J,T=o['jacket'];Cp,Ct=o['collar'];hd=o['hands'];cf=o['cuffs'];OPN=lambda y:(W.OPEN[0](y),W.OPEN[1](y))
    # jacket: her jacket layer on the body of it, her arm layers on the sleeves, a stitched seam where they meet
    seam=lambda p:W.j_sleeve(p)-W.j_torso(p);dv=seam(J);tor=J[dv>0];V={a:P(int(a/22.5),'jacket') for a in(0,90,180,270)}
    AR={1:{0:P(0,'arm_l_mid'),90:P(4,'arm_l_near'),180:P(8,'arm_l_near'),270:P(12,'arm_l_far')},-1:{0:P(0,'arm_r_mid'),90:P(4,'arm_r_far'),180:P(8,'arm_r_near'),270:P(12,'arm_r_near')}}
    whole={s:np.concatenate([J[(dv<0)&(J[:,0]*s>0)],cf[k][0],hd[k][0]]) for k,s in enumerate((1,-1))}
    fixrow=lambda a,y,p:np.clip(y,742 if a==180 else 788,1118)      # the painted collar belongs to the real one
    SB={90:22,270:22}          # the sleeve mostly wears its side view, so no fold is drawn twice
    u,c_,_=edges_of(T);b=u[c_==1];rim=cKDTree(np.concatenate([J[b[:,0]]*(1-f)+J[b[:,1]]*f for f in(0,.33,.66)]))
    def jc(pos,nn):
        c=project_paint(pos,nn,tor,V,rowfix=fixrow,split=OPN);d=seam(pos);yy=1710-pos[:,1];k=np.clip(((742 if 0 else np.where(nn[:,2]<-.5,742,790))-yy)/16,0,1)[:,None];c=c*(1-k)+DENIM*k
        for s in(1,-1): m=(d<0)&(pos[:,0]*s>0);c[m]=project_paint(pos[m],nn[m],whole[s],AR[s],rowfix=lambda a,y,p:np.maximum(y,770),bias=SB)
        line=np.exp(-(d/2.6)**2)[:,None]*.85;c=c*(1-line)+INKB*line;e=np.clip((4.2-rim.query(pos)[0])/1.6,0,1)[:,None];return c*(1-e)+INKB*.8*e
    out.append(bake('Jacket',J,T,jc,thick=5.,inner=DARK/255))
    for k,s in enumerate((1,-1)): out.append(bake('Cuff '+'lr'[k],*cf[k],lambda pos,nn:cuffpaint(pos,s),size=SIZE//2))
    # collar: denim of its own, stitched along the edge
    n=61;r=len(Cp)//n;v,u=np.mgrid[:256,:1024];v=v/255*(r-1);u=u/1023;sh=np.interp(v,[0,2,3.5,6,r-1],[.80,.88,1.05,1.02,.97])[...,None];im=DENIM*.98*sh;e=np.minimum(np.minimum(u,1-u)*330,(r-1-v)*5.);im=im*(1-(np.exp(-((e-7)/1.1)**2)*.45)[...,None])+INKB*(np.exp(-((e-7)/1.1)**2)*.45)[...,None]
    uu,vv=np.meshgrid(np.linspace(0,1,n),np.linspace(0,1,r));out.append(done('Collar',Cp,Ct,np.c_[uu.ravel(),vv.ravel()],vnormals(Cp,Ct),im,thick=4.,inner=DARK*1.1/255))
    # shirt
    sp,st=o['shirt'];VB={a:P(int(a/22.5),'body') for a in(0,90,270)};out.append(bake('Shirt',sp,st,lambda pos,nn:project_paint(pos,nn,sp,VB,rowfix=lambda a,y,p:np.clip(y,700,1012))))
    # skirt: one painted pleat, used by every fold
    X,ph,ys=o['skirt'];b=P(0,'body');box=b[1120:1230,440:560];NAVY=np.median(box[box[...,3]>250][:,:3],0);print('navy',NAVY)
    per=16;p=[];t=[];uv=[]
    vy=np.interp(ys,[1010,1036,1038,1296],[0,.10,.11,1])
    for k in range(W.PLEATS):
        S=X[:,k*per:(k+1)*per+1].copy();q,f=W.sheet(S);t.append(f+len(p)*len(q));p.append(q);uu,vv=np.meshgrid(np.linspace(0,1,per+1),vy);uv.append(np.c_[uu.ravel(),vv.ravel()])
    p,t,uv=map(np.concatenate,(p,t,uv));wn=W.sheet(X);nn=vnormals(*wn).reshape(X.shape);out_=(nn*X*[1,0,1]).sum()>0;nn=nn if out_ else -nn;t=t if out_ else t[:,[0,2,1]];nn[:,0]=nn[:,-1]=unit(nn[:,0]+nn[:,-1]);n=np.concatenate([nn[:,k*per:(k+1)*per+1].reshape(-1,3) for k in range(W.PLEATS)])
    vv,uu=np.mgrid[:1024,:128];vv=vv/1023;uu=uu/127;sh=np.interp(uu,[0,.08,.45,.80,.87,1],[.80,.93,1.02,1.12,.70,.62]);sh=1+(sh-1)*np.interp(vv,[.1,.4,1],[.55,.8,1]);sh*=np.interp(vv,[.1,.30,.55,1],[.80,.86,1,1.03]);im=NAVY*sh[...,None];ln=np.exp(-((uu-.875)/.028)**2)[...,None]*.9;im=im*(1-ln)+np.array([20,20,38.])*ln
    band=(vv<.105);im[band]=NAVY*1.02;im[(vv>.097)&(vv<.112)]=(20,20,38);out.append(done('Skirt',p,t[:,[0,1,2]],uv,n,im,thick=3.,inner=NAVY*.55/255,weld=True))
    # hands: skin with a soft shade under the fingers and near the cuff
    for k,s in enumerate((1,-1)):
        F=lambda q:W.hand_field(q*[s,1,1])
        def sk(pos,nn): gap=np.clip(1-F(pos+nn*9)/9,0,1);cu=np.clip((pos[:,1]-(W.up(1100)))/28,0,1);low=np.clip(-nn[:,1]*.9,0,1)*.45+np.clip(-nn[:,0]*s,0,1)*.35;w=np.clip(gap*1.3+cu*.8+low,0,1)[:,None];return SKIN*(1-w)+BLUSH*w
        out.append(bake('Hand '+'lr'[k],*hd[k],sk,size=SIZE//2))
    pickle.dump(out,open('work/wearpaint.pkl','wb'));print('painted',[x['name'] for x in out])
