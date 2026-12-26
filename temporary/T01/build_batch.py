"""Private batch construction controller for Blender 4.5."""
import bpy
import json
import sys
import traceback
from pathlib import Path

batch_path, module_dir, output_dir = sys.argv[sys.argv.index("--")+1:]
sys.path.insert(0, module_dir)
import manual_geometry as geometry
batch = json.loads(Path(batch_path).read_text())
root = Path(output_dir)
root.mkdir(parents=True, exist_ok=True)
report = []
for asset in batch["assets"]:
    aid = asset["id"]
    if not aid.startswith("T01.") or not aid[4:].isdigit():
        raise ValueError("Invalid asset identity")
    folder = root / aid
    folder.mkdir(exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    materials = {key: geometry.material(key, **value) for key,value in batch["palette"].items()}
    records = []
    for component in asset["geometry"]["components"]:
        cid = component["id"]
        try:
            objects = geometry.build_component(cid, component, materials)
            collection = bpy.data.collections.new(cid)
            bpy.context.scene.collection.children.link(collection)
            for obj in objects:
                for old in list(obj.users_collection):
                    old.objects.unlink(obj)
                collection.objects.link(obj)
            bpy.data.libraries.write(str(folder / (cid + ".blend")), {collection}, fake_user=True)
            records.append({"id":cid,"status":"geometry_generated","objects":len(objects)})
        except Exception as exc:
            records.append({"id":cid,"status":"blocked","error":str(exc)})
    generated = sum(r["status"]=="geometry_generated" for r in records)
    if generated:
        bpy.ops.wm.save_as_mainfile(filepath=str(folder / "assembly.blend"))
        bpy.ops.export_scene.gltf(filepath=str(folder / "assembly.glb"), export_format="GLB")
    result = {"id":aid,"components":records,"generated_components":generated,"required_components":len(records),"production_approved":False,"unity_verified":False,"G0":"blocked","G1":"candidate_only" if generated else "blocked","G2":"untested","G3":"untested","G4":"untested","blockers":asset["blockers"]}
    (folder / "diagnostics.json").write_text(json.dumps(result,indent=2))
    report.append(result)
(root / "batch_report.json").write_text(json.dumps(report,indent=2))
