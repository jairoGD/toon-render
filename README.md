# Toon Render

**Toon Render** is a custom raster render engine for Blender, built for stylized and non-photorealistic images. It brings its own shader-node workflow, lighting and shadow controls, and screen-space effects into Blender's viewport and final render.

**Compatibility:** Blender 4.5 through the latest Blender releases, including Blender 5.x. The current add-on version is **0.47.14**.

## What it offers

- **A dedicated Toon Shader Editor:** build materials with Toon Surface, Shader to RGB, Shadow Mask, image textures, color ramps, normal maps, Fresnel, Z Depth, proximity masks, UV mapping, flipbooks, and other nodes.
- **Lighting you can shape:** toon material controls, world ambient lighting, per-light shadows, and cascaded shadows for Sun lights.
- **Outlines and post-processing:** stack line art, mosaic, color adjustment, bloom, ambient occlusion/cavity, and color transmission effects.
- **Viewport and final rendering:** preview the look while working, then render with the same engine.
- **Panoramic cameras:** equirectangular and fisheye-equisolid rendering, including panoramic viewport support.
- **Material conversion:** convert supported Blender materials into Toon Render materials to get started faster.

## Install and try it

1. Download the [latest installable ZIP](https://github.com/jairoGD/toon-render/releases/download/v0.47.14/toon_render-0.47.14.zip). Keep it zipped.
2. Install the ZIP with Blender's add-on installer and enable **Toon Render**.
3. In **Render Properties**, select **Toon Render** as the render engine.
4. Create a Toon material in **Material Properties**, open the **Toon Shader Editor**, and start connecting nodes. Lighting and post effects are available in the corresponding Light and World properties.

The add-on lives in [`toon_render/`](toon_render/). The installable ZIP includes that package under the same folder name.

Development smoke tests are in [`tests/`](tests/README.md); they are not part of the installable add-on.

## Versions

The current source is version **0.47.14**. All 111 original installable ZIPs are preserved in the [version archive](versions/README.md), grouped by release series (`v0.01` through `v0.47`). Checkpoint builds keep their original filenames. For a normal installation, start with the latest ZIP above.

The add-on is under active development. If a scene depends on a specific build, keep that ZIP with the project before upgrading.
