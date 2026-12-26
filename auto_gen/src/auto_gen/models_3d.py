"""Procedural 3D OBJ mesh generators for custom kitchen units and designer furniture.

Coordinate convention (Sweet Home 3D local OBJ space, units in cm):
  - X: [-width/2 .. +width/2]  (left -> right when viewing front face from +Z)
  - Y: [0 .. height]           (bottom -> top)
  - Z: [-depth/2 .. +depth/2]  (back against wall -> front facing into room)

All quad/triangle faces use strict counter-clockwise (CCW) outward winding.
"""

from __future__ import annotations

import math
from typing import Any


class ObjBuilder:
    """Lightweight helper for assembling clean multi-material Wavefront OBJ meshes."""

    def __init__(self, comment: str = "Procedural 3D model") -> None:
        self.comment = comment
        self.verts: list[tuple[float, float, float]] = []
        self.groups: dict[tuple[str, str], list[tuple[int, ...]]] = {}

    def add_vert(self, x: float, y: float, z: float) -> int:
        self.verts.append((x, y, z))
        return len(self.verts)

    def add_face(self, group: str, mtl: str, *indices: int) -> None:
        key = (group, mtl)
        if key not in self.groups:
            self.groups[key] = []
        self.groups[key].append(indices)

    def add_box(
        self,
        group: str,
        mtl: str,
        x0: float,
        x1: float,
        y0: float,
        y1: float,
        z0: float,
        z1: float,
    ) -> None:
        if x1 <= x0 or y1 <= y0 or z1 <= z0:
            return
        v1 = self.add_vert(x0, y0, z0)
        v2 = self.add_vert(x1, y0, z0)
        v3 = self.add_vert(x1, y0, z1)
        v4 = self.add_vert(x0, y0, z1)
        v5 = self.add_vert(x0, y1, z0)
        v6 = self.add_vert(x1, y1, z0)
        v7 = self.add_vert(x1, y1, z1)
        v8 = self.add_vert(x0, y1, z1)
        # Front (+Z), Back (-Z), Right (+X), Left (-X), Top (+Y), Bottom (-Y)
        self.add_face(group, mtl, v4, v3, v7, v8)
        self.add_face(group, mtl, v2, v1, v5, v6)
        self.add_face(group, mtl, v3, v2, v6, v7)
        self.add_face(group, mtl, v1, v4, v8, v5)
        self.add_face(group, mtl, v8, v7, v6, v5)
        self.add_face(group, mtl, v1, v2, v3, v4)

    def add_pillowed_box(
        self,
        group: str,
        mtl: str,
        x0: float,
        x1: float,
        y0: float,
        y1: float,
        z0: float,
        z1: float,
        bevel: float = 3.5,
        crown: float = 1.0,
    ) -> None:
        """Softly chamfered & crowned cushion block for upholstered furniture."""
        bx = min(bevel, 0.25 * (x1 - x0))
        bz = min(bevel, 0.25 * (z1 - z0))
        by = min(bevel, 0.28 * (y1 - y0))

        # 3 rings: bottom inset (y0), lower main (y0 + by*0.4), upper shoulder (y1 - by), top bevel (y1), center crown (y1 + crown)
        xb0, xb1 = x0 + bx * 0.5, x1 - bx * 0.5
        zb0, zb1 = z0 + bz * 0.5, z1 - bz * 0.5

        xt0, xt1 = x0 + bx, x1 - bx
        zt0, zt1 = z0 + bz, z1 - bz

        # Ring 0: bottom (y0)
        r0 = [
            self.add_vert(xb0, y0, zb0),
            self.add_vert(xb1, y0, zb0),
            self.add_vert(xb1, y0, zb1),
            self.add_vert(xb0, y0, zb1),
        ]
        # Ring 1: lower belly (y0 + 0.35*by)
        yl = y0 + 0.35 * by
        r1 = [
            self.add_vert(x0, yl, z0),
            self.add_vert(x1, yl, z0),
            self.add_vert(x1, yl, z1),
            self.add_vert(x0, yl, z1),
        ]
        # Ring 2: upper shoulder (y1 - by)
        yu = y1 - by
        r2 = [
            self.add_vert(x0, yu, z0),
            self.add_vert(x1, yu, z0),
            self.add_vert(x1, yu, z1),
            self.add_vert(x0, yu, z1),
        ]
        # Ring 3: top chamfer (y1)
        r3 = [
            self.add_vert(xt0, y1, zt0),
            self.add_vert(xt1, y1, zt0),
            self.add_vert(xt1, y1, zt1),
            self.add_vert(xt0, y1, zt1),
        ]
        vc = self.add_vert(0.5 * (x0 + x1), y1 + crown, 0.5 * (z0 + z1))

        # Bottom face (-Y)
        self.add_face(group, mtl, r0[0], r0[1], r0[2], r0[3])

        # Connect rings r0->r1, r1->r2, r2->r3 around all 4 sides
        # Order of vertices in each ring: 0=(-x,-z), 1=(+x,-z), 2=(+x,+z), 3=(-x,+z)
        # Side edges (a -> b along perimeter): (1,0)=Back(-Z), (2,1)=Right(+X), (3,2)=Front(+Z), (0,3)=Left(-X)
        for ra, rb in ((r0, r1), (r1, r2), (r2, r3)):
            for i_a, i_b in ((3, 2), (1, 0), (2, 1), (0, 3)):
                self.add_face(group, mtl, ra[i_a], ra[i_b], rb[i_b], rb[i_a])

        # Crowned top 4 triangles (+Y)
        self.add_face(group, mtl, r3[3], r3[2], vc)
        self.add_face(group, mtl, r3[2], r3[1], vc)
        self.add_face(group, mtl, r3[1], r3[0], vc)
        self.add_face(group, mtl, r3[0], r3[3], vc)

    def _add_handle_horiz(self, xc: float, yc: float, z_front: float, length: float = 18.0) -> None:
        hl = min(length, 22.0) / 2.0
        # Two standoffs + horizontal bar
        self.add_box("handle", "bronze", xc - hl, xc - hl + 1.2, yc - 0.6, yc + 0.6, z_front, z_front + 2.2)
        self.add_box("handle", "bronze", xc + hl - 1.2, xc + hl, yc - 0.6, yc + 0.6, z_front, z_front + 2.2)
        self.add_box("handle", "bronze", xc - hl, xc + hl, yc - 0.6, yc + 0.6, z_front + 1.6, z_front + 2.6)

    def _add_handle_vert(self, xc: float, yc: float, z_front: float, length: float = 22.0) -> None:
        hl = length / 2.0
        self.add_box("handle", "bronze", xc - 0.6, xc + 0.6, yc - hl, yc - hl + 1.2, z_front, z_front + 2.2)
        self.add_box("handle", "bronze", xc - 0.6, xc + 0.6, yc + hl - 1.2, yc + hl, z_front, z_front + 2.2)
        self.add_box("handle", "bronze", xc - 0.6, xc + 0.6, yc - hl, yc + hl, z_front + 1.6, z_front + 2.6)

    def to_bytes(self) -> bytes:
        lines = [f"# {self.comment}"]
        for vx, vy, vz in self.verts:
            lines.append(f"v {vx:.3f} {vy:.3f} {vz:.3f}")
        for (grp, mtl), faces in self.groups.items():
            lines.append(f"g {grp}")
            lines.append(f"usemtl {mtl}")
            for idxs in faces:
                lines.append("f " + " ".join(str(i) for i in idxs))
        lines.append("")
        return "\n".join(lines).encode("ascii")


