"""Cross-section of the capsule flange joint (through a bolt), for the guide and the capsule drawing."""
import math, os
import numpy as np, trimesh
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse, Rectangle, Polygon as MPoly
import gen_v4 as G

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out_v4", "figs")
a = G.FRONT + 3.75
d = np.array([math.cos(math.radians(a)), math.sin(math.radians(a)), 0.0])
n = np.array([-d[1], d[0], 0.0])
def tm(m):
    v, f = G.to_arrays(m); t = trimesh.Trimesh(v, f, process=True); t.merge_vertices(); return t
parts = {"rim": tm(G.build_C1_rim().rotate((0, 0, G.FRONT))), "clamp": tm(G.build_C2_clamp().rotate((0, 0, G.FRONT + 7.5))),
         "capsule": tm(G.tube_shell())}
INK, MUT = "#15181d", "#5b6270"
col = {"rim": "#c9ccd1", "clamp": "#c9ccd1", "capsule": "#bfe0ee"}
fig, ax = plt.subplots(figsize=(7.0, 4.2), dpi=220)
for k, m in parts.items():
    sec = m.section(plane_origin=n * 0.37, plane_normal=n)
    if sec is None: continue
    for ent in sec.discrete:
        pts = np.asarray(ent)
        r, z = pts @ d, pts[:, 2]
        ax.add_patch(MPoly(np.c_[r, z], closed=True, facecolor=col[k], edgecolor=INK, lw=0.7, hatch="////" if k != "capsule" else None))
zt, ft = G.DECK_TOP, G.CAP["fl_t"]
g0, g1 = G.CAP["groove"]
ax.add_patch(Ellipse(((g0 + g1) / 2, zt - G.CAP["groove_d"] / 2), 7.4, G.CAP["groove_d"], facecolor="#202020", edgecolor=INK, lw=0.6))
ax.add_patch(Rectangle((G.CAP["clamp_ri"], zt + ft), G.CAP["fl_r"] - G.CAP["clamp_ri"], 1.0, facecolor="#5a5a5a", edgecolor="none"))
br = G.CAP["bolt_r"]; zc = G.CLAMP_Z0 + G.CAP["clamp_t"]
ax.add_patch(Rectangle((br - 4.0, zt - 13.0), 8.0, 13.0, facecolor="#d4a64a", edgecolor=INK, lw=0.5))          # heat-set insert
ax.add_patch(Rectangle((br - 3.0, zc - 30.0 + 3.3 + 1.6), 6.0, 30.0 - 3.3 - 1.6 + 0.01, facecolor="#8d939b", edgecolor=INK, lw=0.5))
ax.add_patch(Rectangle((br - 6.0, zc), 12.0, 1.6, facecolor="#8d939b", edgecolor=INK, lw=0.5))
ax.add_patch(MPoly([(br - 5.2, zc + 1.6), (br + 5.2, zc + 1.6), (br + 4.0, zc + 4.9), (br - 4.0, zc + 4.9)], closed=True, facecolor="#8d939b", edgecolor=INK, lw=0.5))
def lab(xy, txt, xt, ha="left"):
    ax.annotate(txt, xy=xy, xytext=xt, fontsize=7.2, color=INK, ha=ha, va="center",
                arrowprops=dict(arrowstyle="-", color=MUT, lw=0.5))
lab((647, 760), "Acrylic capsule wall, 6 mm", (604, 765), "left")
lab((692, zt + 3), f"Capsule flange, {ft:.0f} mm, to Ø{2 * G.CAP['fl_r']:.0f}", (712, 703), "left")
lab(((g0 + g1) / 2, zt - 2.3), "Ø6 rubber cord (O-ring) in an\n8 × 4.6 mm groove: the seal", (600, 690), "left")
lab((668, zt + ft + 0.5), "EPDM foam tape, 1 mm compressed", (600, 742), "left")
lab((br, zc + 4), "M6 × 30 button head + washer, every 7.5° (48)", (690, 752), "left")
lab((br, zt - 8), "M6 heat-set insert in the rim", (712, 716), "left")
lab((700, zc - 4), "Printed clamp ring (24 segments) with drip lip", (712, 735), "left")
lab((620, zt - 3), "Rim / belt (C1)", (600, 708), "left")
ax.set_xlim(598, 760); ax.set_ylim(688, 778); ax.set_aspect("equal"); ax.axis("off")
fig.text(0.02, 0.97, "DOME-TO-RING JOINT (SECTION THROUGH A BOLT)", fontsize=8.5, weight="bold", color=INK, va="top")
fig.tight_layout(rect=(0, 0, 1, 0.93)); fig.savefig(os.path.join(OUT, "seal_section.png"), facecolor="white")
print("ok")
