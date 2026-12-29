"""celesia.glb -> celesia_light.glb, the game version: python light.py
Same skeleton and look. Fewer triangles, two packed textures, four materials. Inside and ink are rebuilt on the light shapes."""
import numpy as np,cv2,json,struct,io,os,subprocess,sys
from PIL import Image
S=1/1552.5;HERE=os.path.dirname(os.path.abspath(__file__));K=float(os.environ.get('KEEP','1'))
b=open(f'{HERE}/celesia.glb','rb').read();n=struct.unpack('<I',b[12:16])[0];j=json.loads(b[20:20+n]);bn=b[28+n:]
T={5126:np.float32,5125:np.uint32,5121:np.uint8};C=dict(SCALAR=1,VEC2=2,VEC3=3,VEC4=4,MAT4=16)
def acc(i): a=j['accessors'][i];return np.frombuffer(bn,T[a['componentType']],a['count']*C[a['type']],j['bufferViews'][a['bufferView']]['byteOffset']).reshape(a['count'],-1)
def image(i): v=j['bufferViews'][j['images'][i]['bufferView']];return np.asarray(Image.open(io.BytesIO(bn[v['byteOffset']:v['byteOffset']+v['byteLength']])).convert('RGBA'))
M={m['name']:m['primitives'][0] for m in j['meshes']};mt=lambda k:j['materials'][M[k]['material']]['pbrMetallicRoughness'];timg=lambda k:image(mt(k)['baseColorTexture']['index'])
srgb=lambda c:np.array([255*(12.92*v if v<=.0031308 else 1.055*v**(1/2.4)-.055) for v in c[:3]])
# triangles to keep; box in the packed texture (x, y, width, height)
PAINT={'Face':(3200,(0,0,1536,768)),'Leg left':(650,(1536,0,512,512)),'Leg right':(650,(1280,768,512,512)),'Hand l':(460,(1536,512,256,256)),'Hand r':(460,(1792,512,256,256)),'Jacket':(1900,(0,768,1280,1280)),
 'Cuff l':(200,(1792,768,256,256)),'Cuff r':(200,(1792,1024,256,256)),'Collar':(360,(1280,1920,256,128)),'Shirt':(800,(1280,1280,640,640)),'Skirt':(1700,(1928,1280,64,512)),'Neck':(90,(2000,1280,16,64))}
HAIR={'Hair back':(1500,(0,0,2048,1024)),'Hair front':(1600,(0,1024,1536,1024)),'Bow':(240,(1536,1024,512,512))}
THICK={'Jacket':5.,'Collar':4.,'Skirt':3.};LINE={'Face':4.2,'Leg left':3.3,'Leg right':3.3,'Neck':3.3,'Hair back':3.3,'Hair front':3.3}
P={}
for k in[*PAINT,*HAIR]: a=M[k]['attributes'];P[k]=dict(p=acc(a['POSITION']),n=acc(a['NORMAL']),u=acc(a['TEXCOORD_0']),o=acc(a['JOINTS_0']),w=acc(a['WEIGHTS_0']),f=acc(M[k]['indices']).reshape(-1,3))
work=f'{HERE}/work/light';req={}
for k,q in P.items():
    nb=len(j['skins'][0]['joints']);W=np.zeros((len(q['p']),nb));np.put_along_axis(W,q['o'].astype(int),q['w'],1);big=np.argsort(-W.sum(0))[:6]          # shapes stay finer where the bones change over
    A=np.c_[q['n'],q['u'],W[:,big]];req[k]=dict(p=q['p'].reshape(-1).tolist(),a=A.reshape(-1).tolist(),w=[.35]*3+[.25]*2+[.15]*6,f=q['f'].reshape(-1).tolist(),target=int((PAINT|HAIR)[k][0]*K),error=.08)
json.dump(req,open(work+'_in.json','w'));subprocess.run(['node',f'{HERE}/simplify.mjs',work+'_in.json',work+'_out.json'],check=True);R=json.load(open(work+'_out.json'));os.remove(work+'_in.json');os.remove(work+'_out.json')
for k,q in P.items():
    f=np.array(R[k]['f']).reshape(-1,3);v,i=np.unique(f,return_inverse=True)
    for c in 'pnuow': q[c]=q[c][v]
    q['f']=i.reshape(-1,3)
