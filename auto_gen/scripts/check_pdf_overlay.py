#!/usr/bin/env python3
"""Control script: compare YAML room polygons against plan target areas and render a PDF overlay PNG."""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path
from typing import Any

import pymupdf

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from auto_gen.yaml_to_sh3d import load_merged_plan


def polygon_area_m2(points: list[list[float]]) -> float:
    n = len(points)
    if n < 3:
        return 0.0
    area2 = sum(
        float(points[i][0]) * float(points[(i + 1) % n][1])
        - float(points[(i + 1) % n][0]) * float(points[i][1])
        for i in range(n)
    )
    return abs(area2) / 2.0 / 10000.0


def polygon_perimeter_m(points: list[list[float]]) -> float:
    n = len(points)
    if n < 2:
        return 0.0
    total_cm = sum(
        math.hypot(
            float(points[(i + 1) % n][0]) - float(points[i][0]),
            float(points[(i + 1) % n][1]) - float(points[i][1]),
        )
        for i in range(n)
    )
    return total_cm / 100.0


def render_overlay(
    plan: dict[str, Any],
    pdf_path: Path,
    out_png: Path,
    dpi: int = 180,
) -> None:
    meta_tf = plan.get("metadata", {}).get("pdf_transform", {})
    pt_to_cm = float(meta_tf.get("pt_to_cm", 127.0 / 72.0))
    origin_pt = meta_tf.get("origin_pt", [0.0, 0.0])
    x0_pt, y0_pt = float(origin_pt[0]), float(origin_pt[1])
    rot_180 = int(meta_tf.get("rotation_deg", 0)) == 180
    rot_x_sum = float(meta_tf.get("rot180_x_sum_cm", 1786.0))
    rot_y_sum = float(meta_tf.get("rot180_y_sum_cm", 1298.0))

    def cm_to_pt(x_cm: float, y_cm: float) -> pymupdf.Point:
        if rot_180:
            x_cm = rot_x_sum - x_cm
            y_cm = rot_y_sum - y_cm
        return pymupdf.Point(x0_pt + x_cm / pt_to_cm, y0_pt + y_cm / pt_to_cm)

    def _rect(p0: pymupdf.Point, p1: pymupdf.Point) -> pymupdf.Rect:
        return pymupdf.Rect(min(p0.x, p1.x), min(p0.y, p1.y), max(p0.x, p1.x), max(p0.y, p1.y))

    doc = pymupdf.open(str(pdf_path))
    try:
        page = doc[0]
        shape = page.new_shape()

        # 1. Rooms (light green)
        for r in plan.get("rooms", []):
            pts = [cm_to_pt(float(p[0]), float(p[1])) for p in r.get("points", [])]
            if len(pts) >= 3:
                shape.draw_polyline(pts + [pts[0]])
                shape.finish(color=(0.0, 0.7, 0.2), fill=(0.2, 0.9, 0.3), fill_opacity=0.14, width=0.8)

        # 2. Walls (blue)
        for w in plan.get("walls", []):
            x1, y1 = float(w["x_start"]), float(w["y_start"])
            x2, y2 = float(w["x_end"]), float(w["y_end"])
            th = float(w["thickness"])
            dx, dy = x2 - x1, y2 - y1
            length = math.hypot(dx, dy)
            if length <= 1e-6:
                continue
            nx, ny = -dy / length * (th / 2.0), dx / length * (th / 2.0)
            corners = [
                cm_to_pt(x1 + nx, y1 + ny),
                cm_to_pt(x2 + nx, y2 + ny),
                cm_to_pt(x2 - nx, y2 - ny),
                cm_to_pt(x1 - nx, y1 - ny),
            ]
            shape.draw_polyline(corners + [corners[0]])
            shape.finish(color=(0.0, 0.35, 0.75), fill=(0.0, 0.55, 0.95), fill_opacity=0.35, width=1.0)

        # 3. Doors (orange)
        for d in plan.get("doors", []):
            cx, cy = float(d["x"]), float(d["y"])
            w_cm, th = float(d["width"]), float(d.get("wall_thickness", 15.0))
            if str(d.get("wall_orientation", "horizontal")).lower() == "horizontal":
                p0, p1 = cm_to_pt(cx - w_cm / 2.0, cy - th / 2.0), cm_to_pt(cx + w_cm / 2.0, cy + th / 2.0)
            else:
                p0, p1 = cm_to_pt(cx - th / 2.0, cy - w_cm / 2.0), cm_to_pt(cx + th / 2.0, cy + w_cm / 2.0)
            shape.draw_rect(_rect(p0, p1))
            shape.finish(color=(0.95, 0.4, 0.0), fill=(1.0, 0.55, 0.0), fill_opacity=0.65, width=1.2)

        # 4. Facade / Dormer Windows (yellow)
        for win in plan.get("windows", []):
            cx, cy = float(win["x"]), float(win["y"])
            w_cm, th = float(win["width"]), float(win.get("wall_thickness", 25.0))
            if str(win.get("wall_orientation", "horizontal")).lower() == "horizontal":
                p0, p1 = cm_to_pt(cx - w_cm / 2.0, cy - th / 2.0), cm_to_pt(cx + w_cm / 2.0, cy + th / 2.0)
            else:
                p0, p1 = cm_to_pt(cx - th / 2.0, cy - w_cm / 2.0), cm_to_pt(cx + th / 2.0, cy + w_cm / 2.0)
            shape.draw_rect(_rect(p0, p1))
            shape.finish(color=(0.8, 0.6, 0.0), fill=(1.0, 0.9, 0.0), fill_opacity=0.7, width=1.2)

        # 5. Roof Windows / DFF (purple dashed)
        for rw in plan.get("roof_windows", []):
            cx, cy = float(rw["x"]), float(rw["y"])
            w_cm, d_cm = float(rw["width"]), float(rw["depth"])
            p0, p1 = cm_to_pt(cx - w_cm / 2.0, cy - d_cm / 2.0), cm_to_pt(cx + w_cm / 2.0, cy + d_cm / 2.0)
            shape.draw_rect(_rect(p0, p1))
            shape.finish(color=(0.6, 0.0, 0.8), width=1.3, dashes="[3 2] 0")

        # 6. Fixtures & grouped furniture (magenta / cyan)
        all_fx: list[dict[str, Any]] = list(plan.get("fixtures", []))
        for grp in plan.get("furniture_groups", []):
            all_fx.extend(grp.get("items", []))
        for fx in all_fx:
            cx, cy = float(fx["x"]), float(fx["y"])
            w_cm, d_cm = float(fx["width"]), float(fx["depth"])
            ang = round(float(fx.get("angle_deg", 0.0))) % 180
            ew, ed = (d_cm, w_cm) if ang == 90 else (w_cm, d_cm)
            p0, p1 = cm_to_pt(cx - ew / 2.0, cy - ed / 2.0), cm_to_pt(cx + ew / 2.0, cy + ed / 2.0)
            shape.draw_rect(_rect(p0, p1))
            shape.finish(color=(0.85, 0.0, 0.55), fill=(0.95, 0.2, 0.7), fill_opacity=0.25, width=1.0)

        # 7. Luminaires from lighting.yaml (warm amber / gold)
        dff_by_id = {str(rw["id"]): rw for rw in plan.get("roof_windows", [])}
        all_lights: list[dict[str, Any]] = list(plan.get("lights", []))
        for lgrp in plan.get("lighting_groups", []):
            all_lights.extend(lgrp.get("items", []))
        for lt in all_lights:
            if lt.get("mount") == "dff_reveal" and lt.get("dff_id") in dff_by_id:
                rw = dff_by_id[str(lt["dff_id"])]
                rx, ry = float(rw["x"]), float(rw["y"])
                rw_w, rw_d = float(rw["width"]), float(rw["depth"])
                for sx in (rx - rw_w / 2.0 + 4.0, rx + rw_w / 2.0 - 4.0):
                    p0 = cm_to_pt(sx - 1.5, ry - rw_d / 2.0 + 4.0)
                    p1 = cm_to_pt(sx + 1.5, ry + rw_d / 2.0 - 4.0)
                    shape.draw_rect(_rect(p0, p1))
                    shape.finish(color=(0.85, 0.52, 0.0), fill=(1.0, 0.78, 0.0), fill_opacity=0.65, width=0.8)
                continue
            if lt.get("mount") == "sloped_beam" or "y_start" in lt:
                lx = float(lt["x"])
                ys, ye = float(lt["y_start"]), float(lt["y_end"])
                lw = float(lt.get("width", 4.5))
                p0, p1 = cm_to_pt(lx - lw / 2.0, min(ys, ye)), cm_to_pt(lx + lw / 2.0, max(ys, ye))
            else:
                cx, cy = float(lt["x"]), float(lt["y"])
                w_cm = max(6.0, float(lt.get("width", 8.0)))
                d_cm = max(6.0, float(lt.get("depth", w_cm)))
                ang = round(float(lt.get("angle_deg", 0.0))) % 180
                ew, ed = (d_cm, w_cm) if ang == 90 else (w_cm, d_cm)
                p0, p1 = cm_to_pt(cx - ew / 2.0, cy - ed / 2.0), cm_to_pt(cx + ew / 2.0, cy + ed / 2.0)
            shape.draw_rect(_rect(p0, p1))
            shape.finish(color=(0.85, 0.52, 0.0), fill=(1.0, 0.78, 0.0), fill_opacity=0.45, width=0.9)

        shape.commit()
        if rot_180:
            page.set_rotation((page.rotation + 180) % 360)
        out_png.parent.mkdir(parents=True, exist_ok=True)
        page.get_pixmap(dpi=dpi).save(str(out_png))
    finally:
        doc.close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check YAML floorplan coordinates against PDF room areas and render a visual overlay PNG."
    )
    parser.add_argument(
        "yaml_input",
        nargs="?",
        default="plans_converted/clemensstr_73_grundriss_dg.yaml",
        help="Path to input YAML file (default: plans_converted/clemensstr_73_grundriss_dg.yaml)",
    )
    parser.add_argument("--pdf", default=None, help="Override path to source PDF (default: metadata.source_pdf)")
    parser.add_argument("-o", "--output", default=None, help="Output overlay PNG path (default: <yaml>.overlay.png)")
    parser.add_argument("--dpi", type=int, default=180, help="Overlay render DPI (default: 180)")
    args = parser.parse_args(argv)

    yaml_path = Path(args.yaml_input)
    project_root = Path(__file__).resolve().parent.parent
    plan = load_merged_plan(yaml_path)

    if args.pdf:
        pdf_path = Path(args.pdf)
    else:
        rel_pdf = plan.get("metadata", {}).get("source_pdf", "")
        pdf_path = Path(rel_pdf) if Path(rel_pdf).is_file() else project_root / rel_pdf

    out_png = Path(args.output) if args.output else yaml_path.with_suffix(".overlay.png")

    print(f"YAML : {yaml_path}")
    print(f"PDF  : {pdf_path}")
    print("\n=== Raumflächen- & Umfangskontrolle (YAML-Polygon vs. Planangabe) ===")
    print(f"{'Raum':26s} | {'Polygon (m²)':>12s} | {'Plan Boden/Wohn (m²)':>20s} | {'Umfang (m)':>10s}")
    print("-" * 77)
    for r in plan.get("rooms", []):
        area = polygon_area_m2(r.get("points", []))
        perim = polygon_perimeter_m(r.get("points", []))
        floor_ref = r.get("area_plan_floor_m2")
        living_ref = r.get("area_plan_living_m2")
        ref_str = (
            f"{floor_ref:.1f} / {living_ref:.1f}"
            if floor_ref is not None and living_ref is not None
            else f"{(floor_ref or living_ref or 0.0):.1f}"
        )
        print(f"{str(r['name']):26s} | {area:12.2f} | {ref_str:>20s} | {perim:10.2f}")

    render_overlay(plan=plan, pdf_path=pdf_path, out_png=out_png, dpi=args.dpi)
    print(f"\n[OK] Overlay-Kontrollbild gespeichert: {out_png}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
