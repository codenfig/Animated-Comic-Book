"""Small separable albedo/normal-guided bilateral filter for Cycles beauty frames.
This CPU build lacks OpenImageDenoise. The clean material/normal guide passes
preserve geometric and costume edges while averaging Monte-Carlo lighting noise.
"""
from PIL import Image
import numpy as np
from pathlib import Path
def img(path):return np.asarray(Image.open(path).convert('RGB'),dtype=np.float32)/255.0
def guided(beauty,albedo,normal,radius=7):
    # Albedo plus visible normal colors (the normal pass is display encoded).
    guide=np.concatenate([albedo/.12,normal/.23],axis=-1)
    src=beauty.copy()
    for axis in [1,0,1,0]:
        R=radius if axis==1 else radius
        # Pad only the active axis; use one precomputed guide per iteration.
        pads=[(0,0),(0,0),(0,0)];pads[axis]=(R,R)
        G=np.pad(guide,pads,mode='edge');B=np.pad(src,pads,mode='edge')
        num=np.zeros_like(src);den=np.zeros(src.shape[:2],dtype=np.float32)
        for q in range(-R,R+1):
            if axis==1:
                gs=G[:,q+R:q+R+src.shape[1]];bs=B[:,q+R:q+R+src.shape[1]]
            else:
                gs=G[q+R:q+R+src.shape[0]];bs=B[q+R:q+R+src.shape[0]]
            diff=gs-guide;w=np.exp(-.5*np.sum(diff*diff,axis=-1)-.5*(q/(R*.54))**2)
            num+=w[:,:,None]*bs;den+=w
        src=num/(den[:,:,None]+1e-10)
    # Retain distinctive material transitions and fine details, without
    # reintroducing more than a trace of the original stochastic noise.
    out=.96*src+.04*beauty
    return np.uint8(np.clip(out*255+.5,0,255))
def denoise(beauty,albedo,normal,out):
    Image.fromarray(guided(img(beauty),img(albedo),img(normal))).save(out,quality=95,subsampling=0)
if __name__=='__main__':
    root=Path(__file__).parent/'checks';denoise(root/'guided_beauty.png',root/'albedo_0757.png',root/'normal_0757.png',root/'guided_denoised.jpg')
