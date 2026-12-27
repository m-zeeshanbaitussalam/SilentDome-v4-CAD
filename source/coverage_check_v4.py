"""Detection geometry check for v4: sky coverage of the 12 bullets (pinhole, wide end), obstruction of each camera's view by the
rest of the rig (ray cast against the model; the acrylic capsule is treated as transparent), and pixels-on-target vs range."""
import json, math
import numpy as np, trimesh

OUT = "out_v4"
inst = json.load(open(f"{OUT}/instances.json")); parts = np.load(f"{OUT}/parts.npz")
H_FOV, V_FOV, H_PX = 56.8, 43.0, 2592            # datasheet, wide end
TILT = {"t1": 15.0, "t2": 45.0}

def placed(name):
    v, f = parts[name + "|v"].astype(float), parts[name + "|f"]
    out = []
    for P in inst[name]["placements"]:
        P = np.array(P)
        out.append(trimesh.Trimesh((P[:3, :3] @ v.T).T + P[:3, 3], f, process=False))
    return out

# ---- obstacles (everything opaque above the floor; capsule and glass are transparent)
skip = ("X5_capsule", "X2_glass_t1", "X2_glass_t2", "X4_ptz_window", "X8_", "X9_", "X10_", "X11_", "X12_", "X13_")
obst, labels = [], []
for n in inst:
    if n.startswith(skip):
        continue
    for i, m in enumerate(placed(n)):
        if m.bounds[1][2] < 100:            # below the floor: irrelevant to a camera looking out and up
            continue
        obst.append(m); labels.append(f"{n}#{i}")

# ---- cameras: optical centre = centre of the front glass, axis from azimuth and tilt
cams = []
for tag in ("t1", "t2"):
    for i, (g, P) in enumerate(zip(placed(f"X2_glass_{tag}"), inst[f"X2_glass_{tag}"]["placements"])):
        P = np.array(P); az = math.degrees(math.atan2(P[1, 0], P[0, 0])); t = math.radians(TILT[tag]); a = math.radians(az)
        fwd = np.array([math.cos(t) * math.cos(a), math.cos(t) * math.sin(a), math.sin(t)])
        right = np.array([math.sin(a), -math.cos(a), 0.0])
        up = np.cross(right, fwd)
        cams.append(dict(tag=tag, i=i, az=az % 360, o=g.centroid + fwd * 2.0, f=fwd, r=right, u=up, self=f"X1_camera_{tag}#{i}"))

def scene_without(label):
    ms = [m for m, l in zip(obst, labels) if l != label]
    s = trimesh.util.concatenate(ms)
    return s, trimesh.ray.ray_pyembree.RayMeshIntersector(s)

def in_view(c, d):
    """Pinhole test: is world direction d inside camera c's frame?"""
    x, y, z = d @ c["r"], d @ c["u"], d @ c["f"]
    ok = z > 1e-6
    return ok & (np.abs(np.degrees(np.arctan2(x, z))) <= H_FOV / 2) & (np.abs(np.degrees(np.arctan2(y, z))) <= V_FOV / 2)

# ---- sky grid
AZ = np.arange(0.0, 360.0, 1.0); EL = np.arange(-30.0, 90.01, 1.0)
A, E = np.meshgrid(np.radians(AZ), np.radians(EL))
D = np.stack([np.cos(E) * np.cos(A), np.cos(E) * np.sin(A), np.sin(E)], -1).reshape(-1, 3)
cover_geo = np.zeros(len(D), int); cover_clear = np.zeros(len(D), int)
per_cam = []
for c in cams:
    s, rmi = scene_without(c["self"])
    m = in_view(c, D)
    idx = np.where(m)[0]
    hit = rmi.intersects_any(np.repeat(c["o"][None], len(idx), 0), D[idx])
    cover_geo[idx] += 1
    cover_clear[idx[~hit]] += 1
    # what blocks it (per-camera frame sample)
    us, vs = np.radians(np.linspace(-H_FOV / 2, H_FOV / 2, 41)), np.radians(np.linspace(-V_FOV / 2, V_FOV / 2, 31))
    U, V = np.meshgrid(us, vs)
    dirs = (c["f"][None] + np.tan(U).reshape(-1, 1) * c["r"][None] + np.tan(V).reshape(-1, 1) * c["u"][None])
    dirs /= np.linalg.norm(dirs, axis=1)[:, None]
    loc, ri, ti = rmi.intersects_location(np.repeat(c["o"][None], len(dirs), 0), dirs, multiple_hits=False)
    frac = len(set(ri.tolist())) / len(dirs)
    per_cam.append(dict(cam=f"{c['tag']}#{c['i']}", az=round(c["az"], 1), blocked_pct=round(100 * frac, 1)))

cg, cc = cover_geo.reshape(len(EL), len(AZ)), cover_clear.reshape(len(EL), len(AZ))
bands = []
for lo, hi in ((-6, 0), (0, 10), (10, 20), (20, 30), (30, 40), (40, 50), (50, 60), (60, 66), (66, 75), (75, 90)):
    sel = (EL >= lo) & (EL < hi)
    bands.append(dict(el=f"{lo}..{hi}", geo_pct=round(100 * (cg[sel] > 0).mean(), 1), clear_pct=round(100 * (cc[sel] > 0).mean(), 1),
                      overlap_pct=round(100 * (cc[sel] > 1).mean(), 1)))
# azimuth gaps along a few elevations (clear coverage)
gaps = {}
for el in (-5, 0, 5, 10, 20, 30, 40, 50, 60, 65):
    row = cc[EL == el][0] > 0
    gaps[el] = int((~row).sum())
# pixels on target and ranges at the wide end and full zoom
pxdeg_w, pxdeg_t = H_PX / H_FOV, H_PX / 4.0
rng = lambda size_m, px, pxdeg: size_m / math.radians(px / pxdeg)
ranges = {f"{s} m target, {p} px": dict(wide_m=round(rng(s, p, pxdeg_w)), tele_m=round(rng(s, p, pxdeg_t)))
          for s in (0.35, 0.6) for p in (6, 12)}
res = dict(per_camera=per_cam, bands=bands, az_gap_deg_at_el=gaps, px_per_deg=dict(wide=round(pxdeg_w, 1), tele=round(pxdeg_t)), ranges=ranges)
json.dump(res, open(f"{OUT}/coverage_check.json", "w"), indent=1)
print(json.dumps(res, indent=1))
np.save(f"{OUT}/coverage_clear.npy", cc)
