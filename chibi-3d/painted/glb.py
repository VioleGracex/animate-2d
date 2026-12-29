"""parts -> celesia.glb (unlit paint, separate ink hull, real geometry)"""
import numpy as np,cv2,pickle,json,struct,io,sys
from PIL import Image
from build import O,G,S,P
L=lambda q:pickle.load(open(f'work/{q}.pkl','rb'))
import rig;SKIN={}
bufs=[];views=[];acc=[];imgs=[];mats=[];meshes=[];nodes=[]
def blob(b,target=None):
    off=sum(len(x) for x in bufs);b=b+b'\0'*(-len(b)%4);bufs.append(b);views.append(dict(buffer=0,byteOffset=off,byteLength=len(b),**({'target':target} if target else {})));return len(views)-1
def arr(a,t,target=34962):
    a=np.ascontiguousarray(a);v=blob(a.tobytes(),target);d=dict(bufferView=v,componentType={'f':5126,'I':5125,'B':5121}[a.dtype.char if a.dtype.char!='L' else 'I'],count=len(a),type=t)
    if t=='VEC3': d.update(min=a.min(0).tolist(),max=a.max(0).tolist())
    acc.append(d);return len(acc)-1
def tex(t):
    f=io.BytesIO();Image.fromarray(t.clip(0,255).astype(np.uint8)).save(f,'PNG',compress_level=1);imgs.append(dict(bufferView=blob(f.getvalue()),mimeType='image/png'));return len(imgs)-1
lin=lambda c:[float(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4) for v in c]
def mat(name,t=None,color=(1,1,1),mask=False):
    m=dict(name=name,pbrMetallicRoughness=dict(baseColorFactor=lin(color)+[1.],metallicFactor=0,roughnessFactor=1),extensions={'KHR_materials_unlit':{}})
    if t is not None: m['pbrMetallicRoughness']['baseColorTexture']={'index':t}
    if mask: m.update(alphaMode='MASK',alphaCutoff=.5)
    mats.append(m);return len(mats)-1
def normals(p,f):
    n=np.zeros_like(p);c=np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]]);[np.add.at(n,f[:,k],c) for k in range(3)];return n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12)
def skin(name,p,f):
    """bones for a part, worked out once on the welded mesh; its inside and its ink ask for the same points again"""
    r=np.round(p,2);_,k,i=np.unique(r,axis=0,return_index=True,return_inverse=True);i=i.reshape(-1);o,v=rig.weigh(name,p[k],i[f]);return o[i],v[i]
def mesh(name,p,n,uv,f,m,sk):
    a=dict(POSITION=arr(p.astype(np.float32),'VEC3'),NORMAL=arr(n.astype(np.float32),'VEC3'),TEXCOORD_0=arr(uv.astype(np.float32),'VEC2'),JOINTS_0=arr(sk[0].astype(np.uint8),'VEC4'),WEIGHTS_0=arr(sk[1].astype(np.float32),'VEC4'));meshes.append(dict(name=name,primitives=[dict(attributes=a,indices=arr(f.reshape(-1).astype(np.uint32),'SCALAR',34963),material=m)]));nodes.append(dict(name=name,mesh=len(meshes)-1,skin=0))
