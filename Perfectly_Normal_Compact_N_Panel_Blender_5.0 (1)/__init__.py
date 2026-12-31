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
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copytree(src, dst, dirs_exist_ok=True)
        except Exception as e:
            self.report({'ERROR'}, f"Failed: {str(e)}")
            return {'CANCELLED'}

        lib = asset_libs.get(asset_name)
        if lib is None:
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
# Perfectly Normal — integrated N-panel workspace
# ------------------------------------------------------------------------
import re
from bpy.utils import previews

_preview_collections = {}

_TOOL_RECREATE = "geometry.manip_verts_re_create"
_TOOL_REMOVE = "geometry.manip_verts_remove"
_TOOL_TWEAK = "geometry.manip_verts_tweak"


def _icon_id(name):
    collection = _preview_collections.get("main")
    if collection and name in collection:
        return collection[name].icon_id
    return 0


def _register_sidebar_icons():
    if _preview_collections:
        return

    icon_dir = os.path.join(os.path.dirname(os.path.realpath(__file__)), "assets", "icons")
    collection = previews.new()
    icon_names = ("pn_logo", "recreate", "remove", "tweak", "apply", "external")

    for name in icon_names:
        path = os.path.join(icon_dir, name + ".png")
        if not os.path.isfile(path):
            continue
        try:
            collection.load(name, path, 'IMAGE')
        except Exception as exc:
            print(f"[Perfectly Normal] Could not load icon {name}: {exc}")

    _preview_collections["main"] = collection


def _unregister_sidebar_icons():
    for collection in tuple(_preview_collections.values()):
        previews.remove(collection)
    _preview_collections.clear()


def _normalize_label(value):
    return re.sub(r"[^a-z0-9]", "", str(value).casefold())


def _get_tool_operator(idname):
    module_name, operator_name = idname.split(".", 1)
    try:
        module = getattr(bpy.ops, module_name)
        operator = getattr(module, operator_name)
        rna = operator.get_rna_type()
    except (AttributeError, RuntimeError, TypeError):
        return None, None

    if rna is None:
        return None, None
    return operator, rna


def _operator_arguments(operator_rna, values):
    arguments = {}
    missing = []

    properties = [
        prop for prop in operator_rna.properties
        if prop.identifier not in {"rna_type"}
    ]

    for label, value in values.items():
        target = _normalize_label(label)
        prop = next(
            (candidate for candidate in properties
             if _normalize_label(candidate.name) == target),
            None
        )
        if prop is None:
            prop = next(
                (candidate for candidate in properties
                 if _normalize_label(candidate.identifier) == target),
                None
            )

        if prop is None:
            missing.append(label)
        else:
            arguments[prop.identifier] = value

    return arguments, missing


def _run_original_tool(operator_id, values, operator_instance):
    tool, rna = _get_tool_operator(operator_id)
    if tool is None:
        operator_instance.report(
            {'ERROR'},
            "Original tool is unavailable. Install or refresh the Perfectly Normal asset library."
        )
        return {'CANCELLED'}

    arguments, missing = _operator_arguments(rna, values)
    if missing:
        operator_instance.report(
            {'ERROR'},
            "The installed tool does not expose these controls: " + ", ".join(missing)
        )
        return {'CANCELLED'}

    try:
        if not tool.poll():
            operator_instance.report(
                {'WARNING'},
                "The original tool cannot run in the current selection or mode."
            )
            return {'CANCELLED'}
        result = tool('INVOKE_DEFAULT', **arguments)
    except Exception as exc:
        operator_instance.report({'ERROR'}, f"Perfectly Normal tool failed: {exc}")
        return {'CANCELLED'}

    if 'CANCELLED' in result:
        operator_instance.report({'WARNING'}, "The original tool cancelled the operation.")
    return result


def _is_mesh_context(context, modes=None):
    obj = context.object
    if obj is None or obj.type != 'MESH':
        return False
    return modes is None or context.mode in modes


