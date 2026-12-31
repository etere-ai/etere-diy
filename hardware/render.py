"""Pictures of the builds as they come out: the printed parts are the STL files of this folder, the displays show what the firmware draws.

    Blender -b -P hardware/render.py -- <folder of the faces> <out folder> [build ...] [--draft] [--blend]

The folder of the faces has dial.png, embed.png, embed4732.png, pager.png, advance.png, rotary.png and rotary-menu.png. Millimetres everywhere, ten to a Blender unit.
Beside each picture of a build, a .json says where its display, knob and keys are in it, in the pixels of 1200 x 800: the simulator
puts the live ones there. With --blend each scene is saved as a Blender file, with all it needs inside, in place of its picture.
"""
import json
import math
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from front import CAP, EDGE, HOLE, KNOB, PANELS, PLATE, ROUND, SKIRT, TICKS, screws as plate_screws  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:]
DRAFT, BLEND = "--draft" in args, "--blend" in args
FACES, OUT, *WANTED = [a for a in args if not a.startswith("--")]
MM = 0.1
MARKS = []  # (what, the group it is in, its corners there, in millimetres)
LEAN = math.radians(20)


def srgb(code):
    v = [int(code[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return (*[c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in v], 1)


def material(name, colour, rough=0.5, metal=0.0, layers=0.0, axis="Y", edge=0.35, **more):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    tree = m.node_tree
    p = tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = srgb(colour)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    for k, v in more.items():
        p.inputs[k.replace("_", " ")].default_value = v
    soft = None
    if edge:
        soft = tree.nodes.new("ShaderNodeBevel")
        soft.samples = 6
        soft.inputs["Radius"].default_value = edge * MM
        tree.links.new(soft.outputs[0], p.inputs["Normal"])
    if layers:
        # 0.2 mm layers, as a printer leaves them.
        at = tree.nodes.new("ShaderNodeTexCoord")
        wave = tree.nodes.new("ShaderNodeTexWave")
        wave.bands_direction = axis
        wave.inputs["Scale"].default_value = 1 / (0.2 * MM) / 20 * math.tau / 2
        wave.inputs["Distortion"].default_value = 0.4
        bump = tree.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = layers
        bump.inputs["Distance"].default_value = 0.05 * MM
        tree.links.new(at.outputs["Object"], wave.inputs["Vector"])
        tree.links.new(wave.outputs["Color"], bump.inputs["Height"])
        tree.links.new(soft.outputs[0], bump.inputs["Normal"])
        tree.links.new(bump.outputs[0], p.inputs["Normal"])
    return m


def lit(name, file, strength=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    tree = m.node_tree
    p = tree.nodes["Principled BSDF"]
    image = tree.nodes.new("ShaderNodeTexImage")
    image.image = bpy.data.images.load(str(Path(FACES).resolve() / file))
    p.inputs["Base Color"].default_value = (0.004, 0.004, 0.004, 1)
    p.inputs["Roughness"].default_value = 0.12
    p.inputs["Specular IOR Level"].default_value = 0.12   # a coated glass
    tree.links.new(image.outputs[0], p.inputs["Emission Color"])
    p.inputs["Emission Strength"].default_value = strength
    return m


def finish(o, mat, parent=None, smooth=30):
    o.data.materials.clear()
    o.data.materials.append(mat)
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    if smooth:
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(smooth))
    o.select_set(False)
    if parent:
        o.parent = parent
    return o


def stl(path, mat, place, parent=None):
    """`place` takes the file's millimetres to the build's own: x right, y away, z up."""
    bpy.ops.object.select_all(action="DESELECT")
    bpy.ops.wm.stl_import(filepath=str(HERE / path))
    o = bpy.context.object
    o.data.transform(Matrix.Scale(MM, 4) @ place)
    return finish(o, mat, parent)


def turned(profile, mat, parent=None, steps=160, place=Matrix()):
    """A solid of revolution round z, from (radius, height) pairs."""
    points = [(r * math.cos(math.tau * i / steps), r * math.sin(math.tau * i / steps), z) for r, z in profile for i in range(steps)]
    faces = [(a * steps + i, a * steps + (i + 1) % steps, (a + 1) * steps + (i + 1) % steps, (a + 1) * steps + i)
             for a in range(len(profile) - 1) for i in range(steps)]
    if profile[0][0] > 0:
        faces.append(tuple(reversed(range(steps))))
    if profile[-1][0] > 0:
        faces.append(tuple(range((len(profile) - 1) * steps, len(profile) * steps)))
    return solid("turned", points, faces, mat, parent, place)


def solid(name, points, faces, mat, parent=None, place=Matrix(), smooth=30):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([Vector(p) for p in points], [], faces)
    mesh.validate()
    mesh.transform(Matrix.Scale(MM, 4) @ place)
    o = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(o)
    return finish(o, mat, parent, smooth)


def box(size, at, mat, parent=None, round_=0.5, place=Matrix(), segments=5):
    bpy.ops.object.select_all(action="DESELECT")
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.object
    o.data.transform(Matrix.Scale(MM, 4) @ place @ Matrix.Translation(at) @ Matrix.Diagonal((*size, 1)))
    if round_:
        b = o.modifiers.new("round", "BEVEL")
        b.width, b.segments = round_ * MM, segments
        bpy.ops.object.modifier_apply(modifier="round")
    return finish(o, mat, parent)


def mark(what, parent, place, w, h):
    """A flat part to find again in the picture: w along x and h along y of its place."""
    MARKS.append((what, parent, [place @ Vector((x * w / 2, y * h / 2, 0)) for x, y in ((-1, 1), (1, 1), (1, -1), (-1, -1))]))


def seen(cam):
    """The marks in the picture, from the top left corner of each and clockwise."""
    bpy.context.view_layer.update()
    found = dict(keys=[])
    for what, parent, corners in MARKS:
        at = [world_to_camera_view(bpy.context.scene, cam, parent.matrix_world @ (c * MM)) for c in corners]
        at = [[round(1200 * p.x, 2), round(800 * (1 - p.y), 2)] for p in at]
        if what in ("screen", "knob"):
            found[what] = at
        else:
            found["keys"].append(dict(name=what.lower(), at=at))
    return found


def picture(w, h, mat, place, parent=None, disc=False):
    """A flat image, seen from -y, or a round one."""
    mesh = bpy.data.meshes.new("face")
    ring = [(math.cos(math.tau * i / 96) / 2, math.sin(math.tau * i / 96) / 2) for i in range(96)] if disc else [(-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5)]
    mesh.from_pydata([(x * w, 0, z * h) for x, z in ring], [], [tuple(range(len(ring)))])
    uv = mesh.uv_layers.new()
    for i, (x, z) in enumerate(ring):
        uv.data[i].uv = (x + .5, z + .5)
    mesh.transform(Matrix.Scale(MM, 4) @ place)
    if parent:
        mark("screen", parent, place @ Matrix.Rotation(math.pi / 2, 4, "X"), w, h)
    o = bpy.data.objects.new("face", mesh)
    bpy.context.collection.objects.link(o)
    return finish(o, mat, parent, 0)


def cable(points, mat, thick=3.6):
    curve = bpy.data.curves.new("cable", "CURVE")
    curve.dimensions, curve.bevel_depth, curve.bevel_resolution, curve.resolution_u = "3D", thick / 2 * MM, 8, 40
    line = curve.splines.new("NURBS")
    line.points.add(len(points) - 1)
    for p, at in zip(line.points, points):
        p.co = (*[c * MM for c in at], 1)
    line.use_endpoint_u, line.order_u = True, 4
    o = bpy.data.objects.new("cable", curve)
    o.data.materials.append(mat)
    bpy.context.collection.objects.link(o)


def group():
    o = bpy.data.objects.new("build", None)
    bpy.context.collection.objects.link(o)
    return o


def start():
    MARKS.clear()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    gpu = bpy.context.preferences.addons["cycles"].preferences
    gpu.compute_device_type = "METAL"
    gpu.get_devices()
    for d in gpu.devices:
        d.use = d.type == "METAL"
    scene.cycles.device = "GPU"
    scene.cycles.samples = 48 if DRAFT else 160
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 16
    scene.cycles.transmission_bounces = 16
    scene.render.resolution_x, scene.render.resolution_y = (900, 600) if DRAFT else (1800, 1200)
    scene.view_settings.view_transform = "Khronos PBR Neutral"  # keeps the amber of the displays
    world = bpy.data.worlds.new("room")
    scene.world = world
    world.use_nodes = True
    tree = world.node_tree
    room = tree.nodes.new("ShaderNodeTexEnvironment")
    room.image = bpy.data.images.load(str(Path(bpy.utils.system_resource("DATAFILES")) / "studiolights/world/interior.exr"))
    grey = tree.nodes.new("ShaderNodeHueSaturation")    # its walls are brick
    grey.inputs["Saturation"].default_value = 0.3
    tree.links.new(room.outputs[0], grey.inputs["Color"])
    tree.links.new(grey.outputs[0], tree.nodes["Background"].inputs[0])
    tree.nodes["Background"].inputs[1].default_value = 0.9
    # The table, going up behind as in a photographer's studio.
    table = material("table", "#dcdad4", 0.62, edge=0)
    n, deep = 24, 420
    rows = [(-900, 0), (deep, 0)] + [(deep + 260 * math.sin(a * math.pi / 2 / n), 260 - 260 * math.cos(a * math.pi / 2 / n)) for a in range(1, n + 1)] + [(deep + 260, 1500)]
    points = [(x, y, z) for y, z in rows for x in (-2500, 2500)]
    solid("table", points, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(rows) - 1)], table, smooth=60)


def take(name):
    if not BLEND:
        return bpy.ops.render.render(write_still=True)
    bpy.ops.file.pack_all()
    # Packed, they need no folder: nobody else has these.
    for one in [*bpy.data.images, *bpy.data.fonts]:
        if one.filepath and one.filepath != "<builtin>":
            one.filepath = "//" + Path(one.filepath).name
            for inside in getattr(one, "packed_files", ()):
                inside.filepath = one.filepath
    bpy.context.scene.render.filepath = f"//{name}.png"
    file = Path(OUT).resolve() / f"etere-{name}.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(file), compress=False, copy=True)
    # The windows of Blender remember the folder of whoever saves.
    home = str(Path.home()).encode()
    file.write_bytes(file.read_bytes().replace(home, bytes(len(home))))
    bpy.ops.wm.open_mainfile(filepath=str(file), load_ui=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(file), compress=True)
    Path(f"{file}1").unlink(missing_ok=True)


def colours():
    return dict(
        shell=material("shell", "#26272a", 0.55, layers=0.12, axis="Y"),
        knob=material("knob", "#d9661f", 0.42, layers=0.10, axis="Y", edge=0.25),
        metal=material("metal", "#c9ccd0", 0.22, 1.0, edge=0.15),
        black=material("black", "#0b0b0c", 0.35, edge=0.2),
        red=material("red", "#b8261b", 0.3, edge=0.3),
        cable=material("cable", "#1b1c1e", 0.6, edge=0),
        rubber=material("rubber", "#101011", 0.8, edge=0),
    )


# From the file of a part to its place in the box, front at y = 0.
def of_shell(w):
    return Matrix(((-1, 0, 0, w), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))


def of_back(d):
    return Matrix(((1, 0, 0, 0), (0, 0, -1, d + 2.8), (0, 1, 0, 0), (0, 0, 0, 1)))


def stand(o, w, d, turn):
    """On its base: the front leans back twenty degrees."""
    o.matrix_world = Matrix.Rotation(turn, 4, "Z") @ Matrix.Translation((0, 0, 0.8 * MM)) @ Matrix.Rotation(-LEAN, 4, "X") @ Matrix.Translation((-w / 2 * MM, 0, 0))


def feet(w, d, c, o):
    for x in (14, w - 14):
        for y in (12, d - 8):
            turned([(4.5, -1.4), (4.5, 0.2)], c["rubber"], o, place=Matrix.Translation((x, y, y * math.tan(LEAN))) @ Matrix.Rotation(LEAN, 4, "X"))


def brushed(name="brushed", colour="#4c5057", turned_=False):
    """Aluminium: brushed along x, or turned on a lathe about its own axis."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    tree, link = m.node_tree, m.node_tree.links.new
    p = tree.nodes["Principled BSDF"]
    p.inputs["Metallic"].default_value = 1
    at = tree.nodes.new("ShaderNodeTexCoord")
    grain = tree.nodes.new("ShaderNodeTexNoise")
    grain.inputs["Detail"].default_value = 6
    if turned_:
        # Rings: the noise sees only how far from the axis it is.
        far = tree.nodes.new("ShaderNodeVectorMath")
        far.operation = "LENGTH"
        flat = tree.nodes.new("ShaderNodeVectorMath")
        flat.operation = "MULTIPLY"
        flat.inputs[1].default_value = (1, 1, 0)
        link(at.outputs["Object"], flat.inputs[0])
        link(flat.outputs[0], far.inputs[0])
        link(far.outputs["Value"], grain.inputs["Vector"])
        grain.inputs["Scale"].default_value = 60
        p.inputs["Anisotropic"].default_value = 0.85
        along = tree.nodes.new("ShaderNodeTangent")
        along.direction_type, along.axis = "RADIAL", "Z"
        link(along.outputs[0], p.inputs["Tangent"])
    else:
        stretch = tree.nodes.new("ShaderNodeMapping")
        stretch.inputs["Scale"].default_value = (0.35, 1, 70)
        link(at.outputs["Object"], stretch.inputs["Vector"])
        link(stretch.outputs[0], grain.inputs["Vector"])
        grain.inputs["Scale"].default_value = 1.6
        p.inputs["Anisotropic"].default_value = 0.6
    shade = tree.nodes.new("ShaderNodeMapRange")
    shade.inputs["From Min"].default_value, shade.inputs["From Max"].default_value = 0.3, 0.7
    shade.inputs["To Min"].default_value, shade.inputs["To Max"].default_value = 0.82, 1.12
    link(grain.outputs[0], shade.inputs["Value"])
    tint = tree.nodes.new("ShaderNodeVectorMath")
    tint.operation = "SCALE"
    tint.inputs[0].default_value = srgb(colour)[:3]
    link(shade.outputs[0], tint.inputs["Scale"])
    link(tint.outputs[0], p.inputs["Base Color"])
    rough = tree.nodes.new("ShaderNodeMapRange")
    rough.inputs["To Min"].default_value, rough.inputs["To Max"].default_value = (0.2, 0.32) if turned_ else (0.3, 0.46)
    link(grain.outputs[0], rough.inputs["Value"])
    link(rough.outputs[0], p.inputs["Roughness"])
    bump = tree.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.1
    bump.inputs["Distance"].default_value = 0.03 * MM
    link(grain.outputs[0], bump.inputs["Height"])
    link(bump.outputs[0], p.inputs["Normal"])
    return m


def outline(w, h, r, steps=10):
    """A rounded rectangle about the origin, counter-clockwise."""
    corners = ((w / 2 - r, h / 2 - r, 0), (r - w / 2, h / 2 - r, 90), (r - w / 2, r - h / 2, 180), (w / 2 - r, r - h / 2, 270))
    return [(x + r * math.cos(math.radians(a + 90 * i / steps)), y + r * math.sin(math.radians(a + 90 * i / steps))) for x, y, a in corners for i in range(steps + 1)]


def layers(rings, mat, parent, place, smooth=30):
    """A solid out of outlines of the same number of points, each at its height; the last one closed."""
    n = len(rings[0][0])
    points = [(x, y, z) for ring, z in rings for x, y in ring]
    faces = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(len(rings) - 1) for i in range(n)]
    faces.append(tuple(range((len(rings) - 1) * n, len(rings) * n)))
    return solid("part", points, faces, mat, parent, place, smooth)


def facing(x, z, y=0.0):
    """On the front of the panel: x right, y up, z towards the eye."""
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.pi / 2, 4, "X")


def lettering(words, high, mat, parent, place, align="middle", spacing=0.26, font="Bold"):
    curve = bpy.data.curves.new(words, "FONT")
    curve.body = words
    curve.font = bpy.data.fonts.load(str(HERE / f"fonts/BarlowCondensed-{font}.ttf"), check_existing=True)
    curve.size = high / 0.7 * MM   # the capitals of Barlow are 0.7 of its size
    curve.space_character = 1 + spacing
    curve.align_x = {"middle": "CENTER", "left": "LEFT"}[align]
    curve.align_y = "CENTER"
    curve.extrude = 0.02 * MM
    curve.materials.append(mat)
    o = bpy.data.objects.new(words, curve)
    bpy.context.collection.objects.link(o)
    o.parent = parent
    place = place.copy()
    place.translation *= MM
    o.matrix_local = place
    return o


def hex_screw(x, z, c, o, y):
    at = facing(x, z, y)
    turned([(2.9, -0.4), (2.9, 1.1), (2.5, 1.5), (1.55, 1.5)], c["dark"], o, 60, at)
    ring_ = [(1.55 * math.cos(a), 1.55 * math.sin(a)) for a in (math.tau * i / 6 + 0.3 for i in range(6))]
    layers([(ring_, 1.5), (ring_, 0.2)], c["pit"], o, at, 0)


def keycap(word, c, o, at, up=5.4):
    """1.25u, the letters printed in the plastic, on a switch clipped in the plate; `up`: 0 for a cap alone on the table."""
    w, h = CAP
    mark(word, o, at @ Matrix.Translation((0, 0, up + 7)), w, h)
    if up:
        box((15.6, 15.6, 1), (0, 0, 0.5), c["skirt"], o, 0.3, at)
        layers([(outline(14, 14, 0.6), 1), (outline(11, 11, 0.6), 6.6)], c["skirt"], o, at)
    layers([(outline(w, h, 2.0), up), (outline(w, h, 2.0), up + 4.9), (outline(w - 0.5, h - 0.5, 1.9), up + 6.1), (outline(w - 1.3, h - 1.3, 1.7), up + 6.8),
            (outline(w - 2.4, h - 2.4, 1.4), up + 7)], c["cap"], o, at, 60)
    lettering(word, 3.1, c["legend"], o, at @ Matrix.Translation((0, 0, up + 7.02)), spacing=0.14)


def tuning_knob(x, z, c, o, y, scale=1.0, dimple=125):
    at = facing(x, z, y) @ Matrix.Scale(scale, 4)
    turned([(SKIRT + 1.7, 0.02), (SKIRT + 1.7, 0.06), (0.01, 0.06)], c["pit"], o, place=at)
    ribs = 72
    round_ = []
    for i in range(ribs * 8):
        a = math.tau * i / (ribs * 8)
        round_.append((a, 0.55 * max(0, math.cos(a * ribs)) ** 0.6))
    skirt = lambda r, cut: [((r - cut * d) * math.cos(a), (r - cut * d) * math.sin(a)) for a, d in round_]
    layers([(skirt(SKIRT, 1), 1), (skirt(SKIRT, 1), 9.5), (skirt(SKIRT - 0.7, 0.8), 10.6), (skirt(SKIRT - 4.5, 0.4), 12.2), (skirt(KNOB + 0.4, 0), 12.4)], c["skirt"], o, at, 50)
    # The metal cap, with its bevel, turned on the lathe; the dimple is cut out of it.
    edge = [(KNOB, 12.0), (KNOB, 17.4), (KNOB - 0.9, 18.3)]
    # In its own coordinates, for the lathe's marks to go round its axis.
    body = turned([*edge, (0.01, 18.3)], c["turned"], o, 240)
    own = at.copy()
    own.translation *= MM
    body.matrix_local = own
    mark("knob", o, at @ Matrix.Translation((0, 0, 18.3)), 2 * KNOB, 2 * KNOB)
    a, r, far = math.radians(dimple), 4.6, KNOB - 6.6
    ball = turned([(0.01, -9)] + [(9 * math.cos(t), 9 * math.sin(t)) for t in (math.radians(-88 + 176 * i / 48) for i in range(49))] + [(0.01, 9)], c["polished"], None, 96,
                  Matrix.Translation((far * math.cos(a), far * math.sin(a), 18.3 + math.sqrt(81 - r * r))))
    ball.parent, ball.matrix_local = o, own
    cut = body.modifiers.new("dimple", "BOOLEAN")
    cut.operation, cut.object, cut.solver = "DIFFERENCE", ball, "EXACT"
    ball.hide_render = True
    return body


def faceplate(name, c, o, y=-PLATE, bare=False):
    """The metal of front.py with everything that is on it, its face at y. `bare`: as it comes from the workshop, with its holes."""
    p = PANELS[name]
    w, h, _ = p["size"]
    middle = facing(w / 2, h / 2, y)
    layers([(outline(w - 2 * EDGE, h - 2 * EDGE, ROUND), -PLATE), (outline(w - 2 * EDGE, h - 2 * EDGE, ROUND), -0.3), (outline(w - 2 * EDGE - 0.6, h - 2 * EDGE - 0.6, ROUND - 0.3), 0)],
           c["brushed"], o, middle, 20)
    if bare:
        round_ = lambda r: [(r * math.cos(math.tau * i / 60), r * math.sin(math.tau * i / 60)) for i in range(60)]
        holes = [(x, z, round_(1.7)) for x, z in plate_screws(w, h)] + [(x, z, outline(HOLE, HOLE, 0.5)) for x, z, _ in p["keys"]] + [(*p["knob"], round_(8))]
        if "window" in p:
            x, z, ww, wh = p["window"]
            holes.append((x, z, outline(ww + 1, wh + 1, 0.6)))
        for x, z, edge in holes:
            layers([(edge, 0.02), (edge, 0.05)], c["pit"], o, facing(x, z, y))
    else:
        for x, z in plate_screws(w, h):
            hex_screw(x, z, c, o, y)
        for x, z, word in p["keys"]:
            keycap(word, c, o, facing(x, z, y))
    x, z = p["knob"]
    scale = p.get("small", 1)
    # All round where the knob turns for ever; three marks where it switches.
    marks = [(math.tau * i / 48, i % 4 == 0) for i in range(48)] if scale == 1 else [(math.radians(90 + 30 * (i - 1)), True) for i in range(3)]
    for a, long in marks:
        near, far = TICKS[0] * scale, (TICKS[1] + (1 if long else 0)) * scale
        d = 0.16 if long else 0.1
        out, side = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
        corner = [(out[0] * q + side[0] * e, out[1] * q + side[1] * e, 0.03) for q, e in ((near, -d), (far, -d), (far, d), (near, d))]
        solid("tick", corner, [(0, 1, 2, 3)], c["legend"] if long else c["faint"], o, facing(x, z, y), 0)
    if not bare:
        tuning_knob(x, z, c, o, y, scale)
    for x, z, high, words, align, spacing in p["words"]:
        lettering(words, high, c["legend"] if high > 3 else c["faint"], o, facing(x, z, y - 0.02), align, spacing, "Bold" if high > 3 else "SemiBold")
    if "window" in p and not bare:
        x, z, bw, bh = p["bezel"]
        _, _, ww, wh = p["window"]
        # A black frame on the plate, sloping in to the glass.
        frame = [(outline(bw, bh, 3), 0), (outline(bw, bh, 3), 2.0), (outline(bw - 1, bh - 1, 2.6), 2.5), (outline(ww + 6, wh + 6, 1.8), 2.5), (outline(ww + 1, wh + 1, 0.6), 0.05)]
        layers(frame, c["bezel"], o, facing(x, z, y), 30)


def dark_room():
    """The photographer's black studio: a dark table that shines a little, a long soft light above, a thin one behind."""
    bpy.data.materials["table"].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = srgb("#0e0f11")
    bpy.data.materials["table"].node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.34
    bpy.context.scene.world.node_tree.nodes["Background"].inputs[1].default_value = 0.22


def strip(at, to, long, high, power, colour="#ffffff"):
    light = bpy.data.lights.new("strip", "AREA")
    light.shape, light.size, light.size_y = "RECTANGLE", long * MM, high * MM
    light.energy, light.color = power, srgb(colour)[:3]
    o = bpy.data.objects.new("strip", light)
    o.location = Vector(at) * MM
    o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(o)


def panel_colours():
    return dict(colours(), shell=material("case", "#1b1c1e", 0.55, layers=0.05, axis="Y"), brushed=brushed(), turned=brushed("turned", "#d4d7db", True), polished=material("polished", "#dfe2e6", 0.16, 1.0, edge=0),
                skirt=material("skirt", "#0c0d0e", 0.42, edge=0), cap=material("cap", "#131416", 0.38, edge=0), dark=material("screw", "#2b2d31", 0.3, 1.0, edge=0),
                pit=material("pit", "#040405", 0.6, edge=0), bezel=material("bezel", "#0a0b0c", 0.24, edge=0),
                legend=material("legend", "#f1efe8", 0.5, edge=0, Emission_Color=srgb("#fff4dc"), Emission_Strength=0.35),
                faint=material("faint", "#b9bdc2", 0.5, edge=0))


def lights(to, size, key, top):
    """Above and in front: it draws the long highlight on the brushed metal. Behind: the edge."""
    x, y, z = to
    # The panel looks up and to the left: this one is what it mirrors, so it is large, soft and not too bright.
    a, b, up, power = key
    strip((x + a * size, y + b * size, z + up * size), to, 0.62 * size, 0.50 * size, power * size * size, "#fff3e4")
    strip((x - 0.1 * size, y - 0.15 * size, z + 0.95 * size), to, 1.1 * size, 0.22 * size, top * size * size, "#fffaf2")
    strip((x + 0.95 * size, y - 0.1 * size, z + 0.30 * size), to, 0.18 * size, 0.7 * size, 0.075 * size * size, "#d5e2ff")
    strip((x + 0.1 * size, y + 0.85 * size, z + 0.42 * size), to, 1.5 * size, 0.10 * size, 0.11 * size * size, "#ffffff")


def camera(name, eye, to, lens, stop, key=(-0.80, -0.62, 0.46, 0.062), top=0.10):
    size = (Vector(eye) - Vector(to)).length
    lights(to, size, key, top)
    cam = bpy.data.cameras.new("eye")
    cam.lens, cam.dof.use_dof, cam.dof.aperture_fstop, cam.dof.focus_distance = lens, True, stop, size * MM
    o = bpy.data.objects.new("eye", cam)
    o.location = Vector(eye) * MM
    o.rotation_euler = (Vector(to) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(o)
    scene = bpy.context.scene
    scene.camera = o
    scene.render.filepath = str(Path(OUT).resolve() / f"{name}.png")
    if {"knob", "screen"} & (marks := seen(o)).keys() and name != "sdr":
        Path(OUT, f"{name}.json").write_text(json.dumps(marks))
    take(name)


def cased(name, c, o):
    """The printed case behind the plate, as a plain wedge: what is seen of it."""
    w, h, d = PANELS[name]["size"]
    low = d * math.tan(LEAN)
    profile = [(outline(w, h, 4), 0.0)]
    for i in range(1, 13):
        back_ = d * i / 12
        up = low * i / 12
        profile.append(([(x, max(z, -h / 2 + up)) for x, z in outline(w, h, 4)], -back_))
    layers(profile, c["shell"], o, facing(w / 2, h / 2, 0), 20)


def knob():
    dark_room()
    c, o = panel_colours(), group()
    w, h, d = PANELS["knob"]["size"]
    cased("knob", c, o)
    faceplate("knob", c, o)
    stand(o, w, d, math.radians(-22))
    cable([(0, 40, 18), (6, 62, 20), (20, 100, 14), (70, 130, 1.8), (150, 120, 1.8), (260, 170, 1.8), (420, 160, 1.8), (640, 260, 1.8)], c["cable"])
    camera("knob", (20, -400, 175), (3, 4, 35), 82, 8, (-1.0, -0.42, 0.40, 0.05))


def dial():
    dark_room()
    c, o = panel_colours(), group()
    w, h, d = PANELS["dial"]["size"]
    cased("dial", c, o)
    faceplate("dial", c, o)
    x, z, ww, wh = PANELS["dial"]["window"]
    picture(ww, wh, lit("face", "dial.png", 1.25), Matrix.Translation((x, -PLATE - 0.1, z)), o)
    stand(o, w, d, math.radians(-20))
    cable([(76, 8, 40), (100, 4, 40), (125, 20, 22), (140, 70, 1.8), (210, 110, 1.8), (330, 120, 1.8), (640, 260, 1.8)], c["cable"])
    camera("dial", (30, -520, 215), (4, 6, 48), 76, 8)


def pill(w, h, cut=0.0, steps=48):
    """The outline of a T-Embed: a straight stretch between two half circles."""
    return outline(w - 2 * cut, h - 2 * cut, h / 2 - cut - 0.001, steps)


def embed_unit(face, c, clear=False):
    """The LILYGO T-Embed, measured on its maker's photos: 96 x 39 x 11 mm. `clear`: the SI4732 one, deeper for the radio, in a clear green case."""
    o = group()
    w, h, d = 96, 39, 27 if clear else 11
    front = facing(0, h / 2)
    if clear:
        green = material("green", "#59f08a", 0.10, edge=0.2, Transmission_Weight=0.72, IOR=1.3, Emission_Color=srgb("#2fd76c"), Emission_Strength=0.10)
        frost = material("frost", "#b9c0c2", 0.32, edge=0.2, Transmission_Weight=0.35, IOR=1.3)
        layers([(pill(w, h, 1.2), -d + 1), (pill(w, h), -d + 2.6), (pill(w, h), -1.6), (pill(w, h, 0.6), -0.5), (pill(w, h, 1.6), 0)], green, o, front, 40)
        layers([(pill(w, h, 3.0), 0.0), (pill(w, h, 3.0), 0.35), (pill(w, h, 3.4), 0.6)], frost, o, front, 40)
        layers([(pill(w, h, 1.8), -d + 1), (pill(w, h, 1.8), -d)], c["black"], o, front, 40)
        for x, z in ((-40.6, 4.8), (-40.6, -4.8), (12.6, 14.3), (12.6, -14.3)):
            turned([(1.5, 0.6), (1.5, 0.75), (0.01, 0.75)], c["metal"] if x < 0 else c["pit"], o, 40, facing(x, h / 2 + z))
        dial_, middle = material("orange", "#f2701a", 0.45, edge=0.15), material("orange middle", "#dd5f10", 0.4, edge=0)
    else:
        black = material("embed case", "#17181a", 0.52, edge=0.2)
        layers([(pill(w, h, 1.6), -d), (pill(w, h), -d + 1.6), (pill(w, h), -2.4), (pill(w, h, 0.5), -1.1), (pill(w, h, 1.8), -0.2), (pill(w, h, 2.8), 0)], black, o, front, 40)
        # The grooves that run along the edge.
        for x0, x1 in ((-31, -21), (24, 31)):
            for z in (-15.8, 15.8):
                box((x1 - x0, 0.1, 0.5), ((x0 + x1) / 2, 0.0, h / 2 + z), c["pit"], o, 0)
        for z in (-14, 14):
            turned([(0.75, 0.02), (0.01, 0.02)], c["pit"], o, 30, facing(14, h / 2 + z))
        lettering("LILYGO", 3.4, material("embossed", "#2b2d30", 0.4, edge=0), o, facing(-37.4, h / 2, -0.02) @ Matrix.Rotation(math.pi / 2, 4, "Z"), spacing=0.12)
        dial_, middle = material("dial", "#1b1c1e", 0.42, edge=0.15), material("dial middle", "#131416", 0.3, edge=0)
    up = 0.6 if clear else 0.0
    layers([(outline(43.8, 24.4, 1.2), up), (outline(43.8, 24.4, 1.2), up + 0.12)], c["black"], o, facing(-9.4, h / 2), 0)
    picture(42.2, 22.4, lit("face", face, 1.15), Matrix.Translation((-9.4, -up - 0.16, h / 2)), o)
    at = facing(29, h / 2, -up)
    turned([(13.6, 0.01), (13.6, 0.05), (0.01, 0.05)], c["pit"], o, place=at)
    if clear:
        turned([(13.4, 0.05), (13.4, 0.5), (12.2, 0.7), (11.6, 0.2)], c["metal"], o, place=at)
    else:
        # Its eight lights, in the amber of the display.
        glow = material("glow", "#ffb347", 0.4, edge=0, Emission_Color=srgb("#ff9a2e"), Emission_Strength=5)
        for k in range(8):
            a = math.radians(22.5 + 45 * k)
            box((2.0, 1.0, 0.3), (0, 0, 0.1), glow, o, 0.1, at @ Matrix.Rotation(a, 4, "Z") @ Matrix.Translation((12.6, 0, 0)) @ Matrix.Rotation(math.pi / 2, 4, "Z"))
    turned([(11.2, 0.1), (11.4, 0.6), (11.4, 4.2), (10.7, 5.1), (9.8, 5.3), (4.4, 5.0), (4.2, 4.6), (3.9, 4.6)], dial_, o, 200, at)
    turned([(3.9, 4.2), (3.9, 4.9), (3.4, 5.1), (2.2, 4.8), (0.01, 4.7)], middle, o, 120, at)
    for k in range(12):
        a = math.tau * k / 12
        turned([(0.62, 5.0), (0.5, 5.42), (0.01, 5.5)], dial_, o, 24, at @ Matrix.Translation((8.3 * math.cos(a), 8.3 * math.sin(a), 0)))
    mark("knob", o, at @ Matrix.Translation((0, 0, 5.2)), 22.8, 22.8)
    if clear:
        # The aerial screws on at the back, behind the dial, and stands up.
        sma = Matrix.Translation((22, d, h / 2 + 2)) @ Matrix.Rotation(-math.pi / 2, 4, "X")
        turned([(3.2, 0), (3.2, 7), (0.01, 7)], material("sma", "#d9a441", 0.25, 1.0, edge=0.1), o, 40, sma)
        rod = Matrix.Translation((22, d + 6, h / 2 + 2))
        turned([(3.6, -3.6), (3.6, 4), (2.6, 5), (2.6, 12), (2.0, 13), (2.0, 34), (1.5, 34.4), (1.5, 58), (1.0, 58.4), (1.0, 82), (2.0, 82.3), (2.0, 85), (0.01, 85.4)], c["polished"], o, 40, rod)
    return o


def embed():
    dark_room()
    c = panel_colours()
    o = embed_unit("embed.png", c)
    o.matrix_world = Matrix.Translation((0, 0, 0.4 * MM)) @ Matrix.Rotation(math.radians(-20), 4, "Z") @ Matrix.Rotation(math.radians(-12), 4, "X")
    cable([(44, 14, 27), (60, 10, 24), (84, 30, 6), (130, 70, 1.8), (260, 110, 1.8), (520, 260, 1.8)], c["cable"], 3.2)
    camera("embed", (24, -290, 118), (3, 4, 19), 86, 9)


def embed4732():
    dark_room()
    c = panel_colours()
    o = embed_unit("embed4732.png", c, True)
    o.matrix_world = Matrix.Rotation(math.radians(-22), 4, "Z") @ Matrix.Rotation(math.radians(-6), 4, "X")
    camera("embed4732", (34, -380, 150), (4, 10, 44), 76, 9)


def oval(at, long, wide, tilt, mats, o, k=1.0):
    ring_ = lambda f: [(f * (long * math.cos(t) * math.cos(tilt) - wide * math.sin(t) * math.sin(tilt)), f * (long * math.cos(t) * math.sin(tilt) + wide * math.sin(t) * math.cos(tilt)))
                       for t in (math.tau * i / 48 for i in range(48))]
    layers([(ring_(0.95 * k), -2.5), (ring_(0.95 * k), 0.6), (ring_(0.88 * k), 1.1), (ring_(0.7 * k), 1.3)], mats, o, at, 50)


def pager_unit(face, c):
    """The LILYGO T-LoRa Pager, in the case of its maker: LilyGoLib, case/t-lora-pager, MIT."""
    o = group()
    grey = material("pager", "#5b5e63", 0.5, edge=0.25)
    amber, print_ = material("amber", "#f0901e", 0.45, edge=0.1), material("print", "#e9e9e6", 0.6, edge=0)
    keys_ = material("keys", "#1c1d20", 0.42, edge=0.15)
    stl("pager/case/lilygo-front.stl", grey, Matrix(((-1, 0, 0, 44.7), (0, 0, -1, 11.4), (0, -1, 0, 32.1), (0, 0, 0, 1))), o)
    stl("pager/case/lilygo-back.stl", grey, Matrix(((1, 0, 0, 44.7), (0, 0, 1, 5.0), (0, -1, 0, 32.1), (0, 0, 0, 1))), o)
    # Behind the holes it is dark.
    box((80, 1, 56), (44.7, 5.4, 33), c["pit"], o, 0)
    box((58, 2, 28), (44.5, 3.2, 46.4), c["black"], o, 0.2)
    picture(53.7, 53.7 * 222 / 480, lit("face", face, 1.15), Matrix.Translation((44.5, 2.1, 46.4)), o)
    at = lambda x, z: facing(x, z, 1.5)
    rows = [("QWERTYUIOP", "1234567890", ((8.3, 24.1), (16.3, 25.3), (24.4, 26.2), (32.6, 26.8), (40.5, 27.1), (48.8, 27.1), (56.8, 26.8), (65, 26.2), (73.1, 25.3), (81.2, 24.1))),
            ("ASDFGHJKL<", "*/+-=:'\"@ ", ((8.3, 15.5), (16.3, 16.9), (24.4, 18.1), (32.6, 18.7), (40.5, 19.1), (48.8, 19.1), (56.8, 18.7), (65, 18.1), (73.1, 16.9), (81.1, 15.5))),
            ("ZXCVBNM^", "_$;?!,. ", ((16.6, 8.5), (24.4, 10), (32.6, 10.6), (40.6, 11.1), (48.8, 11.1), (56.8, 10.6), (65, 10), (72.8, 8.5)))]
    for letters, small, places in rows:
        for letter, over, (x, z) in zip(letters, small, places):
            oval(at(x, z), 3.6, 2.4, math.radians(-45 if x < 44.7 else 45), keys_, o)
            word = {"<": "ENT", "^": "CAP"}.get(letter, letter)
            lettering(word, 1.9 if len(word) == 1 else 1.1, print_, o, facing(x + (0.4 if over != " " else 0), z - 0.3, 0.16), spacing=0, font="SemiBold")
            if over != " ":
                lettering(over, 1.0, amber, o, facing(x - 1.3, z + 1.0, 0.16), spacing=0, font="SemiBold")
    oval(at(44.7, 3.8), 7.9, 1.85, 0, amber, o)
    oval(at(8.7, 8.0), 2.7, 1.8, math.radians(-20), amber, o)
    oval(at(82.7, 35.4), 3.2, 2.0, math.radians(112), keys_, o)
    # The wheel looks out of its slot and turns round an axis along the face.
    wheel = Matrix.Translation((84.3, 7.2, 49.8)) @ Matrix.Rotation(math.pi / 2, 4, "Y")
    ribs = [((7.6 + 0.35 * math.cos(36 * a)) * math.cos(a), (7.6 + 0.35 * math.cos(36 * a)) * math.sin(a)) for a in (math.tau * i / 432 for i in range(432))]
    layers([(ribs, -1.05), (ribs, 1.05)], material("wheel", "#0f1012", 0.4, edge=0), o, wheel, 40)
    mark("knob", o, facing(84.3, 49.8, -0.4), 6, 15)
    # The two aerials, unfolded: the same part on both hinges.
    for x in (7.2, 83.2):
        stl("pager/case/lilygo-aerial.stl", material("aerial", "#1d1e21", 0.5, edge=0.2),
            Matrix.Translation((x, 5.0, 59.0)) @ Matrix(((-1, 0, 0, 38.5), (0, 0, 1, 0), (0, 1, 0, 26.9), (0, 0, 0, 1))), o)
    return o


def pager():
    dark_room()
    c = panel_colours()
    o = pager_unit("pager.png", c)
    o.matrix_world = Matrix.Rotation(math.radians(-17), 4, "Z") @ Matrix.Rotation(math.radians(-10), 4, "X") @ Matrix.Translation((-44.7 * MM, 0, 0.3 * MM))
    camera("pager", (26, -400, 150), (2, 8, 47), 78, 10)


def advance_unit(face, c):
    """The Elecrow CrowPanel Advance 2.8, from the sizes on its maker's page: 85.4 x 58.5 x 15.5 mm."""
    o = group()
    w, h = 85.4, 58.5
    black, glass = material("frame", "#141518", 0.5, edge=0.2), material("glass", "#060607", 0.08, edge=0.1)
    layers([(outline(w - 1, h - 1, 3.5), -11), (outline(w, h, 4), -10.4), (outline(w, h, 4), -0.8), (outline(w - 1.2, h - 1.2, 3.4), 0)], black, o, facing(w / 2, h / 2), 30)
    layers([(outline(w - 3, h - 3, 2.6), 0), (outline(w - 3, h - 3, 2.6), 0.7), (outline(w - 3.6, h - 3.6, 2.3), 1.0)], glass, o, facing(w / 2, h / 2), 30)
    picture(57.6, 43.2, lit("face", face, 1.15), Matrix.Translation((w / 2, -1.08, h / 2)), o)
    for z in (17, 30):
        box((0.6, 3.4, 9.2), (w + 0.05, 6, z), c["metal"], o, 1.2)
        box((0.7, 2.0, 7.6), (w + 0.1, 6, z), c["pit"], o, 0.9)
    return o


def advance():
    dark_room()
    c = panel_colours()
    o = advance_unit("advance.png", c)
    # On its long side, leaning on a little printed foot.
    o.matrix_world = Matrix.Rotation(math.radians(-20), 4, "Z") @ Matrix.Rotation(math.radians(-16), 4, "X") @ Matrix.Translation((-42.7 * MM, 0, 1 * MM))
    box((40, 26, 5), (3, 20, 2.5), c["shell"], None, 1.2, Matrix.Rotation(math.radians(-20), 4, "Z"))
    bpy.context.view_layer.update()
    plug = lambda out: tuple(o.matrix_world @ (Vector((85.4 + out, 6, 17)) * MM) / MM)
    cable([plug(0), plug(8), plug(20), (92, 0, 5), (130, 40, 1.8), (240, 110, 1.8), (520, 260, 1.8)], c["cable"], 3.2)
    camera("advance", (24, -300, 128), (3, 4, 26), 84, 9)


def knurl_profile(r, low, high):
    return [(r - 0.6, low), (r, low + 0.6)] + [(r - 0.25 * (i % 2), low + 0.6 + (high - low - 1.2) * i / 14) for i in range(15)] + [(r, high - 0.6), (r - 0.6, high), (r - 2.6, high + 0.5)]


def ring(mat, parent, r=24, low=16, high=33.6):
    """The metal ring: a crossed knurl cut into a cylinder."""
    around, up = 1440, 120
    points, faces = [], []
    for j in range(up + 1):
        z = low + (high - low) * j / up
        ends = min(1, 8 * min(j, up - j) / up)
        for i in range(around):
            a = math.tau * i / around
            one, two = 90 * a + z * 2.9, 90 * a - z * 2.9
            cut = max(abs(math.sin(one / 2)) ** 0.35 * abs(math.sin(two / 2)) ** 0.35, 0)
            out = r - 0.55 * (1 - cut) * ends - 0.35 * (1 - ends)
            points.append((out * math.cos(a), out * math.sin(a), z))
    for j in range(up):
        for i in range(around):
            faces.append((j * around + i, j * around + (i + 1) % around, (j + 1) * around + (i + 1) % around, (j + 1) * around + i))
    solid("ring", points, faces, mat, parent, smooth=80)


def rotary_unit(face, c):
    """The CrowPanel Rotary, measured on Elecrow's photos: their board, our display."""
    o = group()
    clear = material("clear", "#f4f8fa", 0.04, edge=0.3, Transmission_Weight=1.0, IOR=1.49)
    bright = material("bright", "#dfe1e4", 0.16, 1.0, edge=0.1)
    board = material("board", "#15171a", 0.45, edge=0.1)
    gold = material("gold", "#d9a441", 0.25, 1.0, edge=0.1)
    # The clear foot is hollow.
    turned([(22.2, 0), (22.7, 0.5), (22.7, 15.2), (20.4, 15.2), (20.4, 2.2), (0.01, 2.2)], clear, o)
    turned([(19.6, 9.2), (19.6, 10.8)], board, o)
    for a in (40, 160, 280):
        turned([(1.7, 2.3), (1.7, 9.2)], gold, o, 6, Matrix.Rotation(math.radians(a), 4, "Z") @ Matrix.Translation((16.6, 0, 0)))
    socket, chip = material("socket", "#efe6cf", 0.5, edge=0.1), material("chip", "#0d0e10", 0.4, edge=0.1)
    for a, size in ((-90, (5, 8, 4.5)), (-50, (5, 8, 4.5)), (0, (7, 7, 1)), (80, (5, 8, 4.5)), (125, (4, 6, 3)), (200, (5, 8, 4.5)), (240, (3, 3, 2))):
        box(size, (15, 0, 9.2 - size[2] / 2), socket if size[2] > 4 else chip, o, 0.2, Matrix.Rotation(math.radians(a), 4, "Z"))
    turned([(21.6, 15.0), (21.6, 16.2)], c["black"], o)
    ring(material("knurled", "#c4c8cc", 0.27, 1.0, edge=0), o)
    turned([(23.65, 33.4), (23.9, 33.9), (23.3, 35.0), (21.2, 35.3), (20.9, 35.0), (20.9, 34.0)], bright, o)
    turned([(20.9, 33.6), (20.9, 34.8), (20.6, 35.0), (0.01, 35.0)], c["black"], o)
    lying = Matrix.Translation((0, 0, 35.05)) @ Matrix.Rotation(-math.pi / 2, 4, "X")
    picture(35.4, 35.4, lit(face, face, 1.05), lying, o, disc=True)
    mark("knob", o, Matrix.Translation((0, 0, 34)), 48, 48)
    return o


def rotary():
    dark_room()
    c = panel_colours()
    o = rotary_unit("rotary.png", c)
    o.matrix_world = Matrix.Rotation(math.radians(8), 4, "Z")
    cable([(0, 18, 8), (4, 36, 8), (20, 70, 4), (80, 120, 1.6), (180, 130, 1.6), (420, 260, 1.6)], c["cable"], 3)
    camera("rotary", (-60, -205, 150), (0, 2, 18), 80, 11)


def rotary_menu():
    dark_room()
    c = panel_colours()
    o = rotary_unit("rotary-menu.png", c)
    o.matrix_world = Matrix.Rotation(math.radians(-6), 4, "Z")
    cable([(0, 18, 8), (-4, 36, 8), (-20, 70, 4), (-80, 120, 1.6), (-180, 130, 1.6), (-420, 260, 1.6)], c["cable"], 3)
    camera("rotary-menu", (45, -120, 235), (0, 1, 20), 88, 11)


def sdr():
    dark_room()
    c, o = panel_colours(), group()
    w, h, d = PANELS["sdr"]["size"]
    rim = outline(w, h, 4)
    layers([(rim, 0), (rim, -d + 0.6), (outline(w - 1.2, h - 1.2, 3.4), -d)], c["shell"], o, facing(w / 2, h / 2), 20)
    # The seam of the lid.
    for x in (-0.02, w + 0.02):
        box((0.1, d - 1, 0.35), (x, d / 2, h - 2.4), c["pit"], o, 0)
    faceplate("sdr", c, o)
    x, z = PANELS["sdr"]["aerial"]
    at = facing(x, z, -PLATE)
    nut = [(7.6 * math.cos(t), 7.6 * math.sin(t)) for t in (math.tau * i / 6 for i in range(6))]
    layers([(nut, 0), (nut, 2.0)], c["polished"], o, at, 0)
    turned([(4.8, 2), (4.8, 10.5), (4.3, 11), (3.7, 11), (3.7, 3), (0.01, 3)], c["polished"], o, 96, at)
    for side in (0, 180):
        turned([(1.0, 4.6), (1.0, 6.3), (0.01, 6.3)], c["polished"], o, 24, at @ Matrix.Rotation(math.radians(side), 4, "Z") @ Matrix.Translation((0, 0, 7.4)) @ Matrix.Rotation(math.pi / 2, 4, "Y"))
    turned([(2.6, 3), (2.6, 9), (1.2, 9)], material("ptfe", "#e9e7e0", 0.5, edge=0), o, 48, at)
    turned([(0.7, 3), (0.7, 9.4), (0.01, 9.8)], material("pin", "#d9a441", 0.25, 1.0, edge=0), o, 24, at)
    o.matrix_world = Matrix.Rotation(math.radians(-24), 4, "Z") @ Matrix.Translation((-w / 2 * MM, -20 * MM, 0.8 * MM))
    camera("sdr", (60, -390, 105), (22, 26, 18), 78, 9, (-0.88, -0.62, 0.10, 0.075), 0.035)


FLAT = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))   # lying on its back, front up


def lay(x, y, z=0.0, turn=0.0):
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(turn), 4, "Z")


SCENES = dict(knob=knob, dial=dial, embed=embed, embed4732=embed4732, pager=pager, advance=advance, rotary=rotary, sdr=sdr, **{"rotary-menu": rotary_menu})
if __name__ == "__main__":
    for name in WANTED or SCENES:
        start()
        SCENES[name]()
