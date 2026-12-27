"""v4 (roof-mounted): mass, centre of mass above the roof, wind loads on the anchors and joints, slab load, filament estimate.
instances.json is already shifted so the roof is z = 0."""
import json, os, math
import numpy as np, trimesh

OUT = 'out_v4'
inst = json.load(open(f'{OUT}/instances.json')); parts = np.load(f'{OUT}/parts.npz')
rep = json.load(open(f'{OUT}/report.json'))
ZR = rep["_clearance"]["z_roof"]                 # model z of the roof (for the hard-coded v3 levels below)
ASA, SKIN, INFILL = 1.07, 1.4, 0.20
STEEL, ACRYLIC = 7.85, 1.19
BOUGHT_KG = {"X1_camera_t1": 1.6, "X1_camera_t2": 1.6, "X2_glass_t1": 0.0, "X2_glass_t2": 0.0, "X3_ptz": 4.0, "X4_ptz_window": 0.0,
             "X6_switch": 2.5, "X6_cooler": 4.0, "X6_dehumidifier": 0.9, "X6_dehumidifier2": 0.9, "X6_psu": 0.9,
             "X12_membrane_vent": 0.05, "X13_breather": 0.8, "X6_earth_bar": 0.2, "X9_anchor": 0.0, "X10_grout_bed": 0.0, "X11_conduit": 0.0}
# anchors, grout and conduit are part of the roof, not of the unit that the wind tries to lift

tot, mom, filament, rows = 0.0, np.zeros(3), 0.0, []
for name, d in inst.items():
    tm = trimesh.Trimesh(parts[name + '|v'].astype(float), parts[name + '|f'])
    c = tm.center_mass
    if name == "X5_capsule":
        m = tm.volume / 1000 * ACRYLIC
    elif name == "X8_steel_pedestal":
        m = tm.volume / 1000 * STEEL
    elif d.get("bought"):
        m = BOUGHT_KG[name] * 1000
    else:
        V, A = tm.volume, tm.area
        m = min(V, A * SKIN + max(0.0, V - A * SKIN) * INFILL) / 1000 * ASA
        filament += m * len(d["placements"])
    for P4 in d["placements"]:
        P4 = np.array(P4)
        tot += m; mom += m * (P4[:3, :3] @ c + P4[:3, 3])
    rows.append((name, len(d["placements"]), round(m * len(d["placements"]) / 1000, 2)))
for kg, z in ((5.5, 600.0 - ZR), (3.0, 700.0 - ZR)):          # fasteners, cables (lumped)
    tot += kg * 1000; mom += kg * 1000 * np.array([0, 0, z])
cog = mom / tot
W = tot / 1000 * 9.81
ped_kg = [r for r in rows if r[0] == "X8_steel_pedestal"][0][2]

# wind: drag areas and their centroid heights above the roof (m)
h = lambda z_model: (z_model - ZR) / 1000
areas = [(0.8, 1.3 * 0.230, h(815.0)),                                         # straight tube section (700-930)
         (0.5, math.pi * 0.65 ** 2 / 2, h(930.0 + 4 * 650.0 / (3 * math.pi))),  # round top
         (0.6, 1.38 * (718.0 - 340.0) / 1000, h((718.0 + 340.0) / 2)),          # belt + hull + skirt
         (1.2, 0.50 * 0.08, h(ZR + 40.0))]                                      # pedestal and grout
CdA = sum(cd * a for cd, a, _ in areas)
CdAh = sum(cd * a * hh for cd, a, hh in areas)

def loads(v_kmh):
    q = 0.5 * 1.225 * (v_kmh / 3.6) ** 2
    F, Mo = q * CdA, q * CdAh                                  # shear (N), overturning moment at the roof (N·m)
    # bolt groups (rigid plate, elastic distribution): n bolts on radius R -> max tension M/(n R / 2)
    anchors = Mo / (6 * 0.215 / 2) - W / 6
    spine = Mo_spine = q * sum(cd * a * (hh - h(332.0)) for cd, a, hh in areas[:3])
    spine_bolt = Mo_spine / (12 * 0.111 / 2)
    return dict(v_kmh=v_kmh, q_pa=round(q), shear_n=round(F), moment_nm=round(Mo), anchor_uplift_n=round(max(anchors, 0.0)),
                anchor_shear_n=round(F / 6), spine_joint_moment_nm=round(spine), spine_bolt_tension_n=round(spine_bolt))

# unanchored, for comparison: tipping about the plate edge, sliding on grout/concrete (mu 0.5)
edge = 0.250
v_tip = math.sqrt(W * edge / (0.5 * 1.225 * CdAh)) * 3.6
v_slide = math.sqrt(0.5 * W / (0.5 * 1.225 * CdA)) * 3.6
res = dict(mass_kg=round(tot / 1000, 1), pedestal_kg=ped_kg, printed_kg=round(filament / 1000, 1), cog_above_roof_mm=round(cog[2]),
           cog_xy_mm=cog[:2].round(0).tolist(), plate_pressure_kpa=round(W / (math.pi * 0.25 ** 2) / 1000, 1),
           unanchored_tip_kmh=round(v_tip), unanchored_slide_kmh=round(v_slide),
           loads=[loads(v) for v in (120, 160, 200)],
           filament_kg=round(filament / 1000, 1), hours_fast=round(filament / 35.0), hours_std=round(filament / 20.0), rows=rows)
json.dump(res, open(f'{OUT}/estimate.json', 'w'), indent=1)
print({k: v for k, v in res.items() if k != 'rows'})
