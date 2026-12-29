# SPDX-License-Identifier: GPL-3.0-or-later
"""Settles a sewn garment on a body with NeDO (Neural Deformable Optimizer, github.com/Ni-zav/nedo-blender).
NeDO is installed separately and is GPL-3.0-or-later, so this one file is too; the rest of the folder is MIT.
Run by wear.py with the Python that has NeDO:  python drape.py in.npz out.npz"""
import sys,time
import numpy as np
from scipy import ndimage as N
from nedo_sim.core import LearnedOptimizer,NedoSolver,SimConfig,SimControl,build_cloth_model,load_weights
d=np.load(sys.argv[1]);x=(d['p']/1000).astype('f4');t=d['t'].astype('i4');pin=d['pin'];lo,h,V=d['lo'],float(d['h']),d['sdf'].astype('f4');steps=int(d['steps'])
def body(p):
    q=((p*1000-lo)/h).T;s=lambda a:N.map_coordinates(V,a,order=1,mode='nearest');v=s(q);e=.7;g=np.stack([s(q+e*np.eye(3)[k][:,None])-s(q-e*np.eye(3)[k][:,None]) for k in range(3)],-1);g/=np.maximum(np.linalg.norm(g,axis=1,keepdims=True),1e-6);return v/1000,g
gap=float(d['gap'])/1000
cfg=SimConfig(dt=1/120,iterations=6,damping_rate=14.,preserve_rest_angles=True,density=.38,tri_ke=60.,tri_ka=90.,edge_ke=float(d['bend']),friction=.5,body_contact_radius=gap,body_contact_stiffness=1500.,cloth_contact_radius=.003,query_radius=.012)
sim=NedoSolver(build_cloth_model(x,t,pinned=pin,preserve_rest_angles=True),LearnedOptimizer(*load_weights()),cfg);st=sim.create_state();t0=time.time()
for k in range(steps):
    v,g=body(st.positions);far=v>.04;foot=st.positions-v[:,None]*g;foot[far]=(0,-2,0);n=g.copy();n[far]=(0,1,0)
    sim.step(st,SimControl(pin_targets=x[pin],body_points=foot.astype('f4'),body_normals=n.astype('f4'),body_disp=np.zeros_like(x)))
    v,g=body(st.positions);push=np.maximum(0,gap-v)*~pin;st.positions+=(push[:,None]*g).astype('f4');st.velocity*=.94
    if not np.isfinite(st.positions).all(): sys.exit('NeDO result is not finite')
v,_=body(st.positions);m=np.linalg.norm(st.positions-x,axis=1)*1000
print(f'NeDO {sim.backend_name}: {len(x)} points, {steps} steps, {time.time()-t0:.0f} s, moved mean {m.mean():.1f} max {m.max():.1f} mm, closest to body {v[~pin].min()*1000:.1f} mm')
np.savez_compressed(sys.argv[2],p=st.positions*1000,t=t)
