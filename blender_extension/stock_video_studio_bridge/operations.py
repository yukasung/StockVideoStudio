# SPDX-License-Identifier: GPL-3.0-or-later
"""Reviewed typed Blender operations. Importing performs no I/O."""
import hashlib
import math
import os
from pathlib import Path
import sys
from uuid import uuid4


def ensure(condition, message):
    if not condition:
        raise RuntimeError(message)


def _linked(path, stop):
    current = path
    while True:
        if os.path.lexists(current) and (current.is_symlink() or
                bool(getattr(current.lstat(), "st_file_attributes", 0) & 0x400)):
            return True
        if current == stop:
            return False
        current = current.parent


def contained(root, relative, *, exists=None):
    ensure(type(relative) is str and relative and "\\" not in relative,
           "Bridge paths must be relative forward-slash paths.")
    raw = Path(relative)
    ensure(not raw.is_absolute() and ".." not in raw.parts and "\x00" not in relative,
           "Unsafe bridge path.")
    root = Path(root).resolve()
    path = (root / raw).resolve()
    ensure(path.is_relative_to(root) and not _linked(path, root), "Bridge path escaped workspace.")
    if exists is True:
        ensure(path.is_file(), "Bound input is missing.")
    if exists is False:
        ensure(not os.path.lexists(path), "Output already exists.")
    return path


def fingerprint(path, relative):
    hasher = hashlib.sha256()
    size = 0
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            size += len(block)
            hasher.update(block)
    return {"path": relative, "sha256": hasher.hexdigest(), "bytes": size}


def verify_binding(root, item):
    ensure(type(item) is dict and set(item) == {"path", "sha256", "bytes"},
           "Invalid source binding.")
    path = contained(root, item["path"], exists=True)
    ensure(fingerprint(path, item["path"]) == item, "Source binding changed.")
    return path


def build_info(bpy):
    version = list(bpy.app.version)
    ensure((5, 3, 0) <= tuple(version) < (6, 0, 0), "Unsupported Blender version.")
    scene = bpy.context.scene
    engines = []
    for name in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
        try:
            scene.render.engine = name
            engines.append(name)
        except (TypeError, ValueError):
            pass
    ensure(engines, "No supported Eevee engine.")
    build_hash = bpy.app.build_hash
    if isinstance(build_hash, bytes):
        build_hash = build_hash.decode("ascii", "replace")
    return {"version": version, "build_hash": str(build_hash),
            "bundled_python": sys.version.split()[0], "engine_id": engines[0],
            "view_transform": scene.view_settings.view_transform,
            "look": scene.view_settings.look}


def inventory(bpy, root):
    root = Path(root).resolve()
    dependencies = []
    for raw in bpy.utils.blend_paths(absolute=True, packed=True, local=False):
        path = Path(raw).resolve()
        ensure(path.is_relative_to(root) and not _linked(path, root),
               "External dependency escaped workspace.")
        ensure(path.is_file(), "External dependency is missing.")
        dependencies.append(path.relative_to(root).as_posix())
    drivers = 0
    animated = []
    simulation = []
    external_outputs = []
    for family in ("objects", "materials", "node_groups", "meshes", "cameras",
                   "lights", "worlds", "scenes", "shape_keys"):
        blocks = list(getattr(bpy.data, family, ()))
        blocks += [b.node_tree for b in blocks if getattr(b, "node_tree", None)]
        for block in blocks:
            animation = getattr(block, "animation_data", None)
            if animation:
                drivers += len(animation.drivers)
                if animation.action or len(animation.nla_tracks):
                    animated.append(block.name)
    ensure(bpy.context.scene.rigidbody_world is None, "Rigid body simulation is unsupported.")
    for obj in bpy.data.objects:
        for modifier in obj.modifiers:
            if modifier.type in ("FLUID", "CLOTH", "SOFT_BODY", "PARTICLE_SYSTEM",
                    "DYNAMIC_PAINT", "MESH_SEQUENCE_CACHE", "MESH_CACHE", "OCEAN",
                    "WAVE", "BUILD"):
                simulation.append(obj.name)
    trees = list(bpy.data.node_groups)
    for family in ("materials", "worlds", "scenes"):
        trees += [b.node_tree for b in getattr(bpy.data, family)
                  if getattr(b, "node_tree", None)]
    for tree in trees:
        if any(node.bl_idname in ("GeometryNodeSimulationInput", "GeometryNodeSimulationOutput",
                "GeometryNodeInputSceneTime", "ShaderNodeScript", "GeometryNodeBake")
                for node in tree.nodes):
            simulation.append(tree.name)
        if any(node.bl_idname == "CompositorNodeOutputFile" for node in tree.nodes):
            external_outputs.append(tree.name)
    return {"dependencies": sorted(set(dependencies)),
            "animated_blocks": sorted(set(animated)), "drivers": drivers,
            "simulation": sorted(set(simulation)),
            "autoexec_failed": bool(getattr(bpy.app, "autoexec_fail", False)),
            "external_output_nodes": sorted(set(external_outputs)),
            "objects": sorted(bpy.data.objects.keys()),
            "camera": bpy.context.scene.camera.name if bpy.context.scene.camera else None}


