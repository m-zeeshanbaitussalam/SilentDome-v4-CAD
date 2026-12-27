#!/usr/bin/env python3
"""
Silent Dome — desktop scale model, print-ready parts generator.

Builds six solid parts with manifold3d (guaranteed watertight CSG), exports
print-oriented STLs, and writes the assembled geometry (split by material)
for the Blender scene.

Default size: dome Ø120 mm, assembled height ~197 mm.
All dimensions in millimetres. Z is up, the model's "front" faces -Y.

Parts
  1 base_tripod      tripod legs, feet, mast, hub, top peg          (prints upright)
  2 hull_lower       lower hull, belt, collar, neck; sockets        (prints upside down)
  3 dome_clear       smoked/clear dome shell with locating lip      (prints rim down)
  4 core_lower_tier  floor plate, keyed centre column, 8 bullets    (prints plate down)
  5 core_upper_tier  middle plate, 8 up-tilted bullets              (prints plate down)
  6 core_top_ptz     top plate + PTZ head                           (prints plate down)
"""
import math, os, json
import numpy as np
from manifold3d import Manifold as M, CrossSection as CS, JoinType, OpType
import trimesh

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
os.makedirs(os.path.join(OUT, "stl"), exist_ok=True)

# ----------------------------------------------------------------- parameters
R_DOME = 60.0          # dome outer radius
WALL = 1.6             # dome wall
CZ = 132.0             # sphere centre height above ground (assembled)
CLR = 0.2              # radial clearance for sliding fits
N_LOWER, TILT_LOWER = 8, -5.0     # lower tier bullets, tilt (deg, + = up)
N_UPPER, TILT_UPPER = 8, 18.0     # upper tier bullets
FRONT = 270.0          # azimuth of the model's front (-Y)
SEG_BIG, SEG = 256, 72

# ----------------------------------------------------------------- helpers
def ccw(pts):
    pts = [(float(x), float(y)) for x, y in pts]
    a = sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]))
    return pts if a > 0 else pts[::-1]

def revolve(profile, seg=SEG_BIG):
    return CS([ccw(profile)]).revolve(seg)

def cyl(r, z0, z1, r2=None, seg=SEG):
    return M.cylinder(z1 - z0, r, r if r2 is None else r2, seg).translate((0, 0, z0))

def box(x0, x1, y0, y1, z0, z1):
    return M.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))

def rrect(a, b, r, seg=32):
    """Rounded rectangle a x b (centered) with corner radius r."""
    return CS.square((a - 2 * r, b - 2 * r), center=True).offset(r, JoinType.Round, 2.0, seg)

def along_x(cs, x0, x1):
    """Extrude a cross-section along +X. CS u-axis maps to -Z, v-axis to +Y."""
    return cs.extrude(x1 - x0).rotate((0, 90, 0)).translate((x0, 0, 0))

def dshape(r, flat, seg=64):
    """Circle with a flat on the +X side (anti-rotation key)."""
    return CS.circle(r, seg) - CS.square((4 * r, 4 * r)).translate((flat, -2 * r))

def sph_r(R, z):
    return math.sqrt(max(R * R - z * z, 0.0))

def union(parts):
    parts = [p for p in parts if p is not None and not p.is_empty()]
    return M.batch_boolean(parts, OpType.Add) if len(parts) > 1 else parts[0]

# ----------------------------------------------------------------- sub-models
def bullet_camera():
    """Box-bullet camera, local frame: rear at x=0, looks along +X, Z up."""
    W, H, L = 9.0, 8.0, 17.0
    body = along_x(rrect(H, W, 1.6), 1.4, L)
    cap = along_x(rrect(H - 1.4, W - 1.4, 1.2), 0.0, 1.5)
    t, hood_len = 0.8, 2.2
    outer = along_x(rrect(H + 2 * t, W + 2 * t, 1.6 + t), L - 5.0, L + hood_len)
    inner = along_x(rrect(H, W, 1.6), L - 5.1, L + hood_len + 0.1)
    hood = outer - inner - box(L - 6, L + hood_len + 1, -10, 10, -10, -0.8)
    lens = along_x(CS.circle(2.9, 48), L - 0.5, L + 0.9) - along_x(CS.circle(2.1, 48), L + 0.2, L + 1.2)
    return {"silver": union([body, cap, hood]), "lens": lens}

