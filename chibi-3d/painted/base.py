"""Chibi base bodies with a skeleton: python base.py [female male child]  ->  ../base/chibi_NAME.glb
Plain bodies (blank face, grey body suit) that characters and clothes are built on. Same units and pose as Celesia."""
import numpy as np,sys,os,json,struct,io
from PIL import Image
from sdf import *
HERE=os.path.dirname(os.path.abspath(__file__));SC=1/1552.5
HY=[194,206,232,275,340,420,480,520,550,580,605,630,650,668,681,691]
HEAD=dict(w=[14,58,104,146,176,183,184,183,179,169,155,134,108,76,42,5],f=[8,52,98,138,163,168,163,161,161,159,152,139,128,113,99,86],m=[-22,-20,-18,-15,-12,-10,-8,-6,-4,0,6,14,24,34,42,48],b=[-52,-104,-150,-190,-214,-220,-214,-203,-187,-163,-137,-106,-76,-46,-18,10])
TY=[690,715,740,770,810,850,900,950,1000,1050,1110,1160,1200,1228]
KIND=dict(
 female=dict(torso=([46,74,104,118,121,121,117,111,113,124,135,131,108,62],[34,52,68,82,98,115,117,107,104,106,108,100,80,48],[-66,-78,-86,-92,-100,-104,-102,-98,-102,-112,-122,-116,-92,-58]),arm=1.,armx=0,leg=1.,legx=84,jaw=1.,neck=1.,hand=1.,body=1.,head=1.),
 male=dict(torso=([54,92,126,138,139,135,130,125,122,124,126,121,100,58],[36,56,76,92,102,104,101,97,95,96,97,92,76,46],[-70,-84,-94,-100,-106,-108,-104,-100,-100,-104,-108,-104,-86,-56]),arm=1.13,armx=14,leg=1.06,legx=82,jaw=1.05,neck=1.2,hand=1.1,body=1.,head=1.),
 child=dict(torso=([44,70,98,110,113,114,115,116,117,119,121,116,96,56],[34,50,64,76,88,96,103,107,107,104,99,92,74,44],[-62,-72,-80,-85,-90,-93,-93,-93,-95,-99,-103,-98,-80,-52]),arm=.98,armx=-6,leg=1.,legx=78,jaw=.98,neck=.92,hand=.95,body=.80,head=.97))
def smooth_line(P,n=26):
    from scipy.interpolate import PchipInterpolator as I
    P=np.asarray(P,float);u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P[:,:3],axis=0),axis=1))];return I(u,P)(np.linspace(0,u[-1],n))