def open_source(bpy, root, source):
    path = verify_binding(root, source)
    result = bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    ensure("FINISHED" in result, "Source did not open.")
    return inventory(bpy, root)


def procedural(bpy, adapter):
    ensure(adapter in ("procedural-orbit", "object-reveal"), "Unsupported adapter.")
    from mathutils import Vector
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    bpy.ops.mesh.primitive_plane_add(size=12)
    bpy.context.object.name = "SVS_Ground"
    bpy.ops.object.camera_add(location=(7, -9, 6))
    camera = bpy.context.object
    camera.name = "SVS_Camera"
    camera.rotation_euler = (Vector((0, 0, 1)) - camera.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = camera
    bpy.ops.object.light_add(type="AREA", location=(2, -3, 7))
    bpy.context.object.data.energy = 1200
    bpy.context.object.data.shape = "DISK"
    bpy.context.object.data.size = 5
    if adapter == "object-reveal":
        bpy.ops.mesh.primitive_cube_add(size=1.5, location=(0, 0, -1))
        bpy.context.object.name = "SVS_Subject"
    else:
        bpy.ops.object.empty_add()
        pivot = bpy.context.object
        pivot.name = "SVS_Pivot"
        for index in range(3):
            angle = index * math.tau / 3
            bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=.5,
                location=(2 * math.cos(angle), 2 * math.sin(angle), 1.5))
            bpy.context.object.parent = pivot


def motion_value(frame, frames, motion):
    phase = (frame - 1) / frames
    if motion["kind"] == "rotation-range":
        fraction = max(0., min(1., (frame - 1) / (frames - 1)))
        return motion["base"] + motion["amplitude"] * fraction
    if motion["kind"] == "rotation":
        return motion["base"] + math.tau * motion["cycles"] * phase
    if motion["kind"] == "oscillation":
        return motion["base"] + motion["amplitude"] * math.sin(math.tau * motion["cycles"] * phase)
    if motion["kind"] == "reveal":
        phase = max(0.0, min(1.0, (frame - 1) / (frames - 1)))
        return motion["base"] + motion["amplitude"] * (phase * phase * (3 - 2 * phase))
    raise RuntimeError("Unsupported motion kind.")