def place(m, r_rear, z_rear, tilt, az):
    return m.rotate((0, -tilt, 0)).translate((r_rear, 0, z_rear)).rotate((0, 0, az))

def pedestal(r_rear, z_rear, tilt, plate_top, r_max, az):
    local = box(1.5, 15.5, -3.0, 3.0, -3.95, -3.0).rotate((0, -tilt, 0)).translate((r_rear, 0, z_rear))
    bb = local.bounding_box()
    x0, x1 = bb[0] + 0.3, min(bb[3] - 0.3, r_max)
    foot = box(x0, x1, -3.0, 3.0, plate_top - 0.3, plate_top)
    return M.batch_hull([local, foot]).rotate((0, 0, az))

def camera_ring(n, az0, r_rear, z_rear, tilt, plate_top, r_max):
    silver, lens, ped = [], [], []
    for k in range(n):
        az = az0 + k * 360.0 / n
        cam = bullet_camera()
        silver.append(place(cam["silver"], r_rear, z_rear, tilt, az))
        lens.append(place(cam["lens"], r_rear, z_rear, tilt, az))
        ped.append(pedestal(r_rear, z_rear, tilt, plate_top, r_max, az))
    return union(silver), union(lens), union(ped)

def plate(R, T, g0, g1, gi=0.6, cb=0.4, ct=0.3):
    """Disc with a recessed light-strip band on its rim between local z g0..g1."""
    prof = [(0, 0), (R - cb, 0), (R, cb), (R, g0), (R - gi, g0), (R - gi, g1), (R, g1),
            (R, T - ct), (R - ct, T), (0, T)]
    return revolve(prof, 192)

def light_ring(R, z0, g0, g1, gi=0.6):
    """Render-only emissive strip that sits in a plate's groove."""
    return cyl(R - 0.2, z0 + g0 + 0.08, z0 + g1 - 0.08, seg=192) - cyl(R - gi - 0.05, z0 + g0, z0 + g1, seg=192)

# ================================================================= PART 1: base / tripod
def build_base():
    prof = [(0, 0), (8.0, 0), (8.5, 0.5), (8.5, 2.0), (6.0, 4.5), (6.0, 18.5), (9.5, 22.0),
            (9.5, 24.6), (9.0, 25.1), (9.5, 25.6),
            (9.5, 40.6), (9.0, 41.1), (9.5, 41.6),
            (9.5, 43.2), (8.7, 44.0), (8.2, 44.0), (8.2, 53.4), (9.0, 54.2), (9.0, 56.4),
            (8.4, 57.0), (7.8, 57.0), (7.8, 71.0), (4.8, 71.0), (4.8, 80.4), (4.2, 81.0), (0, 81.0)]
    mast = revolve(prof, 128)
    # recessed name plate on the front of the upper mast
    ob = CS.batch_hull([CS.circle(1.6, 32).translate((0, -2.4)), CS.circle(1.6, 32).translate((0, 2.4))])
    label = ob.extrude(3.0).rotate((90, 0, 0)).translate((0, -7.3, 64.0))
    mast = mast - label

    # one leg in local (u = radial, z) plane
    A, B = np.array([5.0, 42.0]), np.array([46.0, 1.0])
    d = (B - A) / np.linalg.norm(B - A)
    n = np.array([-d[1], d[0]])
    if n[1] < 0: n = -n
    w = 4.0
    fin_poly = [A - w * n, B - w * n, B + w * n, A + w * n]
    fin_cs = CS([ccw([tuple(p) for p in fin_poly])])
    C = A + d * np.dot(np.array([24.0, 23.0]) - A, d)
    slot = CS.batch_hull([CS.circle(1.3, 32).translate(tuple(C - 9 * d)), CS.circle(1.3, 32).translate(tuple(C + 9 * d))])
    fin_cs = (fin_cs - slot) ^ CS.square((47.5, 60.0))          # clip u<=47.5, z>=0
    t = 4.2
    fin = fin_cs.extrude(t).translate((0, 0, -t / 2)).rotate((90, 0, 0))
    pad = M.batch_hull([rrect(17, 11, 2.5).extrude(2.0), rrect(16, 10, 2.0).extrude(2.6)]).translate((46.5, 0, 0))
    washer = CS.circle(2.6, 40).extrude(0.6).translate((51.5, 0, 2.5))
    bolt = CS.circle(1.9, 6).extrude(1.5).translate((51.5, 0, 3.0))
    leg = union([fin, pad, washer, bolt])
    legs = [leg.rotate((0, 0, a)) for a in (FRONT - 180 + 0, FRONT - 60, FRONT + 60)]  # back, front-left, front-right
    part = union([mast] + legs)
    return part, {"steel": part}

