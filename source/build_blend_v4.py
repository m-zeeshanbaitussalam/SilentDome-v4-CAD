"""
Builds SilentDome_FullSize_v4.blend (millimetres, roof surface at z = 0):
  - "Assembly": printed parts (instanced meshes) grouped by module, plus the bought hardware
    (12 Milesight bullets, the head-up PTZ, the Ø1300 acrylic capsule, bay equipment envelopes,
    the steel roof pedestal, anchors, grout bed, conduits, membrane vent and breather)
  - "Print Kit": one of each STL in print orientation with its quantity
  - a flat concrete roof with a parapet, sun and sky, camera
"""
import bpy, os, math, json
import numpy as np
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out_v4")

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = "SilentDome full size v4 (roof)"
us = scene.unit_settings
us.system, us.scale_length, us.length_unit = "METRIC", 0.001, "MILLIMETERS"

def principled(name, base, metallic=0.0, rough=0.5, **inputs):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*base, 1)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    for k, v in inputs.items():
        b.inputs[k].default_value = v
    m.diffuse_color = (*base, 1)
    return m

MAT = {
    "silver": principled("Silver ASA (printed)", (0.56, 0.57, 0.60), 0.45, 0.42),
    "charcoal": principled("Black ASA (printed)", (0.03, 0.032, 0.036), 0.05, 0.55),
    "camwhite": principled("Camera housing (bought)", (0.80, 0.81, 0.82), 0.0, 0.35),
    "lens": principled("Camera glass", (0.004, 0.004, 0.006), 0.0, 0.04, **{"Coat Weight": 1.0}),
    "bubble": principled("PTZ bubble", (0.10, 0.10, 0.11), 0.0, 0.03, **{"Transmission Weight": 0.85, "IOR": 1.49}),
    "acrylic": principled("Clear acrylic capsule Ø1300 (bought)", (0.93, 0.95, 0.96), 0.0, 0.015, **{"Transmission Weight": 1.0, "IOR": 1.49}),
    "equip": principled("Bay equipment (bought)", (0.18, 0.19, 0.2), 0.6, 0.45),
    "galv": principled("Hot-dip galvanised steel (bought)", (0.60, 0.62, 0.63), 0.85, 0.42),
    "steel": principled("Stainless anchor (bought)", (0.72, 0.72, 0.73), 1.0, 0.28),
    "grout": principled("Non-shrink grout", (0.50, 0.50, 0.48), 0.0, 0.92),
    "conduit": principled("PVC conduit", (0.62, 0.63, 0.62), 0.0, 0.45),
    "pe": principled("Earth terminal block (green-yellow)", (0.35, 0.55, 0.08), 0.0, 0.45),
    "gel": principled("Silica-gel breather (bought)", (0.88, 0.52, 0.16), 0.0, 0.3, **{"Transmission Weight": 0.3, "IOR": 1.45}),
}
MAT["acrylic"].diffuse_color = (0.8, 0.85, 0.9, 0.25)

