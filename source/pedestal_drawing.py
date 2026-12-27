"""Fabrication drawing (PDF + PNG) and laser-cut DXFs for the v4 steel roof pedestal. Dimensions come from gen_v4.PED."""
import os, math, textwrap
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle, Arc, FancyArrowPatch, Polygon
import numpy as np
import ezdxf
import gen_v4 as G

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out_v4", "drawings"); os.makedirs(OUT, exist_ok=True)
P = G.PED
R_PL, T_PL = P["plate_r"], P["plate_t"]
R_PO, R_PI = P["pipe_ro"], P["pipe_ri"]
R_FO, R_FI, T_FL = G.FL_R, P["fl_ri"], P["fl_t"]
R_AN, R_BC = P["anchor_r"], G.BOLT_R
H = P["h"]; H_STUB = H - T_PL - T_FL
PORT_Z = P["port_z"] - G.Z_PED0; PORT_D = 2 * P["port_r"]
FRONT = G.FRONT
AN_AZ, FL_AZ, PORT_AZ = P["anchor_az"], G.AZ12, P["port_az"]
EARTH = (150.0, 90.0)                 # r, azimuth of the outside M10 earth stud (back, between the cable holes)
EARTH_IN = (45.0, 90.0)               # inside the stub: bonding stud for the bay's earth bar
SLOT_H, SLOT_W = P["slot_half"], P["slot_w"]
BACK_PORTS = [a for a in PORT_AZ if 0 < a < 180]; FRONT_PORTS = [a for a in PORT_AZ if a >= 180]

INK, MUT, RED = "#15181d", "#5b6270", "#b23b2e"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7.5, "lines.linewidth": 0.8})

def pol(r, a):
    return r * math.cos(math.radians(a)), r * math.sin(math.radians(a))

def dim(ax, p1, p2, off, text, vertical=False, fs=7.2):
    """Linear dimension between p1 and p2 with extension lines offset perpendicular by off."""
    (x1, y1), (x2, y2) = p1, p2
    if vertical:
        xa = x1 + off
        ax.plot([x1, xa + (2 if off > 0 else -2)], [y1, y1], color=MUT, lw=0.4)
        ax.plot([x2, xa + (2 if off > 0 else -2)], [y2, y2], color=MUT, lw=0.4)
        ax.add_patch(FancyArrowPatch((xa, y1), (xa, y2), arrowstyle="<|-|>", mutation_scale=6, color=INK, lw=0.6))
        ax.text(xa + (3 if off > 0 else -3), (y1 + y2) / 2, text, rotation=90, va="center", ha="left" if off > 0 else "right", fontsize=fs, color=INK)
    else:
        ya = y1 + off
        ax.plot([x1, x1], [y1, ya + (2 if off > 0 else -2)], color=MUT, lw=0.4)
        ax.plot([x2, x2], [y2, ya + (2 if off > 0 else -2)], color=MUT, lw=0.4)
        ax.add_patch(FancyArrowPatch((x1, ya), (x2, ya), arrowstyle="<|-|>", mutation_scale=6, color=INK, lw=0.6))
        ax.text((x1 + x2) / 2, ya + (3 if off > 0 else -3), text, ha="center", va="bottom" if off > 0 else "top", fontsize=fs, color=INK)

def leader(ax, xy, xytext, text, ha="left"):
    ax.annotate(text, xy=xy, xytext=xytext, fontsize=7.2, color=INK, ha=ha, va="center",
                arrowprops=dict(arrowstyle="-|>", color=INK, lw=0.5, mutation_scale=6, shrinkA=0, shrinkB=0))

fig = plt.figure(figsize=(11, 8.5))
# ---------------------------------------------------------------- plan
ax = fig.add_axes([0.01, 0.04, 0.56, 0.92]); ax.set_aspect("equal"); ax.axis("off")
ax.set_xlim(-430, 430); ax.set_ylim(-380, 360)
ax.add_patch(Circle((0, 0), R_PL, fill=False, color=INK, lw=1.1))
for r in (R_PO, R_PI):
    ax.add_patch(Circle((0, 0), r, fill=False, color=MUT, lw=0.6, ls=(0, (4, 3))))
ax.add_patch(Circle((0, 0), R_FO, fill=False, color=INK, lw=1.0))
ax.add_patch(Circle((0, 0), R_FI, fill=False, color=INK, lw=1.0))
for r in (R_AN, R_BC):
    ax.add_patch(Circle((0, 0), r, fill=False, color=MUT, lw=0.4, ls=(0, (10, 3, 2, 3))))
