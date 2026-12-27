"""Builds the v4 full-size build guide PDF: v3 (head-up PTZ) without legs, on a steel pedestal anchored to a flat concrete roof."""
import os, json, math
from PIL import Image
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Table, TableStyle,
                                Image as RLImage, PageBreak, KeepTogether)
import gen_v4 as G

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out_v4")
REN = os.environ.get("REN", os.path.join(OUT, "renders"))
REN3 = os.path.join(HERE, "out_v3", "renders")
FIGS = os.path.join(OUT, "figs")
TMP = os.path.join(HERE, "prevV4", "pdfimg"); os.makedirs(TMP, exist_ok=True)
rep = json.load(open(os.path.join(OUT, "report.json")))
est = json.load(open(os.path.join(OUT, "estimate.json")))
rep3 = json.load(open(os.path.join(HERE, "out_v3", "report.json")))
est3 = json.load(open(os.path.join(HERE, "out_v3", "estimate.json")))
PDF = os.path.join(OUT, "SilentDome_FullSize_v4_Build_Guide.pdf")

GOLD, INK, MUTED, RULE = colors.HexColor("#E6B23C"), colors.HexColor("#15181d"), colors.HexColor("#5b6270"), colors.HexColor("#d9dce1")
W, H = letter
M = 0.7 * inch
CW = W - 2 * M
NPAGES = int(os.environ.get("NPAGES", "10"))

def img(name, width, maxh=None, folder=REN, tag=""):
    im = Image.open(os.path.join(folder, name + ".png")).convert("RGB")
    if im.width > 1600:
        im = im.resize((1600, int(im.height * 1600 / im.width)), Image.LANCZOS)
    p = os.path.join(TMP, tag + name + ".jpg"); im.save(p, quality=88)
    ar = im.width / im.height
    h = width / ar
    if maxh and h > maxh:
        h = maxh; width = h * ar
    return RLImage(p, width=width, height=h, hAlign="LEFT")

ss = dict(
    crumb=ParagraphStyle("crumb", fontName="Courier", fontSize=8, textColor=MUTED, leading=10),
    h1=ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=25, leading=29, textColor=INK, spaceAfter=4),
    sub=ParagraphStyle("sub", fontName="Helvetica", fontSize=10.5, leading=14.5, textColor=MUTED, spaceAfter=8),
    h2=ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=13, leading=16, textColor=INK, spaceBefore=8, spaceAfter=4),
    body=ParagraphStyle("body", fontName="Helvetica", fontSize=9.2, leading=13, textColor=INK, spaceAfter=4),
    cell=ParagraphStyle("cell", fontName="Helvetica", fontSize=8.0, leading=10.2, textColor=INK),
    cellb=ParagraphStyle("cellb", fontName="Helvetica-Bold", fontSize=8.0, leading=10.2, textColor=INK),
    mono=ParagraphStyle("mono", fontName="Courier", fontSize=7.6, leading=10, textColor=INK),
    cap=ParagraphStyle("cap", fontName="Courier", fontSize=7.4, leading=9.5, textColor=MUTED, spaceBefore=2),
    step=ParagraphStyle("step", fontName="Helvetica", fontSize=8.8, leading=12.1, textColor=INK, leftIndent=14, firstLineIndent=-14, spaceAfter=2.8),
)
P = lambda t, s="body": Paragraph(t, ss[s])
dot = '<font color="#E6B23C">.</font>'

def footer(c, doc):
    c.saveState()
    c.setStrokeColor(RULE); c.setLineWidth(0.6); c.line(M, 0.55 * inch, W - M, 0.55 * inch)
    c.setFont("Courier", 7.5); c.setFillColor(MUTED)
    c.drawString(M, 0.38 * inch, "SILENT DOME, INC.  ·  FULL-SIZE UNIT V4  ·  ROOF-MOUNTED  ·  OCT 2026")
    c.drawRightString(W - M, 0.38 * inch, f"{doc.page:02d} / {NPAGES:02d}")
    c.setFillColor(GOLD); c.rect(M, H - 0.52 * inch, 0.5 * inch, 3, stroke=0, fill=1)
    c.restoreState()

def table(rows, widths, header=True, shade_col=None):
    t = Table(rows, colWidths=widths, repeatRows=1 if header else 0)
    st = [("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, -1), 0.5, RULE),
          ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
          ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3)]
    if header: st.append(("LINEBELOW", (0, 0), (-1, 0), 1.2, INK))
    if shade_col is not None: st.append(("BACKGROUND", (shade_col, 0), (shade_col, -1), colors.HexColor("#fbf4e2")))
    t.setStyle(TableStyle(st)); t.hAlign = "LEFT"
    return t

def kv(rows, w0=1.15 * inch):
    return table([[P(f"<b>{a}</b>", "cell"), P(b, "cell")] for a, b in rows], [w0, CW - w0], header=False)

def side_by_side(a, b, wa, wb, pad=10):
    t = Table([[a, b]], colWidths=[wa + pad, wb])
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                           ("RIGHTPADDING", (0, 0), (0, 0), pad), ("RIGHTPADDING", (1, 0), (1, 0), 0)]))
    t.hAlign = "LEFT"
    return t

doc = BaseDocTemplate(PDF, pagesize=letter, leftMargin=M, rightMargin=M, topMargin=0.75 * inch, bottomMargin=0.8 * inch,
                      title="Silent Dome full-size unit v4: build guide", author="Silent Dome, Inc.")
