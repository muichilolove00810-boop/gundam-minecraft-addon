# blender -b --factory-startup --python blender_build.py -- <출력폴더> [draft]
import bpy, bmesh, sys, os, numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from mathutils import Matrix, Vector
import model as M, textures as T
from hull import hull
out=os.path.abspath(sys.argv[sys.argv.index('--')+1]); draft='draft' in sys.argv
tex=os.path.join(out,'textures'); os.makedirs(tex,exist_ok=True); T.build(tex)
for i,n in enumerate(T.PAL):
    _,h=T.make(n,93+i); g=(h*110+128)[...,None].repeat(3,2); T.png(f'{tex}/{n}_height.png',g)
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
TO=np.array([[1,0,0],[0,0,-1],[0,1,0]],float)     # (x,y,z)->(x,-z,y)
mats={}
for n in T.PAL:
    m=bpy.data.materials.new('NU_'+n); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']; L=nt.links.new
    im=nt.nodes.new('ShaderNodeTexImage'); im.image=bpy.data.images.load(f'{tex}/{n}.png'); L(im.outputs[0],b.inputs['Base Color'])
    b.inputs['Metallic'].default_value={'frame':.65,'silver':.75,'navy':.45,'sensor':0,'beam':0}.get(n,.3); b.inputs['Roughness'].default_value=.58
    if n in('sensor','beam','beam_y','flame','white_hot','fire'): L(im.outputs[0],b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=3 if n=='sensor' else 4
    else:
        hi=nt.nodes.new('ShaderNodeTexImage'); hi.image=bpy.data.images.load(f'{tex}/{n}_height.png'); hi.image.colorspace_settings.name='Non-Color'
        bu=nt.nodes.new('ShaderNodeBump'); bu.inputs['Strength'].default_value=.35; bu.inputs['Distance'].default_value=.03; L(hi.outputs[0],bu.inputs['Height']); L(bu.outputs[0],b.inputs['Normal'])
    mats[n]=m
names=list(T.PAL); objs={}
for part in M.ORDER:
    big=bmesh.new(); uv=big.loops.layers.uv.new('UVMap'); ts=3.2
    for k,(col,pts) in enumerate(M.PRIMS[part]):
        bm=hull(np.asarray(pts)); ext=np.ptp(np.asarray(pts),axis=0).min(); w=min(.045,ext*.18)
        if w>.015 and col not in('beam','dark'): bmesh.ops.bevel(bm,geom=bm.edges[:],offset=w,segments=1,affect='EDGES',profile=.5,clamp_overlap=True)
        bm.normal_update(); vs={v:big.verts.new(TO@np.array(v.co)) for v in bm.verts}
        for f in bm.faces:
            try: nf=big.faces.new([vs[v] for v in f.verts])
            except ValueError: continue
            nf.material_index=names.index(col); a=int(np.argmax(np.abs(f.normal)))
            for lp,v in zip(nf.loops,f.verts):
                x,y,z=v.co; lp[uv].uv={0:(z/ts,y/ts),1:(x/ts,z/ts),2:(x/ts,y/ts)}[a]
        bm.free()
    me=bpy.data.meshes.new(part); big.to_mesh(me); big.free()
    for n in names: me.materials.append(mats[n])
    o=bpy.data.objects.new(part,me); sc.collection.objects.link(o); objs[part]=o
T4=Matrix([list(r)+[0] for r in TO]+[[0,0,0,1]])
def setpose(pose):
    for n,(R,t,hide) in M.world(pose).items():
        m=Matrix([list(R[i])+[t[i]] for i in range(3)]+[[0,0,0,1]]); objs[n].matrix_world=T4@m@T4.inverted(); objs[n].hide_render=hide; objs[n].hide_viewport=hide
def pose(leg,r,l='stand',fun='stow',body=0): return {**M.LEGS[leg],**M.RIGHT[r],**M.LEFT[l],**M.FUN[fun],'_body':M.BODY[body]}
# 조명 / 배경
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.42,.48,.58,1); w.node_tree.nodes['Background'].inputs[1].default_value=.55
def sun(rot,e,c,a=.05):
    l=bpy.data.lights.new('sun','SUN'); l.energy=e; l.color=c; l.angle=a; o=bpy.data.objects.new('sun',l); o.rotation_euler=[np.radians(x) for x in rot]; sc.collection.objects.link(o)
sun((48,0,-32),3.6,(1,.97,.92)); sun((65,0,130),1.6,(.75,.85,1)); sun((70,0,60),.7,(1,1,1),.5)
me=bpy.data.meshes.new('floor'); me.from_pydata([(-300,-300,0),(300,-300,0),(300,300,0),(-300,300,0)],[],[(0,1,2,3)]); fl=bpy.data.objects.new('floor',me); sc.collection.objects.link(fl)
fm=bpy.data.materials.new('floor'); fm.use_nodes=True; fm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.10,.11,.125,1); fm.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.8; me.materials.append(fm)
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera=cam
r=sc.render; r.engine='BLENDER_EEVEE'; sc.eevee.taa_render_samples=16 if draft else 64; sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast' if 'AgX - Medium High Contrast' in [l.name for l in []] else 'None'
def shot(name,az,el,dist,tgt,lens=60,size=(900,1100)):
    if draft: size=(size[0]*2//3,size[1]*2//3)
    r.resolution_x,r.resolution_y=size; cam.data.lens=lens; a,e=np.radians(az),np.radians(el); t=Vector(tgt)
    cam.location=t+Vector((np.sin(a)*np.cos(e),-np.cos(a)*np.cos(e),np.sin(e)))*dist; cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler()
    r.filepath=f'{out}/render/{M.MECH}_{name}.png'; bpy.ops.render.render(write_still=True)
P=pose('stand','stand'); setpose(P)
bpy.ops.wm.save_as_mainfile(filepath=f'{out}/{M.MECH}.blend',compress=True)
if not draft:
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs.values():
        if not o.hide_viewport: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=f'{out}/{M.MECH}.glb',use_selection=True,export_apply=True); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=f'{out}/{M.MECH}.blend',compress=True)
c=(1.5,0,12.6)
shot('1_front',0,4,62,c); shot('2_back',180,4,62,(1.5,0,12.6)); shot('3_left',90,4,62,(0,1,12.6)); shot('4_hero',-32,6,60,c)
shot('5_head',-18,6,22,(0,0,19.6),70,(1000,900))
setpose(pose('walk_a','rifle')); shot('6_rifle',-48,3,64,(0,-2,12.5),size=(1100,1100))
setpose(pose('stand','saber')); shot('7_saber',-25,3,68,(-1,-2,13.5),size=(1100,1100))
setpose(pose('fly','rifle','raise','orbit_a')); shot('8_funnel',-20,2,78,(0,0,14.5),size=(1200,1100))
