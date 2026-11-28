# Smoke tests

These are the Blender smoke-test scripts from the development folder. They are kept outside the installable `toon_render` package.

Run an individual headless test from the repository root, for example:

```sh
blender --background --factory-startup --python tests/smoke_materials.py
```

Some viewport and GPU tests need a visible Blender session and a working graphics context. Tests may write temporary `.png`, `.exr`, or `.blend` files next to the script; those outputs are ignored by Git.