doc.addPageTemplates([PageTemplate(id="p", frames=[Frame(M, 0.8 * inch, CW, H - 1.55 * inch, id="f", leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)], onPage=footer)])
story = []

def partset(r):
    return {k: v for k, v in r.items() if not k.startswith("_")}
parts, parts3 = partset(rep), partset(rep3)
n_parts, n_parts3 = sum(v["count"] for v in parts.values()), sum(v["count"] for v in parts3.values())
n_unique = len(parts)
clr = rep["_clearance"]
ZR = clr["z_roof"]
fil = est["filament_kg"]
ender = [k for k, v in parts.items() if sorted(v["size_mm"][:2])[1] <= 220 and v["size_mm"][2] <= 250]
n_ender = sum(parts[k]["count"] for k in ender)
top = clr["top_above_roof"]
top3 = G.Z_TUBE_TOP + G.R_TUBE
straight = G.Z_TUBE_TOP - G.ZC
cap_kg = dict((r[0], r[2]) for r in est["rows"])["X5_capsule"]
win_z = clr["ptz_window_z"] - ZR
win_above = clr["ptz_window_z"] - clr["tier2_top_z"]
los_margin = clr["ptz_window_z"] - (G.R_TUBE - 84.0) * math.tan(math.radians(5)) - clr["tier2_top_z"]
L = {d["v_kmh"]: d for d in est["loads"]}
PD = G.PED
ped_h = PD["h"]
port_h = PD["port_z"] - G.Z_PED0
grout_l = math.pi * (PD["plate_r"] + 14) ** 2 * G.GROUT / 1e6

# ================================================================ page 1
story += [P("SILENT DOME  /  HARDWARE  /  FULL-SIZE UNIT V4", "crumb"), Spacer(1, 5),
          P(f"Silent Dome full-size unit, v4{dot}", "h1"),
          P(f"v3 without the legs, for a flat concrete roof. The printed stand is replaced by a galvanised steel pedestal "
            f"anchored to the slab, so the unit stands {top / 1000:.2f} m tall on the roof with a {clr['floor_gap_to_roof']:.0f} mm air gap under the bay. "
            f"{n_parts} printed parts from {n_unique} STL files; all but three (the rim C1, the new clamp ring C2 and the vent tile F5) are v3's files. "
            "The capsule is bolted down over a rubber cord seal, so it lifts off for servicing. Two dehumidifiers and a breather vent keep it dry. "
            "The PTZ stands head-up on the tower, as in v3.", "sub")]
iw = (CW - 10) / 2
story += [side_by_side(img("hero", iw), img("three_quarter", iw), iw, iw),
          P("LEFT  front view      RIGHT  three-quarter view (renders from the Blender file)", "cap"), Spacer(1, 5)]
story.append(kv([
    ("Size", f"{top / 1000:.2f} m above the roof (v3 on its legs: {top3 / 1000:.2f} m) and Ø1380 mm at the belt. The base plate is Ø500 mm."),
    ("Mounting", f"Galvanised steel pedestal, {ped_h:.0f} mm tall, on six M12 chemical anchors in the structural slab, levelled on nuts and grouted. "
                 f"The printed spine bolts to its top flange exactly as it bolted to the old stand hub."),
    ("Enclosure", f"Clear acrylic capsule, Ø1300 mm, 6 mm wall, with a flange at the bottom that a printed clamp ring bolts down onto a rubber cord seal (page 4). {straight:.0f} mm straight wall and a hemispherical top, about {cap_kg:.0f} kg."),
    ("Cameras", "As v3: two tiers of 6 on the tower, modelled at +15° and +45°. Lower-tier boxes are "
                f"{G.TIER1['z'] - ZR:.0f} mm above the roof, upper-tier {G.TIER2['z'] - ZR:.0f} mm."),
    ("PTZ", f"As v3: head-up on the K3 seat, its window {win_z:.0f} mm above the roof. Covers 5° below the horizon to the zenith."),
    ("Humidity", "Two Peltier dehumidifiers, each on its own DIN stand and drain, and one breather vent through the floor (membrane vent "
                 "under a silica-gel canister), so the capsule breathes through a single dried path."),
    ("Weight", f"About {est['mass_kg']:.0f} kg on the roof, including the {est['pedestal_kg']:.0f} kg pedestal. Centre of mass {est['cog_above_roof_mm']:.0f} mm above the roof."),
    ("Wind", f"Anchored, a {L[160]['v_kmh']} km/h gust puts about {L[160]['anchor_uplift_n'] / 1000:.1f} kN of uplift on the worst anchor; "
             f"{L[200]['anchor_uplift_n'] / 1000:.1f} kN at {L[200]['v_kmh']} km/h. Unanchored it would slide at about {est['unanchored_slide_kmh']:.0f} km/h, so never leave it unbolted."),
    ("Printing", f"About {fil:.0f} kg of ASA and {est['hours_fast']:.0f}–{est['hours_std']:.0f} printer-hours. Needs a 240 mm cube printer, such as the P1S; "
                 f"the Ender-3 V3 SEs can take {n_ender} of the {n_parts} parts."),
]))
story.append(PageBreak())

