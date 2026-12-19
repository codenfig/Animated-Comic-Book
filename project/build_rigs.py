"""Articulated 2.5D character animation, using the six supplied T-pose images.
Each character is made from independently articulated, UV-mapped body parts.
In Blender, choose an ACTION scene in the scene selector to edit its controls.
"""
import bpy, math, os, json
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parent
FPS=12
SECONDS=9
END=FPS*SECONDS
# (center pixel x, foot baseline, head top, torso region, head region,
#  left shoulder, elbow, arm end and vertical ranges; hips, knees, ankles)
# Coordinates are measured from the original supplied images.
SPECS={
'Tamu': dict(w=1199,h=1312,cx=600,base=1206,top=112, shoulder=(435,765,510),elbow=(255,945),hand=(45,1150),arm=(449,570),hips=(475,714,888),knee=1045,foot=1218,lleg=(345,598),rleg=(602,855),head=[(441,96),(760,96),(772,329),(702,383),(699,458),(511,458),(509,380),(433,332)],body=[(434,341),(760,341),(825,427),(761,444),(761,579),(877,579),(893,843),(813,938),(387,955),(303,831),(310,579),(438,579),(438,444),(375,427)],mouth=(601,291,133,29)),
'Mara': dict(w=1199,h=1312,cx=600,base=1227,top=76,shoulder=(445,755,557),elbow=(263,938),hand=(54,1145),arm=(490,627),hips=(476,715,890),knee=1052,foot=1234,lleg=(371,603),rleg=(598,834),head=[(200,91),(1000,91),(1000,475),(709,475),(670,618),(528,618),(503,475),(200,475)],body=[(413,403),(790,403),(782,481),(758,488),(758,628),(840,630),(850,873),(794,964),(397,963),(354,875),(350,630),(442,628),(442,488),(414,481)],mouth=(685,429,50,22)),
'Zuri': dict(w=1024,h=1536,cx=512,base=1446,top=86,shoulder=(426,599,575),elbow=(223,803),hand=(20,1005),arm=(532,631),hips=(459,572,944),knee=1180,foot=1456,lleg=(326,510),rleg=(514,682),head=[(367,74),(662,74),(664,466),(578,530),(575,558),(445,558),(445,511),(365,465)],body=[(404,501),(620,501),(648,541),(615,545),(615,622),(660,627),(681,998),(343,1128),(311,973),(344,634),(408,622),(408,545),(374,539)],mouth=(514,451,95,22)),
'Kito': dict(w=1024,h=1536,cx=512,base=1444,top=25,shoulder=(445,578,558),elbow=(240,790),hand=(35,990),arm=(523,604),hips=(462,559,920),knee=1174,foot=1450,lleg=(360,510),rleg=(512,664),head=[(330,14),(694,14),(706,365),(636,449),(582,458),(578,545),(445,545),(442,459),(374,444),(319,360)],body=[(415,512),(608,512),(638,529),(600,530),(600,605),(651,606),(664,1000),(358,982),(367,607),(426,604),(426,530),(391,530)],mouth=(511,445,85,19)),
'Pip': dict(w=1199,h=1312,cx=600,base=1149,top=118,shoulder=(540,660,555),elbow=(287,913),hand=(20,1180),arm=(512,742),hips=(555,652,917),knee=1032,foot=1158,lleg=(457,600),rleg=(600,750),head=[(449,105),(750,105),(764,460),(690,494),(683,556),(516,556),(509,480),(432,449)],body=[(512,455),(691,455),(773,533),(801,714),(795,900),(751,1000),(650,1057),(552,1057),(441,1002),(403,870),(405,709),(455,545)],mouth=(602,427,99,23),wings=True),
'Luma': dict(w=1024,h=1536,cx=512,base=1276,top=118,shoulder=(455,569,717),elbow=(265,758),hand=(72,950),arm=(688,746),hips=(469,555,959),knee=1100,foot=1282,lleg=(415,512),rleg=(513,606),head=[(293,103),(734,103),(735,613),(674,679),(575,693),(455,693),(350,671),(294,612)],body=[(449,667),(578,667),(612,696),(572,745),(648,847),(682,975),(615,1075),(410,1081),(350,974),(377,850),(451,745),(411,697)],mouth=(512,617,85,25),fairy=True),
}
for b in list(bpy.data.objects):
    bpy.data.objects.remove(b,do_unlink=True)
