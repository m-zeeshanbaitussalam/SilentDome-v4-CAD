#!/usr/bin/env python3
"""
Silent Dome — full-size unit v4: v3 (head-up PTZ) without legs, on a flat concrete roof.
The printed stand (A1-A4) is replaced by a bought galvanised steel pedestal anchored to the slab.

  Enclosure  Ø1300 clear acrylic tube (6 mm), 230 mm straight, with a Ø1300 hemispherical top (bought)
  Cameras    12 x Milesight MS-C5366-X12RIPG1 on their stock junction boxes, bolted to a printed hex tower:
             tier 1 (6) at 270°+60k, tier 2 (6) at 300°+60k; brackets tilt 0-90°, modelled at +15° and +45° (sky)
  PTZ        Milesight MS-C5341-X25PE speed dome standing head-up on a printed seat on the tower (image rotation 180°)
  Bay        under the deck: PoE switch, through-wall cooler, two DIN-rail dehumidifiers and a PSU, three drains,
             and a breather vent (membrane vent + silica-gel canister) through a floor tile
  Base       galvanised steel pedestal (Ø500 x 12 plate, Ø168 pipe stub, flange to the spine), 6 x M12 chemical anchors, grout bed
  Height     about 1.35 m above the roof; every printed part fits a 240 mm cube; joints are M5/M6 bolts.

Frame: millimetres, front faces -Y (azimuth 270°). Internally z keeps v3's levels; the roof surface is Z_ROOF and
every exported placement (instances.json, Blender) is shifted so the roof is z = 0.
Junction-box and A41 sizes are estimates from Sam's rig video (scaled from the PTZ's 205 mm width) — confirm before printing.
"""
import math, os, json, sys
import numpy as np
from manifold3d import Manifold as M, CrossSection as CS, OpType
import trimesh
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_parts import ccw, cyl, box, rrect, along_x, sph_r, union

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out_v4")
os.makedirs(os.path.join(OUT, "stl"), exist_ok=True)

BED = 245.0
FRONT = 270.0
GAP = 0.15

# ---------------------------------------------------------------- levels (z)
ZC = 700.0                      # tube bottom edge, on the groove floor
R_TUBE, T_TUBE = 650.0, 6.0     # Ø1300 x 6 mm
R_TIN = R_TUBE - T_TUBE
Z_TUBE_TOP = 930.0              # top of the straight section = centre of the hemispherical top
DECK_TOP = 718.0
PT, LD, LT = 10.0, 40.0, 5.0
FLOOR_TOP = 394.0
HUB_RO, HUB_RI, FL_R, FL_T, BOLT_R = 100.0, 94.0, 120.0, 12.0, 111.0
T_R0 = 101.5
R_A, R_B, R_BELT = 330.0, 460.0, 690.0
R_F4 = 588.0                    # floor outer radius
HULL_RO, HULL_RI = 676.0, 671.0
Z_HULL0, Z_HULLFL, Z_BELT0, Z_LAP = 372.0, 384.0, 570.0, 610.0
HULL_FL_R = 560.0               # inner edge of the hull's bottom flange
BOLT_EDGE = 576.0               # floor/hull/skirt bolt circle
Z_B1, Z_B12, Z_B2 = 332.0, 520.0, 708.0
Z_A0, Z_A1 = 92.0, 332.0
# ---------------------------------------------------------------- v4 roof base (bought steel pedestal)
PED = dict(h=80.0, plate_r=250.0, plate_t=12.0, pipe_ro=84.15, pipe_ri=77.05, fl_ri=70.0, fl_t=10.0,
           anchor_r=215.0, anchor_az=[60.0 * k for k in range(6)], slot_half=10.0, slot_w=16.0,
           port_az=[75.0, 105.0, 270.0], conduit_az=[75.0, 105.0], port_r=16.0, port_z=293.0)
Z_PED0 = Z_B1 - PED["h"]                     # 252: underside of the base plate
GROUT = 25.0
Z_ROOF = Z_PED0 - GROUT                      # 227: roof surface (model z)

# ---------------------------------------------------------------- cameras (bought) and their stock mounts
BOXW, BOXH, BOXD = 110.0, 170.0, 90.0     # junction box face (w x h) and depth — estimate from video
NECK = 45.0                                # box face to camera rear — estimate
CAM_L, CAM_W, CAM_H = 320.0, 134.0, 126.0
PIVOT = (15.0, 45.0)                       # bracket pivot in camera coords (from rear, above axis) — estimate
HEX_A, HEX_T = 100.0, 14.0                 # tower hex: across-flats radius and wall
P3_T = 10.0                                # adapter plate thickness
TIER1 = dict(z=845.0, tilt=15.0, az=[FRONT + 60 * k for k in range(6)], face=FRONT)
TIER2 = dict(z=1040.0, tilt=45.0, az=[FRONT + 30 + 60 * k for k in range(6)], face=FRONT + 30)
Z_K = [DECK_TOP, 932.0, 1146.0, 1386.0, 1526.0, 1760.0]   # tower section boundaries K1..K5
PTZ_D, PTZ_H = 205.0, 307.0
PTZ_Y = -217.0                             # PTZ axis (x = 0): 150 mm out from the A41 wall plate
PTZ_TOP = 1612.0
PTZ_BASE = 1146.0 + 12.2                    # head-up: bottom of the PTZ neck, on the seat plate
A41 = dict(z0=1540.0, z1=1740.0, w=129.0, t=10.0, arm_z=(1682.0, 1722.0))

M6, M5, M8 = 3.3, 2.75, 4.3
NCIRC = 2880
SEG_FULL = 1440

def polar(r, a):
    return (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))

# ---------------------------------------------------------------- helpers
def circ(r, n=NCIRC):
    return CS.circle(r, n)

def annulus(r0, r1):
    return circ(r1) - circ(r0) if r0 > 0 else circ(r1)

def hp(az, off, side):
    L = 5000.0
    sq = CS.square((2 * L, L)).translate((-L, off if side > 0 else -L - off))
    return sq.rotate(az)

def sector(r0, r1, a0, a1, g0=GAP, g1=GAP):
    return annulus(r0, r1) ^ hp(a0, g0, 1) ^ hp(a1, g1, -1)

def prism(cs, z0, z1):
    return cs.extrude(z1 - z0).translate((0, 0, z0))

def rect(r0, r1, z0, z1):
    return CS.square((r1 - r0, z1 - z0)).translate((r0, z0))

def rev_cs(cs, a0, a1, seg_full=SEG_FULL):
    segs = max(8, int(round(seg_full * (a1 - a0) / 360.0)))
    return cs.revolve(segs, a1 - a0).rotate((0, 0, a0))

def rev_part(profile, a0, a1, seg_full=SEG_FULL):
    return rev_cs(CS([ccw(profile)]), a0, a1, seg_full)

def revolve360(profile, seg=480):
    return CS([ccw(profile)]).revolve(seg)

def edge_strips(half, t, g=GAP):
    return sector(0, 5000, -half, half, g, g) - sector(0, 5000, -half, half, g + t, g + t)

def ycyl(r, y0, y1, x=0.0, z=0.0, seg=32):
    return M.cylinder(y1 - y0, r, r, seg).rotate((-90, 0, 0)).translate((x, y0, z))

def xcyl(r, x0, x1, y=0.0, z=0.0, seg=32):
    return M.cylinder(x1 - x0, r, r, seg).rotate((0, 90, 0)).translate((x0, y, z))

def vhole(r, x, y, z0, z1, seg=32):
    return cyl(r, z0, z1, seg=seg).translate((x, y, 0))

def radial_hole(r, r0, r1, z, az, seg=32):
    return xcyl(r, r0, r1, 0, z, seg).rotate((0, 0, az))

def seam_hole(r, dist, z, line_az, half_len=25.0, seg=32):
    return ycyl(r, -half_len, half_len, dist, z, seg).rotate((0, 0, line_az))

def csk(x, y, z_top, r=M6, head=6.2, depth=40.0):
    return vhole(r, x, y, z_top - depth, z_top + 1) + cyl(r, z_top - (head - r), z_top + 0.01, r2=head).translate((x, y, 0))

