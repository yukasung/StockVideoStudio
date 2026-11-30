"""Reviewed built-in Blender adapter. No imported text blocks or arbitrary eval.

Only this script is explicitly executed; untrusted .blend auto-execution is off.
Real Blender integration must pass on the selected host before certification.
"""
import json
import math
import os
from pathlib import Path
import sys

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from scene_math import value, physical_state


def ensure(condition,message):
    if not condition:raise RuntimeError(message)


def emit(path,value):
    with open(path,'x',encoding='utf-8') as target:json.dump(value,target,sort_keys=True,indent=2)


def contained(path,root):
    path=Path(path)
    ensure(path.is_absolute() and not any(p.is_symlink() for p in (path,*path.parents)),'Linked/nonabsolute adapter path.')
    ensure(path.resolve().is_relative_to(Path(root).resolve()),'Dependency/output escapes attempt.')
    return path


def build_info(bpy):
    version=list(bpy.app.version)
    ensure((4,2,0)<=tuple(version)<(6,0,0),'Unsupported Blender version range.')
    # Setting the actual scene enum verifies the ID at runtime; never assume a generic EEVEE label.
    engines=[]
    for name in ('BLENDER_EEVEE_NEXT','BLENDER_EEVEE'):
        try:bpy.context.scene.render.engine=name;engines.append(name)
        except (TypeError,ValueError):pass
    ensure(engines,'No usable Eevee engine in this build.')
    return {'version':version,'build_hash':bpy.app.build_hash.decode('ascii','replace'),
            'bundled_python':sys.version.split()[0],'engine_id':engines[0],
            'view_transform':bpy.context.scene.view_settings.view_transform,'look':bpy.context.scene.view_settings.look}


def inventory(bpy,root):
    files=[]
    for raw in bpy.utils.blend_paths(absolute=True,packed=True,local=False):
        path=contained(raw,root);ensure(path.is_file(),'Missing external dependency.')
        files.append(path.relative_to(Path(root)).as_posix())
    drivers=0;animated=[];simulation=[];external_outputs=[]
    for group in ('objects','materials','node_groups','meshes','cameras','lights','worlds','scenes','shape_keys'):
        blocks=list(getattr(bpy.data,group,()))
        blocks += [b.node_tree for b in blocks if getattr(b,'node_tree',None) is not None]
        for block in blocks:
            animation=getattr(block,'animation_data',None)
            if animation:
                drivers+=len(animation.drivers)
                if animation.action or len(animation.nla_tracks):animated.append(block.name)
    ensure(bpy.context.scene.rigidbody_world is None,'Rigid body simulation is unsupported.')
    for obj in bpy.data.objects:
        for mod in obj.modifiers:
            if mod.type in ('FLUID','CLOTH','SOFT_BODY','PARTICLE_SYSTEM','DYNAMIC_PAINT','MESH_SEQUENCE_CACHE','MESH_CACHE','OCEAN','WAVE','BUILD'):simulation.append(obj.name)
    node_trees=list(bpy.data.node_groups)
    for family in ('materials','worlds','scenes'):
        node_trees += [block.node_tree for block in getattr(bpy.data,family) if getattr(block,'node_tree',None) is not None]
    for group in node_trees:
        if any(node.bl_idname in ('GeometryNodeSimulationInput','GeometryNodeSimulationOutput','GeometryNodeInputSceneTime','ShaderNodeScript','GeometryNodeBake') for node in group.nodes):simulation.append(group.name)
        if any(node.bl_idname=='CompositorNodeOutputFile' for node in group.nodes):external_outputs.append(group.name)
    return {'dependencies':sorted(set(files)),'animated_blocks':sorted(set(animated)),
            'drivers':drivers,'simulation':simulation,'autoexec_failed':bool(getattr(bpy.app,'autoexec_fail',False)),'external_output_nodes':external_outputs,'objects':sorted(bpy.data.objects.keys()),
            'camera':bpy.context.scene.camera.name if bpy.context.scene.camera else None}


def open_copy(bpy,path,root):
    path=contained(path,root);ensure(path.is_file(),'Scene input missing.')
    ensure('FINISHED' in bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False),'Source file did not open.')
    return inventory(bpy,root)


def procedural(bpy,adapter):
    from mathutils import Vector
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    bpy.ops.mesh.primitive_plane_add(size=12);bpy.context.object.name='SVS_Ground'
    bpy.ops.object.camera_add(location=(7,-9,6));camera=bpy.context.object;camera.name='SVS_Camera'
    camera.rotation_euler=(Vector((0,0,1))-camera.location).to_track_quat('-Z','Y').to_euler()
    bpy.context.scene.camera=camera
    bpy.ops.object.light_add(type='AREA',location=(2,-3,7));bpy.context.object.data.energy=1200;bpy.context.object.data.shape='DISK';bpy.context.object.data.size=5
    if adapter=='object-reveal':
        bpy.ops.mesh.primitive_cube_add(size=1.5,location=(0,0,-1));bpy.context.object.name='SVS_Subject'
    else:
        bpy.ops.object.empty_add();pivot=bpy.context.object;pivot.name='SVS_Pivot'
        for i in range(3):
            a=i*math.tau/3
            bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,radius=.5,location=(2*math.cos(a),2*math.sin(a),1.5))
            bpy.context.object.parent=pivot


