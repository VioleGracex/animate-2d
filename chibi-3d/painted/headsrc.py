"""Clean hair and bald-face paintings, moved onto the shared canvas by matching each to the finished head of that angle."""
import numpy as np,cv2,os
from multiprocessing import Pool
from PIL import Image
P=os.environ.get('GAME_ROOT','C:/Ouiki/Unity_Framework')+'/SSRCStuff/Concept/spine/source/celesia_turn_parts/';os.makedirs('work/src',exist_ok=True)
L=lambda v,l:np.asarray(Image.open(P+f'{v}/layers/{l}.png').convert('RGBA')).astype(np.float32)
def over(a,b):
    A=a[...,3:]/255;B=b[...,3:]/255;o=A+B*(1-A);return np.dstack([(a[...,:3]*A+b[...,:3]*B*(1-A))/np.maximum(o,1e-4),o[...,0]*255])
def pre(a): return np.dstack([a[...,:3]*(a[...,3:]/255),a[...,3]])
def job(q):
    i,v,layers=q;cv2.setNumThreads(1);ls={l:L(v,l) for l in layers if os.path.exists(P+f'{v}/layers/{l}.png')};order=[l for l in ('hair','face','back') if l in ls]
    full=ls[order[0]]
    for l in order[1:]: full=over(full,ls[l])
    t=np.asarray(Image.open(f'work/parts/{i:02d}_hair.png')).astype(np.float32)
    bb=lambda a:(lambda y,x:(x.min(),x.max(),y.min(),y.max()))(*np.where(a[...,3]>128));a,b=bb(full),bb(t);k=((b[1]-b[0])/(a[1]-a[0])+(b[3]-b[2])/(a[3]-a[2]))/2
    M=np.float32([[k,0,(b[0]+b[1])/2-k*(a[0]+a[1])/2],[0,k,(b[2]+b[3])/2-k*(a[2]+a[3])/2]])
    g=lambda a:cv2.cvtColor(np.clip(pre(a)[...,:3]+(1-a[...,3:]/255)*90,0,255).astype(np.uint8),cv2.COLOR_RGB2GRAY)
    s=.5;D=np.float32([[s,0,0],[0,s,0]]);inv=cv2.invertAffineTransform(M);T=cv2.resize(g(t),None,fx=s,fy=s,interpolation=cv2.INTER_AREA);w0=inv.copy();w0[:,:2]/=s
    try: cc,w=cv2.findTransformECC(T,g(full),w0.astype(np.float32),cv2.MOTION_AFFINE,(3,60,1e-5),None,5);w=w.copy();w[:,:2]*=s
    except cv2.error as e: cc,w=0,inv
    out={}
    for l in ls:
        q2=cv2.warpAffine(pre(ls[l]),w,(t.shape[1],t.shape[0]),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP).clip(0,255);A=q2[...,3:];q2[...,:3]=np.where(A>1,q2[...,:3]/np.maximum(A/255,1e-3),0);out[l]=q2.clip(0,255)
    if v=='frontleft':       # the back painting shows the inside of the far hair: that is not outer surface
        c=out['back'];hs=cv2.cvtColor(c[...,:3]/255,cv2.COLOR_RGB2HSV);dark=(hs[...,2]<.72)|(out['face'][...,3]>128);dark=cv2.morphologyEx(dark.astype(np.uint8),cv2.MORPH_OPEN,np.ones((13,13)));c[cv2.dilate(dark,np.ones((5,5)))>0]=0;out['hair']=over(out['hair'],c)
    for l in out:
        if l in('hair','face'): Image.fromarray(out[l].astype(np.uint8)).save(f'work/src/{l}_{i:02d}.png')
    return i,v,round(k,3),round(float(cc),4)
J=[(0,'front',['hair','face']),(2,'frontleft',['hair','face','back']),(4,'left',['hair','face']),(6,'backleft',['hair']),(8,'back',['hair']),(10,'backright',['hair']),(12,'right',['hair','face'])]
if __name__=='__main__':
    with Pool(4) as p: print(*p.map(job,J,chunksize=1),sep='\n')
    W=[]
    for l in('hair','face'):
        r=[]
        for i in range(0,16,2):
            f=f'work/src/{l}_{i:02d}.png';a=np.asarray(Image.open(f)).astype(float)[140:750,220:770] if os.path.exists(f) else np.zeros((610,550,4));A=a[...,3:]/255;r.append(cv2.resize(a[...,:3]*A+110*(1-A),(250,277),interpolation=cv2.INTER_AREA))
        W.append(np.hstack(r))
    Image.fromarray(np.vstack(W).astype(np.uint8)).save('work/headsrc.png')