def _diamond(half, z, az, r0, r1):
    d = CS([ccw([(half, 0), (0, half), (-half, 0), (0, -half)])])
    T = np.array([[0, 0, 1, r0], [1, 0, 0, 0], [0, 1, 0, z]], float)
    return d.extrude(r1 - r0).transform(T).rotate((0, 0, az))

def hexagon(a, face_az):
    R = a / math.cos(math.radians(30))
    return CS([ccw([polar(R, face_az + 30 + 60 * k) for k in range(6)])])

# ================================================================= A: stand
LEG_AZ = [FRONT - 45, FRONT + 45, FRONT + 135, FRONT + 225]
LEG_T = 24.0
SLOT = dict(u0=79.5, w=LEG_T + 0.8, z0=104.0, z1=251.0)
LEG_HOLES = [(95.0, 135.0), (95.0, 225.0)]
FOOT = dict(u0=275.0, u1=515.0, w=100.0, t=25.0)
EXT = dict(u0=475.0, u1=715.0)
LAP = (475.0, 515.0)
TAB = dict(u0=285.0, u1=320.0, z0=10.0)

def build_A1_stand_hub():
    prof = [(66, Z_A0), (110, Z_A0), (110, 262), (100, 272), (100, Z_A1 - FL_T), (FL_R, Z_A1 - FL_T), (FL_R, Z_A1), (66, Z_A1)]
    hub = revolve360(prof)
    cuts = []
    for az in LEG_AZ:
        cuts.append(box(SLOT["u0"], 125, -SLOT["w"] / 2, SLOT["w"] / 2, SLOT["z0"], SLOT["z1"]).rotate((0, 0, az)))
        for u, z in LEG_HOLES:
            cuts.append(ycyl(M8, -60, 60, u, z).rotate((0, 0, az)))
    for k in range(12):
        cuts.append(vhole(M6, *polar(BOLT_R, 7.5 + 30 * k), Z_A1 - FL_T - 1, Z_A1 + 1))
    cuts.append(_diamond(24, 170, FRONT + 180, 50, 120))
    return hub - union(cuts)

def build_A2_leg():
    outline = [(80, 105), (80, 250), (111, 250), (320, 60), (320, TAB["z0"]), (TAB["u0"], TAB["z0"]), (TAB["u0"], 25),
               (240, 25), (111, 165), (111, 105)]
    cs = CS([ccw(outline)])
    a, b = np.array([150.0, 195.0]), np.array([262.0, 88.0])
    slot = CS.batch_hull([CS.circle(11, 48).translate(tuple(a)), CS.circle(11, 48).translate(tuple(b))])
    fin = (cs - slot).extrude(LEG_T).translate((0, 0, -LEG_T / 2)).rotate((90, 0, 0))
    cuts = [ycyl(M8, -30, 30, u, z) for u, z in LEG_HOLES]
    cuts.append(ycyl(M8, -30, 30, (TAB["u0"] + TAB["u1"]) / 2, (TAB["z0"] + 25) / 2))
    return fin - union(cuts)

def pad_body(u0, u1, w, t):
    L = u1 - u0
    return M.batch_hull([rrect(L, w, 12.0).extrude(t - 4.0), rrect(L - 8, w - 8, 8.0).extrude(t)]).translate(((u0 + u1) / 2, 0, 0))

def build_A3_foot():
    F = FOOT
    pad = pad_body(F["u0"], F["u1"], F["w"], F["t"])
    slot = box(TAB["u0"] - 0.4, TAB["u1"] + 0.4, -LEG_T / 2 - 0.4, LEG_T / 2 + 0.4, TAB["z0"] - 0.4, F["t"] + 1)
    lap = box(LAP[0], F["u1"] + 5, -60, 60, F["t"] / 2, F["t"] + 5)                 # top half removed: extension laps on top
    cuts = [slot, lap, ycyl(M8, -60, 60, (TAB["u0"] + TAB["u1"]) / 2, (TAB["z0"] + 25) / 2), vhole(6.5, 445.0, 0, -1, F["t"] + 1)]
    cuts += [vhole(M8, u, 0, -1, F["t"] + 1) for u in (485.0, 505.0)]
    return pad - union(cuts)

def build_A4_foot_ext():
    F = FOOT
    pad = pad_body(EXT["u0"], EXT["u1"], F["w"], F["t"])
    lap = box(EXT["u0"] - 5, LAP[1] + 0.3, -60, 60, -5, F["t"] / 2)                 # bottom half removed
    cuts = [lap] + [vhole(M8, u, 0, -1, F["t"] + 1) for u in (485.0, 505.0)] + [vhole(6.5, u, 0, -1, F["t"] + 1) for u in (650.0, 690.0)]
    return pad - union(cuts)

def steel_pedestal():
    """Galvanised steel pedestal: Ø500 x 12 base plate, DN150 pipe stub, 10 mm top flange drilled like the old hub (12 x Ø7 on r111)."""
    P_ = PED
    z0 = Z_PED0; z1 = z0 + P_["plate_t"]; z3 = Z_B1; z2 = z3 - P_["fl_t"]
    plate = cyl(P_["plate_r"], z0, z1, seg=240)
    pipe = cyl(P_["pipe_ro"], z1 - 0.01, z2 + 0.01, seg=200) - cyl(P_["pipe_ri"], z1 - 1, z2 + 1, seg=200)
    fl = cyl(FL_R, z2, z3, seg=240) - cyl(P_["fl_ri"], z2 - 1, z3 + 1, seg=200)
    studs = [cyl(5.0, z1 - 0.01, z1 + 16.0, seg=24).translate((*polar(150.0, 90.0), 0)),      # M10 earth stud outside (building earth)
             cyl(5.0, z1 - 0.01, z1 + 20.0, seg=24).translate((*polar(45.0, 90.0), 0))]        # M10 bonding stud inside (bay earth bar)
    t = union([plate, pipe, fl] + studs)
    cuts = [prism(arc_slot(P_["anchor_r"], a, P_["slot_half"], P_["slot_w"]), z0 - 1, z1 + 1) for a in P_["anchor_az"]]
    cuts += [vhole(3.5, *polar(BOLT_R, a), z2 - 1, z3 + 1) for a in AZ12]
    cuts += [radial_hole(P_["port_r"], 60, 100, P_["port_z"], a, 48) for a in P_["port_az"]]
    return t - union(cuts)

def arc_slot(r, a_c, half, w, n=8):
    """Arc-shaped slot (2D) centred on radius r, spanning a_c +- half degrees, width w."""
    angs = np.linspace(a_c - half, a_c + half, n + 1)
    cs = None
    for a1, a2 in zip(angs[:-1], angs[1:]):
        h = CS.batch_hull([CS.circle(w / 2, 32).translate(polar(r, a1)), CS.circle(w / 2, 32).translate(polar(r, a2))])
        cs = h if cs is None else cs + h
    return cs

def hexprism(af, z0, z1):
    r = af / math.sqrt(3)
    pts = [(r * math.cos(math.radians(60 * k)), r * math.sin(math.radians(60 * k))) for k in range(6)]
    return CS([ccw(pts)]).extrude(z1 - z0).translate((0, 0, z0))

def anchor_stud():
    """M12 chemical anchor stud (110 embedment), levelling nut + washer under the plate, washer + nut on top."""
    z0, z1 = Z_PED0, Z_PED0 + PED["plate_t"]
    stud = cyl(6.0, Z_ROOF - 110.0, z1 + 20.0, seg=32)
    lev = hexprism(19.0, z0 - 5.0 - 10.0, z0 - 5.0) + box(-25, 25, -25, 25, z0 - 5.0, z0 - 0.01)      # 50 x 50 x 5 plate washers
    top = box(-25, 25, -25, 25, z1 + 0.01, z1 + 5.0) + hexprism(19.0, z1 + 5.0, z1 + 15.0)
    return union([stud, lev, top]).translate((PED["anchor_r"], 0, 0))

def grout_bed():
    return revolve360([(0, Z_ROOF), (PED["plate_r"] + 25.0, Z_ROOF), (PED["plate_r"] + 3.0, Z_PED0), (0, Z_PED0)], 240)

