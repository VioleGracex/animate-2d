"""Her painted views -> one real 3D model. Every part is a ring surface fitted to the painted outlines, wearing the paint."""
import numpy as np,cv2,json,struct,io,sys,os
from PIL import Image
from scipy import ndimage as N
from multiprocessing import Pool
Q=float(os.environ.get('Q','1'))      # texture size; Q=.5 for quick drafts
O,G,K,H=495.,1710.,1.5,1035.          # middle and ground of the shared canvas, its scale, her height
S=1/(K*H);D=np.pi/180
def img(f): return np.asarray(Image.open(f).convert('RGBA')).astype(np.float32)
def P(i,*names):
    for n in names:
        f=f'work/parts/{i:02d}_{n}.png'
        if os.path.exists(f): return img(f)
def edges(a,med=9,sm=3.,op=0):
    m=a[...,3]>128
    if op: m=cv2.morphologyEx(np.pad(m,op).astype(np.uint8),cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(op,op)))[op:-op,op:-op]>0
    lab,n=N.label(m)
    r=np.where(m.any(1))[0];y0,y1=r[0],r[-1];sub=m[y0:y1+1];ok=sub.any(1);l=sub.argmax(1).astype(float);q=m.shape[1]-1-sub[:,::-1].argmax(1).astype(float);t=np.arange(len(l))
    l=np.interp(t,t[ok],l[ok]);q=np.interp(t,t[ok],q[ok])
    f=lambda v:N.gaussian_filter1d(N.median_filter(v,med,mode='nearest'),sm,mode='nearest');return y0,y1,f(l),f(q)
def envelope(e,win=70,sm=22,hold=0):
    """the smooth outer line of a ragged outline; paint keeps its own ragged edge through transparency"""
    y0,y1,l,r=e;l=N.minimum_filter1d(l,win,mode='nearest');r=N.maximum_filter1d(r,win,mode='nearest')
    if hold: k=len(l)-hold;l[k:]=l[k-1];r[k:]=r[k-1]
    f=lambda v:N.gaussian_filter1d(v,sm,mode='nearest');L,R=f(l),f(r);t=np.arange(len(L));w=np.clip((t-90)/60,0,1)     # the round top stays exact
    return y0,y1,e[2]*(1-w)+L*w,e[3]*(1-w)+R*w
def at(e,y): y0,y1,l,r=e;t=np.arange(y0,y1+1);return np.interp(y,t,l),np.interp(y,t,r)
TH=np.linspace(-np.pi,np.pi,145);DIR=np.stack([np.sin(TH),np.cos(TH)],-1)
def fourier(th,h,order,reg):
    B=[np.ones_like(th)]+[f(k*th) for k in range(1,order+1) for f in(np.cos,np.sin)];B=np.stack(B,-1);R=np.diag([0]+[reg*k**4 for k in range(1,order+1) for _ in(0,1)]);return np.linalg.solve(B.T@B+R,B.T@h)
def evalf(c,th,order): return np.stack([np.ones_like(th)]+[f(k*th) for k in range(1,order+1) for f in(np.cos,np.sin)],-1)@c
FI=np.linspace(-np.pi,np.pi,181)[:-1]
def ring(E,ys,order=4,reg=.02,extra=None):
    """rows x angles radius: the outline of every view is a straight line the cross section must touch"""
    th,h=[],[]
    for a,e in E.items():
        l,r=at(e,ys);inside=(ys>=e[0]-3)&(ys<=e[1]+3);l=np.where(inside,l,np.nan);r=np.where(inside,r,np.nan);th+=[a*D+np.pi/2,a*D-np.pi/2];h+=[r-O,O-l]
    if extra: 
        for t,v in extra(ys): th.append(t);h.append(v)
    th=np.array(th);h=np.array(h);R=np.zeros((len(ys),len(TH)))
    cs=np.cos(TH[:,None]-FI[None])
    for j in range(len(ys)):
        ok=~np.isnan(h[:,j]);c=fourier(th[ok],h[ok,j],order,reg);s=np.maximum(evalf(c,FI,order),2.);q=np.where(cs>.05,s[None]/np.maximum(cs,.05),1e9).min(1);R[j]=q
    R=N.gaussian_filter1d(R,1.2,axis=0,mode='nearest');return N.gaussian_filter1d(R[:,:-1],1.,axis=1,mode='wrap')[:,list(range(144))+[0]]