def slot_outline(r, a, half, w, n=40):
    t1 = np.linspace(a - half, a + half, n); t2 = t1[::-1]
    outer = [pol(r + w / 2, t) for t in t1]
    end1 = [(pol(r, a + half)[0] + w / 2 * math.cos(math.radians(a + half + p)), pol(r, a + half)[1] + w / 2 * math.sin(math.radians(a + half + p))) for p in np.linspace(0, 180, 12)]
    inner = [pol(r - w / 2, t) for t in t2]
    end2 = [(pol(r, a - half)[0] + w / 2 * math.cos(math.radians(a - half + 180 + p)), pol(r, a - half)[1] + w / 2 * math.sin(math.radians(a - half + 180 + p))) for p in np.linspace(0, 180, 12)]
    return outer + end1 + inner + end2
for a in AN_AZ:
    ax.add_patch(Polygon(slot_outline(R_AN, a, SLOT_H, SLOT_W), closed=True, fill=False, edgecolor=INK, lw=0.9))
for a in FL_AZ:
    ax.add_patch(Circle(pol(R_BC, a), 3.5, fill=False, color=INK, lw=0.8))
ex, ey = pol(*EARTH)
ax.add_patch(Circle((ex, ey), 5.0, color=INK))
ix, iy = pol(*EARTH_IN)
ax.add_patch(Circle((ix, iy), 5.0, color=INK))
for a in PORT_AZ:                                  # cable holes in the stub wall, shown as hidden
    x0, y0 = pol(R_PI, a); x1, y1 = pol(R_PO + 6, a)
    ax.plot([x0, x1], [y0, y1], color=RED, lw=2.2, solid_capstyle="butt")
ax.plot([-300, 300], [0, 0], color=MUT, lw=0.4, ls=(0, (10, 3, 2, 3)))
ax.plot([0, 0], [-300, 300], color=MUT, lw=0.4, ls=(0, (10, 3, 2, 3)))
ax.add_patch(FancyArrowPatch((0, -282), (0, -330), arrowstyle="-|>", mutation_scale=10, color=INK, lw=1.0))
ax.text(8, -325, "FRONT\n(cooler at the back)", fontsize=7, color=INK, va="center")
ax.add_patch(Arc((0, 0), 2 * 265, 2 * 265, theta1=FRONT, theta2=FRONT + 30, color=INK, lw=0.5))
tx, ty = pol(278, FRONT + 15); ax.text(tx, ty, "30°", fontsize=7, ha="center", va="center")
ax.add_patch(Arc((0, 0), 2 * 135, 2 * 135, theta1=FRONT, theta2=FRONT + 7.5, color=INK, lw=0.5))
tx, ty = pol(146, FRONT + 4); ax.text(tx + 8, ty - 2, "7.5°", fontsize=6.5, ha="left", va="center")
leader(ax, pol(R_AN + SLOT_W / 2, 300 + SLOT_H), (240, -300), f"6 arc slots, {SLOT_W:.0f} wide, ±{SLOT_H:.0f}°\non Ø{2 * R_AN:.0f} PCD, centres 60°\napart (two at ±30° either\nside of FRONT). The base can\nturn ±{SLOT_H:.0f}° on set anchors.")
leader(ax, pol(R_BC + 2, 337.5), (265, -165), f"12 × Ø7 on Ø{2 * R_BC:.0f} PCD, 30°\napart; one hole 7.5°\nanticlockwise from FRONT\n(seen from above), to\nmatch the printed spine")
leader(ax, pol(R_PL, 165), (-425, 205), f"Base plate\nØ{2 * R_PL:.0f} × {T_PL:.0f}")
leader(ax, pol(R_FO, 150), (-425, 300), f"Top flange Ø{2 * R_FO:.0f},\nØ{2 * R_FI:.0f} bore, {T_FL:.0f} thick")
leader(ax, pol(R_PO, 215), (-425, -250), f"Stub: DN150 pipe,\nØ168.3 × 7.1 × {H_STUB:.0f} long\n(hidden)")
leader(ax, (ex, ey), (265, 300), "M10 earth stud, welded,\nr 150 at the back\n(to the building earth)")
leader(ax, (ix, iy), (-425, -110), "M10 bonding stud inside\nthe stub, r 45 (to the\nbay's earth bar)")
leader(ax, pol(R_PO + 4, BACK_PORTS[0]), (265, 195), f"2 × Ø{PORT_D:.0f} cable holes in\nthe stub, ±15° off the back\n(mains, data), plus 1 × Ø{PORT_D:.0f}\nat the front (spare)")
ax.text(-425, 345, "PLAN (from above)", fontsize=9, weight="bold", color=INK)