# ================================================================ page 2: roof base
story += [P("SILENT DOME  /  V4  /  ROOF BASE", "crumb"), P(f"The roof base{dot}", "h2"),
          img("base", CW, maxh=2.9 * inch),
          P("THE STEEL PEDESTAL ON ITS GROUT BED: ANCHORS IN ARC SLOTS WITH PLATE WASHERS, THE PRINTED SPINE BOLTED ON, TWO CONDUITS AT THE BACK, A SPARE CABLE HOLE AT THE FRONT", "cap")]
story.append(kv([
    ("Pedestal", f"Made by any steel fabricator, then hot-dip galvanised (ISO 1461), about {est['pedestal_kg']:.0f} kg. "
                 f"<b>Base plate</b> Ø{2 * PD['plate_r']:.0f} × {PD['plate_t']:.0f} mm with six arc slots, {PD['slot_w']:.0f} mm wide and ±{PD['slot_half']:.0f}° long, on a Ø{2 * PD['anchor_r']:.0f} circle, "
                 f"so the base can be turned ±{PD['slot_half']:.0f}° on anchors that are already set. "
                 f"<b>Stub</b> DN150 pipe (Ø168.3 × 7.1), welded both ends. <b>Top flange</b> Ø240 × {PD['fl_t']:.0f} mm ring, Ø140 bore, twelve Ø7 holes on a Ø222 circle, "
                 f"matching the spine. <b>Cable holes</b> three Ø32 in the stub, {port_h:.0f} mm up: two at the back (the cooler side) for mains and data, one spare at the front. "
                 f"<b>Earth studs</b> two M10, one outside and one inside the stub. Overall height {ped_h:.0f} mm."),
    ("Anchors", "Six M12 stainless (A4) threaded studs set in injection mortar, at least 110 mm into the <b>structural slab</b>, not into screed, "
                "tiles or insulation. Each has a levelling nut under the plate and a nut on top, with 50 × 50 × 5 plate washers both sides to bridge the slot."),
    ("Levelling", f"Roofs fall 1–2% to their drains. Set the plate level on the levelling nuts, about {G.GROUT:.0f} mm above the slab, "
                  f"then pack under it with non-shrink grout (about {grout_l:.0f} L). The tower must be truly vertical or every camera's aim is off."),
    ("Waterproofing", "Each anchor goes through the roof's waterproofing. Seal each hole and the grout bed's edge with a compatible sealant, or have the roofer "
                      "cast a small concrete plinth on the slab with the membrane dressed up its sides and anchor into that. Either way, ask the roofer, "
                      "so the roof warranty survives."),
    ("Cables", "Every cable gets in: mains and data each have their own Ø32 hole with an M32 gland (multi-hole inserts take extra small cables), and the "
               "front hole is spare. Inside, they run up the spine's 188 mm bore and out of its ports into the bay. Run them in two separate UV-stable conduits "
               "to the building's entry. Best of all, make the uplink fibre from the switch's SFP port: no copper data cable on the roof means no surge path down it."),
    ("Common earth", "One earth point: the green-yellow PE terminal block on the PSU rail in the bay. Bond to it the mains PE, the pedestal's inside stud, the PoE switch's "
                     "earth screw, the surge protectors, the PSU, the cooler and the dehumidifiers. Bond the pedestal's outside stud to the building's earth and "
                     "lightning protection. At the highest point of the building the unit is the likeliest strike point, so keep it inside a lightning rod's "
                     "protection zone (add one if the roof has none). Sizes and routes are for your electrician."),
], 1.05 * inch))
story.append(PageBreak())

# ================================================================ page 3: pedestal drawing, loads
lt = [[P(h, "cellb") for h in ("Gust", "Sideways force", "Overturning at the roof", "Worst anchor: uplift / shear", "Spine-to-pedestal bolt")]]
for v in (120, 160, 200):
    d = L[v]
    lt.append([P(f"{v} km/h", "cell"), P(f"{d['shear_n'] / 1000:.1f} kN", "cell"), P(f"{d['moment_nm'] / 1000:.2f} kN·m", "cell"),
               P(f"{d['anchor_uplift_n'] / 1000:.2f} / {d['anchor_shear_n'] / 1000:.2f} kN", "cell"), P(f"{d['spine_bolt_tension_n'] / 1000:.2f} kN", "cell")])
story += [P("SILENT DOME  /  V4  /  PEDESTAL DRAWING", "crumb"), P(f"Pedestal drawing{dot}", "h2"),
          RLImage(os.path.join(OUT, "drawings", "pedestal_drawing.png"), width=CW, height=CW * 8.5 / 11, hAlign="LEFT"),
          P("ALSO SUPPLIED AS A SEPARATE PDF, WITH DXF OUTLINES FOR LASER-CUTTING THE PLATE AND FLANGE", "cap"),
          P(f"Wind loads (estimates){dot}", "h2"), table(lt, [0.8 * inch, 1.15 * inch, 1.5 * inch, 1.9 * inch, CW - 5.35 * inch]),
          P(f"Drag coefficients 0.5–1.2 on the capsule, hull and base; the unit's own weight ({est['mass_kg']:.0f} kg) is counted against uplift. "
            f"An M12 chemical anchor in sound concrete is typically rated for several kN, so these are well inside its range. "
            f"The plate puts about {est['plate_pressure_kpa']:.0f} kPa on the slab. Have the building's engineer confirm the slab and the local design wind speed.", "cap")]
story.append(PageBreak())

