"""The scenes of render.py and bare.py as models to turn in the hand: simulator/hardware/models/<build>.glb and <build>-board.glb.

    Blender -b -P hardware/models.py -- <folder of bare.py> <out folder> [build ...]

What is drawn is what the pictures show. Each part keeps its own node, named after what it is, so that the page can say what a finger
touches; the display is the node "screen" and what turns is "knob". scripts/models.sh makes them small.
"""
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import render as r  # noqa: E402
import bare  # noqa: E402

FINISHED = ("d1mini", "uno", "knob", "dial", "embed", "embed4732", "pager", "advance", "rotary")
BARE = ("d1mini", "uno", "knob", "dial", "embed", "advance", "rotary")
# One word of the shop for the name KiCad gives a shape; the first that fits.
PARTS = [("WROOM", "esp32"), ("ESP", "esp8266"), ("DIP-28", "avr"), ("DIP_28", "avr"), ("BarrelJack", "jack"), ("USB_C", "usb"), ("USB", "usb"), ("PTS810", "button"), ("SW_", "button"), ("JST", "socket"), ("PinHeader", "pins"), ("PinSocket", "pins"), ("SOT-223", "regulator"),
         ("SOT-23", "transistor"), ("QFN", "chip"), ("SOIC", "chip"), ("LQFP", "chip"), ("Crystal", "crystal"), ("LED", "light"), ("microSD", "card"), ("TF", "card"), ("Card", "card"),
         ("0402", "small"), ("0603", "small"), ("0805", "small"), ("1206", "small"), ("CP_", "small"), ("L_", "coil"), ("D_", "small")]
WORDS = {"small_knob": "knob", "tuning_knob": "knob", "key": "key", "keycap": "key", "encoder": "encoder", "tft": "display", "wire": "wire", "cable": "cable", "toroid": "coil", "dupont": "wire", "jumper": "wire", "to_knob": "wire", "oled": "display", "breadboard": "breadboard", "encoder_module": "encoder", "usb_b": "usb", "uno_rest": "board", "d1mini_rest": "esp8266"}


def named(module, function, word):
    """What `function` adds to the scene bears `word`, unless something inside has named it already."""
    was = getattr(module, function)

    def call(*a, **k):
        before = set(bpy.data.objects)
        got = was(*a, **k)
        for x in set(bpy.data.objects) - before:
            if "part" not in x:
                x["part"] = word
        return got
    setattr(module, function, call)


for f, word in WORDS.items():
    for m in (bare, r):
        if hasattr(m, f):
            named(m, f, word)


def plain(mat):
    """glTF knows colours and textures, not the noise of a lathe: what a node computes becomes one number."""
    if not mat or not mat.use_nodes or "plain" in mat:
        return
    mat["plain"] = True
    tree, p = mat.node_tree, mat.node_tree.nodes.get("Principled BSDF")
    if not p:
        return
    for link in list(tree.links):
        if link.to_node != p:
            continue
        source, socket = link.from_node, link.to_socket.name
        if source.type == "TEX_IMAGE":
            continue
        if socket == "Base Color" and source.type == "VECT_MATH":
            p.inputs["Base Color"].default_value = (*source.inputs[0].default_value[:3], 1)
        elif socket == "Roughness":
            p.inputs["Roughness"].default_value = 0.3
        tree.links.remove(link)
    if p.inputs["Emission Color"].is_linked:      # the glass of a display, lit from inside
        p.inputs["Emission Strength"].default_value = 1


def name(x):
    model = x.data.name
    if x.data.name.startswith("face"):
        return "screen"
    if "part" in x:
        return x["part"]
    for key, word in PARTS:
        if key in model:
            return f"{word}:{model.split('.')[0]}" if word in ("chip", "transistor", "regulator") else word
    if any(model.split(".")[0].endswith(k) for k in ("soldermask", "copper", "via", "pad", "silkscreen", "PCB")):
        return "board"
    return "case"


def export(key, scene, out):
    r.start()
    done = []
    bare.shoot = r.camera = lambda *a, **k: done.append(True)
    r.take = r.dark_room = r.lights = lambda *a, **k: None
    scene()
    for x in [x for x in bpy.data.objects if x.name.startswith("table") or x.type in ("LIGHT", "CAMERA")]:
        bpy.data.objects.remove(x)
    bpy.ops.object.select_all(action="DESELECT")
    solid = [x for x in bpy.data.objects if x.type in ("MESH", "CURVE", "FONT")]
    groups = {}
    for x in solid:
        groups.setdefault(name(x), []).append(x)
    for x in solid:
        x.select_set(True)
        bpy.context.view_layer.objects.active = x
    bpy.ops.object.convert(target="MESH")
    # Many pieces of one kind are one thing for who looks, save for those one touches one by one.
    count = 0
    for word, some in groups.items():
        for x in some:
            for slot in x.material_slots:
                plain(slot.material)
        for n, x in enumerate(some):
            x.name = word if len(some) == 1 else f"{word}#{n}"
            count += len(x.data.polygons)
    file = Path(out).resolve() / f"{key}.glb"
    bpy.ops.export_scene.gltf(filepath=str(file), export_format="GLB", use_selection=False, export_apply=True, export_lights=False, export_cameras=False, export_extras=False, export_yup=True)
    print("MODEL", key, count, "faces", file.stat().st_size // 1024, "KB", {k: len(v) for k, v in groups.items()})


if __name__ == "__main__":
    wanted = r.WANTED or [*FINISHED, *(f"{k}-board" for k in BARE)]
    for key in wanted:
        scene = bare.SCENES[key] if key.startswith(("d1mini", "uno")) else getattr(bare, key.removesuffix("-board")) if key.endswith("-board") else r.SCENES[key]
        export(key, scene, r.OUT)
