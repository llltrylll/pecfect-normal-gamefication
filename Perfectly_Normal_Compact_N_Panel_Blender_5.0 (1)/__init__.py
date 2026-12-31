import bpy
import platform
from pathlib import Path
import os
import shutil

asset_libs = bpy.context.preferences.filepaths.asset_libraries
asset_name = "Perfectly Normal"
asset_from = "assets" #plugin dir folder containing assets to copy from

def get_home_dir():
    homedir = ".config/"
    sys = platform.system()
    if sys == "Windows":
        homedir = "AppData/Roaming/"
    elif sys == "Darwin":
        homedir = "Library/Application Support/"
    return Path.home().joinpath(homedir)

class Prefs(bpy.types.AddonPreferences):
    bl_idname = __name__
    
    user_location: bpy.props.StringProperty(
        name="Directory",
        description="Install location for assets",
        subtype='DIR_PATH',
        default=str(get_home_dir()) # seed to "ideal" home directory
    )

    live_location: bpy.props.StringProperty(
        name="Directory",
        description="Final location for assets",
        subtype='DIR_PATH',
        default=""
    )

    def draw(self, context):
        layout = self.layout
        layout.label(text="This addon manages its own asset library.")
        box = layout.box()
        if self.live_location:
            box.label(text="Asset library installed.", icon='CHECKMARK')
            box.label(text=self.live_location, icon='CHECKMARK')
        else:
            box.label(text="Asset library NOT installed!", icon='ERROR')
            box.prop(self, "user_location", text="Pick Install Directory")
            box.operator(PrefsInstall.bl_idname, icon='MODIFIER')
        box.operator(PrefsScan.bl_idname)

class PrefsInstall(bpy.types.Operator):
    bl_idname = "perfectly_normal.install"
    bl_label = "Install Assets"
    bl_description = "Adds assets to the user specified folder"

    def execute(self, context):
        prefs = context.preferences.addons[__name__].preferences
        self.report({'INFO'}, f"Setting Install Dir To: {prefs.user_location}")

        src = os.path.join(os.path.dirname(os.path.realpath(__file__)), asset_from)
        dst = os.path.abspath(os.path.join(prefs.user_location, asset_name))
        
        try:
            os.makedirs(dst, exist_ok=True)
            for item in os.listdir(src):
                print(item, dst)
                s = os.path.join(src, item)
                shutil.copy(s, dst)
        except Exception as e:
            self.report({'ERROR'}, f"Failed: {str(e)}")
            return {'CANCELLED'}

        lib = asset_libs.new()
        lib.name = asset_name
        lib.path = dst
        lib.use_relative_path = False
        prefs.live_location = dst

        return {'FINISHED'}
    
class PrefsScan(bpy.types.Operator):
    bl_idname = "perfectly_normal.scan"
    bl_label = "Refresh"
    bl_description = "Check asset libraries for active installation"

    def execute(self, context):
        prefs = context.preferences.addons[__name__].preferences
        check = asset_libs.get(asset_name)
        if check:
            prefs.live_location = check.path
            self.report({'INFO'}, f"Asset library found at: {check.path}")
        else:
            prefs.live_location = ""
            self.report({'WARNING'}, "Asset library not found")
        return {'FINISHED'}

classes = (
    Prefs,
    PrefsInstall,
    PrefsScan
)

def register():
    for cls in classes:
        bpy.utils.register_class(cls)

def unregister():
    lib = asset_libs.get(asset_name)
    if lib:
        asset_libs.remove(lib)

    for cls in classes:
        bpy.utils.unregister_class(cls)

# ------------------------------------------------------------------------
# Compact N-panel UI (custom fork)
# ------------------------------------------------------------------------
import bpy
from bpy.utils import previews

_preview_collections = {}

def _icon_id(name):
    pcoll = _preview_collections.get("main")
    if pcoll and name in pcoll:
        return pcoll[name].icon_id
    return 0

class PN_OT_add_apply_modifier(bpy.types.Operator):
    bl_idname = "perfectly_normal.add_apply_modifier"
    bl_label = "Add Manip Verts: Apply"
    bl_description = "Add the Perfectly Normal visualization and application modifier"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        obj = context.object
        if obj is None or obj.type != 'MESH':
            self.report({'WARNING'}, "Select a mesh object first")
            return {'CANCELLED'}

        blend_path = os.path.join(os.path.dirname(os.path.realpath(__file__)),
                                  "assets", "perfectly_normal.blend")
        group_name = "Manip Verts: Apply"
        try:
            with bpy.data.libraries.load(blend_path, link=False) as (data_from, data_to):
                if group_name not in data_from.node_groups:
                    self.report({'ERROR'}, f"Node group not found: {group_name}")
                    return {'CANCELLED'}
                data_to.node_groups = [group_name]
            group = next((ng for ng in data_to.node_groups if ng and ng.name.startswith(group_name)), None)
            if group is None:
                group = bpy.data.node_groups.get(group_name)
            if group is None:
                self.report({'ERROR'}, "Could not load the modifier node group")
                return {'CANCELLED'}

            mod = obj.modifiers.new(name="Manip Verts: Apply", type='NODES')
            mod.node_group = group
            self.report({'INFO'}, "Manip Verts: Apply modifier added")
            return {'FINISHED'}
        except Exception as exc:
            self.report({'ERROR'}, f"Could not add modifier: {exc}")
            return {'CANCELLED'}