def build_cosima_module_obj(
    side: str,
    width: float = 153.0,
    depth: float = 123.0,
    height: float = 66.0,
) -> bytes:
    """Build Bolia Cosima 'Eckmodul - Gross' (left or right) in 3D OBJ.

    side='left'  -> wide 30 cm armrest on outer left  (-X, x in [-W/2 .. -W/2+30])
    side='right' -> wide 30 cm armrest on outer right (+X, x in [+W/2-30 .. +W/2])
    """
    b = ObjBuilder(f"Bolia Cosima Eckmodul Gross ({side}) {width}x{depth}x{height} cm")
    hx = width / 2.0
    hz = depth / 2.0

    arm_w = 30.0
    back_d = 30.0
    base_h = 3.5
    seat_h = 40.0

    # 1. Recessed shadow-gap base plinth
    b.add_box("base", "charcoal", -hx + 4.0, hx - 4.0, 0.0, base_h, -hz + 4.0, hz - 4.0)

    # 2. Full-width low block backrest (-hz .. -hz + back_d)
    b.add_pillowed_box(
        "backrest",
        "navy_blue",
        -hx,
        hx,
        base_h,
        height - 0.8,
        -hz,
        -hz + back_d,
        bevel=3.8,
        crown=0.8,
    )

    # 3. Outer block armrest & deep lounge seat cushion
    if side == "left":
        ax0, ax1 = -hx, -hx + arm_w
        sx0, sx1 = -hx + arm_w + 0.4, hx
    else:
        ax0, ax1 = hx - arm_w, hx
        sx0, sx1 = -hx, hx - arm_w - 0.4

    b.add_pillowed_box(
        "armrest",
        "navy_blue",
        ax0,
        ax1,
        base_h,
        height - 0.8,
        -hz + back_d + 0.3,
        hz,
        bevel=3.8,
        crown=0.8,
    )
    b.add_pillowed_box(
        "seat",
        "navy_blue",
        sx0,
        sx1,
        base_h,
        seat_h - 1.2,
        -hz + back_d + 0.3,
        hz,
        bevel=4.2,
        crown=1.2,
    )

    # 4. Recessed piping seam core so cushion joints show subtle dark shadow line
    b.add_box(
        "seam",
        "dkblue",
        -hx + 3.0,
        hx - 3.0,
        base_h,
        seat_h - 3.5,
        -hz + back_d - 1.0,
        -hz + back_d + 1.5,
    )

    # 5. Soft Cosima lounge back cushion resting in front of backrest
    scx0 = sx0 + (4.0 if side == "left" else 1.5)
    scx1 = sx1 - (1.5 if side == "left" else 4.0)
    if scx1 > scx0 + 20.0:
        b.add_pillowed_box(
            "pillow",
            "navy_blue",
            scx0,
            scx1,
            seat_h - 1.0,
            height - 2.0,
            -hz + back_d - 1.0,
            -hz + back_d + 15.0,
            bevel=3.2,
            crown=0.8,
        )

    return b.to_bytes()


