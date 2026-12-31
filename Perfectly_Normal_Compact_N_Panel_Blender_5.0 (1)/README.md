# Perfectly Normal — Integrated N-Panel Edition

Personal UI-focused fork of Perfectly Normal v0.0.3, focused on Blender 5.3 on Windows. The original Geometry Nodes asset bundle is preserved.

## Main UI

Open the 3D View and press **N**. The **Normals** tab uses a custom PN icon and provides the primary workflow without requiring repeated visits to the Modifier properties.

- **Recreate** — create one Manip Vert for each face-corner normal.
- **Only Manip Verts** — choose the original tool's isolated-geometry workflow before recreating.
- **Remove** — call the original tool that removes Manip Verts.
- **Tweak** (Edit Mode) — set **Remove Tweak**, **Converge**, and **Select Affected** directly in the N-panel, then run the original Tweak tool.
- **Preview & Apply** — add the original Manip Verts: Apply node modifier, toggle its viewport preview, remove the preview without baking, edit its public inputs from the N-panel, choose external Manip Verts / Mesh objects, enable **Ready to Apply**, and bake with **Apply Normals**.

The N-panel controls call the original node-based tools. They do not replace their geometry logic.

## Asset installation

The original node-based tools are supplied by the bundled asset library. Use **Install / Refresh Assets** in the N-panel or the add-on preferences if Blender does not register the tools yet. The installer copies the complete assets directory, including nested files.

## Preservation

- `assets/perfectly_normal.blend` remains byte-for-byte identical to the original upload.
- Original Geometry Nodes tools and modifier behavior are retained.
- The original license and attribution are retained.
- The extension manifest keeps its existing Blender 4.5 minimum; the working target for this UI branch is Blender 5.3.

## Validation

Python syntax can be checked statically. Blender registration and interactive tool behavior must still be tested inside Blender 5.3, because the host application is not available in the code-editing environment.

## License

GPL-3.0-or-later. See `LICENSE`.