# ---- packed textures
def pack(boxes,size,get,cut=False):
    im=np.zeros((*size[::-1],4),np.uint8);im[...,3]=0 if cut else 255
    for k,(_,(x,y,w,h)) in boxes.items():
        t=get(k)
        if t is None: continue
        g=2 if min(w,h)<100 else 4;r=cv2.resize(t,(w-2*g,h-2*g),interpolation=cv2.INTER_AREA);im[y:y+h,x:x+w]=cv2.copyMakeBorder(r,g,g,g,g,cv2.BORDER_REPLICATE);q=P[k];q['uv']=(np.array([x+g,y+g])+q['u'].clip(0,1)*[w-2*g,h-2*g])/size
    return im
tex=pack(PAINT,(2048,2048),timg);sw={}
for i,(k,c) in enumerate([('ink',mt('Face ink')['baseColorFactor'])]+[(k,mt(k+' inside')['baseColorFactor']) for k in THICK]): y=1380+i*40;tex[y:y+32,2000:2032,:3]=srgb(c).round();sw[k]=np.array([2016,y+16])/2048
hair=pack(HAIR,(2048,2048),timg,True);keep={k:P[k]['uv'] for k in HAIR};shade=np.zeros((2048,2048,4),np.uint8);shade=pack({k:HAIR[k] for k in('Hair back','Hair front')},(2048,2048),lambda k:timg(k+' ink'),True);shade=cv2.resize(shade,(512,512),interpolation=cv2.INTER_AREA);shade[...,:3]=255
for k,v in keep.items(): P[k]['uv']=v
# ---- shapes, collected per material
G={k:[] for k in('Paint','Hair','Hair inside','Hair ink')}
def add(g,p,n,uv,f,o,w): G[g].append((p,n,np.broadcast_to(uv,(len(p),2)),f,o,w))
rev=lambda f:f[:,[0,2,1]]
for k,q in P.items():
    p,nn,f,o,w,uv=q['p'],q['n'],q['f'],q['o'],q['w'],q['uv'];l=LINE.get(k,3.)*S
    if k in HAIR:
        add('Hair',p,nn,uv,f,o,w);add('Hair inside',p-nn*(3*S if k!='Bow' else 0),-nn,uv,rev(f),o,w)
        if k!='Bow': add('Hair ink',p+nn*l,-nn,uv,rev(f),o,w)
        continue
    add('Paint',p,nn,uv,f,o,w)
    _,a,i=np.unique(np.round(p/S,2),axis=0,return_index=True,return_inverse=True);g=i.reshape(-1)[f];g=g[(g[:,0]!=g[:,1])&(g[:,1]!=g[:,2])&(g[:,0]!=g[:,2])];pw,nw,ow,ww=p[a],nn[a],o[a],w[a]
    if k not in THICK: add('Paint',pw+nw*l,-nw,sw['ink'],rev(g),ow,ww);continue
    d=THICK[k]*S;m=len(pw);e=np.concatenate([g[:,[0,1]],g[:,[1,2]],g[:,[2,0]]]);_,v,c=np.unique(np.sort(e,1),axis=0,return_inverse=True,return_counts=True);r=e[c[v.reshape(-1)]==1];two=lambda x:np.r_[x,x]
    add('Paint',np.r_[pw,pw-nw*d],np.r_[nw,-nw],sw[k],np.r_[rev(g)+m,np.c_[r[:,1],r[:,0],r[:,0]+m],np.c_[r[:,1],r[:,0]+m,r[:,1]+m]],two(ow),two(ww))
    out=np.zeros_like(pw);x=np.cross(pw[r[:,1]]-pw[r[:,0]],nw[r[:,0]]);x/=np.maximum(np.linalg.norm(x,axis=1,keepdims=True),1e-9);np.add.at(out,r[:,0],x);np.add.at(out,r[:,1],x);out/=np.maximum(np.linalg.norm(out,axis=1,keepdims=True),1e-9)
    add('Paint',np.r_[pw+nw*l,pw-nw*(d+l)]+two(out)*l,np.r_[-nw,nw],sw['ink'],np.r_[rev(g),np.c_[r[:,0],r[:,1],r[:,0]+m],np.c_[r[:,1],r[:,1]+m,r[:,0]+m]],two(ow),two(ww))