def build_kitchen_unit_obj(
    kind: str,
    width: float,
    depth: float,
    height: float,
) -> bytes:
    """Build procedural Schüller SAA Salona kitchen unit OBJ models."""
    b = ObjBuilder(f"Schueller SAA Salona {kind} ({width}x{depth}x{height} cm)")
    hx = width / 2.0
    hz = depth / 2.0
    plinth_h = 10.0
    front_th = 2.0
    gap = 0.35
    ap_h = 4.0

    if kind == "kitchen_tall_filler":
        b.add_box("plinth", "bone", -hx, hx, 0.0, plinth_h, -hz, hz - 5.0)
        b.add_box("corpus", "white", -hx, hx, plinth_h, height, -hz, hz)
        return b.to_bytes()

    if kind == "kitchen_tall_cabinet":
        b.add_box("plinth", "bone", -hx + 0.2, hx - 0.2, 0.0, plinth_h, -hz, hz - 5.0)
        b.add_box("corpus", "white", -hx, hx, plinth_h, height, -hz, hz - front_th)
        z_f0, z_f1 = hz - front_th, hz
        # 3 front panels: lower door (10..88), main tall door (88.5..198), top flap (198.5..height)
        b.add_box("front", "white", -hx + gap, hx - gap, plinth_h + gap, 88.0 - gap, z_f0, z_f1)
        b.add_box("front", "white", -hx + gap, hx - gap, 88.0 + gap, 198.0 - gap, z_f0, z_f1)
        b.add_box("front", "white", -hx + gap, hx - gap, 198.0 + gap, height - gap, z_f0, z_f1)
        hx_handle = hx - 4.5 if width >= 40.0 else 0.0
        b._add_handle_vert(hx_handle, 112.0, z_f1, length=20.0)
        if width >= 45.0:
            b._add_handle_horiz(0.0, 82.0, z_f1, length=18.0)
        return b.to_bytes()

    if kind == "kitchen_tall_oven":
        b.add_box("plinth", "bone", -hx + 0.2, hx - 0.2, 0.0, plinth_h, -hz, hz - 5.0)
        b.add_box("corpus", "white", -hx, hx, plinth_h, height, -hz, hz - front_th)
        z_f0, z_f1 = hz - front_th, hz
        # Lower drawers (10..42, 42..68)
        b.add_box("front", "white", -hx + gap, hx - gap, plinth_h + gap, 40.0 - gap, z_f0, z_f1)
        b.add_box("front", "white", -hx + gap, hx - gap, 40.0 + gap, 68.0 - gap, z_f0, z_f1)
        b._add_handle_horiz(0.0, 35.0, z_f1, length=18.0)
        b._add_handle_horiz(0.0, 63.0, z_f1, length=18.0)
        # Built-in 60 cm Oven (68..128)
        b.add_box("oven", "black", -hx + 0.6, hx - 0.6, 68.3, 127.7, z_f0, z_f1 + 0.3)
        b.add_box("oven_window", "smoked_glass", -hx + 6.5, hx - 6.5, 75.0, 113.0, z_f1 + 0.3, z_f1 + 0.6)
        b.add_box("oven_bar", "bronze", -hx + 5.0, hx - 5.0, 117.5, 119.0, z_f1 + 0.3, z_f1 + 2.5)
        # Built-in 45 cm Microwave / Compact Steamer (128.5..173.5)
        b.add_box("micro", "black", -hx + 0.6, hx - 0.6, 128.5, 173.5, z_f0, z_f1 + 0.3)
        b.add_box("micro_window", "smoked_glass", -hx + 6.5, hx - 12.0, 134.0, 162.0, z_f1 + 0.3, z_f1 + 0.6)
        b.add_box("micro_bar", "bronze", -hx + 5.0, hx - 5.0, 165.5, 166.8, z_f1 + 0.3, z_f1 + 2.3)
        # Upper doors (174..206, 206..height)
        b.add_box("front", "white", -hx + gap, hx - gap, 174.0 + gap, 206.0 - gap, z_f0, z_f1)
        b.add_box("front", "white", -hx + gap, hx - gap, 206.0 + gap, height - gap, z_f0, z_f1)
        return b.to_bytes()

    if kind in ("kitchen_base_drawers", "kitchen_base_cooktop", "kitchen_base_dishwasher", "kitchen_base_cabinet"):
        cab_top = height - ap_h
        z_cab_front = hz - 1.5
        z_f0 = z_cab_front - front_th
        b.add_box("plinth", "bone", -hx + 0.2, hx - 0.2, 0.0, plinth_h, -hz, z_cab_front - 5.0)
        b.add_box("corpus", "white", -hx, hx, plinth_h, cab_top, -hz, z_f0)
        # Taj Mahal worktop
        b.add_box("worktop", "sand_stone", -hx, hx, cab_top, height, -hz, hz)

        if kind in ("kitchen_base_drawers", "kitchen_base_cooktop"):
            # 3-drawer layout matching Page 2: bottom pull-out (10..42), mid pull-out (42..74), top drawer (74..90)
            y1, y2 = plinth_h + 32.0, plinth_h + 64.0
            b.add_box("front", "white", -hx + gap, hx - gap, plinth_h + gap, y1 - gap, z_f0, z_cab_front)
            b.add_box("front", "white", -hx + gap, hx - gap, y1 + gap, y2 - gap, z_f0, z_cab_front)
            b.add_box("front", "white", -hx + gap, hx - gap, y2 + gap, cab_top - gap, z_f0, z_cab_front)
            for yc in (y1 - 4.5, y2 - 4.5, cab_top - 4.5):
                b._add_handle_horiz(0.0, yc, z_cab_front, length=20.0)
            if kind == "kitchen_base_cooktop":
                cw = min(width - 8.0, 74.0) / 2.0
                cd = min(depth - 12.0, 48.0) / 2.0
                b.add_box("cooktop", "black", -cw, cw, height, height + 0.4, -cd, cd)
                # Central downdraft extractor slot
                b.add_box("downdraft", "charcoal", -7.0, 7.0, height + 0.4, height + 0.65, -cd + 6.0, cd - 6.0)
        elif kind == "kitchen_base_dishwasher":
            b.add_box("front", "white", -hx + gap, hx - gap, plinth_h + gap, cab_top - gap, z_f0, z_cab_front)
            b._add_handle_horiz(0.0, cab_top - 4.5, z_cab_front, length=20.0)
        else:
            # 2-door cabinet
            b.add_box("front", "white", -hx + gap, -gap, plinth_h + gap, cab_top - gap, z_f0, z_cab_front)
            b.add_box("front", "white", gap, hx - gap, plinth_h + gap, cab_top - gap, z_f0, z_cab_front)
            b._add_handle_vert(-3.5, cab_top - 14.0, z_cab_front, length=16.0)
            b._add_handle_vert(3.5, cab_top - 14.0, z_cab_front, length=16.0)
        return b.to_bytes()

    if kind == "kitchen_island_sink":
        # Total height is 124 cm (94 cm counter + 30 cm high-arc faucet)
        counter_y = 94.0
        cab_top = counter_y - ap_h
        z_cab_front = hz - 1.5
        z_f0 = z_cab_front - front_th
        b.add_box("plinth", "bone", -hx + 0.2, hx - 0.2, 0.0, plinth_h, -hz, z_cab_front - 5.0)

        # Sink basin opening [-26..26] x [-19..19], recessed 18 cm down from counter_y
        sx0, sx1 = -26.0, 26.0
        sz0, sz1 = -19.0, 19.0
        basin_bot = counter_y - 19.0

        # Lower cabinet corpus below basin & around sides
        b.add_box("corpus", "white", -hx, hx, plinth_h, basin_bot, -hz, z_f0)
        b.add_box("corpus", "white", -hx, sx0, basin_bot, cab_top, -hz, z_f0)
        b.add_box("corpus", "white", sx1, hx, basin_bot, cab_top, -hz, z_f0)
        b.add_box("corpus", "white", sx0, sx1, basin_bot, cab_top, -hz, sz0)
        b.add_box("corpus", "white", sx0, sx1, basin_bot, cab_top, sz1, z_f0)

        # Front 2 pull-out panels
        y_mid = plinth_h + 40.0
        b.add_box("front", "white", -hx + gap, hx - gap, plinth_h + gap, y_mid - gap, z_f0, z_cab_front)
        b.add_box("front", "white", -hx + gap, hx - gap, y_mid + gap, cab_top - gap, z_f0, z_cab_front)
        b._add_handle_horiz(0.0, y_mid - 4.5, z_cab_front, length=20.0)
        b._add_handle_horiz(0.0, cab_top - 4.5, z_cab_front, length=20.0)

        # Taj Mahal worktop in 4 strips around the undermount sink cutout (zero overlap!)
        b.add_box("worktop", "sand_stone", -hx, sx0, cab_top, counter_y, -hz, hz)
        b.add_box("worktop", "sand_stone", sx1, hx, cab_top, counter_y, -hz, hz)
        b.add_box("worktop", "sand_stone", sx0, sx1, cab_top, counter_y, -hz, sz0)
        b.add_box("worktop", "sand_stone", sx0, sx1, cab_top, counter_y, sz1, hz)

        # Stainless / dark-metallic sink bowl walls & floor
        b.add_box("sink_basin", "silver", sx0 - 1.0, sx1 + 1.0, basin_bot - 1.2, basin_bot, sz0 - 1.0, sz1 + 1.0)
        b.add_box("sink_basin", "silver", sx0 - 1.2, sx0, basin_bot, cab_top, sz0 - 1.0, sz1 + 1.0)
        b.add_box("sink_basin", "silver", sx1, sx1 + 1.2, basin_bot, cab_top, sz0 - 1.0, sz1 + 1.0)
        b.add_box("sink_basin", "silver", sx0, sx1, basin_bot, cab_top, sz0 - 1.2, sz0)
        b.add_box("sink_basin", "silver", sx0, sx1, basin_bot, cab_top, sz1, sz1 + 1.2)

        # High-arc mixer faucet behind basin (towards -Z, island center)
        tap_z = sz0 - 4.5
        b.add_box("faucet", "bronze", -1.6, 1.6, counter_y, counter_y + 26.0, tap_z - 1.6, tap_z + 1.6)
        b.add_box("faucet", "bronze", -1.3, 1.3, counter_y + 26.0, height, tap_z - 1.3, tap_z + 15.0)
        b.add_box("faucet", "bronze", -1.2, 1.2, counter_y + 20.0, counter_y + 26.0, tap_z + 12.5, tap_z + 15.0)
        return b.to_bytes()

    if kind == "kitchen_island_overhang":
        # Open breakfast bar overhang: 4 cm Taj Mahal top + waterfall side cheek (+X = outer South end at angle=90) + back panel (-Z)
        cab_top = height - ap_h
        b.add_box("worktop", "sand_stone", -hx, hx, cab_top, height, -hz, hz)
        # Waterfall side panel on outer South end (+X when angle=90)
        b.add_box("cheek", "sand_stone", hx - 3.0, hx, 0.0, cab_top, -hz, hz)
        # Recessed back modesty panel against kitchen-side cabinets (-Z)
        b.add_box("back_panel", "white", -hx, hx - 3.0, 0.0, cab_top, -hz, -hz + 3.0)
        return b.to_bytes()

    if kind in ("kitchen_upper_glass", "kitchen_countertop_cabinet"):
        # Framed glass upper cabinet (2 doors) or countertop cabinet (lower solid doors + upper glass doors)
        z_f0, z_f1 = hz - front_th, hz
        wall_th = 1.8

        def add_glass_section(y_bot: float, y_top: float) -> None:
            # Outer corpus box (sides, top, bottom, back) so interior is hollow and visible through glass!
            b.add_box("corpus", "white", -hx, -hx + wall_th, y_bot, y_top, -hz, z_f0)
            b.add_box("corpus", "white", hx - wall_th, hx, y_bot, y_top, -hz, z_f0)
            b.add_box("corpus", "white", -hx + wall_th, hx - wall_th, y_bot, y_bot + wall_th, -hz, z_f0)
            b.add_box("corpus", "white", -hx + wall_th, hx - wall_th, y_top - wall_th, y_top, -hz, z_f0)
            b.add_box("corpus", "white", -hx + wall_th, hx - wall_th, y_bot + wall_th, y_top - wall_th, -hz, -hz + 1.5)
            # 2 interior shelves
            for frac in (0.34, 0.67):
                sy = y_bot + frac * (y_top - y_bot)
                b.add_box("shelf", "white", -hx + wall_th, hx - wall_th, sy - 0.8, sy + 0.8, -hz + 1.5, z_f0 - 2.0)
            # 2 framed glass doors (left: [-hx+gap .. -gap], right: [+gap .. hx-gap])
            stile = 4.2
            for dx0, dx1 in ((-hx + gap, -gap), (gap, hx - gap)):
                b.add_box("frame", "white", dx0, dx0 + stile, y_bot + gap, y_top - gap, z_f0, z_f1)
                b.add_box("frame", "white", dx1 - stile, dx1, y_bot + gap, y_top - gap, z_f0, z_f1)
                b.add_box("frame", "white", dx0 + stile, dx1 - stile, y_bot + gap, y_bot + gap + stile, z_f0, z_f1)
                b.add_box("frame", "white", dx0 + stile, dx1 - stile, y_top - gap - stile, y_top - gap, z_f0, z_f1)
                # Center muntin bar matching grid look on Page 2
                ym = 0.5 * (y_bot + y_top)
                b.add_box("frame", "white", dx0 + stile, dx1 - stile, ym - 0.8, ym + 0.8, z_f0 + 0.3, z_f1 - 0.3)
                # Clear glass pane
                b.add_box(
                    "sweethome3d_window_pane",
                    "glasstransparent",
                    dx0 + stile,
                    dx1 - stile,
                    y_bot + gap + stile,
                    y_top - gap - stile,
                    z_f0 + 0.6,
                    z_f1 - 0.6,
                )

        if kind == "kitchen_upper_glass":
            add_glass_section(0.0, height)
        else:
            # Countertop cabinet (144 cm total: 0..53.5 solid double doors, 53.5..144 framed glass doors)
            split_y = max(45.0, height - 90.5)
            b.add_box("corpus", "white", -hx, hx, 0.0, split_y, -hz, z_f0)
            b.add_box("front", "white", -hx + gap, -gap, gap, split_y - gap, z_f0, z_f1)
            b.add_box("front", "white", gap, hx - gap, gap, split_y - gap, z_f0, z_f1)
            b._add_handle_vert(-3.0, split_y - 12.0, z_f1, length=15.0)
            b._add_handle_vert(3.0, split_y - 12.0, z_f1, length=15.0)
            add_glass_section(split_y, height)
        return b.to_bytes()

    # Generic fallback box
    b.add_box("corpus", "white", -hx, hx, 0.0, height, -hz, hz)
    return b.to_bytes()