def _interface_inputs(node_group):
    interface = getattr(node_group, "interface", None)
    if interface is None:
        return []

    return [
        item for item in getattr(interface, "items_tree", ())
        if getattr(item, "item_type", None) == 'SOCKET'
        and getattr(item, "in_out", None) == 'INPUT'
    ]


def _find_input_socket(node_group, label):
    target = _normalize_label(label)
    return next(
        (socket for socket in _interface_inputs(node_group)
         if _normalize_label(socket.name) == target),
        None
    )


def _draw_modifier_socket(layout, modifier, socket):
    identifier = socket.identifier
    if identifier not in modifier:
        layout.label(text=f"{socket.name}: input unavailable", icon='INFO')
        return False

    try:
        layout.prop(modifier, f'["{identifier}"]', text=socket.name)
        return True
    except (TypeError, ValueError, RuntimeError) as exc:
        layout.label(text=f"{socket.name}: could not draw ({exc})", icon='ERROR')
        return False


class PN_OT_recreate(bpy.types.Operator):
    bl_idname = "perfectly_normal.recreate"
    bl_label = "Recreate Manip Verts"
    bl_description = "Create one Manip Vert for each face corner normal"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return _is_mesh_context(context, {'OBJECT', 'EDIT_MESH'})

    def execute(self, context):
        values = {
            "Only Manip Verts": context.scene.pn_only_manip_verts,
        }
        return _run_original_tool(_TOOL_RECREATE, values, self)


class PN_OT_remove(bpy.types.Operator):
    bl_idname = "perfectly_normal.remove"
    bl_label = "Remove Manip Verts"
    bl_description = "Delete the loose Manip Vert geometry from the active mesh"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return _is_mesh_context(context, {'OBJECT', 'EDIT_MESH'})

    def execute(self, context):
        return _run_original_tool(_TOOL_REMOVE, {}, self)


class PN_OT_tweak(bpy.types.Operator):
    bl_idname = "perfectly_normal.tweak"
    bl_label = "Run Tweak"
    bl_description = "Apply the Tweak controls to the selected Manip Verts or selected faces"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return _is_mesh_context(context, {'EDIT_MESH'})

    def execute(self, context):
        scene = context.scene
        values = {
            "Remove Tweak": scene.pn_tweak_remove,
            "Converge": scene.pn_tweak_converge,
            "Select Affected": scene.pn_tweak_select_affected,
        }
        return _run_original_tool(_TOOL_TWEAK, values, self)


class PN_OT_add_apply_modifier(bpy.types.Operator):
    bl_idname = "perfectly_normal.add_apply_modifier"
    bl_label = "Add Normal Modifier"
    bl_description = "Add the original Manip Verts: Apply Geometry Nodes modifier"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return _is_mesh_context(context, {'OBJECT'})

    def execute(self, context):
        obj = context.object
        blend_path = os.path.join(
            os.path.dirname(os.path.realpath(__file__)),
            "assets",
            "perfectly_normal.blend"
        )
        group_name = "Manip Verts: Apply"

        try:
            group = bpy.data.node_groups.get(group_name)
            if group is None:
                with bpy.data.libraries.load(blend_path, link=False) as (data_from, data_to):
                    if group_name not in data_from.node_groups:
                        self.report({'ERROR'}, f"Original node group not found: {group_name}")
                        return {'CANCELLED'}
                    data_to.node_groups = [group_name]

                group = next(
                    (node_group for node_group in data_to.node_groups
                     if node_group and node_group.name.startswith(group_name)),
                    None
                )

            if group is None:
                self.report({'ERROR'}, "Could not load the original Geometry Nodes group.")
                return {'CANCELLED'}

            modifier = obj.modifiers.new(name="Manip Verts: Apply", type='NODES')
            modifier.node_group = group
            modifier.show_expanded = True
            self.report({'INFO'}, "Manip Verts: Apply added. Its controls are available in this N-panel.")
            return {'FINISHED'}

        except Exception as exc:
            self.report({'ERROR'}, f"Could not add the original modifier: {exc}")
            return {'CANCELLED'}


