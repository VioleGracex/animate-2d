"""Small solid-modelling kit: distance fields -> an even mesh. Units are canvas pixels (1 px = 1 mm in the cloth
solver). x = her left (right in the front picture), y = up from the ground, z = towards the viewer in the front picture."""
import numpy as np
from scipy import ndimage as N
from scipy.interpolate import PchipInterpolator
G=1710.
def up(y): return G-np.asarray(y,float)          # canvas row -> height
def table(ys,*cols):
    """columns given per canvas row -> functions of height"""
    o=np.argsort(up(ys));h=up(ys)[o]
    def f(c):
        g=PchipInterpolator(h,np.asarray(c,float)[o]);return lambda y:g(np.clip(y,h[0],h[-1]))
    return [f(c) for c in cols]
def smin(a,b,k): h=np.clip(.5+.5*(b-a)/k,0,1);return b*(1-h)+a*h-k*h*(1-h)
def rings(p,w,f,b,m,n=2.4,top=None,bot=None):
    """solid with an oval cross section per height: half width, front, back, z of the widest place"""
    y=p[...,1];c=m(y);dz=p[...,2]-c;d=np.where(dz>0,f(y)-c,c-b(y));w=w(y);e=n(y) if callable(n) else n
    r=(np.abs(p[...,0]/w)**e+np.abs(dz/d)**e)**(1/e)+1e-6;q=np.hypot(p[...,0],dz);o=(r-1)*np.maximum(q/r,np.minimum(w,d)*.5)
    if top is not None: o=np.maximum(o,y-top)
    if bot is not None: o=np.maximum(o,bot-y)
    return o
def chain(p,pts,flat=(1,1,1),k=0.):
    """round cones through (x,y,z,radius) points"""
    s=1/np.asarray(flat,float);pts=np.asarray(pts,float);o=None
    for a,b in zip(pts[:-1],pts[1:]):
        A=a[:3]*s;d=(b[:3]-a[:3])*s;q=p*s-A;t=np.clip((q@d)/(d@d),0,1);e=np.linalg.norm(q-t[...,None]*d,axis=-1)-(a[3]+(b[3]-a[3])*t)
        o=e if o is None else (smin(o,e,k) if k else np.minimum(o,e))
    return o
def ball(p,c,r): r=np.asarray(r,float);q=(p-np.asarray(c,float))/r;l=np.linalg.norm(q,axis=-1);return (l-1)*np.maximum(np.linalg.norm(p-np.asarray(c,float),axis=-1)/np.maximum(l,1e-6),r.min()*.5)
def grad(f,p,e=.6):
    g=np.stack([f(p+d)-f(p-d) for d in np.eye(3)*e],-1)/(2*e);return g
def unit(v): return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-9)
def project(f,p,n=3):
    for _ in range(n):
        g=grad(f,p);p=p-(f(p)/np.maximum((g*g).sum(-1),.05))[:,None]*g
    return p
def nets(f,lo,hi,h):
    """surface nets: one point per crossed cell, even quads"""
    ax=[np.arange(a,b+h,h) for a,b in zip(lo,hi)];g=np.stack(np.meshgrid(*ax,indexing='ij'),-1);v=np.empty(g.shape[:3])
    for i in range(len(g)): v[i]=f(g[i])
    s=v<0;c=np.zeros(tuple(n-1 for n in v.shape));P=np.zeros(c.shape+(3,))
    for a in range(3):
        n=[slice(None)]*3;m=[slice(None)]*3;n[a]=slice(1,None);m[a]=slice(None,-1);n,m=tuple(n),tuple(m);x=s[n]!=s[m];t=np.where(x,v[m]/np.where(x,v[m]-v[n],1),0);q=g[m]+t[...,None]*np.eye(3)[a]*h
        o=[b for b in range(3) if b!=a]
        for i in(0,1):
            for j in(0,1):
                k=[slice(None)]*3
                for b,u in zip(o,(i,j)): k[b]=slice(u,v.shape[b]-1+u)
                k=tuple(k);c+=x[k];P+=np.where(x[k][...,None],q[k],0)
    ok=c>0;ids=-np.ones(c.shape,int);ids[ok]=np.arange(ok.sum());p=P[ok]/c[ok][:,None];F=[]
    for a in range(3):
        n=[slice(1,-1)]*3;m=[slice(1,-1)]*3;n[a]=slice(1,None);m[a]=slice(None,-1);x=s[tuple(n)]!=s[tuple(m)];i=np.argwhere(x)
        i[:,[b for b in range(3) if b!=a]]+=1;b1,b2=[(1,2),(2,0),(0,1)][a];e1,e2=np.eye(3,dtype=int)[b1],np.eye(3,dtype=int)[b2]
        q=np.stack([ids[tuple((i-u).T)] for u in(e1*0,e1,e1+e2,e2)],1);inside=s[tuple(i.T)];q=np.where(inside[:,None],q[:,::-1],q)
        F.append(q)
    q=np.concatenate(F);q=q[(q>=0).all(1)];f3=np.concatenate([q[:,[0,1,2]],q[:,[0,2,3]]]);n=np.cross(p[f3[:,1]]-p[f3[:,0]],p[f3[:,2]]-p[f3[:,0]]);c=p[f3].mean(1)
    flip=(n*grad(f,c)).sum(1)<0;f3[flip]=f3[flip][:,[0,2,1]];return clean(p,f3)