def build_wooden_sideboard_obj(
    width: float = 175.0,
    depth: float = 44.0,
    height: float = 58.0,
) -> bytes:
    """Build a solid-oak living-room sideboard (3 bays: left door, center 2 drawers, right door) on black steel legs."""
    b = ObjBuilder(f"Solid Oak Sideboard ({width}x{depth}x{height} cm)")
    hx = width / 2.0
    hz = depth / 2.0
    leg_h = 14.0
    frame_t = 2.0
    front_th = 1.8
    gap = 0.35

    # 1. Minimalist matte-black steel legs (4 corners + center support)
    inset_x, inset_z = 8.0, 5.0
    leg_w = 2.2
    for lx in (-hx + inset_x, 0.0, hx - inset_x):
        for lz in (-hz + inset_z, hz - inset_z):
            b.add_box("leg", "charcoal", lx - leg_w / 2, lx + leg_w / 2, 0.0, leg_h, lz - leg_w / 2, lz + leg_w / 2)
        b.add_box("stretcher", "charcoal", lx - 0.9, lx + 0.9, leg_h - 1.8, leg_h, -hz + inset_z, hz - inset_z)

    # 2. Outer solid oak carcass (top, bottom, left, right, back)
    z_f0 = hz - front_th
    b.add_box("carcass", "tan", -hx, hx, leg_h, leg_h + frame_t, -hz, hz)
    b.add_box("carcass", "tan", -hx, hx, height - frame_t, height, -hz, hz)
    b.add_box("carcass", "tan", -hx, -hx + frame_t, leg_h + frame_t, height - frame_t, -hz, hz)
    b.add_box("carcass", "tan", hx - frame_t, hx, leg_h + frame_t, height - frame_t, -hz, hz)
    b.add_box("carcass", "tan", -hx + frame_t, hx - frame_t, leg_h + frame_t, height - frame_t, -hz, z_f0 - 0.4)

    # 3. Three front bays (left door, center 2 drawers, right door)
    ix0 = -hx + frame_t
    ix3 = hx - frame_t
    bay_w = (ix3 - ix0) / 3.0
    ix1 = ix0 + bay_w
    ix2 = ix0 + 2.0 * bay_w
    iy0 = leg_h + frame_t
    iy1 = height - frame_t
    ym = 0.5 * (iy0 + iy1)

    b.add_box("door_l", "tan", ix0 + gap, ix1 - gap, iy0 + gap, iy1 - gap, z_f0, hz)
    b.add_box("drawer_bot", "tan", ix1 + gap, ix2 - gap, iy0 + gap, ym - gap, z_f0, hz)
    b.add_box("drawer_top", "tan", ix1 + gap, ix2 - gap, ym + gap, iy1 - gap, z_f0, hz)
    b.add_box("door_r", "tan", ix2 + gap, ix3 - gap, iy0 + gap, iy1 - gap, z_f0, hz)

    # Slim dark-metal top edge pulls
    for px0, px1, py in (
        (ix1 - 14.0, ix1 - 2.0, iy1 - 1.2),
        (0.5 * (ix1 + ix2) - 8.0, 0.5 * (ix1 + ix2) + 8.0, iy1 - 1.2),
        (0.5 * (ix1 + ix2) - 8.0, 0.5 * (ix1 + ix2) + 8.0, ym - 1.2),
        (ix2 + 2.0, ix2 + 14.0, iy1 - 1.2),
    ):
        b.add_box("pull", "charcoal", px0, px1, py - 0.5, py + 0.5, hz, hz + 1.1)

    return b.to_bytes()