def conduit():
    """M20 conduit from the pedestal port, out over the plate, down to the roof and away (azimuth 0 here)."""
    r, zc, zr, r_drop, r_end = 10.0, PED["port_z"], Z_ROOF + 11.0, 330.0, 1150.0
    a = xcyl(r, 70.0, r_drop, 0, zc, 32)
    b = cyl(r, zr, zc, seg=32).translate((r_drop, 0, 0))
    c = xcyl(r, r_drop, r_end, 0, zr, 32)
    j = M.sphere(r, 32)
    return union([a, b, c, j.translate((r_drop, 0, zc)), j.translate((r_drop, 0, zr))])

# ================================================================= B: spine (unchanged from v1)
def flange_holes(z0, z1, azs, r=M6):
    return [vhole(r, *polar(BOLT_R, a), z0, z1) for a in azs]

def cbores(z0, z1, azs, rr=BOLT_R):
    return [vhole(7.6, *polar(rr, a), z0, z1, seg=40) for a in azs]

AZ12 = [7.5 + 30 * k for k in range(12)]
AZ24 = [7.5 + 15 * k for k in range(24)]
SEAMS12 = [FRONT - 15 + 30 * k for k in range(12)]
GUSSET_OFF = 12.3

def build_B1_tube_lower():
    zf = FLOOR_TOP - PT
    prof = [(HUB_RI, Z_B1), (FL_R, Z_B1), (FL_R, Z_B1 + FL_T), (HUB_RO, Z_B1 + FL_T), (HUB_RO, zf - FL_T - 20), (FL_R, zf - FL_T),
            (FL_R, zf), (HUB_RO, zf), (HUB_RO, Z_B12 - FL_T - 20), (FL_R, Z_B12 - FL_T), (FL_R, Z_B12), (HUB_RI, Z_B12)]
    t = revolve360(prof)
    cuts = flange_holes(Z_B1 - 1, Z_B1 + FL_T + 1, AZ12) + flange_holes(zf - FL_T - 25, zf + 1, AZ24) + cbores(zf - FL_T - 25, zf - FL_T, AZ24)
    cuts += flange_holes(Z_B12 - FL_T - 25, Z_B12 + 1, AZ12) + cbores(Z_B12 - FL_T - 25, Z_B12 - FL_T, AZ12)
    for az in (FRONT + 180, FRONT + 60, FRONT - 60):
        cuts.append(_diamond(34, 445, az, 80, 110))
    return t - union(cuts)

def build_B2_tube_upper():
    zb = Z_B12
    prof = [(HUB_RI, zb), (FL_R, zb), (FL_R, zb + FL_T), (HUB_RO, zb + FL_T + 20), (HUB_RO, Z_B2 - FL_T), (FL_R, Z_B2 - FL_T),
            (FL_R, Z_B2), (HUB_RI, Z_B2)]
    t = revolve360(prof)
    cuts = flange_holes(zb - 1, zb + FL_T + 25, AZ12) + cbores(zb + FL_T, zb + FL_T + 25, AZ12)
    cuts += flange_holes(Z_B2 - FL_T - 1, Z_B2 + 1, AZ24)
    for az in (FRONT, FRONT + 120, FRONT + 240):
        cuts.append(_diamond(25, 595, az, 80, 110))
    for s in SEAMS12:
        a = s + math.degrees(math.asin(GUSSET_OFF / HUB_RO))
        for z in (640.0, 670.0):
            cuts.append(radial_hole(M6, 85, 110, z, a))
    return t - union(cuts)

# ================================================================= deck & floor tiles (local azimuth 0)
def lipped_tile(r0, r1, half, z_top, lip_r, inner_lip, outer_lip):
    base = sector(r0, r1, -half, half)
    lips = edge_strips(half, LT) ^ base ^ annulus(*lip_r)
    if inner_lip:
        lips = lips + (base ^ annulus(r0, r0 + LT))
    if outer_lip:
        lips = lips + (base ^ annulus(r1 - LT, r1))
    return prism(base, z_top - PT, z_top) + prism(lips, z_top - PT - LD, z_top - PT + 0.01)

def lip_seam_holes(half, radii, z):
    return [seam_hole(M6, r, z, s * half) for r in radii for s in (-1, 1)]

def arc_lip_holes(r_lip, azs, z, inward=True):
    r0, r1 = (r_lip - 14, r_lip + 6) if inward else (r_lip - 6, r_lip + 14)
    return [radial_hole(M6, r0, r1, z, a) for a in azs]

OUTER4 = (-11.25, -3.75, 3.75, 11.25)       # 30° tile edge -> 15° ring bolt grid (3.75 + 7.5k)

def build_D1_inner():
    """Inner tile, used on both the deck and the floor (built at deck level)."""
    zt = DECK_TOP
    t = lipped_tile(T_R0, R_A, 15, zt, (124.0, R_A), False, True)
    zl = zt - PT - LD / 2
    cuts = [csk(*polar(BOLT_R, a), zt, depth=PT + 2) for a in (-7.5, 7.5)]        # countersunk: flush under the tower flange
    cuts += lip_seam_holes(15, (140.0, 190.0, 280.0), zl)
    cuts += arc_lip_holes(R_A, (-7.5, 7.5), zl)
    return t - union(cuts)

def build_D2_middle(z_top=DECK_TOP, grille=True, drain=False, stand_marks=False, vent=False):
    zt = z_top
    t = lipped_tile(R_A, R_B, 15, zt, (R_A, R_B), True, True)
    zl = zt - PT - LD / 2
    cuts = lip_seam_holes(15, (370.0, 430.0), zl)
    cuts += arc_lip_holes(R_A, (-7.5, 7.5), zl, inward=False) + arc_lip_holes(R_B, OUTER4, zl)
    if grille:
        for y in (-54, -36, -18, 0, 18, 36, 54):
            s = CS.batch_hull([CS.circle(4, 24).translate((352, y)), CS.circle(4, 24).translate((436, y))])
            cuts.append(prism(s, zt - PT - 1, zt + 1))
    if drain:
        t = t + cyl(10.0, zt - PT - 32, zt - PT + 0.01, seg=64).translate((DRAIN_R, 0, 0))
        cuts += [vhole(5.3, DRAIN_R, 0, zt - PT - 40, zt + 1, seg=48), cyl(5.3, zt - 6, zt + 0.01, r2=13.0, seg=64).translate((DRAIN_R, 0, 0))]
        cuts += [vhole(M6, x, y, zt - PT - 1, zt + 1) for x, y in STAND_HOLES]
    elif stand_marks:
        cuts += [vhole(1.6, x, y, zt - 1.5, zt + 1, seg=16) for x, y in STAND_HOLES]
    if vent:                                                     # M20 membrane vent, breather canister on top
        cuts.append(vhole(VENT["hole_r"], VENT["r"], 0, zt - PT - 1, zt + 1, seg=64))
    return t - union(cuts)

DRAIN_R = 432.0
STAND_HOLES = [(360.0, -35.0), (360.0, 35.0), (395.0, -35.0), (395.0, 35.0)]
VENT = dict(az=FRONT, r=400.0, hole_r=10.25, can_r=40.0, can_h=180.0)   # breather: front of the bay, away from the drains

def build_F4_floor_outer():
    zt = FLOOR_TOP
    t = lipped_tile(R_B, R_F4, 7.5, zt, (R_B, HULL_FL_R - 5), True, False)
    zl = zt - PT - LD / 2
    cuts = lip_seam_holes(7.5, (500.0, 540.0), zl) + arc_lip_holes(R_B, (-3.75, 3.75), zl, inward=False)
    cuts += [vhole(M6, *polar(BOLT_EDGE, a), zt - PT - 1, zt + 1) for a in (-3.75, 3.75)]
    return t - union(cuts)

GUSSET_PROFILE = [(100.3, 626.0), (112.0, 626.0), (215.0, 666.0), (215.0, DECK_TOP - PT - 1.0), (124.0, DECK_TOP - PT - 1.0),
                  (124.0, 684.0), (100.3, 684.0)]

def build_D3_gusset():
    cs = CS([ccw(GUSSET_PROFILE)])
    g = cs.extrude(12.0).translate((0, 0, -6.0)).rotate((90, 0, 0)).translate((0, GUSSET_OFF, 0))
    g = g - cyl(HUB_RO + 0.3, 600, 700, seg=360)
    zl = DECK_TOP - PT - LD / 2
    cuts = [ycyl(M6, -20, 30, r, zl) for r in (140.0, 190.0)]
    for z in (640.0, 670.0):
        cuts.append(xcyl(M6, 90, 140, GUSSET_OFF, z))
        cuts.append(box(121.0, 126.5, GUSSET_OFF - 8, GUSSET_OFF + 8, z - 6.0, z + 6.0))
    return g - union(cuts)

