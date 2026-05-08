═══════════════════════════════════════════════════════════════
  Blender → Web 3D Model Export Guide
  Place the exported file at:  static/3d/campus.glb
═══════════════════════════════════════════════════════════════

WHY GLB:
  GLB is the binary form of glTF 2.0 — the modern web standard for
  3D models. Single file, preserves materials, textures, lighting.
  Works natively with <model-viewer> used by the dashboard.

═══════════════════════════════════════════════════════════════
EXPORT STEPS (Blender 3.x / 4.x)
═══════════════════════════════════════════════════════════════

  1. Open your campus scene in Blender.

  2. Save the .blend first (Ctrl+S) to preserve your source file.

  3. Go to:  File → Export → glTF 2.0 (.glb/.gltf)

  4. At the bottom of the Export dialog, in the sidebar:

     ┌─ Format ─────────────────────────────────────┐
     │  Format: glTF Binary (.glb)                  │
     │  Copyright: (optional)                       │
     └──────────────────────────────────────────────┘

     ┌─ Include ────────────────────────────────────┐
     │  [ ] Selected Objects       (leave off)      │
     │  [x] Visible Objects        (ON)             │
     │  [ ] Renderable Objects                      │
     │  [x] Active Collection      (if you use one) │
     │  [ ] Custom Properties                       │
     └──────────────────────────────────────────────┘

     ┌─ Transform ──────────────────────────────────┐
     │  [x] +Y Up                  (critical!)      │
     └──────────────────────────────────────────────┘

     ┌─ Geometry ───────────────────────────────────┐
     │  [x] Apply Modifiers                         │
     │  [x] UVs                                     │
     │  [x] Normals                                 │
     │  [x] Tangents                                │
     │  [x] Vertex Colors                           │
     │  [x] Loose Edges                             │
     │  [x] Loose Points                            │
     │  Materials: Export                           │
     │  Images: Automatic                           │
     │  Image Format: Automatic                     │
     │  [ ] Compression (Draco)  ← LEAVE OFF        │
     └──────────────────────────────────────────────┘
     (Draco shrinks file size but slightly lossy — you asked
      for no quality loss, so keep it off.)

     ┌─ Animation ──────────────────────────────────┐
     │  [x] Animation             (only if you have │
     │  [x] Limit to Playback Range   animations)   │
     │  [x] NLA Strips                              │
     │  [x] Shape Keys                              │
     └──────────────────────────────────────────────┘

  5. Name the file:  campus.glb

  6. Save to:  C:\Users\M.Gulfam\Desktop\LGU_Smart_Campus\static\3d\campus.glb

  7. Refresh the dashboard in your browser → click "3D Model" tab.

═══════════════════════════════════════════════════════════════
QUALITY & SIZE TIPS
═══════════════════════════════════════════════════════════════

  • Target file size: under 50 MB for smooth web loading.
    If larger, consider reducing polygon count in Blender
    (Decimate modifier) BEFORE export — not Draco compression.

  • Textures: keep them at native resolution for best quality.
    The exporter embeds them inside the GLB automatically.

  • If the model loads dark in the browser, the scene may be
    missing a light. <model-viewer> adds its own environment
    lighting by default so this usually isn't an issue.

  • If parts of the model look flipped / inside-out, check your
    face normals in Blender (Mesh → Normals → Recalculate Outside).

═══════════════════════════════════════════════════════════════
TESTING BEFORE DEPLOYMENT
═══════════════════════════════════════════════════════════════

  Preview your GLB at:  https://gltf-viewer.donmccurdy.com/
  (Drag your exported .glb onto the page — same renderer as
   <model-viewer>, so if it looks right there, it'll look right
   in the dashboard.)