def clean(p,f,*extra):
    f=f[(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,0]!=f[:,2])];u,i=np.unique(f,return_inverse=True);r=(p[u],i.reshape(-1,3));return r+tuple(e[u] for e in extra)
def edges_of(f):
    e=np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),1);u,inv,c=np.unique(e,axis=0,return_inverse=True,return_counts=True);return u,c,inv.reshape(-1)
def lap(p,f,w=.5,fix=None,border=True):
    """one step of evening out; border points only slide along the border"""
    u,c,_=edges_of(f);b=np.zeros(len(p),bool);b[u[c==1]]=True;s=np.zeros_like(p);n=np.zeros(len(p))
    for e,ok in((u,None),):
        i,j=e.T;be=c==1;m=~b[i]|be;k=~b[j]|be
        np.add.at(s,i[m],p[j[m]]);np.add.at(n,i[m],1);np.add.at(s,j[k],p[i[k]]);np.add.at(n,j[k],1)
    q=p+w*(s/np.maximum(n,1)[:,None]-p);q[n==0]=p[n==0]
    if not border: q[b]=p[b]
    if fix is not None: q[fix]=p[fix]
    return q
def even(f,p,t,n=12):
    for _ in range(n): p=project(f,lap(p,t,.5),1)
    return project(f,p,3)
def cut(f,p,t,c,n=10):
    """keep the side where c<0, then pull the new border exactly onto c=0"""
    t=t[c(p[t].mean(1))<0]
    for _ in range(3):                      # drop teeth: triangles hanging on one edge
        u,k,inv=edges_of(t);b=(k==1)[inv].reshape(3,-1).sum(0);t=t[b<2]
    p,t=clean(p,t);u,k,_=edges_of(t);b=np.unique(u[k==1]);near=b[np.abs(c(p[b]))<16]
    for _ in range(n):
        p=lap(p,t,.5)
        for _ in range(3): p[near]=project(c,p[near],1);p=project(f,p,1)
    p[near]=project(c,p[near],2);return p,t
def subdivide(p,t,*att):
    u,c,inv=edges_of(t);m=len(t);a,b,d=inv[:m]+len(p),inv[m:2*m]+len(p),inv[2*m:]+len(p);mid=lambda v:np.concatenate([v,(v[u[:,0]]+v[u[:,1]])/2])
    return (mid(p),np.concatenate([np.c_[t[:,0],a,d],np.c_[a,t[:,1],b],np.c_[d,b,t[:,2]],np.c_[a,b,d]]))+tuple(mid(x) for x in att)
def vnormals(p,t):
    c=np.cross(p[t[:,1]]-p[t[:,0]],p[t[:,2]]-p[t[:,0]]);n=np.zeros_like(p);[np.add.at(n,t[:,k],c) for k in range(3)];return unit(n)
def thicken(p,t,d):
    """a cloth sheet gets an inside and a rim. returns points, triangles, which points are inside"""
    n=vnormals(p,t);k=len(p);e=np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]);s=np.sort(e,1);_,inv,c=np.unique(s,axis=0,return_inverse=True,return_counts=True);b=e[c[inv.reshape(-1)]==1]
    return np.r_[p,p-n*d],np.r_[t,t[:,[0,2,1]]+k,np.c_[b[:,1],b[:,0],b[:,0]+k],np.c_[b[:,1],b[:,0]+k,b[:,1]+k]],np.r_[np.zeros(k,bool),np.ones(k,bool)]