def configure(bpy, settings, motions):
    expected = {"frames", "fps_num", "fps_den", "clip_kind", "width", "height",
                "engine_id", "view_transform", "look", "exposure"}
    ensure(type(settings) is dict and set(settings) == expected, "Invalid scene settings.")
    ensure(2 <= settings["frames"] <= 1800 and
           (settings["width"], settings["height"]) == (3840, 2160),
           "Unsupported scene bounds.")
    scene = bpy.context.scene
    scene.render.engine = settings["engine_id"]
    scene.render.resolution_x = settings["width"]
    scene.render.resolution_y = settings["height"]
    scene.render.resolution_percentage = 100
    scene.render.fps = settings["fps_num"]
    scene.render.fps_base = settings["fps_den"]
    scene.frame_start = 1
    scene.frame_end = settings["frames"]
    scene.view_settings.view_transform = settings["view_transform"]
    scene.view_settings.look = settings["look"]
    scene.view_settings.exposure = settings["exposure"]
    scene.view_settings.gamma = 1
    ensure(scene.camera is not None, "Scene needs a camera.")
    ensure(type(motions) is list and 1 <= len(motions) <= 32, "Invalid motion count.")
    for motion in motions:
        ensure(type(motion) is dict and set(motion) ==
               {"object", "kind", "axis", "base", "amplitude", "cycles"},
               "Invalid motion declaration.")
        obj = bpy.data.objects.get(motion["object"])
        ensure(obj is not None and motion["kind"] in ("rotation", "rotation-range", "oscillation", "reveal")
               and 0 <= motion["axis"] <= 2, "Unsupported motion control.")
        if motion["kind"] == "rotation-range":
            ensure(settings["clip_kind"] == "start-end" and motion["cycles"] == 1,
                   "Bounded rotation requires one start-end interval.")
        obj.animation_data_clear()
        prop = "rotation_euler" if motion["kind"] in ("rotation", "rotation-range") else "location"
        if prop == "rotation_euler":
            obj.rotation_mode = "XYZ"
        for frame in range(0, settings["frames"] + 3):
            getattr(obj, prop)[motion["axis"]] = motion_value(frame, settings["frames"], motion)
            obj.keyframe_insert(data_path=prop, index=motion["axis"], frame=frame)
        action = obj.animation_data.action
        try:
            curves = action.fcurves
        except AttributeError:
            slot = obj.animation_data.action_slot
            curves = action.layers[0].strips[0].channelbag(slot).fcurves
        for curve in curves:
            for point in curve.keyframe_points:
                point.interpolation = "LINEAR"
            curve.extrapolation = "LINEAR"
    scene.frame_set(1)


def measured_settings(bpy, clip_kind):
    scene = bpy.context.scene
    return {"frames": scene.frame_end, "fps_num": scene.render.fps,
            "fps_den": scene.render.fps_base, "width": scene.render.resolution_x,
            "height": scene.render.resolution_y, "engine_id": scene.render.engine,
            "view_transform": scene.view_settings.view_transform,
            "look": scene.view_settings.look,
            "exposure": round(scene.view_settings.exposure, 6), "clip_kind": clip_kind}


def _correlation(arguments):
    return {key: arguments[key] for key in ("job_id", "attempt_id", "binding_sha256")}