# ================================================================ page 4: capsule and seal
C_ = G.CAP
story += [P("SILENT DOME  /  V4  /  CAPSULE SEAL", "crumb"), P(f"Capsule and seal{dot}", "h2"),
          P("The capsule has a flange at the bottom. It sits on the flat top of the rim, on a rubber cord in a groove, and a printed clamp ring bolts it down. "
            "Nothing is glued, so the capsule lifts off for cleaning, re-aiming or replacing a camera."),
          RLImage(os.path.join(FIGS, "seal_section.png"), width=CW * 0.86, height=CW * 0.86 * 4.2 / 7.0, hAlign="LEFT")]
story.append(kv([
    ("Capsule", f"Clear cast acrylic, Ø{2 * G.R_TUBE:.0f} × {G.T_TUBE:.0f} mm, {straight:.0f} mm straight and a hemispherical top, with a Ø{2 * C_['fl_r']:.0f} × {C_['fl_t']:.0f} mm "
                f"flange drilled with {len(G.CAP_BOLTS)} × Ø{2 * C_['hole_r']:.0f} holes on a Ø{2 * C_['bolt_r']:.0f} circle. About {cap_kg:.0f} kg. Order it to the capsule drawing "
                "(drawings/SilentDome_v4_Capsule_Drawing.pdf). The holes are oversize so the acrylic can move with temperature."),
    ("Seal", f"A Ø6 mm rubber cord (EPDM or silicone, 60–70 Shore A) in an {C_['groove'][1] - C_['groove'][0]:.0f} × {C_['groove_d']:.1f} mm groove in the rim, "
             "inside the bolt circle, so water that gets past the clamp ring never reaches the inside. Best as an endless O-ring, about 1326 mm inside diameter; "
             "a cut cord with its ends bonded also works. A different cord size changes the groove: width about 1.3 × the cord, depth about 0.77 × the cord."),
    ("Clamp ring", f"24 printed segments (C2), staggered over the rim joints, with {len(G.CAP_BOLTS)} × M6 × 30 button heads and washers into heat-set inserts in the rim. "
                   "A strip of EPDM foam tape on top of the flange spreads the load. A drip lip covers the flange edge."),
    ("Tightening", "Tighten evenly in a criss-cross order until the flange sits flat on the rim, about 2–3 N·m. Acrylic cracks if forced; don't use an impact driver."),
    ("Taking it off", "Undo the 48 bolts, lift off the clamp segments, then lift the capsule straight up with three or four people on a calm day. "
                      "Check the cord and replace it if it has taken a set."),
], 1.05 * inch))
story.append(PageBreak())

# ================================================================ page 3: tower, coverage
story += [P("SILENT DOME  /  V4  /  CAMERA TOWER", "crumb"), P(f"The camera tower{dot}", "h2"),
          img("core_close", CW, maxh=3.0 * inch), P("CAPSULE REMOVED: BULLETS ON THEIR STOCK JUNCTION BOXES, TWO TIERS; THE PTZ STANDS HEAD-UP ON THE SEAT", "cap")]
story.append(kv([
    ("Tower", "As v3: a hollow hex, 200 mm across the flats. K1 carries the lower tier and K2 the upper tier, turned 30° from K1. "
              "Each junction box bolts to a printed adapter plate, which screws into heat-set inserts in the tower face. "
              "Cables run through a port behind each box, down the tower and spine, to the bay."),
    ("PTZ seat (K3)", "A flat 24 mm plate on K2's top flange. The PTZ's top neck (modelled Ø80 mm) drops into a Ø85 centring ring held by three M5 "
                      "nylon-tipped set screws in heat-set inserts; its cable goes down a Ø60 hole into the tower. Three arc slots on a Ø156 circle "
                      "take an optional adapter flange."),
    ("Clearances", f"Lower tier to capsule {clr['tier_t1_to_capsule']:.0f} mm, upper tier {clr['tier_t2_to_capsule']:.0f} mm, PTZ {clr['X3_ptz_to_capsule']:.0f} mm. "
                   f"PTZ to the nearest camera {clr['ptz_min_gap']['X1_camera_t2']:.0f} mm. Junction boxes in a tier {clr['tier1_neighbour_gap']:.0f} mm apart. "
                   f"Lowest printed part {clr['lowest_printed_above_roof']:.0f} mm above the roof. No collisions between any parts."),
], 1.0 * inch))
story += [P(f"Sky coverage{dot}", "h2"),
          P("From the datasheets at the widest zoom: each bullet sees 56.8° × 43°, and the PTZ tilts from −5° to 90°. "
            "On the highest point of the roof nothing nearby blocks the horizon, which is what the lower tier needs.")]
story.append(table([[P(h, "cellb") for h in ("Aim", "Lower tier", "Upper tier", "Elevation covered all round")],
                    [P("As on Sam's rig now", "cell"), P("level", "cell"), P("about +15°", "cell"), P("about −21° to +36°: the horizon band", "cell")],
                    [P("As modelled (sky)", "cell"), P("+15°", "cell"), P("+45°", "cell"), P("about −6° to +66°; only a cone of about 24° overhead is open", "cell")]],
                   [1.5 * inch, 0.9 * inch, 0.9 * inch, CW - 3.3 * inch]))
