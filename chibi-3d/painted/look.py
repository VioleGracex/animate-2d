"""Quick pictures without a browser. raster() is also what bakes the paint."""
import numpy as np
def raster(P,T,w,h,chunk=4000000):
    """P: points as (column,row,depth, bigger = nearer). returns triangle id, barycentrics and depth per pixel"""
    I=np.full(h*w,-1,np.int64);Z=np.full(h*w,-1e18);B=np.zeros((h*w,3));A=P[T];lo=np.ceil(A[...,:2].min(1)).astype(int).clip(0);hi=np.minimum(np.floor(A[...,:2].max(1)).astype(int),(w-1,h-1))
    n=(hi-lo+1).clip(0);cnt=n[:,0]*n[:,1];d=(A[:,1,0]-A[:,0,0])*(A[:,2,1]-A[:,0,1])-(A[:,2,0]-A[:,0,0])*(A[:,1,1]-A[:,0,1]);ok=np.where((cnt>0)&(np.abs(d)>1e-9))[0]
    if not len(ok): return I.reshape(h,w),B.reshape(h,w,3),Z.reshape(h,w)
    for g in np.split(ok,np.searchsorted(np.cumsum(cnt[ok]),np.arange(chunk,cnt[ok].sum(),chunk))):
        if not len(g): continue
        k=np.repeat(g,cnt[g]);j=np.arange(len(k))-np.repeat(np.cumsum(cnt[g])-cnt[g],cnt[g]);x=lo[k,0]+j%n[k,0];y=lo[k,1]+j//n[k,0];a=A[k]
        u=((a[:,1,0]-x)*(a[:,2,1]-y)-(a[:,2,0]-x)*(a[:,1,1]-y))/d[k];v=((a[:,2,0]-x)*(a[:,0,1]-y)-(a[:,0,0]-x)*(a[:,2,1]-y))/d[k];q=1-u-v;m=(u>-1e-6)&(v>-1e-6)&(q>-1e-6)
        k,x,y,u,v,q=k[m],x[m],y[m],u[m],v[m],q[m];z=u*A[k,0,2]+v*A[k,1,2]+q*A[k,2,2];i=y*w+x;o=np.argsort(z,kind='stable');i,z,k=i[o],z[o],k[o];b=np.stack([u,v,q],1)[o]
        _,r=np.unique(i[::-1],return_index=True);r=len(i)-1-r;r=r[z[r]>Z[i[r]]];I[i[r]]=k[r];Z[i[r]]=z[r];B[i[r]]=b[r]
    return I.reshape(h,w),B.reshape(h,w,3),Z.reshape(h,w)
def view(p,a): a=np.radians(a);return np.stack([p[:,0]*np.cos(a)-p[:,2]*np.sin(a),p[:,1],p[:,0]*np.sin(a)+p[:,2]*np.cos(a)],-1)
def clay(parts,a,box,scale=1.):
    """parts: (points, triangles, colour). box: left, bottom, right, top in pixels from her middle and the ground"""
    from sdf import vnormals
    x0,y0,x1,y1=box;w,h=int((x1-x0)*scale),int((y1-y0)*scale);P=[];T=[];C=[];M=[];o=0
    for p,t,c in parts: P.append(p);T.append(t+o);M.append(vnormals(p,t));C.append(np.tile(np.asarray(c,float),(len(t),1)));o+=len(p)
    P,T,C,M=map(np.concatenate,(P,T,C,M));q=view(P,a);n=view(M,a);q[:,0]=(q[:,0]-x0)*scale;q[:,1]=(y1-q[:,1])*scale;I,B,Z=raster(q,T,w,h);ok=I>=0
    k=T[I[ok]];nn=(n[k]*B[ok][...,None]).sum(1);nn/=np.linalg.norm(nn,axis=1,keepdims=True)+1e-9;f=np.where(nn[:,2]<0,.45,1.);nn*=np.where(nn[:,2:]<0,-1,1);l=np.array([-.45,.6,.66]);s=(.35+.65*np.clip(nn@l,0,1))*f
    o=np.full((h,w,3),(110,122,138.));o[ok]=C[I[ok]]*s[:,None];return o.clip(0,255).astype(np.uint8)
def sheet(parts,angles,box,out,scale=1.):
    from PIL import Image
    Image.fromarray(np.hstack([clay(parts,a,box,scale) for a in angles])).save(out)
