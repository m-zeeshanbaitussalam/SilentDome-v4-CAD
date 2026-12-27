"""Marketing render of the v4 unit: golden hour on a rooftop terrace (procedural sky, clouds, terrace, hillside).
usage: blender-python: python3 render_marketing_v4.py OUT.png [samples] [pct]"""
import bpy, sys, os, math, random
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out_v4")
outpath = sys.argv[1]
samples = int(sys.argv[2]) if len(sys.argv) > 2 else 128
pct = int(sys.argv[3]) if len(sys.argv) > 3 else 100
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, "SilentDome_FullSize_v4.blend"))
scene = bpy.context.scene
random.seed(7)

# ---------------------------------------------------------------- clear the old roof set
for c in bpy.data.collections:
    if c.name == "Roof":
        for o in list(c.objects):
            bpy.data.objects.remove(o, do_unlink=True)
set_c = bpy.data.collections.new("Terrace"); scene.collection.children.link(set_c)

def link(o):
    set_c.objects.link(o); return o

def mat(name, base, rough=0.5, metal=0.0, **kw):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*base, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    for k, v in kw.items(): b.inputs[k].default_value = v
    return m

def box(name, x0, x1, y0, y1, z0, z1, m):
    me = bpy.data.meshes.new(name)
    v = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    me.from_pydata(v, [], f); me.materials.append(m)
    return link(bpy.data.objects.new(name, me))

