"""Render exact evaluated Blender puppet transforms as crisp 2D animation caches.
The geometry and action keyframes are authored in Blender; this CPU rasterizer
avoids stochastic path-tracing noise on the textured cutout meshes.
"""
from pathlib import Path
import json, math, subprocess as sp
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image, ImageDraw, ImageChops
ROOT=Path(__file__).resolve().parent
W,H=1280,720
PIX=W/12.8
# Orthographic camera transform: world XY -> pixel XY.
CAM=np.array([[PIX,0,W/2],[0,-PIX,H/2],[0,0,1.]])
RESAMPLE=Image.Resampling.BICUBIC

def prep(scene):
    imgs={}; parts=[]
    for o in scene['objects']:
        verts=np.array(o['verts'],float)
        if 'texture' in o:
            path=o['texture']
            if path not in imgs:imgs[path]=Image.open(ROOT/path).convert('RGBA')
            source=imgs[path]; iw,ih=source.size
            pix=np.array([[u*iw,(1-v)*ih] for u,v in o['uv']],float)
            x0,y0=np.floor(pix.min(axis=0)).astype(int)-2
            x1,y1=np.ceil(pix.max(axis=0)).astype(int)+2
            x0=max(0,x0);y0=max(0,y0);x1=min(iw,x1);y1=min(ih,y1)
            cropped=source.crop((x0,y0,x1,y1))
            rel=pix-np.array([x0,y0])
            mask=Image.new('L',cropped.size,0)
            ImageDraw.Draw(mask).polygon([tuple(p) for p in rel],fill=255)
            cropped.putalpha(ImageChops.multiply(cropped.getchannel('A'),mask))
            # Source coordinates (in crop) -> local world coordinates.
            M=np.linalg.lstsq(np.c_[rel,np.ones(len(rel))],verts[:,:2],rcond=None)[0].T
            local=np.vstack([M,[0,0,1.]])
            parts.append(dict(im=cropped,L=local,verts=verts,background='painted environment' in o['name']))
        else:
            col=tuple(max(0,min(255,int(v*255))) for v in o['color'])
            parts.append(dict(color=col,verts=verts))
    return parts

def make_frame(scene, parts, matrices):
    ms=np.asarray(matrices,dtype=float).reshape(-1,4,4)
    # Correct compositing order from world Z (all geometry in XY planes).
    layer=np.array([m[2,3]+part['verts'][0,2] for m,part in zip(ms,parts)])
    order=np.argsort(layer,kind='stable')
    canvas=Image.new('RGBA',(W,H),(19,36,39,255))
    for idx in order:
        m=ms[idx]; part=parts[idx]
        plane=np.array([[m[0,0],m[0,1],m[0,3]],[m[1,0],m[1,1],m[1,3]],[0.,0.,1.]])
        if 'im' in part:
            if part.get('background'):
                canvas=part['im'].resize((W,H),Image.Resampling.LANCZOS)
                continue
            source=part['im']
            A=CAM@plane@part['L']
            corners=np.array([[0,0,1],[source.width,0,1],[source.width,source.height,1],[0,source.height,1]])
            out=(A@corners.T).T[:,:2]
            lo=np.floor(out.min(axis=0)-1).astype(int); hi=np.ceil(out.max(axis=0)+1).astype(int)
            left=max(0,lo[0]);top=max(0,lo[1]);right=min(W,hi[0]);bottom=min(H,hi[1])
            if right<=left or bottom<=top:continue
            try:inv=np.linalg.inv(A)
            except np.linalg.LinAlgError:continue
            inv=inv@np.array([[1,0,left],[0,1,top],[0,0,1.]])
            im=source.transform((right-left,bottom-top),Image.Transform.AFFINE,tuple(inv[:2].ravel()),resample=RESAMPLE)
            canvas.alpha_composite(im,(left,top))
        else:
            v=part['verts'][:,:2];out=(CAM@plane@np.c_[v,np.ones(len(v))].T).T[:,:2]
            lo=np.floor(out.min(axis=0)-1).astype(int);hi=np.ceil(out.max(axis=0)+1).astype(int)
            left=max(0,lo[0]);top=max(0,lo[1]);right=min(W,hi[0]);bottom=min(H,hi[1])
            if right<=left or bottom<=top:continue
            im=Image.new('RGBA',(right-left,bottom-top),(0,0,0,0))
            ImageDraw.Draw(im).polygon([tuple(a-[left,top]) for a in out],fill=part['color'])
            canvas.alpha_composite(im,(left,top))
    return canvas.convert('RGB')

def render(scene):
    num=scene['name'].split(' ')[1]
    out=ROOT/'clips'/f'action_{num}.mp4'
    parts=prep(scene)
    cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(scene['fps']),'-i','-','-an','-c:v','libx264','-pix_fmt','yuv420p','-preset','fast','-crf','21','-threads','2','-movflags','+faststart',str(out)]
    process=sp.Popen(cmd,stdin=sp.PIPE)
    for i,matrices in enumerate(scene['frames']):
        frame=make_frame(scene,parts,matrices)
        if i==20: frame.save(ROOT/'clips'/f'preview_{num}.jpg',quality=93)
        process.stdin.write(frame.tobytes())
    process.stdin.close()
    if process.wait()!=0:raise RuntimeError('render subprocess failed: '+num)
    print('ACTION CACHE',num,out.stat().st_size,flush=True)
    return str(out)

if __name__=='__main__':
    scenes=json.loads((ROOT/'action_poses.json').read_text())
    with ProcessPoolExecutor(max_workers=4) as pool:
        list(pool.map(render,scenes))