def configure(bpy,settings,motions):
    scene=bpy.context.scene;scene.render.engine=settings['engine_id']
    scene.render.resolution_x=settings['width'];scene.render.resolution_y=settings['height'];scene.render.resolution_percentage=100
    scene.render.fps=settings['fps_num'];scene.render.fps_base=settings['fps_den']
    scene.frame_start=1;scene.frame_end=settings['frames']
    scene.view_settings.view_transform=settings['view_transform'];scene.view_settings.look=settings['look']
    scene.view_settings.exposure=settings['exposure'];scene.view_settings.gamma=1
    if hasattr(scene.render,'use_motion_blur'):scene.render.use_motion_blur=False
    ensure(scene.camera is not None,'Scene needs a camera.')
    for motion in motions:
        obj=bpy.data.objects.get(motion['object']);ensure(obj is not None,'Declared control object missing.')
        obj.animation_data_clear()  # only explicitly approved transform controls on the disposable copy
        prop='rotation_euler' if motion['kind'] in ('rotation','rotation-range') else 'location'
        if prop=='rotation_euler':obj.rotation_mode='XYZ'
        for frame in range(0,settings['frames']+3):
            getattr(obj,prop)[motion['axis']]=value(frame,settings['frames'],motion)
            obj.keyframe_insert(data_path=prop,index=motion['axis'],frame=frame)
        # Blender 4.2+ legacy action API is used only when available; unsupported
        # builds must fail rather than silently leave Bezier easing at a loop seam.
        action=obj.animation_data.action
        try:curves=action.fcurves
        except AttributeError:
            slot=obj.animation_data.action_slot
            curves=action.layers[0].strips[0].channelbag(slot).fcurves
        for curve in curves:
            for point in curve.keyframe_points:point.interpolation='LINEAR'
            curve.extrapolation='LINEAR'
    scene.frame_set(1)


def measured_settings(bpy,clip_kind):
    scene=bpy.context.scene
    return {'frames':scene.frame_end,'fps_num':scene.render.fps,'fps_den':scene.render.fps_base,
            'width':scene.render.resolution_x,'height':scene.render.resolution_y,'engine_id':scene.render.engine,
            'view_transform':scene.view_settings.view_transform,'look':scene.view_settings.look,
            'exposure':round(scene.view_settings.exposure,6),'clip_kind':clip_kind}


def smoke(bpy,output,settings,motions):
    scene=bpy.context.scene;saved=(scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage)
    states=[];images=[]
    scene.render.resolution_x=320;scene.render.resolution_y=180;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGBA';scene.render.image_settings.color_depth='8'
    try:
        for frame in (1,settings['frames']+1 if settings['clip_kind']=='loop' else settings['frames']):
            scene.frame_set(frame)
            names={m['object'] for m in motions}|{scene.camera.name}
            states.append({name:[round(float(v),6) for row in bpy.data.objects[name].matrix_world for v in row] for name in sorted(names)})
            image=output/f'smoke-{frame}.png';ensure(not image.exists(),'Smoke output already exists.')
            scene.render.filepath=str(image);bpy.ops.render.render(write_still=True);images.append(str(image))
    finally:
        scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage=saved;scene.frame_set(1)
    return {'images':images,'frames':[1,settings['frames']+1 if settings['clip_kind']=='loop' else settings['frames']],
            'endpoint_transforms':states,'scope':'bounded technical smoke only; visual/temporal review deferred'}


def main():
    import bpy
    args=sys.argv[sys.argv.index('--')+1:];request_path=Path(args[0]);request=json.loads(request_path.read_text())
    root=Path(request['attempt_root']);report=contained(request['report'],root)
    info=build_info(bpy);action=request['action']
    if action=='probe':result={'build':info}
    elif action=='inspect':
        result={'build':info,'inventory':open_copy(bpy,request['source'],request['source_root'])}
    else:
        settings=request['settings'];motions=request['motion'];out=contained(request['output'],root)
        if action=='build':
            ensure(not out.exists(),'Scene output already exists.')
            if request['adapter']=='template':
                observed=open_copy(bpy,request['source'],request['source_root'])
                ensure(not observed['drivers'] and not observed['simulation'] and not observed['autoexec_failed'] and not observed['external_output_nodes'],'Unsupported source execution/simulation capability.')
                ensure(set(observed['animated_blocks'])<={m['object'] for m in motions},'Unaccounted existing animation.')
            else:procedural(bpy,request['adapter'])
            configure(bpy,settings,motions)
            ensure('FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(out),check_existing=False,relative_remap=True),'Scene save failed.')
            result={'build':info,'inventory':inventory(bpy,root),'scene':str(out),'configured':measured_settings(bpy,settings['clip_kind'])}
        elif action=='smoke':
            observed=open_copy(bpy,request['source'],request['source_root'])
            ensure(not observed['drivers'] and not observed['simulation'] and not observed['autoexec_failed'] and not observed['external_output_nodes'],'Unsafe reopened scene.')
            ensure(measured_settings(bpy,settings['clip_kind'])==settings,'Reopened settings differ from plan.')
            result={'build':info,'inventory':inventory(bpy,request['source_root']),
                    'smoke':smoke(bpy,out,settings,motions)}
        else:raise RuntimeError('Unknown trusted adapter operation.')
    emit(report,{'schema_version':1,'action':action,'ok':True,**result})


if __name__=='__main__':main()