for sc in list(bpy.data.scenes)[1:]: bpy.data.scenes.remove(sc)
base_scene=bpy.context.scene
base_scene.name="ACTION 01 • Across the Mist"
# Texture library
def material(name,img_path):
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    n=mat.node_tree.nodes;n.clear()
    out=n.new('ShaderNodeOutputMaterial')
    tex=n.new('ShaderNodeTexImage'); tex.image=bpy.data.images.load(str(img_path),check_existing=True);tex.interpolation='Linear'
    em=n.new('ShaderNodeEmission');tr=n.new('ShaderNodeBsdfTransparent');mix=n.new('ShaderNodeMixShader')
    l=mat.node_tree.links;l.new(tex.outputs['Color'],em.inputs[0]);l.new(tex.outputs['Alpha'],mix.inputs[0]);l.new(tr.outputs[0],mix.inputs[1]);l.new(em.outputs[0],mix.inputs[2]);l.new(mix.outputs[0],out.inputs[0])
    mat.surface_render_method='DITHERED'
    return mat
def solid(name,color,alpha=1):
    mat=bpy.data.materials.get(name)
    if mat:return mat
    mat=bpy.data.materials.new(name);mat.use_nodes=True
    n=mat.node_tree.nodes;n.clear();out=n.new('ShaderNodeOutputMaterial');em=n.new('ShaderNodeEmission');em.inputs[0].default_value=(*color,1)
    if alpha<1:
      t=n.new('ShaderNodeBsdfTransparent');m=n.new('ShaderNodeMixShader');m.inputs[0].default_value=alpha;mat.node_tree.links.new(t.outputs[0],m.inputs[1]);mat.node_tree.links.new(em.outputs[0],m.inputs[2]);mat.node_tree.links.new(m.outputs[0],out.inputs[0]);mat.surface_render_method='DITHERED'
    else:mat.node_tree.links.new(em.outputs[0],out.inputs[0])
    return mat
mats={name:material(name+' supplied character',ROOT/'cast'/f'{name}.png') for name in SPECS}
bgm={name:material(name+' background',ROOT/'backgrounds'/f'{name}.jpg') for name in ['mist','bellbird','stream','sunrise']}
mouthmat=solid('Mouth • warm shadow',(0.12,.045,.025))
tongue=solid('Mouth • warm accent',(.55,.16,.11))
# Low-opacity nested ellipses create local ambient occlusion, not a detached body shadow.
shadowmats=[solid('Foot contact • '+str(i),(.11,.075,.045),alpha) for i,alpha in enumerate((.12,.14,.18,.21))]
SOLE = {
 'Tamu': (1138,(1199,1199),(467.5,729.0),(155,156)),
 'Mara': (1162,(1225,1225),(486.0,712.5),(160,161)),
 'Zuri': (1374,(1442,1443),(412.0,611.0),(86,86)),
 'Kito': (1260,(1437,1437),(422.5,600.0),(89,90)),
}
# X,Y are measured at the centre of the painted trail / stone tops in the
# 1280x720 camera image. Interpolation is in world coordinates.
SUPPORTS={
 'mist': [(0,486),(170,501),(260,514),(420,530),(600,547),(780,559),(960,574),(1280,580)],
 'bellbird': [(0,597),(180,586),(360,573),(520,566),(720,552),(920,536),(1100,514),(1280,498)],
 'sunrise': [(0,448),(125,464),(260,479),(420,499),(610,521),(800,527),(1000,535),(1280,536)],
 'stream.near': [(60,535),(132,525),(205,522),(280,526),(355,535),(425,545)],
 'stream.middle': [(448,474),(500,464),(580,458),(660,464),(745,476)],
}
def support(profile,x):
    px=x*100+640
    pts=SUPPORTS[profile]
    for (xa,ya),(xb,yb) in zip(pts,pts[1:]):
        if xa<=px<=xb:return (360-(ya+(yb-ya)*(px-xa)/(xb-xa)))/100
    return (360-(pts[0][1] if px<pts[0][0] else pts[-1][1]))/100