# ================================================================= PART 2: lower hull
HULL_TOP = -22.0                   # hull top face (relative to sphere centre)
GROOVE = (53.0, 55.0, 2.5)         # dome locating groove r_in, r_out, depth
SOCKET_R, SOCKET_D = 4.8 + CLR, 10.6

def build_hull():
    R = R_DOME
    prof = [(SOCKET_R + 0.5, -61.0), (9.2, -61.0), (15.5, -52.5), (19.0, -52.5),
            (19.0, -51.2), (18.4, -50.75), (19.0, -50.3), (19.0, -49.0)]
    prof += [(sph_r(R, z), z) for z in np.linspace(-49.0, -28.5, 48)]
    prof += [(55.4, -28.5), (56.4, -27.5), (56.4, -22.5), (55.9, HULL_TOP),
             (GROOVE[1], HULL_TOP), (GROOVE[1], HULL_TOP - GROOVE[2]), (GROOVE[0], HULL_TOP - GROOVE[2]),
             (GROOVE[0], HULL_TOP), (0, HULL_TOP), (0, -61.0 + SOCKET_D), (SOCKET_R, -61.0 + SOCKET_D),
             (SOCKET_R, -60.5)]
    hull = revolve(prof, SEG_BIG)

    # belt fasteners (12 recessed heads) and collar fasteners (8)
    cuts = []
    for k in range(12):
        cuts.append(M.cylinder(3, 0.8, 0.8, 24).rotate((0, 90, 0)).translate((55.6, 0, -25.0)).rotate((0, 0, 15 + k * 30)))
    for k in range(8):
        cuts.append(M.cylinder(3, 0.45, 0.45, 20).rotate((0, 90, 0)).translate((18.4, 0, -51.85)).rotate((0, 0, 22.5 + k * 45)))
    # engraved panel lines: 4 panels centred on the diagonals
    shell = M.sphere(R + 1.0, SEG_BIG) - M.sphere(R - 0.5, SEG_BIG)
    def wedge(a0, a1, z0, z1):
        pts = [(0, 0)] + [(80 * math.cos(math.radians(a)), 80 * math.sin(math.radians(a))) for a in np.linspace(a0, a1, 24)]
        return CS([ccw(pts)]).extrude(z1 - z0).translate((0, 0, z0))
    for k in range(4):
        c = 45 + 90 * k
        da, gw = 0.85, 0.7
        frame = wedge(c - 38, c + 38, -46.5, -31.5) - wedge(c - 38 + da, c + 38 - da, -46.5 + gw, -31.5 - gw)
        cuts.append(frame ^ shell)
    hull = hull - union(cuts)

    belt_region = (cyl(70, -28.6, -22.6, seg=SEG_BIG) - cyl(52.0, -30, -20, seg=SEG_BIG)) + \
                  (cyl(70, -22.6, -21.9, seg=SEG_BIG) - cyl(55.5, -30, -20, seg=SEG_BIG))
    collar_region = cyl(19.3, -61.5, -49.0)
    steel = hull ^ (belt_region + collar_region)
    dark = hull - (belt_region + collar_region)
    return hull, {"gunmetal": dark, "steel": steel}

