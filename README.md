# Toon Render

**Toon Render** is a custom raster render engine for Blender, built for stylized and non-photorealistic images. It brings its own shader-node workflow, lighting and shadow controls, and screen-space effects into Blender's viewport and final render.

**Compatibility:** Blender 4.5 and newer, including Blender 5.x. The current add-on version is **0.47.17**.
<img width="1886" height="988" alt="shot" src="https://github.com/user-attachments/assets/1b4dafc0-d622-4e34-8dc0-ffab9c37004b" />

## Documentation

The following links refer to the user guide archived with the previous repository layout.

- [Render a first scene](https://github.com/jairoGD/toon-render/blob/2b61567811414d211eb036737c89504ea2e99ad3/docs/USER_GUIDE.md#render-a-first-scene)
- [Find controls in Blender](https://github.com/jairoGD/toon-render/blob/2b61567811414d211eb036737c89504ea2e99ad3/docs/USER_GUIDE.md#where-the-controls-are)
- [Materials and nodes](https://github.com/jairoGD/toon-render/blob/2b61567811414d211eb036737c89504ea2e99ad3/docs/USER_GUIDE.md#materials-and-nodes)
- [Lighting, shadows, and effects](https://github.com/jairoGD/toon-render/blob/2b61567811414d211eb036737c89504ea2e99ad3/docs/USER_GUIDE.md#lighting-shadows-and-effects)
- [Camera and output](https://github.com/jairoGD/toon-render/blob/2b61567811414d211eb036737c89504ea2e99ad3/docs/USER_GUIDE.md#camera-and-output)
- [Complete user guide](https://github.com/jairoGD/toon-render/blob/2b61567811414d211eb036737c89504ea2e99ad3/docs/USER_GUIDE.md)

## Features

- Dedicated **Shader Editor** with Toon Surface, texture, normal-map, Shader to RGB, Shadow Mask, depth, Fresnel, proximity, and utility nodes.
- Sun, Point, and Spot lighting; ambient light; per-light shadows and cascaded Sun shadows.
- Ordered World post-processing stack with outlines, mosaic, color adjustment, bloom, ambient occlusion, and color transmission.
- Rendered viewport preview and F12 final rendering, with separate quality controls.
- Perspective, orthographic, equirectangular, and fisheye-equisolid cameras.
- Conversion of supported Blender Principled BSDF materials into Toon Render copies.

## Install and render

1. Download the [latest installable ZIP](https://github.com/jairoGD/toon-render/raw/refs/heads/main/toon_render-0.47.17.zip). Keep it zipped. Do not use GitHub's **Code > Download ZIP** or the automatically generated source archive.
2. Install the ZIP with Blender's add-on installer and enable **Toon Render**.
3. In **Render Properties**, select **Toon Render** as the render engine.
4. Select a mesh and create a material in **Material Properties**. Open the **Toon Shader Editor** to edit its nodes.
5. Add a light, switch the 3D Viewport to **Rendered** shading for a preview, and press **F12** for a final image.

The [previous user guide](https://github.com/jairoGD/toon-render/blob/2b61567811414d211eb036737c89504ea2e99ad3/docs/USER_GUIDE.md) explains each step and maps the add-on's controls to Blender's panels.

## Source and versions

This repository contains the current installable ZIP. The add-on source is inside its `toon_render/` package folder. The earlier [source tree and development tests](https://github.com/jairoGD/toon-render/tree/2b61567811414d211eb036737c89504ea2e99ad3) remain available in Git history.

The current version is **0.47.17**. Earlier packages remain available in the [version archive](https://github.com/jairoGD/toon-render/blob/2b61567811414d211eb036737c89504ea2e99ad3/versions/README.md) and [Releases](https://github.com/jairoGD/toon-render/releases). For a normal installation, use the latest ZIP linked above.

The add-on is under active development. If a scene depends on a specific build, keep that ZIP with the project before upgrading.
