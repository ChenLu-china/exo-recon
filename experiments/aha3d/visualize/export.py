"""Export a Y-up cutaway of the frozen dual_001 scenes for the browser only."""

import json
from pathlib import Path

import bpy
from mathutils import Matrix

frame = json.loads(Path("frame.json").read_text())
transform = Matrix(frame["base"]).to_4x4() @ Matrix.Translation(frame["offset"])
for index in range(2):
    bpy.ops.wm.open_mainfile(filepath=f"/work/round{index}.blend", use_scripts=False)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in bpy.context.scene.objects:
        if obj.parent or not obj.get("semantic_class"):
            continue
        if obj.name in {"ceiling", "north", "south", "east", "entrance", "west"}:
            continue
        obj.matrix_world = transform.inverted() @ obj.matrix_world
        for part in [obj, *obj.children_recursive]:
            if part.type in {"EMPTY", "MESH", "CURVE"} and not part.hide_render:
                part.select_set(True)
    bpy.context.view_layer.update()
    bpy.ops.export_scene.gltf(
        filepath=f"/work/round{index}.glb",
        use_selection=True,
        export_apply=True,
        export_animations=False,
        export_cameras=False,
        export_lights=False,
        export_yup=True,
    )