# ================================================================= PART 3: dome
def build_dome():
    Ro, Ri = R_DOME, R_DOME - WALL
    th0 = math.asin(HULL_TOP / Ro)
    thi = math.asin(-20.0 / Ri)
    outer = [(Ro * math.cos(t), Ro * math.sin(t)) for t in np.linspace(th0, math.pi / 2, 160)]
    inner = [(Ri * math.cos(t), Ri * math.sin(t)) for t in np.linspace(math.pi / 2, thi, 160)]
    outer[-1] = (0.0, Ro); inner[0] = (0.0, Ri)
    lip_in, lip_out, lip_h = GROOVE[0] + CLR, GROOVE[1] - CLR, GROOVE[2] - 0.3
    prof = outer + inner + [(lip_in, -20.0), (lip_in, HULL_TOP - lip_h), (lip_out, HULL_TOP - lip_h), (lip_out, HULL_TOP)]
    dome = revolve(prof, 288)
    return dome, {"glass": dome}

# ================================================================= PARTS 4-6: camera core
P0 = HULL_TOP                      # floor plate sits flat on the hull deck
FLOOR_R = GROOVE[0] + CLR - 0.3    # 52.9: centred by the dome's inner lip (0.3 mm gap)
MID_R = 40.0
T = 3.2
P1 = -3.2                          # middle plate bottom
P2 = 24.0                          # top plate bottom
COL_D = (5.5, 4.6)                 # keyed column radius / flat
PIN_D = (3.2, 2.5)                 # keyed pin radius / flat

def build_lower_tier():
    pl = plate(FLOOR_R, T, 1.6, 2.6).translate((0, 0, P0))
    col = union([cyl(7.0, P0 + 3.0, P1),
                 cyl(8.6, P0 + 3.0, P0 + T + 1.6, r2=7.0),
                 dshape(*COL_D).extrude(P2 - P1).translate((0, 0, P1)),
                 dshape(*PIN_D).extrude(T - 0.3).translate((0, 0, P2))])
    s, l, ped = camera_ring(N_LOWER, FRONT, 25.0, -10.8, TILT_LOWER, P0 + T, FLOOR_R - 0.6)
    dark = union([pl, col, ped])
    part = union([dark, s, l])
    rings = light_ring(FLOOR_R, P0, 1.6, 2.6)
    return part, {"gunmetal": dark, "silver": s, "lens": l, "emit": rings}

def build_upper_tier():
    R = MID_R
    hole = dshape(COL_D[0] + 0.25, COL_D[1] + 0.25).extrude(T + 2).translate((0, 0, P1 - 1))
    pl = plate(R, T, 1.0, 2.0).translate((0, 0, P1)) - hole
    s, l, ped = camera_ring(N_UPPER, FRONT + 180.0 / N_UPPER, 21.0, 7.0, TILT_UPPER, P1 + T, R - 0.6)
    dark = union([pl, ped]) - hole
    part = union([dark, s, l]) - hole
    return part, {"gunmetal": dark, "silver": s, "lens": l, "emit": light_ring(R, P1, 1.0, 2.0)}

def build_top_ptz():
    R = 30.0
    hole = dshape(PIN_D[0] + 0.25, PIN_D[1] + 0.25).extrude(T + 0.001).translate((0, 0, P2 - 0.0005))
    pl = plate(R, T, 1.0, 2.0).translate((0, 0, P2)) - hole
    zt = P2 + T                                   # 27.2
    pan = revolve([(0, zt - 0.2), (9.5, zt - 0.2), (9.5, zt + 1.4), (9.0, zt + 1.9), (8.5, zt + 1.9),
                   (8.5, zt + 2.4), (8.1, zt + 2.8), (8.5, zt + 3.2), (8.5, zt + 5.8), (0, zt + 5.8)], 128)
    HW, HL, HH = 14.5, 18.0, 12.0                  # PTZ head box
    hz0, hz1, hy = zt + 6.4, zt + 6.4 + HH, -1.5
    head = M.batch_hull([rrect(HW, HL, 2.2).extrude(HH - 0.6), rrect(HW - 1, HL - 1, 1.7).extrude(HH)]).translate((0, hy, hz0))
    loft = M.batch_hull([cyl(8.3, zt + 3.5, zt + 3.6, seg=96), rrect(HW - 0.4, HL - 0.4, 2.0).extrude(0.1).translate((0, hy, hz0 + 0.3))])
    zc = (hz0 + hz1) / 2 - 0.6
    yf = hy - HL / 2                                # head front face
    lens_barrel = along_x(CS.circle(4.4, 64), -yf - 0.6, -yf + 1.8)
    lens_rec = along_x(CS.circle(3.3, 64), -yf + 1.0, -yf + 2.2)
    lens = (lens_barrel - lens_rec).rotate((0, 0, -90)).translate((0, 0, zc))
    visor = CS([ccw([(yf + 0.2, hz1), (yf - 2.4, hz1), (yf - 2.4, hz1 - 0.6), (yf + 0.2, hz1 - 3.2)])])
    visor = visor.extrude(HW).translate((0, 0, -HW / 2)).rotate((90, 0, 0)).rotate((0, 0, 90))
    axles = [M.cylinder(0.9, 3.2, 3.2, 48).rotate((0, 90, 0)).translate((sx, hy, zc + 0.6)) for sx in (HW / 2 - 0.2, -HW / 2 - 0.7)]
    silver = union([pan, head, loft, visor] + axles)
    part = union([pl, silver, lens])
    return part, {"gunmetal": pl, "silver": silver, "lens": lens, "emit": light_ring(R, P2, 1.0, 2.0)}

