"""Supplier drawing for the flanged acrylic capsule (v4): half section with dimensions, flange hole pattern, flange detail, notes."""
import os, math, textwrap
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle, Polygon, FancyArrowPatch, Arc
import gen_v4 as G

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out_v4", "drawings"); os.makedirs(OUT, exist_ok=True)
C = G.CAP
RO, T = G.R_TUBE, G.T_TUBE
H_STR = G.Z_TUBE_TOP - C["z0"]                     # straight wall, measured from the flange underside
H_TOT = H_STR + RO
FL_R, FL_T, BC, HOLE_D = C["fl_r"], C["fl_t"], C["bolt_r"], 2 * C["hole_r"]
INK, MUT, ACR = "#15181d", "#5b6270", "#cfe8f3"
import json
CAP_KG = dict((r[0], r[2]) for r in json.load(open(os.path.join(os.path.dirname(OUT), "estimate.json")))["rows"])["X5_capsule"]
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7.5})

def dim(ax, p1, p2, off, text, vertical=False, fs=7.2):
    (x1, y1), (x2, y2) = p1, p2
    if vertical:
        xa = x1 + off
        for y in (y1, y2): ax.plot([x1, xa + (8 if off > 0 else -8)], [y, y], color=MUT, lw=0.4)
        ax.add_patch(FancyArrowPatch((xa, y1), (xa, y2), arrowstyle="<|-|>", mutation_scale=6, color=INK, lw=0.6))
        ax.text(xa + (10 if off > 0 else -10), (y1 + y2) / 2, text, rotation=90, va="center", ha="left" if off > 0 else "right", fontsize=fs)
    else:
        ya = y1 + off
        for x in (x1, x2): ax.plot([x, x], [y1, ya + (8 if off > 0 else -8)], color=MUT, lw=0.4)
        ax.add_patch(FancyArrowPatch((x1, ya), (x2, ya), arrowstyle="<|-|>", mutation_scale=6, color=INK, lw=0.6))
        ax.text((x1 + x2) / 2, ya + (10 if off > 0 else -10), text, ha="center", va="bottom" if off > 0 else "top", fontsize=fs)

fig = plt.figure(figsize=(11, 8.5))
# ---------------------------------------------------------------- elevation, half section (right half cut)
ax = fig.add_axes([0.02, 0.10, 0.52, 0.84]); ax.set_aspect("equal"); ax.axis("off")
ax.set_xlim(-860, 860); ax.set_ylim(-260, 1080)
t = np.linspace(0, math.pi / 2, 120)
outer = [(-FL_R, 0), (-FL_R, FL_T), (-RO, FL_T), (-RO, H_STR)] + [(-RO * math.cos(a), H_STR + RO * math.sin(a)) for a in t]
outer += [(RO * math.cos(a), H_STR + RO * math.sin(a)) for a in t[::-1]][1:] + [(RO, H_STR), (RO, FL_T), (FL_R, FL_T), (FL_R, 0), (-FL_R, 0)]
ax.plot(*zip(*outer), color=INK, lw=1.0)                                      # outline (left half as a view)
sec = [(RO - T, 0), (FL_R, 0), (FL_R, FL_T), (RO, FL_T), (RO, H_STR)] + [(RO * math.cos(a), H_STR + RO * math.sin(a)) for a in t][1:]
sec += [((RO - T) * math.cos(a), H_STR + (RO - T) * math.sin(a)) for a in t[::-1]]
ax.add_patch(Polygon(sec, closed=True, facecolor=ACR, edgecolor=INK, lw=0.8))    # right half in section
ax.plot([0, 0], [-60, H_TOT + 60], color=MUT, lw=0.4, ls=(0, (12, 4, 2, 4)))
ax.plot([-RO, -RO], [FL_T, H_STR], color=INK, lw=0.4, ls=(0, (6, 4)))
dim(ax, (-RO, 0), (RO, 0), -70, f"Ø{2 * RO:.0f} outside")
dim(ax, (-FL_R, 0), (FL_R, 0), -150, f"Ø{2 * FL_R:.0f} flange")
dim(ax, (FL_R, 0), (FL_R, H_STR), 70, f"{H_STR:.0f}", vertical=True)
dim(ax, (FL_R, 0), (FL_R, H_TOT), 150, f"{H_TOT:.0f} overall", vertical=True)
ax.annotate(f"R{RO:.0f} outside,\nhemispherical", xy=(RO * math.cos(0.7), H_STR + RO * math.sin(0.7)), xytext=(470, 900),
            fontsize=7.2, arrowprops=dict(arrowstyle="-", color=MUT, lw=0.5))
ax.annotate(f"Wall {T:.0f} mm", xy=(RO - 3, 420), xytext=(330, 330), fontsize=7.2, arrowprops=dict(arrowstyle="-", color=MUT, lw=0.5))
ax.text(-850, 1060, "ELEVATION  (left: view · right: section)", fontsize=9, weight="bold", color=INK)
ax.text(-850, 1025, "The flange underside is the datum. It sits on a printed rim and is clamped down; it must be flat.", fontsize=7, color=MUT)

