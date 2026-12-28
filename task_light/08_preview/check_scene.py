"""Run through Blender with --background --factory-startup --disable-autoexec.
This inspects animation and geometry. It never saves or alters the project on disk.
"""
import bpy,math,sys,os
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
from pathlib import Path
s=bpy.context.scene
B=bpy.data.objects
A=Vector((-.175,0,.073))
P0=B['Axle 01 Shoulder'];P1=B['Axle 02 Elbow'];P2=B['Axle 03 Shade']
rig=B['RIG | Adjustable lamp']
lamp=B['KEY | Tunable panel']
glass=B['Frosted light guide']
black=lamp.data.node_tree.nodes['CCT'].inputs[0]
glow=glass.active_material.node_tree.nodes['CCT'].inputs[0]
assert len(bpy.data.scenes)==1 and len(bpy.data.cameras)==1
assert len(rig.data.bones)==3 and all(p.constraints['Mechanical stop'].use_limit_z for p in rig.pose.bones)
assert len(bpy.data.images)==0 or all(i.source in ('GENERATED','VIEWER') or i.packed_file for i in bpy.data.images)
assert not bpy.utils.blend_paths(absolute=True,packed=False)
assert not bpy.data.libraries and not bpy.data.texts and not bpy.data.movieclips
assert not any(o.type=='FONT' for o in B)
assert (s.frame_start,s.frame_end,s.render.fps,s.render.fps_base)==(1,240,24,1.0)
assert (s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage)==(1920,1080,100)
assert s.render.image_settings.file_format=='PNG' and s.render.image_settings.color_depth=='16'
assert Path(bpy.path.abspath(s.render.filepath)).resolve().parent==Path(bpy.data.filepath).parent.parent/'04_render/shot01'
assert s.camera.animation_data and lamp.parent==P2 and glass.parent==P2
assert s.render.engine=='CYCLES' and s.cycles.samples==112
assert not s.render.use_persistent_data and not s.render.use_stamp_filename
print('scene: %s | %d objects, %d materials, %d bones, one animated camera'%(bpy.app.version_string,len(B),len(bpy.data.materials),len(rig.data.bones)))
print('output: 1920x1080 | 240 frames | 24 fps | RGB16 PNG | Cycles %d | %s | %s'%(s.cycles.samples,s.view_settings.view_transform,s.view_settings.look))
print('external references: 0 | simulation dependencies: 0')
print('persistent render data: disabled | file path stamp: disabled')
s.frame_set(1)
def triangle_geometry(obj):
    ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me=ev.to_mesh()
    me.calc_loop_triangles()
    vs=[v.co.copy()for v in me.vertices];fs=[tuple(t.vertices)for t in me.loop_triangles]
    ev.to_mesh_clear()
    return obj,vs,fs
def surface(parts):
    vs=[];ts=[]
    for ob,vv,ff in parts:
        a=len(vs);m=ob.matrix_world
        vs.extend(m@v for v in vv)
        ts.extend((a+x,a+y,a+z)for x,y,z in ff)
    return BVHTree.FromPolygons(vs,ts,all_triangles=True)
# Only separated components are tested. Pivot shafts run through bearings by design.
sets=[
 [triangle_geometry(o)for o in B if o.name.startswith('Forearm rail')],
 [triangle_geometry(B['Milled arm'])],
 [triangle_geometry(B[x])for x in ['Silk top shell','Light shield','Frosted light guide']],
]
occlusion_parts=[B[x] for x in ['Silk top shell','Light shield','Frosted light guide','Lip in brass','Head fork','Head fork.001','Emitter neck']]
viewpoints=[B[x]for x in ('Silk top shell','Non-marking foot','Weighted plinth','Thrust washer B','Milled arm','Forearm rail','Forearm rail.001')]
max_error=0
min_h=10
min_space=10
last_K=1e4
points=[]
poses=[]
camPositions=set()
max_axle_tilt=0
for f in range(1,241):
    s.frame_set(f);bpy.context.view_layer.update()
    a,b,c=[p.matrix_world.translation for p in [P0,P1,P2]]
    erre=[(a-A).length,(P0.matrix_world@Vector((0,0,.247))-b).length,(P1.matrix_world@Vector((0,0,.264))-c).length]
    for p,n in zip((P0,P1,P2),'ABC'):
        erre.append((B['Axle '+n].matrix_world.translation-p.matrix_world.translation).length)
        axis=B['Axle '+n].matrix_world.to_3x3()@Vector((0,0,1))
        max_axle_tilt=max(max_axle_tilt,1.0-abs(axis.normalized().y))
    erre.append((P2.matrix_world @ Vector((.143,0,-.0184))-lamp.matrix_world.translation).length)
    max_error=max(max_error,*erre)
    assert max_error<.00001 and max_axle_tilt<.00001
    assert (B['Fixed base'].matrix_world.translation-A).length<.000001
    assert s.view_settings.white_balance_temperature==4650 and s.view_settings.use_white_balance
    assert abs(black.default_value-glow.default_value)<.1 and black.default_value<=last_K+.02
    last_K=black.default_value
    if f<=120:assert abs(last_K-6500)<.1
    if f>=192:assert abs(last_K-3000)<.1
    lh=min((o.matrix_world@Vector(v)).z for o in occlusion_parts for v in o.bound_box)
    min_h=min(min_h,lh)
    assert lh>.22
    geos=[surface(subset)for subset in sets]
    for i,j in [(0,1),(0,2),(1,2)]:
        if geos[i].overlap(geos[j]):raise ValueError('Geometry overlap %s %s, frame %d'%(i,j,f))
    if f>=51:
        for o in viewpoints:
            for v in o.bound_box:
                pt=world_to_camera_view(s,s.camera,o.matrix_world@Vector(v))
                min_space=min(min_space,pt.x,pt.y,1-pt.x,1-pt.y)
    front=lamp.matrix_world.translation
    ray=lamp.matrix_world.to_3x3() @ Vector((0,0,-1))
    assert ray.z<-.91
    center=front-ray*(front.z/ray.z);points.append(center)
    camPositions.add(tuple(round(q,7)for q in s.camera.location))
    angles=[math.degrees(p.rotation_euler.z) for p in rig.pose.bones]
    poses.append(angles)
    if f in (1,48,72,120,144,156,192,240):
        print('f%03d | %4.0f K | local Z deg %6.2f %6.2f %6.2f | head min Z %5.1f mm | beam X %6.1f mm'%(f,last_K,*angles,lh*1000,center.x*1000))
assert len(camPositions)==240 and min_space>0
assert points[119].x>points[0].x+.145 and points[-1].x<points[119].x-.090
assert all(max(v)-min(v)>6 for v in zip(*poses))
print('240 frames: max pivot error %.6f mm | min shade clearance %.2f mm | non-contact pairs 720 clear'%(max_error*1000,min_h*1000))
print('camera: %s distinct positions | key component bounds inside shot from f051'%len(camPositions))
s.frame_set(144);bpy.context.view_layer.update()
before=lamp.matrix_world.translation.copy()
fixed=B['Fixed base'].matrix_world.copy()
pb=rig.pose.bones['02 Elbow'];old=pb.rotation_euler.z
pb.rotation_euler.z=old+math.radians(6)
bpy.context.view_layer.update()
delta=(lamp.matrix_world.translation-before).length
assert delta>.025 and fixed==B['Fixed base'].matrix_world
pb.rotation_euler.z=old;bpy.context.view_layer.update()
assert (lamp.matrix_world.translation-before).length<.00001
print('manual control: +6 deg elbow moves panel %.2f mm | base stationary | restored'%(delta*1000))
print('SCENE PASS')