def rows(top,bot,n,cap=.35):   # finer steps at a rounded top
    t=np.linspace(0,1,n);return top+(bot-top)*((1-cap)*t+cap*(1-np.cos(t*np.pi/2)))
def points(R,ys,cx=0,cz=0): return np.stack([cx+R*DIR[None,:,0],np.repeat(ys[:,None],R.shape[1],1),cz+R*DIR[None,:,1]],-1)
def paint(X,ys,V,E,size,span=9.,inset=5.,yspan=None,vweight=None,sharp=1.,direct=False):
    """texture of a ring part: each texel takes the view that faces it, stretched so painted outline = model outline"""
    tw,thh=int(size[0]*Q),int(size[1]*Q);u=np.linspace(0,1,tw);v=np.linspace(0,1,thh);g=np.meshgrid(u*(X.shape[1]-1),v*(X.shape[0]-1));pt=[N.map_coordinates(X[...,k],[g[1],g[0]],order=1) for k in range(3)]
    du=np.gradient(pt[0],axis=1),np.gradient(pt[2],axis=1);na=np.arctan2(-du[1],du[0]);na=np.arctan2(N.gaussian_filter1d(np.sin(na),6,axis=1,mode='nearest'),N.gaussian_filter1d(np.cos(na),6,axis=1,mode='nearest'))
    na=np.where(np.abs(np.angle(np.exp(1j*(na-(g[0]/(X.shape[1]-1)*2-1)*np.pi))))>np.pi/2,(g[0]/(X.shape[1]-1)*2-1)*np.pi,na)
    if direct: na=(g[0]/(X.shape[1]-1)*2-1)*np.pi
    A=np.zeros((thh,tw,4),np.float32);T=np.zeros((thh,tw),np.float32);yy=pt[1]
    for a,im in V.items():
        dl=np.abs(np.angle(np.exp(1j*(na-a*D))))/D;w=np.exp(-(dl/span)**1.0*sharp)*(dl<88)
        if vweight: w=w*vweight(a,yy,na/D)
        px=X[...,0]*np.cos(a*D)-X[...,2]*np.sin(a*D);lo,hi=px.min(1),px.max(1);rowf=g[1][:,0];lo,hi=np.interp(rowf,np.arange(len(ys)),lo)[:,None],np.interp(rowf,np.arange(len(ys)),hi)[:,None]
        x=pt[0]*np.cos(a*D)-pt[2]*np.sin(a*D);f=(x-lo)/np.maximum(hi-lo,1e-3);e=E[a];y=yy if yspan is None else e[0]+(yy-yspan[0])/(yspan[1]-yspan[0])*(e[1]-e[0]);l,r=at(e,y);q=np.minimum(inset(a) if callable(inset) else inset,(r-l)*.2);sx=l+q+f*(r-l-2*q)
        if direct: sx=O+x
        pm=np.dstack([im[...,:3]*(im[...,3:]/255),im[...,3]]).astype(np.float32);c=cv2.remap(pm,sx.astype(np.float32),y.astype(np.float32),cv2.INTER_CUBIC,borderMode=cv2.BORDER_CONSTANT).clip(0,255);w=w.astype(np.float32);A+=c*w[...,None];T+=w
    A/=np.maximum(T,1e-30)[...,None];al=A[...,3:];rgb=np.where(al>8,A[...,:3]/np.maximum(al/255,.03),0);return np.dstack([rgb.clip(0,255),al[...,0]])
def bleed(t):
    m=t[...,3]>140;i=N.distance_transform_edt(~m,return_distances=False,return_indices=True);o=t.copy();o[...,:3]=t[i[0],i[1],:3];return o