story.append(P(f"<b>PTZ.</b> Head-up, it covers from 5° below the horizon to the zenith, including the open cone above the bullets. "
               f"Its window is {win_above:.0f} mm above the upper-tier cameras, so even looking 5° down its line of sight clears them by about "
               f"{los_margin:.0f} mm at the capsule wall.", "body"))
story.append(PageBreak())

# ================================================================ page 4: bay, heat
story += [P("SILENT DOME  /  V4  /  EQUIPMENT BAY", "crumb"), P(f"Equipment bay{dot}", "h2"),
          img("bay", CW, maxh=2.9 * inch), P("CUTAWAY FROM THE FRONT: BOTH DEHUMIDIFIERS ON THEIR DIN STANDS, THE BREATHER CANISTER (ORANGE) ON THE VENT TILE; THE COOLER SITS ON THE REAR PANEL", "cap")]
story.append(kv([
    ("PoE switch", "13 PoE+ ports: 12 × 17.5 W plus 27 W for the PTZ, so 237 W at most. Get a 16-port 802.3at switch with at least 240 W of PoE "
                   "(300 W recommended) and an SFP uplink. It lies on the floor."),
    ("Cooler", "Fits through the rear hull panel (H2), with the printed frame (H3) giving a flat 140 mm face. Cut the 110 × 110 mm window to suit your unit. "
               "On the roof its outside fan is only about 0.2 m above the slab, so check it draws air from the side, not from the hot roof surface."),
    ("Dehumidifiers", "Two of the Peltier cabinet units you sent, front-left and front-right, each on a 35 mm DIN rail on its own printed stand (E1) "
                      "over its own drain tile (F3). One can handle the moisture; the second means a failure doesn't fog the dome and blind the cameras. "
                      "The listing gives no size or power; typical units are 102 × 140 × 62 mm and 40–60 W, with an OD 10 mm drain hose."),
    ("Breathing", "The enclosure holds about 1.2 m<super>3</super> of air. A 30–40 °C swing between day and night makes it expand and contract by about 12%, some 140 L "
                  "each way. Sealed tight, that would push up on the capsule with about 1.5 t; leaking through gaps, it would pull in humid air every night. "
                  "So it breathes through one path: an M20 membrane vent in the vent tile (F5) at the front, under a silica-gel canister that dries the incoming air. "
                  "Seal everything else, including the cable glands. Dry or replace the gel when it changes colour, roughly monthly in humid weather."),
    ("Drains", f"Three drain tiles: one under each dehumidifier and one beside the cooler. They empty into the {clr['floor_gap_to_roof']:.0f} mm gap under the bay. "
               "Fit a one-way (duckbill) valve on each hose so the drains don't let air in, and run the hoses toward the roof's fall."),
], 1.05 * inch))
story += [P(f"Heat: still the design limit{dot}", "h2"),
          P("The cameras are rated to 60 °C. The electronics give off up to about 300 W at night with IR on, plus roughly 100 W for the two dehumidifiers. In direct sun, the clear capsule lets in more than 1 kW "
            "at midday, because its top is about 1.3 m<super>2</super> facing the sky. A bare concrete roof in the Gulf reaches 60–70 °C, so the air gap under the bay matters: "
            "keep it clear. <b>A through-wall thermoelectric cooler (100–300 W) is only enough in shade or a mild climate.</b> On a sunny roof, plan on a shade canopy "
            "over the capsule (it must not block the cameras' view), an external compressor air conditioner of about 1 kW, or both. These are estimates: "
            "log temperatures on site, including one next to the PTZ under the top, before relying on it.")]
story.append(PageBreak())

# ================================================================ page 5: parts
story += [P("SILENT DOME  /  V4  /  PRINTED PARTS", "crumb"), P(f"Printed parts{dot}", "h2")]
desc = {
    "B1_tube_lower": ("Spine tube, lower", "Black", "Upright"), "B2_tube_upper": ("Spine tube, upper", "Black", "Upside down"),
    "C1_rim": ("Rim / belt segment", "Grey", "Upside down"), "D1_inner_tile": ("Inner tile (deck + floor)", "Black", "Upside down"),
    "D2_deck_middle": ("Deck tile, grille", "Black", "Upside down"), "D3_gusset": ("Deck root gusset", "Black", "Flat"),
    "E1_din_stand": ("DIN-rail stand", "Black", "Base down"), "F2_floor_middle": ("Floor tile, middle", "Black", "Upside down"),
    "F3_floor_drain": ("Floor tile with drain", "Black", "Upside down"), "F4_floor_outer": ("Floor tile, outer", "Black", "Upside down"),
    "H1_hull_panel": ("Hull panel", "Black", "Upright"), "H2_hull_cooler": ("Hull panel, cooler", "Black", "Upright"),
    "H3_cooler_frame": ("Cooler frame", "Black", "Flat face down"), "H4_skirt": ("Skirt segment", "Black", "Upside down"),
    "K1_tower_lower": ("Tower, lower tier", "Black", "Upright"), "K2_tower_upper": ("Tower, upper tier", "Black", "Upright"),
    "K3_ptz_seat": ("PTZ seat", "Black", "Flat"), "P3_camera_plate_t1": ("Camera plate, lower", "Black", "Flat"),
    "P4_camera_plate_t2": ("Camera plate, upper", "Black", "Flat"), "F5_floor_vent": ("Floor tile with vent hole", "Black", "Upside down"), "C2_clamp_ring": ("Capsule clamp ring", "Grey", "Upside down"),
}
rows = [[P(h, "cellb") for h in ("File", "Part", "Qty", "Size (mm)", "ASA", "Prints", "Ender")]]
for k, v in sorted(parts.items()):
    s = v["size_mm"]; d = desc[k]
    rows.append([P(f"{k}.stl", "mono"), P(d[0], "cell"), P(str(v["count"]), "cell"), P(f"{s[0]:.0f} × {s[1]:.0f} × {s[2]:.0f}", "cell"),
                 P(d[1], "cell"), P(d[2], "cell"), P("yes" if k in ender else "", "cell")])