# Measured pivots for each exact source leg: hip, knee and ankle centers.
PIVOTS={
 'Tamu': ((475,714),(478,717),(469,727),1045),
 'Mara': ((476,715),(493,703),(487,709),1052),
 'Zuri': ((459,572),(429,597),(412,610),1180),
 'Kito': ((449,576),(437,584),(426,596),1068),
}
CONTACT_REPORT=[]

glowmat=solid('Glowing guide light',(1,.66,.13),.45)
feathermat=solid('Silver feather',(.83,.92,1))
featherline=solid('Feather shaft',(.45,.58,.64))
def obj_mesh(scene,name,verts,faces,mat,uv=None):
    m=bpy.data.meshes.new(name);m.from_pydata(verts,[],faces);m.update()
    if uv is not None:
       lay=m.uv_layers.new(name='Reference art UV')
       for pl in m.polygons:
          for li in pl.loop_indices:lay.data[li].uv=uv[m.loops[li].vertex_index]
    o=bpy.data.objects.new(name,m);scene.collection.objects.link(o)
    o.data.materials.append(mat);return o
def empty(scene,name,loc=(0,0,0),parent=None):
    o=bpy.data.objects.new(name,None);scene.collection.objects.link(o);o.empty_display_type='PLAIN_AXES';o.empty_display_size=.12;o.parent=parent;o.location=loc;return o
