"""Pictures of the builds as they come out: the printed parts are the STL files of this folder, the displays show what the firmware draws.

    Blender -b -P hardware/render.py -- <folder of the faces> <out folder> [build ...] [--draft]

The folder of the faces has dial.png, embed.png, rotary.png and rotary-menu.png. Millimetres everywhere, ten to a Blender unit.
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
args = sys.argv[sys.argv.index("--") + 1:]
DRAFT = "--draft" in args
FACES, OUT, *WANTED = [a for a in args if a != "--draft"]
MM = 0.1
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


def picture(w, h, mat, place, parent=None, disc=False):
    """A flat image, seen from -y, or a round one."""
    mesh = bpy.data.meshes.new("face")
    ring = [(math.cos(math.tau * i / 96) / 2, math.sin(math.tau * i / 96) / 2) for i in range(96)] if disc else [(-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5)]
    mesh.from_pydata([(x * w, 0, z * h) for x, z in ring], [], [tuple(range(len(ring)))])
    uv = mesh.uv_layers.new()
    for i, (x, z) in enumerate(ring):
        uv.data[i].uv = (x + .5, z + .5)
    mesh.transform(Matrix.Scale(MM, 4) @ place)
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
    bpy.ops.render.render(write_still=True)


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


def key(x, z, cap, c, parent):
    """A 12 mm panel button, its head on the front."""
    front = Matrix.Translation((x, 0, z)) @ Matrix.Rotation(math.pi / 2, 4, "X")
    turned([(8.75, 0), (8.75, 1.6), (8.2, 2.3), (6.4, 2.3), (6.4, 1.2)], c["black"], parent, place=front)
    turned([(6.1, 0.5), (6.1, 5.2), (5.6, 5.8), (0.01, 6.1)], cap, parent, place=front)


# From the file of a part to its place in the box, front at y = 0.
def of_shell(w):
    return Matrix(((-1, 0, 0, w), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))


def of_back(d):
    return Matrix(((1, 0, 0, 0), (0, 0, -1, d + 2.8), (0, 1, 0, 0), (0, 0, 0, 1)))


def of_knob(x, z):
    return Matrix(((-1, 0, 0, x), (0, 0, 1, -19), (0, 1, 0, z), (0, 0, 0, 1)))


def stand(o, w, d, turn):
    """On its base: the front leans back twenty degrees."""
    o.matrix_world = Matrix.Rotation(turn, 4, "Z") @ Matrix.Translation((0, 0, 0.8 * MM)) @ Matrix.Rotation(-LEAN, 4, "X") @ Matrix.Translation((-w / 2 * MM, 0, 0))


def feet(w, d, c, o):
    for x in (14, w - 14):
        for y in (12, d - 8):
            turned([(4.5, -1.4), (4.5, 0.2)], c["rubber"], o, place=Matrix.Translation((x, y, y * math.tan(LEAN))) @ Matrix.Rotation(LEAN, 4, "X"))


def printed(name, w, d, encoder, keys, c, o):
    stl(f"{name}/case/shell.stl", c["shell"], of_shell(w), o)
    stl(f"{name}/case/back.stl", c["shell"], of_back(d), o)
    stl(f"{name}/case/knob.stl", c["knob"], of_knob(*encoder), o)
    turned([(3, 0), (3, 13), (8, 13), (8, 15), (3, 15)], c["metal"], o, place=Matrix.Translation((encoder[0], 3, encoder[1])) @ Matrix.Rotation(math.pi / 2, 4, "X"))
    for (x, z), cap in keys:
        key(x, z, cap, c, o)
    feet(w, d, c, o)


def knob():
    c, o = colours(), group()
    printed("knob", 112, 50, (43, 37), [((89, 27), c["black"]), ((89, 49), c["red"])], c, o)
    stand(o, 112, 50, math.radians(-24))
    cable([(0, 40, 18), (6, 62, 20), (20, 100, 14), (70, 130, 1.8), (150, 120, 1.8), (260, 170, 1.8), (420, 160, 1.8), (640, 260, 1.8)], c["cable"])
    shoot("knob", (30, -390, 185), (4, 4, 31), 78)


def dial():
    c, o = colours(), group()
    printed("dial", 180, 58, (143, 57), [((26, 25), c["red"]), ((52, 25), c["black"]), ((78, 25), c["black"]), ((104, 25), c["black"])], c, o)
    x, z = 14 + 86 - 9.3 - 28.8, 39 + 3.4 + 21.6
    box((84, 1.2, 49), (57, 6.2, 64), c["black"], o, 0.2)
    picture(57.6, 43.2, lit("face", "dial.png"), Matrix.Translation((x, 4.4, z)), o)
    stand(o, 180, 58, math.radians(-22))
    cable([(76, 8, 40), (100, 4, 40), (125, 20, 22), (140, 70, 1.8), (210, 110, 1.8), (330, 120, 1.8), (640, 260, 1.8)], c["cable"])
    shoot("dial", (40, -500, 235), (6, 6, 43), 72)


def embed():
    c, o = colours(), group()
    up = Matrix.Translation((0, 0, 0))
    box((104, 24, 44), (0, 12, 22), c["shell"], o, 6, segments=10)
    box((56, 1, 31), (-17, 0.1, 22), c["black"], o, 0.45)
    picture(42.7, 22.7, lit("face", "embed.png"), up @ Matrix.Translation((-17, -0.5, 22)), o)
    place = Matrix.Translation((32, 0, 22)) @ Matrix.Rotation(math.pi / 2, 4, "X")
    glow = material("glow", "#ff9a2e", 0.4, edge=0, Emission_Color=srgb("#ff8a1e"), Emission_Strength=1.3)
    turned([(17.4, -0.5), (17.4, 0.5), (16.6, 0.8), (15.8, 0.5)], glow, o, place=place)
    turned(knurl_profile(15, 0.8, 12.5), c["metal"], o, 240, place)
    turned([(12.0, 12.9), (12.0, 13.2), (11.8, 13.35)], material("spun", "#b9bdc2", 0.38, 1.0, edge=0), o, place=place)
    o.matrix_world = Matrix.Rotation(math.radians(-20), 4, "Z") @ Matrix.Rotation(math.radians(-9), 4, "X")
    cable([(-42, 28, 20), (-64, 36, 20), (-104, 54, 6), (-160, 90, 1.8), (-300, 120, 1.8), (-520, 260, 1.8)], c["cable"], 3.4)
    shoot("embed", (30, -300, 130), (0, 4, 21), 82)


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
    return o


def rotary():
    c = colours()
    o = rotary_unit("rotary.png", c)
    o.matrix_world = Matrix.Rotation(math.radians(8), 4, "Z")
    cable([(0, 18, 8), (4, 36, 8), (20, 70, 4), (80, 120, 1.6), (180, 130, 1.6), (420, 260, 1.6)], c["cable"], 3)
    shoot("rotary", (-60, -205, 150), (0, 2, 18), 80, 8)


def rotary_menu():
    c = colours()
    o = rotary_unit("rotary-menu.png", c)
    o.matrix_world = Matrix.Rotation(math.radians(-6), 4, "Z")
    cable([(0, 18, 8), (-4, 36, 8), (-20, 70, 4), (-80, 120, 1.6), (-180, 130, 1.6), (-420, 260, 1.6)], c["cable"], 3)
    shoot("rotary-menu", (45, -120, 235), (0, 1, 20), 88, 8)


def sdr():
    c, o = colours(), group()
    # Tray and lid lie as the files have them; the lid is printed upside down.
    long, wide, tall = 185.8, 105.8, 32.4
    stl("sdr/case/tray.stl", c["shell"], Matrix(), o)
    stl("sdr/case/lid.stl", c["shell"], Matrix.Translation((0, wide, tall + 2.4)) @ Matrix.Rotation(math.pi, 4, "X"), o)
    out = lambda y, z: Matrix.Translation((0, y, z)) @ Matrix.Rotation(-math.pi / 2, 4, "Y")
    middle = (2.8 + tall) / 2
    turned([(7.5, 0), (7.5, 1.6), (4.8, 1.6), (4.8, 10.5), (4.2, 11), (3.6, 11), (3.6, 3), (0.01, 3)], c["metal"], o, place=out(wide * 0.25, middle))
    turned([(1.2, 3), (1.2, 9), (0.01, 9.4)], material("pin", "#d9a441", 0.25, 1.0, edge=0), o, place=out(wide * 0.25, middle))
    turned(knurl_profile(11, 1, 15), c["knob"], o, 200, out(wide * 0.68, middle))
    turned([(8.6, 15.4), (0.01, 15.4)], c["knob"], o, place=out(wide * 0.68, middle))
    box((0.6, 1.4, 6), (-15.6, wide * 0.68, middle + 5), c["metal"], o, 0.2)
    o.matrix_world = Matrix.Rotation(math.radians(58), 4, "Z") @ Matrix.Translation((-long / 2 * MM, -wide / 2 * MM, 0))
    shoot("sdr", (-70, -480, 260), (0, -8, 10), 70)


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


def button(x, y, cap, c, o):
    """Out of its hole: the head up, the nut on its thread, two lugs below."""
    at = lay(x, y, 26)
    turned([(5.9, -20), (5.9, 0), (8.75, 0), (8.75, 1.6), (8.2, 2.3), (6.4, 2.3), (6.4, 1.2)], c["black"], o, place=at)
    turned([(8, -7), (8, -4)], c["metal"], o, 6, at)
    turned([(6.1, 0.5), (6.1, 5.2), (5.6, 5.8), (0.01, 6.1)], cap, o, place=at)
    for side in (-2.5, 2.5):
        box((2.4, 0.5, 6), (side, 0, -23), c["metal"], o, 0, at)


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


def knob_parts():
    c, o = colours(), group()
    stl("knob/case/shell.stl", c["shell"], lay(-150, 6, 50) @ FLAT @ of_shell(112), o)
    stl("knob/case/back.stl", c["shell"], lay(-150, -88), o)
    stl("knob/case/knob.stl", c["knob"], lay(5, 42, 17) @ Matrix.Rotation(math.pi, 4, "X"), o)
    circuit("knob", o, lay(8, -40, 6))
    encoder(lay(3, -40, 7.7), c, o)
    esp32(o, lay(62, -40, 2, 180), (18, 22.5), c, (0,), (8, 7.62))
    button(56, 42, c["black"], c, o)
    button(84, 42, c["red"], c, o)
    screws(52, 0, c, o)
    cord(128, 10, c)
    shoot("knob-parts", (4, -270, 610), (4, -16, 0), 62, 11)


def dial_parts():
    c, o = colours(), group()
    stl("dial/case/shell.stl", c["shell"], lay(-235, 0, 58) @ FLAT @ of_shell(180), o)
    stl("dial/case/back.stl", c["shell"], lay(-235, -128), o)
    stl("dial/case/knob.stl", c["knob"], lay(-10, 66, 17) @ Matrix.Rotation(math.pi, 4, "X"), o)
    red = material("tft", "#a31d1d", 0.4, edge=0.1)
    box((86, 50, 1.6), (12, -2, 2), red, o, 0.3)
    box((69.2, 50, 3), (17, -2, 4.3), c["metal"], o, 0.3)
    picture(57.6, 43.2, lit("face", "dial.png"), Matrix.Translation((16.9, -2, 5.9)) @ FLAT, o)
    circuit("dial", o, lay(-8, -78, 6))
    esp32(o, lay(38, -78, 8), (25.4, 62.74), c, (-6.5, 6.5), (22, 11.43))
    encoder(lay(74, -62), c, o)
    for i in range(4):
        button(45 + 27 * i, 66, c["black"] if i else c["red"], c, o)
    screws(68, -96, c, o)
    cord(140, 0, c, 30)
    shoot("dial-parts", (-31, -385, 850), (-31, -28, 0), 62, 11)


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
for name in WANTED or SCENES:
    start()
    SCENES[name]()