def shadow_pass(mat, tint=(0.92, 0.94, 0.95, 1)):
    """Let shadow rays through clear parts, so the interior gets direct light (Cycles blocks it through refraction)."""
    nt = mat.node_tree
    out = nt.nodes["Material Output"]
    bsdf = nt.nodes["Principled BSDF"]
    lp = nt.nodes.new("ShaderNodeLightPath")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); tr.inputs["Color"].default_value = tint
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix.inputs[0])
    nt.links.new(bsdf.outputs["BSDF"], mix.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
shadow_pass(MAT["acrylic"])
shadow_pass(MAT["bubble"], (0.35, 0.35, 0.37, 1))
LABEL_MAT = principled("Label", (0.02, 0.02, 0.02), 0, 0.6)

def collection(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or scene.collection).children.link(c)
    return c

parts = np.load(os.path.join(OUT, "parts.npz"))
inst = json.load(open(os.path.join(OUT, "instances.json")))
asm = collection("Assembly")
bought_c = collection("Bought hardware", asm)
MODULES = ["stand", "bay", "hull", "deck", "core", "dome"]
LABEL = {"stand": "Module 1 · Roof base (steel pedestal, anchors)", "bay": "Module 2 · Spine, floor and bay", "hull": "Module 3 · Hull and skirt",
         "deck": "Module 4 · Deck and rim", "core": "Module 5 · Camera tower (Sam rig)", "dome": "Module 6 · Acrylic capsule"}
emp = {}
for m in MODULES:
    e = bpy.data.objects.new(LABEL[m], None)
    e.empty_display_size = 100
    e["module"] = m
    asm.objects.link(e)
    emp[m] = e
MESH = {}
for name, d in inst.items():
    me = bpy.data.meshes.new(name)
    me.from_pydata(parts[name + "|v"].astype(np.float64), [], parts[name + "|f"].astype(np.int64))
    me.validate()
    me.shade_smooth()
    me.set_sharp_from_angle(angle=math.radians(40 if d["mats"][0] in ("acrylic", "bubble") else 30))
    me.materials.append(MAT[d["mats"][0]])
    me.update()
    MESH[name] = me
    coll = bought_c if d.get("bought") else asm
    for i, P4 in enumerate(d["placements"]):
        ob = bpy.data.objects.new(f"{name} #{i + 1}", me)
        coll.objects.link(ob)
        ob.parent = emp[d["modules"][i]]
        ob.matrix_basis = Matrix(P4)
        ob["part"] = name
        ob["index"] = i

# ------------------------------------------------------------------ print kit
kit = collection("Print Kit (one of each STL)")
order = [n for n in inst if not inst[n].get("bought")]
KIT_ORIGIN = Vector((3000.0, 0.0, 0.0))
row_w, gap = 1500.0, 50.0
x = y = row_h = 0.0
placed = {}
for n in order:
    d = inst[n]
    ex, ey, ez = d["size"]
    if x + ex > row_w:
        x = 0.0; y -= row_h + gap + 45; row_h = 0.0
    kme = MESH[n]
    if n + "|kv" in parts.files:
        kme = bpy.data.meshes.new(n + " (as printed)")
        kme.from_pydata(parts[n + "|kv"].astype(np.float64), [], parts[n + "|kf"].astype(np.int64))
        kme.validate(); kme.shade_smooth(); kme.set_sharp_from_angle(angle=math.radians(30)); kme.materials.append(MAT[d["mats"][0]])
    ob = bpy.data.objects.new(f"PRINT {n}", kme)
    kit.objects.link(ob)
    ob.matrix_basis = Matrix.Translation(KIT_ORIGIN + Vector((x + ex / 2, y - ey / 2, 0))) @ Matrix(d["print"])
    placed[n] = (x, y, [ex, ey, ez])
    bpy.ops.object.text_add(location=(KIT_ORIGIN.x + x, KIT_ORIGIN.y + y - ey - 34, 0.5))
    t = bpy.context.active_object
    t.data.body = f"{n[:2]}  ×{d['count']}"
    t.data.size = 24
    t.name = f"label {n}"
    for c in t.users_collection: c.objects.unlink(t)
    kit.objects.link(t)
    t.data.materials.append(LABEL_MAT)
    x += max(ex, 90.0) + gap
    row_h = max(row_h, ey)
kit.hide_render = True
json.dump(placed, open(os.path.join(OUT, "kit_layout.json"), "w"))

# ------------------------------------------------------------------ roof set
setc = collection("Roof")
def concrete(name, base, scale=0.004, var=0.06):
    m = principled(name, base, 0.0, 0.9)
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale * 1000; nz.inputs["Detail"].default_value = 8.0
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*[c * (1 - var * 2) for c in base], 1)
    ramp.color_ramp.elements[1].color = (*[min(1.0, c * (1 + var * 2)) for c in base], 1)
    nt.links.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.08
    nt.links.new(nz.outputs["Fac"], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m
def slab(name, x0, x1, y0, y1, z0, z1, mat):
    me = bpy.data.meshes.new(name)
    v = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    me.from_pydata(v, [], f); me.materials.append(mat)
    ob = bpy.data.objects.new(name, me); setc.objects.link(ob)
    return ob
roof_mat = concrete("Roof screed (concrete)", (0.40, 0.39, 0.36))
wall_mat = concrete("Parapet (rendered block)", (0.62, 0.60, 0.56), 0.002, 0.03)
slab("Roof slab", -6000, 7000, -6000, 2600, -250, 0, roof_mat)
slab("Parapet", -6000, 7000, 2600, 2800, -250, 1100, wall_mat)
slab("Parapet coping", -6000, 7000, 2560, 2840, 1100, 1150, wall_mat)

def area(name, loc, target, size, energy, color=(1, 1, 1)):
    d = bpy.data.lights.new(name, "AREA"); d.shape = "RECTANGLE"
    d.size, d.size_y = size, size * 0.7
    d.energy, d.color = energy, color
    o = bpy.data.objects.new(name, d); setc.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o
S = 2.1
area("Fill softbox", (1600 * S, -1200 * S, 700 * S), (0, 0, 500), 1400 * S, 0.45e7 * S * S, (0.9, 0.95, 1.0))
area("Top light", (0, 0, 2200 * S), (0, 0, 0), 1200 * S, 0.25e7 * S * S)
sun_d = bpy.data.lights.new("Sun", "SUN"); sun_d.energy = 2.3; sun_d.angle = math.radians(1.5); sun_d.color = (1.0, 0.95, 0.88)
sun = bpy.data.objects.new("Sun", sun_d); setc.objects.link(sun)
sun.rotation_euler = (math.radians(42), 0, math.radians(-38))

world = bpy.data.worlds.new("Sky"); scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.56, 0.68, 0.86, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.5

cam_data = bpy.data.cameras.new("Camera")
cam_data.lens, cam_data.sensor_width = 55, 36
cam_data.clip_start, cam_data.clip_end = 10, 60000
cam = bpy.data.objects.new("Camera", cam_data)
scene.collection.objects.link(cam); scene.camera = cam
cam.location = (-520, -2700, 700)
cam.rotation_euler = (Vector((0, 0, 600)) - cam.location).to_track_quat("-Z", "Y").to_euler()

scene.render.engine = "CYCLES"
cy = scene.cycles
cy.device = "CPU"; cy.samples = 64
cy.use_denoising = True; cy.denoiser = "OPENIMAGEDENOISE"
cy.max_bounces = 14; cy.glossy_bounces = 6; cy.transmission_bounces = 14; cy.transparent_max_bounces = 12
cy.caustics_reflective = False; cy.caustics_refractive = False
cy.sample_clamp_indirect = 6.0
scene.render.resolution_x, scene.render.resolution_y = 1080, 1350
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "SilentDome_FullSize_v4.blend"), compress=True)
print("saved")