def build_E1_din_stand():
    zb = FLOOR_TOP
    base = box(340.0, 412.0, -80.0, 80.0, zb, zb + 6.0)
    plate = box(340.0, 346.0, -80.0, 80.0, zb, zb + 225.0)
    tri = CS([ccw([(345.9, zb + 5.9), (405.0, zb + 5.9), (345.9, zb + 170.0)])])
    gus = [tri.extrude(6.0).translate((0, 0, -3.0)).rotate((90, 0, 0)).translate((0, y, 0)) for y in (-77.0, 77.0)]
    st = union([base, plate] + gus)
    cuts = [vhole(M6, x, y, zb - 1, zb + 7) for x, y in STAND_HOLES]
    for z in (zb + 130.0, zb + 165.0, zb + 200.0):
        for y in (-55.0, 55.0):
            sl = CS.batch_hull([CS.circle(2.75, 24).translate((y - 8, z)), CS.circle(2.75, 24).translate((y + 8, z))])
            cuts.append(sl.extrude(20).transform(np.array([[0, 0, 1, 333.0], [1, 0, 0, 0], [0, 1, 0, 0]], float)))
    for z in (zb + 40.0, zb + 80.0):
        cuts.append(box(339, 347, -30, -24, z, z + 12) + box(339, 347, 24, 30, z, z + 12))
    return st - union(cuts)

# ================================================================= C: rim (tube seat + belt), 24 x 15°
CAP = dict(z0=DECK_TOP, fl_r=704.0, fl_t=6.0, bolt_r=680.0, hole_r=5.0, groove=(662.0, 670.0), groove_d=4.6,
           clamp_ri=660.0, clamp_t=12.0, lip=(705.0, 709.0))      # Ø6 cord in an 8 x 4.6 groove; 48 bolts every 7.5°
CAP_BOLTS = [3.75 + 7.5 * k for k in range(48)]
RIM_R0, RW = R_B + 0.3, 5.0
BELT_IN = 666.0

def rim_profile():
    """Flat top that the capsule flange sits on, a solid seal land carrying the cord groove, a stiffening rib, and the belt box."""
    return (rect(RIM_R0, R_BELT, DECK_TOP - RW, DECK_TOP)
            + rect(RIM_R0, RIM_R0 + RW, DECK_TOP - PT - LD, DECK_TOP - RW + 0.01)
            + rect(560.0, 565.0, DECK_TOP - 28.0, DECK_TOP - RW + 0.01)
            + rect(640.0, 676.0, DECK_TOP - 12.0, DECK_TOP - RW + 0.01)
            + rect(BELT_IN, BELT_IN + RW, Z_BELT0, DECK_TOP - RW + 0.01) + rect(R_BELT - RW, R_BELT, Z_BELT0, DECK_TOP - RW + 0.01)
            + rect(BELT_IN, R_BELT, Z_BELT0, Z_BELT0 + RW))

def rim_web_profile():
    return rect(RIM_R0, R_BELT, DECK_TOP - PT - LD, DECK_TOP) + rect(BELT_IN, R_BELT, Z_BELT0, DECK_TOP - PT - LD + 0.01)

def build_C1_rim():
    body = rev_cs(rim_profile(), -8.1, 8.1) ^ prism(sector(0, 800, -7.5, 7.5), 500, 800)
    web_band = prism(edge_strips(7.5, RW) + CS.square((800, RW)).translate((0, -RW / 2)), 500, 800)
    webs = rev_cs(rim_web_profile(), -8.1, 8.1) ^ web_band ^ prism(sector(0, 800, -7.5, 7.5), 500, 800)
    bosses = union([cyl(7.0, DECK_TOP - 18.0, DECK_TOP - RW + 0.01, seg=40).translate((*polar(CAP["bolt_r"], a), 0)) for a in (-3.75, 3.75)])
    rim = body + webs + bosses
    zl = DECK_TOP - PT - LD / 2
    cuts = [radial_hole(M6, 655, 696, 590.0, a) for a in (-3.75, 3.75)]
    cuts += [radial_hole(M6, 452, 472, zl, a) for a in (-3.75, 3.75)]
    for s in (-1, 1):
        for r, z in ((520.0, 690.0), (600.0, 690.0), (678.0, 610.0)):
            cuts.append(seam_hole(M6, r, z, s * 7.5))
    cuts.append(rev_cs(rect(CAP["groove"][0], CAP["groove"][1], DECK_TOP - CAP["groove_d"], DECK_TOP + 1), -9, 9))      # O-ring cord groove
    cuts += [vhole(4.0, *polar(CAP["bolt_r"], a), DECK_TOP - 15.0, DECK_TOP + 1) for a in (-3.75, 3.75)]          # M6 heat-set inserts
    return rim - union(cuts)

CLAMP_Z0 = DECK_TOP + CAP["fl_t"] + 1.0          # 1 mm of compressed foam tape between flange and clamp ring

def build_C2_clamp():
    """Clamp ring segment (15°): presses the capsule flange onto the cord; drip lip over the flange edge."""
    prof = (rect(CAP["clamp_ri"], CAP["lip"][1], CLAMP_Z0, CLAMP_Z0 + CAP["clamp_t"])
            + rect(CAP["lip"][0], CAP["lip"][1], DECK_TOP - 6.0, CLAMP_Z0 + 0.01))
    body = rev_cs(prof, -8.1, 8.1) ^ prism(sector(0, 800, -7.5, 7.5), 600, 800)
    cuts = [vhole(3.3, *polar(CAP["bolt_r"], a), CLAMP_Z0 - 1, CLAMP_Z0 + CAP["clamp_t"] + 1) for a in (-3.75, 3.75)]
    return body - union(cuts)

# ================================================================= H: hull panels (24 x 15°), skirt, cooler
def ro(z): return sph_r(HULL_RO, z - ZC)
def ri(z): return sph_r(HULL_RI, z - ZC)

def hull_profile():
    zs = np.linspace(Z_HULL0, Z_BELT0, 100)
    pts = [(HULL_FL_R, Z_HULL0)] + [(ro(z), z) for z in zs] + [(ro(Z_BELT0), Z_LAP), (ri(Z_BELT0), Z_LAP)]
    pts += [(ri(z), z) for z in np.linspace(Z_BELT0, Z_HULLFL, 100)] + [(HULL_FL_R, Z_HULLFL)]
    return pts

def hull_web_profile():
    z0 = FLOOR_TOP + 1.0
    zs = np.linspace(z0 + 22.0, Z_BELT0, 60)
    return [(ri(z0) - 0.5, z0)] + [(ri(z) - 20, z) for z in zs] + [(ri(Z_BELT0) - 20, 605.0), (ri(Z_BELT0) + 0.5, 605.0)] + [(ri(z) + 0.5, z) for z in zs[::-1]] + [(ri(z0) + 0.5, z0)]

COOLER = dict(z=480.0, cut=110.0, pad=140.0, bolt=63.0)
COOL_IN, COOL_OUT = (130.0, 130.0, 140.0), (120.0, 120.0, 50.0)
H2_AZ = FRONT + 187.5 - 360.0       # 97.5: the hull panel facing the rear

def cooler_frame():
    zr = COOLER["z"] - ZC
    lat = math.asin(zr / HULL_RO)
    n = np.array([math.cos(lat), 0.0, math.sin(lat)])
    v = np.array([-math.sin(lat), 0.0, math.cos(lat)])
    u = np.cross(v, n)
    p0 = np.array([0.0, 0.0, ZC]) + HULL_RO * n
    T = np.eye(4); T[:3, 0], T[:3, 1], T[:3, 2], T[:3, 3] = u, v, n, p0
    return T

def in_frame(m, T):
    return m.transform(T[:3, :])