def execute(bpy, workspace_root, operation, arguments):
    ensure(arguments.get("autoexec") is False, "Auto execution must remain disabled.")
    root = Path(workspace_root).resolve()
    attempt = contained(root, arguments["attempt_root"])
    ensure(attempt.is_dir(), "Attempt root is missing.")
    if operation == "save_copy":
        source = verify_binding(root, arguments["source"])
        output = contained(root, arguments["output"], exists=False)
        ensure(arguments.get("overwrite") is False and output.is_relative_to(attempt)
               and source.is_relative_to(attempt) and source.suffix.lower() == ".blend"
               and output.suffix.lower() == ".blend", "Expected attempt-local Blender paths.")
        ensure(not bpy.data.is_dirty, "Save pending manual edits before opening a copy.")
        observed = open_source(bpy, root, arguments["source"])
        ensure(not any(observed[k] for k in ("drivers", "simulation", "autoexec_failed",
                   "external_output_nodes")), "Unsupported source.")
        scene = bpy.context.scene
        engine = scene.render.engine
        ensure(engine in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"), "Expected Eevee scene.")
        info = {"version": list(bpy.app.version), "build_hash": bpy.app.build_hash.decode(),
                "bundled_python": sys.version.split()[0], "engine_id": engine,
                "view_transform": scene.view_settings.view_transform, "look": scene.view_settings.look}
        # Same directory keeps remapped relative dependencies valid on publication.
        stage = output.with_name("save-stage-" + uuid4().hex + ".blend")
        ensure(not os.path.lexists(stage), "Save staging collision.")
        ensure("FINISHED" in bpy.ops.wm.save_as_mainfile(filepath=str(stage), copy=True,
               relative_remap=True, check_existing=False), "Blender save copy failed.")
        os.link(stage, output)  # exclusive publication even on a last-moment collision
        stage.unlink()  # only our staging link; published bytes remain
        return {**_correlation(arguments), "inventory": observed, "build": info,
                "scene": fingerprint(output, arguments["output"])}
    info = build_info(bpy)
    if operation == "inspect":
        observed = open_source(bpy, root, arguments["source"]) if arguments["source"] else inventory(bpy, root)
        return {**_correlation(arguments), "build": info, "inventory": observed}
    ensure(arguments.get("overwrite") is False, "Overwrite is forbidden.")
    output = contained(root, arguments["output"], exists=False)
    ensure(output.is_relative_to(attempt), "Output escaped attempt.")
    if operation == "construct":
        if arguments["adapter"] == "template":
            observed = open_source(bpy, root, arguments["source"])
            ensure(not observed["drivers"] and not observed["simulation"] and
                   not observed["autoexec_failed"] and not observed["external_output_nodes"],
                   "Unsupported source execution or simulation capability.")
        else:
            procedural(bpy, arguments["adapter"])
        configure(bpy, arguments["settings"], arguments["motion"])
        ensure(not output.exists(), "Output collision before save.")
        ensure("FINISHED" in bpy.ops.wm.save_as_mainfile(filepath=str(output),
               check_existing=False, relative_remap=True), "Scene save failed.")
        scene = fingerprint(output, arguments["output"])
        return {**_correlation(arguments), "build": build_info(bpy),
                "inventory": inventory(bpy, root), "scene": scene,
                "configured": measured_settings(bpy, arguments["settings"]["clip_kind"])}
    ensure(operation == "still", "Unsupported operation.")
    observed = open_source(bpy, root, arguments["source"])
    ensure(not observed["drivers"] and not observed["simulation"] and
           not observed["autoexec_failed"] and not observed["external_output_nodes"],
           "Unsafe reopened scene.")
    scene = bpy.context.scene
    old_media = scene.render.image_settings.media_type
    old_frame = scene.frame_current
    saved = (scene.render.resolution_x, scene.render.resolution_y,
             scene.render.resolution_percentage, scene.render.filepath,
             scene.render.image_settings.file_format)
    try:
        scene.frame_set(arguments["frame"])
        scene.render.resolution_x = arguments["width"]
        scene.render.resolution_y = arguments["height"]
        scene.render.resolution_percentage = 100
        scene.render.image_settings.media_type = "IMAGE"
        scene.render.image_settings.file_format = "PNG"
        scene.render.filepath = str(output)
        ensure(not output.exists(), "Output collision before render.")
        ensure("FINISHED" in bpy.ops.render.render(write_still=True), "Still render failed.")
        image = fingerprint(output, arguments["output"])
        image.update(width=arguments["width"], height=arguments["height"])
        names = sorted(bpy.data.objects.keys())[:256]
        transforms = {name: [round(float(value), 6)
                      for row in bpy.data.objects[name].matrix_world for value in row]
                      for name in names}
        ensure(bool(transforms), "No endpoint transforms available.")
        return {**_correlation(arguments), "build": build_info(bpy),
                "inventory": inventory(bpy, root), "image": image,
                "endpoint_transforms": transforms}
    finally:
        scene.render.image_settings.media_type = old_media
        (scene.render.resolution_x, scene.render.resolution_y,
         scene.render.resolution_percentage, scene.render.filepath,
         scene.render.image_settings.file_format) = saved
        scene.frame_set(old_frame)
