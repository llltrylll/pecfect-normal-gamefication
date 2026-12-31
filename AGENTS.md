# Agent instructions — Perfectly Normal (Blender add-on)

Read this file before inspecting or changing project files.

These instructions adapt the general engineering discipline in the MT repository's
[AGENTS.md](https://github.com/llltrylll/IIIII/blob/master/AGENTS.md) to this
Python/Blender add-on. MT-specific Rust, eframe, wgpu and Cargo instructions do
not apply here.

## Project identity and scope

- Project: personal UI-focused fork of Perfectly Normal v0.0.3.
- Runtime focus: Blender 5.3 on Windows. The extension manifest currently
  declares Blender 4.5.0 as its minimum; do not silently raise or lower that
  compatibility floor.
- Add-on package is currently stored under
  `Perfectly_Normal_Compact_N_Panel_Blender_5.0 (1)/`.
- Python entry point: `__init__.py`.
- Bundled Geometry Nodes source asset:
  `assets/perfectly_normal.blend`.
- Custom UI previews: `assets/icons/*.png`.
- Extension metadata: `blender_manifest.toml`.

## Non-negotiable preservation rules

- Treat `main` as the clean baseline/release branch. Never commit directly to it.
- `backup/initial-import-anchor` is the immutable snapshot of the original
  uploaded project. Never commit to it, reset it, force-update it or delete it
  unless the user explicitly authorizes that exact action.
- Preserve `assets/perfectly_normal.blend` byte-for-byte unless the user
  explicitly requests a Geometry Nodes asset change. Do not recreate, replace,
  re-save or "clean up" this file as part of an ordinary Python/UI fix.
- Preserve original Geometry Nodes operators and behavior. The UI should call
  the original functionality rather than silently reimplementing it.
- Keep the existing license and attribution. Do not remove or rewrite them
  casually.
- Do not delete, rename or flatten the current package directory without an
  explicit task to reorganize the repository.

## Branch policy — hard limit of 10

- The repository may have at most **10 branches total**, counting `main`,
  backup branches and work branches.
- Count existing branches before creating a branch. If the repository already
  has 10, stop and report the limit; do not delete or repurpose a branch to
  make room.
- Create one focused branch per independent task, from `main` unless the user
  explicitly requests a continuation from another branch.
- Use descriptive names such as `fix/...`, `feature/...`, `audit/...` and
  `backup/...`.
- Never force-push, rewrite history, rebase shared work or delete a branch
  without the user's explicit approval.
- Keep changes on the task branch. Do not merge into `main` or open/merge a PR
  as a substitute for the user's approval.

## Engineering conventions

- Keep each change as small and local as possible. Do not reformat or refactor
  unrelated code.
- Inspect the surrounding implementation and current Blender API before
  changing behavior. Do not rely on old Blender examples without checking
  whether their API still applies.
- Blender UI icon identifiers are enums, not arbitrary strings. Before using an
  icon in `UILayout`, verify that the identifier exists in the target Blender
  version. Prefer a valid built-in icon or the bundled custom preview icon.
- Keep custom preview collections correctly registered and unregistered.
  Handle missing icon files gracefully.
- Use Blender's supported extension/add-on APIs. Do not add dependencies,
  background threads, timers or registration side effects without a clear need.
- Do not swallow exceptions silently when doing so would hide a broken control.
  Report actionable errors and keep failure paths safe.
- Avoid destructive operations on the active mesh. For tests, use a disposable
  object or duplicate and make the effect explicit.
- Do not assume the original asset operators are registered merely because the
  panel can draw. Verify the operator availability and its behavior separately.

## Validation — three required checks

1. **Python syntax:** compile every changed Python file with the Python version
   available for validation. This does not prove Blender API compatibility.
2. **Blender registration smoke test:** where Blender 5.3 is available, enable
   the extension in a clean/background session and check for registration and
   shutdown errors.
3. **Interactive UI/behavior test:** in Blender 5.3, open a mesh in the 3D View,
   open `N > Normals`, verify that the panel draws, then test each changed
   control on a disposable mesh. A headless test does not replace this check.

If Blender 5.3 is unavailable, state that runtime/UI testing was not performed.
Never describe static inspection or syntax compilation as a successful Blender
runtime test.

## Before finishing a task

- Review the full diff and confirm it contains only task-related changes.
- Confirm the original `.blend` asset and unrelated files were not modified.
- Report the exact branch and commit, the checks actually run, and any tests
  that remain for the user to perform.
- Do not claim a fix is verified in Blender unless it was tested in Blender.
