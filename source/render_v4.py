"""usage: python3 render_v4.py VIEW OUT.png [samples] [pct]   (roof surface at z = 0)"""
import bpy, sys, os, json, math
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out_v4")
view, outpath = sys.argv[1], sys.argv[2]
samples = int(sys.argv[3]) if len(sys.argv) > 3 else 64
pct = int(sys.argv[4]) if len(sys.argv) > 4 else 100
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, "SilentDome_FullSize_v4.blend"))
scene = bpy.context.scene
scene.cycles.samples = samples
scene.render.resolution_percentage = pct
cam = scene.camera

def aim(loc, target, lens=None, ortho=None):
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    if lens: cam.data.lens = lens
    if ortho:
        cam.data.type = "ORTHO"; cam.data.ortho_scale = ortho

emp = {o["module"]: o for o in bpy.data.objects if o.type == "EMPTY" and "module" in o}
def objs(prefix):
    return [o for o in bpy.data.objects if o.get("part", "").startswith(prefix)]

def azimuth(o):
    m = o.matrix_world
    x, y = m[0][3], m[1][3]
    # use the placement rotation (object origin is the world origin for revolved parts)
    return math.degrees(math.atan2(m[1][0], m[0][0])) % 360

def hide(prefixes, az_lo=None, az_hi=None):
    for o in bpy.data.objects:
        p = o.get("part", "")
        if any(p.startswith(q) for q in prefixes):
            if az_lo is None:
                o.hide_render = True
            else:
                a = azimuth(o)
                if az_lo <= a <= az_hi:
                    o.hide_render = True

def only(prefixes):
    for o in bpy.data.objects:
        p = o.get("part", "")
        if p and not any(p.startswith(q) for q in prefixes):
            o.hide_render = True

if view == "hero":
    aim((-600, -3350, 720), (0, 0, 620), 55)
elif view == "three_quarter":
    aim((1850, -1980, 1180), (0, 0, 560), 55)
elif view == "exploded":
    for m, dz in {"stand": 0, "bay": 180, "hull": 400, "deck": 620, "core": 900, "dome": 1850}.items():
        emp[m].location.z = dz
    scene.render.resolution_x, scene.render.resolution_y = 1080, 1700
    aim((3550, -5050, 2100), (0, 0, 1480), 57)
elif view == "core_close":
    hide(["X5_capsule"])
    scene.render.resolution_x, scene.render.resolution_y = 1400, 1000
    aim((1100, -1750, 1393), (0, 0, 903), 50)
elif view == "base":
    only(["X8_", "X9_", "X10_", "X11_", "B1_tube_lower"])
    scene.render.resolution_x, scene.render.resolution_y = 1400, 1000
    aim((-560, -700, 300), (15, 40, 95), 50)
elif view == "under":
    hide(["X5_capsule"])
    scene.render.resolution_x, scene.render.resolution_y = 1400, 1000
    aim((-900, -2300, 120), (0, 0, 160), 50)
elif view == "bay":
    hide(["X5_capsule"])
    hide(["H1_hull_panel", "H2_hull_cooler", "H4_skirt"], 185, 352)
    hide(["C1_rim"], 175, 360)
    hide(["D2_deck_middle", "D3_gusset"], 190, 350)
    for o in objs("D1_inner_tile"):
        if o.matrix_world[2][3] > -400 and 190 <= azimuth(o) <= 350:    # deck tiles only (floor copies sit 324 lower), keep the floor
            o.hide_render = True
    for o in objs("X1_camera_t1") + objs("X2_glass_t1") + objs("P3_camera_plate_t1"):
        if 200 <= azimuth(o) <= 340:
            o.hide_render = True
    scene.render.resolution_x, scene.render.resolution_y = 1400, 1000
    aim((-700, -2050, 880), (40, 60, 380), 42)
elif view == "kit":
    for c in bpy.data.collections:
        if c.name.startswith("Print Kit"): c.hide_render = False
        if c.name == "Assembly": c.hide_render = True
    lay = json.load(open(os.path.join(OUT, "kit_layout.json")))
    xs = [v[0] for v in lay.values()] + [v[0] + v[2][0] for v in lay.values()]
    ys = [v[1] for v in lay.values()] + [v[1] - v[2][1] - 70 for v in lay.values()]
    cx, cy_ = 3000 + (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    w, h = max(xs) - min(xs), max(ys) - min(ys)
    scene.render.resolution_x, scene.render.resolution_y = 1600, int(1600 * (h + 140) / (w + 140))
    aim((cx, cy_ - 1, 4000), (cx, cy_, 0), ortho=w + 140)
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.9
    for o in bpy.data.objects:
        if o.type == "LIGHT" and o.name != "Top light": o.hide_render = True
    t = bpy.data.objects["Top light"]; t.location = (cx - 700, cy_ - 500, 3400)
    t.rotation_euler = (Vector((cx, cy_, 0)) - t.location).to_track_quat("-Z", "Y").to_euler()
    t.data.size = 3200; t.data.energy = 1.0e8

scene.render.filepath = outpath
bpy.ops.render.render(write_still=True)
print("rendered", outpath)
