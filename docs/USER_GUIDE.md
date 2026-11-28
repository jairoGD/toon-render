# Toon Render user guide

This guide covers Toon Render 0.47.14. The add-on requires Blender 4.5 or newer.

## Render a first scene

1. Install the [latest release ZIP](https://github.com/jairoGD/toon-render/releases/latest) in Blender and enable **Toon Render**. Keep the ZIP compressed when installing it.
2. Open **Render Properties** (camera icon) and select **Toon Render** in **Render Engine**.
3. Add a mesh and a camera to the scene. Select the mesh, open **Material Properties** (material icon), and click **New** to create a Toon material.
4. Change an editor area to **Toon Shader Editor** using its editor-type selector. Select the mesh and its material. The new material contains a **Toon Surface** connected to **Material Output**. Set the Toon Surface color or connect other nodes to it.
5. Add a Sun, Point, or Spot light. Adjust its **Color** and **Strength** in **Light Properties > Toon Render Light**. The **World Properties > Ambient Lighting** panel controls the ambient contribution.
6. Switch the 3D Viewport to **Rendered** shading to preview the scene. Press **F12** for a final still image. Use Blender's **Output Properties** for image size and format, and save the rendered image from the Render Result window.

The viewport and final render have separate quality switches. If a preview differs from the final image, compare **Render Properties > Toon Render > Viewport Preview** with **Final Render**, especially **Shadows**, **Post Processing**, and resolution.

## Where the controls are

| Blender area | Toon Render controls |
| --- | --- |
| **Render Properties** | Choose the render engine. **Toon Render** contains **Transparent** (for PNG output), **Viewport Preview** resolution/shadows/post processing, and **Final Render** resolution/shadows/shadow-map resolution/post processing. |
| **Material Properties** | Create and assign Toon materials; manage material slots. The **Toon Render** panel has Double Sided, Unlit, Cast Shadow, Receive Shadow, and Color Transmission Strength. |
| **Toon Shader Editor** | Edit the active Toon material's node graph. The header selects materials and slots; **Add** contains Shader, Texture, Color, and Utilities node groups. |
| **Light Properties** (Sun, Point, Spot) | **Toon Render Light** sets color and strength; Point lights also have Max Distance, Range Fade, and Falloff. **Toon Render Shadows** sets shadow enablement, resolution, distance/cascades where applicable, bias, softness, and strength. |
| **World Properties** | **Viewport Display** sets the background color. **Ambient Lighting** controls solid or hemisphere ambient light. **Toon Render Post Processing** contains the ordered effect stack and **+ Add** menu. Create a World first if the panels ask for one. |
| **Camera Data Properties** | **Lens** controls perspective, orthographic, or supported panoramic projections. Panoramic cameras also expose face resolution for final and viewport rendering. |
| **3D Viewport header** | **Toon Render > Convert Materials to Toon Render** converts supported Blender materials in the current scene. Review the result: complex node networks may only convert partially. |

## Materials and nodes

Toon Render uses its own node tree in the **Toon Shader Editor**. A basic material connects **Toon Surface > Shader** to **Material Output > Surface**. Toon Surface accepts color, emission, roughness, metalness, normal, and alpha. Connect an **Image Texture** to Color for a textured surface; add **UV Map** or **Mapping** when you need explicit texture coordinates. For normal maps, connect **Image Texture > Normal Map > Toon Surface**.

The **Add** menu includes **Shader to RGB**, **Shadow Mask**, **Proximity Mask**, **Z Depth**, and **Fresnel**; image textures and flipbooks; color ramps, mixing, blur, and channel operations; and math, time, and range mapping. Material Properties controls whether a material casts or receives shadows, renders unlit, or draws both sides. Toon Surface controls transparency and render priority.

To reuse an existing Blender material, choose **Toon Render > Convert Materials to Toon Render** in the 3D Viewport header. The converter makes Toon copies for supported Principled BSDF materials and leaves the originals in the file. Check texture connections and the final appearance after conversion.

## Lighting, shadows, and effects

Sun, Point, and Spot lights have Toon Render controls in **Light Properties**. Enable shadows per light in **Toon Render Shadows**. Sun lights support cascades; Point lights support distance and falloff controls. The viewport and final render can independently enable shadows in **Render Properties**.

Add effects in **World Properties > Toon Render Post Processing > + Add**. Available effects are **Outline / Lineart**, **Mosaic**, **Color Adjust**, **Bloom**, **Ambient Occlusion**, and **Color Transmission**. Effects run in list order; use the arrows to change that order. Select an effect in the list to edit it. Most effects can be limited to selected materials. Bloom uses emission from Toon Surface materials.

## Camera and output

Regular perspective and orthographic cameras work through **Camera Data Properties > Lens**. Panoramic cameras support **Equirectangular** and **Fisheye Equisolid** projections. For panoramas, adjust **Render Face Resolution** and **Viewport Face Resolution** in the camera panel; final panorama compositing is under **Render Properties > Toon Render > Final Render**.

For a transparent still image, choose **PNG** in Blender's **Output Properties**, then enable **Render Properties > Toon Render > Transparent**. This switches PNG output to RGBA. Other output settings, including dimensions and destination, remain in Blender's standard Output Properties.

## Practical checks

- Toon Render materials use the dedicated Toon node tree. A regular Blender shader graph is not interpreted as a Toon material; use the converter where possible.
- Post effects and ambient settings belong to the scene's World. Create or select a World before editing them.
- Lower **Viewport Preview > Resolution** for a faster interactive preview. Lower shadow-map or panorama face resolution if those parts dominate render time.
- Source code is in [`toon_render/`](../toon_render/); archived installable builds are in [`versions/`](../versions/README.md).