def build_tv_58_inch_obj(
    width: float = 129.8,
    depth: float = 22.0,
    height: float = 79.5,
) -> bytes:
    """Build a 58-inch 16:9 4K Smart TV (128.4 x 72.2 cm active screen + slim bezel + center pedestal stand)."""
    b = ObjBuilder(f"58-inch 16:9 4K Smart TV ({width}x{depth}x{height} cm)")
    hx = width / 2.0
    hz = depth / 2.0

    # 1. Center brushed dark-metal stand plate & neck
    base_w = min(42.0, width * 0.34) / 2.0
    b.add_box("stand_plate", "charcoal", -base_w, base_w, 0.0, 1.0, -hz, hz)
    b.add_box("stand_neck", "charcoal", -6.0, 6.0, 1.0, 7.5, -2.5, 1.0)

    # 2. Ultra-slim 58" display panel (Y = 6.0 .. height, thickness 1.8 cm + rear electronics box)
    panel_y0 = 6.0
    bezel = 0.8
    z_panel_f = 2.2
    z_panel_b = 0.4
    b.add_box("bezel", "charcoal", -hx, hx, panel_y0, height, z_panel_b, z_panel_f)
    b.add_box("rear_housing", "charcoal", -hx * 0.62, hx * 0.62, panel_y0 + 5.0, height - 14.0, -2.4, z_panel_b)

    # 3. Glossy dark OLED display surface on front (+Z)
    b.add_box(
        "screen",
        "black",
        -hx + bezel,
        hx - bezel,
        panel_y0 + bezel + 0.4,
        height - bezel,
        z_panel_f,
        z_panel_f + 0.25,
    )
    return b.to_bytes()


def _point_in_polygon(x: float, y: float, poly: list[tuple[float, float]]) -> bool:
    """Even-odd ray-casting point-in-polygon check."""
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y):
            x_int = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if x < x_int:
                inside = not inside
    return inside


def compute_dormer_roof_intersection_y(
    dormer: dict[str, Any],
    roof_cfg: dict[str, Any],
    outer: bool = False,
) -> float:
    """Compute exact Y coordinate where the 10° dormer plane meets the 40.36° main roof plane."""
    ridge_y = float(roof_cfg.get("ridge_y", 785.0))
    apex = float(roof_cfg.get("apex_theoretical_cm", 470.5))
    main_tan = float(roof_cfg.get("main_slope_tan", 0.85))
    main_pitch = math.radians(float(roof_cfg.get("main_pitch_deg", 40.36)))

    side = str(dormer.get("side", "north")).lower()
    front_h = float(dormer.get("front_ceiling_height", roof_cfg.get("dormer_front_height_cm", 238.0)))
    d_pitch = math.radians(float(dormer.get("pitch_deg", roof_cfg.get("dormer_pitch_deg", 10.0))))
    d_tan = math.tan(d_pitch)
    y_front = float(dormer["y_front_inner"])

    if outer:
        d_thick = float(roof_cfg.get("dormer_roof_thickness_cm", 32.1))
        r_thick = float(roof_cfg.get("roof_structure_thickness_cm", 38.5))
        front_h += d_thick / math.cos(d_pitch)
        apex += r_thick / math.cos(main_pitch)

    # Solve: front_h + d_tan * |y - y_front| = apex - main_tan * |y - ridge_y|
    if side == "north":
        # y in [y_front .. ridge_y]: front_h + d_tan*(y - y_front) = apex - main_tan*(ridge_y - y)
        # (main_tan - d_tan) * y = front_h - d_tan*y_front - apex + main_tan*ridge_y
        num = front_h - d_tan * y_front - apex + main_tan * ridge_y
        return num / (main_tan - d_tan)
    else:
        # y in [ridge_y .. y_front]: front_h + d_tan*(y_front - y) = apex - main_tan*(y - ridge_y)
        # (main_tan - d_tan) * y = apex + main_tan*ridge_y - front_h - d_tan*y_front
        num = apex + main_tan * ridge_y - front_h - d_tan * y_front
        return num / (main_tan - d_tan)


def _finalize_world_mesh(b: ObjBuilder) -> tuple[bytes, float, float, float, float, float, float] | None:
    """Return (obj_bytes, cx, cy, min_z, width, depth, height) from world-coordinate ObjBuilder.

    Ensures vertical height >= 2.0 cm so Sweet Home 3D ModelManager never divides by zero on flat ceilings.
    """
    if not b.verts:
        return None
    xs = [v[0] for v in b.verts]
    zs_up = [v[1] for v in b.verts]
    ys_2d = [v[2] for v in b.verts]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys_2d), max(ys_2d)
    min_z, max_z = min(zs_up), max(zs_up)
    if max_z - min_z < 2.0:
        # Add a tiny 2 cm backing flange at min_x..min_x+0.2 so bounding-box height is >= 2.0 cm
        b.add_box("anchor", "white", min_x, min_x + 0.2, min_z, min_z + 2.0, min_y, min_y + 0.2)
        max_z = max(max_z, min_z + 2.0)

    cx = 0.5 * (min_x + max_x)
    cy = 0.5 * (min_y + max_y)
    width = max_x - min_x
    depth = max_y - min_y
    height = max_z - min_z
    return (b.to_bytes(), cx, cy, min_z, width, depth, height)