def build_H1_hull(cooler=False):
    body = rev_part(hull_profile(), -8.1, 8.1) ^ prism(sector(0, 800, -7.5, 7.5), 300, 700)
    webs = rev_part(hull_web_profile(), -8.1, 8.1) ^ prism(edge_strips(7.5, 5.0) ^ sector(0, 800, -7.5, 7.5), 300, 700)
    h = body + webs
    cuts = [radial_hole(M6, 645, 672, 590.0, a) for a in (-3.75, 3.75)]
    cuts += [vhole(M6, *polar(BOLT_EDGE, a), Z_HULL0 - 1, Z_HULLFL + 1) for a in (-3.75, 3.75)]
    for s in (-1, 1):
        for z in (430.0, 500.0, 565.0):
            cuts.append(seam_hole(M6, ri(z) - 10, z, s * 7.5))
    if cooler:
        T = cooler_frame()
        C = COOLER["cut"] / 2
        ring = (CS.square((2 * C + 1.6, 2 * C + 1.6), center=True) - CS.square((2 * C - 1.6, 2 * C - 1.6), center=True))
        cuts.append(in_frame(ring.extrude(8.0).translate((0, 0, -1.0)), T))
        for x in (-C + 6, C - 6):
            for y in (-C + 6, C - 6):
                cuts.append(in_frame(cyl(5.0, -30, 10, seg=40).translate((x, y, 0)), T))
    return h - union(cuts)

FRAME_W = -5.0 - (math.hypot(COOLER["pad"] / 2, COOLER["pad"] / 2) ** 2) / (2 * HULL_RI) - 4.0

def build_H3_cooler_frame():
    T = cooler_frame()
    P, C, B = COOLER["pad"] / 2, COOLER["cut"] / 2, COOLER["bolt"]
    f = in_frame(box(-P, P, -P, P, FRAME_W, -4.0), T) ^ M.sphere(HULL_RI - 0.3, 1440).translate((0, 0, ZC))
    f = f ^ prism(sector(0, 800, -7.5, 7.5, GAP + 5.6, GAP + 5.6), 300, 700)
    cuts = [in_frame(box(-C, C, -C, C, FRAME_W - 5, 5), T)]
    for x in (-B, B):
        for y in (-B, B):
            cuts.append(in_frame(cyl(M6, FRAME_W - 5, 5).translate((x, y, 0)), T))
    return f - union(cuts)

Z_SKIRT = 340.0

def build_H4_skirt():
    zl = Z_HULL0 - 6.0
    pts = [(HULL_FL_R, zl), (ri(zl), zl)] + [(ri(z), z) for z in np.linspace(zl, Z_SKIRT, 30)][1:]
    pts += [(ro(z), z) for z in np.linspace(Z_SKIRT, Z_HULL0, 30)] + [(HULL_FL_R, Z_HULL0)]
    sk = rev_part(pts, -8.1, 8.1) ^ prism(sector(0, 800, -7.5, 7.5), 300, 400)
    return sk - union([vhole(M6, *polar(BOLT_EDGE, a), zl - 1, Z_HULL0 + 1) for a in (-3.75, 3.75)])

# ================================================================= K: camera tower (copy of Sam's pole), P3 camera plates
FLANGE_IN = (58.0, 72.0)            # internal joint flange: opening radius, bolt circle
TIER_BOLTS = [FRONT + 30 + 60 * k for k in range(6)]
POST_BOLTS = [0.0, 45.0, 90.0, 135.0, 180.0]
POST_R, POST_RI, POST_FL, POST_BC = 45.0, 35.0, 75.0, 62.0

def internal_flange_top(z_top, face_az):
    """Internal ring flange at the top of a hex section with a 45° chamfer underneath."""
    prof = [(FLANGE_IN[0], z_top - 12), (HEX_A, z_top - 12 - (HEX_A - FLANGE_IN[0])), (HEX_A, z_top), (FLANGE_IN[0], z_top)]
    return revolve360(prof, 240) ^ prism(hexagon(HEX_A - HEX_T + 0.5, face_az), z_top - 80, z_top)

def internal_flange_bottom(z_bot, face_az):
    return prism(hexagon(HEX_A - HEX_T + 0.5, face_az) - circ(FLANGE_IN[0], 240), z_bot, z_bot + 12)

def tier_face_cuts(tier):
    cuts = []
    for az in tier["az"]:
        for dy in (-40.0, 40.0):
            for dz in (-70.0, 70.0):
                cuts.append(xcyl(4.0, HEX_A - 13, HEX_A + 1, dy, tier["z"] + dz, 24).rotate((0, 0, az)))   # M6 heat-set inserts
        cuts.append(_diamond(16, tier["z"], az, HEX_A - HEX_T - 6, HEX_A + 2))                               # cable port behind the box
    return cuts

def build_K1_tower_lower():
    z0, z1 = Z_K[0], Z_K[1]
    fa = TIER1["face"]
    ring = hexagon(HEX_A, fa) - hexagon(HEX_A - HEX_T, fa)
    t = prism(ring, z0 + 1.0, z1) + prism(annulus(80.0, FL_R), z0, z0 + FL_T) + internal_flange_top(z1, fa)   # hex walls start inside the flange
    cuts = [vhole(M6, *polar(BOLT_R, fa + 60 * k + s), z0 - 1, z0 + FL_T + 1) for k in range(6) for s in (-7.5, 7.5)]
    cuts += [vhole(M6, *polar(FLANGE_IN[1], a), z1 - 60, z1 + 1) for a in TIER_BOLTS]
    cuts += cbores(z1 - 12 - 40, z1 - 12, TIER_BOLTS, FLANGE_IN[1])
    cuts += tier_face_cuts(TIER1)
    return t - union(cuts)

def build_K2_tower_upper():
    z0, z1 = Z_K[1], Z_K[2]
    fa = TIER2["face"]
    outer = prism(hexagon(HEX_A, fa), z0, z1)
    bore = prism(hexagon(HEX_A - HEX_T, fa), z0 - 1, z1 + 1)
    t = (outer - bore) + internal_flange_bottom(z0, fa) + internal_flange_top(z1, fa)
    cuts = [vhole(M6, *polar(FLANGE_IN[1], a), z0 - 1, z0 + 13) for a in TIER_BOLTS]
    cuts += [vhole(M6, *polar(FLANGE_IN[1], a), z1 - 60, z1 + 1) for a in TIER_BOLTS]
    cuts += cbores(z1 - 12 - 40, z1 - 12, TIER_BOLTS, FLANGE_IN[1])
    cuts += tier_face_cuts(TIER2)
    return t - union(cuts)

def post_top_flange(z_top):
    """External flange at a post top with a 45° chamfer underneath."""
    return revolve360([(POST_RI, z_top - 12 - (POST_FL - POST_R)), (POST_R, z_top - 12 - (POST_FL - POST_R)), (POST_FL, z_top - 12),
                       (POST_FL, z_top), (POST_RI, z_top)], 240)

def post_bolt_cuts(z0, z1, cb=None):
    cuts = [vhole(M6, *polar(POST_BC, a), z0, z1) for a in POST_BOLTS]
    if cb:
        cuts += [vhole(7.6, *polar(POST_BC, a), cb[0], cb[1], seg=40) for a in POST_BOLTS]
    return cuts

def build_K3_ptz_seat():
    """Flat seat on top of the tower for the head-up PTZ: centring ring for its neck, cable hole, slots for a mount flange."""
    z0 = Z_K[2]
    fa = TIER2["face"]
    plate = M.batch_hull([prism(hexagon(HEX_A, fa), z0, z0 + 7), prism(hexagon(HEX_A - 5, fa), z0 + 12, z0 + 12.01)])
    ring = cyl(52.0, z0 + 11.9, z0 + 24, seg=160) - cyl(42.5, z0 + 11, z0 + 25, seg=160)
    t = plate + ring
    cuts = [cyl(30.0, z0 - 1, z0 + 13, seg=96)]
    cuts += [csk(*polar(FLANGE_IN[1], a), z0 + 12, depth=14) for a in TIER_BOLTS]
    for k in range(3):                                                        # set screws into the PTZ neck
        cuts.append(radial_hole(M5, 38, 56, z0 + 18, 30 + 120 * k, 24))
    for k in range(3):                                                        # arc slots for a pendant / ceiling flange
        a0 = 90 + 120 * k
        arc = annulus(78 - 3.6, 78 + 3.6) ^ hp(a0 - 22, 0, 1) ^ hp(a0 + 22, 0, -1)
        cuts.append(prism(arc, z0 - 1, z0 + 13))
    return t - union(cuts)

