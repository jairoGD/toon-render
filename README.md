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

### Installation

1. On this GitHub repository, click the green **Code** button and select **Download ZIP**.
2. Extract the downloaded repository archive (`toon-render-main.zip`). Open the extracted folder.
3. Inside that folder, locate `toon_render-0.47.17.zip`. This is the actual Blender add-on package. **Do not extract this second ZIP.**
4. In Blender, open **Edit > Preferences > Add-ons**.
5. Open the drop-down menu in the upper-right corner and choose **Install from Disk**.
6. Select `toon_render-0.47.17.zip` (the inner ZIP from step 3), install it, and enable **Toon Render**.

```text
toon-render-main.zip              ← extract this archive
└── toon-render-main/
    ├── README.md
    └── toon_render-0.47.17.zip   ← install this ZIP in Blender
```

**Alternative:** Download the [installable ZIP directly](https://github.com/jairoGD/toon-render/raw/refs/heads/main/toon_render-0.47.17.zip) and skip steps 1–3. Do not extract that file before installing it.

### Start rendering

1. In **Render Properties**, select **Toon Render** as the render engine.
2. Select a mesh and create a material in **Material Properties**. Open the **Toon Shader Editor** to edit its nodes.
3. Add a light, switch the 3D Viewport to **Rendered** shading for a preview, and press **F12** for a final image.

The [previous user guide](https://github.com/jairoGD/toon-render/blob/2b61567811414d211eb036737c89504ea2e99ad3/docs/USER_GUIDE.md) explains each step and maps the add-on's controls to Blender's panels.

## Source and versions

This repository contains the current installable ZIP. The add-on source is inside its `toon_render/` package folder. The earlier [source tree and development tests](https://github.com/jairoGD/toon-render/tree/2b61567811414d211eb036737c89504ea2e99ad3) remain available in Git history.

The current version is **0.47.17**. Earlier packages remain available in the [version archive](https://github.com/jairoGD/toon-render/blob/2b61567811414d211eb036737c89504ea2e99ad3/versions/README.md) and [Releases](https://github.com/jairoGD/toon-render/releases). For a normal installation, use the latest ZIP linked above.

The add-on is under active development. If a scene depends on a specific build, keep that ZIP with the project before upgrading.