# ---- write
buf=[];V=[];A=[];off=0
def put(a,c=None,ty=None,tg=None,mm=False):
    global off
    a=np.ascontiguousarray(a);d=a.tobytes();V.append(dict(buffer=0,byteOffset=off,byteLength=len(d),**({'target':tg} if tg else {})));d+=b'\0'*(-len(d)%4);buf.append(d);off+=len(d)
    if c is None: return len(V)-1
    q=dict(bufferView=len(V)-1,componentType=c,count=len(a),type=ty)
    if mm: q.update(min=a.min(0).tolist(),max=a.max(0).tolist())
    A.append(q);return len(A)-1
def png(im): f=io.BytesIO();Image.fromarray(im).save(f,'PNG',optimize=True);return dict(bufferView=put(np.frombuffer(f.getvalue(),np.uint8)),mimeType='image/png')
images=[png(tex[...,:3]),png(hair),png(shade)];lin=lambda c:[float(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4) for v in c]
def mat(name,t,c=(1,1,1),cut=True): return dict(name=name,pbrMetallicRoughness=dict(baseColorFactor=lin(c)+[1.],baseColorTexture=dict(index=t),metallicFactor=0,roughnessFactor=1),extensions={'KHR_materials_unlit':{}},**(dict(alphaMode='MASK',alphaCutoff=.5) if cut else {}))
mats=[mat('Paint',0,cut=False),mat('Hair',1),mat('Hair inside',1,(.83,.74,.69)),mat('Hair ink',2,(.20,.13,.11))]
bones=len(j['skins'][0]['joints']);nodes=j['nodes'][:bones+1];meshes=[];tot=0;pts=0
for i,(k,L) in enumerate(G.items()):
    o=np.cumsum([0]+[len(x[0]) for x in L]);cat=lambda c:np.concatenate([x[c] for x in L]);f=np.concatenate([x[3]+o[z] for z,x in enumerate(L)]);tot+=len(f);pts+=o[-1];w=cat(5).astype(np.float32);w/=w.sum(1,keepdims=True);t=np.uint16 if o[-1]<65536 else np.uint32
    meshes.append(dict(name=k,primitives=[dict(attributes=dict(POSITION=put(cat(0).astype(np.float32),5126,'VEC3',34962,True),NORMAL=put(cat(1).astype(np.float32),5126,'VEC3',34962),TEXCOORD_0=put(cat(2).astype(np.float32),5126,'VEC2',34962),JOINTS_0=put(cat(4).astype(np.uint8),5121,'VEC4',34962),WEIGHTS_0=put(w,5126,'VEC4',34962)),indices=put(f.reshape(-1).astype(t),5123 if t==np.uint16 else 5125,'SCALAR',34963),material=i)]));nodes.append(dict(name=k,mesh=i,skin=0))
ib=put(acc(j['skins'][0]['inverseBindMatrices']),5126,'MAT4');J=dict(asset=dict(version='2.0',generator='Chibi Studio light version'),extensionsUsed=['KHR_materials_unlit'],scene=0,scenes=[dict(nodes=list(range(bones,len(nodes))))],nodes=nodes,skins=[dict(joints=list(range(bones)),inverseBindMatrices=ib,skeleton=0)],meshes=meshes,materials=mats,textures=[dict(source=i,sampler=0) for i in range(3)],samplers=[dict(magFilter=9729,minFilter=9987,wrapS=33071,wrapT=33071)],images=images,accessors=A,bufferViews=V)
B=b''.join(buf);J['buffers']=[dict(byteLength=len(B))];h=json.dumps(J).encode();h+=b' '*(-len(h)%4);open(f'{HERE}/celesia_light.glb','wb').write(struct.pack('<4sII',b'glTF',2,28+len(h)+len(B))+struct.pack('<I4s',len(h),b'JSON')+h+struct.pack('<I4s',len(B),b'BIN\0')+B)
print({k:(len(q['f']),round(R[k]['e'],4)) for k,q in P.items()});print('triangles',tot,'points',pts,'materials',len(mats),'MB',round((len(h)+len(B)+28)/1e6,2));Image.fromarray(tex).save(sys.argv[1]) if len(sys.argv)>1 else 0