def build_room_ceiling_obj(
    room: dict[str, Any],
    roof_cfg: dict[str, Any],
    dormers: list[dict[str, Any]],
    roof_windows: list[dict[str, Any]],
) -> tuple[bytes, float, float, float, float, float, float] | None:
    """Build exact 3D white-painted interior ceiling + Gaubendecken + inner Gaubenwangen + DFF cutouts."""
    ceil_mode = str(room.get("ceiling_mode", "sloped")).lower()
    if ceil_mode == "open":
        return None

    rname = str(room.get("name", ""))
    poly = [(float(p[0]), float(p[1])) for p in room.get("points", [])]
    if len(poly) < 3:
        return None

    ridge_y = float(roof_cfg.get("ridge_y", 785.0))
    apex = float(roof_cfg.get("apex_theoretical_cm", 470.5))
    main_tan = float(roof_cfg.get("main_slope_tan", 0.85))
    ridge_cap_h = float(roof_cfg.get("ridge_clear_height_cm", 466.0))
    qg_y = float(roof_cfg.get("quergiebel_transition_y", 1026.8))
    qg_h = float(roof_cfg.get("quergiebel_ceiling_cm", 265.0))
    flat_h = float(room.get("ceiling_height", roof_cfg.get("flur_suspended_ceiling_cm", 257.0)))
    cap_h = float(room.get("ceiling_cap_cm", ridge_cap_h))

    room_dormers = [d for d in dormers if str(d.get("room", "")) == rname]
    room_dffs = [rw for rw in roof_windows if str(rw.get("room", "")) == rname]

    x_set: set[float] = {round(px, 3) for px, _ in poly}
    y_set: set[float] = {round(py, 3) for _, py in poly}

    min_py = min(py for _, py in poly)
    max_py = max(py for _, py in poly)

    # Global & cap horizontal breaklines
    for cap_val in {ridge_cap_h, cap_h}:
        if apex > cap_val:
            dy_cap = (apex - cap_val) / main_tan
            for yc in (ridge_y - dy_cap, ridge_y + dy_cap):
                if min_py < yc < max_py:
                    y_set.add(round(yc, 3))
    if min_py < ridge_y < max_py:
        y_set.add(round(ridge_y, 3))
    if ceil_mode == "sloped_with_quergiebel" and min_py < qg_y < max_py:
        y_set.add(round(qg_y, 3))

    # Dormer breaklines
    dormer_specs: list[tuple[float, float, float, float, float, float, str]] = []
    for d in room_dormers:
        gx0 = float(d["x_inner_left"])
        gx1 = float(d["x_inner_right"])
        yf = float(d["y_front_inner"])
        yk = float(d["y_kneewall_inner"])
        fh = float(d.get("front_ceiling_height", 238.0))
        dtan = math.tan(math.radians(float(d.get("pitch_deg", 10.0))))
        side = str(d.get("side", "north")).lower()
        yi = compute_dormer_roof_intersection_y(d, roof_cfg, outer=False)
        dormer_specs.append((gx0, gx1, yf, yi, fh, dtan, side))
        x_set.update((round(gx0, 3), round(gx1, 3)))
        for yv in (yf, yk, yi):
            if min_py - 0.1 <= yv <= max_py + 0.1:
                y_set.add(round(yv, 3))
        if cap_h > fh and dtan > 1e-6:
            y_dcap = yf + (cap_h - fh) / dtan if side == "north" else yf - (cap_h - fh) / dtan
            if min_py < y_dcap < max_py:
                y_set.add(round(y_dcap, 3))

    # DFF skylight cut-out rectangles (matching inner reveal of _make_skylight_dff_obj)
    dff_holes: list[tuple[float, float, float, float]] = []
    for rw in room_dffs:
        rx, ry = float(rw["x"]), float(rw["y"])
        rw_w = float(rw["width"])
        sloped_l = float(rw.get("sloped_length", 119.0))
        p_rad = math.radians(float(rw.get("pitch_deg", 40.36)))
        hx = max(10.0, rw_w / 2.0 - 5.5)
        hy = max(10.0, (sloped_l / 2.0 - 5.5) * math.cos(p_rad))
        dx0, dx1 = round(rx - hx, 3), round(rx + hx, 3)
        dy0, dy1 = round(ry - hy, 3), round(ry + hy, 3)
        dff_holes.append((dx0, dx1, dy0, dy1))
        x_set.update((dx0, dx1))
        y_set.update((dy0, dy1))

    xs = sorted(x_set)
    ys = sorted(y_set)

    def eval_z(xm: float, y_eval: float, ym_cell: float) -> float:
        if ceil_mode == "flat":
            return flat_h
        if ceil_mode == "sloped_with_quergiebel" and ym_cell >= qg_y:
            return qg_h
        z_main = min(cap_h, apex - main_tan * abs(y_eval - ridge_y))
        for gx0, gx1, yf, yi, fh, dtan, side in dormer_specs:
            if gx0 < xm < gx1:
                in_y = (yf - 0.1 <= ym_cell <= yi + 0.1) if side == "north" else (yi - 0.1 <= ym_cell <= yf + 0.1)
                if in_y:
                    z_g = fh + dtan * abs(y_eval - yf)
                    return min(cap_h, max(z_main, z_g))
        return z_main

    def is_in_dff(xm: float, ym: float) -> bool:
        return any(dx0 < xm < dx1 and dy0 < ym < dy1 for dx0, dx1, dy0, dy1 in dff_holes)

    b = ObjBuilder(f"Interior 3D ceiling & dormer reveals for {rname}")

    # 1. Ceiling & dormer soffit quads (normals pointing DOWN/INWARD into room)
    for ix in range(len(xs) - 1):
        xa, xb = xs[ix], xs[ix + 1]
        if xb - xa < 0.05:
            continue
        xm = 0.5 * (xa + xb)
        for iy in range(len(ys) - 1):
            ya, yb = ys[iy], ys[iy + 1]
            if yb - ya < 0.05:
                continue
            ym = 0.5 * (ya + yb)
            if not _point_in_polygon(xm, ym, poly) or is_in_dff(xm, ym):
                continue
            za = eval_z(xm, ya, ym)
            zb = eval_z(xm, yb, ym)
            v1 = b.add_vert(xa, za, ya)
            v2 = b.add_vert(xb, za, ya)
            v3 = b.add_vert(xb, zb, yb)
            v4 = b.add_vert(xa, zb, yb)
            b.add_face("ceiling", "white", v1, v2, v3, v4)

    # 2. Inner hanging triangular Gaubenwangen (vertical step faces along x = gx0 and x = gx1)
    for xi in xs[1:-1]:
        for iy in range(len(ys) - 1):
            ya, yb = ys[iy], ys[iy + 1]
            if yb - ya < 0.05:
                continue
            ym = 0.5 * (ya + yb)
            in_l = _point_in_polygon(xi - 0.15, ym, poly)
            in_r = _point_in_polygon(xi + 0.15, ym, poly)
            if not (in_l and in_r):
                continue
            zla = eval_z(xi - 0.15, ya, ym)
            zlb = eval_z(xi - 0.15, yb, ym)
            zra = eval_z(xi + 0.15, ya, ym)
            zrb = eval_z(xi + 0.15, yb, ym)
            if max(abs(zra - zla), abs(zrb - zlb)) < 0.2:
                continue
            if (zra + zrb) > (zla + zlb):
                # Right side is higher (dormer interior) -> face normal points +X into dormer
                v1 = b.add_vert(xi, zra, ya)
                v2 = b.add_vert(xi, zrb, yb)
                v3 = b.add_vert(xi, zlb, yb)
                v4 = b.add_vert(xi, zla, ya)
                b.add_face("gaubenwange_in", "white", v1, v2, v3, v4)
            else:
                # Left side is higher (dormer interior) -> face normal points -X into dormer
                v1 = b.add_vert(xi, zlb, yb)
                v2 = b.add_vert(xi, zla, ya)
                v3 = b.add_vert(xi, zra, ya)
                v4 = b.add_vert(xi, zrb, yb)
                b.add_face("gaubenwange_in", "white", v1, v2, v3, v4)

    # 3. White skylight shaft reveals (DFF-Laibungen) around each DFF cutout
    collar_h = 5.5
    for dx0, dx1, dy0, dy1 in dff_holes:
        xm, ym = 0.5 * (dx0 + dx1), 0.5 * (dy0 + dy1)
        if not _point_in_polygon(xm, ym, poly):
            continue
        z0 = eval_z(xm, dy0, ym)
        z1 = eval_z(xm, dy1, ym)
        # Left reveal (dx0, normal +X)
        b.add_face(
            "dff_reveal",
            "white",
            b.add_vert(dx0, z0 + collar_h, dy0),
            b.add_vert(dx0, z1 + collar_h, dy1),
            b.add_vert(dx0, z1 - 0.5, dy1),
            b.add_vert(dx0, z0 - 0.5, dy0),
        )
        # Right reveal (dx1, normal -X)
        b.add_face(
            "dff_reveal",
            "white",
            b.add_vert(dx1, z1 + collar_h, dy1),
            b.add_vert(dx1, z0 + collar_h, dy0),
            b.add_vert(dx1, z0 - 0.5, dy0),
            b.add_vert(dx1, z1 - 0.5, dy1),
        )
        # North reveal (dy0, normal +Z/South)
        b.add_face(
            "dff_reveal",
            "white",
            b.add_vert(dx1, z0 + collar_h, dy0),
            b.add_vert(dx0, z0 + collar_h, dy0),
            b.add_vert(dx0, z0 - 0.5, dy0),
            b.add_vert(dx1, z0 - 0.5, dy0),
        )
        # South reveal (dy1, normal -Z/North)
        b.add_face(
            "dff_reveal",
            "white",
            b.add_vert(dx0, z1 + collar_h, dy1),
            b.add_vert(dx1, z1 + collar_h, dy1),
            b.add_vert(dx1, z1 - 0.5, dy1),
            b.add_vert(dx0, z1 - 0.5, dy1),
        )

    return _finalize_world_mesh(b)


