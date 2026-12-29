"""Celesia's clothes and arms as real volumes: python wear.py [nodrape]  ->  work/wear.pkl
Jacket: one surface, sleeves grow out of the shoulders, open front, settled by NeDO, then given thickness."""
import numpy as np,sys,os,subprocess,pickle
from sdf import *
HERE=os.path.dirname(os.path.abspath(__file__))
# ---- the figure under the clothes (canvas rows)
SY=[690,715,740,770,810,850,900,950,1000,1050,1110]
shirt=table(SY,[52,78,112,127,129,129,127,121,121,128,140],[36,60,76,90,107,125,128,121,120,121,126],[-70,-82,-90,-98,-108,-113,-114,-113,-114,-120,-132],[-8]*11)
ARM=np.array([[131,up(778),-40,34],[166,up(870),-50,31],[196,up(950),-56,29],[226,up(1040),-56,25],[244,up(1092),-54,20.5]])
def side(s): return np.array([s,1,1.])
def torso_body(p): return rings(p,*shirt,n=2.3,top=up(692),bot=up(1112))
def arm_body(p): q=p*[1,1,1];q=np.stack([np.abs(p[...,0]),p[...,1],p[...,2]],-1);return chain(q,ARM,(1,1,1.1),0)
def figure(p): return smin(torso_body(p),arm_body(p),12)
# ---- jacket
JY=[690,705,720,735,760,800,850,900,950,1000,1050,1100,1130]
jack=table(JY,[56,72,102,134,144,141,138,139,143,155,170,177,177],[46,60,76,88,103,124,140,143,138,139,144,151,152],[-84,-92,-100,-107,-117,-127,-133,-134,-137,-148,-158,-161,-160],[-10]*13)
SLEEVE=np.array([[133,up(778),-42,45],[168,up(868),-52,43],[196,up(945),-58,44],[219,up(1010),-59,45],[232,up(1056),-59,45]])
def j_torso(p): return rings(p,*jack,n=2.35)
def j_sleeve(p): q=np.stack([np.abs(p[...,0]),p[...,1],p[...,2]],-1);return chain(q,SLEEVE,(1,1,1.16),0)
def j_all(p): return smin(j_torso(p),j_sleeve(p),13)
OY=[690,720,750,810,870,930,990,1050,1080,1110,1130];OPEN=table(OY,[-46,-56,-57,-57,-60,-62,-66,-75,-80,-86,-90],[42,55,54,48,45,46,50,56,61,66,70])
def c_front(p): l,r=OPEN[0](p[:,1]),OPEN[1](p[:,1]);d=np.minimum(p[:,0]-l,r-p[:,0]);return np.where(p[:,2]>0,d,-60.)
def c_hem(p): return up(1128)-p[:,1]
def c_neck(p): return (p[:,1]-(up(702)-(p[:,2]+90)*.24)) if len(p) else p[:,1]
WR=unit(SLEEVE[-1,:3]-SLEEVE[-2,:3])
def c_wrist(p): q=np.stack([np.abs(p[:,0]),p[:,1],p[:,2]],-1);return np.where(j_sleeve(p)<j_torso(p),(q-SLEEVE[-1,:3])@WR+6,-60.)
def jacket(h,drape):
    p,t=nets(j_all,(-300,up(1165),-190),(300,up(660),170),h);p=even(j_all,p,t,6)
    for c in(c_neck,c_hem,c_wrist,c_front): p,t=cut(j_all,p,t,c)
    p=even_open(p,t)
    if drape: p=settle('jacket',p,t,(np.abs(c_neck(p))<9)|(c_wrist(p)>-26),70,2e-3)
    for _ in range(3): p=lap(p,t,.45)          # irons out ripples smaller than a finger
    for _ in range(14):
        n=vnormals(p,t);q=lap(p,t,.5,border=False);bump=np.clip(np.abs(((q-p)*n).sum(1))/1.2,0,1);p=p+(q-p)*bump[:,None]
    return subdivide(p,t)
def even_open(p,t):
    for _ in range(4): p=project(j_all,lap(p,t,.4,border=False),1)
    return p
