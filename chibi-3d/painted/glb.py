"""parts -> celesia.glb (unlit paint, separate ink hull, real geometry)"""
import numpy as np,pickle,json,struct,io,sys
from PIL import Image
from build import O,G,S,P
L=lambda q:pickle.load(open(f'work/{q}.pkl','rb'))
bufs=[];views=[];acc=[];imgs=[];mats=[];meshes=[];nodes=[]
def blob(b,target=None):
    off=sum(len(x) for x in bufs);b=b+b'\0'*(-len(b)%4);bufs.append(b);views.append(dict(buffer=0,byteOffset=off,byteLength=len(b),**({'target':target} if target else {})));return len(views)-1
def arr(a,t,target=34962):
    a=np.ascontiguousarray(a);v=blob(a.tobytes(),target);d=dict(bufferView=v,componentType={'f':5126,'I':5125}[a.dtype.char if a.dtype.char!='L' else 'I'],count=len(a),type=t)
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
def mesh(name,p,n,uv,f,m):
    a=dict(POSITION=arr(p.astype(np.float32),'VEC3'),NORMAL=arr(n.astype(np.float32),'VEC3'),TEXCOORD_0=arr(uv.astype(np.float32),'VEC2'));meshes.append(dict(name=name,primitives=[dict(attributes=a,indices=arr(f.reshape(-1).astype(np.uint32),'SCALAR',34963),material=m)]));nodes.append(dict(name=name,mesh=len(meshes)-1))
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
            k=len(p);p=np.vstack([p,p.reshape(-1,3)[e*c:(e+1)*c].mean(0)]);nn=np.array([[0,1. if e==0 else -1.,0]]);n=np.vstack([n,nn]);uv=np.vstack([uv,[.5,0 if e==0 else 1]]);g=np.array([[e*c+j,e*c+j+1,k] for j in row]);a=np.cross(p[g[:,1]]-p[g[:,0]],p[g[:,2]]-p[g[:,0]]).sum(0);f=np.vstack([f,g if a@nn[0]>0 else g[:,[0,2,1]]])
    if q['name'] in('Hair back','Arm left','Arm right'):       # close the crown and the shoulder
        k=len(p);p=np.vstack([p,p[:c].mean(0)+[0,.0012,0]]);n=np.vstack([n,[[0,1.,0]]]);uv=np.vstack([uv,[.5,.004]]);h=np.array([[j,j+1,k] for j in range(c-1)]);cr=np.cross(p[h[:,1]]-p[h[:,0]],p[h[:,2]]-p[h[:,0]]).sum(0);f=np.vstack([f,h if cr[1]>0 else h[:,[0,2,1]]])
    mesh(q['name'],p,n,uv,f,mat(q['name'],t,mask=q['mask']))
    if q.get('inner'): mesh(q['name']+' inside',p-n*3*S,-n,uv,f[:,[0,2,1]],mat(q['name']+' inside',t,q['inner'],q['mask']))
    if q['ink']: mesh(q['name']+' ink',p+n*line*S,-n,uv,f[:,[0,2,1]],mat(q['name']+' ink',t if q['mask'] else None,INK if not q['mask'] else (.20,.13,.11),q['mask']))
    return q
Q={k:L(k) for k in('hair','face','body','jacket','al','ar','ll','lr','bow')}
surface(Q['face'],4.2)
for k in('jacket','al','ar','ll','lr'): surface(Q[k])
for q in Q['body']+Q['hair']: surface(q)
# neck
F=Q['face']['X'];ny=np.linspace(596,735,8);th=np.linspace(-np.pi,np.pi,33);X=np.stack([np.sin(th)[None]*31*np.ones((8,1)),np.repeat(ny[:,None],33,1),np.cos(th)[None]*28+4+np.zeros((8,1))],-1);t=np.zeros((64,4,4));t[...,:3]=(253,231,203);t[:34,:,:3]=(228,160,136);t[...,3]=255;surface(dict(name='Neck',X=X,tex=t,mask=False,ink=1))
# bow: its own small cushion, laid on the shirt front
b=Q['bow'];x0,x1,y0,y1=b['box'];sh=Q['body'][0]['X'];c,r=40,40;u,v=np.meshgrid(np.linspace(0,1,c),np.linspace(0,1,r));px=x0+u*(x1-x0);py=y0+v*(y1-y0)
import cv2
d=cv2.remap(b['depth'].astype(np.float32),(u*(b['depth'].shape[1]-1)).astype(np.float32),(v*(b['depth'].shape[0]-1)).astype(np.float32),cv2.INTER_LINEAR);zf=np.interp(py,sh[:,0,1],sh[...,2].max(1));cx=(x0+x1)/2
z=np.maximum(zf,np.interp(y0+.5*(y1-y0),sh[:,0,1],sh[...,2].max(1))-16)+12+d*3.2-((px-cx)/(x1-x0)*2)**2*6;X=np.stack([px-O,py,z],-1);p=W3(X).reshape(-1,3);f=grid(r,c);n=normals(p,f)
if n[:,2].mean()<0: f=f[:,[0,2,1]];n=-n
uv=np.stack([u,v],-1).reshape(-1,2);m=mat('Bow',tex(b['tex']),mask=True);mats[m]['doubleSided']=True;mesh('Bow',p,n,uv,f,m)
B=b''.join(bufs);J=dict(asset=dict(version='2.0',generator='Chibi Studio painted builder'),extensionsUsed=['KHR_materials_unlit'],scene=0,scenes=[dict(nodes=list(range(len(nodes))))],nodes=nodes,meshes=meshes,materials=mats,textures=[dict(source=i,sampler=0) for i in range(len(imgs))],samplers=[dict(magFilter=9729,minFilter=9987,wrapS=33071,wrapT=33071)],images=imgs,accessors=acc,bufferViews=views,buffers=[dict(byteLength=len(B))])
j=json.dumps(J).encode();j+=b' '*(-len(j)%4);open('celesia.glb','wb').write(struct.pack('<4sII',b'glTF',2,28+len(j)+len(B))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(B),b'BIN\0')+B)
print('tris',sum(acc[m['primitives'][0]['indices']]['count']//3 for m in meshes),'MB',round((len(j)+len(B))/1e6,1))