def noise_mix(m, c0, c1, scale, detail=6.0, bump=0.0, coord="Object"):
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = detail
    nt.links.new(tc.outputs[coord], nz.inputs["Vector"])
    rp = nt.nodes.new("ShaderNodeValToRGB")
    rp.color_ramp.elements[0].color = (*c0, 1); rp.color_ramp.elements[1].color = (*c1, 1)
    nt.links.new(nz.outputs["Fac"], rp.inputs["Fac"]); nt.links.new(rp.outputs["Color"], b.inputs["Base Color"])
    if bump:
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump
        nt.links.new(nz.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return nz

# ---------------------------------------------------------------- terrace floor: large stone tiles
floor_m = mat("Terrace tiles", (0.46, 0.40, 0.34), 0.30)
nt = floor_m.node_tree; b = nt.nodes["Principled BSDF"]
tc = nt.nodes.new("ShaderNodeTexCoord")
br = nt.nodes.new("ShaderNodeTexBrick")
br.offset = 0.0; br.squash = 1.0
br.inputs["Scale"].default_value = 1.0
br.inputs["Brick Width"].default_value = 600.0; br.inputs["Row Height"].default_value = 600.0
br.inputs["Mortar Size"].default_value = 3.0; br.inputs["Mortar Smooth"].default_value = 0.2
br.inputs["Bias"].default_value = 0.0
br.inputs["Color1"].default_value = (0.44, 0.38, 0.32, 1); br.inputs["Color2"].default_value = (0.50, 0.43, 0.36, 1)
br.inputs["Mortar"].default_value = (0.20, 0.18, 0.16, 1)
nt.links.new(tc.outputs["Object"], br.inputs["Vector"])
nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.004; nz.inputs["Detail"].default_value = 10.0
nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "OVERLAY"; mix.inputs["Factor"].default_value = 0.25
nt.links.new(br.outputs["Color"], mix.inputs[6]); nt.links.new(nz.outputs["Fac"], mix.inputs[7])
nt.links.new(mix.outputs[2], b.inputs["Base Color"])
rr = nt.nodes.new("ShaderNodeMapRange"); rr.inputs["To Min"].default_value = 0.85; rr.inputs["To Max"].default_value = 0.22
nt.links.new(br.outputs["Fac"], rr.inputs["Value"]); nt.links.new(rr.outputs["Result"], b.inputs["Roughness"])
bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.35; bp.invert = True
nt.links.new(br.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
box("Terrace floor", -9000, 9000, -9000, 2600, -200, 0, floor_m)

# ---------------------------------------------------------------- parapet: rendered wall, granite base, coping
wall_m = mat("Parapet render", (0.70, 0.64, 0.55), 0.85)
noise_mix(wall_m, (0.66, 0.60, 0.51), (0.74, 0.68, 0.58), 0.01, 8, 0.15)
gran_m = mat("Granite skirting", (0.45, 0.42, 0.40), 0.4)
gn = gran_m.node_tree; gb = gn.nodes["Principled BSDF"]
gtc = gn.nodes.new("ShaderNodeTexCoord"); vor = gn.nodes.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 0.12
gn.links.new(gtc.outputs["Object"], vor.inputs["Vector"])
grp = gn.nodes.new("ShaderNodeValToRGB")
grp.color_ramp.elements[0].color = (0.18, 0.16, 0.15, 1); grp.color_ramp.elements[1].color = (0.72, 0.68, 0.64, 1)
gn.links.new(vor.outputs["Color"], grp.inputs["Fac"]); gn.links.new(grp.outputs["Color"], gb.inputs["Base Color"])
cop_m = mat("Coping", (0.86, 0.81, 0.73), 0.7)
for (x0, x1, y0, y1) in ((-9000, 9000, 2600, 2820), (4200, 4420, -9000, 2820)):
    box("Parapet wall", x0, x1, y0, y1, 0, 1050, wall_m)
    box("Parapet coping", x0 - 25, x1 + 25, y0 - 25, y1 + 25, 1050, 1095, cop_m)
box("Granite skirting", -9000, 9000, 2585, 2602, 0, 130, gran_m)
box("Granite skirting side", 4185, 4202, -9000, 2600, 0, 130, gran_m)

# ---------------------------------------------------------------- neighbouring house, left
house_m = mat("House render", (0.86, 0.85, 0.82), 0.8)
tile_m = mat("Terracotta roof", (0.42, 0.17, 0.09), 0.7)
glass_m = mat("Window glass", (0.05, 0.06, 0.07), 0.08)
rail_m = mat("Balcony rail", (0.55, 0.56, 0.57), 0.35, 0.8)
box("House", -9000, -1900, 8000, 15000, -6000, 2700, house_m)
box("House upper", -8600, -3600, 9200, 14000, 2700, 4300, house_m)
roof = bpy.data.meshes.new("House roof")
rv = [(-8900, 8900, 4300), (-3300, 8900, 4300), (-3300, 14300, 4300), (-8900, 14300, 4300), (-8900, 11600, 5500), (-3300, 11600, 5500)]
roof.from_pydata(rv, [], [(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4)]); roof.materials.append(tile_m)
link(bpy.data.objects.new("House roof", roof))
for x in (-8000, -6000):
    box("Window", x, x + 1300, 7990, 8000, 700, 2200, glass_m)
box("Window upper", -7800, -6600, 9190, 9200, 3000, 4000, glass_m)
box("Balcony rail top", -3600, -1900, 7950, 8000, 3550, 3600, rail_m)
for x in range(-3600, -1899, 150):
    box("Baluster", x, x + 20, 7960, 7990, 2700, 3550, rail_m)
box("House eave", -9000, -3200, 8750, 8900, 4250, 4320, tile_m)

# ---------------------------------------------------------------- hillside with trees, right
def grid_hill(name, x0, x1, y0, y1, nx, ny, hfun, m):
    me = bpy.data.meshes.new(name)
    vs, fs = [], []
    for j in range(ny + 1):
        for i in range(nx + 1):
            x = x0 + (x1 - x0) * i / nx; y = y0 + (y1 - y0) * j / ny
            vs.append((x, y, hfun(x, y)))
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i
            fs.append((a, a + 1, a + nx + 2, a + nx + 1))
    me.from_pydata(vs, [], fs); me.materials.append(m)
    for p in me.polygons: p.use_smooth = True
    return link(bpy.data.objects.new(name, me))

def hill_h(x, y):
    return (-6000 + 0.60 * (x + 4000) + 3500 * math.sin(x / 9000.0) + 2200 * math.sin(y / 7000.0 + 1.3)
            + 1200 * math.sin((x + y) / 3000.0))
grass_m = mat("Dry hillside", (0.30, 0.27, 0.15), 0.95)
noise_mix(grass_m, (0.20, 0.18, 0.09), (0.36, 0.31, 0.17), 0.0025, 10, 0.6)
grid_hill("Hillside", -4000, 60000, 22000, 70000, 64, 48, hill_h, grass_m)
tree_m = mat("Tree foliage", (0.05, 0.10, 0.035), 0.9)
noise_mix(tree_m, (0.03, 0.07, 0.02), (0.11, 0.18, 0.05), 0.002, 4, 0.6)
_tn = tree_m.node_tree; _tb = _tn.nodes["Principled BSDF"]
_oi = _tn.nodes.new("ShaderNodeObjectInfo"); _vr = _tn.nodes.new("ShaderNodeValToRGB")
_vr.color_ramp.elements[0].color = (0.75, 0.85, 0.65, 1); _vr.color_ramp.elements[1].color = (1.35, 1.15, 0.80, 1)
_tn.links.new(_oi.outputs["Random"], _vr.inputs["Fac"])
_mul = _tn.nodes.new("ShaderNodeMix"); _mul.data_type = "RGBA"; _mul.blend_type = "MULTIPLY"; _mul.inputs["Factor"].default_value = 1.0
_src = [l for l in _tn.links if l.to_socket == _tb.inputs["Base Color"]][0].from_socket
_tn.links.new(_src, _mul.inputs[6]); _tn.links.new(_vr.outputs["Color"], _mul.inputs[7])
# leaf clumps: voronoi cells darken the gaps and bump the surface
_tc2 = _tn.nodes.new("ShaderNodeTexCoord"); _vo = _tn.nodes.new("ShaderNodeTexVoronoi"); _vo.inputs["Scale"].default_value = 0.0045
_tn.links.new(_tc2.outputs["Object"], _vo.inputs["Vector"])
_ln = _tn.nodes.new("ShaderNodeTexNoise"); _ln.inputs["Scale"].default_value = 0.03; _ln.inputs["Detail"].default_value = 4.0
_tn.links.new(_tc2.outputs["Object"], _ln.inputs["Vector"])
_cav = _tn.nodes.new("ShaderNodeMapRange"); _cav.inputs["From Max"].default_value = 0.45; _cav.inputs["To Min"].default_value = 0.35
_tn.links.new(_vo.outputs["Distance"], _cav.inputs["Value"])
_m2 = _tn.nodes.new("ShaderNodeMix"); _m2.data_type = "RGBA"; _m2.blend_type = "MULTIPLY"; _m2.inputs["Factor"].default_value = 1.0
_tn.links.new(_mul.outputs[2], _m2.inputs[6]); _tn.links.new(_cav.outputs["Result"], _m2.inputs[7])
_tn.links.new(_m2.outputs[2], _tb.inputs["Base Color"])
_hb = _tn.nodes.new("ShaderNodeMath"); _hb.operation = "ADD"
_tn.links.new(_vo.outputs["Distance"], _hb.inputs[0]); _tn.links.new(_ln.outputs["Fac"], _hb.inputs[1])
_bp2 = [n for n in _tn.nodes if n.bl_idname == "ShaderNodeBump"][0]; _bp2.inputs["Strength"].default_value = 0.9
_tn.links.new(_hb.outputs[0], _bp2.inputs["Height"])
_tb.inputs["Subsurface Weight"].default_value = 0.15
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=1.0)
proto = bpy.context.active_object; proto_mesh = proto.data; proto_mesh.materials.append(tree_m)
bpy.data.objects.remove(proto, do_unlink=True)
for v in proto_mesh.vertices:                     # lumpy crown
    p = v.co
    n = (math.sin(p.x * 7.1 + 1.3) * math.sin(p.y * 6.3 + 0.4) * math.sin(p.z * 8.7 + 2.2) * 0.22
         + math.sin(p.x * 17.0) * math.sin(p.y * 15.0 + p.z * 13.0) * 0.08)
    v.co = p * (1.0 + n)
for p in proto_mesh.polygons: p.use_smooth = True
for k in range(170):
    x = random.uniform(-2000, 55000); y = random.uniform(23000, 66000)
    s = random.uniform(1500, 3000)
    tall = random.random() < 0.10
    base = hill_h(x, y)
    n = 7 if tall else random.randint(6, 10)
    for j in range(n):
        lump = bpy.data.objects.new("Tree lump", proto_mesh); link(lump)
        if tall:
            r = s * random.uniform(0.28, 0.38); dx, dy = random.uniform(-0.12, 0.12) * s, random.uniform(-0.12, 0.12) * s
            dz = s * (0.4 + 3.2 * j / n)
            r *= (1.0 - 0.5 * j / n)
        else:
            r = s * random.uniform(0.38, 0.62)
            ang = random.uniform(0, 6.28); rad = s * random.uniform(0.0, 0.55)
            dx, dy, dz = rad * math.cos(ang), rad * math.sin(ang), s * random.uniform(0.6, 1.5)
        lump.scale = (r, r, r * random.uniform(0.8, 1.1))
        lump.location = (x + dx, y + dy, base + dz)
        lump.rotation_euler = (random.uniform(0, 6.28), random.uniform(0, 6.28), random.uniform(0, 6.28))
for k in range(420):                               # scrub on the open slope
    x = random.uniform(-1000, 42000); y = random.uniform(22500, 46000)
    r = random.uniform(350, 900)
    sh = bpy.data.objects.new("Shrub", proto_mesh); link(sh)
    sh.scale = (r * random.uniform(0.9, 1.4), r * random.uniform(0.9, 1.4), r * random.uniform(0.5, 0.8))
    sh.location = (x, y, hill_h(x, y) + r * 0.15)
    sh.rotation_euler = (0, 0, random.uniform(0, 6.28))
far_m = mat("Far hills", (0.50, 0.52, 0.60), 1.0)
grid_hill("Far hills", -120000, 160000, 160000, 200000, 80, 6,
          lambda x, y: 8000 + 14000 * (0.5 + 0.5 * math.sin(x / 23000.0)) + 5000 * math.sin(x / 7000.0 + 2.0), far_m)

# ---------------------------------------------------------------- sky: physical sky + procedural clouds
SUN_EL, SUN_AZ = 4.8, 174.0          # degrees; azimuth measured from +X towards +Y (back left of the frame)
world = bpy.data.worlds.new("Golden hour"); scene.world = world; world.use_nodes = True
wn = world.node_tree.nodes; wl = world.node_tree.links
bg = wn["Background"]
sky = wn.new("ShaderNodeTexSky"); sky.sky_type = "MULTIPLE_SCATTERING"
sky.sun_elevation = math.radians(SUN_EL); sky.sun_rotation = math.radians(SUN_AZ - 90.0)
sky.altitude = 120.0; sky.air_density = 1.0; sky.aerosol_density = 1.0; sky.sun_disc = True; sky.sun_size = math.radians(1.2)
sky.sun_intensity = 1.0
tcw = wn.new("ShaderNodeTexCoord")
sep = wn.new("ShaderNodeSeparateXYZ"); wl.new(tcw.outputs["Generated"], sep.inputs[0])
zoff = wn.new("ShaderNodeMath"); zoff.operation = "ADD"; zoff.inputs[1].default_value = 0.06
wl.new(sep.outputs["Z"], zoff.inputs[0])
dx = wn.new("ShaderNodeMath"); dx.operation = "DIVIDE"; wl.new(sep.outputs["X"], dx.inputs[0]); wl.new(zoff.outputs[0], dx.inputs[1])
dy = wn.new("ShaderNodeMath"); dy.operation = "DIVIDE"; wl.new(sep.outputs["Y"], dy.inputs[0]); wl.new(zoff.outputs[0], dy.inputs[1])
cmb = wn.new("ShaderNodeCombineXYZ"); wl.new(dx.outputs[0], cmb.inputs[0]); wl.new(dy.outputs[0], cmb.inputs[1])
cn = wn.new("ShaderNodeTexNoise"); cn.noise_dimensions = "3D"
cn.inputs["Scale"].default_value = 0.42; cn.inputs["Detail"].default_value = 12.0; cn.inputs["Roughness"].default_value = 0.58
cn.inputs["Distortion"].default_value = 0.25
wl.new(cmb.outputs[0], cn.inputs["Vector"])
cr = wn.new("ShaderNodeValToRGB")
cr.color_ramp.elements[0].position = 0.49; cr.color_ramp.elements[0].color = (0, 0, 0, 1)
cr.color_ramp.elements[1].position = 0.62; cr.color_ramp.elements[1].color = (1, 1, 1, 1)
wl.new(cn.outputs["Fac"], cr.inputs["Fac"])
hz = wn.new("ShaderNodeMapRange"); hz.inputs["From Min"].default_value = 0.0; hz.inputs["From Max"].default_value = 0.16
wl.new(sep.outputs["Z"], hz.inputs["Value"])
mask = wn.new("ShaderNodeMath"); mask.operation = "MULTIPLY"; wl.new(cr.outputs["Color"], mask.inputs[0]); wl.new(hz.outputs["Result"], mask.inputs[1])
# cloud colour: warm toward the sun, mauve-grey away from it
sd = Vector((math.cos(math.radians(SUN_EL)) * math.cos(math.radians(SUN_AZ)), math.cos(math.radians(SUN_EL)) * math.sin(math.radians(SUN_AZ)), math.sin(math.radians(SUN_EL))))
dot = wn.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"; dot.inputs[1].default_value = sd
wl.new(tcw.outputs["Generated"], dot.inputs[0])
warm = wn.new("ShaderNodeMapRange"); warm.inputs["From Min"].default_value = -0.7; warm.inputs["From Max"].default_value = 1.0
wl.new(dot.outputs["Value"], warm.inputs["Value"])
ccol = wn.new("ShaderNodeMix"); ccol.data_type = "RGBA"
ccol.inputs[6].default_value = (0.95, 0.56, 0.55, 1); ccol.inputs[7].default_value = (2.2, 0.95, 0.42, 1)
wl.new(warm.outputs["Result"], ccol.inputs["Factor"])
fin = wn.new("ShaderNodeMix"); fin.data_type = "RGBA"
wl.new(mask.outputs[0], fin.inputs["Factor"]); wl.new(sky.outputs["Color"], fin.inputs[6]); wl.new(ccol.outputs[2], fin.inputs[7])
wl.new(fin.outputs[2], bg.inputs["Color"])
bg.inputs["Strength"].default_value = 0.30

# sun lamp along the same direction
sun_d = bpy.data.lights.new("Sun", "SUN"); sun_d.energy = 3.4; sun_d.angle = math.radians(1.0); sun_d.color = (1.0, 0.53, 0.27)
sun = link(bpy.data.objects.new("Sun", sun_d))
sun.rotation_euler = (-sd).to_track_quat("-Z", "Y").to_euler()
# soft warm bounce from the front right (sunlit walls and floor)
fb = bpy.data.lights.new("Bounce", "AREA"); fb.shape = "RECTANGLE"; fb.size, fb.size_y = 3000, 2000
fb.energy = 0.8e6; fb.color = (1.0, 0.82, 0.68)
fo = link(bpy.data.objects.new("Bounce", fb)); fo.location = (2600, -3600, 900)
fo.rotation_euler = (Vector((0, 0, 650)) - fo.location).to_track_quat("-Z", "Y").to_euler()

# ---------------------------------------------------------------- camera
cam = scene.camera
cam.data.lens = 40; cam.data.sensor_fit = "AUTO"; cam.data.sensor_width = 36
cam.location = (-330, -2780, 450)
cam.rotation_euler = (Vector((-20, 0, 700)) - cam.location).to_track_quat("-Z", "Y").to_euler()
cam.data.dof.use_dof = True; cam.data.dof.focus_distance = 2650; cam.data.dof.aperture_fstop = 1.9
cam.data.clip_end = 400000

scene.render.resolution_x, scene.render.resolution_y = 1600, 2000
scene.render.resolution_percentage = pct
cy = scene.cycles; cy.samples = samples; cy.use_denoising = True
cy.max_bounces = 16; cy.transmission_bounces = 16; cy.glossy_bounces = 6
scene.view_settings.view_transform = "AgX"; scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = -0.35
for c in bpy.data.collections:
    if c.name.startswith("Print Kit"): c.hide_render = True
scene.render.filepath = outpath
bpy.ops.render.render(write_still=True)
print("rendered", outpath)