W3=lambda X:np.stack([(X[...,0])*S,(G-X[...,1])*S,X[...,2]*S],-1)
INK=(.20,.12,.10)
def grid(r,c): i=np.arange((r-1)*c).reshape(r-1,c)[:,:-1].ravel();return np.concatenate([np.stack([i,i+c,i+1],1),np.stack([i+1,i+c,i+c+1],1)])
def surface(q,line=3.3):
    X=q['X'];r,c=X.shape[:2];p=W3(X).reshape(-1,3);f=grid(r,c);n=normals(p,f);o=n.reshape(r,c,3);o[:,0]=o[:,-1]=(o[:,0]+o[:,-1]);o/=np.maximum(np.linalg.norm(o,axis=-1,keepdims=True),1e-9);n=o.reshape(-1,3)
    open_=np.linalg.norm(X[r//2,0]-X[r//2,-1])>5
    if open_: o=n.reshape(r,c,3).copy();n=n.copy()
    n=o.reshape(-1,3)/np.maximum(np.linalg.norm(o.reshape(-1,3),axis=1,keepdims=True),1e-9);o=n.reshape(r,c,3);ctr=np.stack([np.zeros((r,1)),p.reshape(r,c,3)[...,1].mean(1,keepdims=True),np.zeros((r,1))],-1) if open_ else p.reshape(r,c,3).mean(1,keepdims=True)
    if ((p.reshape(r,c,3)-ctr)*o).sum()<0: f=f[:,[0,2,1]];n=-n
    u,v=np.meshgrid(np.linspace(0,1,c),np.linspace(0,1,r));uv=np.stack([u,v],-1).reshape(-1,2);t=tex(q['tex'] if q['mask'] else q['tex'][...,:3])
    if not q['mask']:       # close both ends
        for e,row in((0,range(c-1)),(r-1,range(c-1))):
            k=len(p);p=np.vstack([p,p.reshape(-1,3)[e*c:(e+1)*c].mean(0)-[0,(2.5*S if q['name']=='Face' and e else 0),0]]);nn=np.array([[0,1. if e==0 else -1.,0]]);n=np.vstack([n,nn]);uv=np.vstack([uv,[.5,0 if e==0 else 1]]);g=np.array([[e*c+j,e*c+j+1,k] for j in row]);a=np.cross(p[g[:,1]]-p[g[:,0]],p[g[:,2]]-p[g[:,0]]).sum(0);f=np.vstack([f,g if a@nn[0]>0 else g[:,[0,2,1]]])
    if q['name'] in('Hair back','Arm left','Arm right'):       # close the crown and the shoulder
        k=len(p);p=np.vstack([p,p[:c].mean(0)+[0,.0012,0]]);n=np.vstack([n,[[0,1.,0]]]);uv=np.vstack([uv,[.5,.004]]);h=np.array([[j,j+1,k] for j in range(c-1)]);cr=np.cross(p[h[:,1]]-p[h[:,0]],p[h[:,2]]-p[h[:,0]]).sum(0);f=np.vstack([f,h if cr[1]>0 else h[:,[0,2,1]]])
    if q['name']=='Face':       # the chin's ink goes round underneath, not only forwards
        k=np.clip((p[:,1]/S-(G-691)),0,None);n=n-np.array([0,1.,0])*(np.exp(-k/9)*1.4)[:,None];n/=np.linalg.norm(n,axis=1,keepdims=True)
    sk=skin(q['name'],p/S,f);mesh(q['name'],p,n,uv,f,mat(q['name'],t,mask=q['mask']),sk)
    if q.get('inner'): mesh(q['name']+' inside',p-n*3*S,-n,uv,f[:,[0,2,1]],mat(q['name']+' inside',t,q['inner'],q['mask']),sk)
    if q['ink']:
        if q['mask']: a=cv2.erode(q['tex'][...,3],np.ones((2*int(len(q['tex'])/110)+1,)*2,np.uint8),borderValue=255);h=np.zeros((len(a)//4,a.shape[1]//4,4));h[...,:3]=255;h[...,3]=cv2.resize(a,h.shape[1::-1],interpolation=cv2.INTER_AREA);t=tex(h)      # no shell at the tips
        mesh(q['name']+' ink',p+n*line*S,-n,uv,f[:,[0,2,1]],mat(q['name']+' ink',t if q['mask'] else None,INK if not q['mask'] else (.20,.13,.11),q['mask']),sk)
    return q
def solid(q,line=3.):
    """a finished mesh from wearpaint.py; a cloth sheet gets its inside and a rim here"""
    w=lambda v:v*S;p,f,n,uv=q['p'],q['t'],q['n'],q['uv'];d=q.get('thick',0)
    if d<0 or np.einsum('ij,ij',np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]]),n[f[:,0]])<0: f=f[:,[0,2,1]]
    t=tex(q['tex']);sk=skin(q['name'],p,f);mesh(q['name'],w(p),n,uv,f,mat(q['name'],t),sk)
    if d:
        r=np.round(p,2);_,k,i=np.unique(r,axis=0,return_index=True,return_inverse=True);i=i.reshape(-1);g=i[f];pw,nw=p[k],n[k];e=np.concatenate([g[:,[0,1]],g[:,[1,2]],g[:,[2,0]]]);_,v,c=np.unique(np.sort(e,1),axis=0,return_inverse=True,return_counts=True);b=e[c[v.reshape(-1)]==1];m=len(pw);s2=tuple(np.r_[v[k],v[k]] for v in sk)
        P2=np.r_[pw,pw-nw*d];F2=np.r_[g[:,[0,2,1]]+m,np.c_[b[:,1],b[:,0],b[:,0]+m],np.c_[b[:,1],b[:,0]+m,b[:,1]+m]];mesh(q['name']+' inside',w(P2),np.r_[nw,-nw],np.zeros((2*m,2)),F2,mat(q['name']+' inside',None,q['inner']),s2)
        H=np.r_[pw+nw*line,pw-nw*(d+line)];ed=np.zeros_like(pw);cn=np.zeros(m)        # ink goes round the rim too
        for x,y in((0,1),(1,0)): np.add.at(cn,b[:,x],1)
        F3=np.r_[g[:,[0,2,1]],np.c_[b[:,0],b[:,1],b[:,0]+m],np.c_[b[:,1],b[:,1]+m,b[:,0]+m]]
        out_=np.zeros_like(pw);tan=pw[b[:,1]]-pw[b[:,0]];o=np.cross(tan,nw[b[:,0]]);o/=np.maximum(np.linalg.norm(o,axis=1,keepdims=True),1e-9);np.add.at(out_,b[:,0],o);np.add.at(out_,b[:,1],o);out_/=np.maximum(np.linalg.norm(out_,axis=1,keepdims=True),1e-9);H=H+np.r_[out_,out_]*line*(np.r_[cn,cn]>0)[:,None]
        mesh(q['name']+' ink',w(H),np.r_[-nw,nw],np.zeros((2*m,2)),F3,mat(q['name']+' ink',None,INK),s2)
    else: mesh(q['name']+' ink',w(p+n*line),-n,uv,f[:,[0,2,1]],mat(q['name']+' ink',None,INK),sk)
Q={k:L(k) for k in('hair','face','ll','lr','bow')}
surface(Q['face'],4.2)
for k in('ll','lr'): surface(Q[k])
for q in Q['hair']: surface(q)
for q in L('wearpaint'): solid(q)
# neck
F=Q['face']['X'];ny=np.linspace(596,735,8);th=np.linspace(-np.pi,np.pi,33);X=np.stack([np.sin(th)[None]*31*np.ones((8,1)),np.repeat(ny[:,None],33,1),np.cos(th)[None]*28+4+np.zeros((8,1))],-1);t=np.zeros((64,4,4));g_=np.clip((np.linspace(596,735,64)-648)/50,0,1)[:,None,None];t[...,:3]=np.array([229,163,141.])*g_+np.array([238,186,162.])*(1-g_);t[...,3]=255;surface(dict(name='Neck',X=X,tex=t,mask=False,ink=1))
# bow: its own small cushion, laid on the shirt front
b=Q['bow'];x0,x1,y0,y1=b['box'];sh=next(q for q in L('wearpaint') if q['name']=='Shirt')['p'];c,r=40,40;u,v=np.meshgrid(np.linspace(0,1,c),np.linspace(0,1,r));px=x0+u*(x1-x0);py=y0+v*(y1-y0)
import cv2
d=cv2.remap(b['depth'].astype(np.float32),(u*(b['depth'].shape[1]-1)).astype(np.float32),(v*(b['depth'].shape[0]-1)).astype(np.float32),cv2.INTER_LINEAR);ry=np.arange(690,1000,10.);rz=np.array([sh[np.abs(G-sh[:,1]-v)<9][:,2].max() for v in ry]);zf=np.interp(py,ry,rz);cx=(x0+x1)/2
z=zf+8+d*3.2-((px-cx)/(x1-x0)*2)**2*6;X=np.stack([px-O,py,z],-1);p=W3(X).reshape(-1,3);f=grid(r,c);n=normals(p,f)
if n[:,2].mean()<0: f=f[:,[0,2,1]];n=-n
uv=np.stack([u,v],-1).reshape(-1,2);bt=cv2.resize(b['tex'].astype(np.float32),None,fx=4,fy=4,interpolation=cv2.INTER_CUBIC);bt[...,3]=cv2.GaussianBlur(bt[...,3],(0,0),6);m=mat('Bow',tex(bt),mask=True);mats[m]['doubleSided']=True;mesh('Bow',p,n,uv,f,m,skin('Bow',p/S,f))
# skeleton: the bones come first in the node list
PJ=np.stack([j[2] for j in rig.J])*S;ib=np.tile(np.eye(4,dtype=np.float32),(len(PJ),1,1));ib[:,3,:3]=-PJ;ibv=arr(ib.reshape(-1,16),'MAT4',None);bones=[dict(name=j[0],translation=(PJ[i]-(PJ[j[1]] if j[1] is not None else 0)).tolist()) for i,j in enumerate(rig.J)]
for i,j in enumerate(rig.J):
    if j[1] is not None: bones[j[1]].setdefault('children',[]).append(i)
nb=len(bones);roots=list(range(nb+1,nb+1+len(nodes)));nodes=bones+[dict(name='Armature',children=[0])]+nodes
B=b''.join(bufs);J=dict(asset=dict(version='2.0',generator='Chibi Studio painted builder'),extensionsUsed=['KHR_materials_unlit'],scene=0,scenes=[dict(nodes=[nb]+roots)],nodes=nodes,skins=[dict(joints=list(range(nb)),inverseBindMatrices=ibv,skeleton=0)],meshes=meshes,materials=mats,textures=[dict(source=i,sampler=0) for i in range(len(imgs))],samplers=[dict(magFilter=9729,minFilter=9987,wrapS=33071,wrapT=33071)],images=imgs,accessors=acc,bufferViews=views,buffers=[dict(byteLength=len(B))])
j=json.dumps(J).encode();j+=b' '*(-len(j)%4);open('celesia.glb','wb').write(struct.pack('<4sII',b'glTF',2,28+len(j)+len(B))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(B),b'BIN\0')+B)
print('tris',sum(acc[m['primitives'][0]['indices']]['count']//3 for m in meshes),'MB',round((len(j)+len(B))/1e6,1))
