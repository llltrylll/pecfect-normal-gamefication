# Perfectly Normal — Compact N-Panel Edition

This is a personal UI-focused fork of Perfectly Normal v0.0.3 for Blender 5.0.

## What changed
- Adds a dedicated **3D View > N-panel > Normals** tab.
- Adds compact, icon-led actions for Recreate, Remove, and Tweak.
- Adds an **Add Normal Modifier** action that loads the original `Manip Verts: Apply` Geometry Nodes group from the bundled `.blend`.
- When the modifier is present, its exposed Geometry Nodes inputs are displayed in the N-panel.
- Includes original custom PNG icons bundled in `assets/icons/`.

## What did not change
- The original Geometry Nodes asset file is preserved byte-for-byte.
- The original operators and their behavior are not rewritten.
- The original asset-library preferences and installation workflow are retained.
- No changes are made to the user's meshes unless they click one of the original tool actions or apply the modifier.

## Install
1. In Blender 5.0, open **Edit > Preferences > Get Extensions > Install from Disk**.
2. Select this ZIP.
3. Enable **Perfectly Normal — Compact N-Panel Edition**.
4. Open the 3D View, press `N`, and select the **Normals** tab.

If the original asset library has not been installed yet, open the add-on preferences and use its asset installation control. The Recreate / Remove / Tweak buttons rely on the original Geometry Nodes asset operators being available.

## Notes / limitations
- The add-on's original Tweak operator owns its own options. The N-panel button invokes that original operator rather than reimplementing its behavior.
- The modifier section dynamically displays public Geometry Nodes input sockets exposed by the original modifier group. Internal node settings that are not exposed by the original group cannot be edited from the N-panel.
- Blender's exact Geometry Nodes interface API can vary between point releases. This fork targets Blender 5.0 and should be tested in the user's installed 5.0 build.
- The custom icons are included as PNG previews. If Blender cannot load a preview, the panel falls back to Blender's built-in icon display where available.

## License
The original add-on is GPL-3.0-or-later. This UI modification is also distributed under GPL-3.0-or-later. See `LICENSE`.
