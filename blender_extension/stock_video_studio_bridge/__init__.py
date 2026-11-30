# SPDX-License-Identifier: GPL-3.0-or-later
"""Blender extension entry point. Registration performs no file/network I/O."""
import bpy

from .runtime import BridgeRuntime, session_configuration


_runtime = None


class SVSBRIDGE_AP_preferences(bpy.types.AddonPreferences):
    bl_idname = __package__

    workspace_root: bpy.props.StringProperty(
        name="Workspace",
        description="StockVideoStudio workspace root",
        subtype="DIR_PATH",
        default="",
    )
    port: bpy.props.IntProperty(
        name="Loopback Port", default=9877, min=1024, max=65535)

    def draw(self, context):
        layout = self.layout
        layout.use_property_split = True
        layout.prop(self, "workspace_root")
        layout.prop(self, "port")


class SVSBRIDGE_OT_start(bpy.types.Operator):
    bl_idname = "stock_video_studio.start_bridge"
    bl_label = "Start StockVideoStudio Bridge"
    bl_description = "Start the authenticated project bridge on loopback"

    def execute(self, context):
        global _runtime
        if _runtime is not None:
            self.report({"WARNING"}, "Bridge is already running")
            return {"CANCELLED"}
        try:
            preferences = context.preferences.addons[__package__].preferences
            root = bpy.path.abspath(preferences.workspace_root)
            if not root or not bpy.app.online_access:
                raise RuntimeError("Workspace or online access is not configured")
            config = session_configuration(root, preferences.port)
            runtime = BridgeRuntime(bpy, config["workspace"], config["token"],
                                    host=config["host"], port=config["port"])
            runtime.start()
            bpy.app.timers.register(runtime.timer_callback, first_interval=.01, persistent=True)
            _runtime = runtime
        except Exception:
            self.report({"ERROR"}, "Bridge start failed; check private environment configuration")
            return {"CANCELLED"}
        self.report({"INFO"}, "StockVideoStudio bridge started on loopback")
        return {"FINISHED"}


class SVSBRIDGE_OT_stop(bpy.types.Operator):
    bl_idname = "stock_video_studio.stop_bridge"
    bl_label = "Stop StockVideoStudio Bridge"

    def execute(self, context):
        global _runtime
        if _runtime is None:
            return {"CANCELLED"}
        if bpy.app.timers.is_registered(_runtime.timer_callback):
            bpy.app.timers.unregister(_runtime.timer_callback)
        _runtime.stop()
        _runtime = None
        self.report({"INFO"}, "StockVideoStudio bridge stopped")
        return {"FINISHED"}


class SVSBRIDGE_PT_panel(bpy.types.Panel):
    bl_label = "StockVideoStudio Bridge"
    bl_idname = "SVSBRIDGE_PT_panel"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "StockVideoStudio"

    def draw(self, context):
        layout = self.layout
        layout.label(text="Stopped" if _runtime is None else "Running on loopback")
        layout.operator("stock_video_studio.start_bridge")
        layout.operator("stock_video_studio.stop_bridge")


CLASSES = (SVSBRIDGE_AP_preferences, SVSBRIDGE_OT_start,
           SVSBRIDGE_OT_stop, SVSBRIDGE_PT_panel)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)


def unregister():
    global _runtime
    if _runtime is not None:
        if bpy.app.timers.is_registered(_runtime.timer_callback):
            bpy.app.timers.unregister(_runtime.timer_callback)
        _runtime.stop()
        _runtime = None
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