class PN_OT_apply_modifier(bpy.types.Operator):
    bl_idname = "perfectly_normal.apply_modifier"
    bl_label = "Apply Normals"
    bl_description = "Apply the Perfectly Normal modifier and bake its result"
    bl_options = {'REGISTER', 'UNDO'}

    modifier_name: bpy.props.StringProperty()

    def execute(self, context):
        obj = context.object
        mod = obj.modifiers.get(self.modifier_name) if obj else None
        if not mod or mod.type != 'NODES':
            self.report({'WARNING'}, "Perfectly Normal modifier not found")
            return {'CANCELLED'}
        try:
            bpy.ops.object.modifier_apply(modifier=mod.name)
            return {'FINISHED'}
        except Exception as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}


class PN_PT_sidebar(bpy.types.Panel):
    bl_label = "Perfectly Normal"
    bl_idname = "PN_PT_sidebar"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Normals"

    @classmethod
    def poll(cls, context):
        return context.mode in {'OBJECT', 'EDIT_MESH'}

    def draw(self, context):
        layout = self.layout
        obj = context.object
        compact = layout.column(align=True)

        if not obj or obj.type != 'MESH':
            compact.label(text="Select a mesh object", icon='INFO')
            return

        # Compact tool strip: each action gets a custom mini-icon.
        row = compact.row(align=True)
        row.scale_y = 1.35
        row.operator_context = 'INVOKE_DEFAULT'
        row.operator("geometry.manip_verts_re_create", text="", icon_value=_icon_id("recreate"))
        row.operator("geometry.manip_verts_remove", text="", icon_value=_icon_id("remove"))
        if context.mode == 'EDIT_MESH':
            row.operator("geometry.manip_verts_tweak", text="", icon_value=_icon_id("tweak"))

        if context.mode == 'EDIT_MESH':
            box = compact.box()
            box.label(text="Tweak", icon='MOD_VERTEX_WEIGHT')
            # Invoke the original asset operator so its native options remain available.
            row = box.row(align=True)
            row.scale_y = 1.15
            row.operator("geometry.manip_verts_tweak", text="Tweak Options", icon_value=_icon_id("tweak"))
            box.label(text="Select faces or Manip Verts", icon='INFO')

        compact.separator(factor=0.55)
        mods = [m for m in obj.modifiers if m.type == 'NODES' and m.node_group
                and "Manip Verts" in m.node_group.name]
        if not mods:
            row = compact.row()
            row.scale_y = 1.25
            row.operator("perfectly_normal.add_apply_modifier", text="Add Normal Modifier",
                         icon_value=_icon_id("apply"))
            compact.label(text="Required to preview custom normals", icon='INFO')
            return

        for mod in mods:
            box = compact.box()
            head = box.row(align=True)
            head.label(text=mod.name, icon='GEOMETRY_NODES')
            apply_button = head.row()
            apply_button.enabled = (context.mode == 'OBJECT')
            apply_button.operator("perfectly_normal.apply_modifier", text="", icon='CHECKMARK').modifier_name = mod.name

            # Expose all public Geometry Nodes modifier inputs in the N-panel.
            group = mod.node_group
            items = getattr(group.interface, "items_tree", ())
            for item in items:
                if getattr(item, "item_type", None) == 'PANEL':
                    sub = box.box()
                    sub.label(text=item.name, icon='DISCLOSURE_TRI_DOWN')
                    for child in item.interface_items:
                        if getattr(child, "item_type", None) == 'SOCKET' and child.in_out == 'INPUT':
                            identifier = child.identifier
                            key = identifier
                            if key in mod:
                                try:
                                    sub.prop(mod, f'["{key}"]', text=child.name)
                                except Exception:
                                    pass
                elif getattr(item, "item_type", None) == 'SOCKET' and item.in_out == 'INPUT':
                    identifier = item.identifier
                    if identifier in mod:
                        try:
                            box.prop(mod, f'["{identifier}"]', text=item.name)
                        except Exception:
                            pass

            # Keep the external-geometry inputs visible even when the source group
            # does not expose a named interface panel in this Blender version.
            box.separator(factor=0.4)
            box.label(text="Modifier settings are mirrored above", icon='INFO')


def _register_sidebar_icons():
    pcoll = previews.new()
    icon_dir = os.path.join(os.path.dirname(os.path.realpath(__file__)), "assets", "icons")
    for name in ("recreate", "remove", "tweak", "apply", "external"):
        path = os.path.join(icon_dir, name + ".png")
        if os.path.exists(path):
            pcoll.load(name, path, 'IMAGE')
    _preview_collections["main"] = pcoll


def _unregister_sidebar_icons():
    for pcoll in _preview_collections.values():
        previews.remove(pcoll)
    _preview_collections.clear()


_sidebar_classes = (
    PN_OT_add_apply_modifier,
    PN_OT_apply_modifier,
    PN_PT_sidebar,
)

_original_register = register
_original_unregister = unregister

def register():
    _original_register()
    _register_sidebar_icons()
    for cls in _sidebar_classes:
        bpy.utils.register_class(cls)

def unregister():
    for cls in reversed(_sidebar_classes):
        bpy.utils.unregister_class(cls)
    _unregister_sidebar_icons()
    _original_unregister()
