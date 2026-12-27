import trimesh, numpy as np, json, glob, os
res = {}
for f in sorted(glob.glob('out_v4/stl/*.stl')):
    t = trimesh.load(f)
    n = t.face_normals; c = t.triangles_center; a = t.area_faces
    over = (n[:, 2] < -0.80) & (c[:, 2] > 0.3)      # > ~53° past vertical, not on the bed
    idx = np.where(over)[0]
    groups = []
    if len(idx):
        sub = t.submesh([idx], append=True)
        for comp in sub.split(only_watertight=False):
            if comp.area > 1.0:
                groups.append(dict(area_mm2=round(comp.area, 1), z=round(float(comp.bounds[:, 2].mean()), 1),
                                   span=[round(float(v), 1) for v in (comp.bounds[1] - comp.bounds[0])]))
    groups.sort(key=lambda g: -g['area_mm2'])
    bed = a[(c[:, 2] < 0.05) & (n[:, 2] < -0.99)].sum()
    ext = t.bounds[1] - t.bounds[0]
    res[os.path.basename(f)] = dict(watertight=bool(t.is_watertight), size=[round(float(x), 1) for x in ext],
                                    bed_contact_mm2=round(float(bed), 0), overhang_mm2=round(float(a[over].sum()), 1),
                                    regions=len(groups), top=groups[:5])
json.dump(res, open('out_v4/print_check.json', 'w'), indent=1)
for k, v in res.items():
    print(k, v['watertight'], v['size'], 'bed', v['bed_contact_mm2'], 'overhang', v['overhang_mm2'], v['top'][:3])