rows.append([P("", "mono"), P("<b>Total</b>", "cell"), P(f"<b>{n_parts}</b>", "cell"), P("", "cell"), P("", "cell"), P("", "cell"), P("", "cell")])
story.append(table(rows, [1.55 * inch, 1.6 * inch, 0.35 * inch, 1.0 * inch, 0.45 * inch, 1.0 * inch, CW - 5.95 * inch]))
story.append(P("Every STL is one watertight solid, oriented for the bed. All except C1, C2 and F5 are byte-identical to the same files in v3. No supports are needed; the only unsupported "
               "spans are short bridges over nut channels, counterbores, slot ends and the seat's three insert holes (25 mm at most). "
               "If you already printed v3's stand (A1–A4), it isn't used here.", "cap"))
story += [Spacer(1, 3), img("kit", CW, maxh=2.7 * inch), P("ONE OF EACH PRINTED PART AS IT SITS ON THE BED, WITH QUANTITIES", "cap")]
story.append(PageBreak())

# ================================================================ page 6: materials
story += [P("SILENT DOME  /  V4  /  MATERIALS", "crumb"), P(f"Printing{dot}", "h2")]
for t in [
    "<b>ASA throughout.</b> A clear enclosure in the sun runs well past PLA's softening point, and PETG creeps under load when hot. ASA handles heat and UV. "
    "It needs an enclosed printer such as the P1S. Use grey for the belt/rim and matte black for everything else; black inside cuts reflections.",
    "<b>Settings.</b> 0.4 or 0.6 mm nozzle, 0.24–0.28 mm layers, 4 walls, 5 top and bottom layers, 20% gyroid. For the load-carrying parts "
    "(B1, B2, D3, K1–K3) use 6 walls and 35% infill. Use a 5 mm brim on tiles, rim segments and hull panels. Fit 48 M6 heat-set inserts in the tower faces "
    "and three M5 inserts in the seat ring with a soldering iron after printing.",
    f"<b>Quantity.</b> About {fil:.0f} kg of filament and {est['hours_fast']:.0f}–{est['hours_std']:.0f} printer-hours: roughly three weeks on four printers.",
]:
    story.append(P(t))
story += [P(f"Bought parts{dot}", "h2")]
bom = [[P(h, "cellb") for h in ("Item", "Qty", "Spec / notes")],
       [P("Steel pedestal", "cell"), P("1", "cell"), P("Fabricated and hot-dip galvanised to the pedestal drawing (page 3). DXF outlines for laser-cutting the plate (with its arc slots) and flange are in drawings/.", "cell")],
       [P("Anchors", "cell"), P("6", "cell"), P("M12 A4 stainless threaded studs, about 170 mm long (longer through any screed), injection mortar for concrete, 12 nuts and 12 plate washers 50 × 50 × 5. "
                                                "Let the installer pick the system to suit the slab.", "cell")],
       [P("Grout", "cell"), P("1 bag", "cell"), P(f"Non-shrink cementitious grout, about {grout_l:.0f} L.", "cell")],
       [P("Acrylic capsule", "cell"), P("1", "cell"), P(f"Flanged, to the capsule drawing: Ø1300 × 6 mm clear cast acrylic (or polycarbonate), {straight:.0f} mm straight plus a hemispherical top, "
                                                        f"Ø{2 * G.CAP['fl_r']:.0f} flange with 48 × Ø10 holes. UV-stabilised, about {cap_kg:.0f} kg.", "cell")],
       [P("PoE+ switch", "cell"), P("1", "cell"), P("16-port 802.3at, ≥ 240 W PoE (300 W recommended), SFP uplink.", "cell")],
       [P("Cooler, dehumidifiers", "cell"), P("1 + 2", "cell"), P("Through-wall enclosure cooler (window ≤ 110 × 110 mm); two Peltier DIN-clip cabinet dehumidifiers like the one from your link.", "cell")],
       [P("Breather", "cell"), P("1 set", "cell"), P("M20 IP68 membrane vent with locknut, a colour-indicating silica-gel canister (about Ø80 × 180 mm) to thread onto it, three duckbill valves for the drains.", "cell")],
       [P("DIN rail + PSU", "cell"), P("3 + 1", "cell"), P("35 mm rail, 3 × 144 mm; DIN PSU only if the cooler or dehumidifier needs 12/24 V.", "cell")],
       [P("Conduit, glands", "cell"), P("2 runs", "cell"), P("UV-stable 20 mm conduit for mains and network (kept separate), two glands for the Ø32 holes, saddles to fix it to the roof.", "cell")],
       [P("Protection", "cell"), P("—", "cell"), P("PE (earth) terminal block on the PSU rail; surge protectors for mains and any copper uplink; earth conductors; a lightning rod if the roof has none.", "cell")],
       [P("Patch cables", "cell"), P("13", "cell"), P("Cat6 outdoor-rated: 2 m for the lower tier, 2.5 m for the upper tier and PTZ, plus the uplink run.", "cell")],
       [P("Sealing", "cell"), P("—", "cell"), P("Ø6 rubber O-ring cord for the capsule, about 4.2 m (EPDM or silicone; endless or bonded). 3 × 10 mm EPDM foam tape for about 35 m of seams and the flange top. Roof sealant for the anchors.", "cell")]]