# ================================================================= build, check, export
def to_arrays(m):
    mesh = m.to_mesh()
    v = np.asarray(mesh.vert_properties)[:, :3].astype(np.float64)
    f = np.asarray(mesh.tri_verts).astype(np.int64)
    return v, f

def main():
    builders = [
        ("base_tripod", build_base, 0.0, "upright"),
        ("hull_lower", build_hull, CZ, "flip"),
        ("dome_clear", build_dome, CZ, "upright"),
        ("core_lower_tier", build_lower_tier, CZ, "upright"),
        ("core_upper_tier", build_upper_tier, CZ, "upright"),
        ("core_top_ptz", build_top_ptz, CZ, "upright"),
    ]
    report, assembled, render = {}, {}, {}
    for name, fn, dz, orient in builders:
        part, groups = fn()
        part = part.translate((0, 0, dz))
        groups = {k: g.translate((0, 0, dz)) for k, g in groups.items()}
        assembled[name] = part
        render[name] = groups
        # print orientation
        p = part.rotate((180, 0, 0)) if orient == "flip" else part
        bb = p.bounding_box()
        p = p.translate((-(bb[0] + bb[3]) / 2, -(bb[1] + bb[4]) / 2, -bb[2]))
        v, f = to_arrays(p)
        tm = trimesh.Trimesh(v, f, process=True)
        tm.export(os.path.join(OUT, "stl", f"{name}.stl"))
        bb = p.bounding_box()
        report[name] = dict(
            size_mm=[round(bb[3] - bb[0], 1), round(bb[4] - bb[1], 1), round(bb[5] - bb[2], 1)],
            volume_cm3=round(p.volume() / 1000, 1), triangles=int(len(f)),
            watertight=bool(tm.is_watertight), winding_ok=bool(tm.is_winding_consistent),
            bodies=len(p.decompose()), genus=int(p.genus()), status=str(part.status()))
        print(name, report[name], flush=True)

    # collision check between assembled parts (should be ~0 except intended contact)
    names = list(assembled)
    coll = {}
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            vol = (assembled[names[i]] ^ assembled[names[j]]).volume()
            if vol > 0.001:
                coll[f"{names[i]} x {names[j]}"] = round(vol, 3)
    report["_collisions_mm3"] = coll
    print("collisions:", coll)

    # assembled render groups for Blender
    arrs = {}
    for name, groups in render.items():
        for mat, g in groups.items():
            v, f = to_arrays(g)
            arrs[f"{name}|{mat}|v"] = v.astype(np.float32)
            arrs[f"{name}|{mat}|f"] = f.astype(np.int32)
        v, f = to_arrays(assembled[name])
        arrs[f"{name}|_print_assembled|v"] = v.astype(np.float32)
        arrs[f"{name}|_print_assembled|f"] = f.astype(np.int32)
    np.savez_compressed(os.path.join(OUT, "render_groups.npz"), **arrs)
    with open(os.path.join(OUT, "report.json"), "w") as fh:
        json.dump(report, fh, indent=1)

if __name__ == "__main__":
    main()