def build_dormer_exterior_obj(
    dormer: dict[str, Any],
    roof_cfg: dict[str, Any],
) -> tuple[bytes, float, float, float, float, float, float] | None:
    """Build 3D exterior copper-clad Schleppgaube (10° standing-seam roof + fascia + exterior triangular cheeks)."""
    ridge_y = float(roof_cfg.get("ridge_y", 785.0))
    apex = float(roof_cfg.get("apex_theoretical_cm", 470.5))
    main_tan = float(roof_cfg.get("main_slope_tan", 0.85))
    d_thick = float(roof_cfg.get("dormer_roof_thickness_cm", 32.1))
    cheek_w = float(roof_cfg.get("dormer_cheek_outer_thickness_cm", 25.0))

    gx0 = float(dormer["x_inner_left"])
    gx1 = float(dormer["x_inner_right"])
    yf_in = float(dormer["y_front_inner"])
    yf_out = float(dormer["y_front_outer"])
    fh = float(dormer.get("front_ceiling_height", 238.0))
    d_pitch = math.radians(float(dormer.get("pitch_deg", 10.0)))
    dtan = math.tan(d_pitch)
    side = str(dormer.get("side", "north")).lower()

    v_thick = d_thick / math.cos(d_pitch)
    yi_out = compute_dormer_roof_intersection_y(dormer, roof_cfg, outer=True)
    overhang_front = 6.0
    overhang_side = 4.0
    yf_eaves = yf_out - overhang_front if side == "north" else yf_out + overhang_front

    def z_g_bot(y: float) -> float:
        dist = (y - yf_in) if side == "north" else (yf_in - y)
        return fh + dtan * dist

    def z_g_top(y: float) -> float:
        return z_g_bot(y) + v_thick

    def z_cheek_bot(y: float) -> float:
        # Stay cleanly above interior ceiling Z_roof(y) + 1.5 cm and above front/cheek masonry walls (238 cm)
        z_r = apex - main_tan * abs(y - ridge_y) + 1.5
        in_front_wall = (y <= yf_in + 8.5) if side == "north" else (y >= yf_in - 8.5)
        if in_front_wall:
            return max(fh, z_r)
        return max(98.0, z_r)

    b = ObjBuilder(f"Exterior copper Schleppgaube {dormer['id']}")

    rx0 = gx0 - cheek_w - overhang_side
    rx1 = gx1 + cheek_w + overhang_side
    ya_r, yb_r = (yf_eaves, yi_out) if side == "north" else (yi_out, yf_eaves)

    # 1. Sloped 10° copper dormer roof slab (top, underside overhang, 4 perimeter edges)
    zta, ztb = z_g_top(ya_r), z_g_top(yb_r)
    zba, zbb = z_g_bot(ya_r) + 1.0, z_g_bot(yb_r) + 1.0
    vt1 = b.add_vert(rx0, zta, ya_r)
    vt2 = b.add_vert(rx1, zta, ya_r)
    vt3 = b.add_vert(rx1, ztb, yb_r)
    vt4 = b.add_vert(rx0, ztb, yb_r)
    vb1 = b.add_vert(rx0, zba, ya_r)
    vb2 = b.add_vert(rx1, zba, ya_r)
    vb3 = b.add_vert(rx1, zbb, yb_r)
    vb4 = b.add_vert(rx0, zbb, yb_r)
    # Top (+Y), Bottom (-Y), South(+Z), North(-Z), East(+X), West(-X)
    b.add_face("gaubendach", "bronze", vt4, vt3, vt2, vt1)
    b.add_face("gaubendach_uk", "bronze", vb1, vb2, vb3, vb4)
    b.add_face("gaubendach_edge", "bronze", vb4, vb3, vt3, vt4)
    b.add_face("gaubendach_edge", "bronze", vb2, vb1, vt1, vt2)
    b.add_face("gaubendach_edge", "bronze", vb3, vb2, vt2, vt3)
    b.add_face("gaubendach_edge", "bronze", vb1, vb4, vt4, vt1)

    # 2. Front copper fascia directly above 238 cm white dormer front wall
    fy0, fy1 = (yf_out, yf_in) if side == "north" else (yf_in, yf_out)
    b.add_box("fascia", "bronze", gx0 - cheek_w, gx1 + cheek_w, fh, min(zba, zbb) + 2.0, fy0, fy1)

    # 3. Left & Right copper-clad exterior triangular cheeks (sampled in strips so bottom hugs roof slope)
    n_seg = 12
    ys_c = [yf_out + (yi_out - yf_out) * k / n_seg for k in range(n_seg + 1)]
    if side == "south":
        ys_c.reverse()  # keep ascending Y order ya < yb

    for cx0, cx1 in ((gx0 - cheek_w, gx0 - 0.4), (gx1 + 0.4, gx1 + cheek_w)):
        for k in range(len(ys_c) - 1):
            ya, yb = ys_c[k], ys_c[k + 1]
            z_bot_a, z_bot_b = z_cheek_bot(ya), z_cheek_bot(yb)
            z_top_a, z_top_b = z_g_bot(ya) + 2.0, z_g_bot(yb) + 2.0
            if max(z_top_a - z_bot_a, z_top_b - z_bot_b) <= 0.5:
                continue
            z_bot_a = min(z_bot_a, z_top_a - 0.3)
            z_bot_b = min(z_bot_b, z_top_b - 0.3)
            c1 = b.add_vert(cx0, z_bot_a, ya)
            c2 = b.add_vert(cx1, z_bot_a, ya)
            c3 = b.add_vert(cx1, z_bot_b, yb)
            c4 = b.add_vert(cx0, z_bot_b, yb)
            c5 = b.add_vert(cx0, z_top_a, ya)
            c6 = b.add_vert(cx1, z_top_a, ya)
            c7 = b.add_vert(cx1, z_top_b, yb)
            c8 = b.add_vert(cx0, z_top_b, yb)
            # Outer left (-X), outer right (+X), front/back caps, bottom
            b.add_face("cheek_cu", "bronze", c1, c4, c8, c5)
            b.add_face("cheek_cu", "bronze", c3, c2, c6, c7)
            b.add_face("cheek_cu", "bronze", c4, c3, c7, c8)
            b.add_face("cheek_cu", "bronze", c2, c1, c5, c6)

    return _finalize_world_mesh(b)