# ---------------------------------------------------------------- section on the side axis
bx = fig.add_axes([0.58, 0.58, 0.40, 0.38]); bx.set_aspect("equal"); bx.axis("off")
bx.set_xlim(-300, 300); bx.set_ylim(-85, 170)
hat = dict(hatch="////", fill=False, edgecolor=INK, lw=0.8)
for s in (-1, 1):
    bx.add_patch(Rectangle((min(s * R_PI, s * R_PL), 0), abs(R_PL - R_PI), T_PL, **hat))   # plate (cut)
    bx.add_patch(Rectangle((min(s * R_PI, s * R_PO), T_PL), R_PO - R_PI, H_STUB, **hat))  # stub wall (cut)
    bx.add_patch(Rectangle((min(s * R_FI, s * R_FO), H - T_FL), R_FO - R_FI, T_FL, **hat))  # flange (cut)
    bx.plot([s * R_AN - 7 * s, s * R_AN - 7 * s], [0, T_PL], color=INK, lw=0.6)
    bx.plot([s * R_AN + 7 * s, s * R_AN + 7 * s], [0, T_PL], color=INK, lw=0.6)
bx.add_patch(Rectangle((-R_PI, 0), 2 * R_PI, T_PL, fill=False, edgecolor=INK, lw=0.8, hatch="////"))
bx.plot([0, 0], [-15, H + 20], color=MUT, lw=0.4, ls=(0, (10, 3, 2, 3)))
bx.plot([-290, 290], [-0.0, 0.0], color=INK, lw=0.4)
bx.text(0, -80, "plate sits on levelling nuts and is grouted underneath", fontsize=6.5, color=MUT, ha="center")
dim(bx, (-R_PL, 0), (R_PL, 0), -46, f"Ø{2 * R_PL:.0f}")
dim(bx, (-R_FO, H), (R_FO, H), 36, f"Ø{2 * R_FO:.0f}")
dim(bx, (-R_FI, H), (R_FI, H), 18, f"Ø{2 * R_FI:.0f}")
dim(bx, (-R_AN, 0), (R_AN, 0), -22, f"Ø{2 * R_AN:.0f} PCD (anchors)", fs=6.8)
dim(bx, (R_PL, 0), (R_PL, H), 26, f"{H:.0f}", vertical=True)
dim(bx, (R_FO, H - T_FL), (R_FO, H), 14, f"{T_FL:.0f}", vertical=True, fs=6.5)
dim(bx, (-R_PL, 0), (-R_PL, T_PL), -16, f"{T_PL:.0f}", vertical=True, fs=6.5)
dim(bx, (-R_PO, T_PL + 30), (R_PO, T_PL + 30), 0.01, "Ø168.3", fs=6.5)
bx.text(-295, 158, "SECTION THROUGH THE SIDE AXIS", fontsize=9, weight="bold", color=INK)

# ---------------------------------------------------------------- elevation from the back (cable holes)
cx = fig.add_axes([0.60, 0.385, 0.36, 0.20]); cx.set_aspect("equal"); cx.axis("off")
cx.set_xlim(-150, 150); cx.set_ylim(-55, 120)
cx.add_patch(Rectangle((-R_FO, H - T_FL), 2 * R_FO, T_FL, fill=False, edgecolor=INK, lw=0.9))
cx.add_patch(Rectangle((-R_PO, T_PL), 2 * R_PO, H_STUB, fill=False, edgecolor=INK, lw=0.9))
cx.add_patch(Rectangle((-135, 0), 270, T_PL, fill=False, edgecolor=INK, lw=0.9))
for a in BACK_PORTS:
    x = R_PO * math.cos(math.radians(a))          # seen from +Y (the back), x is left/right
    cx.add_patch(Circle((-x, PORT_Z), PORT_D / 2, fill=False, color=RED, lw=1.0))
dim(cx, (-R_PO * math.cos(math.radians(BACK_PORTS[0])), PORT_Z), (-R_PO * math.cos(math.radians(BACK_PORTS[1])), PORT_Z), -36,
    f"{2 * R_PO * math.cos(math.radians(BACK_PORTS[0])):.1f}", fs=6.5)
