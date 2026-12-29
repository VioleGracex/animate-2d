"""Every painted part of the 2D turn, alone, on one shared canvas, for each of the 16 angles."""
import sys, os, copy, numpy as np
from PIL import Image
R=os.environ.get('GAME_ROOT','C:/Ouiki/Unity_Framework')+'/';RIG=R+'SSRCStuff/Concept/spine/review/celesia_turn_v6/celesia_turn.json'
sys.path.insert(0,R+'Share/chibi-spine-animator/skills/animate-2d/scripts')
import spine_play as P
V=['front','v022','frontleft','v067','left','v112','backleft','v157','back','v202','backright','v247','right','v292','frontright','v337']
K=1.5;W,H,OX,OY=660,1185,330,1140
def main():
    r=P.Rig(RIG);allslots=r.d['slots'];os.makedirs('work/parts',exist_ok=True)
    for i,v in enumerate(V):
        sh=P.shown(r,'Idle_'+v,0)
        for s in allslots:
            if not sh.get(s['name']): continue
            r.d['slots']=[s];im=r.draw('Idle_'+v,0,[],(int(W*K),int(H*K)),(OX*K,OY*K),K,1);r.d['slots']=allslots
            if im.getbbox(): im.save(f'work/parts/{i:02d}_{s["name"]}.png')
        print(i,v,[k for k,n in sh.items() if n])
main()