class Body:
    def __init__(s,k):
        q=KIND[k];s.q=q;s.t=table(TY,*q['torso'],[-8]*14);w=np.array(HEAD['w'],float);y=np.array(HY);w*=np.where(y>560,1+(q['jaw']-1)*np.clip((y-560)/60,0,1),1);s.h=table(HY,w,HEAD['f'],HEAD['b'],HEAD['m']);s.n=table([194,480,560,610,660,691],[2,2.2,2.25,2.4,2.15,2.])[0]
        a,x=q['arm'],q['armx'];s.arm=np.array([[118+x,up(780),-34,36*a],[160+x,up(872),-44,31*a],[192+x,up(955),-50,28.5*a],[222+x,up(1040),-50,24.5*a],[242+x,up(1094),-48,20*a]])
        L,X=q['leg'],q['legx'];s.leg=np.array([[X-4,up(1180),-6,58*L],[X,up(1300),-1,56*L],[X-1,up(1392),2,48*L],[X,up(1420),0,46.5*L],[X,up(1490),-13,45*L],[X,up(1590),-26,33*L],[X,up(1650),-28,31*L]])
        s.k=q['body'];s.hk=q['head'];s.neck=up(700)*s.k-up(700)*s.hk          # the head sits on the shorter body
    def hand(s,p):
        a=s.arm[-1];P=a[:3];g=s.q['hand'];d=unit(np.array([.40,-.9,.04]));tn=unit(np.array([-.45,-.2,.87]));tn=unit(tn-d*(tn@d));ax=[np.cross(tn,d),-d,tn];q=np.stack([(p-P-d*48*g)@v for v in ax],-1);o=ball(q,(0,0,0),np.array([17,33,29])*g);J=[]
        for z,l,b in((20,44,.02),(7,50,.04),(-7,47,.05),(-19,38,.08)):
            k=P+(d*67+tn*z)*g;m=k+(d*l*.52+tn*z*.10)*g;e=m+unit(d-np.cross(tn,d)*b*3)*l*.48*g;o=smin(o,chain(p,[[*k,9.4*g],[*m,8.6*g],[*e,6.8*g]]),3.);J.append((k,m,e))
        k=P+(d*26+tn*18)*g;m=k+(d*21+tn*17)*g;e=m+(d*20+tn*4)*g;J.append((k,m,e));s.fingers=J;return smin(o,chain(p,[[*k,11*g],[*m,9.4*g],[*e,7.4*g]]),6)
    def low(s,p):
        p=p/s.k;m=np.stack([np.abs(p[...,0]),p[...,1],p[...,2]],-1);t=rings(p,*s.t,n=2.25,top=up(691),bot=up(1230));a=smin(chain(m,smooth_line(s.arm,16),(1,1,1.06),0),s.hand(m),9);o=smin(t,a,16)
        X=s.q['legx'];leg=chain(m,smooth_line(s.leg),(1,1,1.06),0);foot=chain(m,smooth_line([[X,up(1679),-32,30],[X+3,up(1674),8,34],[X+7,up(1682),56,29]],9),(1.14,1,1),0);foot=np.maximum(foot,2-m[...,1]);o=smin(o,smin(leg,foot,16),20)
        return smin(o,chain(p,[[0,up(735),-22,42*s.q['neck']],[0,up(640),2,32*s.q['neck']]]),20)*s.k
    def head(s,p):
        q=np.stack([p[...,0],(p[...,1]-up(700)*s.k)+up(700)*s.hk,p[...,2]],-1)/s.hk;y=1710-q[...,1];o=rings(q,*s.h,n=s.n,top=up(194),bot=up(691));a=np.abs(q[...,0]);fr=q[...,2]>0
        o=o-fr*(17*np.exp(-(q[...,0]/13)**2)*np.exp(-((y-560)/np.where(y<560,24,14))**2)+3*np.exp(-(q[...,0]/28)**2)*np.exp(-((y-622)/10)**2)-5*np.exp(-((a-88)/42)**2)*np.exp(-((y-515)/34)**2)+3*np.exp(-((a-92)/38)**2)*np.exp(-((y-588)/28)**2))
        m=np.stack([a,q[...,1],q[...,2]],-1);ear=ball(m,(188,up(545),-22),(15,34,23));ear=np.maximum(ear,-ball(m,(201,up(545),-14),(9,22,13)));return smin(o,ear,7)*s.hk
    def __call__(s,p): return smin(s.low(p),s.head(p),9)
    def joints(s):
        k=s.k;v=lambda x,y,z:np.array([x,up(y),z],float)*k;hd=np.array([0,up(668)*s.hk+s.neck,-8.]);tp=np.array([0,up(194)*s.hk+s.neck,-20.]);s.hand(np.zeros((1,3)));a=s.arm[:,:3]*k;L=s.leg[:,:3]*k;X=s.q['legx'];d=unit(np.array([.40,-.9,.04]))
        J=[('hips',None,v(0,1120,-6),v(0,1040,-6)),('spine',0,v(0,1040,-6),v(0,930,-6)),('chest',1,v(0,930,-6),v(0,735,-14)),('neck',2,v(0,735,-16),hd),('head',3,hd,tp)]
        for n,g in(('left',1),('right',-1)):
            m=np.array([g,1,1.]);i=len(J);J+=[(n+'Shoulder',2,v(28,752,-22)*m,a[0]*m),(n+'UpperArm',i,a[0]*m,a[2]*m*[1,1,1]),(n+'LowerArm',i+1,a[2]*m,a[4]*m),(n+'Hand',i+2,a[4]*m,(a[4]+d*66*k*s.q['hand'])*m)]
            for f,(p0,p1,p2) in zip(('Index','Middle','Ring','Little','Thumb'),s.fingers): c=len(J);J+=[(n+f+'Proximal',i+3,p0*k*m,p1*k*m),(n+f+'Distal',c,p1*k*m,p2*k*m)]
            i=len(J);J+=[(n+'UpperLeg',0,v(X-6,1170,-4)*m,L[3]*m),(n+'LowerLeg',i,L[3]*m,v(X,1640,-28)*m),(n+'Foot',i+1,v(X,1640,-28)*m,v(X+3,1690,22)*m),(n+'Toes',i+2,v(X+3,1690,22)*m,v(X+6,1690,66)*m)]
        return J