def rect(x0,y0,x1,y1):return [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
def circlepoly(x,y,r):return [(x+r*math.cos(i*math.tau/32),y+r*math.sin(i*math.tau/32)) for i in range(32)]
def disk(scene,name,rw,rh,mat,parent=None,loc=(0,0,0)):
    verts=[(rw*math.cos(i*math.tau/48),rh*math.sin(i*math.tau/48),0) for i in range(48)]
    o=obj_mesh(scene,name,verts,[tuple(range(48))],mat);o.parent=parent;o.location=loc;return o
def camera(scene):
    c=bpy.data.cameras.new('Orthographic comic camera');o=bpy.data.objects.new('Comic camera',c);scene.collection.objects.link(o);o.location=(0,0,20);o.rotation_euler=(0,0,0);c.type='ORTHO';c.ortho_scale=12.8;scene.camera=o
    scene.render.engine='CYCLES'
    scene.cycles.samples=8;scene.cycles.use_denoising=False;scene.cycles.max_bounces=1;scene.cycles.transparent_max_bounces=16
    scene.render.resolution_x=1280;scene.render.resolution_y=720;scene.render.resolution_percentage=100
    scene.render.fps=FPS;scene.frame_start=1;scene.frame_end=END
    scene.view_settings.view_transform='Standard';scene.view_settings.look='None'
    scene.render.film_transparent=False
    scene.render.image_settings.file_format='FFMPEG';scene.render.ffmpeg.format='MPEG4';scene.render.ffmpeg.codec='H264';scene.render.ffmpeg.constant_rate_factor='HIGH';scene.render.ffmpeg.ffmpeg_preset='GOOD'
def background(scene,name):
    obj_mesh(scene,name+' • painted environment',[(-6.4,-3.6,-.5),(6.4,-3.6,-.5),(6.4,3.6,-.5),(-6.4,3.6,-.5)],[(0,1,2,3)],bgm[name],[(0,0),(1,0),(1,1),(0,1)])
def rig(scene,name,height,x,ground,depth=0,profile=None):
    d=SPECS[name];scale=height/(d['base']-d['top'])
    def xy(p):return ((p[0]-d['cx'])*scale,(d['base']-p[1])*scale)
    root=empty(scene,name+' • ROOT',(x,ground,depth))
    pelvis=empty(scene,name+' • torso control',(0,0,0),root)
    def joint(name,p,parent,pp=None,z=0):
        X,Y=xy(p);Px,Py=xy(pp) if pp else (0,0)
        return empty(scene,name,(X-Px,Y-Py,z),parent)
    def part(label,poly,parent,pivot=None,z=.01):
        X,Y=xy(pivot) if pivot else (0,0)
        vs=[(xy(p)[0]-X,xy(p)[1]-Y,z) for p in poly]
        us=[(p[0]/d['w'],1-p[1]/d['h']) for p in poly]
        o=obj_mesh(scene,name+' • '+label,vs,[tuple(range(len(vs)-1,-1,-1))],mats[name],us);o.parent=parent;return o
    # Separate hip, knee, ankle and shoe/hoof; the ankle counter-rotates to
    # hold the sole level during every stance. Ankle targets follow terrain.
    lx,rx,hy=d['hips'];k=d['knee'];foot=d['foot'];legs=[]
    grounded=name in SOLE
    for j,(xx,bounds) in enumerate([(lx,d['lleg']),(rx,d['rleg'])]):
        a,b=bounds; hip=(xx,hy);knee=(xx,k)
        # Keep the walking knee and shin joint centred over the actual shoe.
        if grounded:
            ay,soles,centres,widths=SOLE[name]
            hs,ks,axs,k=PIVOTS[name]
            hip=(hs[j],hy);knee=(ks[j],k);ax=axs[j]
            xx=ks[j]
            rest1=math.atan2(knee[0]-hip[0],k-hy)
            rest2=math.atan2(ax-knee[0],ay-k)
            L1=math.hypot(knee[0]-hip[0],k-hy)*scale
            L2=math.hypot(ax-knee[0],ay-k)*scale
        thigh=joint(name+(' • left hip' if j==0 else ' • right hip'),hip,pelvis,z=.002+j*.004)
        shin=joint(name+(' • left knee' if j==0 else ' • right knee'),knee,thigh,hip,z=.004)
        part('thigh '+str(j),rect(a,hy-60,b,k+30),thigh,hip,z=.003)
        if grounded:
            ankle=joint(name+(' • left ankle' if j==0 else ' • right ankle'),(ax,ay),shin,knee,z=.007)
            part('shin '+str(j),rect(a,k-36,b,ay+34),shin,knee,z=.005)
            part('shoe or hoof '+str(j),rect(a,ay-32,b,foot),ankle,(ax,ay),z=.005)
            foot_target=empty(scene,name+(' • left sole TARGET' if j==0 else ' • right sole TARGET'),(x,ground,depth))
            shadows=[]
            for idx,mat in enumerate(shadowmats):
                r=(widths[j]*scale/2)*[1.35,1.10,.88,.66][idx]
                sh=disk(scene,name+' • foot contact '+str(j)+' '+str(idx),r,max(.018,r*.21),mat,loc=(x,ground-.012,depth-.10+idx*.001))
                shadows.append(sh)
            # Circular texture around the hinge masks cut edges at the rotation.
            part('rounded ankle '+str(j),circlepoly(ax,ay,min(widths[j]*.47,55)),ankle,(ax,ay),z=.007)
            legs.append(dict(hip=thigh,knee=shin,ankle=ankle,offset=(centres[j]-d['cx'])*scale,hipoffset=(hip[0]-d['cx'])*scale,soleoffset=(centres[j]-ax)*scale,hipheight=(d['base']-hy)*scale,L1=L1,L2=L2,rest1=rest1,rest2=rest2,sole=(soles[j]-ay)*scale,target=foot_target,shadows=shadows))
        else:
            part('shin and foot '+str(j),rect(a,k-25,b,foot),shin,knee,z=.005)
            legs.append(dict(hip=thigh,knee=shin))
        part('rounded knee '+str(j),circlepoly(xx,k,min(b-a,110)*.42),shin,knee,z=.006)
    # Upper body texture, arms separate with elbow controls.
    part('body and costume',d['body'],pelvis,z=.04)
    ls,rs,sy=d['shoulder'];le,re=d['elbow'];a0,a1=d['arm'];h0,h1=d['hand']
    arms=[]
    for j,(sx,ex,hx) in enumerate([(ls,le,h0),(rs,re,h1)]):
        sp=(sx,sy);ep=(ex,sy);sgn=-1 if j==0 else 1
        shoulder=joint(name+(' • left shoulder' if j==0 else ' • right shoulder'),sp,pelvis,z=.072+j*.007)
        elbow=joint(name+(' • left elbow' if j==0 else ' • right elbow'),ep,shoulder,sp,z=.003)
        if d.get('wings'):
            part('wing '+str(j), rect(min(sx,hx),a0,max(sx,hx),a1),shoulder,sp,z=.002)
        else:
            part('upper arm '+str(j),rect(min(sx,ex)-9,a0,max(sx,ex)+9,a1),shoulder,sp,z=.004)
            part('forearm and hand '+str(j),rect(min(ex,hx)-18,a0,max(ex,hx)+18,a1),elbow,ep,z=.008)
            part('rounded elbow '+str(j),circlepoly(ex,sy,(a1-a0)*.44),elbow,ep,z=.010)
            part('rounded shoulder '+str(j),circlepoly(sx,sy,(a1-a0)*.38),shoulder,sp,z=.009)
        arms.append((shoulder,elbow))
    # Luma's actual wings are individually textured and animate separately.
    wings=[]
    if d.get('fairy'):
        for j,poly in enumerate([[(32,390),(347,390),(447,685),(451,705),(401,701),(74,680),(22,554)],[(676,388),(993,390),(1010,555),(945,682),(625,701),(572,705),(575,683)],[(135,755),(408,743),(450,755),(412,910),(100,923),(99,812)],[(617,744),(907,754),(930,817),(932,924),(612,909),(572,755)]]):
            pv=(448 if j%2==0 else 578,709 if j<2 else 751)
            wing=joint(name+' • fairy wing '+str(j+1),pv,pelvis,z=.008)
            part('fairy wing '+str(j+1),poly,wing,pv,z=.001);wings.append(wing)
    # Neck pivot rotates the actual face, not a substitute character.
    neck=(d['cx'], {'Tamu':356,'Mara':449,'Zuri':470,'Kito':455,'Pip':475,'Luma':663}[name])
    head=joint(name+' • head and expression',neck,pelvis,z=.12)
    part('head and facial art',d['head'],head,neck,z=.003)
    mx,my,mw,mh=d['mouth'];X,Y=xy((mx,my));HX,HY=xy(neck)
    mouth=disk(scene,name+' • articulated mouth',mw*scale/2,mh*scale/2,mouthmat,head,(X-HX,Y-HY,.02))
    mouth.scale=(.85,.045,1)
    # Tiny lower lip highlight follows open/close motion.
    lip=disk(scene,name+' • mouth inner',mw*scale*.30,mh*scale*.17,tongue,mouth,(0,-mh*scale*.15,.001))
    return dict(name=name,root=root,pelvis=pelvis,legs=legs,arms=arms,head=head,mouth=mouth,wings=wings,h=height,x=x,g=ground,depth=depth,profile=profile)
def key(obj,frame,rot=None,loc=None,scale=None):
    if rot is not None:obj.rotation_euler.z=math.radians(rot);obj.keyframe_insert('rotation_euler',frame=frame)
    if loc is not None:obj.location=loc;obj.keyframe_insert('location',frame=frame)
    if scale is not None:obj.scale=scale;obj.keyframe_insert('scale',frame=frame)
def solve_leg(leg,dx,dy,side):
    L1,L2=leg['L1'],leg['L2']
    distance=math.hypot(dx,dy)
    # A grounded rig never relies on clamping a far-away foot.
    d=min(max(distance,abs(L1-L2)+1e-5),L1+L2-1e-5)
    a=math.atan2(dx,-dy)+side*math.acos(max(-1,min(1,(d*d+L1*L1-L2*L2)/(2*d*L1))))
    b=math.atan2(dx-L1*math.sin(a),-(dy+L1*math.cos(a)))-a
    return a,b,distance
def animate(r,mode,travel=0,phase=0,who=0):
    h=r['h'];bird=r['name']=='Pip';fairy=r['name']=='Luma';flying=bird or fairy
    period=1.52 if mode in ('step','help') else 1.62
    stance=.63
    duration=SECONDS-1/FPS
    speed=travel/duration
    errors=[];plant_positions={0:[],1:[]};steps=0;max_error=0
    for f in range(1,END+1):
        t=(f-1)/FPS;u=t/duration
        p=math.tau*(t/period)+phase if not flying else math.tau*1.45*t+phase
        talk=(mode in ('talk','call','sing')) and (who==0 or (int(t/1.5)%2)==(who-1))
        walking=mode in ('walk','step','help')
        xx=r['x']+travel*(u-.5)
        ground=r['g'] if flying else support(r['profile'],xx)
        if flying:
            ground+=.18*math.sin(t*3+phase)+.22
        key(r['root'],f,loc=(xx,ground,r['depth']))
        if flying:
            bounce=.017*h*math.sin(t*3+phase)+.04*h*math.sin(p*2)
            key(r['pelvis'],f,rot=1.5*math.sin(t*2+phase),loc=(0,bounce,0))
            for j,leg in enumerate(r['legs']):
                q=p+j*math.pi
                key(leg['hip'],f,rot=(12 if j==0 else -12)+4*math.sin(q))
                key(leg['knee'],f,rot=-10)
        else:
            # World-space foot targets: each stance remains at one exact X/Y
            # until toe-off, then moves to the next target in a lifted arc.
            targets=[]
            for j,leg in enumerate(r['legs']):
                q=t/period+phase/math.tau+j*.5
                cycle=math.floor(q);frac=q-cycle
                if walking:
                    x0=xx+leg['offset']+speed*period*(stance*.5-frac)
                    if frac<stance:
                        fx=x0;lift=0;planted=True
                        plant_positions[j].append((cycle,fx,support(r['profile'],fx)))
                    else:
                        v=(frac-stance)/(1-stance)
                        fx=x0+speed*period*(v*v*(3-2*v))
                        lift=(.055*h if mode in ('step','help') else .048*h)*math.sin(math.pi*v)**1.15
                        planted=False
                else:
                    fx=xx+leg['offset'];lift=0;planted=True
                    plant_positions[j].append((0,fx,support(r['profile'],fx)))
                surface=support(r['profile'],fx)
                targets.append((leg,fx,surface,lift,planted))
            # A small weight shift is driven by the reachable-leg envelope:
            # drop the torso on the downhill side if needed, never stretch
            # the knee or let a foot lose its fixed contact.
            desired=-.005*h-(.005*h*(1-math.cos(2*p)) if walking else .002*h*(1+math.sin(t*2+phase)))
            upper=desired
            for leg,fx,surface,lift,planted in targets:
                dx=fx-leg['soleoffset']-xx-leg['hipoffset']
                reach=leg['L1']+leg['L2']-.004*h
                max_drop=math.sqrt(max(.0001,reach*reach-dx*dx))
                upper=min(upper,surface+lift+leg['sole']+max_drop-ground-leg['hipheight'])
            bounce=upper
            key(r['pelvis'],f,rot=0,loc=(0,bounce,0))
            for j,(leg,fx,surface,lift,planted) in enumerate(targets):
                dx=fx-leg['soleoffset']-(xx+leg['hipoffset'])
                dy=surface+lift+leg['sole']-(ground+bounce+leg['hipheight'])
                # Retain the natural outward curve of the exact reference in
                # stationary poses. For lateral walking, both knees face ahead.
                side=1 if walking else (-1 if j==0 else 1)
                a,b,dist=solve_leg(leg,dx,dy,side)
                r1=a-leg['rest1'];r2=b+leg['rest1']-leg['rest2']
                key(leg['hip'],f,rot=math.degrees(r1))
                key(leg['knee'],f,rot=math.degrees(r2))
                key(leg['ankle'],f,rot=-math.degrees(r1+r2))
                key(leg['target'],f,loc=(fx,surface+lift,r['depth']))
                # Numerical confirmation that transformed ankle/sole equals target.
                actual_x=xx+leg['hipoffset']+leg['L1']*math.sin(a)+leg['L2']*math.sin(a+b)+leg['soleoffset']
                actual_y=ground+bounce+leg['hipheight']-leg['L1']*math.cos(a)-leg['L2']*math.cos(a+b)-leg['sole']
                err=math.hypot(actual_x-fx,actual_y-(surface+lift))*100
                max_error=max(max_error,err)
                if planted: errors.append(err)
                strength=max(.20,1-lift/(.13*h))
                for idx,sh in enumerate(leg['shadows']):
                    key(sh,f,loc=(fx,surface-.014,r['depth']-.10+idx*.001),scale=(strength,strength,1))
            assert any(tg[4] for tg in targets), 'Both feet lost their contact'
        for j,(shoulder,elbow) in enumerate(r['arms']):
            side=1 if j==0 else -1
            q=p+j*math.pi
            if bird:
                shoulderrot=side*(18+30*math.sin(p*2))
                elbowrot=0
            else:
                shoulderrot=side*(77+(24*math.sin(q) if walking else 7*math.sin(t*2+phase)))
                elbowrot=side*(10+16*max(0,math.sin(q)) if walking else 12)
                if mode=='call' and talk:
                    shoulderrot=side*(16+12*math.sin(t*5));elbowrot=side*(49+20*math.sin(t*5))
                elif mode=='listen':
                    if j==1:shoulderrot=side*30;elbowrot=side*88
                elif mode=='talk' and talk:
                    if j==0:shoulderrot=side*(38+18*math.sin(t*4));elbowrot=side*(20+26*math.sin(t*4))
                elif mode=='sing':
                    shoulderrot=side*(45+18*math.sin(t*4+phase));elbowrot=side*28
                elif mode=='help' and j==1:
                    shoulderrot=side*(34+9*math.sin(p));elbowrot=side*14
                elif mode=='reach' and j==1:
                    shoulderrot=side*(18+10*math.sin(t*2));elbowrot=side*30
            key(shoulder,f,rot=shoulderrot);key(elbow,f,rot=elbowrot)
        for j,w in enumerate(r['wings']):
            key(w,f,rot=(1 if j%2==0 else -1)*(9+16*math.sin(t*math.tau*3+j*.4)),scale=(.9+.1*math.cos(t*math.tau*3),1,1))
        key(r['head'],f,rot=(4*math.sin(q) if walking else 5*math.sin(t*2+phase)+(2.5*math.sin(t*7) if talk else 0)))
        a=(.12+.92*abs(math.sin(t*math.tau*4.6+phase)) if talk else (.12+.26*abs(math.sin(t*math.tau*2+phase)) if mode=='sing' else .045))
        key(r['mouth'],f,scale=(.78+.22*a,a,1))
    if not flying:
        drift=0
        for poses in plant_positions.values():
            by={}
            for cycle,fx,fy in poses:
                if cycle in by: drift=max(drift,math.hypot(fx-by[cycle][0],fy-by[cycle][1])*100)
                else:by[cycle]=(fx,fy)
        stats=dict(character=r['name'],terrain=r['profile'],action=mode,planted_frames=len(errors),max_stance_error_px=round(max(errors),6),max_foot_target_error_px=round(max_error,6),max_stance_drift_px=round(drift,6))
        assert max_error<.1,stats
        assert drift<.001,stats
        CONTACT_REPORT.append(stats)
    return r
def make_feather(scene):
    root=empty(scene,'Silver feather • flutter control',(0,0,.16))
    pts=[(-.045,-.48,0),(-.10,-.32,0),(-.16,-.22,0),(-.13,-.20,0),(-.19,-.10,0),(-.22,.07,0),(-.19,.07,0),(-.19,.18,0),(-.13,.30,0),(.06,.49,0),(.17,.31,0),(.19,.23,0),(.15,.14,0),(.17,.08,0),(.11,-.08,0),(.07,-.12,0),(.085,-.18,0),(.015,-.34,0)]
    o=obj_mesh(scene,'Floating silver feather',pts,[tuple(range(len(pts)))],feathermat);o.parent=root
    shaft=obj_mesh(scene,'Feather central shaft',[(-.02,-.45,.01),(.015,-.45,.01),(.06,.43,.01),(.03,.41,.01)],[(0,1,2,3)],featherline);shaft.parent=root
    for j in range(6):
        y=-.22+j*.105
        for side in [-1,1]:
            x=side*(.06+.065*math.sin((j+1)/7*math.pi))
            vein=obj_mesh(scene,'Feather barb',[(-.005,y,.02),(x,y+.11,.02),(x+.006,y+.115,.02),(.003,y+.008,.02)],[(0,1,2,3)],featherline);vein.parent=root
    for f in range(1,END+1):
        t=(f-1)/FPS;key(root,f,rot=27*math.sin(t*2.7),loc=(.4+.25*math.sin(t*2),2-0.48*t,.7))
def shot(scene,name,bg,cast):
    scene.name=name;camera(scene);background(scene,bg)
    for j,(n,h,x,g,mode,travel,phase,who) in enumerate(cast):
        R=rig(scene,n,h,x,g,j*.24,('stream.middle' if n=='Tamu' else 'stream.near') if bg=='stream' else bg)
        animate(R,mode,travel,phase,who)
    scene.frame_set(13)
    scene.render.filepath='//clips/'+name.split(' • ')[0].replace('ACTION ','').replace(' ','_')+'.mp4'
    return scene
# All exact six user-provided reference characters take animated roles.
specs=[
("ACTION 01 • Across the Mist","mist",[('Tamu',3.35,-1.85,-2.05,'walk',3.9,0,0),('Mara',3.55,1.15,-2.05,'walk',3.9,1.7,0)]),
("ACTION 02 • Mara Calls","mist",[('Tamu',3.50,-2.0,-2.0,'listen',0,.8,0),('Mara',3.72,1.9,-2.04,'call',0,0,0)]),
("ACTION 03 • Listen to the Bellbird","bellbird",[('Tamu',3.38,-1.88,-2.05,'listen',0,0,0),('Mara',3.5,.98,-2.05,'talk',0,1,1),('Pip',1.6,3.87,.3,'sing',.4,1.2,0)]),
("ACTION 04 • The Silver Feather","bellbird",[('Tamu',3.40,-1.42,-2.08,'reach',0,0,0),('Mara',3.54,1.63,-2.08,'listen',0,1,0),('Luma',1.58,-4.38,.15,'sing',.65,2,0)]),
("ACTION 05 • Across the Stepping Stones","stream",[('Tamu',2.50,-.40,-1.56,'step',1.55,.2,0),('Mara',2.94,-3.93,-1.5,'help',1.70,1.9,0)]),
("ACTION 06 • The Lesson","sunrise",[('Tamu',3.60,-1.9,-2.0,'talk',0,.6,1),('Mara',3.85,1.92,-2.05,'talk',0,1.4,2)]),
("ACTION 07 • Friends on the Trail","sunrise",[('Zuri',3.0,-4.75,-2.05,'walk',1.15,.8,0),('Tamu',2.7,-2.70,-2.05,'walk',1.15,1.8,0),('Mara',2.85,-.42,-2.05,'walk',1.15,0,0),('Kito',3.08,2.04,-2.05,'walk',1.15,.8,0),('Pip',1.45,4.75,.55,'sing',.3,.8,0),('Luma',1.25,3.51,.68,'sing',.25,1.8,0)]),
("ACTION 08 • The Friendship Chorus","sunrise",[('Zuri',3.0,-4.75,-2.02,'sing',0,1.4,0),('Tamu',2.70,-2.66,-2.02,'sing',0,0,0),('Mara',2.86,-.37,-2.02,'sing',0,1,0),('Kito',3.1,2.02,-2.05,'sing',0,2,0),('Pip',1.45,4.75,.55,'sing',.3,1.5,0),('Luma',1.25,3.50,.69,'sing',.25,2.2,0)]),
]
for i,(n,bg,cast) in enumerate(specs):
    sc=base_scene if i==0 else bpy.data.scenes.new(n)
    shot(sc,n,bg,cast)
    if i==3: make_feather(sc)
    print('Made scene',sc.name,len(sc.objects))
bpy.context.window.scene=base_scene
# Create useful named markers in each action scene.
for scene in bpy.data.scenes:
    scene.timeline_markers.new('ACTION starts',frame=1)
    scene.timeline_markers.new('ACTION ends',frame=END)
# Pack exact reference textures; preserve sources separately in cast folder.
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Character_Rigs.blend'))
bpy.ops.file.make_paths_relative()
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Character_Rigs.blend'))
(ROOT/'ground_contact_report.json').write_text(json.dumps(CONTACT_REPORT,indent=2))
print('RIGS_READY',len(bpy.data.scenes),len(bpy.data.objects))