def build_P3_camera_plate(tier):
    """Adapter between a tower face and a camera's stock junction box (drill or slot to the box's own pattern)."""
    zc = tier["z"]
    pl = box(HEX_A + 0.2, HEX_A + P3_T, -BOXW / 2, BOXW / 2, zc - BOXH / 2, zc + BOXH / 2)
    cuts = []
    for dy in (-40.0, 40.0):
        for dz in (-70.0, 70.0):
            cuts.append(M.batch_hull([xcyl(M6, HEX_A + P3_T - 3.0, HEX_A + P3_T - 2.99, dy, zc + dz, 24),
                                      xcyl(6.2, HEX_A + P3_T, HEX_A + P3_T + 0.01, dy, zc + dz, 24)]))     # countersink
            cuts.append(xcyl(M6, HEX_A - 1, HEX_A + P3_T + 1, dy, zc + dz, 24))
    for dy in (-25.0, 25.0):                                                     # M5 slots + nut channels (open top and bottom)
        sl = CS.batch_hull([CS.circle(M5, 24).translate((dy, zc - 50)), CS.circle(M5, 24).translate((dy, zc + 50))])
        cuts.append(sl.extrude(P3_T + 2).transform(np.array([[0, 0, 1, HEX_A - 1], [1, 0, 0, 0], [0, 1, 0, 0]], float)))
        cuts.append(box(HEX_A - 1, HEX_A + 4.5, dy - 4.8, dy + 4.8, zc - BOXH / 2 - 1, zc + BOXH / 2 + 1))
    cuts.append(_diamond(18, zc, 0.0, HEX_A - 1, HEX_A + P3_T + 1))             # cable hole in line with the tower port
    return pl - union(cuts)

# ================================================================= bought items (render + checks)
def cam_body():
    body = along_x(rrect(114, 124, 30), 0, 300)
    shield = along_x(rrect(12, CAM_W, 5), 25, CAM_L).translate((0, 0, 63))
    rim = along_x(rrect(118, 128, 32), 285, 302)
    return union([body, shield, rim])

def cam_glass_local():
    return along_x(rrect(96, 108, 26), 301.5, 303.0)

def camera_assembly(tilt):
    """Stock junction box + neck + camera; mounting face at x = 0, box centre at z = 0."""
    boxm = along_x(rrect(BOXH, BOXW, 12), 0, BOXD)
    neck = xcyl(25, BOXD - 2, BOXD + NECK, 0, 0, 48) + M.sphere(30, 48).translate((BOXD + NECK - 8, 0, 0))
    cam = cam_body().translate((-PIVOT[0], 0, -PIVOT[1])).rotate((0, -tilt, 0)).translate((BOXD + NECK, 0, 0))
    return union([boxm, neck, cam])

def camera_glass(tilt):
    return cam_glass_local().translate((-PIVOT[0], 0, -PIVOT[1])).rotate((0, -tilt, 0)).translate((BOXD + NECK, 0, 0))

def place_tier(m, tier, az):
    return m.translate((HEX_A + P3_T + 0.2, 0, tier["z"])).rotate((0, 0, az))

def ptz_speed_dome():
    """Speed dome, hanging: top at z = 0, head below. Axis on z."""
    prof = [(0, 0), (40, 0), (40, -30), (55, -30)]
    for t in np.linspace(0, 1, 16)[1:]:
        prof.append((55 + (PTZ_D / 2 - 55) * math.sin(t * math.pi / 2), -30 - 110 * (1 - math.cos(t * math.pi / 2))))
    prof += [(PTZ_D / 2, -158), (0, -158)]
    housing = revolve360(prof, 160)
    head = (M.sphere(82, 128).translate((0, 0, -218)) ^ cyl(90, -400, -150, seg=128)) + cyl(80, -159, -150, seg=128)
    return housing + head

def ptz_window():
    return box(-32, 32, -84, -74, -250, -196) ^ M.sphere(84, 128).translate((0, 0, -218))

def a41_arm():
    wall = box(-A41["w"] / 2, A41["w"] / 2, A41_PLATE_Y - A41["t"], A41_PLATE_Y, A41["z0"], A41["z1"])
    arm = M.batch_hull([box(-26, 26, A41_PLATE_Y - A41["t"] - 1, A41_PLATE_Y - 30, A41["arm_z"][0] - 20, A41["arm_z"][1] + 10),
                        box(-22, 22, PTZ_Y + 30, PTZ_Y + 40, A41["arm_z"][0], A41["arm_z"][1])])
    elbow = cyl(38, PTZ_TOP - 0.5, A41["arm_z"][1], seg=96).translate((0, PTZ_Y, 0)) + M.sphere(38, 64).translate((0, PTZ_Y, A41["arm_z"][1] - 20))
    return union([wall, arm, elbow])

def tube_shell():
    """Bought capsule: Ø1300 x 6 tube + hemispherical top, with an outward flange at the bottom (48 x Ø10 holes)."""
    z0, ft = CAP["z0"], CAP["fl_t"]
    outer = [(CAP["fl_r"], z0), (CAP["fl_r"], z0 + ft), (R_TUBE, z0 + ft), (R_TUBE, Z_TUBE_TOP)]
    outer += [(R_TUBE * math.cos(t), Z_TUBE_TOP + R_TUBE * math.sin(t)) for t in np.linspace(0, math.pi / 2, 90)][1:]
    outer[-1] = (0.0, Z_TUBE_TOP + R_TUBE)
    inner = [(R_TIN * math.cos(t), Z_TUBE_TOP + R_TIN * math.sin(t)) for t in np.linspace(math.pi / 2, 0, 90)]
    inner[0] = (0.0, Z_TUBE_TOP + R_TIN)
    inner += [(R_TIN, z0)]
    shell = revolve360(outer + inner, 480)
    holes = union([vhole(CAP["hole_r"], *polar(CAP["bolt_r"], FRONT + a), z0 - 1, z0 + ft + 1) for a in CAP_BOLTS])
    return shell - holes

def dist_to_enclosure(v):
    """Distance from points to the capsule's inner surface (positive inside)."""
    r = np.hypot(v[:, 0], v[:, 1])
    d_cyl = R_TIN - r
    d_top = R_TIN - np.linalg.norm(v - np.array([0, 0, Z_TUBE_TOP]), axis=1)
    return np.where(v[:, 2] <= Z_TUBE_TOP, d_cyl, d_top)

EQUIP = {"switch": ((330.0, 210.0, 45.0), FRONT + 120, 330.0)}
STAND_AZ = {"dehumidifier": FRONT - 60.0, "psu": FRONT - 120.0, "dehumidifier2": FRONT + 60.0}
DEHUM = (102.0, 62.0, 140.0)

def equipment():
    out = {}
    for n, ((w, d, h), az, rc) in EQUIP.items():
        out[n] = box(rc - d / 2, rc + d / 2, -w / 2, w / 2, FLOOR_TOP + 0.5, FLOOR_TOP + 0.5 + h).rotate((0, 0, az))
    rail = box(346.1, 353.6, -72, 72, FLOOR_TOP + 165.0 - 17.5, FLOOR_TOP + 165.0 + 17.5)
    w, d, h = DEHUM
    for n in ("dehumidifier", "dehumidifier2"):
        out[n] = (rail + box(353.7, 353.7 + d, -w / 2, w / 2, FLOOR_TOP + 165.0 - 80.0, FLOOR_TOP + 165.0 - 80.0 + h)).rotate((0, 0, STAND_AZ[n]))
    out["psu"] = (rail + box(353.7, 353.7 + 100, -60, 30, FLOOR_TOP + 165.0 - 62.5, FLOOR_TOP + 165.0 + 62.5)).rotate((0, 0, STAND_AZ["psu"]))
    out["earth_bar"] = box(353.7, 353.7 + 45, 36, 66, FLOOR_TOP + 165.0 - 35, FLOOR_TOP + 165.0 + 35).rotate((0, 0, STAND_AZ["psu"]))   # common PE terminal block
    T = cooler_frame()
    inner = box(-COOL_IN[0] / 2, COOL_IN[0] / 2, -COOL_IN[1] / 2, COOL_IN[1] / 2, FRAME_W - 1.2 - COOL_IN[2], FRAME_W - 1.2)
    flange = box(-68, 68, -68, 68, FRAME_W - 1.2, FRAME_W - 0.3) + box(-53, 53, -53, 53, FRAME_W - 0.3, 8.0)
    outer = box(-COOL_OUT[0] / 2, COOL_OUT[0] / 2, -COOL_OUT[1] / 2, COOL_OUT[1] / 2, 8.0, 8.0 + COOL_OUT[2])
    out["cooler"] = in_frame(inner + flange + outer, T).rotate((0, 0, H2_AZ))
    return out