def skinfill(t):       # gaps between fingers take skin, not ink: a closed hand with drawn finger lines
    o=bleed(t);v=t[...,:3].max(-1);gap=t[...,3]<150;h=int(len(t)*.76);near=N.binary_dilation(gap,iterations=max(3,int(34*Q)));dark=N.binary_dilation((v<215)&near,iterations=2);dark[:h]=False;gap|=dark;src=(~gap)&(t[...,3]>200);i=N.distance_transform_edt(~src,return_distances=False,return_indices=True);o[gap,:3]=o[i[0][gap],i[1][gap],:3];o[...,3]=255;return o
def solid(t): o=bleed(t);o[...,3]=255;return o
def part(name,X,tex,mask=False,ink=1.,inner=None): return dict(name=name,X=X,tex=tex.clip(0,255).astype(np.uint8),mask=mask,ink=ink,inner=inner)

# ------------------------------------------------------------------ head
# side locks in her true profiles: back edge of the lock, as depth (her left = view 90, her right = view 270)
LB={1:([200,230,300,470,580,650,700,740],[70,55,45,37,37,48,63,70]),-1:([200,228,283,360,437,525,602,668,723],[76,27,-4,-17,-17,3,16,32,60])}
def skin_out(im,y0):       # neck and cheek belong to other parts
    im=im.copy();v=im[...,:3].max(-1);sat=1-im[...,:3].min(-1)/np.maximum(v,1);m=(v>225)&(sat<.33);m[:y0]=False;m=N.binary_dilation(N.binary_opening(m,iterations=2),iterations=4);m[:y0]=False;im[m,3]=0;return im