def settle(name,p,t,pin,steps,bend,gap=7.):
    lo=np.array([-330,up(1330),-230.]);h=6.;ax=[np.arange(a,b,h) for a,b in zip(lo,(330,up(650),230))];g=np.stack(np.meshgrid(*ax,indexing='ij'),-1);V=np.minimum(figure(g),skirt_solid(g)+0)
    a,b=(f'{HERE}/work/{name}_{k}.npz' for k in('sew','drape'));np.savez_compressed(a,p=p,t=t,pin=pin,lo=lo,h=h,sdf=V,steps=steps,gap=gap,bend=bend)
    home=os.environ.get('NEDO_HOME','D:/3DApps/humanoit_home/Runtimes/cloth-bake');py=f'{home}/venv/Scripts/python.exe'
    if not os.path.exists(py):
        os.remove(a);old=np.load(b) if os.path.exists(b) else None
        if old is not None and len(old['p'])==len(p): print('NeDO is not installed here, using the saved drape');return old['p'].astype(float)
        sys.exit('NeDO is not installed here: set NEDO_HOME, or run with "nodrape"')
    subprocess.run([py,f'{HERE}/drape.py',a,b],check=True,env={**os.environ,'PYTHONPATH':f'{home}/source'});os.remove(a);return np.load(b)['p'].astype(float)
# ---- collar: stands on the neckline, turns over and lies on the jacket
def border(p,t,near):
    u,c,_=edges_of(t);b=u[(c==1)];b=b[near(p[b].mean(1))];nx={}
    for i,j in b: nx.setdefault(i,[]).append(j);nx.setdefault(j,[]).append(i)
    s=[i for i in nx if len(nx[i])==1];a=min(s,key=lambda i:p[i,0]) if s else next(iter(nx));o=[a];seen={a}
    while True:
        q=[j for j in nx[o[-1]] if j not in seen]
        if not q: return np.array(o)
        o.append(q[0]);seen.add(q[0])
def resample(l,n): s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(l,axis=0),axis=1))];u=np.linspace(0,s[-1],n);return np.stack([np.interp(u,s,l[:,k]) for k in range(3)],-1)
def sheet(X):
    r,c=X.shape[:2];i=np.arange((r-1)*c).reshape(r-1,c)[:,:-1].ravel();return X.reshape(-1,3),np.r_[np.c_[i,i+1,i+c],np.c_[i+1,i+c+1,i+c]]
def collar(p,t):
    l=resample(p[border(p,t,lambda q:np.abs(c_neck(q))<6)],61);l=N.gaussian_filter1d(l,1.5,axis=0,mode='nearest');s=np.linspace(-1,1,61);a=np.abs(s)
    out=unit(np.c_[l[:,0],np.zeros(61),l[:,2]+12]);reach=np.interp(a,[0,.45,.8,.93,1],[32,30,46,58,44]);side_=np.sign(s)*np.interp(a,[0,.7,1],[0,.1,.6])
    d=unit(out+np.c_[side_,-.25*np.ones(61),np.zeros(61)]);rows=[l-out*2+[0,-3,0],l+out*0+[0,7,0],l+out*3+[0,13,0],l+out*8+[0,13,0]]
    q=l+out*9+[0,8,0];n=9
    f=lambda v:j_all(v)-8
    for k in range(n):
        q=project(f,q+d*(reach/n)[:,None]+[0,-3.,0],2);rows.append(q.copy())
    X=np.stack(rows);X=N.gaussian_filter1d(X,.7,axis=0,mode='nearest');X=N.gaussian_filter1d(X,.8,axis=1,mode='nearest');return sheet(X)
# ---- turned-up cuff: a thick rolled band, tilted with the arm
def cuff(s):
    A,B=SLEEVE[-2,:3],SLEEVE[-1,:3];ax=unit(B-A);e1=unit(np.cross(ax,[0,0,1.]));e2=np.cross(ax,e1);th=np.linspace(0,2*np.pi,57);R=[]
    for k,r in((-4,46),(-8,50),(-46+0,53),(-72,54.5),(-77,52),(-74,47.5)): R.append((k,r))
    R=[(6,40),(9,45),(8,50),(2,53),(-30,54.5),(-62,56),(-68,54),(-66,47)]
    X=np.stack([B+ax*k+r*(np.cos(th)[:,None]*e1+1.14*np.sin(th)[:,None]*e2) for k,r in R]);X[...,0]*=s;p,t=sheet(X);return p,(t if s<0 else t[:,[0,2,1]])