def weights(p,t,J,B,arm=None):
    """nearest bones, softened along the skin; left and right never mix, the head is stiff"""
    D=[];w=[]
    for n,_,a,b in J:
        d=b-a;u=np.clip(((p-a)@d)/(d@d),0,1);e=np.linalg.norm(p-a-u[:,None]*d,axis=1)
        if n.startswith('left'): e=e+np.where(p[:,0]<0,1e3,0)
        if n.startswith('right'): e=e+np.where(p[:,0]>0,1e3,0)
        r={'hips':95,'spine':95,'chest':95,'head':190}.get(n,0);r=r or (45 if 'UpperLeg' in n else 38 if 'LowerLeg' in n else 26 if 'Foot' in n or 'Toes' in n else 32 if 'Arm' in n else 40 if 'Shoulder' in n else 24 if n.endswith('Hand') else 30 if n=='neck' else 8);D.append(e-r)
    D=np.stack(D,1);names=[j[0] for j in J];ix=names.index;chin=J[ix('head')][2][1]
    m=np.stack([np.abs(p[:,0]),p[:,1],p[:,2]],-1)/B.k;fa=np.minimum(chain(m,smooth_line(B.arm,16),(1,1,1.06)),B.hand(m));ft=rings(m,*B.t,n=2.25);arm=(fa<ft)&(m[:,0]>B.arm[0,0]-14) if arm is None else arm
    fing_=('Index','Middle','Ring','Little','Thumb');hip=J[ix('leftUpperLeg')][2][1]
    for i,n in enumerate(names):
        if 'Arm' in n or 'Hand' in n or any(f in n for f in fing_): D[:,i]+=np.where(arm,0,500)
        elif 'Shoulder' in n: D[:,i]+=np.where(~arm&(np.abs(p[:,0])>40)&(p[:,1]>J[ix('leftUpperArm')][2][1]-30),0,500)
        else: D[:,i]+=np.where(arm,500,0)
        if 'Leg' in n: D[:,i]+=np.where(p[:,1]>hip+14,500,0)
    W=np.zeros_like(D);W[np.arange(len(p)),D.argmin(1)]=1;hd=p[:,1]>chin+26;W[hd]=0;W[hd,ix('head')]=1
    u,_,_=edges_of(t);n=np.maximum(np.bincount(u.ravel(),minlength=len(p)),1).astype(float);from scipy.sparse import coo_matrix;A=coo_matrix((np.ones(2*len(u)),(np.r_[u[:,0],u[:,1]],np.r_[u[:,1],u[:,0]])),(len(p),)*2).tocsr()
    fing=np.zeros(len(p),bool);fing=W[:,[i for i,q in enumerate(names) if any(f in q for f in('Index','Middle','Ring','Little','Thumb'))]].sum(1)>0
    for k in range(26):
        S=A@W;q=.5*W+.5*S/n[:,None]
        if k>5: q[fing]=W[fing]          # fingers are thin: a short blend is enough
        q[hd&(p[:,1]>chin+60)]=W[hd&(p[:,1]>chin+60)];W=q
    o=np.argsort(-W,1)[:,:4];v=np.take_along_axis(W,o,1);v/=v.sum(1,keepdims=True);return o,v
def pose(p,J,o,v,turn):
    """turn: {bone: (axis, degrees)} about each joint, for checking"""
    M=[]
    for n,q,a,_ in J:
        T=np.eye(4)
        if n in turn:
            x,g=turn[n];x=unit(np.asarray(x,float));g=np.radians(g);K=np.array([[0,-x[2],x[1]],[x[2],0,-x[0]],[-x[1],x[0],0]]);R=np.eye(3)+np.sin(g)*K+(1-np.cos(g))*K@K;T[:3,:3]=R;T[:3,3]=a-R@a
        M.append((M[q] if q is not None else np.eye(4))@T)
    M=np.stack(M);h=np.c_[p,np.ones(len(p))];return sum(v[:,i:i+1]*np.einsum('nij,nj->ni',M[o[:,i]],h)[:,:3] for i in range(4))
SKIN,SHADE,SUIT=np.array([253,231,203.]),np.array([238,190,165.]),np.array([168,174,186.])
def colour(B,p,n):
    q=p/B.k;y=1710-q[:,1];g=np.clip(1-B(p+n*10)/10,0,1);low=np.clip(-n[:,1],0,1)*.45;w=np.clip(g*1.2+low,0,1)[:,None];c=SKIN*(1-w)+SHADE*w
    m=np.stack([np.abs(q[:,0]),q[:,1],q[:,2]],-1);arm=rings(m,*B.t,n=2.25)-np.minimum(chain(m,smooth_line(B.arm,16),(1,1,1.06)),B.hand(m));neck=y-722-np.abs(q[:,2]+20)*.05-6*(q[:,2]>0);leg=1262-y;d=np.minimum(np.minimum(-arm-2,neck),leg);s=np.clip(d/1.5+.5,0,1)[:,None];ln=np.exp(-((d-7)/1.6)**2)[:,None]*.35;return c*(1-s)+(SUIT*(1-w*.28)*(1-ln))*s