def pre(im): return np.dstack([im[...,:3]*(im[...,3:]/255),im[...,3]]).astype(np.float32)
def take(im,x,y,ready=False): return cv2.remap(im if ready else pre(im),x.astype(np.float32),y.astype(np.float32),cv2.INTER_CUBIC,borderMode=cv2.BORDER_CONSTANT).clip(0,255)
def unpre(A): al=A[...,3:];return np.dstack([np.where(al>8,A[...,:3]/np.maximum(al/255,.03),0).clip(0,255),al[...,0]])
def head_hair():
    V={i*22.5:P(i,'hair') for i in range(0,16,2)};E={a:envelope(edges(v,5,1.5),12,20,60) for a,v in V.items()};ys=rows(min(e[0] for e in E.values())+2,max(e[1] for e in E.values()),90,.75)
    G2=dict(E)
    for a in(90,135,225,270):          # the round shape goes on under the fringe
        y0,y1,l,q=E[a];top=np.arange(len(l))+y0;hold=lambda v:np.where(top>400,np.maximum.accumulate(np.where(top>400,v,-1e9)),v)
        G2[a]=(y0,y1,O-hold(O-l),q) if a<180 else (y0,y1,l,O+hold(q-O))
    X=points(ring(G2,ys,4,.03),ys)
    # behind the side lock the hair tucks in, so the front view sees the real braid and strands, not a second copy
    hf=np.abs(X[...,0]).max(1,keepdims=True);z1=np.where(X[...,0]>0,np.interp(X[...,1],*LB[1]),np.interp(X[...,1],*LB[-1]));t_=np.clip((X[...,2]+130)/(z1+130),0,1.5);lim=hf*(1-.19*t_**1.5)*(1-.14*np.clip((X[...,2]-z1+4)/14,0,1));am=np.interp(X[...,1],[235,400],[0,1]);x_=np.abs(X[...,0]);X[...,0]=np.sign(X[...,0])*(x_*(1-am)+np.minimum(x_,lim)*am)
    B={a:(skin_out(v,604) if a in(90,270) else v) for a,v in V.items() if a in(90,135,180,270)}
    k=int(np.argmin(np.abs(TH-112*D)));p=X[(X[:,0,1]>300)&(X[:,0,1]<620),k];yy=np.arange(320,600.);qx,qz=np.interp(yy,p[:,1],p[:,0]),np.interp(yy,p[:,1],p[:,2]);c=np.cos(135*D);n=np.sin(135*D)
    pm=pre(B[135]);ref=take(B[90],(O-qz)[:,None],yy[:,None])[:,0,:3];cost=[(np.abs(take(pm,(O+qx*c-qz*n+dx)[:,None],(yy+dy)[:,None],True)[:,0,:3]-ref).mean(),dx,dy) for dy in range(-26,27) for dx in range(-24,25,3)];_,dx,dy=min(cost);print('braid seam moved',dx,dy,'error',round(cost[len(cost)//2][0],1),'->',round(min(cost)[0],1));B[135]=cv2.warpAffine(B[135],np.float32([[1,0,-dx],[0,1,-dy]]),B[135].shape[1::-1])
    t=paint(X,ys,B,E,(4096,1536),span=2.5,direct=True,vweight=lambda a,y,na:np.where({90:(na>0)&(na<112),135:(na>=112)&(na<156),180:(na>=156)|(na<-143),270:(na<=0)&(na>=-143)}[a],1.,1e-9))
    hh,w=t.shape[:2];gx,gy=np.meshgrid(np.linspace(0,1,w)*(X.shape[1]-1),np.linspace(0,1,hh)*(len(ys)-1));px,py,pz=[N.map_coordinates(X[...,k],[gy,gx],order=1) for k in range(3)]
    zb=np.where(px>0,np.interp(py,*LB[1]),np.interp(py,*LB[-1]));front=pz>zb-3;t[front,3]=0;b=bleed(t);HAIR=np.array([222,176,122.]);soft=np.dstack([np.broadcast_to(HAIR+(np.array([190,138,96.])-HAIR)*np.interp(py,[300,460],[0,1])[...,None],(hh,w,3)),np.full((hh,w),255.)]);keep=front&((py<235)|((pz<zb+12+np.interp(py,[300,450],[60,0]))&(py<672)));t[keep]=soft[keep]
    crown=(py<ys[0]+85)&(t[...,3]<250);t[crown]=soft[crown];top=np.clip((ys[0]+30-py)/12,0,1)[...,None];t=t*(1-top)+soft*top
    back=part('Hair back',X,bleed(t),True,1.,(.78,.67,.62))
    # fringe and side locks: one piece just over the shell; the lock turns the corner from the front painting to the profile painting
    k=np.abs(TH)<=90.1*D;X2=X[:,k].copy();c=X2[...,[0,2]];X2[...,[0,2]]=c*(1+4.5/np.maximum(np.linalg.norm(c,axis=-1,keepdims=True),30));Y=X2[...,1];half=np.abs(X2[...,0]).max(1,keepdims=True);q=np.abs(X2[...,0])/half;mid=q.shape[1]//2;q[:,mid:]=np.maximum.accumulate(q[:,mid:],1);q[:,:mid+1]=np.maximum.accumulate(q[:,:mid+1][:,::-1],1)[:,::-1];zc=X2[...,2].max(1,keepdims=True);z1=np.where(X2[...,0]>0,np.interp(Y,*LB[1]),np.interp(Y,*LB[-1]))
    am=np.interp(Y,[235,430],[0,1]);p=np.repeat((np.abs(TH[k])/(np.pi/2))[None],len(ys),0);sg=np.sign(TH[k])[None];pk=[0,.2,.33,.45,.62,.74,.84,.91,1.]
    pq=np.interp(p,pk,[0,.33,.5,.62,.79,.85,.875,.88,.875]);zk=[zc,zc*.965,zc*.84,0*zc+115,0*zc+95,0*zc+78,0*zc+52,(38+z1[:,:1]*0+z1)/2,z1-14];lowr=np.interp(Y[:,:1],[540,600],[0,1]);zk[:3]=[v*(1-lowr)+m*lowr for v,m in zip(zk[:3],(118,116,113))];pz=np.zeros_like(p)
    for n in range(len(pk)-1): f=(p-pk[n])/(pk[n+1]-pk[n]);m=(f>=0)&(f<=1);pz=np.where(m,zk[n]*(1-f)+zk[n+1]*f,pz)
    X2[...,0]=X2[...,0]*(1-am)+pq*half*sg*am;X2[...,2]=X2[...,2]*(1-am)+pz*am;X2=np.stack([N.gaussian_filter(X2[...,i],(2,.8),mode='nearest') for i in range(3)],-1)
    w,hh=int(3072*Q),int(1536*Q);gx,gy=np.meshgrid(np.linspace(0,1,w)*(k.sum()-1),np.linspace(0,1,hh)*(len(ys)-1));px,py,pz=[N.map_coordinates(X2[...,i],[gy,gx],order=1) for i in range(3)]
    f=img('work/src/hair_00.png');f[...,1]=np.where(f[...,:3].max(-1)<175,np.minimum(f[...,1],f[...,0]*.80+3),f[...,1]);f[...,3]=N.gaussian_filter(f[...,3],.8);yy,xx=np.mgrid[:f.shape[0],:f.shape[1]];hx=np.interp(yy[:,0],ys,half[:,0])[:,None];inner=np.where(xx<O,xx>np.interp(yy,[583,650,700,735],[347,352,365,380]),xx<np.interp(yy,[600,650,700,735],[643,638,625,600]))&np.where(xx<O,yy>588,yy>604);f[inner,3]=0;A=take(f,px+O,py)
    na=np.abs(np.arctan2(-np.gradient(pz,axis=1),np.gradient(px,axis=1)))/D;side=np.clip((N.gaussian_filter(na,(6,6))-52)/3,0,1)*(pz<97)
    for sgn,a in((1,90),(-1,270)): im=skin_out(V[a],420);m=(side*(px*sgn>0))[...,None];C=take(im,O-sgn*pz,py);A=A*(1-m*C[...,3:]/255)+C*m
    tx=unpre(A);z1=np.where(px>0,np.interp(py,*LB[1]),np.interp(py,*LB[-1]));tx[...,3]*=np.clip((pz-z1+3)*.7,0,1);top=np.clip((ys[0]+26-py)/10,0,1)[...,None];tx=tx*(1-top)+np.dstack([np.broadcast_to(HAIR,(hh,w,3)),tx[...,3]])*top
    return [back,part('Hair front',X2,bleed(tx),True,1.,(.90,.84,.80))]
# the sculpted head, row by row: half width, front, widest depth, back (canvas pixels; measured on her front, 45 degree and profile paintings)
HEAD=dict(y=[194,206,232,275,340,420,480,520,550,580,605,630,650,668,681,691],
 w=[14,58,104,146,176,183,184,183,179,169,155,134,108,76,42,5],
 f=[8,52,98,138,163,168,163,161,161,159,152,139,128,113,99,86],
 m=[-22,-20,-18,-15,-10,-5,0,4,10,18,30,46,60,70,79,82],
 b=[-52,-104,-150,-190,-214,-220,-207,-184,-152,-108,-58,-6,28,52,68,78])
def face():
    from scipy.interpolate import PchipInterpolator as PI
    ys=np.r_[np.linspace(194,232,16)[:-1],np.linspace(232,640,82)[:-1],np.linspace(640,691,26)];c={k:N.gaussian_filter1d(PI(HEAD['y'],HEAD[k])(ys),1.5,mode='nearest')[:,None] for k in 'wfmb'}
    sn,cs=np.sin(TH)[None],np.cos(TH)[None];n=np.interp(ys,[400,480,560,610,660,691],[2.,2.2,2.25,2.4,2.15,2.])[:,None];p=lambda v:np.sign(v)*np.abs(v)**(2/n)
    x=c['w']*p(sn);z=c['m']+np.where(cs>0,(c['f']-c['m'])*p(cs),(c['m']-c['b'])*p(cs))
    Y=ys[:,None];fw=cs>0
    nose=23*np.exp(-(np.abs(x)/13)**1.7)*np.where(Y<562,np.exp(-((Y-562)/27)**2),np.exp(-((Y-562)/17)**2));lips=3.5*np.exp(-(x/30)**2)*np.exp(-((Y-622)/11)**2);eye=-5*np.exp(-((np.abs(x)-88)/42)**2)*np.exp(-((Y-515)/34)**2);cheek=4*np.exp(-((np.abs(x)-92)/38)**2)*np.exp(-((Y-588)/28)**2)
    z=z+(nose+lips+eye+cheek)*fw;X=np.stack([x,np.repeat(Y,len(TH),1),z],-1);X[:,-1]=X[:,0]
    w,hh=int(3072*Q),int(1536*Q);gx,gy=np.meshgrid(np.linspace(0,1,w)*(len(TH)-1),np.linspace(0,1,hh)*(len(ys)-1));px,py,pz=[N.map_coordinates(X[...,i],[gy,gx],order=1) for i in range(3)]
    im=img('work/src/face_00.png');yy,xx=np.mgrid[:im.shape[0],:im.shape[1]];jaw=np.interp(yy[:,0],HEAD['y'],HEAD['w'])[:,None]
    l=np.interp(yy,[400,480,505,530,570,600],[336,336,334,344,354,364]);r=np.interp(yy,[400,480,500,515,540,570,600],[636,640,653,654,642,632,624]);l=np.where(yy>600,np.maximum(l,O-jaw+16),l);r=np.where(yy>600,np.minimum(r,O+jaw-16),r)
    d=np.minimum(np.minimum(xx-l,r-xx),np.minimum(yy-395,676-yy));feather=np.where((yy>480)&(yy<530),3.,14.);keep=np.clip(d/feather,0,1);SK=np.median(im[395:410,440:560,:3].reshape(-1,3),0);im[...,:3]=im[...,:3]*keep[...,None]+SK*(1-keep[...,None]);im[...,3]=255
    # cheeks: her blush, carried round the side softly
    t=take(im,px+O,py);front=np.clip((pz-np.interp(py,HEAD['y'],HEAD['m']))/12,0,1)[...,None];t[...,:3]=t[...,:3]*front+SK*(1-front);t[...,3]=255;print('skin',SK);return part('Face',X,t,False,1.)
# ------------------------------------------------------------------ body
def body():
    V={i*22.5:P(i,'body') for i in(0,2,4,12,14)};bk={i*22.5:P(i,'body') for i in range(16)};E={a:edges(v,9,3) for a,v in bk.items() if v is not None}
    y0=min(E[a][0] for a in V);y1=int(np.median([e[1] for e in E.values()]));waist=1010;out=[]
    ys=rows(max(y0+2,694),waist+14,46,.05);e={a:E[a] for a in E if E[a][0]<700};X=points(ring(e,ys,3,.05),ys);X[...,2]-=np.clip(X[...,2]/60,0,1)*13*np.interp(ys,[715,770,940,1000],[0,1,1,0])[:,None];t=paint(X,ys,{a:V[a] for a in V if E[a][0]<720},E,(1536,900),span=6,inset=6);n=int(len(t)*.03);t[:n]=t[n];t[:3,:,:3]=(232,172,146);out.append(part('Shirt',X,solid(t),False,1.))
    E={a:(lambda q:(q[0],q[1],np.where(np.arange(len(q[2]))+q[0]>waist+40,envelope(q,50,14,40)[2],q[2]),np.where(np.arange(len(q[3]))+q[0]>waist+40,envelope(q,50,14,40)[3],q[3])))(e) for a,e in E.items()};y1=max(e[1] for e in E.values());ys=rows(waist,y1,40,0);X=points(ring(E,ys,3,.05),ys);VV={i*22.5:P(i,'body') for i in range(0,16,2)};t=paint(X,ys,VV,E,(3072,900),span=2.5,inset=3);out.append(part('Skirt',X,bleed(t),True,1.,(.42,.42,.46)));return out
def jacket():
    V={i*22.5:P(i,'jacket') for i in range(0,16,2)};A={i*22.5:P(i,'jacket') for i in range(16)};E={a:edges(v,9,4) for a,v in A.items()};y0=min(e[0] for e in E.values());y1=max(e[1] for e in E.values());ys=rows(y0+2,y1,64,.1);sk={i*22.5:P(i,'body') for i in range(16)};sk={a:edges(v,9,4) for a,v in sk.items() if v is not None};R=np.maximum(ring(E,ys,3,.05)+5,np.where((ys>1000)[:,None],ring({a:e for a,e in sk.items()},np.maximum(ys,1012),3,.05)+9,0));R=N.gaussian_filter1d(R,2,axis=0,mode='nearest');X=points(R,ys);E={a:(e[0],e[1],np.r_[e[2][:-30],np.full(30,e[2][-31])],np.r_[e[3][:-30],np.full(30,e[3][-31])]) for a,e in E.items()};fr=lambda a,y,na:np.where(a==0,np.where(np.abs(na)<42,1e4,1.),np.where((a in(45,315))&(np.abs(na)<60),1.,1.));t=paint(X,ys,V,E,(3584,1280),span=3,inset=2,vweight=fr);return part('Jacket',X,bleed(t),True,1.,(.55,.6,.66))
def limb(name,views,mid,size,n=60,yy=None,dz=0,mask=False,infl=0,cxf=1.):
    """an arm or a leg: its middle line and width from the front, its depth from the side"""
    V={a:v for a,v in views.items() if v is not None};E={a:edges(v,7,3) for a,v in V.items()};f=E[0];y0,y1=yy or (f[0],f[1]);t=np.linspace(0,1,n);ys=y0+(y1-y0)*t
    g=lambda e:[np.interp(t,np.linspace(0,1,len(e[2])),e[k]) for k in(2,3)];fl,fr=g(f);bl,br=g(E[180]);hw=((fr-fl)+(br-bl))/4+infl;cx=((fl+fr)/2-O-((bl+br)/2-O))/2 if name[:3]=='Leg' else (fl+fr)/2-O
    side=90 if 90 in E else 270;sl,sr=g(E[side]);hd=(sr-sl)/2+infl;c=(sl+sr)/2-O;cz=(-c if side==90 else c)+dz
    k=np.ones(n);k[0]=.55;k[-1]=.5;k[1]=.85;k[-2]=.88
    X=np.stack([cx[:,None]*cxf+(hw*k)[:,None]*DIR[None,:,0],np.repeat(ys[:,None],len(TH),1),cz[:,None]+(hd*k)[:,None]*DIR[None,:,1]],-1);tx=paint(X,ys,V,E,size,span=3,inset=5,yspan=(y0,y1));return part(name,X,skinfill(tx) if name[0]=='A' else solid(tx),False,1.)
def limbs(which):
    if which=='al': return limb('Arm left',{0:P(0,'arm_l_mid'),90:P(4,'arm_l_near'),180:P(8,'arm_l_near')},0,(1024,1024),mask=True)
    if which=='ar': return limb('Arm right',{0:P(0,'arm_r_mid'),180:P(8,'arm_r_near'),270:P(12,'arm_r_near')},0,(1024,1024),mask=True)
    if which=='ll': return limb('Leg left',{0:P(0,'leg_l'),90:P(4,'leg_l'),180:P(8,'leg_l'),270:P(12,'leg_l_far')},0,(1024,1024),yy=None)
    return limb('Leg right',{0:P(0,'leg_r'),90:P(4,'leg_r_far'),180:P(8,'leg_r'),270:P(12,'leg_r')},0,(1024,1024))
def bow():
    a=P(0,'bow');m=a[...,3]>128;y,x=np.where(m);b=(x.min()-3,x.max()+4,y.min()-3,y.max()+4);c=a[b[2]:b[3],b[0]:b[1]];d=np.sqrt(N.distance_transform_edt(c[...,3]>128));return dict(name='Bow',box=[float(v) for v in b],tex=bleed(c),depth=d)
def run(q): return {'hair':head_hair,'face':face,'body':body,'jacket':jacket,'bow':bow}[q]() if q in('hair','face','body','jacket','bow') else limbs(q)
if __name__=='__main__':
    import pickle
    want=sys.argv[1:] or ['hair','face','body','jacket','al','ar','ll','lr','bow'];cv2.setNumThreads(2)
    with Pool(min(4,len(want))) as p:
        for q,r in zip(want,p.imap(run,want)): pickle.dump(r,open(f'work/{q}.pkl','wb'));print(q,'ok',flush=True)