class PN_OT_apply_modifier(bpy.types.Operator):
    bl_idname = "perfectly_normal.apply_modifier"
    bl_label = "Apply Normals"
    bl_description = "Bake the configured custom normals into the active mesh"
    bl_options = {'REGISTER', 'UNDO'}

    modifier_name: bpy.props.StringProperty()

    @classmethod
    def poll(cls, context):
        return _is_mesh_context(context, {'OBJECT'})

    def execute(self, context):
        obj = context.object
        modifier = obj.modifiers.get(self.modifier_name) if obj else None
        if modifier is None or modifier.type != 'NODES' or modifier.node_group is None:
            self.report({'WARNING'}, "Perfectly Normal modifier not found.")
            return {'CANCELLED'}

        ready_socket = _find_input_socket(modifier.node_group, "Ready to Apply")
        if ready_socket and ready_socket.identifier in modifier:
            if not bool(modifier[ready_socket.identifier]):
                self.report(
                    {'WARNING'},
                    "Enable Ready to Apply before baking the custom normals."
                )
                return {'CANCELLED'}

        try:
            if not bpy.ops.object.modifier_apply.poll():
                self.report({'ERROR'}, "Blender cannot apply this modifier in the current context.")
                return {'CANCELLED'}
            result = bpy.ops.object.modifier_apply(modifier=modifier.name)
            if 'CANCELLED' in result:
                self.report({'ERROR'}, "Blender cancelled the modifier application.")
                return {'CANCELLED'}
            self.report({'INFO'}, "Custom normals applied to the mesh.")
            return {'FINISHED'}
        except Exception as exc:
            self.report({'ERROR'}, f"Could not apply normals: {exc}")
            return {'CANCELLED'}


class PN_OT_remove_apply_modifier(bpy.types.Operator):
    bl_idname = "perfectly_normal.remove_apply_modifier"
    bl_label = "Remove Normal Modifier"
    bl_description = "Remove the preview modifier without applying it to the mesh"
    bl_options = {'REGISTER', 'UNDO'}

    modifier_name: bpy.props.StringProperty()

    @classmethod
    def poll(cls, context):
        return _is_mesh_context(context, {'OBJECT'})

    def execute(self, context):
        obj = context.object
        modifier = obj.modifiers.get(self.modifier_name) if obj else None
        if modifier is None or modifier.type != 'NODES':
            self.report({'WARNING'}, "Perfectly Normal modifier not found.")
            return {'CANCELLED'}

        obj.modifiers.remove(modifier)
        self.report({'INFO'}, "Preview modifier removed. The mesh was not baked.")
        return {'FINISHED'}