def write(path,name,p,n,uv,t,tex,J,o,v,m):
    buf=[];V=[];A=[];off=0
    def add(a,c,ty,tg=None,mm=False):
        nonlocal off
        b=np.ascontiguousarray(a).tobytes();l=len(b);b+=b'\0'*(-l%4);buf.append(b);V.append(dict(buffer=0,byteOffset=off,byteLength=l,**({'target':tg} if tg else {})));off+=len(b)
        if c is None: return len(V)-1
        d=dict(bufferView=len(V)-1,componentType=c,count=len(a),type=ty)
        if mm: d.update(min=a.min(0).tolist(),max=a.max(0).tolist())
        A.append(d);return len(A)-1
    f=np.float32;at=dict(POSITION=add((p*SC).astype(f),5126,'VEC3',34962,True),NORMAL=add(n.astype(f),5126,'VEC3',34962),TEXCOORD_0=add(uv.astype(f),5126,'VEC2',34962),JOINTS_0=add(o[m].astype(np.uint8),5121,'VEC4',34962),WEIGHTS_0=add(v[m].astype(f),5126,'VEC4',34962));ind=add(t.reshape(-1).astype(np.uint32),5125,'SCALAR',34963)
    P=np.stack([j[2] for j in J])*SC;ib=np.tile(np.eye(4,dtype=f),(len(J),1,1));ib[:,3,:3]=-P;ibm=add(ib,5126,'MAT4');q=io.BytesIO();Image.fromarray(tex).save(q,'PNG');im=add(np.frombuffer(q.getvalue(),np.uint8),None,None)
    N_=[dict(name=j[0],translation=(P[i]-(P[j[1]] if j[1] is not None else 0)).tolist()) for i,j in enumerate(J)]
    for i,j in enumerate(J):
        if j[1] is not None: N_[j[1]].setdefault('children',[]).append(i)
    k=len(J);N_+=[dict(name=name,mesh=0,skin=0),dict(name='Armature',children=[0])];G_=dict(asset=dict(version='2.0',generator='Chibi Studio base bodies'),scene=0,scenes=[dict(nodes=[k,k+1])],nodes=N_,skins=[dict(joints=list(range(k)),inverseBindMatrices=ibm,skeleton=0)],meshes=[dict(name=name,primitives=[dict(attributes=at,indices=ind,material=0)])],materials=[dict(name='Skin and suit',pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),metallicFactor=0,roughnessFactor=.85))],textures=[dict(source=0,sampler=0)],samplers=[dict(magFilter=9729,minFilter=9987)],images=[dict(bufferView=im,mimeType='image/png')],accessors=A,bufferViews=V,buffers=[dict(byteLength=off)])
    j=json.dumps(G_).encode();j+=b' '*(-len(j)%4);b=b''.join(buf);open(path,'wb').write(struct.pack('<4sII',b'glTF',2,28+len(j)+len(b))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(b),b'BIN\0')+b)
def build(k):
    import wearpaint as WP
    B=Body(k);p,t=nets(B,(-345,-6,-235),(345,1545,190),float(os.environ.get('CELL','8')));p=even(B,p,t,5);J=B.joints();o,v=weights(p,t,J,B);q,i,uv,n,ok,pos,nn,m=WP.flat(p,t,2048);im=np.zeros((2048,2048,3));im[ok]=colour(B,pos,nn);tex=WP.fill(im,ok).clip(0,255).astype(np.uint8)
    os.makedirs(f'{HERE}/../base',exist_ok=True);write(f'{HERE}/../base/chibi_{k}.glb',f'chibi_{k}',q,n,uv,i,tex,J,o,v,m);np.savez(f'{HERE}/work/base_{k}.npz',p=p,t=t,o=o,v=v);print(k,len(p),'points',len(t),'triangles',len(J),'bones',flush=True)
if __name__=='__main__':
    from multiprocessing import Pool
    w=sys.argv[1:] or list(KIND)
    with Pool(min(3,len(w))) as P_: P_.map(build,w)
