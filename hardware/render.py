"""Pictures of the builds as they come out: the printed parts are the STL files of this folder, the displays show what the firmware draws.

    Blender -b -P hardware/render.py -- <folder of the faces> <out folder> [build ...] [--draft] [--blend]

The folder of the faces has dial.png, embed.png, rotary.png and rotary-menu.png. Millimetres everywhere, ten to a Blender unit.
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


def lamp(at, to, size, power, colour="#ffffff"):
    light = bpy.data.lights.new("lamp", "AREA")
    light.shape, light.size, light.energy, light.color = "DISK", size * MM, power, srgb(colour)[:3]
    o = bpy.data.objects.new("lamp", light)
    o.location = Vector(at) * MM
    o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(o)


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
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(OUT).resolve() / f"etere-{name}.blend"), compress=True, copy=True)


def shoot(name, eye, to, lens=70, stop=5.6):
    size = (Vector(eye) - Vector(to)).length
    lamp((to[0] - 0.9 * size, to[1] - 0.35 * size, 1.0 * size), to, 0.7 * size, 0.020 * size * size, "#fff9f0")
    lamp((to[0] + 0.9 * size, to[1] + 0.5 * size, 0.7 * size), to, 0.4 * size, 0.009 * size * size, "#dfeaff")
    camera = bpy.data.cameras.new("eye")
    camera.lens = lens
    camera.dof.use_dof, camera.dof.aperture_fstop = True, stop
    camera.dof.focus_distance = size * MM
    o = bpy.data.objects.new("eye", camera)
    o.location = Vector(eye) * MM
    o.rotation_euler = (Vector(to) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(o)
    scene = bpy.context.scene
    scene.camera = o
    scene.render.filepath = str(Path(OUT).resolve() / f"{name}.png")
    take(name)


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
    if "knob" in (marks := seen(o)) and name != "sdr":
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


def embed():
    dark_room()
    c, o = panel_colours(), group()
    up = Matrix.Translation((0, 0, 0))
    box((104, 24, 44), (0, 12, 22), c["shell"], o, 6, segments=10)
    box((56, 1, 31), (-17, 0.1, 22), c["black"], o, 0.45)
    picture(42.7, 22.7, lit("face", "embed.png"), up @ Matrix.Translation((-17, -0.5, 22)), o)
    place = Matrix.Translation((32, 0, 22)) @ Matrix.Rotation(math.pi / 2, 4, "X")
    glow = material("glow", "#ff9a2e", 0.4, edge=0, Emission_Color=srgb("#ff8a1e"), Emission_Strength=1.3)
    turned([(17.4, -0.5), (17.4, 0.5), (16.6, 0.8), (15.8, 0.5)], glow, o, place=place)
    turned(knurl_profile(15, 0.8, 12.5), c["polished"], o, 240, place)
    face = turned([(12.4, 12.9), (12.4, 13.2), (12.1, 13.35), (0.01, 13.35)], c["turned"], o, 240)
    own = place.copy()
    own.translation *= MM
    face.matrix_local = own
    mark("knob", o, place @ Matrix.Translation((0, 0, 13.35)), 24.8, 24.8)
    o.matrix_world = Matrix.Rotation(math.radians(-20), 4, "Z") @ Matrix.Rotation(math.radians(-9), 4, "X")
    cable([(-42, 28, 20), (-64, 36, 20), (-104, 54, 6), (-160, 90, 1.8), (-300, 120, 1.8), (-520, 260, 1.8)], c["cable"], 3.4)
    camera("embed", (30, -300, 130), (0, 4, 21), 82, 9)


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


def circuit(name, o, place):
    """The board of pcb.py, as KiCad exports it, its middle at the origin and its front up."""
    bpy.ops.object.select_all(action="DESELECT")
    bpy.ops.import_scene.gltf(filepath=str(HERE / name / "pcb/board.glb"))
    got = [x for x in bpy.context.selected_objects if x.type == "MESH"]
    size = dict(knob=(50, 40), dial=(37, 58))[name]
    edge = max(got, key=lambda x: len({round(v.co.x, 5) for v in x.data.vertices}) and x.dimensions.x * x.dimensions.y)
    points = [edge.matrix_world @ Vector(c) for c in edge.bound_box]
    middle = Matrix.Translation((-sum(p.x for p in points) / 8, -sum(p.y for p in points) / 8, 0))
    for x in got:
        world = x.matrix_world.copy()
        x.parent = None
        x.data = x.data.copy()
        x.data.transform(Matrix.Scale(MM, 4) @ place @ Matrix.Scale(1000, 4) @ middle @ world)
        x.matrix_world = Matrix()
        x.parent = o


def esp32(o, place, size, c, socket, rows):
    """A bought ESP32 board: component side up, its USB at -y."""
    w, h = size
    board = material("esp32", "#14161a", 0.4, edge=0.1)
    box((w, h, 1.6), (0, 0, 0), board, o, 0.6, place)
    big = w > 20
    box((18, 19, 3) if big else (6, 6, 0.9), (0, h / 2 - (16 if big else 9), 2.3 if big else 1.2), c["metal"] if big else c["black"], o, 0.3, place)
    for x in socket:
        box((8.9, 7.3, 3.2), (x, -h / 2 + 2.6, 2.4), c["metal"], o, 1.2, place)
    gold = material("pins", "#d9a441", 0.3, 1.0, edge=0)
    n, x0 = rows
    for side in (-1, 1):
        for k in range(n):
            y = h / 2 - 1.5 - 2.54 * k - (0 if big else 0.9)
            if big:
                box((2.5, 2.5, 2.5), (side * x0, y, -2.05), c["black"], o, 0.1, place)
                box((0.64, 0.64, 11), (side * x0, y, -4), gold, o, 0, place)
            else:
                turned([(0.95, -0.85), (0.95, 0.85)], gold, o, 16, place @ Matrix.Translation((side * x0, y, 0)))


FLAT = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))   # lying on its back, front up


def lay(x, y, z=0.0, turn=0.0):
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(turn), 4, "Z")


def encoder(place, c, o):
    box((12, 13.4, 6.7), (0, 0, 3.35), c["metal"], o, 0.3, place)
    box((12.2, 9, 5), (0, 0, 2.6), c["black"], o, 0.2, place)
    turned([(3.5, 6.7), (3.5, 13.5), (3, 13.5), (3, 26), (2.6, 26.4)], c["metal"], o, 48, place)


def switch(x, y, word, c, o):
    """An MX switch out of the plate, with its cap beside it."""
    at = lay(x, y, 0, 6)
    box((13.9, 13.9, 5), (0, 0, 5.8), c["skirt"], o, 0.4, at)
    box((15.6, 15.6, 1), (0, 0, 8.8), c["skirt"], o, 0.3, at)
    layers([(outline(14, 14, 0.6), 9.3), (outline(11, 11, 0.6), 14.9)], c["skirt"], o, at)
    stem = material("stem", "#b3221a", 0.4, edge=0)
    box((7.2, 5.6, 1), (0, 0, 15.2), stem, o, 0.2, at)
    for size in ((4, 1.2, 3.6), (1.2, 4, 3.6)):
        box(size, (0, 0, 17), stem, o, 0.1, at)
    turned([(2, 0.4), (2, 4)], c["skirt"], o, 32, at)
    keycap(word, c, o, lay(x, y - 25, 0, -4), 0)


def screws(x, y, c, o, n=4):
    for k in range(n):
        at = lay(x + 9 * k, y, 2.8, 8 * k) @ Matrix.Rotation(math.pi / 2, 4, "X")
        turned([(1.45, 0), (1.45, 10), (2.8, 10), (2.8, 11.4), (2.2, 12), (0.01, 12)], c["metal"], o, 40, at)


def cord(x, y, c, r=26):
    """A USB cable, coiled, with its plug."""
    turns = [(x + (r - k * 0.09) * math.cos(k * math.pi / 4), y + (r - k * 0.09) * math.sin(k * math.pi / 4), 1.8 + k * 0.16) for k in range(26)]
    cable([(x + 2, y - r - 8, 3), (x - 12, y - r + 4, 2.5), (x + r * 0.7, y - r * 0.7, 2)] + turns, c["cable"])
    box((12, 22, 7), (x + 3, y - r - 18, 4), c["cable"], None, 2)
    box((8.4, 8, 2.6), (x + 3, y - r - 32, 4), c["metal"], None, 1.2)


def plate(name, x, y, c):
    o = group()
    faceplate(name, c, o, bare=True)
    at = lay(x, y) @ FLAT
    at.translation *= MM
    o.matrix_world = at


def knob_parts():
    c, o = panel_colours(), group()
    stl("knob/case/shell.stl", c["shell"], lay(-222, 12, 50) @ FLAT @ of_shell(128), o)
    stl("knob/case/back.stl", c["shell"], lay(-222, -92), o)
    plate("knob", -72, 16, c)
    stl("knob/case/knob.stl", c["skirt"], lay(92, 58), o)
    stl("knob/case/cap.stl", c["turned"], lay(150, 58), o)
    switch(92, 4, "SCAN", c, o)
    switch(126, 4, "POWER", c, o)
    circuit("knob", o, lay(-40, -52, 6))
    encoder(lay(-45, -52, 7.7), c, o)
    esp32(o, lay(16, -52, 2, 180), (18, 22.5), c, (0,), (8, 7.62))
    screws(48, -58, c, o)
    cord(190, -20, c, 24)
    shoot("knob-parts", (-28, -398, 930), (-28, 4, 0), 66, 11)


def dial_parts():
    c, o = panel_colours(), group()
    stl("dial/case/shell.stl", c["shell"], lay(-300, 14, 58) @ FLAT @ of_shell(190), o)
    stl("dial/case/back.stl", c["shell"], lay(-300, -124), o)
    plate("dial", -84, 22, c)
    stl("dial/case/knob.stl", c["skirt"], lay(140, 96), o)
    stl("dial/case/cap.stl", c["turned"], lay(198, 96), o)
    stl("dial/case/bezel.stl", c["bezel"], lay(-48, -28), o)
    red = material("tft", "#a31d1d", 0.4, edge=0.1)
    box((86, 50, 1.6), (44, -28, 2), red, o, 0.3)
    box((69.2, 50, 3), (49, -28, 4.3), c["metal"], o, 0.3)
    picture(57.6, 43.2, lit("face", "dial.png"), Matrix.Translation((48.9, -28, 5.9)) @ FLAT, o)
    circuit("dial", o, lay(-60, -98, 6))
    esp32(o, lay(-10, -98, 8), (25.4, 62.74), c, (-6.5, 6.5), (22, 11.43))
    encoder(lay(30, -92), c, o)
    screws(56, -98, c, o)
    for i, (_, _, word) in enumerate(PANELS["dial"]["keys"]):
        switch(130 + 30 * i, 40, word, c, o)
    cord(190, -58, c, 30)
    shoot("dial-parts", (-26, -428, 1000), (-26, 4, 0), 66, 11)


def both_sides(name, x, far):
    c, o = colours(), group()
    circuit(name, o, lay(-x, 0, 6, 4))
    circuit(name, o, lay(x, 2, 14, -5) @ Matrix.Rotation(math.pi, 4, "Y"))
    shoot(f"{name}-pcb", (0, -0.42 * far, 0.9 * far), (0, 0, 2), 78, 11)


def knob_pcb():
    both_sides("knob", 30, 320)


def dial_pcb():
    both_sides("dial", 26, 262)


SCENES = dict(knob=knob, dial=dial, embed=embed, rotary=rotary, sdr=sdr,
              **{"rotary-menu": rotary_menu, "knob-parts": knob_parts, "dial-parts": dial_parts, "knob-pcb": knob_pcb, "dial-pcb": dial_pcb})
if __name__ == "__main__":
    for name in WANTED or SCENES:
        start()
        SCENES[name]()