class PN_PT_sidebar(bpy.types.Panel):
    bl_label = "Perfectly Normal"
    bl_idname = "PN_PT_sidebar"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Normals"
    bl_icon = 'GEOMETRY_NODES'
    bl_icon_value = 0
    bl_description = "Create, edit, preview and bake custom face-corner normals."

    @classmethod
    def poll(cls, context):
        return context.area is not None and context.area.type == 'VIEW_3D'

    def draw(self, context):
        layout = self.layout
        layout.use_property_decorate = False
        obj = context.object
        scene = context.scene

        if not obj or obj.type != 'MESH':
            layout.label(text="Select a mesh object to use Perfectly Normal.", icon='INFO')
            if not asset_libs.get(asset_name):
                layout.operator(PrefsInstall.bl_idname, text="Install Tool Assets", icon='IMPORT')
            return

        recreate_ready = _get_tool_operator(_TOOL_RECREATE)[0] is not None
        remove_ready = _get_tool_operator(_TOOL_REMOVE)[0] is not None
        tweak_ready = _get_tool_operator(_TOOL_TWEAK)[0] is not None
        tools_ready = recreate_ready and remove_ready and tweak_ready

        tools_box = layout.box()
        title = tools_box.row(align=True)
        logo = _icon_id("pn_logo")
        if logo:
            title.label(text="Perfectly Normal", icon_value=logo)
        else:
            title.label(text="Perfectly Normal", icon='GEOMETRY_NODES')

        if not tools_ready:
            warning = tools_box.column(align=True)
            warning.label(text="Original tools are not registered.", icon='INFO')
            warning.label(text="Install or refresh the bundled asset library.")
            warning.operator(PrefsInstall.bl_idname, text="Install / Refresh Assets", icon='IMPORT')

        action_row = tools_box.row(align=True)
        action_row.scale_y = 1.2

        recreate_column = action_row.column()
        recreate_column.enabled = recreate_ready
        recreate_column.operator(
            PN_OT_recreate.bl_idname,
            text="Recreate",
            icon_value=_icon_id("recreate")
        )

        remove_column = action_row.column()
        remove_column.enabled = remove_ready
        remove_column.operator(
            PN_OT_remove.bl_idname,
            text="Remove",
            icon_value=_icon_id("remove")
        )

        tools_box.prop(scene, "pn_only_manip_verts", text="Only Manip Verts")

        if context.mode == 'EDIT_MESH':
            tweak_box = tools_box.box()
            tweak_box.label(text="Tweak", icon_value=_icon_id("tweak"))
            tweak_box.prop(scene, "pn_tweak_remove", text="Remove Tweak")
            tweak_box.prop(
                scene,
                "pn_tweak_converge",
                text="Converge",
                slider=True
            )
            tweak_box.prop(scene, "pn_tweak_select_affected", text="Select Affected")
            run_row = tweak_box.row()
            run_row.scale_y = 1.15
            run_row.enabled = tweak_ready
            run_row.operator(
                PN_OT_tweak.bl_idname,
                text="Run Tweak",
                icon_value=_icon_id("tweak")
            )
            tweak_box.label(
                text="Works on selected Manip Verts or selected faces.",
                icon='INFO'
            )
        else:
            tools_box.label(text="Enter Edit Mode to use Tweak.", icon='INFO')

        modifier_box = layout.box()
        modifier_box.label(text="Preview & Apply", icon='GEOMETRY_NODES')

        modifiers = [
            modifier for modifier in obj.modifiers
            if modifier.type == 'NODES'
            and modifier.node_group is not None
            and "Manip Verts: Apply" in modifier.node_group.name
        ]

        if not modifiers:
            add_row = modifier_box.row()
            add_row.scale_y = 1.2
            add_row.enabled = context.mode == 'OBJECT'
            add_row.operator(
                PN_OT_add_apply_modifier.bl_idname,
                text="Add Normal Modifier",
                icon_value=_icon_id("apply")
            )
            if context.mode != 'OBJECT':
                modifier_box.label(text="Switch to Object Mode to add the modifier.", icon='INFO')
            else:
                modifier_box.label(
                    text="The modifier previews normals and prepares them for baking.",
                    icon='INFO'
                )
            return

        for modifier in modifiers:
            group_box = modifier_box.box()
            heading = group_box.row(align=True)
            heading.label(text=modifier.name, icon='GEOMETRY_NODES')
            heading.prop(modifier, "show_viewport", text="Preview")
            remove_button = heading.operator(
                PN_OT_remove_apply_modifier.bl_idname,
                text="",
                icon='TRASH'
            )
            remove_button.modifier_name = modifier.name

            inputs = _interface_inputs(modifier.node_group)
            ready_socket = next(
                (socket for socket in inputs
                 if _normalize_label(socket.name) == "readytoapply"),
                None
            )
            ready = (
                bool(modifier.get(ready_socket.identifier, False))
                if ready_socket else True
            )

            if ready_socket:
                _draw_modifier_socket(group_box, modifier, ready_socket)
                if not ready:
                    group_box.label(
                        text="Enable Ready to Apply before baking.",
                        icon='INFO'
                    )

            apply_row = group_box.row()
            apply_row.scale_y = 1.15
            apply_row.enabled = context.mode == 'OBJECT' and ready
            apply_op = apply_row.operator(
                PN_OT_apply_modifier.bl_idname,
                text="Apply Normals",
                icon_value=_icon_id("apply")
            )
            apply_op.modifier_name = modifier.name

            external_toggle = next(
                (socket for socket in inputs
                 if _normalize_label(socket.name) == "useexternalgeometry"),
                None
            )
            ready_identifier = ready_socket.identifier if ready_socket else None
            toggle_identifier = external_toggle.identifier if external_toggle else None

            external_inputs = [
                socket for socket in inputs
                if socket.identifier not in {ready_identifier, toggle_identifier}
                and (
                    "external" in _normalize_label(
                        getattr(getattr(socket, "parent", None), "name", "")
                    )
                    or _normalize_label(socket.name) in {"manipverts", "mesh"}
                )
            ]
            external_identifiers = {socket.identifier for socket in external_inputs}

            regular_inputs = [
                socket for socket in inputs
                if socket.identifier not in {ready_identifier, toggle_identifier}
                and socket.identifier not in external_identifiers
            ]

            for socket in regular_inputs:
                _draw_modifier_socket(group_box, modifier, socket)

            if external_toggle or external_inputs:
                external_box = group_box.box()
                external_box.label(text="External Geometry", icon='OUTLINER_OB_MESH')

                external_enabled = True
                if external_toggle:
                    _draw_modifier_socket(external_box, modifier, external_toggle)
                    if external_toggle.identifier in modifier:
                        external_enabled = bool(modifier[external_toggle.identifier])

                external_fields = external_box.column(align=True)
                external_fields.enabled = external_enabled
                for socket in external_inputs:
                    _draw_modifier_socket(external_fields, modifier, socket)


