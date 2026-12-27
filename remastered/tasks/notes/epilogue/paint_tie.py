"""Paints the white suit's tie: wine red, thin pale gold lines in pairs. Every pixel is computed here, none comes from another game.
python paint_tie.py OUTDIR   -> tie_render.png, the owner's choice (1024x1024, from the owner's white suit)"""
import sys
import numpy as np
from PIL import Image
D="J:/GameDev/C47/source-art/textures/upscaled/alt hitman jacket/Blood moneyiefied Requiem Hitman_Openjacket.png"
s=Image.open(D).convert('RGB'); a=np.array(s).astype(float)
red=(a[...,0]>a[...,2]*1.8+18)&(a[...,0]>45); k=np.zeros_like(red)
k[318:446,480:512]=red[318:446,480:512]|(a[318:446,480:512].mean(2)<70); k[325:350,344:402]=red[325:350,344:402]
M=np.array(Image.fromarray((k*255).astype('uint8')).resize((1024,1024),1)).astype(float)/255
big=np.array(s.resize((1024,1024),3)).astype(float); Y,X=np.mgrid[0:1024,0:1024].astype(float)
def line(f,at,half): return np.clip(half+.5-np.abs(f-at),0,1)[...,None]
# stripes follow the tie's real shape: x across, s = length along it (model units), so they stay straight over every fold
import glb
ROW=np.array([(150.1,7.7),(148.3,9.85),(148.4,13.9),(147.4,17.9),(146.3,22.1),(144.7,26.2),(141.9,30.6),(139,35),(136.9,39.6),(134.9,44.3),(133.8,48)])
LEN=np.concatenate([[0],np.cumsum(np.hypot(*np.diff(ROW,axis=0).T))]); TAN=np.tan(np.radians(40)); best=np.full(X.shape,-1e9); v=(Y-670)*.23+np.abs(X-746)*.13; seen=set()
for mt,U,P in glb.faces():
    u=(U%1)*1024; c=u.mean(0)
    if 'jacket' not in mt.lower() or not(c[0]>952 and 636<c[1]<896): continue
    key=tuple(sorted(map(tuple,u.round()))); 
    if key in seen: continue
    seen.add(key); val=np.interp(P[:,2],ROW[:,1],LEN)+TAN*P[:,0]
    A=np.linalg.inv(np.column_stack([u,np.ones(3)]).T); w=np.einsum('ij,jyx->iyx',A,np.stack([X+.5,Y+.5,np.ones_like(X)])); inside=w.min(0)
    t=(inside>best)&(X>900); best[t]=inside[t]; v[t]=np.einsum('i,iyx->yx',val,w)[t]
rng=np.random.default_rng(47)
shade=((1+.045*np.sin((X+Y)*np.pi/2)+rng.normal(0,.018,X.shape))*np.where(X>900,.84+.28*np.exp(-((X-985)/15)**2),1.))[...,None]
def mix(a,b,k): return a*(1-k)+b*k
def band(f,at,half,soft=.16): return np.clip((half-np.abs(f-at))/soft+.5,0,1)[...,None]
f=np.mod(v+1.5,9.6); t=mix(np.array([150,16,18.]),np.array([74,6,10.]),band(f,3.2,1.6)); t=mix(t,np.array([206,112,74.]),band(f,5.4,.27))
Image.fromarray((big*(1-M[...,None])+t*shade*M[...,None]).clip(0,255).astype('uint8')).save(sys.argv[1]+'/tie_render.png')