# ---- pleated skirt: a straight cone of knife pleats
KY=[1008,1030,1040,1100,1160,1220,1270,1300];skw=table(KY,[126,129,131,156,181,204,221,229],[118,121,122,135,156,177,190,196],[-118,-121,-123,-142,-162,-180,-192,-198],[-2]*8)
def skirt_solid(p): return rings(p,*skw,n=2.1,top=up(1010),bot=up(1290))
PLEATS=20
def skirt():
    per=16;m=PLEATS*per;th=np.arange(m+1)/m*2*np.pi-np.pi+np.pi/PLEATS;ys=np.r_[1010,1012,1036,1038,np.linspace(1044,1296,26)];X=[]
    ph=(np.arange(m+1)%per)/per;saw=np.where(ph<.86,ph/.86,(1-ph)/.14)          # each fold rises slowly and drops back under the next
    for y in ys:
        h=up(y);w,f,b,c=[g(h) for g in skw];d=np.where(np.cos(th)>0,f-c,c-b);v=np.clip((y-1038)/250,0,1);amp=(1.+11*np.clip((y-1100)/190,0,1))*(y>1037);r=(np.abs(np.sin(th)/w)**2.1+np.abs(np.cos(th)/d)**2.1)**(-1/2.1);r=r+amp*(saw-.6)+(3 if y<=1036 else 0)
        X.append(np.stack([r*np.sin(th),h+v**2*(24*np.sin(th)**2+5*(1-saw)),c+r*np.cos(th)],-1))
    return np.stack(X),ph,ys
# ---- forearm and hand: a real thumb and four fingers
def hand_field(p):
    P=ARM[-1,:3];a=chain(p,[[219,up(1010),-57,25],[*P,19.5],[250,up(1112),-53,20]],(1,1,1),4)
    d=unit(np.array([.40,-.9,.02]));pal=P+d*50;q=p-pal;tn=unit(np.array([-.62,-.27,.74]));tn=unit(tn-d*(tn@d));ax=[np.cross(tn,d),-d,tn];q=np.stack([q@v for v in ax],-1);palm=ball(q,(0,0,0),(17,34,30));o=smin(a,palm,14)
    turn=unit(np.array([-.62,-.27,.74]));turn=unit(turn-d*(turn@d))         # the back of the hand looks out and forward
    for i,(z,l,b) in enumerate(((21,43,.03),(7.5,50,.05),(-6.5,47,.07),(-19,37,.10))):
        k=P+d*68+turn*z;m=k+d*l*.55+turn*z*.16;e=m+unit(d+turn*z*.012-np.cross(turn,d)*b*3)*l*.5;o=smin(o,chain(p,[[*k,9.2],[*m,8.4],[*e,6.4]]),3.2)
    k=P+d*30+turn*19;m=k+d*20+turn*17;e=m+d*20+turn*5;return smin(o,chain(p,[[*k,11],[*m,9],[*e,7]]),6)
def hand(s):
    p,t=nets(hand_field,(170,up(1262),-120),(345,up(1003),20),4.);p=even(hand_field,p,t,4)
    if s<0: p=p*[-1,1,1];t=t[:,[0,2,1]]
    return p,t
def shirt_mesh(): p,t=nets(lambda q:np.maximum(torso_body(q),up(1024)-q[...,1]),(-160,up(1040),-150),(160,up(685),150),8.);return p,t
if __name__=='__main__':
    dr='nodrape' not in sys.argv;h=float(os.environ.get('CELL','11'));p,t=jacket(h,dr);print('jacket',len(p),'points');o=dict(jacket=(p,t),collar=collar(p,t),cuffs=[cuff(1),cuff(-1)],shirt=shirt_mesh(),skirt=skirt(),hands=[hand(1),hand(-1)]);pickle.dump(o,open(f'{HERE}/work/wear.pkl','wb'))