def _register_scene_properties():
    bpy.types.Scene.pn_only_manip_verts = bpy.props.BoolProperty(
        name="Only Manip Verts",
        description="Delete the source surface and output only the Manip Vert geometry",
        default=False
    )
    bpy.types.Scene.pn_tweak_remove = bpy.props.BoolProperty(
        name="Remove Tweak",
        description="Clear the existing tweak modification",
        default=False
    )
    bpy.types.Scene.pn_tweak_converge = bpy.props.FloatProperty(
        name="Converge",
        description="Amount of convergence applied by the original Tweak tool",
        subtype='FACTOR',
        default=0.0,
        min=0.0,
        max=1.0
    )
    bpy.types.Scene.pn_tweak_select_affected = bpy.props.BoolProperty(
        name="Select Affected",
        description="Select the Manip Verts corresponding to selected faces",
        default=False
    )


def _unregister_scene_properties():
    for name in (
        "pn_only_manip_verts",
        "pn_tweak_remove",
        "pn_tweak_converge",
        "pn_tweak_select_affected"
    ):
        if hasattr(bpy.types.Scene, name):
            delattr(bpy.types.Scene, name)


_sidebar_classes = (
    PN_OT_recreate,
    PN_OT_remove,
    PN_OT_tweak,
    PN_OT_add_apply_modifier,
    PN_OT_apply_modifier,
    PN_OT_remove_apply_modifier,
    PN_PT_sidebar,
)

_original_register = register
_original_unregister = unregister


def register():
    _original_register()
    _register_scene_properties()
    _register_sidebar_icons()

    logo = _icon_id("pn_logo")
    if logo:
        try:
            PN_PT_sidebar.bl_icon_value = logo
        except (AttributeError, TypeError):
            pass

    for cls in _sidebar_classes:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(_sidebar_classes):
        bpy.utils.unregister_class(cls)

    _unregister_sidebar_icons()
    _unregister_scene_properties()
    _original_unregister()