# ================================================================= assembly
def wrap_az(a):
    return (a + 360.0) % 360.0

def build_all():
    P = {}
    def add(name, geom, placements, mat, orient, note, module, installed=None):
        P[name] = dict(geom=geom, placements=placements, mat=mat, orient=orient, note=note, installed=installed,
                       module=module if isinstance(module, list) else [module] * len(placements))
    ident = lambda m: m
    rotz = lambda a: (lambda m: m.rotate((0, 0, a)))
    rotz_floor = lambda a: (lambda m: m.rotate((0, 0, a)).translate((0, 0, FLOOR_TOP - DECK_TOP)))

    add("B1_tube_lower", build_B1_tube_lower(), [ident], "charcoal", "as_is", "upright", "bay")
    add("B2_tube_upper", build_B2_tube_upper(), [ident], "charcoal", "flip", "upside down, top flange on the bed", "bay")
    add("C1_rim", build_C1_rim(), [rotz(FRONT + 15 * k) for k in range(24)], "silver", "flip", "upside down, top face on the bed", "deck")
    add("C2_clamp_ring", build_C2_clamp(), [rotz(FRONT + 7.5 + 15 * k) for k in range(24)], "silver", "flip", "upside down, top face on the bed", "dome")
    t30 = [FRONT + 30 * k for k in range(12)]
    add("D1_inner_tile", build_D1_inner(), [rotz(a) for a in t30] + [rotz_floor(a) for a in t30], "charcoal", "flip",
        "upside down, plate on the bed", ["deck"] * 12 + ["bay"] * 12)
    add("D2_deck_middle", build_D2_middle(), [rotz(a) for a in t30], "charcoal", "flip", "upside down, plate on the bed", "deck")
    add("D3_gusset", build_D3_gusset(), [rotz(s) for s in SEAMS12], "charcoal", "legflat", "flat", "deck")
    drains = [wrap_az(STAND_AZ["dehumidifier"]), 90.0, wrap_az(STAND_AZ["dehumidifier2"])]
    f2_az = [a for a in t30 if all(abs(((wrap_az(a) - d) + 180) % 360 - 180) > 1 for d in drains + [wrap_az(VENT["az"])])]
    add("F2_floor_middle", build_D2_middle(FLOOR_TOP, grille=False, stand_marks=True), [rotz(a) for a in f2_az], "charcoal", "flip",
        "upside down, plate on the bed", "bay")
    add("F5_floor_vent", build_D2_middle(FLOOR_TOP, grille=False, stand_marks=True, vent=True), [rotz(VENT["az"])], "charcoal", "flip",
        "upside down, plate on the bed", "bay")
    add("F3_floor_drain", build_D2_middle(FLOOR_TOP, grille=False, drain=True), [rotz(a) for a in drains], "charcoal", "flip",
        "upside down, plate on the bed", "bay")
    add("F4_floor_outer", build_F4_floor_outer(), [rotz(FRONT + 15 * k) for k in range(24)], "charcoal", "flip", "upside down, plate on the bed", "bay")
    h_az = [FRONT - 7.5 + 15 * k for k in range(24)]
    add("H1_hull_panel", build_H1_hull(), [rotz(a) for a in h_az if abs(((wrap_az(a) - H2_AZ) + 180) % 360 - 180) > 1], "charcoal", "as_is", "upright", "hull")
    h2 = build_H1_hull(cooler=True)
    C = COOLER["cut"] / 2
    add("H2_hull_cooler", h2, [rotz(H2_AZ)], "charcoal", "as_is", "upright", "hull",
        installed=h2 - in_frame(box(-C, C, -C, C, -40, 20), cooler_frame()))
    add("H3_cooler_frame", build_H3_cooler_frame(), [rotz(H2_AZ)], "charcoal", "frame", "flat face down", "bay")
    add("H4_skirt", build_H4_skirt(), [rotz(FRONT + 15 * k) for k in range(24)], "charcoal", "flip", "upside down, lip on the bed", "hull")
    add("E1_din_stand", build_E1_din_stand(), [rotz(STAND_AZ["dehumidifier"]), rotz(STAND_AZ["psu"]), rotz(STAND_AZ["dehumidifier2"])],
        "charcoal", "as_is", "base down", "bay")
    add("K1_tower_lower", build_K1_tower_lower(), [ident], "charcoal", "as_is", "upright", "core")
    add("K2_tower_upper", build_K2_tower_upper(), [ident], "charcoal", "as_is", "upright", "core")
    add("K3_ptz_seat", build_K3_ptz_seat(), [ident], "charcoal", "as_is", "flat", "core")
    add("P3_camera_plate_t1", build_P3_camera_plate(TIER1), [rotz(a) for a in TIER1["az"]], "charcoal", "face_up", "flat, outer face up", "core")
    add("P4_camera_plate_t2", build_P3_camera_plate(TIER2), [rotz(a) for a in TIER2["az"]], "charcoal", "face_up", "flat, outer face up", "core")
    return P

def bought():
    B = {}
    for tag, tier in (("t1", TIER1), ("t2", TIER2)):
        pls = [(lambda tr, a: (lambda m: place_tier(m, tr, a)))(tier, a) for a in tier["az"]]
        B[f"X1_camera_{tag}"] = (camera_assembly(tier["tilt"]), pls, "camwhite", "core")
        B[f"X2_glass_{tag}"] = (camera_glass(tier["tilt"]), pls, "lens", "core")
    up = lambda m: m.mirror((0, 0, 1)).translate((0, 0, PTZ_BASE))      # head-up, centred on the tower
    B["X3_ptz"] = (ptz_speed_dome(), [up], "camwhite", "core")
    B["X4_ptz_window"] = (ptz_window(), [up], "lens", "core")
    B["X5_capsule"] = (tube_shell(), [lambda m: m], "acrylic", "dome")
    for n, m in equipment().items():
        B[f"X6_{n}"] = (m, [lambda m: m], "pe" if n == "earth_bar" else "equip", "bay")
    zp = FLOOR_TOP - PT                                                       # underside of the floor plate
    vent = union([cyl(16.0, zp - 14.0, zp - 0.5, seg=48), cyl(9.5, zp - 1.0, FLOOR_TOP + 6.0, seg=40),
                  hexprism(30.0, FLOOR_TOP + 0.01, FLOOR_TOP + 6.0)]).translate((VENT["r"], 0, 0))
    can = union([cyl(VENT["can_r"], FLOOR_TOP + 6.5, FLOOR_TOP + 6.5 + VENT["can_h"] - 12, seg=96),
                 cyl(VENT["can_r"] - 4, FLOOR_TOP + 6.5 + VENT["can_h"] - 12.01, FLOOR_TOP + 6.5 + VENT["can_h"], seg=96)]).translate((VENT["r"], 0, 0))
    rz = lambda a: (lambda m: m.rotate((0, 0, a)))
    B["X12_membrane_vent"] = (vent, [rz(VENT["az"])], "conduit", "bay")
    B["X13_breather"] = (can, [rz(VENT["az"])], "gel", "bay")
    B["X8_steel_pedestal"] = (steel_pedestal(), [lambda m: m], "galv", "stand")
    B["X9_anchor"] = (anchor_stud(), [(lambda a: (lambda m: m.rotate((0, 0, a))))(a) for a in PED["anchor_az"]], "steel", "stand")
    B["X10_grout_bed"] = (grout_bed(), [lambda m: m], "grout", "stand")
    B["X11_conduit"] = (conduit(), [(lambda a: (lambda m: m.rotate((0, 0, a))))(a) for a in PED["conduit_az"]], "conduit", "stand")
    return B