dim(cx, (R_PO, 0), (R_PO, PORT_Z), 50, f"{PORT_Z:.0f}", vertical=True, fs=6.5)
cx.text(-148, 112, "ELEVATION FROM THE BACK", fontsize=9, weight="bold", color=INK)
cx.text(-148, 90, f"2 × Ø{PORT_D:.0f} through the stub wall, ±15° off the back axis.\nThe spare Ø{PORT_D:.0f} at the front is at the same height.", fontsize=6.8, color=INK)

# ---------------------------------------------------------------- notes + title
nx = fig.add_axes([0.58, 0.02, 0.40, 0.355]); nx.axis("off"); nx.set_xlim(0, 1); nx.set_ylim(0, 1)
notes = ["NOTES",
         "1  Material S275JR (or S235JR). All dimensions in mm. Hole positions ±0.5.",
         "2  Top flange flat and parallel to the plate underside within 0.5 mm: the camera tower's verticality depends on it.",
         "3  6 mm fillet welds all round, inside and out, both ends of the stub; grind flush any weld under the spine.",
         "4  Hot-dip galvanise after all cutting, drilling and welding (ISO 1461); clear zinc from the holes.",
         f"5  Weight about {math.pi * (R_PL ** 2 * T_PL + (R_PO ** 2 - R_PI ** 2) * H_STUB + (R_FO ** 2 - R_FI ** 2) * T_FL) * 7.85e-6:.0f} kg. Laser-cut DXFs for the plate and flange are supplied.",
         "6  Anchors (by the installer): 6 × M12 A4 studs in injection mortar, ≥ 110 mm into the structural slab. 50 × 50 × 5 plate washers above and below the plate bridge the slots; levelling nuts underneath.",
         "7  Earth: weld both M10 studs before galvanising. Cable holes take M32 glands (multi-hole inserts for several small cables)."]
y = 0.99
for i, t in enumerate(notes):
    t = t if i == 0 else textwrap.fill(t, 84, subsequent_indent="    ")
    nx.text(0, y, t, fontsize=7.0 if i else 8.5, weight="bold" if i == 0 else "normal", color=INK, va="top", linespacing=1.2)
    y -= 0.085 if i == 0 else 0.047 * (t.count("\n") + 1) + 0.018
nx.add_patch(Rectangle((0, 0), 1, 0.14, fill=False, edgecolor=INK, lw=0.9))
nx.text(0.02, 0.095, "SILENT DOME, INC.  ·  FULL-SIZE UNIT V4  ·  ROOF PEDESTAL", fontsize=8.5, weight="bold", color=INK, va="center")
nx.text(0.02, 0.035, "Galvanised steel, 1 off  ·  scale: not to scale, work to dimensions  ·  OCT 2026", fontsize=7, color=MUT, va="center")
fig.savefig(os.path.join(OUT, "SilentDome_v4_Pedestal_Drawing.pdf"))
fig.savefig(os.path.join(OUT, "pedestal_drawing.png"), dpi=200, facecolor="white")

# ---------------------------------------------------------------- DXFs (laser cutting)
def dxf(name, outer, inner, holes, slots=()):
    doc = ezdxf.new("R2010"); doc.units = ezdxf.units.MM
    msp = doc.modelspace()
    msp.add_circle((0, 0), outer)
    if inner: msp.add_circle((0, 0), inner)
    for (x, y, r) in holes:
        msp.add_circle((x, y), r)
    for (r, a, half, w) in slots:                  # arc slot: two concentric arcs + two semicircular ends
        msp.add_arc((0, 0), r + w / 2, a - half, a + half)
        msp.add_arc((0, 0), r - w / 2, a - half, a + half)
        msp.add_arc(pol(r, a + half), w / 2, a + half, a + half + 180)
        msp.add_arc(pol(r, a - half), w / 2, a - half + 180, a - half + 360)
    msp.add_line((0, -outer - 20), (0, -outer - 60))
    msp.add_text("FRONT", dxfattribs={"height": 10}).set_placement((6, -outer - 60))
    doc.saveas(os.path.join(OUT, name))
dxf("pedestal_base_plate.dxf", R_PL, None, [], [(R_AN, a, SLOT_H, SLOT_W) for a in AN_AZ])
dxf("pedestal_top_flange.dxf", R_FO, R_FI, [(*pol(R_BC, a), 3.5) for a in FL_AZ])
print("ok", OUT)