story.append(table(bom, [1.15 * inch, 0.5 * inch, CW - 1.65 * inch]))
story += [P(f"Fasteners (stainless A2, or A4 near the coast){dot}", "h2")]
fast = [[P(h, "cellb") for h in ("Fastener", "Qty", "Used for")],
        [P("M6 × 20", "mono"), P("432", "cell"), P("Tile, rim and hull seams; ring joints; deck to rim", "cell")],
        [P("M6 × 30", "mono"), P("24", "cell"), P("Gussets to spine", "cell")],
        [P("M6 × 35", "mono"), P("42", "cell"), P("Spine to steel pedestal (12), gusset seams, tower joint K1–K2", "cell")],
        [P("M6 × 40 / × 45", "mono"), P("64 / 12", "cell"), P("Spine joint, floor-hull-skirt stack, cooler / tower base", "cell")],
        [P("M6 × 40 / × 30 button head", "mono"), P("48 / 48", "cell"), P("Belt to hull (visible) / clamp ring to rim, with washers", "cell")],
        [P("M6 countersunk × 20 / × 30 / × 35", "mono"), P("48 / 12 / 30", "cell"), P("Camera plates into the tower inserts / deck centre / floor centre and PTZ seat to K2", "cell")],
        [P("M6 × 25", "mono"), P("12 (+3)", "cell"), P("DIN stands (plus 3 for a PTZ adapter flange, if used)", "cell")],
        [P("M6 nyloc nut + washers", "cell"), P("676 + 1390", "cell"), P("Large washers (DIN 9021) on plastic faces; plain DIN 125 washers inside the tower's Ø15 counterbores and on the steel flange", "cell")],
        [P("Heat-set inserts M6 / M5", "cell"), P("96 / 3", "cell"), P("Tower faces (48) and rim tops (48) / PTZ seat ring, with 3 nylon-tipped M5 × 16 set screws", "cell")],
        [P("M5 × 16 + nut", "mono"), P("48 + 6", "cell"), P("Junction boxes to camera plates and DIN rails", "cell")]]
story.append(table(fast, [1.9 * inch, 0.9 * inch, CW - 2.8 * inch]))
story.append(PageBreak())

# ================================================================ page 7: assembly
story += [P("SILENT DOME  /  V4  /  ASSEMBLY", "crumb"), P(f"Assembly{dot}", "h2")]
steps = [
    "<b>1  Roof base.</b> With the building's engineer's OK, mark the spot and scan the slab for rebar and tendons. Drill and set the six anchor studs. "
    "Run a levelling nut and plate washer down each stud, drop the pedestal on, turn it in its slots so the cable holes face the back, and level the top flange both ways. "
    "Fit the top washers and nuts. Grout under the plate, seal the anchors and the grout edge, and bond the outside earth stud. Lay the conduits and pull the cables into the stub.",
    "<b>2  Spine and floor.</b> Feed the cables up through B1 and bolt B1 onto the pedestal flange (12 × M6 × 35, nuts under the steel flange). Bolt B2 to B1. "
    "Put 12 inner tiles (D1) on B1's floor flange, then the middle ring (8 × F2, 3 × F3 drain tiles at the back and front-left and front-right, and the F5 vent tile at the front) and the outer ring (24 × F4). Tape every seam.",
    "<b>3  Hull and skirt.</b> Stand the 23 hull panels and the cooler panel (H2 at the back, over the conduits) on the floor ring, tape and bolt the seams, "
    "then bolt floor, hull flange and skirt (H4) together through the 48 edge holes.",
    "<b>4  Bay.</b> Cut the cooler window, fit the cooler with the H3 frame. Fit the three DIN stands, switch, both dehumidifiers and the PSU, bring the cables out of B1's ports "
    "and connect them. Screw the membrane vent into the F5 tile and the breather canister onto it. Route the drain hoses, each with its duckbill valve, toward the roof's fall.",
    "<b>5  Deck and rim.</b> Fit two M6 heat-set inserts in the top of each rim segment first. Gussets (D3) inside B2, then 12 inner tiles (D1) on B2's flange and 12 grille tiles (D2). Lower the 24 rim segments so the belt slides "
    "over the hull's top lap; bolt them to each other, to the D2 lips and through the belt into the hull.",
    "<b>6  Tower, on the ground.</b> Fit the heat-set inserts. Bolt the seat (K3) onto K2 (6 × M6 countersunk × 35), then K2 onto K1 (6 × M6 × 35). "
    "Carry it up and bolt it to the deck centre (12 × M6 × 45).",
    "<b>7  Cameras.</b> Screw the 12 camera plates to the tower, bolt each junction box to its plate, feed its cable through and aim: lower tier about +15°, upper about +45°.",
    "<b>8  PTZ.</b> Cable down through the seat first, then stand the PTZ in the ring with its pan zero to the front and tighten the set screws. Set Image Rotation to 180°.",
    "<b>9  Test, then close.</b> Check all 13 streams, the cooler, the dehumidifiers and the earth bonds, and water-test the hull. On a calm day, press the O-ring cord into the rim groove, "
    "stick foam tape on top of the capsule flange, lower the capsule with three or four people so its holes sit over the inserts, and bolt down the 24 clamp segments (page 4).",
]
story += [P(s, "step") for s in steps]
story += [Spacer(1, 3), side_by_side(img("exploded", 2.0 * inch), P(
    f"<b>Getting it up there.</b> Nothing has to go up assembled. The heaviest pieces are the pedestal ({est['pedestal_kg']:.0f} kg), the capsule ({cap_kg:.0f} kg, Ø1.3 m, "
    "awkward rather than heavy) and the tower with its cameras. Check the capsule fits the roof access before ordering it; if it doesn't, it goes up by crane or rope "
    "from outside. Work behind the parapet or with fall protection."
    "<br/><br/><b>Wind while working.</b> Don't handle the capsule in more than a light breeze; at 1.3 m across it catches wind like a sail."
    "<br/><br/><b>Plastic creep.</b> Re-tighten every printed joint after the first week and after the first hot spell, and check the anchor nuts once a year.", "body"),
    2.0 * inch, CW - 2.0 * inch - 10)]