SKIP_PAIRS = [{"X1_camera_t1", "X2_glass_t1"}, {"X1_camera_t2", "X2_glass_t2"}, {"X3_ptz", "X4_ptz_window"},
              {"X9_anchor", "X10_grout_bed"}, {"X6_psu", "X6_earth_bar"}]

def orient_rot(m, orient):
    if orient == "frame":
        return m.transform(np.linalg.inv(cooler_frame())[:3, :])
    if orient == "flip":
        return m.rotate((180, 0, 0))
    if orient == "legflat":
        return m.rotate((90, 0, 0))
    if orient == "face_up":
        return m.rotate((0, -90, 0))
    return m

def print_orient(m, orient):
    m = orient_rot(m, orient)
    bb = m.bounding_box()
    return m.translate((-(bb[0] + bb[3]) / 2, -(bb[1] + bb[4]) / 2, -bb[2]))

def fits(size):
    return max(size[:2]) <= BED and min(size[:2]) <= BED and size[2] <= BED

def to_arrays(m):
    mesh = m.to_mesh()
    return np.asarray(mesh.vert_properties)[:, :3].astype(np.float64), np.asarray(mesh.tri_verts).astype(np.int64)

def main():
    P = build_all()
    B = bought()
    report, placed = {}, {}
    for name, p in P.items():
        g = p["geom"]
        pm = print_orient(g, p["orient"])
        v, f = to_arrays(pm)
        tm = trimesh.Trimesh(v, f, process=True)
        tm.update_faces(tm.nondegenerate_faces()); tm.remove_unreferenced_vertices(); tm.merge_vertices()
        tm.export(os.path.join(OUT, "stl", f"{name}.stl"))
        bb = pm.bounding_box()
        size = [round(bb[3] - bb[0], 1), round(bb[4] - bb[1], 1), round(bb[5] - bb[2], 1)]
        report[name] = dict(count=len(p["placements"]), size_mm=size, fits=fits(size), volume_cm3=round(pm.volume() / 1000, 1),
                            area_cm2=round(pm.surface_area() / 100, 1), watertight=bool(tm.is_watertight),
                            bodies=len(pm.decompose()), mat=p["mat"], print=p["note"])
        print(name, report[name], flush=True)
        placed[name] = [pl(g if p["installed"] is None else p["installed"]) for pl in p["placements"]]
    for name, (m, pls, mat, mod) in B.items():
        placed[name] = [pl(m) for pl in pls]
    allp = [(n, i, m, m.bounding_box()) for n, ms in placed.items() for i, m in enumerate(ms)]
    coll = {}
    for a in range(len(allp)):
        for b in range(a + 1, len(allp)):
            A, Bb = allp[a][3], allp[b][3]
            if any(A[k] > Bb[k + 3] or Bb[k] > A[k + 3] for k in range(3)):
                continue
            pair = {allp[a][0], allp[b][0]}
            if pair in SKIP_PAIRS and (allp[a][1] == allp[b][1] or "X3_ptz" in pair or "X10_grout_bed" in pair):
                continue
            v = (allp[a][2] ^ allp[b][2]).volume()
            if v > 0.05:
                coll[f"{allp[a][0]}#{allp[a][1]} x {allp[b][0]}#{allp[b][1]}"] = round(v, 3)
    print("collisions:", coll, flush=True)
    report["_collisions"] = coll
    # ---- clearances
    clr = {}
    for tag in ("t1", "t2"):
        per = []
        for m in placed[f"X1_camera_{tag}"]:
            per.append(float(dist_to_enclosure(to_arrays(m)[0]).min()))
        clr[f"tier_{tag}_to_capsule"] = round(min(per), 1)
    for n in ("X3_ptz",):
        clr[f"{n}_to_capsule"] = round(float(min(dist_to_enclosure(to_arrays(m)[0]).min() for m in placed[n])), 1)
    ptz = placed["X3_ptz"][0]
    gaps = []
    for n in ("X1_camera_t1", "X1_camera_t2"):
        for m in placed[n]:
            gaps.append((n, ptz.min_gap(m, 200.0)))
    clr["ptz_min_gap"] = {n: round(min(g for nn, g in gaps if nn == n), 1) for n in set(nn for nn, _ in gaps)}
    t2 = np.vstack([to_arrays(m)[0] for m in placed["X1_camera_t2"]])
    clr["tier2_top_z"] = round(float(t2[:, 2].max()), 1)
    clr["ptz_bottom_z"] = round(float(ptz.bounding_box()[2]), 1)
    clr["ptz_top_z"] = round(float(ptz.bounding_box()[5]), 1)
    clr["ptz_window_z"] = round(PTZ_BASE + 218.0, 1)
    t1 = placed["X1_camera_t1"]
    clr["tier1_neighbour_gap"] = round(t1[0].min_gap(t1[1], 200.0), 1)
    t2m = placed["X1_camera_t2"]
    clr["tier2_neighbour_gap"] = round(t2m[0].min_gap(t2m[1], 200.0), 1)
    clr["z_roof"] = Z_ROOF
    clr["floor_gap_to_roof"] = round(FLOOR_TOP - PT - LD - Z_ROOF, 1)
    clr["skirt_gap_to_roof"] = round(Z_SKIRT - Z_ROOF, 1)
    clr["top_above_roof"] = round(Z_TUBE_TOP + R_TUBE - Z_ROOF, 1)
    ped = placed["X8_steel_pedestal"][0]
    clr["conduit_to_pedestal"] = round(min(c.min_gap(ped, 50.0) for c in placed["X11_conduit"]), 1)
    hull_low = min(float(m.bounding_box()[2]) for n in ("H4_skirt", "F2_floor_middle", "F4_floor_outer", "D1_inner_tile", "F3_floor_drain") for m in placed[n])
    clr["lowest_printed_above_roof"] = round(hull_low - Z_ROOF, 1)
    report["_clearance"] = clr
    print("clearance:", clr, flush=True)
    # ---- instanced export for Blender
    marker = M.cube((1.0, 2.0, 3.0)).translate((0.3, -0.7, 1.1))
    V0 = to_arrays(marker)[0]
    A0 = np.hstack([V0, np.ones((len(V0), 1))])
    def affine(fn):
        V1 = to_arrays(fn(marker))[0]
        X, *_ = np.linalg.lstsq(A0, V1, rcond=None)
        assert np.abs(A0 @ X - V1).max() < 1e-3
        Mx = np.eye(4); Mx[:3, :] = X.T
        return Mx
    SH = np.eye(4); SH[2, 3] = -Z_ROOF
    affine_w = lambda fn: SH @ affine(fn)            # world placement with the roof at z = 0
    parts_np, inst = {}, {}
    for name, p in P.items():
        g = p["geom"]
        v, f = to_arrays(g if p["installed"] is None else p["installed"])
        parts_np[f"{name}|v"] = v.astype(np.float32); parts_np[f"{name}|f"] = f.astype(np.int32)
        if p["installed"] is not None:
            v, f = to_arrays(g)
            parts_np[f"{name}|kv"] = v.astype(np.float32); parts_np[f"{name}|kf"] = f.astype(np.int32)
        R = affine(lambda m, o=p["orient"]: orient_rot(m, o))
        pb = orient_rot(g, p["orient"]).bounding_box()
        T = np.eye(4); T[:3, 3] = [-(pb[0] + pb[3]) / 2, -(pb[1] + pb[4]) / 2, -pb[2]]
        inst[name] = dict(mats=[p["mat"]], modules=p["module"], placements=[affine_w(pl).tolist() for pl in p["placements"]],
                          print=(T @ R).tolist(), size=report[name]["size_mm"], count=report[name]["count"], bought=False)
    for name, (m, pls, mat, mod) in B.items():
        v, f = to_arrays(m)
        parts_np[f"{name}|v"] = v.astype(np.float32); parts_np[f"{name}|f"] = f.astype(np.int32)
        inst[name] = dict(mats=[mat], modules=[mod] * len(pls), placements=[affine_w(pl).tolist() for pl in pls], bought=True)
    np.savez_compressed(os.path.join(OUT, "parts.npz"), **parts_np)
    json.dump(inst, open(os.path.join(OUT, "instances.json"), "w"))
    json.dump(report, open(os.path.join(OUT, "report.json"), "w"), indent=1)

if __name__ == "__main__":
    main()
