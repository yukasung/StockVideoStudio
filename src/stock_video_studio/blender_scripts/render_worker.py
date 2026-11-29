"""Phase 5 single-frame adapter; opens only a copied registered scene."""
import json
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
import worker as scene_adapter


def main():
    import bpy
    request=json.loads(Path(sys.argv[sys.argv.index('--')+1]).read_text())
    root=Path(request['attempt_root']);output=scene_adapter.contained(request['output'],root)
    scene_adapter.ensure(not output.exists(),'Frame output already exists.')
    build=scene_adapter.build_info(bpy)
    inventory=scene_adapter.open_copy(bpy,request['source'],request['source_root'])
    scene_adapter.ensure(not inventory['drivers'] and not inventory['simulation'] and not inventory['autoexec_failed'] and not inventory['external_output_nodes'],'Unsupported render capabilities.')
    expected=request['settings'];scene=bpy.context.scene
    scene_adapter.ensure(scene.frame_start==1 and scene.render.resolution_percentage==100,'Frame range/resolution scale differs from delivery contract.')
    scene_adapter.ensure(scene_adapter.measured_settings(bpy,expected['clip_kind'])==expected,'Saved Scene settings differ from approved scope.')
    scene_adapter.ensure(scene.display_settings.display_device=='sRGB' and not scene.render.film_transparent,'Explicit opaque sRGB PNG source required.')
    scene_adapter.ensure(not getattr(scene.render,'use_motion_blur',False),'Only reviewed no-motion-blur/no-warmup mode is enabled.')
    index=request['index'];scene_adapter.ensure(type(index) is int and 1<=index<=expected['frames'],'Frame out of range; never deliver N+1.')
    scene.frame_set(index);scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGBA';scene.render.image_settings.color_depth='8'
    scene.render.filepath=str(output);bpy.ops.render.render(write_still=True)
    scene_adapter.emit(request['report'],{'schema_version':1,'action':'render-frame','ok':True,'build':build,
        'frame':{'index':index,'output':str(output),'inventory':inventory,'source_transfer':'iec61966-2-1'}})


if __name__=='__main__':main()