# ---------------------------------------------------------------- flange plan: hole pattern
bx = fig.add_axes([0.56, 0.47, 0.42, 0.47]); bx.set_aspect("equal"); bx.axis("off")
bx.set_xlim(-800, 800); bx.set_ylim(-800, 820)
bx.add_patch(Circle((0, 0), FL_R, fill=False, color=INK, lw=0.9))
bx.add_patch(Circle((0, 0), RO, fill=False, color=INK, lw=0.7))
bx.add_patch(Circle((0, 0), RO - T, fill=False, color=MUT, lw=0.5, ls=(0, (6, 4))))
bx.add_patch(Circle((0, 0), BC, fill=False, color=MUT, lw=0.4, ls=(0, (12, 4, 2, 4))))
for a in G.CAP_BOLTS:
    x, y = BC * math.cos(math.radians(a)), BC * math.sin(math.radians(a))
    bx.add_patch(Circle((x, y), HOLE_D / 2 * 2.2, fill=False, color=INK, lw=0.6))      # drawn enlarged for legibility
bx.plot([-760, 760], [0, 0], color=MUT, lw=0.4, ls=(0, (12, 4, 2, 4))); bx.plot([0, 0], [-760, 760], color=MUT, lw=0.4, ls=(0, (12, 4, 2, 4)))
bx.add_patch(Arc((0, 0), 2 * 560, 2 * 560, theta1=0, theta2=3.75, color=INK, lw=0.5))
bx.add_patch(Arc((0, 0), 2 * 600, 2 * 600, theta1=3.75, theta2=11.25, color=INK, lw=0.5))
bx.text(575, 18, "3.75°", fontsize=6.5); bx.text(560, 95, "7.5°", fontsize=6.5)
bx.annotate(f"{len(G.CAP_BOLTS)} × Ø{HOLE_D:.0f} through, on Ø{2 * BC:.0f} PCD,\nequally spaced 7.5° (first at 3.75°).\nHoles drawn enlarged.",
            xy=(BC * math.cos(math.radians(48.75)), BC * math.sin(math.radians(48.75))), xytext=(150, 760), fontsize=7.2,
            arrowprops=dict(arrowstyle="-", color=MUT, lw=0.5))
bx.text(-790, 790, "FLANGE PLAN (from above)", fontsize=9, weight="bold", color=INK)

# ---------------------------------------------------------------- flange detail
cx = fig.add_axes([0.58, 0.30, 0.38, 0.16]); cx.set_aspect("equal"); cx.axis("off")
cx.set_xlim(630, 740); cx.set_ylim(-12, 50)
det = [(RO - T, 0), (FL_R, 0), (FL_R, FL_T), (RO + 6, FL_T)]
det += [(RO + 6 - 6 * math.sin(a), FL_T + 6 - 6 * math.cos(a)) for a in np.linspace(0, math.pi / 2, 10)][1:]
det += [(RO, 40), (RO - T, 40)]
cx.add_patch(Polygon(det, closed=True, facecolor=ACR, edgecolor=INK, lw=0.8))
cx.add_patch(Rectangle((BC - HOLE_D / 2, 0), HOLE_D, FL_T, facecolor="white", edgecolor=INK, lw=0.6))
dim(cx, (BC - HOLE_D / 2, FL_T), (BC + HOLE_D / 2, FL_T), 7, f"Ø{HOLE_D:.0f}", fs=6.5)
dim(cx, (RO, 0), (FL_R, 0), -7, f"{FL_R - RO:.0f}", fs=6.5)
dim(cx, (FL_R, 0), (FL_R, FL_T), 6, f"{FL_T:.0f}", vertical=True, fs=6.5)
cx.text(656, 22, "corner radius\n≤ 8 mm", fontsize=6.5, color=MUT)
cx.text(631, 47, "FLANGE DETAIL (section through a hole)", fontsize=8, weight="bold", color=INK)

# ---------------------------------------------------------------- notes + title
nx = fig.add_axes([0.58, 0.02, 0.40, 0.27]); nx.axis("off"); nx.set_xlim(0, 1); nx.set_ylim(0, 1)
notes = ["NOTES",
         "1  Clear cast acrylic (PMMA), UV-stabilised, optical grade; polycarbonate acceptable. One piece, or tube and hemisphere bonded with a clear, UV-stable joint.",
         "2  Tolerances: outside diameter ±2 mm, flange flat within 1 mm, hole positions ±1 mm. No distortion or visible stress marks in the wall.",
         "3  Holes are oversize for M6 bolts so the flange can move with temperature. Drill with acrylic bits, deburr, no cracks or chips; anneal after drilling if possible.",
         f"4  Weight about {CAP_KG:.0f} kg. Protective film on both faces for delivery; ship crated, flange down."]
y = 0.99
for i, s in enumerate(notes):
    s = s if i == 0 else textwrap.fill(s, 84, subsequent_indent="    ")
    nx.text(0, y, s, fontsize=7.0 if i else 8.5, weight="bold" if i == 0 else "normal", color=INK, va="top", linespacing=1.2)
    y -= 0.11 if i == 0 else 0.06 * (s.count("\n") + 1) + 0.025
nx.add_patch(Rectangle((0, 0), 1, 0.17, fill=False, edgecolor=INK, lw=0.9))
nx.text(0.02, 0.115, "SILENT DOME, INC.  ·  FULL-SIZE UNIT V4  ·  ACRYLIC CAPSULE", fontsize=8.5, weight="bold", color=INK, va="center")
nx.text(0.02, 0.045, "1 off  ·  scale: not to scale, work to dimensions  ·  all dimensions in mm  ·  OCT 2026", fontsize=7, color=MUT, va="center")
fig.savefig(os.path.join(OUT, "SilentDome_v4_Capsule_Drawing.pdf"))
fig.savefig(os.path.join(OUT, "capsule_drawing.png"), dpi=200, facecolor="white")
print("ok", H_STR, H_TOT)