def build_exterior_main_roof_obj(
    plan: dict[str, Any],
) -> tuple[bytes, float, float, float, float, float, float] | None:
    """Build toggleable exterior Frankfurter Pfanne tiled roof + Quergiebel roof (with Gauben/DFF/Terrasse cutouts)."""
    roof_cfg = plan.get("roof_geometry", {})
    ridge_y = float(roof_cfg.get("ridge_y", 785.0))
    apex = float(roof_cfg.get("apex_theoretical_cm", 470.5))
    main_tan = float(roof_cfg.get("main_slope_tan", 0.85))
    main_pitch = math.radians(float(roof_cfg.get("main_pitch_deg", 40.36)))
    r_thick = float(roof_cfg.get("roof_structure_thickness_cm", 38.5))
    v_offset = r_thick / math.cos(main_pitch)  # ~50.5 cm vertical thickness
    qg_y = float(roof_cfg.get("quergiebel_transition_y", 1026.8))
    qg_h = float(roof_cfg.get("quergiebel_ceiling_cm", 265.0)) + r_thick
    cheek_w = float(roof_cfg.get("dormer_cheek_outer_thickness_cm", 25.0))

    # Building outer X/Y envelope
    x_min, x_max = 0.0, 1786.0
    y_min, y_max = 324.0, 1298.0
    y_south_eaves = 1245.0

    cutouts: list[tuple[float, float, float, float]] = [
        # Stairwell core (North-center)
        (715.0, 1070.0, 0.0, 635.0),
        # Roof terrace loggia (North-East)
        (1454.0, 1705.0, 300.0, 562.0),
    ]
    for d in plan.get("dormers", []):
        gx0 = float(d["x_inner_left"]) - cheek_w
        gx1 = float(d["x_inner_right"]) + cheek_w
        yf_out = float(d["y_front_outer"])
        yi_out = compute_dormer_roof_intersection_y(d, roof_cfg, outer=True)
        cutouts.append((round(gx0, 2), round(gx1, 2), round(min(yf_out, yi_out), 2), round(max(yf_out, yi_out), 2)))

    for rw in plan.get("roof_windows", []):
        rx, ry = float(rw["x"]), float(rw["y"])
        rw_w = float(rw["width"])
        sloped_l = float(rw.get("sloped_length", 119.0))
        p_rad = math.radians(float(rw.get("pitch_deg", 40.36)))
        hx = rw_w / 2.0 - 1.0
        hy = (sloped_l / 2.0) * math.cos(p_rad) - 1.0
        cutouts.append((round(rx - hx, 2), round(rx + hx, 2), round(ry - hy, 2), round(ry + hy, 2)))

    x_set: set[float] = {x_min, 985.0, x_max}
    y_set: set[float] = {y_min, ridge_y, qg_y, y_south_eaves, y_max}
    for cx0, cx1, cy0, cy1 in cutouts:
        if x_min < cx0 < x_max:
            x_set.add(cx0)
        if x_min < cx1 < x_max:
            x_set.add(cx1)
        if y_min < cy0 < y_max:
            y_set.add(cy0)
        if y_min < cy1 < y_max:
            y_set.add(cy1)

    xs = sorted(x_set)
    ys = sorted(y_set)
    b = ObjBuilder("Exterior tiled roof (Frankfurter Pfanne) + Quergiebel")
    slab_t = 6.0

    def z_outer(xm: float, y: float, ym: float) -> float:
        if xm >= 985.0 and ym >= qg_y:
            return qg_h
        return apex + v_offset - main_tan * abs(y - ridge_y)

    for ix in range(len(xs) - 1):
        xa, xb = xs[ix], xs[ix + 1]
        xm = 0.5 * (xa + xb)
        for iy in range(len(ys) - 1):
            ya, yb = ys[iy], ys[iy + 1]
            ym = 0.5 * (ya + yb)
            # West of Quergiebel (x < 985), roof stops at South eaves (y = 1245)
            if xm < 985.0 and ym > y_south_eaves:
                continue
            if any(cx0 < xm < cx1 and cy0 < ym < cy1 for cx0, cx1, cy0, cy1 in cutouts):
                continue
            za = z_outer(xm, ya, ym)
            zb = z_outer(xm, yb, ym)
            vt1 = b.add_vert(xa, za, ya)
            vt2 = b.add_vert(xb, za, ya)
            vt3 = b.add_vert(xb, zb, yb)
            vt4 = b.add_vert(xa, zb, yb)
            vb1 = b.add_vert(xa, za - slab_t, ya)
            vb2 = b.add_vert(xb, za - slab_t, ya)
            vb3 = b.add_vert(xb, zb - slab_t, yb)
            vb4 = b.add_vert(xa, zb - slab_t, yb)
            b.add_face("roof_tiles", "redbrick", vt4, vt3, vt2, vt1)
            b.add_face("roof_soffit", "redbrick", vb1, vb2, vb3, vb4)

    return _finalize_world_mesh(b)