story.append(P("LEFT  the six modules, exploded, above the pedestal", "cap"))
story.append(PageBreak())

# ================================================================ page 8: open items
story += [P("SILENT DOME  /  V4  /  OPEN ITEMS", "crumb"), P(f"Before drilling the roof{dot}", "h2")]
story.append(kv([
    ("Slab", "Thickness, concrete grade, and whether it is post-tensioned. Many Gulf buildings use post-tensioned slabs, and cutting a tendon is dangerous and "
             "costly, so scan before drilling. If drilling is not allowed, the alternative is a ballasted steel frame (not modelled yet)."),
    ("Build-up", "What sits on the slab (screed, insulation, tiles, membrane) and how thick it is. The anchors must reach the structural slab."),
    ("Design wind", "The local design gust for the building's height and exposure, so the anchors can be checked against it rather than the estimates on page 3."),
    ("Lightning", "Whether the roof already has a lightning protection system, and where its rods and down conductors are."),
    ("Access", "How the capsule gets up (stairs, hatch or crane), and whether there is safe standing room around the unit."),
], 1.05 * inch))
story += [P(f"Still open from v3{dot}", "h2")]
story.append(kv([
    ("PTZ head-up", "Sam's bench test: picture and on-screen text upright, controls the right way, tilt reaching the zenith, presets holding over a 24–48 hour patrol, "
                    "night IR, and Milesight's written OK on head-up use and the warranty."),
    ("Measure", "Junction box face, depth and hole pattern (modelled 110 × 170 × 90 mm); box face to camera (45 mm) and the pivot; the PTZ's top neck "
                "(modelled Ø80) and connector type."),
    ("Heat", "The biggest open item; see page 6."),
    ("IR glare", "Built-in IR will bounce off the inside of the capsule at night. Turn it off and light from outside, or fit black foam collars from each hood to the acrylic."),
    ("Dehumidifiers", "Size, power and drain of the model you pick (the five in Sam's video are all this type). The stands take units up to 148 mm wide."),
    ("Seal cord", "The diameter of the cord David found. The rim groove is sized for a Ø6 cord; a different cord means resizing the groove before printing C1."),
    ("Capsule", "Specify the outside diameter to ±2 mm; the groove is 18 mm wide for the 6 mm wall plus sealant."),
], 1.05 * inch))
story += [P(f"Files{dot}", "h2")]
files = [("stl/", f"The {n_unique} print-ready parts (quantities are in the parts table)."),
         ("SilentDome_FullSize_v4.blend", "Blender file in millimetres with the roof at z = 0: printed parts by module, cameras, PTZ, capsule, bay equipment, "
                                         "and the steel pedestal, anchors, grout and conduits. <b>Print Kit</b> holds one of each STL in print orientation."),
         ("drawings/", "Pedestal and capsule drawings (PDF) for the steel shop and the acrylic supplier, and DXF outlines for the base plate and top flange."),
         ("renders/", "Preview images."),
         ("source/", "The generator (<font name='Courier'>gen_v4.py</font>), checks and load estimate. Pedestal height and anchor layout are set at the top (PED).")]
story.append(table([[P(a, "mono"), P(b, "cell")] for a, b in files], [1.9 * inch, CW - 1.9 * inch], header=False))
story += [P(f"References{dot}", "h2"),
          P("Milesight AI 12X Pro Bullet Plus datasheet: 320 × 134 × 126 mm, 1.6 kg, 17.5 W PoE+, FoV H56.8° × V43° (wide), bracket tilt 0–90°. "
            "resource.milesight.com/milesight/security/document/datasheet/ipc/series-g1/milesight-ai-4x-12x-pro-bullet-plus-network-camera-ndaa-g1-datasheet-en.pdf", "cap"),
          P("MS-C5341-X25PE: Φ205 × 308 mm, 4 kg, 27 W max, tilt −5° to 90°. a2zsecuritycameras.com/milesight-ms-c5341-x25pe-5mp-ai-25x-ir-ptz-ip-camera/", "cap")]
doc.build(story)
print("pdf ok", PDF)
