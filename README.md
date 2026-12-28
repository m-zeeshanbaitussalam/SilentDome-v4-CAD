# SilentDome-v4-CAD

<p align="center"><img src="assets/social_preview.png" alt="SilentDome-v4-CAD banner" width="100%" /></p>

[![CI](https://github.com/m-zeeshanbaitussalam/SilentDome-v4-CAD/actions/workflows/ci.yml/badge.svg)](https://github.com/m-zeeshanbaitussalam/SilentDome-v4-CAD/actions/workflows/ci.yml)
[![Pipeline: 12 Scripts](https://img.shields.io/badge/CAD--as--Code-12%20Python%20Scripts-0ea5e9)](source/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

**Full CAD-as-Code, Blender assembly, stability analysis, DXF fabrication drawing, and PDF build-guide generator** for a full-size rooftop multi-sensor security dome (`12` bullet cameras + head-up PTZ inside a flanged **Ø1300 mm acrylic capsule** on a bolted steel pedestal).

<p align="center">
  <img src="renders/hero.png" alt="SilentDome v4 hero render" width="46%" />
  <img src="renders/exploded.png" alt="SilentDome v4 exploded view" width="46%" />
</p>
<p align="center">
  <img src="renders/kit.png" alt="SilentDome v4 kit layout" width="46%" />
  <img src="renders/marketing_rooftop.jpg" alt="Rooftop installation concept" width="46%" />
</p>

## Automated 12-Script Pipeline (`source/`)
| Stage | Scripts | Outputs |
|---|---|---|
| **1. Geometry Generation** | `gen_v4.py`, `gen_parts.py` | Capsule, pedestal, camera plates, floor & tower STLs |
| **2. Engineering Checks** | `stability_v4.py`, `coverage_check_v4.py`, `check_print_v4.py` | Stability margins, 12-camera FOV coverage & STL printability |
| **3. Fabrication Drawings** | `capsule_drawing.py`, `pedestal_drawing.py`, `seal_section.py` | Flange DXFs, seal cross-section PNG & supplier PDFs |
| **4. Blender & Renders** | `build_blend_v4.py`, `render_v4.py`, `render_marketing_v4.py` | Studio hero, exploded, kit & rooftop renders |
| **5. Build Guide Compiler** | `build_guide_v4.py` | Automated PDF build manual |

## Running Locally
```bash
# Geometry, checks, drawings & build guide (Python 3.10+)
python source/gen_v4.py
python source/stability_v4.py
python source/coverage_check_v4.py

# Blender assembly & studio renders (run inside Blender's bundled Python)
blender --background --python source/build_blend_v4.py
blender --background --python source/render_v4.py
```

## Published Artifacts
- **[drawings/](drawings/)** — `pedestal_base_plate.dxf`, `pedestal_top_flange.dxf`, `seal_section.png`, `SilentDome_v4_Capsule_Drawing.pdf`, `SilentDome_v4_Pedestal_Drawing.pdf`
- **[stl/](stl/)** — `16` compact printable STLs (`C1_rim`, `C2_clamp_ring`, `D1..D3`, `E1`, `F2..F5`, `H3..H4`, `K2..K3`, `P3..P4`; large `.blend` and remaining STLs regenerate via `source/`)

> **Safety Notice:** Design/CAD package only — verify structural wind-load, anchoring, and waterproofing with a licensed civil/structural engineer before rooftop installation.

## Author & License
Authored by **Muhammad Zeeshan** ([GitHub](https://github.com/m-zeeshanbaitussalam)) · [MIT License](LICENSE)
