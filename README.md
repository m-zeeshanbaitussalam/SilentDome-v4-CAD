# SilentDome-v4-CAD

<p align="center"><img src="assets/social_preview.png" alt="SilentDome-v4-CAD banner" width="100%" /></p>

[![CI](https://github.com/m-zeeshanbaitussalam/SilentDome-v4-CAD/actions/workflows/ci.yml/badge.svg)](https://github.com/m-zeeshanbaitussalam/SilentDome-v4-CAD/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

**Full CAD-as-Code, Blender assembly, stability analysis, DXF fabrication drawing, and build-guide generator** for a full-size rooftop multi-sensor security dome (12 bullet cameras + head-up PTZ inside a flanged Ø1300 mm acrylic capsule on a bolted steel pedestal).

<p align="center">
  <img src="renders/hero.png" alt="SilentDome v4 hero render" width="46%" />
  <img src="renders/exploded.png" alt="SilentDome v4 exploded view" width="46%" />
</p>
<p align="center">
  <img src="renders/kit.png" alt="SilentDome v4 kit layout" width="46%" />
  <img src="renders/marketing_rooftop.jpg" alt="Rooftop installation concept" width="46%" />
</p>

## Automated Python Pipeline (`source/` — 12 Scripts)
- `gen_v4.py`, `gen_parts.py` — Parametric geometry generation
- `build_blend_v4.py`, `render_v4.py`, `render_marketing_v4.py` — Blender scene & studio rendering
- `capsule_drawing.py`, `pedestal_drawing.py`, `seal_section.py` — Supplier drawings & flange DXFs
- `stability_v4.py`, `coverage_check_v4.py`, `check_print_v4.py` — Stability, FOV coverage & STL printability checks
- `build_guide_v4.py` — Automated PDF build-guide compiler

## Drawings & STL Parts
- [drawings/](drawings/) — `pedestal_base_plate.dxf`, `pedestal_top_flange.dxf`, `seal_section.png`, capsule & pedestal drawing PDFs
- [stl/](stl/) — Compact printable STLs (`≤1 MB` included; regenerate full set and `.blend` via `source/`)

> Note: Design/CAD package only — verify structural wind-load and anchoring calculations with a licensed engineer before rooftop installation.

## Author & License
Authored by **Muhammad Zeeshan** · [MIT License](LICENSE)
