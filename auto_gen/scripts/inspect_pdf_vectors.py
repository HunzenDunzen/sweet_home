#!/usr/bin/env python3
"""Helper script: inspect vector segments, door arcs, dashed roof windows, and text in a CAD floorplan PDF."""

from __future__ import annotations

import argparse
import math
from pathlib import Path

import pymupdf


def is_dashed(dashes: str | None) -> bool:
    return bool(dashes and dashes != "[] 0" and not dashes.startswith("[]"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Inspect CAD vector geometry (walls, door arcs, DFF windows, text) of an architectural PDF."
    )
    parser.add_argument(
        "pdf_path",
        nargs="?",
        default="plans/Clemensstr. 73  Grundriss DG 9.9.2026 (2).pdf",
        help="Path to PDF plan",
    )
    parser.add_argument("--scale", type=float, default=50.0, help="Drawing scale denominator 1:N (default: 50)")
    parser.add_argument(
        "--origin-pt",
        type=float,
        nargs=2,
        default=[99.153114, 32.638561],
        metavar=("X0_PT", "Y0_PT"),
        help="PDF point origin mapped to (0, 0) cm",
    )
    parser.add_argument(
        "--min-len",
        type=float,
        default=40.0,
        help="Minimum wall segment length in cm to list (default: 40)",
    )
    parser.add_argument(
        "--zone",
        type=float,
        nargs=4,
        default=None,
        metavar=("XMIN", "YMIN", "XMAX", "YMAX"),
        help="Optional cm bounding box filter [xmin ymin xmax ymax]",
    )
    args = parser.parse_args(argv)

    pt_to_cm = (25.4 / 72.0) * (args.scale / 10.0)
    x0_cm = args.origin_pt[0] * pt_to_cm
    y0_cm = args.origin_pt[1] * pt_to_cm

    def tx(px: float) -> float:
        return px * pt_to_cm - x0_cm

    def ty(py: float) -> float:
        return py * pt_to_cm - y0_cm

    def in_zone(x1: float, y1: float, x2: float, y2: float) -> bool:
        if not args.zone:
            return True
        zxmin, zymin, zxmax, zymax = args.zone
        return not (max(x1, x2) < zxmin or min(x1, x2) > zxmax or max(y1, y2) < zymin or min(y1, y2) > zymax)

    doc = pymupdf.open(str(Path(args.pdf_path)))
    page = doc[0]
    drawings = page.get_drawings()

    print(f"PDF: {args.pdf_path} | Page: {page.rect.width:.1f}x{page.rect.height:.1f} pt | Scale 1:{args.scale:g}")
    print(f"1 pt = {pt_to_cm:.6f} cm | Origin pt = ({args.origin_pt[0]:.4f}, {args.origin_pt[1]:.4f})")
    print(f"Vector drawings count: {len(drawings)}")

    h_segs: set[tuple[float, float, float, float, tuple[float, ...], float]] = set()
    v_segs: set[tuple[float, float, float, float, tuple[float, ...], float]] = set()
    arcs: set[tuple[float, float, float, float, float, tuple[float, ...]]] = set()

    for d in drawings:
        col = tuple(round(c, 2) for c in d["color"]) if d.get("color") else None
        if col is None:
            continue
        w = round(float(d.get("width") or 0.0), 3)
        dashed = is_dashed(d.get("dashes"))
        for it in d["items"]:
            op = it[0]
            if op == "l" and not dashed:
                p1, p2 = it[1], it[2]
                x1, y1, x2, y2 = tx(p1.x), ty(p1.y), tx(p2.x), ty(p2.y)
                if not in_zone(x1, y1, x2, y2):
                    continue
                length = math.hypot(x2 - x1, y2 - y1)
                if length < args.min_len:
                    continue
                if abs(y1 - y2) < 0.2:
                    h_segs.add((round((y1 + y2) / 2, 1), round(min(x1, x2), 1), round(max(x1, x2), 1), round(length, 1), col, w))
                elif abs(x1 - x2) < 0.2:
                    v_segs.add((round((x1 + x2) / 2, 1), round(min(y1, y2), 1), round(max(y1, y2), 1), round(length, 1), col, w))
            elif op == "c":
                p1, _, _, p4 = it[1], it[2], it[3], it[4]
                x1, y1, x4, y4 = tx(p1.x), ty(p1.y), tx(p4.x), ty(p4.y)
                if not in_zone(x1, y1, x4, y4):
                    continue
                chord = math.hypot(x4 - x1, y4 - y1)
                if chord >= 25.0:
                    arcs.add((round(x1, 1), round(y1, 1), round(x4, 1), round(y4, 1), round(chord / math.sqrt(2), 1), col))

    print(f"\n=== Horizontal Solid Segments (L >= {args.min_len:g} cm): {len(h_segs)} ===")
    for y, x1, x2, length, col, w in sorted(h_segs):
        print(f"  H y={y:7.1f}  x=[{x1:7.1f} .. {x2:7.1f}]  L={length:6.1f} cm  col={col}  w={w}")

    print(f"\n=== Vertical Solid Segments (L >= {args.min_len:g} cm): {len(v_segs)} ===")
    for x, y1, y2, length, col, w in sorted(v_segs):
        print(f"  V x={x:7.1f}  y=[{y1:7.1f} .. {y2:7.1f}]  L={length:6.1f} cm  col={col}  w={w}")

    print(f"\n=== Door / Fixture Arcs (chord >= 25 cm): {len(arcs)} ===")
    for x1, y1, x4, y4, rad, col in sorted(arcs):
        print(f"  ARC ({x1:6.1f}, {y1:6.1f}) -> ({x4:6.1f}, {y4:6.1f})  R~={rad:5.1f} cm  col={col}")

    doc.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
