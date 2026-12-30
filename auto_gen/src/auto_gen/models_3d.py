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

    def __init__(self, comment: str = "Procedural 3D model", uv_repeat_cm: float | None = None) -> None:
        self.comment = comment
        self.uv_repeat_cm = uv_repeat_cm
        self.verts: list[tuple[float, float, float]] = []
        self.uvs: list[tuple[float, float]] = []
        self.groups: dict[tuple[str, str], list[tuple[int, ...]]] = {}
        self.uv_groups: dict[tuple[str, str], list[tuple[tuple[int, int], ...]]] = {}

    def add_vert(self, x: float, y: float, z: float) -> int:
        self.verts.append((x, y, z))
        return len(self.verts)

    def add_uv(self, u: float, v: float) -> int:
        self.uvs.append((u, v))
        return len(self.uvs)

    def add_face(self, group: str, mtl: str, *indices: int) -> None:
        key = (group, mtl)
        if key not in self.groups:
            self.groups[key] = []
        self.groups[key].append(indices)

    def add_uv_face(self, group: str, mtl: str, *v_uv_pairs: tuple[int, int]) -> None:
        key = (group, mtl)
        if key not in self.uv_groups:
            self.uv_groups[key] = []
        self.uv_groups[key].append(v_uv_pairs)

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
        if self.uv_repeat_cm and self.uv_repeat_cm > 0.0:
            rep = self.uv_repeat_cm
            ux0, ux1 = x0 / rep, x1 / rep
            uy0, uy1 = y0 / rep, y1 / rep
            uz0, uz1 = z0 / rep, z1 / rep
            txy00, txy10, txy11, txy01 = self.add_uv(ux0, uy0), self.add_uv(ux1, uy0), self.add_uv(ux1, uy1), self.add_uv(ux0, uy1)
            tzy00, tzy10, tzy11, tzy01 = self.add_uv(uz0, uy0), self.add_uv(uz1, uy0), self.add_uv(uz1, uy1), self.add_uv(uz0, uy1)
            txz00, txz10, txz11, txz01 = self.add_uv(ux0, uz0), self.add_uv(ux1, uz0), self.add_uv(ux1, uz1), self.add_uv(ux0, uz1)
            self.add_uv_face(group, mtl, (v4, txy00), (v3, txy10), (v7, txy11), (v8, txy01))
            self.add_uv_face(group, mtl, (v2, txy10), (v1, txy00), (v5, txy01), (v6, txy11))
            self.add_uv_face(group, mtl, (v3, tzy10), (v2, tzy00), (v6, tzy01), (v7, tzy11))
            self.add_uv_face(group, mtl, (v1, tzy00), (v4, tzy10), (v8, tzy11), (v5, tzy01))
            self.add_uv_face(group, mtl, (v8, txz01), (v7, txz11), (v6, txz10), (v5, txz00))
            self.add_uv_face(group, mtl, (v1, txz00), (v2, txz10), (v3, txz11), (v4, txz01))
            return
        # Front (+Z), Back (-Z), Right (+X), Left (-X), Top (+Y), Bottom (-Y)
        self.add_face(group, mtl, v4, v3, v7, v8)
        self.add_face(group, mtl, v2, v1, v5, v6)
        self.add_face(group, mtl, v3, v2, v6, v7)
        self.add_face(group, mtl, v1, v4, v8, v5)
        self.add_face(group, mtl, v8, v7, v6, v5)
        self.add_face(group, mtl, v1, v2, v3, v4)

    def add_cylinder_y(
        self,
        group: str,
        mtl: str,
        xc: float,
        zc: float,
        r_bot: float,
        r_top: float,
        y0: float,
        y1: float,
        n_sides: int = 12,
    ) -> None:
        """Vertical cylinder or frustum along Y with strict outward CCW winding."""
        if y1 <= y0 or (r_bot <= 0.0 and r_top <= 0.0):
            return
        bot_ring: list[int] = []
        top_ring: list[int] = []
        for k in range(n_sides):
            ang = 2.0 * math.pi * k / n_sides
            ca, sa = math.cos(ang), math.sin(ang)
            bot_ring.append(self.add_vert(xc + r_bot * ca, y0, zc - r_bot * sa))
            top_ring.append(self.add_vert(xc + r_top * ca, y1, zc - r_top * sa))
        for k in range(n_sides):
            kn = (k + 1) % n_sides
            self.add_face(group, mtl, bot_ring[k], bot_ring[kn], top_ring[kn], top_ring[k])
        self.add_face(group, mtl, *top_ring)
        self.add_face(group, mtl, *reversed(bot_ring))

    def add_open_tube_y(
        self,
        group_out: str,
        mtl_out: str,
        group_baffle: str,
        mtl_baffle: str,
        xc: float,
        zc: float,
        r_in: float,
        r_out: float,
        y0: float,
        y1: float,
        y_emit: float,
        n_sides: int = 16,
    ) -> None:
        """Open-bottom, closed-top cylindrical spotlight housing for physical raytraced directional light cones."""
        if y1 <= y0 or r_out <= r_in or r_in <= 0.0:
            return
        y_em = max(y0 + 0.2, min(y1 - 0.1, y_emit))
        bot_o: list[int] = []
        top_o: list[int] = []
        bot_i: list[int] = []
        top_i: list[int] = []
        for k in range(n_sides):
            ang = 2.0 * math.pi * k / n_sides
            ca, sa = math.cos(ang), math.sin(ang)
            bot_o.append(self.add_vert(xc + r_out * ca, y0, zc - r_out * sa))
            top_o.append(self.add_vert(xc + r_out * ca, y1, zc - r_out * sa))
            bot_i.append(self.add_vert(xc + r_in * ca, y0, zc - r_in * sa))
            top_i.append(self.add_vert(xc + r_in * ca, y_em, zc - r_in * sa))
        vc_top = self.add_vert(xc, y1, zc)
        vc_em = self.add_vert(xc, y_em, zc)
        for k in range(n_sides):
            kn = (k + 1) % n_sides
            self.add_face(group_out, mtl_out, bot_o[k], bot_o[kn], top_o[kn], top_o[k])
            self.add_face(group_baffle, mtl_baffle, bot_i[k], top_i[k], top_i[kn], bot_i[kn])
            self.add_face(group_out, mtl_out, bot_o[k], bot_i[k], bot_i[kn], bot_o[kn])
            # Explicit watertight double-sided triangle fan caps (prevents any upward ray leakage)
            self.add_face(group_out, mtl_out, vc_top, top_o[k], top_o[kn])
            self.add_face(group_out, mtl_out, vc_top, top_o[kn], top_o[k])
            self.add_face("emitter", "bone", vc_em, top_i[kn], top_i[k])

    def add_aimed_open_tube(
        self,
        group_out: str,
        mtl_out: str,
        group_baffle: str,
        mtl_baffle: str,
        xc: float,
        y_top: float,
        z_top: float,
        tilt_rad: float,
        tube_len: float,
        r_in: float,
        r_out: float,
        n_sides: int = 14,
    ) -> tuple[float, float, float]:
        """Open-aperture cylindrical spotlight head tilted from -Y toward +Z by tilt_rad."""
        ct, st = math.cos(tilt_rad), math.sin(tilt_rad)

        def ring_pt(s_dist: float, rad: float, ca: float, sa: float) -> int:
            px = xc + rad * ca
            py = y_top - s_dist * ct + rad * sa * st
            pz = z_top + s_dist * st + rad * sa * ct
            return self.add_vert(px, py, pz)

        s_emit = 0.55
        top_o, bot_o, top_i, bot_i = [], [], [], []
        for k in range(n_sides):
            ang = 2.0 * math.pi * k / n_sides
            ca, sa = math.cos(ang), math.sin(ang)
            top_o.append(ring_pt(0.0, r_out, ca, sa))
            bot_o.append(ring_pt(tube_len, r_out, ca, sa))
            top_i.append(ring_pt(s_emit, r_in, ca, sa))
            bot_i.append(ring_pt(tube_len, r_in, ca, sa))
        vc_top = self.add_vert(xc, y_top, z_top)
        vc_em = self.add_vert(xc, y_top - s_emit * ct, z_top + s_emit * st)
        for k in range(n_sides):
            kn = (k + 1) % n_sides
            self.add_face(group_out, mtl_out, bot_o[k], bot_o[kn], top_o[kn], top_o[k])
            self.add_face(group_baffle, mtl_baffle, bot_i[k], top_i[k], top_i[kn], bot_i[kn])
            self.add_face(group_out, mtl_out, bot_o[k], bot_i[k], bot_i[kn], bot_o[kn])
            self.add_face(group_out, mtl_out, vc_top, top_o[k], top_o[kn])
            self.add_face(group_out, mtl_out, vc_top, top_o[kn], top_o[k])
            self.add_face("emitter", "bone", vc_em, top_i[kn], top_i[k])

        s_light = min(tube_len * 0.36, s_emit + 1.65)
        return (xc, y_top - s_light * ct, z_top + s_light * st)

    def add_cylinder_z(
        self,
        group: str,
        mtl: str,
        xc: float,
        yc: float,
        r: float,
        z0: float,
        z1: float,
        n_sides: int = 12,
    ) -> None:
        """Horizontal cylinder along Z (z0 < z1) with strict outward CCW winding."""
        if z1 <= z0 or r <= 0.0:
            return
        back_ring: list[int] = []
        front_ring: list[int] = []
        for k in range(n_sides):
            ang = 2.0 * math.pi * k / n_sides
            ca, sa = math.cos(ang), math.sin(ang)
            back_ring.append(self.add_vert(xc + r * ca, yc + r * sa, z0))
            front_ring.append(self.add_vert(xc + r * ca, yc + r * sa, z1))
        for k in range(n_sides):
            kn = (k + 1) % n_sides
            self.add_face(group, mtl, back_ring[k], back_ring[kn], front_ring[kn], front_ring[k])
        self.add_face(group, mtl, *front_ring)
        self.add_face(group, mtl, *reversed(back_ring))

    def add_cylinder_x(
        self,
        group: str,
        mtl: str,
        yc: float,
        zc: float,
        r_left: float,
        r_right: float,
        x0: float,
        x1: float,
        n_sides: int = 18,
    ) -> None:
        """Horizontal cylinder or frustum along X (x0 < x1) with strict outward CCW winding."""
        if x1 <= x0 or (r_left <= 0.0 and r_right <= 0.0):
            return
        left_ring: list[int] = []
        right_ring: list[int] = []
        for k in range(n_sides):
            ang = 2.0 * math.pi * k / n_sides
            ca, sa = math.cos(ang), math.sin(ang)
            # Viewing from +X: Y is up (+ca -> +sa), Z is left/right -> e1=(0,1,0), e2=(0,0,1), e1 x e2 = (+1,0,0)
            left_ring.append(self.add_vert(x0, yc + r_left * ca, zc + r_left * sa))
            right_ring.append(self.add_vert(x1, yc + r_right * ca, zc + r_right * sa))
        for k in range(n_sides):
            kn = (k + 1) % n_sides
            self.add_face(group, mtl, left_ring[k], right_ring[k], right_ring[kn], left_ring[kn])
        self.add_face(group, mtl, *right_ring)
        self.add_face(group, mtl, *reversed(left_ring))

    def add_swept_tube(
        self,
        group: str,
        mtl: str,
        pts: list[tuple[float, float, float]],
        radius: float,
        n_sides: int = 14,
        cap_ends: bool = True,
    ) -> None:
        """Watertight circular tube swept along a 3D polyline (for curved spouts & flexible shower hoses)."""
        if len(pts) < 2 or radius <= 0.0:
            return
        rings: list[list[int]] = []
        prev_n = (0.0, 0.0, 1.0)
        for i, (px, py, pz) in enumerate(pts):
            if i == 0:
                tx, ty, tz = pts[1][0] - px, pts[1][1] - py, pts[1][2] - pz
            elif i == len(pts) - 1:
                tx, ty, tz = px - pts[i - 1][0], py - pts[i - 1][1], pz - pts[i - 1][2]
            else:
                tx, ty, tz = pts[i + 1][0] - pts[i - 1][0], pts[i + 1][1] - pts[i - 1][1], pts[i + 1][2] - pts[i - 1][2]
            tl = max(1e-6, math.sqrt(tx * tx + ty * ty + tz * tz))
            tx, ty, tz = tx / tl, ty / tl, tz / tl

            # Project previous normal perpendicular to tangent (parallel transport avoids twist!)
            dot_tn = prev_n[0] * tx + prev_n[1] * ty + prev_n[2] * tz
            nx, ny, nz = prev_n[0] - dot_tn * tx, prev_n[1] - dot_tn * ty, prev_n[2] - dot_tn * tz
            nl = math.sqrt(nx * nx + ny * ny + nz * nz)
            if nl < 1e-4:
                ref = (1.0, 0.0, 0.0) if abs(tx) < 0.85 else (0.0, 1.0, 0.0)
                nx = ty * ref[2] - tz * ref[1]
                ny = tz * ref[0] - tx * ref[2]
                nz = tx * ref[1] - ty * ref[0]
                nl = max(1e-6, math.sqrt(nx * nx + ny * ny + nz * nz))
            nx, ny, nz = nx / nl, ny / nl, nz / nl
            prev_n = (nx, ny, nz)
            # Binormal b = t x n
            bx = ty * nz - tz * ny
            by = tz * nx - tx * nz
            bz = tx * ny - ty * nx

            ring: list[int] = []
            for k in range(n_sides):
                ang = 2.0 * math.pi * k / n_sides
                ca, sa = math.cos(ang), math.sin(ang)
                vx = px + radius * (ca * nx + sa * bx)
                vy = py + radius * (ca * ny + sa * by)
                vz = pz + radius * (ca * nz + sa * bz)
                ring.append(self.add_vert(vx, vy, vz))
            rings.append(ring)

        for i in range(len(rings) - 1):
            ra, rb = rings[i], rings[i + 1]
            for k in range(n_sides):
                kn = (k + 1) % n_sides
                self.add_face(group, mtl, ra[k], rb[k], rb[kn], ra[kn])
        if cap_ends:
            self.add_face(group, mtl, *reversed(rings[0]))
            self.add_face(group, mtl, *rings[-1])

    def add_uv_box(
        self,
        group: str,
        mtl: str,
        x0: float,
        x1: float,
        y0: float,
        y1: float,
        z0: float,
        z1: float,
        rep_u: float,
        rep_v: float,
    ) -> None:
        """Box with explicit anisotropic world/local planar UV coordinates (rep_u cm horizontally, rep_v cm vertically)."""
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
        ux0, ux1 = x0 / rep_u, x1 / rep_u
        uy0, uy1 = y0 / rep_v, y1 / rep_v
        uz0_u, uz1_u = z0 / rep_u, z1 / rep_u
        uz0_v, uz1_v = z0 / rep_v, z1 / rep_v
        txy00, txy10, txy11, txy01 = self.add_uv(ux0, uy0), self.add_uv(ux1, uy0), self.add_uv(ux1, uy1), self.add_uv(ux0, uy1)
        tzy00, tzy10, tzy11, tzy01 = self.add_uv(uz0_u, uy0), self.add_uv(uz1_u, uy0), self.add_uv(uz1_u, uy1), self.add_uv(uz0_u, uy1)
        txz00, txz10, txz11, txz01 = self.add_uv(ux0, uz0_v), self.add_uv(ux1, uz0_v), self.add_uv(ux1, uz1_v), self.add_uv(ux0, uz1_v)
        self.add_uv_face(group, mtl, (v4, txy00), (v3, txy10), (v7, txy11), (v8, txy01))
        self.add_uv_face(group, mtl, (v2, txy10), (v1, txy00), (v5, txy01), (v6, txy11))
        self.add_uv_face(group, mtl, (v3, tzy10), (v2, tzy00), (v6, tzy01), (v7, tzy11))
        self.add_uv_face(group, mtl, (v1, tzy00), (v4, tzy10), (v8, tzy11), (v5, tzy01))
        self.add_uv_face(group, mtl, (v8, txz01), (v7, txz11), (v6, txz10), (v5, txz00))
        self.add_uv_face(group, mtl, (v1, txz00), (v2, txz10), (v3, txz11), (v4, txz01))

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

    def add_z_slanted_prism(
        self,
        group: str,
        mtl: str,
        x0: float,
        x1: float,
        y0: float,
        y1: float,
        zb0: float,
        zb1: float,
        zt0: float,
        zt1: float,
    ) -> None:
        """Hexahedron whose Z interval shifts linearly from [zb0..zb1] at y0 to [zt0..zt1] at y1."""
        if x1 <= x0 or y1 <= y0 or zb1 <= zb0 or zt1 <= zt0:
            return
        v1 = self.add_vert(x0, y0, zb0)
        v2 = self.add_vert(x1, y0, zb0)
        v3 = self.add_vert(x1, y0, zb1)
        v4 = self.add_vert(x0, y0, zb1)
        v5 = self.add_vert(x0, y1, zt0)
        v6 = self.add_vert(x1, y1, zt0)
        v7 = self.add_vert(x1, y1, zt1)
        v8 = self.add_vert(x0, y1, zt1)
        self.add_face(group, mtl, v4, v3, v7, v8)
        self.add_face(group, mtl, v2, v1, v5, v6)
        self.add_face(group, mtl, v3, v2, v6, v7)
        self.add_face(group, mtl, v1, v4, v8, v5)
        self.add_face(group, mtl, v8, v7, v6, v5)
        self.add_face(group, mtl, v1, v2, v3, v4)

    def add_cylinder_y(
        self,
        group: str,
        mtl: str,
        xc: float,
        zc: float,
        r_bot: float,
        r_top: float,
        y0: float,
        y1: float,
        n_sides: int = 12,
    ) -> None:
        """Vertical cylinder or frustum along Y with strict outward CCW winding."""
        if y1 <= y0 or (r_bot <= 0.0 and r_top <= 0.0):
            return
        bot_ring: list[int] = []
        top_ring: list[int] = []
        for k in range(n_sides):
            ang = 2.0 * math.pi * k / n_sides
            ca, sa = math.cos(ang), math.sin(ang)
            bot_ring.append(self.add_vert(xc + r_bot * ca, y0, zc - r_bot * sa))
            top_ring.append(self.add_vert(xc + r_top * ca, y1, zc - r_top * sa))
        for k in range(n_sides):
            kn = (k + 1) % n_sides
            self.add_face(group, mtl, bot_ring[k], bot_ring[kn], top_ring[kn], top_ring[k])
        self.add_face(group, mtl, *top_ring)
        self.add_face(group, mtl, *reversed(bot_ring))

    def add_open_tube_y(
        self,
        group_out: str,
        mtl_out: str,
        group_baffle: str,
        mtl_baffle: str,
        xc: float,
        zc: float,
        r_in: float,
        r_out: float,
        y0: float,
        y1: float,
        y_emit: float,
        n_sides: int = 16,
    ) -> None:
        """Open-bottom, closed-top cylindrical spotlight housing for physical raytraced directional light cones."""
        if y1 <= y0 or r_out <= r_in or r_in <= 0.0:
            return
        y_em = max(y0 + 0.2, min(y1 - 0.1, y_emit))
        bot_o: list[int] = []
        top_o: list[int] = []
        bot_i: list[int] = []
        top_i: list[int] = []
        for k in range(n_sides):
            ang = 2.0 * math.pi * k / n_sides
            ca, sa = math.cos(ang), math.sin(ang)
            bot_o.append(self.add_vert(xc + r_out * ca, y0, zc - r_out * sa))
            top_o.append(self.add_vert(xc + r_out * ca, y1, zc - r_out * sa))
            bot_i.append(self.add_vert(xc + r_in * ca, y0, zc - r_in * sa))
            top_i.append(self.add_vert(xc + r_in * ca, y_em, zc - r_in * sa))
        vc_top = self.add_vert(xc, y1, zc)
        vc_em = self.add_vert(xc, y_em, zc)
        for k in range(n_sides):
            kn = (k + 1) % n_sides
            self.add_face(group_out, mtl_out, bot_o[k], bot_o[kn], top_o[kn], top_o[k])
            self.add_face(group_baffle, mtl_baffle, bot_i[k], top_i[k], top_i[kn], bot_i[kn])
            self.add_face(group_out, mtl_out, bot_o[k], bot_i[k], bot_i[kn], bot_o[kn])
            # Explicit watertight double-sided triangle fan caps (prevents any upward ray leakage)
            self.add_face(group_out, mtl_out, vc_top, top_o[k], top_o[kn])
            self.add_face(group_out, mtl_out, vc_top, top_o[kn], top_o[k])
            self.add_face("emitter", "bone", vc_em, top_i[kn], top_i[k])

    def add_aimed_open_tube(
        self,
        group_out: str,
        mtl_out: str,
        group_baffle: str,
        mtl_baffle: str,
        xc: float,
        y_top: float,
        z_top: float,
        tilt_rad: float,
        tube_len: float,
        r_in: float,
        r_out: float,
        n_sides: int = 14,
    ) -> tuple[float, float, float]:
        """Open-aperture cylindrical spotlight head tilted from -Y toward +Z by tilt_rad."""
        ct, st = math.cos(tilt_rad), math.sin(tilt_rad)

        def ring_pt(s_dist: float, rad: float, ca: float, sa: float) -> int:
            px = xc + rad * ca
            py = y_top - s_dist * ct + rad * sa * st
            pz = z_top + s_dist * st + rad * sa * ct
            return self.add_vert(px, py, pz)

        s_emit = 0.55
        top_o, bot_o, top_i, bot_i = [], [], [], []
        for k in range(n_sides):
            ang = 2.0 * math.pi * k / n_sides
            ca, sa = math.cos(ang), math.sin(ang)
            top_o.append(ring_pt(0.0, r_out, ca, sa))
            bot_o.append(ring_pt(tube_len, r_out, ca, sa))
            top_i.append(ring_pt(s_emit, r_in, ca, sa))
            bot_i.append(ring_pt(tube_len, r_in, ca, sa))
        vc_top = self.add_vert(xc, y_top, z_top)
        vc_em = self.add_vert(xc, y_top - s_emit * ct, z_top + s_emit * st)
        for k in range(n_sides):
            kn = (k + 1) % n_sides
            self.add_face(group_out, mtl_out, bot_o[k], bot_o[kn], top_o[kn], top_o[k])
            self.add_face(group_baffle, mtl_baffle, bot_i[k], top_i[k], top_i[kn], bot_i[kn])
            self.add_face(group_out, mtl_out, bot_o[k], bot_i[k], bot_i[kn], bot_o[kn])
            self.add_face(group_out, mtl_out, vc_top, top_o[k], top_o[kn])
            self.add_face(group_out, mtl_out, vc_top, top_o[kn], top_o[k])
            self.add_face("emitter", "bone", vc_em, top_i[kn], top_i[k])

        s_light = min(tube_len * 0.36, s_emit + 1.65)
        return (xc, y_top - s_light * ct, z_top + s_light * st)

    def add_cylinder_z(
        self,
        group: str,
        mtl: str,
        xc: float,
        yc: float,
        r: float,
        z0: float,
        z1: float,
        n_sides: int = 12,
    ) -> None:
        """Horizontal cylinder along Z (z0 < z1) with strict outward CCW winding."""
        if z1 <= z0 or r <= 0.0:
            return
        back_ring: list[int] = []
        front_ring: list[int] = []
        for k in range(n_sides):
            ang = 2.0 * math.pi * k / n_sides
            ca, sa = math.cos(ang), math.sin(ang)
            back_ring.append(self.add_vert(xc + r * ca, yc + r * sa, z0))
            front_ring.append(self.add_vert(xc + r * ca, yc + r * sa, z1))
        for k in range(n_sides):
            kn = (k + 1) % n_sides
            self.add_face(group, mtl, back_ring[k], back_ring[kn], front_ring[kn], front_ring[k])
        self.add_face(group, mtl, *front_ring)
        self.add_face(group, mtl, *reversed(back_ring))

    def add_cylinder_x(
        self,
        group: str,
        mtl: str,
        yc: float,
        zc: float,
        r_left: float,
        r_right: float,
        x0: float,
        x1: float,
        n_sides: int = 18,
    ) -> None:
        """Horizontal cylinder or frustum along X (x0 < x1) with strict outward CCW winding."""
        if x1 <= x0 or (r_left <= 0.0 and r_right <= 0.0):
            return
        left_ring: list[int] = []
        right_ring: list[int] = []
        for k in range(n_sides):
            ang = 2.0 * math.pi * k / n_sides
            ca, sa = math.cos(ang), math.sin(ang)
            # Viewing from +X: Y is up (+ca -> +sa), Z is left/right -> e1=(0,1,0), e2=(0,0,1), e1 x e2 = (+1,0,0)
            left_ring.append(self.add_vert(x0, yc + r_left * ca, zc + r_left * sa))
            right_ring.append(self.add_vert(x1, yc + r_right * ca, zc + r_right * sa))
        for k in range(n_sides):
            kn = (k + 1) % n_sides
            self.add_face(group, mtl, left_ring[k], right_ring[k], right_ring[kn], left_ring[kn])
        self.add_face(group, mtl, *right_ring)
        self.add_face(group, mtl, *reversed(left_ring))

    def add_swept_tube(
        self,
        group: str,
        mtl: str,
        pts: list[tuple[float, float, float]],
        radius: float,
        n_sides: int = 14,
        cap_ends: bool = True,
    ) -> None:
        """Watertight circular tube swept along a 3D polyline (for curved spouts & flexible shower hoses)."""
        if len(pts) < 2 or radius <= 0.0:
            return
        rings: list[list[int]] = []
        prev_n = (0.0, 0.0, 1.0)
        for i, (px, py, pz) in enumerate(pts):
            if i == 0:
                tx, ty, tz = pts[1][0] - px, pts[1][1] - py, pts[1][2] - pz
            elif i == len(pts) - 1:
                tx, ty, tz = px - pts[i - 1][0], py - pts[i - 1][1], pz - pts[i - 1][2]
            else:
                tx, ty, tz = pts[i + 1][0] - pts[i - 1][0], pts[i + 1][1] - pts[i - 1][1], pts[i + 1][2] - pts[i - 1][2]
            tl = max(1e-6, math.sqrt(tx * tx + ty * ty + tz * tz))
            tx, ty, tz = tx / tl, ty / tl, tz / tl

            # Project previous normal perpendicular to tangent (parallel transport avoids twist!)
            dot_tn = prev_n[0] * tx + prev_n[1] * ty + prev_n[2] * tz
            nx, ny, nz = prev_n[0] - dot_tn * tx, prev_n[1] - dot_tn * ty, prev_n[2] - dot_tn * tz
            nl = math.sqrt(nx * nx + ny * ny + nz * nz)
            if nl < 1e-4:
                ref = (1.0, 0.0, 0.0) if abs(tx) < 0.85 else (0.0, 1.0, 0.0)
                nx = ty * ref[2] - tz * ref[1]
                ny = tz * ref[0] - tx * ref[2]
                nz = tx * ref[1] - ty * ref[0]
                nl = max(1e-6, math.sqrt(nx * nx + ny * ny + nz * nz))
            nx, ny, nz = nx / nl, ny / nl, nz / nl
            prev_n = (nx, ny, nz)
            # Binormal b = t x n
            bx = ty * nz - tz * ny
            by = tz * nx - tx * nz
            bz = tx * ny - ty * nx

            ring: list[int] = []
            for k in range(n_sides):
                ang = 2.0 * math.pi * k / n_sides
                ca, sa = math.cos(ang), math.sin(ang)
                vx = px + radius * (ca * nx + sa * bx)
                vy = py + radius * (ca * ny + sa * by)
                vz = pz + radius * (ca * nz + sa * bz)
                ring.append(self.add_vert(vx, vy, vz))
            rings.append(ring)

        for i in range(len(rings) - 1):
            ra, rb = rings[i], rings[i + 1]
            for k in range(n_sides):
                kn = (k + 1) % n_sides
                self.add_face(group, mtl, ra[k], rb[k], rb[kn], ra[kn])
        if cap_ends:
            self.add_face(group, mtl, *reversed(rings[0]))
            self.add_face(group, mtl, *rings[-1])

    def add_uv_box(
        self,
        group: str,
        mtl: str,
        x0: float,
        x1: float,
        y0: float,
        y1: float,
        z0: float,
        z1: float,
        rep_u: float,
        rep_v: float,
    ) -> None:
        """Box with explicit anisotropic world/local planar UV coordinates (rep_u cm horizontally, rep_v cm vertically)."""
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
        ux0, ux1 = x0 / rep_u, x1 / rep_u
        uy0, uy1 = y0 / rep_v, y1 / rep_v
        uz0_u, uz1_u = z0 / rep_u, z1 / rep_u
        uz0_v, uz1_v = z0 / rep_v, z1 / rep_v
        txy00, txy10, txy11, txy01 = self.add_uv(ux0, uy0), self.add_uv(ux1, uy0), self.add_uv(ux1, uy1), self.add_uv(ux0, uy1)
        tzy00, tzy10, tzy11, tzy01 = self.add_uv(uz0_u, uy0), self.add_uv(uz1_u, uy0), self.add_uv(uz1_u, uy1), self.add_uv(uz0_u, uy1)
        txz00, txz10, txz11, txz01 = self.add_uv(ux0, uz0_v), self.add_uv(ux1, uz0_v), self.add_uv(ux1, uz1_v), self.add_uv(ux0, uz1_v)
        self.add_uv_face(group, mtl, (v4, txy00), (v3, txy10), (v7, txy11), (v8, txy01))
        self.add_uv_face(group, mtl, (v2, txy10), (v1, txy00), (v5, txy01), (v6, txy11))
        self.add_uv_face(group, mtl, (v3, tzy10), (v2, tzy00), (v6, tzy01), (v7, tzy11))
        self.add_uv_face(group, mtl, (v1, tzy00), (v4, tzy10), (v8, tzy11), (v5, tzy01))
        self.add_uv_face(group, mtl, (v8, txz01), (v7, txz11), (v6, txz10), (v5, txz00))
        self.add_uv_face(group, mtl, (v1, txz00), (v2, txz10), (v3, txz11), (v4, txz01))

    def _add_handle_horiz(self, xc: float, yc: float, z_front: float, length: float = 18.0) -> None:
        hl = min(length, 22.0) / 2.0
        # Two brushed-brass standoffs + horizontal bar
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
        for uu, vv in self.uvs:
            lines.append(f"vt {uu:.5f} {vv:.5f}")
        for (grp, mtl), faces in self.groups.items():
            lines.append(f"g {grp}")
            lines.append(f"usemtl {mtl}")
            for idxs in faces:
                lines.append("f " + " ".join(str(i) for i in idxs))
        for (grp, mtl), uv_faces in self.uv_groups.items():
            lines.append(f"g {grp}")
            lines.append(f"usemtl {mtl}")
            for pairs in uv_faces:
                lines.append("f " + " ".join(f"{vi}/{ti}" for vi, ti in pairs))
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
    omit_worktop: bool = False,
) -> bytes:
    """Build procedural Schüller SAA Salona kitchen unit OBJ models."""
    b = ObjBuilder(f"Schueller SAA Salona {kind} ({width}x{depth}x{height} cm, omit_wt={omit_worktop})")
    hx = width / 2.0
    hz = depth / 2.0
    plinth_h = 10.0
    front_th = 2.0
    gap = 0.35
    ap_h = 4.0

    if kind == "kitchen_island_worktop":
        # Monolithic continuous 203.2 x 118.5 x 4.0 cm Cosentino Dekton REM island worktop slab
        # with exact 52 x 38 cm undermount sink cutout (X in [-26..+26], Z in [+11..+49] at angle_deg=90).
        sx0, sx1 = -26.0, 26.0
        sz0, sz1 = 11.0, 49.0
        b.add_box("worktop", "sand_stone", -hx, sx0, 0.0, height, -hz, hz)
        b.add_box("worktop", "sand_stone", sx1, hx, 0.0, height, -hz, hz)
        b.add_box("worktop", "sand_stone", sx0, sx1, 0.0, height, -hz, sz0)
        b.add_box("worktop", "sand_stone", sx0, sx1, 0.0, height, sz1, hz)
        return b.to_bytes()

    if kind == "kitchen_wall_worktop":
        # Monolithic continuous 321.6 x 60.0 x 4.0 cm Cosentino Dekton REM wall-row worktop slab
        b.add_box("worktop", "sand_stone", -hx, hx, 0.0, height, -hz, hz)
        return b.to_bytes()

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
        b.add_box("oven_bar", "charcoal", -hx + 5.0, hx - 5.0, 117.5, 119.0, z_f1 + 0.3, z_f1 + 2.5)
        # Built-in 45 cm Microwave / Compact Steamer (128.5..173.5)
        b.add_box("micro", "black", -hx + 0.6, hx - 0.6, 128.5, 173.5, z_f0, z_f1 + 0.3)
        b.add_box("micro_window", "smoked_glass", -hx + 6.5, hx - 12.0, 134.0, 162.0, z_f1 + 0.3, z_f1 + 0.6)
        b.add_box("micro_bar", "charcoal", -hx + 5.0, hx - 5.0, 165.5, 166.8, z_f1 + 0.3, z_f1 + 2.3)
        # Upper doors (174..206, 206..height)
        b.add_box("front", "white", -hx + gap, hx - gap, 174.0 + gap, 206.0 - gap, z_f0, z_f1)
        b.add_box("front", "white", -hx + gap, hx - gap, 206.0 + gap, height - gap, z_f0, z_f1)
        return b.to_bytes()

    if kind in ("kitchen_base_drawers", "kitchen_base_cooktop", "kitchen_base_dishwasher", "kitchen_base_cabinet"):
        cab_top = height if (omit_worktop and kind != "kitchen_base_cooktop") else (height - ap_h if not omit_worktop else 90.0)
        z_cab_front = hz - 1.5
        z_f0 = z_cab_front - front_th
        b.add_box("plinth", "bone", -hx + 0.2, hx - 0.2, 0.0, plinth_h, -hz, z_cab_front - 5.0)
        b.add_box("corpus", "white", -hx, hx, plinth_h, cab_top, -hz, z_f0)
        if not omit_worktop:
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
                wt_top = 94.0 if omit_worktop else height
                cw = min(width - 8.0, 74.0) / 2.0
                cd = min(depth - 12.0, 48.0) / 2.0
                b.add_box("cooktop", "black", -cw, cw, wt_top, wt_top + 0.4, -cd, cd)
                # Central downdraft extractor slot
                b.add_box("downdraft", "charcoal", -7.0, 7.0, wt_top + 0.4, wt_top + 0.65, -cd + 6.0, cd - 6.0)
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
        # Cabinet + recessed undermount stainless sink bowl (brushed-steel gooseneck faucet is placed separately)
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

        # Taj Mahal / Dekton REM worktop in 4 strips around the undermount sink cutout (omitted when monolithic island slab is used)
        if not omit_worktop:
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
        return b.to_bytes()

    if kind == "kitchen_backsplash":
        # 50 cm high Cosentino Dekton REM wall backsplash slab behind the base-cabinet worktop
        b.add_box("backsplash", "sand_stone", -hx, hx, 0.0, height, -hz, hz)
        return b.to_bytes()

    if kind == "kitchen_wood_shelf":
        # Floating oiled-oak wall shelf ('Regalbrett aus Holz') above kitchen backsplash with routed underside LED groove
        g_y1 = min(1.2, height * 0.34)
        g_z0 = 2.0
        g_z1 = min(hz - 3.0, 5.6)
        end_cap = 2.5
        b.add_box("shelf_top", "tan", -hx, hx, g_y1, height, -hz, hz)
        b.add_box("shelf_rear", "tan", -hx, hx, 0.0, g_y1, -hz, g_z0)
        b.add_box("shelf_front_lip", "tan", -hx, hx, 0.0, g_y1, g_z1, hz)
        b.add_box("shelf_cap_l", "tan", -hx, -hx + end_cap, 0.0, g_y1, g_z0, g_z1)
        b.add_box("shelf_cap_r", "tan", hx - end_cap, hx, 0.0, g_y1, g_z0, g_z1)
        return b.to_bytes()

    if kind == "kitchen_island_overhang":
        # Open breakfast bar overhang: 4 cm top (if not monolithic) + matte-white side cheek (+X) + back panel (-Z)
        cab_top = height if omit_worktop else (height - ap_h)
        if not omit_worktop:
            b.add_box("worktop", "sand_stone", -hx, hx, cab_top, height, -hz, hz)
        # Matte-white vertical side panel on outer bar end (+X) — no stone texture on island sides!
        b.add_box("cheek", "white", hx - 3.0, hx, 0.0, cab_top, -hz, hz)
        # Recessed back modesty panel against kitchen-side cabinets (-Z)
        b.add_box("back_panel", "white", -hx, hx - 3.0, 0.0, cab_top, -hz, -hz + 3.0)
        return b.to_bytes()

    if kind in ("kitchen_upper_glass", "kitchen_countertop_cabinet"):
        # Framed glass upper cabinet (2 doors) or countertop cabinet (lower solid doors + upper glass doors).
        # Reserve 2.2 cm in front of door face within [-hz..+hz] for brushed-brass handles so corpus back (-hz)
        # sits 100% flush on the wall without Sweet Home 3D bounding-box scaling drift.
        handle_proj = 2.2
        z_f1 = hz - handle_proj
        z_f0 = z_f1 - front_th
        wall_th = 1.8

        def add_glass_section(y_bot: float, y_top: float) -> None:
            # Outer corpus box (sides, top, bottom, back) so interior is hollow and visible through glass!
            b.add_box("corpus", "white", -hx, -hx + wall_th, y_bot, y_top, -hz, z_f0)
            b.add_box("corpus", "white", hx - wall_th, hx, y_bot, y_top, -hz, z_f0)
            b.add_box("corpus", "white", -hx + wall_th, hx - wall_th, y_bot, y_bot + wall_th, -hz, z_f0)
            b.add_box("corpus", "white", -hx + wall_th, hx - wall_th, y_top - wall_th, y_top, -hz, z_f0)
            b.add_box("corpus", "white", -hx + wall_th, hx - wall_th, y_bot + wall_th, y_top - wall_th, -hz, -hz + 1.5)
            # 2 interior shelves + subtle stacked white porcelain dinnerware & glasses visible behind glass doors
            shelf_ys: list[float] = [y_bot + wall_th]
            for frac in (0.34, 0.67):
                sy = y_bot + frac * (y_top - y_bot)
                b.add_box("shelf", "white", -hx + wall_th, hx - wall_th, sy - 0.8, sy + 0.8, -hz + 1.5, z_f0 - 2.0)
                shelf_ys.append(sy + 0.8)
            z_dish = 0.5 * (-hz + 1.5 + z_f0 - 2.0)
            if len(shelf_ys) >= 3 and width >= 60.0:
                # Bottom shelf: 2 neat stacks of white porcelain plates
                b.add_cylinder_y("porcelain_plates", "white", -19.0, z_dish, 10.5, 11.2, shelf_ys[0], shelf_ys[0] + 5.2, n_sides=18)
                b.add_cylinder_y("porcelain_bowls", "white", 18.0, z_dish, 6.2, 8.8, shelf_ys[0], shelf_ys[0] + 6.5, n_sides=16)
                # Middle shelf: 4 clear crystal tumblers + porcelain bowls
                for gx in (-25.0, -16.5, -8.0):
                    b.add_cylinder_y("sweethome3d_window_pane", "glasstransparent", gx, z_dish, 3.1, 3.6, shelf_ys[1], shelf_ys[1] + 10.5, n_sides=14)
                b.add_cylinder_y("porcelain_cups", "white", 17.5, z_dish, 7.5, 8.0, shelf_ys[1], shelf_ys[1] + 4.4, n_sides=16)

            # 2 framed glass doors (left: [-hx+gap .. -gap], right: [+gap .. hx-gap]) + brushed-brass vertical handles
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
            b._add_handle_vert(-2.3, y_bot + 13.0, z_f1 - 0.4, length=15.0)
            b._add_handle_vert(2.3, y_bot + 13.0, z_f1 - 0.4, length=15.0)

        if kind == "kitchen_upper_glass":
            add_glass_section(0.0, height)
        else:
            # Countertop cabinet (144 cm total: 0..53.5 solid double doors, 53.5..144 framed glass doors)
            split_y = max(45.0, height - 90.5)
            b.add_box("corpus", "white", -hx, hx, 0.0, split_y, -hz, z_f0)
            b.add_box("front", "white", -hx + gap, -gap, gap, split_y - gap, z_f0, z_f1)
            b.add_box("front", "white", gap, hx - gap, gap, split_y - gap, z_f0, z_f1)
            b._add_handle_vert(-3.0, split_y - 12.0, z_f1 - 0.4, length=15.0)
            b._add_handle_vert(3.0, split_y - 12.0, z_f1 - 0.4, length=15.0)
            add_glass_section(split_y, height)
        return b.to_bytes()

    # Generic fallback box
    b.add_box("corpus", "white", -hx, hx, 0.0, height, -hz, hz)
    return b.to_bytes()


def build_sloped_oak_vitrine_cabinet_obj(
    width: float = 123.2,
    body_depth: float = 50.0,
    height_high: float = 184.5,
    height_low: float = 79.8,
) -> tuple[bytes, float]:
    """Build a bespoke solid oiled-oak kitchen cabinet fitted under the 40.36-deg North-West roof slope
    ('Schrank aus Eichenholz in der Nord-West-Ecke unter der Dachschräge, ca. 50 cm tief').

    Layout (viewing front face +Z from East dining area toward West wall, at angle_deg=270):
      - Left (-X, South, adjoining Schüller kitchen row at y=177.0 cm): high side H = height_high (~184.5 cm).
      - Right (+X, North, meeting 80 cm Kniestock at y=53.8 cm): low side H = height_low (~79.8 cm).
      - Continuous 40.36-deg sloped solid-oak top cap & recessed 10.0 cm solid-oak plinth matching kitchen row.
      - 3 vertical bays (~42.0 + 42.0 + 39.2 cm), ALL doors hinged on their Left/South (high) side so every
        door swings freely 90+ deg into the room without colliding with the descending roof slope:
          * Lower section (Y = 10.0 .. 90.0 cm in Bays 1 & 2, plus full sloped Bay 3 into Kniestock corner):
            closed solid oiled-oak doors with interior oak shelves & stacked porcelain dinnerware ('Geschirr').
          * Upper section (Y = 90.2 cm .. 40.36-deg sloped top in Bays 1 & 2):
            2 trapezoidal oiled-oak framed clear-glass vitrine doors ('oben Eiche-Glastüren') showcasing
            interior oak shelves stocked with crystal wine glasses, champagne flutes, tumblers & carafe ('Gläser').
      - Slim brushed-brass bar handles ('bronze') matching the Schüller kitchen hardware.

    Returns (obj_bytes, total_obj_depth_cm) where total_obj_depth_cm = body_depth + 2.2 cm handle projection,
    centered symmetrically so body_depth occupies [-total_d/2 .. +total_d/2 - 2.2] with zero SH3D scaling drift.
    """
    b = ObjBuilder(
        f"Sloped Oiled-Oak Kitchen Dish & Vitrine Cabinet ({width}x{body_depth} cm, H={height_low}->{height_high} cm)"
    )
    hx = width / 2.0
    handle_proj = 2.2
    tot_depth = body_depth + handle_proj
    hz_tot = tot_depth / 2.0

    z_back = -hz_tot
    z_door_f = z_back + body_depth
    door_t = 2.0
    z_corp_f = z_door_f - door_t
    z_door_b = z_corp_f + 0.12

    plinth_h = 10.0
    side_t = 2.0
    div_t = 1.8
    back_t = 1.6
    split_y = 90.0

    slope_dy = height_low - height_high  # negative (~ -104.7 cm across 123.2 cm)
    slope_angle = math.atan2(abs(slope_dy), max(1e-3, width))
    cos_s = math.cos(slope_angle)
    sin_s = math.sin(slope_angle)
    top_board_vy = side_t / max(0.35, cos_s)  # ~2.62 cm vertical thickness for true 2.0 cm perpendicular board

    def h_top(xv: float) -> float:
        return height_high + ((xv + hx) / max(1e-3, width)) * slope_dy

    def h_in(xv: float) -> float:
        return h_top(xv) - top_board_vy

    rep = 110.0  # matches generate_oak_wood_png(tile_cm=110.0), where wood grain runs along U!

    def add_oak_prism(
        group: str,
        mtl: str,
        x0: float,
        x1: float,
        yb0: float,
        yb1: float,
        yt0: float,
        yt1: float,
        z0: float,
        z1: float,
        grain: str = "vertical",
        u_off: float = 0.0,
        v_off: float = 0.0,
    ) -> None:
        """Watertight planar-quad trapezoidal prism with physical grain-aligned UVs."""
        if x1 <= x0 + 0.02 or z1 <= z0 + 0.02 or (yt0 - yb0) <= 0.05 or (yt1 - yb1) <= 0.05:
            return
        pts = [
            (x0, yb0, z0),  # 0: v1 L-bot-back
            (x1, yb1, z0),  # 1: v2 R-bot-back
            (x1, yb1, z1),  # 2: v3 R-bot-front
            (x0, yb0, z1),  # 3: v4 L-bot-front
            (x0, yt0, z0),  # 4: v5 L-top-back
            (x1, yt1, z0),  # 5: v6 R-top-back
            (x1, yt1, z1),  # 6: v7 R-top-front
            (x0, yt0, z1),  # 7: v8 L-top-front
        ]
        v_idx = [b.add_vert(*p) for p in pts]

        def uv_xy(px: float, py: float) -> int:
            if grain == "vertical":
                return b.add_uv(py / rep + u_off, px / rep + v_off)
            if grain == "sloped":
                s_c = px * cos_s - py * sin_s
                n_c = px * sin_s + py * cos_s
                return b.add_uv(s_c / rep + u_off, n_c / rep + v_off)
            return b.add_uv(px / rep + u_off, py / rep + v_off)

        def uv_zy(pz: float, py: float) -> int:
            if grain == "vertical":
                return b.add_uv(py / rep + u_off, pz / rep + v_off)
            return b.add_uv(pz / rep + u_off, py / rep + v_off)

        def uv_xz(px: float, py: float, pz: float) -> int:
            if grain == "sloped":
                s_c = px * cos_s - py * sin_s
                return b.add_uv(s_c / rep + u_off, pz / rep + v_off)
            return b.add_uv(px / rep + u_off, pz / rep + v_off)

        # Front (+Z): 3, 2, 6, 7
        b.add_uv_face(
            group,
            mtl,
            (v_idx[3], uv_xy(x0, yb0)),
            (v_idx[2], uv_xy(x1, yb1)),
            (v_idx[6], uv_xy(x1, yt1)),
            (v_idx[7], uv_xy(x0, yt0)),
        )
        # Back (-Z): 1, 0, 4, 5
        b.add_uv_face(
            group,
            mtl,
            (v_idx[1], uv_xy(x1, yb1)),
            (v_idx[0], uv_xy(x0, yb0)),
            (v_idx[4], uv_xy(x0, yt0)),
            (v_idx[5], uv_xy(x1, yt1)),
        )
        # Right (+X): 2, 1, 5, 6
        b.add_uv_face(
            group,
            mtl,
            (v_idx[2], uv_zy(z1, yb1)),
            (v_idx[1], uv_zy(z0, yb1)),
            (v_idx[5], uv_zy(z0, yt1)),
            (v_idx[6], uv_zy(z1, yt1)),
        )
        # Left (-X): 0, 3, 7, 4
        b.add_uv_face(
            group,
            mtl,
            (v_idx[0], uv_zy(z0, yb0)),
            (v_idx[3], uv_zy(z1, yb0)),
            (v_idx[7], uv_zy(z1, yt0)),
            (v_idx[4], uv_zy(z0, yt0)),
        )
        # Top (+Y): 7, 6, 5, 4
        b.add_uv_face(
            group,
            mtl,
            (v_idx[7], uv_xz(x0, yt0, z1)),
            (v_idx[6], uv_xz(x1, yt1, z1)),
            (v_idx[5], uv_xz(x1, yt1, z0)),
            (v_idx[4], uv_xz(x0, yt0, z0)),
        )
        # Bottom (-Y): 0, 1, 2, 3
        b.add_uv_face(
            group,
            mtl,
            (v_idx[0], uv_xz(x0, yb0, z0)),
            (v_idx[1], uv_xz(x1, yb1, z0)),
            (v_idx[2], uv_xz(x1, yb1, z1)),
            (v_idx[3], uv_xz(x0, yb0, z1)),
        )

    # 1. Outer solid oiled-oak carcass (non-overlapping panels -> zero Z-fighting!)
    x_in_l = -hx + side_t
    x_in_r = hx - side_t
    z_in_b = z_back + back_t

    # Recessed 10 cm solid-oak plinth (4.5 cm toe-kick recess matching adjacent Schüller kitchen)
    add_oak_prism("oak_plinth", "tan", x_in_l, x_in_r, 0.0, 0.0, plinth_h, plinth_h, z_back, z_corp_f - 3.5, grain="horizontal", u_off=0.11, v_off=0.05)
    # Left (high, South) & Right (low, North) full-height vertical oak side walls
    add_oak_prism("oak_side_high", "tan", -hx, x_in_l, 0.0, 0.0, h_in(-hx), h_in(x_in_l), z_back, z_corp_f, grain="vertical", u_off=0.04, v_off=0.12)
    add_oak_prism("oak_side_low", "tan", x_in_r, hx, 0.0, 0.0, h_in(x_in_r), h_in(hx), z_back, z_corp_f, grain="vertical", u_off=0.28, v_off=0.41)
    # Continuous 40.36-deg sloped solid-oak top cap board overhanging flush with door fronts (z_back .. z_door_f)
    add_oak_prism("oak_sloped_top", "tan", -hx, hx, h_in(-hx), h_in(hx), h_top(-hx), h_top(hx), z_back, z_door_f, grain="sloped", u_off=0.19, v_off=0.23)
    # Bottom horizontal corpus floor above plinth
    y_floor_top = plinth_h + side_t
    add_oak_prism("oak_bottom_panel", "tan", x_in_l, x_in_r, plinth_h, plinth_h, y_floor_top, y_floor_top, z_back, z_corp_f, grain="horizontal", u_off=0.35, v_off=0.14)
    # Solid oiled-oak back panel (visible inside the glass vitrines!)
    add_oak_prism("oak_back_panel", "tan", x_in_l, x_in_r, y_floor_top, y_floor_top, h_in(x_in_l), h_in(x_in_r), z_back, z_in_b, grain="vertical", u_off=0.52, v_off=0.08)

    # 2. Internal vertical dividers creating 3 bays (~42.0 cm + 42.0 cm + 39.2 cm)
    bay1_w = round(width * 0.341, 2)  # ~42.01 cm
    bay2_w = round(width * 0.341, 2)  # ~42.01 cm
    xd1 = -hx + bay1_w
    xd2 = xd1 + bay2_w
    d_half = div_t * 0.5

    add_oak_prism(
        "oak_divider_1",
        "tan",
        xd1 - d_half,
        xd1 + d_half,
        y_floor_top,
        y_floor_top,
        h_in(xd1 - d_half),
        h_in(xd1 + d_half),
        z_in_b,
        z_corp_f - 0.15,
        grain="vertical",
        u_off=0.63,
        v_off=0.27,
    )
    add_oak_prism(
        "oak_divider_2",
        "tan",
        xd2 - d_half,
        xd2 + d_half,
        y_floor_top,
        y_floor_top,
        h_in(xd2 - d_half),
        h_in(xd2 + d_half),
        z_in_b,
        z_corp_f - 0.15,
        grain="vertical",
        u_off=0.77,
        v_off=0.49,
    )

    # 3. Interior horizontal oak shelves (lower dish shelves + upper vitrine shelves)
    shelf_t = 1.8
    z_shelf_f = z_corp_f - 1.4
    # Main 90 cm division board separating lower closed dish cupboards from upper glass vitrines in Bays 1 & 2
    add_oak_prism("oak_mid_deck_b1", "tan", x_in_l, xd1 - d_half, split_y - shelf_t, split_y - shelf_t, split_y, split_y, z_in_b, z_corp_f - 0.15, grain="horizontal", u_off=0.14, v_off=0.33)
    add_oak_prism("oak_mid_deck_b2", "tan", xd1 + d_half, xd2 - d_half, split_y - shelf_t, split_y - shelf_t, split_y, split_y, z_in_b, z_corp_f - 0.15, grain="horizontal", u_off=0.42, v_off=0.33)

    # Intermediate lower dish shelves at Y = 49.0 cm across all 3 bays
    y_dish_sh = 49.0
    for idx_s, (sx0, sx1) in enumerate(((x_in_l, xd1 - d_half), (xd1 + d_half, xd2 - d_half), (xd2 + d_half, x_in_r))):
        add_oak_prism(
            f"oak_dish_shelf_{idx_s + 1}",
            "tan",
            sx0,
            sx1,
            y_dish_sh - shelf_t,
            y_dish_sh - shelf_t,
            y_dish_sh,
            y_dish_sh,
            z_in_b,
            z_shelf_f,
            grain="horizontal",
            u_off=0.21 * (idx_s + 1),
            v_off=0.55,
        )

    # Upper vitrine shelf in Bay 1 at Y = 122.0 cm (full width of Bay 1, 24+ cm clear below sloped ceiling on right, 60 cm on left)
    y_vit_sh1 = 122.0
    if h_in(xd1 - d_half) > y_vit_sh1 + 14.0:
        add_oak_prism(
            "oak_vitrine_shelf_b1",
            "tan",
            x_in_l,
            xd1 - d_half,
            y_vit_sh1 - 1.6,
            y_vit_sh1 - 1.6,
            y_vit_sh1,
            y_vit_sh1,
            z_in_b,
            z_shelf_f - 0.4,
            grain="horizontal",
            u_off=0.31,
            v_off=0.67,
        )

    # 4. Turned 3D Glassware ('Gläser') & Stacked Porcelain Dinnerware ('Geschirr') inside shelves
    def add_lathe_item(group: str, mtl: str, xc: float, y_base: float, zc: float, profile: list[tuple[float, float]], n_seg: int = 16) -> None:
        """Closed surface of revolution around vertical axis (xc, zc) from (radius, dy) profile points."""
        rings: list[list[int]] = []
        for rad, dy in profile:
            r_clamped = max(0.04, rad)
            ring: list[int] = []
            for k in range(n_seg):
                ang = 2.0 * math.pi * k / n_seg
                ring.append(b.add_vert(xc + r_clamped * math.cos(ang), y_base + dy, zc - r_clamped * math.sin(ang)))
            rings.append(ring)
        # Bottom cap
        b.add_face(group, mtl, *reversed(rings[0]))
        for i in range(len(rings) - 1):
            ra, rb = rings[i], rings[i + 1]
            for k in range(n_seg):
                kn = (k + 1) % n_seg
                b.add_face(group, mtl, ra[k], ra[kn], rb[kn], rb[k])
        # Top cap (inner bowl floor)
        b.add_face(group, mtl, *rings[-1])

    def add_wine_glass(tag: str, xc: float, y_base: float, zc: float, h_tot: float = 20.5, r_bowl: float = 3.9) -> None:
        s = h_tot / 20.5
        prof = [
            (3.2, 0.0),
            (3.2, 0.30),
            (0.42, 0.65),
            (0.32, 8.8 * s),
            (1.4, 9.8 * s),
            (r_bowl, 13.6 * s),
            (r_bowl * 0.84, 20.5 * s),
            (max(0.5, r_bowl * 0.84 - 0.18), 20.5 * s),
            (max(0.5, r_bowl - 0.20), 13.6 * s),
            (0.55, 10.2 * s),
        ]
        add_lathe_item(f"sweethome3d_window_pane_glass_{tag}", "glasstransparent", xc, y_base, zc, prof, n_seg=14)

    def add_champagne_flute(tag: str, xc: float, y_base: float, zc: float, h_tot: float = 23.0) -> None:
        s = h_tot / 23.0
        prof = [
            (2.9, 0.0),
            (2.9, 0.28),
            (0.36, 0.60),
            (0.28, 9.8 * s),
            (1.1, 11.2 * s),
            (2.35, 15.5 * s),
            (2.05, 23.0 * s),
            (1.88, 23.0 * s),
            (2.15, 15.5 * s),
            (0.45, 11.6 * s),
        ]
        add_lathe_item(f"sweethome3d_window_pane_flute_{tag}", "glasstransparent", xc, y_base, zc, prof, n_seg=14)

    def add_tumbler(tag: str, xc: float, y_base: float, zc: float, h_tot: float = 10.2, r_top: float = 3.7) -> None:
        prof = [
            (r_top * 0.86, 0.0),
            (r_top, h_tot),
            (r_top - 0.22, h_tot),
            (r_top * 0.86 - 0.24, 1.25),
        ]
        add_lathe_item(f"sweethome3d_window_pane_tumbler_{tag}", "glasstransparent", xc, y_base, zc, prof, n_seg=14)

    def add_carafe(tag: str, xc: float, y_base: float, zc: float) -> None:
        prof = [
            (4.4, 0.0),
            (5.3, 5.5),
            (4.6, 11.5),
            (2.3, 17.5),
            (3.2, 23.5),
            (2.95, 23.5),
            (2.05, 17.5),
            (4.3, 11.5),
            (4.9, 5.5),
            (3.8, 1.2),
        ]
        add_lathe_item(f"sweethome3d_window_pane_carafe_{tag}", "glasstransparent", xc, y_base, zc, prof, n_seg=16)

    def add_plate_stack(tag: str, xc: float, y_base: float, zc: float, r_plate: float = 12.2, count: int = 5) -> None:
        for p_i in range(count):
            yb_p = y_base + p_i * 1.45
            prof = [
                (r_plate * 0.54, 0.0),
                (r_plate * 0.62, 0.45),
                (r_plate, 1.55),
                (r_plate - 0.35, 1.75),
                (r_plate * 0.58, 0.72),
            ]
            add_lathe_item(f"porcelain_plates_{tag}_{p_i}", "white", xc, yb_p, zc, prof, n_seg=16)

    def add_bowl_stack(tag: str, xc: float, y_base: float, zc: float, r_bowl: float = 7.4, count: int = 3) -> None:
        for b_i in range(count):
            yb_b = y_base + b_i * 2.6
            prof = [
                (r_bowl * 0.45, 0.0),
                (r_bowl * 0.85, 2.2),
                (r_bowl, 4.6),
                (r_bowl - 0.32, 4.6),
                (r_bowl * 0.78, 2.3),
                (r_bowl * 0.38, 0.55),
            ]
            add_lathe_item(f"porcelain_bowls_{tag}_{b_i}", "white", xc, yb_b, zc, prof, n_seg=16)

    # Populate upper glass vitrines (Bays 1 & 2) with crystal glassware & porcelain bowls
    zc_front_row = 6.5
    zc_back_row = -6.5
    if x_in_l + 30.0 < xd1 - d_half:
        bx1_mid = 0.5 * (x_in_l + xd1 - d_half)
        # Bay 1 lower vitrine shelf (Y = 90.0 cm): tumblers + fine porcelain bowls + glass carafe
        add_carafe("b1_carafe", bx1_mid - 11.5, split_y + 0.02, zc_back_row + 2.0)
        for gi, gx_off in enumerate((-2.5, 6.5, 14.0)):
            add_tumbler(f"b1_tumb_f{gi}", bx1_mid + gx_off, split_y + 0.02, zc_front_row)
            add_tumbler(f"b1_tumb_b{gi}", bx1_mid + gx_off, split_y + 0.02, zc_back_row - 1.5, h_tot=11.5, r_top=3.5)
        add_bowl_stack("b1_vit_bowls", bx1_mid - 11.5, split_y + 0.02, zc_front_row + 1.0, r_bowl=6.6, count=3)

        # Bay 1 upper vitrine shelf (Y = 122.0 cm): champagne flutes on tall left + red/white wine glasses
        if h_in(xd1 - d_half) > y_vit_sh1 + 22.0:
            for fi, fx_off in enumerate((-13.5, -6.0)):
                add_champagne_flute(f"b1_flute_f{fi}", bx1_mid + fx_off, y_vit_sh1 + 0.02, zc_front_row)
                add_champagne_flute(f"b1_flute_b{fi}", bx1_mid + fx_off, y_vit_sh1 + 0.02, zc_back_row)
            for wi, wx_off in enumerate((3.0, 12.0)):
                add_wine_glass(f"b1_wine_f{wi}", bx1_mid + wx_off, y_vit_sh1 + 0.02, zc_front_row, h_tot=20.5, r_bowl=4.0)
                add_wine_glass(f"b1_wine_b{wi}", bx1_mid + wx_off, y_vit_sh1 + 0.02, zc_back_row, h_tot=19.0, r_bowl=3.6)

    if xd1 + d_half + 26.0 < xd2 - d_half:
        bx2_mid = 0.5 * (xd1 + d_half + xd2 - d_half)
        # Bay 2 vitrine floor (Y = 90.0 cm, clear height 56 cm on left -> 20.5 cm on right): wine glasses left, low tumblers right
        for wi, wx_off in enumerate((-12.5, -3.5)):
            add_wine_glass(f"b2_wine_f{wi}", bx2_mid + wx_off, split_y + 0.02, zc_front_row, h_tot=19.5, r_bowl=3.8)
            add_wine_glass(f"b2_wine_b{wi}", bx2_mid + wx_off, split_y + 0.02, zc_back_row, h_tot=18.5, r_bowl=3.5)
        for ti, tx_off in enumerate((5.5, 13.5)):
            add_tumbler(f"b2_tumb_f{ti}", bx2_mid + tx_off, split_y + 0.02, zc_front_row, h_tot=9.6, r_top=3.8)
            add_tumbler(f"b2_tumb_b{ti}", bx2_mid + tx_off, split_y + 0.02, zc_back_row, h_tot=9.6, r_top=3.8)

    # Populate interior lower dish shelves (behind closed oak doors) with stacked dinner plates & soup bowls
    for idx_b, (sx0, sx1) in enumerate(((x_in_l, xd1 - d_half), (xd1 + d_half, xd2 - d_half), (xd2 + d_half, x_in_r))):
        b_mid = 0.5 * (sx0 + sx1)
        add_plate_stack(f"low_dinner_{idx_b}", b_mid - 7.0, y_floor_top + 0.02, 1.5, r_plate=12.4, count=6)
        add_bowl_stack(f"low_bowls_{idx_b}", b_mid + 9.5, y_floor_top + 0.02, 2.0, r_bowl=7.8, count=4)
        add_plate_stack(f"mid_dessert_{idx_b}", b_mid - 6.5, y_dish_sh + 0.02, 1.5, r_plate=9.8, count=6)
        add_bowl_stack(f"mid_salad_{idx_b}", b_mid + 8.5, y_dish_sh + 0.02, 1.5, r_bowl=7.2, count=3)

    # 5. Doors & Brushed-Brass Handles
    #    - Lower Bays 1 & 2 (Y = 10.25 .. 89.80 cm): 2 closed solid oiled-oak doors ('unten geschlossene Eichenholztüren')
    #    - Upper Bays 1 & 2 (Y = 90.20 .. sloped top - 0.30 cm): 2 trapezoidal oak-framed clear-glass vitrine doors ('oben Eiche-Glastüren')
    #    - Bay 3 (Y = 10.25 .. sloped top - 0.30 cm): 1 closed sloped solid oiled-oak door into the 80 cm Kniestock corner
    gap = 0.24
    door_top_clear = 0.30

    def add_brass_handle_v(xc: float, yc: float, length: float = 14.0) -> None:
        hl = 0.5 * length
        b.add_box("handle", "bronze", xc - 0.55, xc + 0.55, yc - hl, yc - hl + 1.1, z_door_f, z_door_f + 1.6)
        b.add_box("handle", "bronze", xc - 0.55, xc + 0.55, yc + hl - 1.1, yc + hl, z_door_f, z_door_f + 1.6)
        b.add_box("handle", "bronze", xc - 0.55, xc + 0.55, yc - hl, yc + hl, z_door_f + 1.4, z_door_f + handle_proj)

    def add_trapezoid_glass_door(idx_d: int, dx0: float, dx1: float, y_bot: float) -> None:
        stile = 4.0
        stile_top_vy = stile / max(0.35, cos_s)
        ix0, ix1 = dx0 + stile, dx1 - stile
        iy_bot = y_bot + stile

        def yt_outer(xv: float) -> float:
            return h_in(xv) - door_top_clear

        def yt_inner(xv: float) -> float:
            return yt_outer(xv) - stile_top_vy

        uo = 0.19 * idx_d
        # Left vertical oak stile
        add_oak_prism(f"vitrine_stile_l_{idx_d}", "tan", dx0, ix0, y_bot, y_bot, yt_outer(dx0), yt_outer(ix0), z_door_b, z_door_f, grain="vertical", u_off=uo, v_off=0.12)
        # Right vertical oak stile
        add_oak_prism(f"vitrine_stile_r_{idx_d}", "tan", ix1, dx1, y_bot, y_bot, yt_outer(ix1), yt_outer(dx1), z_door_b, z_door_f, grain="vertical", u_off=uo + 0.13, v_off=0.31)
        # Bottom horizontal oak rail (between stiles)
        add_oak_prism(f"vitrine_rail_bot_{idx_d}", "tan", ix0, ix1, y_bot, y_bot, iy_bot, iy_bot, z_door_b, z_door_f, grain="horizontal", u_off=uo + 0.27, v_off=0.09)
        # Sloped 40.36-deg top oak rail (between stiles, wood grain running along the 40.36-deg slope!)
        add_oak_prism(
            f"vitrine_rail_top_{idx_d}",
            "tan",
            ix0,
            ix1,
            yt_inner(ix0),
            yt_inner(ix1),
            yt_outer(ix0),
            yt_outer(ix1),
            z_door_b,
            z_door_f,
            grain="sloped",
            u_off=uo + 0.41,
            v_off=0.22,
        )
        # Clear architectural glass pane inset into oak glazing rebate
        if ix1 > ix0 + 1.0 and min(yt_inner(ix0), yt_inner(ix1)) > iy_bot + 1.0:
            add_oak_prism(
                f"sweethome3d_window_pane_vitrine_{idx_d}",
                "glasstransparent",
                ix0,
                ix1,
                iy_bot,
                iy_bot,
                yt_inner(ix0),
                yt_inner(ix1),
                z_door_b + 0.65,
                z_door_f - 0.65,
                grain="vertical",
            )
        # Vertical brushed-brass bar handle on right (opening) stile, hinged on left (high) stile
        h_right_stile = yt_outer(dx1) - y_bot
        hlen = min(12.0, max(7.0, h_right_stile - 9.0))
        yc_h = min(y_bot + 11.5, y_bot + 0.5 * h_right_stile)
        add_brass_handle_v(dx1 - 0.5 * stile, yc_h, length=hlen)

    # Bay 1 & Bay 2 doors
    bay_spans = [
        (-hx + gap, xd1 - gap),
        (xd1 + gap, xd2 - gap),
        (xd2 + gap, hx - gap),
    ]
    for b_idx in (0, 1):
        bx0, bx1 = bay_spans[b_idx]
        # Lower solid oiled-oak dish door (Y = 10.25 .. 89.76 cm)
        add_oak_prism(
            f"oak_lower_door_{b_idx + 1}",
            "tan",
            bx0,
            bx1,
            plinth_h + gap,
            plinth_h + gap,
            split_y - gap,
            split_y - gap,
            z_door_b,
            z_door_f,
            grain="vertical",
            u_off=0.23 * (b_idx + 1),
            v_off=0.18 * (b_idx + 1),
        )
        add_brass_handle_v(bx1 - 2.0, split_y - 13.5, length=14.0)
        # Upper trapezoidal oak-framed glass vitrine door
        add_trapezoid_glass_door(b_idx + 1, bx0, bx1, split_y + gap)

    # Bay 3 (North Kniestock corner): closed sloped solid oiled-oak door (Y = 10.25 .. 110.2 / 76.9 cm)
    bx3_0, bx3_1 = bay_spans[2]
    add_oak_prism(
        "oak_sloped_corner_door_3",
        "tan",
        bx3_0,
        bx3_1,
        plinth_h + gap,
        plinth_h + gap,
        h_in(bx3_0) - door_top_clear,
        h_in(bx3_1) - door_top_clear,
        z_door_b,
        z_door_f,
        grain="vertical",
        u_off=0.69,
        v_off=0.44,
    )
    add_brass_handle_v(bx3_1 - 4.5, 58.0, length=12.0)

    return b.to_bytes(), tot_depth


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


def build_tv_wall_shelf_obj(
    width: float = 389.0,
    depth: float = 38.0,
    height: float = 44.0,
) -> bytes:
    """Build a continuous wall-length oiled-oak TV shelf / lowboard ('TV-Regal über die ganze Wandlänge').

    Features a recessed shadow plinth, continuous solid-oak top board, lower handleless push-to-open drawers,
    and an upper row of open shelf compartments ('offene Regalfächer') across proportional ~64 cm bays.
    """
    b = ObjBuilder(f"Full-Wall-Length Oiled Oak TV Shelf ({width}x{depth}x{height} cm)")
    hx = width / 2.0
    hz = depth / 2.0

    plinth_h = 5.5
    board_t = 2.0
    top_t = 2.2
    div_t = 1.8
    front_th = 1.8
    gap = 0.32

    # 1. Recessed matte-dark shadow plinth (flush at ends -hx..+hx so wall-to-wall fit is seamless)
    b.add_box("plinth", "charcoal", -hx, hx, 0.0, plinth_h, -hz, hz - 3.2)

    # 2. Continuous solid-oak bottom deck, middle shelf, top slab, end panels & back panel
    y_bot_top = plinth_h + board_t
    y_top_bot = height - top_t
    y_mid0 = plinth_h + (height - plinth_h) * 0.49
    y_mid1 = y_mid0 + div_t

    b.add_box("bottom_board", "tan", -hx, hx, plinth_h, y_bot_top, -hz, hz)
    b.add_box("top_slab", "tan", -hx, hx, y_top_bot, height, -hz, hz)
    b.add_box("end_left", "tan", -hx, -hx + board_t, y_bot_top, y_top_bot, -hz, hz)
    b.add_box("end_right", "tan", hx - board_t, hx, y_bot_top, y_top_bot, -hz, hz)
    b.add_box("back_panel", "tan", -hx + board_t, hx - board_t, y_bot_top, y_top_bot, -hz, -hz + 1.4)
    b.add_box("mid_shelf", "tan", -hx + board_t, hx - board_t, y_mid0, y_mid1, -hz + 1.4, hz - 0.3)

    # 3. Proportional ~64 cm bays: lower handleless drawers + upper open shelf compartments
    n_bays = max(3, int(round(width / 64.0)))
    inner_w = width - 2.0 * board_t
    bay_step = inner_w / n_bays
    book_mats = ("bone", "navy_blue", "dkblue", "redbrick", "charcoal")

    for k in range(n_bays):
        bx0 = -hx + board_t + k * bay_step + (div_t * 0.5 if k > 0 else 0.0)
        bx1 = -hx + board_t + (k + 1) * bay_step - (div_t * 0.5 if k < n_bays - 1 else 0.0)
        if k > 0:
            dx = -hx + board_t + k * bay_step
            # Vertical divider in lower drawer carcass & upper open shelf
            b.add_box("divider_low", "tan", dx - div_t * 0.5, dx + div_t * 0.5, y_bot_top, y_mid0, -hz + 1.4, hz - front_th - 0.2)
            b.add_box("divider_hi", "tan", dx - div_t * 0.5, dx + div_t * 0.5, y_mid1, y_top_bot, -hz + 1.4, hz - 0.4)

        # Lower handleless push-to-open drawer front
        b.add_box(
            "drawer_front",
            "tan",
            bx0 + gap,
            bx1 - gap,
            y_bot_top + gap,
            y_mid0 - gap,
            hz - front_th - 0.2,
            hz - 0.2,
        )

        # Subtle horizontal book stacks / media console inside selected open upper shelf niches
        bc = 0.5 * (bx0 + bx1)
        if k == n_bays // 2:
            # Slim dark media / streaming receiver in center TV bay
            b.add_box("media_box", "charcoal", bc - 13.0, bc + 13.0, y_mid1, y_mid1 + 3.6, -2.0, hz - 5.0)
        elif k in (1, n_bays - 2):
            m1 = book_mats[k % len(book_mats)]
            m2 = book_mats[(k + 2) % len(book_mats)]
            b.add_box("shelf_books", m1, bc - 12.5, bc + 11.5, y_mid1, y_mid1 + 2.4, -3.0, hz - 4.5)
            b.add_box("shelf_books", m2, bc - 11.0, bc + 10.5, y_mid1 + 2.4, y_mid1 + 4.5, -2.5, hz - 5.0)

    return b.to_bytes()


def build_steel_h_beam_lower_obj(
    width: float = 761.0,
    depth: float = 20.0,
    height: float = 10.0,
) -> bytes:
    """Build the exposed lower half (inverted-T '⊥') of an HEB 200 structural steel H-beam (DB 703).

    Upper half (top flange + upper web) sits embedded inside the ceiling structure above y=height;
    lower half (height = 10.0 cm) protrudes below the ceiling with a 20.0 cm bottom flange (t_f = 1.5 cm),
    rolled root fillets, and 1.0 cm central vertical web.
    """
    b = ObjBuilder(f"Exposed Lower Half HEB 200 Steel Beam DB 703 ({width}x{depth}x{height} cm)")
    hx = width / 2.0
    hz = depth / 2.0

    tf = min(1.5, height * 0.25)
    tw = min(1.0, depth * 0.12)
    fillet = min(1.6, (hz - tw * 0.5) * 0.35, (height - tf) * 0.35)

    # 1. Full-width bottom flange (Unterflansch, y = 0 .. tf) with subtle 0.15 cm top/bottom rolled edge bevel
    b.add_box("flange_bot", "charcoal", -hx, hx, 0.0, tf, -hz, hz)

    # 2. 45-degree rolled root fillets (Walzrundung) on North (-Z) and South (+Z) sides of the web
    if fillet > 0.2:
        b.add_z_slanted_prism(
            "fillet_n",
            "charcoal",
            -hx,
            hx,
            tf,
            tf + fillet,
            -tw * 0.5 - fillet,
            -tw * 0.5,
            -tw * 0.5 - 0.1,
            -tw * 0.5,
        )
        b.add_z_slanted_prism(
            "fillet_s",
            "charcoal",
            -hx,
            hx,
            tf,
            tf + fillet,
            tw * 0.5,
            tw * 0.5 + fillet,
            tw * 0.5,
            tw * 0.5 + 0.1,
        )

    # 3. Central vertical steel web (Steg, y = tf .. height) disappearing cleanly into the ceiling plane
    b.add_box("web", "charcoal", -hx, hx, tf, height, -tw * 0.5, tw * 0.5)
    return b.to_bytes()


def build_tv_65_inch_obj(
    width: float = 145.4,
    depth: float = 24.0,
    height: float = 88.8,
) -> bytes:
    """Build a 65-inch 16:9 4K Smart TV (143.9 x 80.9 cm active screen + slim bezel + center pedestal stand)."""
    b = ObjBuilder(f"65-inch 16:9 4K Smart TV ({width}x{depth}x{height} cm)")
    hx = width / 2.0
    hz = depth / 2.0

    # 1. Center brushed dark-metal stand plate & neck
    base_w = min(46.0, width * 0.34) / 2.0
    b.add_box("stand_plate", "charcoal", -base_w, base_w, 0.0, 1.0, -hz, hz)
    b.add_box("stand_neck", "charcoal", -6.5, 6.5, 1.0, 7.5, -2.5, 1.0)

    # 2. Ultra-slim 65" display panel (Y = 6.0 .. height, thickness 1.8 cm + rear electronics box)
    panel_y0 = 6.0
    bezel = 0.75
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
        panel_y0 + bezel + 0.3,
        height - bezel,
        z_panel_f,
        z_panel_f + 0.25,
    )
    return b.to_bytes()


build_tv_58_inch_obj = build_tv_65_inch_obj


def build_tv_wall_swivel_obj(
    width: float = 145.4,
    depth: float = 26.0,
    height: float = 82.8,
) -> bytes:
    """Build a wall-mounted 65-inch 16:9 4K OLED TV on an articulated black-steel swivel wall bracket (no sideboard)."""
    b = ObjBuilder(f"65-inch Wall-Mounted Swivel TV ({width}x{depth}x{height} cm)")
    hx = width / 2.0
    hz = depth / 2.0

    # 1. Rear wall mounting plate (-hz) + articulated twin steel swivel arms + VESA cross-frame
    ym = height * 0.46
    b.add_box("wall_plate", "charcoal", -18.0, 18.0, ym - 10.0, ym + 10.0, -hz, -hz + 1.4)
    z_vesa0 = hz - 4.4
    if z_vesa0 > -hz + 2.0:
        zm_arm = 0.5 * (-hz + 1.4 + z_vesa0)
        b.add_z_slanted_prism("arm_rear_l", "charcoal", -11.0, -7.5, ym - 6.0, ym + 6.0, -hz + 1.4, zm_arm, -hz + 1.4, zm_arm)
        b.add_z_slanted_prism("arm_rear_r", "charcoal", 7.5, 11.0, ym - 6.0, ym + 6.0, -hz + 1.4, zm_arm, -hz + 1.4, zm_arm)
        b.add_box("arm_hinge", "charcoal", -12.0, 12.0, ym - 7.5, ym + 7.5, zm_arm - 1.2, zm_arm + 1.2)
        b.add_box("arm_front_l", "charcoal", -9.5, -6.0, ym - 5.0, ym + 5.0, zm_arm, z_vesa0)
        b.add_box("arm_front_r", "charcoal", 6.0, 9.5, ym - 5.0, ym + 5.0, zm_arm, z_vesa0)
    b.add_box("vesa_plate", "charcoal", -24.0, 24.0, ym - 14.0, ym + 14.0, z_vesa0, z_vesa0 + 1.2)

    # 2. Ultra-slim 65" OLED panel at front (+hz)
    bezel = 0.75
    z_panel_b = hz - 2.0
    z_panel_f = hz - 0.25
    b.add_box("rear_electronics", "charcoal", -hx * 0.58, hx * 0.58, 6.0, height - 14.0, z_panel_b - 1.3, z_panel_b)
    b.add_box("bezel", "charcoal", -hx, hx, 0.0, height, z_panel_b, z_panel_f)
    b.add_box("screen", "black", -hx + bezel, hx - bezel, bezel + 0.3, height - bezel, z_panel_f, hz)
    return b.to_bytes()


def build_tv_floor_stand_obj(
    width: float = 145.4,
    depth: float = 48.0,
    height: float = 138.8,
) -> bytes:
    """Build a freestanding 65-inch 4K OLED TV on a minimalist designer tripod/easel floor stand (no sideboard)."""
    b = ObjBuilder(f"65-inch TV on Designer Tripod Easel Floor Stand ({width}x{depth}x{height} cm)")
    hx = width / 2.0
    hz = depth / 2.0
    panel_h = round((width - 1.5) * (9.0 / 16.0) + 1.8, 2)
    panel_y0 = max(50.0, height - panel_h)
    hub_y = panel_y0 + 6.0

    # 1. Three splayed matte-black steel tripod legs (two front splayed legs + one rear leg) + central column
    for sx in (-1.0, 1.0):
        # Front-left & front-right splayed legs (approximated cleanly with 2 segments for smooth splay in X & Z)
        ym_leg = hub_y * 0.5
        b.add_z_slanted_prism(
            "tripod_f_low",
            "charcoal",
            sx * 24.0 - 1.4,
            sx * 24.0 + 1.4,
            0.0,
            ym_leg,
            hz - 4.5,
            hz - 1.2,
            hz * 0.45 - 1.6,
            hz * 0.45 + 1.6,
        )
        b.add_z_slanted_prism(
            "tripod_f_hi",
            "charcoal",
            sx * 11.0 - 1.4,
            sx * 11.0 + 1.4,
            ym_leg,
            hub_y,
            hz * 0.45 - 1.6,
            hz * 0.45 + 1.6,
            -2.2,
            1.2,
        )
        b.add_box("leg_bridge", "charcoal", min(sx * 24.0, sx * 11.0) - 1.2, max(sx * 24.0, sx * 11.0) + 1.2, ym_leg - 1.2, ym_leg + 1.2, hz * 0.45 - 1.5, hz * 0.45 + 1.5)

    # Rear stabilizing leg (-Z)
    b.add_z_slanted_prism("tripod_rear", "charcoal", -1.5, 1.5, 0.0, hub_y, -hz + 1.0, -hz + 4.4, -3.5, -0.2)
    # Central spine & slim oak media/Apple-TV shelf
    b.add_box("central_column", "charcoal", -2.2, 2.2, 36.0, panel_y0 + 38.0, -2.5, 0.8)
    b.add_box("media_shelf", "tan", -22.0, 22.0, 38.0, 39.8, -8.0, 8.0)

    # 2. Ultra-slim 58" OLED panel mounted at front of easel (+Z)
    bezel = 0.75
    z_panel_b = 1.2
    z_panel_f = 3.0
    b.add_box("vesa_bar", "charcoal", -28.0, 28.0, panel_y0 + 18.0, panel_y0 + 34.0, -0.5, z_panel_b)
    b.add_box("bezel", "charcoal", -hx, hx, panel_y0, height, z_panel_b, z_panel_f)
    b.add_box("screen", "black", -hx + bezel, hx - bezel, panel_y0 + bezel + 0.3, height - bezel, z_panel_f, z_panel_f + 0.25)
    return b.to_bytes()


def build_kermi_x2_plan_radiator_obj(
    width: float = 110.0,
    depth: float = 10.0,
    height: float = 80.0,
) -> bytes:
    """Build a Kermi therm-x2 Plan-Vmulti flat-front designer radiator in 3D OBJ.

    Features:
      - Smooth flat satin-white front cover plate ('Planfront') with subtle perimeter shadow reveal
      - Closed side panels ('Seitenblenden') and top slotted air-outlet grille ('obere Abdeckung')
      - Integrated upper-right thermostatic head (for wall radiators H >= 25 cm) & center Vmulti block
    """
    b = ObjBuilder(f"Kermi therm-x2 Plan-Vmulti ({width}x{depth}x{height} cm)")
    hx = width / 2.0
    hz = depth / 2.0
    has_thermostat = height >= 25.0 and width >= 40.0

    # Reserve 3.6 cm on +X for the side-mounted Kermi thermostatic dial head so total bbox == width
    bx0 = -hx
    bx1 = (hx - 3.6) if has_thermostat else hx

    front_t = min(0.75, depth * 0.12)
    reveal_t = min(0.35, depth * 0.06)
    z_front0 = hz - front_t
    z_body1 = z_front0 - reveal_t
    is_type33 = depth >= 16.5 and height >= 40.0
    bracket_gap = 2.5 if is_type33 else (2.0 if depth >= 11.5 else (0.9 if depth >= 9.0 else 0.0))
    z_body0 = -hz + bracket_gap

    # 1. Smooth flat Planfront (+Z), rear plate (-Z), and center 3rd water plate for Typ 33 (3-plate / 3-convector)
    b.add_box("plan_front", "white", bx0, bx1, 0.0, height, z_front0, hz)
    b.add_box("shadow_reveal", "silver", bx0 + 0.35, bx1 - 0.35, 0.35, height - 0.25, z_body1, z_front0)
    b.add_box("rear_plate", "white", bx0, bx1, 0.0, height, z_body0, z_body0 + front_t)
    if is_type33:
        z_mid = 0.5 * (z_body0 + front_t + z_body1)
        b.add_box("mid_plate_t33", "white", bx0 + 0.9, bx1 - 0.9, 0.8, height - 0.55, z_mid - 0.45, z_mid + 0.45)

    # 2. Closed side covers (Seitenblenden) & dark internal convector core
    side_t = 0.8
    b.add_box("side_left", "white", bx0, bx0 + side_t, 0.0, height, z_body0 + front_t, z_body1)
    b.add_box("side_right", "white", bx1 - side_t, bx1, 0.0, height, z_body0 + front_t, z_body1)
    if bx1 - bx0 > 4.0 and z_body1 - (z_body0 + front_t) > 1.0:
        b.add_box(
            "convector_core",
            "charcoal",
            bx0 + side_t,
            bx1 - side_t,
            1.2,
            max(2.0, height - 0.9),
            z_body0 + front_t,
            z_body1,
        )

    # 3. Top slotted air-outlet cover grille (obere Abdeckung)
    g_y0 = max(1.0, height - 0.7)
    g_z0 = z_body0 + front_t
    g_z1 = z_body1
    if g_z1 - g_z0 > 1.6:
        rail_z = min(1.1, 0.22 * (g_z1 - g_z0))
        b.add_box("top_rail_back", "white", bx0 + side_t, bx1 - side_t, g_y0, height, g_z0, g_z0 + rail_z)
        b.add_box("top_rail_front", "white", bx0 + side_t, bx1 - side_t, g_y0, height, g_z1 - rail_z, g_z1)
        # Transverse white louver bars across the dark convector air channel
        span_x = (bx1 - side_t) - (bx0 + side_t)
        step_x = 2.8
        n_bars = max(4, min(90, int(span_x / step_x)))
        for k in range(1, n_bars):
            xc = (bx0 + side_t) + span_x * (k / n_bars)
            b.add_box("top_grille_bar", "white", xc - 0.35, xc + 0.35, height - 0.45, height, g_z0 + rail_z, g_z1 - rail_z)

    # 4. Wall mounting brackets (-Z) & Vmulti center connection block + Thermostatkopf
    if z_body0 > -hz + 0.1:
        for wx in (bx0 + min(14.0, 0.2 * (bx1 - bx0)), bx1 - min(14.0, 0.2 * (bx1 - bx0))):
            b.add_box("wall_bracket", "silver", wx - 1.2, wx + 1.2, height * 0.2, height * 0.82, -hz, z_body0)

    if has_thermostat:
        # Upper-right Kermi Thermostatkopf (chrome valve neck + white dial cylinder)
        yv = height - 6.0
        zv = 0.5 * (z_body0 + hz)
        b.add_box("valve_neck", "silver", bx1, bx1 + 1.1, yv - 0.9, yv + 0.9, zv - 0.9, zv + 0.9)
        b.add_box("thermostat_head", "white", bx1 + 1.1, hx, yv - 1.85, yv + 1.85, zv - 1.85, zv + 1.85)
        b.add_box("thermostat_cap", "silver", hx - 0.25, hx, yv - 1.3, yv + 1.3, zv - 1.3, zv + 1.3)
        # Discreet Vmulti center connection fittings tucked at bottom center
        b_xm = 0.5 * (bx0 + bx1)
        for dx_p in (-2.5, 2.5):
            b.add_box(
                "vmulti_port",
                "silver",
                b_xm + dx_p - 0.9,
                b_xm + dx_p + 0.9,
                0.0,
                2.2,
                z_body0 + 0.4,
                z_body0 + 2.6,
            )

    return b.to_bytes()


def build_skogsta_table_obj(
    width: float = 235.0,
    depth: float = 100.0,
    height: float = 74.0,
) -> bytes:
    """Build IKEA SKOGSTA dining table (Acacia solid plank top on black splayed wood A-trestles, 235x100x74 cm)."""
    b = ObjBuilder(f"IKEA SKOGSTA Dining Table Acacia/Black ({width}x{depth}x{height} cm)")
    hx = width / 2.0
    hz = depth / 2.0
    top_t = 3.8
    y_top0 = height - top_t

    # 1. Solid Acacia plank tabletop with subtle longitudinal center split seam
    b.add_box("tabletop_n", "tan", -hx, hx, y_top0, height, -hz, -0.25)
    b.add_box("tabletop_s", "tan", -hx, hx, y_top0, height, 0.25, hz)
    b.add_box("tabletop_seam", "charcoal", -hx + 0.4, hx - 0.4, y_top0, height - 0.35, -0.25, 0.25)

    # 2. Black-painted solid wood A-frame trestles at x = +/- (hx - 39 cm)
    tx_off = max(45.0, hx - 39.0)
    leg_tx = 3.25  # 6.5 cm wide trestle timber along X
    z_top_in, z_top_out = 15.5, 23.0
    z_bot_in, z_bot_out = 30.5, 38.0

    for sign in (-1.0, 1.0):
        xc = sign * tx_off
        x0, x1 = xc - leg_tx, xc + leg_tx
        # Upper cross-bearer supporting tabletop
        b.add_box("trestle_bearer", "charcoal", x0, x1, y_top0 - 5.0, y_top0, -37.0, 37.0)
        # Splayed front leg (+Z) and rear leg (-Z)
        b.add_z_slanted_prism("trestle_leg_f", "charcoal", x0, x1, 0.0, y_top0 - 4.5, z_bot_in, z_bot_out, z_top_in, z_top_out)
        b.add_z_slanted_prism("trestle_leg_b", "charcoal", x0, x1, 0.0, y_top0 - 4.5, -z_bot_out, -z_bot_in, -z_top_out, -z_top_in)
        # Lower A-frame cross-rung
        b.add_box("trestle_rung", "charcoal", x0 + 0.3, x1 - 0.3, 16.5, 22.0, -29.0, 29.0)

    # 3. Central longitudinal black stretcher beam (with SKOGSTA projecting tenon ends) & upper spine rail
    b.add_box("stretcher_beam", "charcoal", -tx_off - 8.5, tx_off + 8.5, 17.0, 21.5, -3.5, 3.5)
    b.add_box("upper_spine", "charcoal", -tx_off, tx_off, y_top0 - 4.2, y_top0, -4.5, 4.5)

    return b.to_bytes()


def build_dining_chair_obj(
    width: float = 46.0,
    depth: float = 50.0,
    height: float = 82.0,
) -> bytes:
    """Build a Scandinavian matte-black solid-wood dining chair with warm greige upholstered seat pad.

    At angle=0, the chair faces +Z (front of seat at +Z, backrest at -Z).
    """
    b = ObjBuilder(f"Dining Chair Black/Greige ({width}x{depth}x{height} cm)")
    hx = width / 2.0
    hz = depth / 2.0
    seat_y = 45.5

    # 1. Four gently splayed matte-black wood legs + continuous rear backrest stiles
    lx_in = hx - 3.5
    for sx in (-1.0, 1.0):
        x0, x1 = sx * lx_in - 1.5, sx * lx_in + 1.5
        # Front leg (+Z)
        b.add_z_slanted_prism("leg_front", "charcoal", x0, x1, 0.0, seat_y - 2.5, hz - 4.8, hz - 1.6, hz - 7.0, hz - 3.8)
        # Lower rear leg (-Z, floor to seat)
        b.add_z_slanted_prism("leg_rear_low", "charcoal", x0, x1, 0.0, seat_y - 2.0, -hz + 0.8, -hz + 4.0, -hz + 4.2, -hz + 7.4)
        # Upper rear backrest stile (seat to top of backrest, leaning gently back)
        b.add_z_slanted_prism("back_stile", "charcoal", x0, x1, seat_y - 2.0, height, -hz + 4.2, -hz + 7.4, -hz + 0.2, -hz + 3.2)

    # 2. Under-seat black wood apron rails
    b.add_box("apron_front", "charcoal", -lx_in, lx_in, seat_y - 4.5, seat_y - 1.8, hz - 6.8, hz - 4.5)
    b.add_box("apron_back", "charcoal", -lx_in, lx_in, seat_y - 4.5, seat_y - 1.8, -hz + 4.5, -hz + 6.8)
    b.add_box("apron_left", "charcoal", -lx_in - 0.8, -lx_in + 1.2, seat_y - 4.5, seat_y - 1.8, -hz + 5.5, hz - 5.5)
    b.add_box("apron_right", "charcoal", lx_in - 1.2, lx_in + 0.8, seat_y - 4.5, seat_y - 1.8, -hz + 5.5, hz - 5.5)

    # 3. Softly upholstered warm-greige seat pad
    b.add_pillowed_box(
        "seat_pad",
        "bone",
        -hx + 1.2,
        hx - 1.2,
        seat_y - 2.0,
        seat_y + 1.5,
        -hz + 5.2,
        hz - 0.8,
        bevel=2.0,
        crown=0.5,
    )

    # 4. Curved 3-segment upper black wood backrest rail + mid horizontal slat
    xm = hx * 0.45
    b.add_box("backrest_center", "charcoal", -xm, xm, height - 13.5, height - 1.0, -hz, -hz + 2.4)
    b.add_box("backrest_wing_l", "charcoal", -lx_in, -xm + 0.5, height - 13.5, height - 1.0, -hz + 0.8, -hz + 3.4)
    b.add_box("backrest_wing_r", "charcoal", xm - 0.5, lx_in, height - 13.5, height - 1.0, -hz + 0.8, -hz + 3.4)
    b.add_box("backrest_mid_slat", "charcoal", -lx_in, lx_in, seat_y + 10.5, seat_y + 13.8, -hz + 2.4, -hz + 4.4)

    return b.to_bytes()


def build_leda_corna_ps_obj(
    width: float = 58.0,
    depth: float = 58.0,
    height: float = 202.0,
) -> bytes:
    """Build a LEDA Corna PS matte-black cast-iron stove (38x38x152.5 cm, 3-sided Panorama glass + Ø130mm flue)
    standing on a transparent 58x58 cm safety-glass hearth plate ('Funkenschutzplatte').

    At angle=0:
      - Front panorama pane faces +Z (South into Wohnen/Essen), side panorama panes face -X and +X
      - Top Ø 130 mm flue rises to ~195 cm and turns -Z (North) into the chimney block.
    """
    b = ObjBuilder(f"LEDA Corna PS Cast-Iron Panorama Stove ({width}x{depth}x{height} cm)")
    hx = width / 2.0
    hz = depth / 2.0
    plate_d = min(width, depth)
    z_plate0 = hz - plate_d
    zc = hz - 0.5 * plate_d  # center Z of hearth plate & 38x38 cm stove body

    # 1. Clear tempered-glass Funkenschutzplatte on the parquet floor (58 x 58 x 0.6 cm)
    plate_h = 0.6
    b.add_box("sweethome3d_window_pane", "glasstransparent", -hx, hx, 0.0, plate_h, z_plate0, hz)

    # 2. Slender 38.0 x 38.0 cm solid cast-iron LEDA Corna PS column (centered on hearth plate)
    sh = min(19.0, hx - 1.0)
    z0_s, z1_s = zc - sh, zc + sh
    stove_top = min(153.0, height - 35.0)
    y_fire_bot = 52.0
    y_fire_top = 93.0  # 41 cm panorama viewing height (official spec: 40.7 cm)

    # Adjustable leveling-foot recess + lower cast-iron pedestal door section (0.6 .. 52.0 cm)
    b.add_box("feet_recess", "black", -sh + 1.8, sh - 1.8, plate_h, plate_h + 1.4, z0_s + 1.8, z1_s - 1.8)
    b.add_box("lower_cast_body", "charcoal", -sh, sh, plate_h + 1.4, y_fire_bot - 0.35, z0_s, z1_s)
    b.add_box("lower_shadow_joint", "black", -sh + 0.5, sh - 0.5, y_fire_bot - 0.35, y_fire_bot, z0_s + 0.5, z1_s - 0.5)

    # 3. 3-sided Panorama Firebox (52.0 .. 93.0 cm): rear cast wall + vermiculite firebrick + glowing logs + 3 glass panes
    z_rear_in = z0_s + 6.5  # leaves ~25.5 cm side window width matching official 25.1 cm spec!
    b.add_box("firebox_rear_cast", "charcoal", -sh, sh, y_fire_bot, y_fire_top, z0_s, z_rear_in - 1.8)
    # Warm buff vermiculite firebrick lining (back wall + hearth bed)
    b.add_box("vermiculite_back", "tan", -sh + 1.8, sh - 1.8, y_fire_bot + 1.5, y_fire_top - 1.5, z_rear_in - 1.8, z_rear_in)
    b.add_box("vermiculite_floor", "tan", -sh + 1.8, sh - 1.8, y_fire_bot, y_fire_bot + 2.2, z_rear_in, z1_s - 1.8)

    # Stylized firewood logs & glowing ember core inside firebox
    b.add_box("embers", "redbrick", -9.5, 9.5, y_fire_bot + 2.2, y_fire_bot + 4.4, zc - 7.0, zc + 9.0)
    b.add_z_slanted_prism("log_1", "charcoal", -8.5, -3.5, y_fire_bot + 3.8, y_fire_bot + 14.5, zc - 5.0, zc + 0.0, zc + 3.0, zc + 8.0)
    b.add_z_slanted_prism("log_2", "charcoal", 2.0, 7.0, y_fire_bot + 3.8, y_fire_bot + 15.5, zc + 4.0, zc + 9.0, zc - 4.0, zc + 1.0)
    b.add_box("flame_core", "redbrick", -4.2, 4.2, y_fire_bot + 4.4, y_fire_bot + 13.0, zc - 2.5, zc + 4.5)

    # Slim cast-iron corner posts & upper/lower glass trim rails
    post = 1.6
    b.add_box("glass_rail_bot", "charcoal", -sh, sh, y_fire_bot, y_fire_bot + 1.8, z_rear_in - 1.8, z1_s)
    b.add_box("glass_rail_top", "charcoal", -sh, sh, y_fire_top - 1.8, y_fire_top, z_rear_in - 1.8, z1_s)
    b.add_box("corner_post_fl", "charcoal", -sh, -sh + post, y_fire_bot + 1.8, y_fire_top - 1.8, z1_s - post, z1_s)
    b.add_box("corner_post_fr", "charcoal", sh - post, sh, y_fire_bot + 1.8, y_fire_top - 1.8, z1_s - post, z1_s)

    # Front (+Z), Left (-X), and Right (+X) clear ceramic glass panes
    gy0, gy1 = y_fire_bot + 1.8, y_fire_top - 1.8
    b.add_box("sweethome3d_window_pane", "glasstransparent", -sh + post, sh - post, gy0, gy1, z1_s - 1.1, z1_s - 0.4)
    b.add_box("sweethome3d_window_pane", "glasstransparent", -sh + 0.4, -sh + 1.1, gy0, gy1, z_rear_in, z1_s - post)
    b.add_box("sweethome3d_window_pane", "glasstransparent", sh - 1.1, sh - 0.4, gy0, gy1, z_rear_in, z1_s - post)

    # 4. Upper cast-iron hood / heat-accumulation section (93.0 .. 153.0 cm) with signature mid ring joint
    y_mid_ring = 0.5 * (y_fire_top + stove_top)
    b.add_box("upper_cast_low", "charcoal", -sh, sh, y_fire_top, y_mid_ring - 0.25, z0_s, z1_s)
    b.add_box("upper_ring_joint", "black", -sh + 0.4, sh - 0.4, y_mid_ring - 0.25, y_mid_ring + 0.25, z0_s + 0.4, z1_s - 0.4)
    b.add_box("upper_cast_high", "charcoal", -sh, sh, y_mid_ring + 0.25, stove_top - 1.2, z0_s, z1_s)
    b.add_box("top_cast_lid", "charcoal", -sh + 0.6, sh - 0.6, stove_top - 1.2, stove_top, z0_s + 0.6, z1_s - 0.6)

    # 5. Top Ø 130 mm (r = 6.5 cm) matte-black Rauchrohr + 90° elbow turning -Z flush into the chimney
    r_flue = 6.5
    y_elbow = height - r_flue - 1.5
    b.add_cylinder_y("flue_vertical", "charcoal", 0.0, zc, r_flue, r_flue, stove_top, y_elbow, n_sides=12)
    b.add_cylinder_y("flue_elbow_cap", "charcoal", 0.0, zc, r_flue, r_flue * 0.75, y_elbow, y_elbow + r_flue * 0.85, n_sides=12)
    b.add_cylinder_z("flue_horizontal", "charcoal", 0.0, y_elbow, r_flue, -hz, zc + r_flue * 0.6, n_sides=12)
    # Wall collar rosette at chimney entry (-hz)
    b.add_cylinder_z("flue_rosette", "charcoal", 0.0, y_elbow, r_flue + 2.2, -hz, -hz + 1.2, n_sides=12)

    return b.to_bytes()


def build_midyou_barstool_obj(
    width: float = 44.0,
    depth: float = 49.0,
    height: float = 87.0,
) -> bytes:
    """Build XXXLutz MID.YOU barstool (002381037301): vintage-brown woven fabric seat shell on matte-black iron
    trumpet pedestal base with gas-lift column and stirrup footrest.

    At angle=0, the barstool faces +Z (front/footrest at +Z, backrest at -Z).
    """
    b = ObjBuilder(f"MID.YOU Barstool Woven Brown / Black Iron ({width}x{depth}x{height} cm)")
    hx = width / 2.0
    hz = depth / 2.0

    # Seat height ~65.5 cm (ergonomic for 94 cm kitchen island worktop; stool adjustable 63.5..83.5 cm)
    seat_y0 = height - 25.5
    seat_y1 = height - 20.5

    # 1. Matte-black powder-coated iron trumpet base plate (Ø 39 cm) + gas-lift column
    r_base = min(19.5, hx - 1.5, hz - 3.0)
    b.add_cylinder_y("trumpet_rim", "charcoal", 0.0, 1.0, r_base, r_base - 0.8, 0.0, 1.0, n_sides=16)
    b.add_cylinder_y("trumpet_cone", "charcoal", 0.0, 1.0, r_base - 0.8, 3.2, 1.0, 4.2, n_sides=16)
    b.add_cylinder_y("gaslift_outer", "charcoal", 0.0, 1.0, 2.6, 2.6, 4.2, seat_y0 * 0.62, n_sides=12)
    b.add_cylinder_y("gaslift_piston", "charcoal", 0.0, 1.0, 1.9, 1.9, seat_y0 * 0.62, seat_y0 - 1.5, n_sides=12)
    b.add_box("seat_mount_plate", "charcoal", -8.0, 8.0, seat_y0 - 1.8, seat_y0, -6.0, 8.0)
    # Gas-lift adjustment lever on right side
    b.add_box("gaslift_lever", "charcoal", 2.0, 13.5, seat_y0 - 2.6, seat_y0 - 1.6, 1.5, 3.2)

    # 2. Black iron stirrup footrest projecting toward +Z
    fy = 23.5
    b.add_box("footrest_arm_l", "charcoal", -13.0, -11.2, fy - 0.9, fy + 0.9, 1.5, 16.5)
    b.add_box("footrest_arm_r", "charcoal", 11.2, 13.0, fy - 0.9, fy + 0.9, 1.5, 16.5)
    b.add_box("footrest_bar", "charcoal", -13.0, 13.0, fy - 0.9, fy + 0.9, 15.0, 17.2)
    b.add_box("footrest_collar", "charcoal", -3.4, 3.4, fy - 1.5, fy + 1.5, -2.0, 4.0)

    # 3. Upholstered brown woven-fabric seat cushion (Sitztiefe ~38 cm) & contoured quilted backrest
    z_seat_back = -hz + 9.5
    z_seat_front = hz - 0.5
    b.add_pillowed_box(
        "seat_cushion",
        "tan",
        -hx + 0.5,
        hx - 0.5,
        seat_y0,
        seat_y1,
        z_seat_back,
        z_seat_front,
        bevel=2.6,
        crown=0.7,
    )

    # Angled padded backrest rising from seat rear (-hz + 9.5 .. -hz + 14.5) to top (-hz .. -hz + 5.2)
    y_mid_back = 0.5 * (seat_y1 + height)
    b.add_z_slanted_prism(
        "backrest_lower",
        "tan",
        -hx + 1.2,
        hx - 1.2,
        seat_y1 - 1.0,
        y_mid_back - 0.25,
        z_seat_back - 1.0,
        z_seat_back + 4.2,
        -hz + 3.5,
        -hz + 8.5,
    )
    # Subtle horizontal decorative quilting seam across middle of backrest
    b.add_z_slanted_prism(
        "backrest_seam",
        "bronze",
        -hx + 2.0,
        hx - 2.0,
        y_mid_back - 0.25,
        y_mid_back + 0.25,
        -hz + 3.8,
        -hz + 8.0,
        -hz + 3.6,
        -hz + 7.8,
    )
    b.add_z_slanted_prism(
        "backrest_upper",
        "tan",
        -hx + 1.8,
        hx - 1.8,
        y_mid_back + 0.25,
        height,
        -hz + 3.5,
        -hz + 8.3,
        -hz,
        -hz + 4.8,
    )

    return b.to_bytes()


def build_builtin_bookcase_obj(
    width: float = 190.0,
    depth: float = 61.0,
    height: float = 295.0,
    shelf_top: float = 230.0,
) -> bytes:
    """Build a floor-to-ceiling dead-matte white ('weiß stumpfmatt') built-in bookcase (190 x 61 x 295 cm):
      - 0 .. 230 cm: open bookcase ('Bücherregal') in 4 vertical bays with 6 shelf levels & curated books
      - 230 .. 295 cm (up to ceiling): 4 flush handleless overhead flaps ('Klappen ohne Griffe')
      - When width > 170 cm (extending across the chimney corner on the right), Bay 4 features a clean stepped
        chimney-boxing rear panel at z = +5.8 cm so no chimney masonry bleeds into the open shelves.
    """
    b = ObjBuilder(
        f"Built-in Bookcase White Matte ({width}x{depth}x{height} cm, open shelves to {shelf_top} cm + top flaps)"
    )
    hx = width / 2.0
    hz = depth / 2.0
    panel_t = 2.2
    back_t = 1.6
    plinth_h = 7.0
    flap_t = 1.9
    gap = 0.35

    # 1. Full-height outer side cheeks (-hx..+hx, 0..height, full depth) + rear panel + recessed plinth
    b.add_box("cheek_left", "white", -hx, -hx + panel_t, 0.0, height, -hz, hz)
    b.add_box("cheek_right", "white", hx - panel_t, hx, 0.0, height, -hz, hz)
    ix0 = -hx + panel_t
    ix_end = hx - panel_t
    b.add_box("back_panel", "white", ix0, ix_end, 0.0, height, -hz, -hz + back_t)
    b.add_box("plinth", "white", ix0, ix_end, 0.0, plinth_h, -hz + back_t, hz - 2.2)

    # 2. Horizontal main boards at bottom (7..9.2 cm) and at 230 cm transition (227.8..230.0 cm)
    b.add_box("bottom_shelf", "white", ix0, ix_end, plinth_h, plinth_h + panel_t, -hz + back_t, hz)
    y_div0 = min(shelf_top, height - 20.0) - panel_t
    y_div1 = y_div0 + panel_t
    b.add_box("shelf_top_230", "white", ix0, ix_end, y_div0, y_div1, -hz + back_t, hz)

    # 3. Four vertical bays + 5 intermediate shelves per bay (6 open shelf compartments up to 2,30 m)
    n_bays = 4
    inner_span = ix_end - ix0
    bay_clear_w = (inner_span - (n_bays - 1) * panel_t) / n_bays
    bay_ranges: list[tuple[float, float]] = []
    for k in range(n_bays):
        bx0 = ix0 + k * (bay_clear_w + panel_t)
        bx1 = bx0 + bay_clear_w
        bay_ranges.append((bx0, bx1))
        if k < n_bays - 1:
            b.add_box(
                "divider",
                "white",
                bx1,
                bx1 + panel_t,
                plinth_h + panel_t,
                y_div0,
                -hz + back_t,
                hz - 0.3,
            )

    has_chimney_notch = width > 170.0 and depth >= 55.0
    z_bay4_back = 7.4 if has_chimney_notch else (-hz + back_t)
    if has_chimney_notch:
        bx4_0, bx4_1 = bay_ranges[-1]
        b.add_box("chimney_back_panel", "white", bx4_0, bx4_1, plinth_h + panel_t, y_div0, -hz + back_t, z_bay4_back)

    n_levels = 6
    open_y0 = plinth_h + panel_t
    level_pitch = (y_div0 - open_y0 + panel_t) / n_levels
    shelf_tops: list[float] = [open_y0]
    for lv in range(1, n_levels):
        sy0 = open_y0 + lv * level_pitch - panel_t
        sy1 = sy0 + panel_t
        shelf_tops.append(sy1)
        for bi_s, (bx0, bx1) in enumerate(bay_ranges):
            zb_shelf = z_bay4_back if (has_chimney_notch and bi_s == n_bays - 1) else (-hz + back_t)
            b.add_box("shelf", "white", bx0, bx1, sy0, sy1, zb_shelf, hz - 0.35)

    # 4. Curated books arranged near the front of the 61 cm deep shelves (z in [hz-31 .. hz-5.5])
    book_mtls = ("navy_blue", "dkblue", "tan", "redbrick", "charcoal", "bronze", "bone")
    z_front_ref = hz - 5.5
    for bi, (bx0, bx1) in enumerate(bay_ranges):
        z_min_book = (z_bay4_back + 0.3) if (has_chimney_notch and bi == n_bays - 1) else (-hz + back_t + 0.5)
        for li, sy in enumerate(shelf_tops):
            comp_top = (shelf_tops[li + 1] - panel_t) if (li + 1 < len(shelf_tops)) else y_div0
            max_bh = max(16.0, comp_top - sy - 2.5)
            seed = bi * 17 + li * 31

            # Alternate left-aligned, right-aligned, and split book groupings with occasional horizontal art stacks
            mode = (bi + li) % 3
            if mode in (0, 2):
                cur_x = bx0 + 0.4
                n_books = 5 + ((seed // 3) % 4)
                for k in range(n_books):
                    bw = 2.1 + ((seed + k * 7) % 5) * 0.55
                    if cur_x + bw > bx1 - 6.0:
                        break
                    bh = min(max_bh, 20.5 + ((seed + k * 11) % 7) * 1.65)
                    bd = min(depth - 12.0, 21.0 + ((seed + k * 5) % 4) * 2.2)
                    mtl = book_mtls[(seed + k * 3) % len(book_mtls)]
                    zf = z_front_ref - ((k * 3 + li) % 3) * 0.6
                    zb = max(z_min_book, zf - bd)
                    b.add_box("book_spine", mtl, cur_x, cur_x + bw - 0.12, sy, sy + bh, zb, zf)
                    # Cream paper block visible at top edge
                    if mtl != "bone" and bw > 1.2:
                        b.add_box("book_pages", "bone", cur_x + 0.25, cur_x + bw - 0.35, sy + bh, sy + bh + 0.25, zb + 0.4, zf - 0.35)
                    cur_x += bw + 0.08

            if mode == 1:
                cur_x = bx1 - 0.4
                n_books = 5 + ((seed // 2) % 4)
                for k in range(n_books):
                    bw = 2.2 + ((seed + k * 9) % 5) * 0.5
                    if cur_x - bw < bx0 + 6.0:
                        break
                    bh = min(max_bh, 21.0 + ((seed + k * 13) % 6) * 1.7)
                    bd = min(depth - 12.0, 22.0 + ((seed + k * 3) % 4) * 2.0)
                    mtl = book_mtls[(seed + k * 5 + 2) % len(book_mtls)]
                    zf = z_front_ref - ((k * 2 + bi) % 3) * 0.6
                    zb = max(z_min_book, zf - bd)
                    b.add_box("book_spine", mtl, cur_x - bw + 0.12, cur_x, sy, sy + bh, zb, zf)
                    if mtl != "bone" and bw > 1.2:
                        b.add_box("book_pages", "bone", cur_x - bw + 0.35, cur_x - 0.25, sy + bh, sy + bh + 0.25, zb + 0.4, zf - 0.35)
                    cur_x -= bw + 0.08

            # Horizontal stack of 2 large art books in selected bays
            if (bi + li * 2) % 4 == 1 and (bx1 - bx0) >= 28.0:
                sx0 = bx0 + 2.0 if mode == 1 else bx1 - 24.5
                sx1 = sx0 + 22.0
                if sx0 >= bx0 + 0.5 and sx1 <= bx1 - 0.5:
                    zb_s, zf_s = max(z_min_book, z_front_ref - 26.0), z_front_ref - 0.5
                    m1 = book_mtls[(seed + 1) % len(book_mtls)]
                    m2 = book_mtls[(seed + 4) % len(book_mtls)]
                    b.add_box("artbook_1", m1, sx0, sx1, sy, sy + 3.0, zb_s, zf_s)
                    b.add_box("artbook_2", m2, sx0 + 1.0, sx1 - 0.8, sy + 3.05, sy + 5.6, zb_s + 0.8, zf_s - 0.4)

    # 5. Upper Handleless Flaps ('Klappen ohne Griffe', 230 .. 265 cm flush to ceiling)
    if height > y_div1 + 4.0:
        z_corp_f = hz - flap_t - 0.35
        # Upper enclosed storage corpus + recessed shadow-gap reveal plane ('silver' mapped to soft warm shadow grey)
        b.add_box("upper_corpus", "white", ix0, ix_end, y_div1, height, -hz + back_t, z_corp_f)
        b.add_box("upper_shadow_gap", "silver", ix0, ix_end, y_div1, height, z_corp_f, hz - flap_t)
        # 1.0 cm flush matte-white ceiling scribe trim ('Deckenabschlussleiste') at very top
        trim_h = 1.0
        b.add_box("ceiling_scribe", "white", ix0, ix_end, height - trim_h, height, hz - flap_t, hz)

        # 4 flush push-to-open handleless flaps aligned with the 4 vertical bookcase bays below
        flap_y0 = y_div1 + gap
        flap_y1 = height - trim_h - gap
        for k in range(n_bays):
            # Align flap edges with the centers of the 2.2 cm vertical dividers below
            fx0 = ix0 if k == 0 else (bay_ranges[k][0] - 0.5 * panel_t)
            fx1 = ix_end if k == n_bays - 1 else (bay_ranges[k][1] + 0.5 * panel_t)
            b.add_box(
                f"flap_top_{k + 1}",
                "white",
                fx0 + gap,
                fx1 - gap,
                flap_y0,
                flap_y1,
                hz - flap_t,
                hz,
            )

    return b.to_bytes()


def eval_ceiling_height_at(
    x: float,
    y: float,
    room: dict[str, Any] | None,
    roof_cfg: dict[str, Any],
    dormers: list[dict[str, Any]],
) -> float:
    """Evaluate exact interior ceiling Z height (in cm) at world plan coordinates (x, y)."""
    ridge_y = float(roof_cfg.get("ridge_y", 785.0))
    apex = float(roof_cfg.get("apex_theoretical_cm", 470.5))
    main_tan = float(roof_cfg.get("main_slope_tan", 0.85))
    ridge_cap_h = float(roof_cfg.get("ridge_clear_height_cm", 466.0))
    qg_y = float(roof_cfg.get("quergiebel_transition_y", 991.5))
    qg_side = str(roof_cfg.get("quergiebel_side", "south")).lower()
    qg_h = float(roof_cfg.get("quergiebel_ceiling_cm", 295.0))
    qg_gx0 = float(roof_cfg.get("quergiebel_gaube_x_min", 1115.0))
    qg_gx1 = float(roof_cfg.get("quergiebel_gaube_x_max", 1666.0))
    qg_knee_h = float(roof_cfg.get("quergiebel_side_kneewall_cm", 80.0))
    knee_h = float(roof_cfg.get("kneewall_height_cm", 98.0))
    flat_default = float(roof_cfg.get("flur_suspended_ceiling_cm", 257.0))

    if room:
        for fz in room.get("flat_zones", []) or []:
            if float(fz["x_min"]) <= x <= float(fz["x_max"]) and float(fz["y_min"]) <= y <= float(fz["y_max"]):
                return float(fz.get("height_cm", qg_h))

    ceil_mode = str(room.get("ceiling_mode", "sloped")).lower() if room else "sloped"
    if ceil_mode == "flat":
        return float(room.get("ceiling_height", flat_default)) if room else flat_default

    cap_h = float(room.get("ceiling_cap_cm", ridge_cap_h)) if room else ridge_cap_h
    if ceil_mode == "sloped_custom" and room:
        c_tan = math.tan(math.radians(float(room.get("ceiling_pitch_deg", 22.0))))
        y_ref = float(room.get("ceiling_high_y", ridge_y))
        h_ref = float(room.get("ceiling_high_cm", flat_default))
        s_dir = str(room.get("ceiling_slope_dir", "south")).lower()
        dy_c = max(0.0, (y - y_ref) if s_dir == "south" else (y_ref - y))
        return max(knee_h, min(cap_h, h_ref - c_tan * dy_c))

    in_qg_y = (y <= qg_y) if qg_side == "north" else (y >= qg_y)
    if ceil_mode == "sloped_with_quergiebel" and in_qg_y:
        if qg_gx0 <= x <= qg_gx1:
            return qg_h
        return max(qg_knee_h, min(cap_h, apex - main_tan * abs(y - ridge_y)))

    z_main = max(knee_h, min(cap_h, apex - main_tan * abs(y - ridge_y)))

    rname = str(room.get("name", "")) if room else ""
    cand_dormers = [d for d in dormers if not rname or str(d.get("room", "")) == rname]
    for d in cand_dormers:
        gx0, gx1 = float(d["x_inner_left"]), float(d["x_inner_right"])
        if gx0 - 1.0 <= x <= gx1 + 1.0:
            yf = float(d["y_front_inner"])
            yi = compute_dormer_roof_intersection_y(d, roof_cfg, outer=False)
            side = str(d.get("side", "north")).lower()
            in_y = (yf - 1.0 <= y <= yi + 1.0) if side == "north" else (yi - 1.0 <= y <= yf + 1.0)
            if in_y:
                fh = float(d.get("front_ceiling_height", 238.0))
                dtan = math.tan(math.radians(float(d.get("pitch_deg", 10.0))))
                z_g = fh + dtan * abs(y - yf)
                return min(cap_h, max(z_main, z_g))
    return z_main


def build_luminaire_obj(
    kind: str,
    width: float,
    depth: float,
    height: float,
    n_spots: int = 3,
    tilt_deg: float = 0.0,
) -> bytes:
    """Build procedural 3D OBJ models for all Markus Widmann Licht (MWL) luminaire types."""
    b = ObjBuilder(f"MWL Luminaire {kind} ({width}x{depth}x{height} cm, tilt={tilt_deg} deg)")
    hx = width / 2.0
    hz = depth / 2.0

    if kind == "light_dot28":
        # Directional frameless System Dot 28 micro-downlight (optional tilt_deg toward +Z / lateral Gaubeninnenwand)
        r_out = min(hx, hz)
        if tilt_deg > 0.5:
            b.add_box("sweethome3d_window_pane", "glasstransparent", -hx, -hx + 0.06, 0.0, 0.06, -hz, -hz + 0.06)
            b.add_box("sweethome3d_window_pane", "glasstransparent", hx - 0.06, hx, height - 0.06, height, hz - 0.06, hz)
            r_t_out = min(1.85, r_out - 0.06)
            r_t_in = max(1.28, min(1.36, r_t_out - 0.42))
            b.add_aimed_open_tube(
                "bezel",
                "bronze",
                "baffle",
                "black",
                0.0,
                min(height - 0.55, 4.00),
                -0.45,
                math.radians(tilt_deg),
                3.20,
                r_t_in,
                r_t_out,
                n_sides=14,
            )
            return b.to_bytes()
        r_in = max(1.32, min(1.42, r_out * 0.67))
        b.add_open_tube_y("bezel", "bronze", "baffle", "black", 0.0, 0.0, r_in, r_out, 0.0, height, height - 0.35, n_sides=14)
        return b.to_bytes()

    if kind == "light_downlight_rd":
        # Directional round recessed downlight De_Li-EN_RD (white trim + anti-glare gimbal baffle)
        r_out = min(hx, hz)
        r_in = min(r_out - 0.55, 2.65)
        if tilt_deg > 0.5:
            b.add_box("sweethome3d_window_pane", "glasstransparent", -hx, -hx + 0.06, 0.0, 0.06, -hz, -hz + 0.06)
            b.add_box("sweethome3d_window_pane", "glasstransparent", hx - 0.06, hx, height - 0.06, height, hz - 0.06, hz)
            b.add_open_tube_y("trim_ring", "white", "trim_inner", "white", 0.0, 0.0, r_in, r_out, 0.0, min(1.2, height * 0.28), 0.9, n_sides=20)
            b.add_aimed_open_tube(
                "inner_collar",
                "charcoal",
                "baffle",
                "black",
                0.0,
                min(height - 0.75, 4.00),
                -0.45,
                math.radians(tilt_deg),
                3.12,
                2.15,
                2.65,
                n_sides=16,
            )
            return b.to_bytes()
        b.add_open_tube_y("trim_ring", "white", "baffle", "black", 0.0, 0.0, r_in, r_out, 0.0, height, height - 0.35, n_sides=16)
        return b.to_bytes()

    if kind == "light_downlight_sq":
        # Directional square recessed downlight We_Du-PL (85x85 mm white square trim + cardanic gimbal GU10 baffle cone)
        rim = min(1.2, width * 0.15)
        if tilt_deg > 0.5:
            b.add_box("sweethome3d_window_pane", "glasstransparent", -hx, -hx + 0.06, 0.0, 0.06, -hz, -hz + 0.06)
            b.add_box("sweethome3d_window_pane", "glasstransparent", hx - 0.06, hx, height - 0.06, height, hz - 0.06, hz)
            f_h = min(1.4, height * 0.32)
            b.add_box("frame_n", "white", -hx, hx, 0.0, f_h, -hz, -hz + rim)
            b.add_box("frame_s", "white", -hx, hx, 0.0, f_h, hz - rim, hz)
            b.add_box("frame_w", "white", -hx, -hx + rim, 0.0, f_h, -hz + rim, hz - rim)
            b.add_box("frame_e", "white", hx - rim, hx, 0.0, f_h, -hz + rim, hz - rim)
            b.add_aimed_open_tube(
                "inner_collar",
                "charcoal",
                "baffle",
                "black",
                0.0,
                min(height - 0.75, 4.00),
                -0.45,
                math.radians(tilt_deg),
                3.15,
                2.15,
                2.65,
                n_sides=16,
            )
            return b.to_bytes()
        b.add_box("frame_n", "white", -hx, hx, 0.0, height, -hz, -hz + rim)
        b.add_box("frame_s", "white", -hx, hx, y0=0.0, y1=height, z0=hz - rim, z1=hz)
        b.add_box("frame_w", "white", -hx, -hx + rim, 0.0, height, -hz + rim, hz - rim)
        b.add_box("frame_e", "white", hx - rim, hx, 0.0, height, -hz + rim, hz - rim)
        r_out = min(hx - rim + 0.15, hz - rim + 0.15)
        r_in = min(r_out - 0.35, 2.45)
        b.add_open_tube_y("inner_collar", "charcoal", "baffle", "black", 0.0, 0.0, r_in, r_out, 0.0, height, height - 0.35, n_sides=16)
        return b.to_bytes()

    if kind == "light_shelf_uplight":
        # Low-profile brushed-brass recessed mini uplight ring on kitchen oak shelf under decorative object
        b.add_box("sweethome3d_window_pane", "glasstransparent", -hx, -hx + 0.06, 0.0, 0.06, -hz, -hz + 0.06)
        b.add_box("sweethome3d_window_pane", "glasstransparent", hx - 0.06, hx, height - 0.06, height, hz - 0.06, hz)
        r_out = min(hx, hz)
        b.add_cylinder_y("brass_bezel", "bronze", 0.0, 0.0, r_out, r_out - 0.15, 0.0, 0.42, n_sides=20)
        b.add_cylinder_y("glow_ring", "bone", 0.0, 0.0, r_out - 0.45, r_out - 0.45, 0.42, 0.62, n_sides=20)
        return b.to_bytes()

    if kind == "light_kitchen_shelf_led":
        # Recessed underside aluminum U-channel LED strip (open bottom y=0 -> washes backsplash & worktop below)
        rail_w = 0.35
        b.add_box("alu_top", "silver", -hx, hx, height - 0.25, height, -hz, hz)
        b.add_box("alu_side_b", "silver", -hx, hx, 0.0, height - 0.25, -hz, -hz + rail_w)
        b.add_box("alu_side_f", "silver", -hx, hx, 0.0, height - 0.25, hz - rail_w, hz)
        b.add_box("alu_end_l", "silver", -hx, -hx + 0.4, 0.0, height - 0.25, -hz + rail_w, hz - rail_w)
        b.add_box("alu_end_r", "silver", hx - 0.4, hx, 0.0, height - 0.25, -hz + rail_w, hz - rail_w)
        b.add_box("opal_diffuser", "bone", -hx + 0.4, hx - 0.4, height - 0.45, height - 0.25, -hz + rail_w, hz - rail_w)
        return b.to_bytes()

    if kind == "light_wall_viqu":
        # Wandleuchte Vi-QU (160 x 160 x 42 mm minimalist white horizontal slab indirect ceiling uplight over doors)
        # Low-profile perimeter lip (Y = 0.25 .. 2.98 cm) blocks 100% of downward rays onto door while projecting a full
        # wide-angle 175-deg upward ceiling & upper-wall wash!
        b.add_box("sweethome3d_window_pane", "glasstransparent", -hx, -hx + 0.08, 0.0, 0.08, -hz, -hz + 0.08)
        b.add_box("sweethome3d_window_pane", "glasstransparent", hx - 0.08, hx, height - 0.08, height, hz - 0.08, hz)
        rim = 1.05
        y_rim_top = min(height - 0.35, 2.98)
        b.add_box("body_bot", "white", -hx, hx, 0.25, 1.15, -hz, hz)
        b.add_box("body_front", "white", -hx, hx, 1.15, y_rim_top, hz - rim, hz)
        b.add_box("body_back", "white", -hx, hx, 1.15, height - 0.15, -hz, -hz + rim + 0.15)
        b.add_box("body_left", "white", -hx, -hx + rim, 1.15, y_rim_top, -hz + rim + 0.15, hz - rim)
        b.add_box("body_right", "white", hx - rim, hx, 1.15, y_rim_top, -hz + rim + 0.15, hz - rim)
        b.add_box("uplight_emitter", "bone", -hx + 1.5, hx - 1.5, 1.15, 1.45, -hz + 1.6, hz - 1.4)
        return b.to_bytes()

    if kind == "light_voute_brass":
        # Voute Wi-VO_GI-ME (wall-directed hallway ceiling cove light: 'leuchtet Richtung Wand, nicht Richtung Boden').
        # Per MWL detail page 7/8: ceiling & LED-channel at y=540.9 are 100% matte white Gipskarton (ZERO brass on ceiling!);
        # the brass reflector sheet sits strictly on the illuminated vertical North side wall (y=532.6).
        b.add_box("sweethome3d_window_pane", "glasstransparent", -hx, -hx + 0.08, 0.0, 0.08, -hz, -hz + 0.08)
        b.add_box("sweethome3d_window_pane", "glasstransparent", hx - 0.08, hx, height - 0.08, height, hz - 0.08, hz)
        b.add_box("cove_ceiling_lip", "white", -hx, hx, 0.0, 1.45, -hz, -hz + 0.45)
        return b.to_bytes()

    if kind == "light_linear_bapi":
        # Aluminiumprofil Ba-PI (Ø 20.8 mm anodized aluminum profile + opal PMMA LED diffuser)
        b.add_box("sweethome3d_window_pane", "glasstransparent", -0.15, 0.15, 0.0, 0.15, -0.15, 0.15)
        y0 = 0.45
        b.add_box("alu_channel", "silver", -hx, hx, y0, y0 + (height - y0) * 0.55, -hz, hz)
        b.add_box("opal_diffuser", "bone", -hx, hx, y0 + (height - y0) * 0.55, height, -hz + 0.25, hz - 0.25)
        return b.to_bytes()

    if kind == "light_track_st6":
        # 48V Aufbau-Stromschiene St-ST6 + directional De_Li-SP_M26_LO cylindrical reflector spots (~53 deg beam cone each)
        rail_h = min(2.9, height * 0.25)
        rail_hz = min(1.35, hz)
        y_rail0 = height - rail_h
        b.add_box("track_rail", "charcoal", -hx, hx, y_rail0, height, -rail_hz, rail_hz)
        b.add_box("track_slot", "black", -hx + 0.5, hx - 0.5, y_rail0 - 0.1, y_rail0 + 0.4, -0.6, 0.6)
        count = max(2, n_spots)
        r_head = min(1.95, hz * 0.78)
        r_in = max(1.25, r_head - 0.40)
        head_top = max(5.2, y_rail0 - 1.4)
        y_emit = min(head_top - 0.4, 3.8)
        for k in range(count):
            xc = -hx + width * ((k + 0.5) / count)
            b.add_box("adapter", "charcoal", xc - 8.0, xc + 8.0, y_rail0 - 0.6, y_rail0 + 0.2, -0.8, 0.8)
            b.add_cylinder_y("joint", "charcoal", xc, 0.0, 0.65, 0.65, head_top, y_rail0 - 0.6, n_sides=10)
            b.add_open_tube_y("spot_head", "charcoal", "spot_baffle", "black", xc, 0.0, r_in, r_head, 0.0, head_top, y_emit, n_sides=14)
        return b.to_bytes()

    if kind == "light_spot_magnetic":
        # Aimed directional De_Li-SP_M26_LO spotlight (35 deg tilt toward +Z) with 166 mm magnetic H-beam adapter
        # Tiny clear anchor at (-hx..+hx, y=0) locks normalized bounding box strictly to [-hx..hx] x [0..height] x [-hz..hz]
        b.add_box("sweethome3d_window_pane", "glasstransparent", -hx, -hx + 0.08, 0.0, 0.08, -hz, -hz + 0.08)
        b.add_box("sweethome3d_window_pane", "glasstransparent", hx - 0.08, hx, 0.0, 0.08, hz - 0.08, hz)
        b.add_box("mag_adapter", "charcoal", -1.1, 1.1, height - 2.2, height, -hz, hz)
        b.add_cylinder_y("joint", "charcoal", 0.0, -1.0, 0.7, 0.7, height - 4.0, height - 2.2, n_sides=10)
        b.add_aimed_open_tube(
            "spot_body",
            "charcoal",
            "spot_baffle",
            "black",
            0.0,
            height - 3.6,
            -1.0,
            math.radians(35.0),
            6.8,
            1.65,
            2.00,
            n_sides=14,
        )
        return b.to_bytes()

    if kind == "light_pendant_island":
        # Designer cylindrical kitchen island pendant (matte white + brushed brass collar + warm diffuser)
        # Clear glass lens drop at y=0..2.2 cm keeps point light at z=0.005 completely unoccluded below opaque shade!
        r_shade = min(hx, hz, 7.5)
        y_shade0 = 2.2
        shade_h = y_shade0 + min(26.0, height * 0.42)
        b.add_box("sweethome3d_window_pane", "glasstransparent", -0.2, 0.2, 0.0, 0.3, -0.2, 0.2)
        b.add_cylinder_y("canopy", "white", 0.0, 0.0, min(5.0, r_shade * 0.8), min(5.0, r_shade * 0.8), height - 2.2, height, n_sides=14)
        b.add_cylinder_y("cord", "charcoal", 0.0, 0.0, 0.35, 0.35, shade_h, height - 2.2, n_sides=8)
        b.add_cylinder_y("brass_collar", "bronze", 0.0, 0.0, r_shade * 0.42, r_shade * 0.42, shade_h, shade_h + 3.5, n_sides=14)
        b.add_cylinder_y("shade_body", "white", 0.0, 0.0, r_shade, r_shade, y_shade0 + 0.4, shade_h, n_sides=18)
        b.add_cylinder_y("brass_rim", "bronze", 0.0, 0.0, r_shade, r_shade, y_shade0 + 0.2, y_shade0 + 1.2, n_sides=18)
        b.add_cylinder_y("diffuser", "bone", 0.0, 0.0, r_shade * 0.86, r_shade * 0.86, y_shade0, y_shade0 + 0.45, n_sides=18)
        return b.to_bytes()

    if kind == "light_pendant_maze":
        # Pendelleuchte Ma-ZE (Ingo Maurer Zettel'z A6: stainless-steel wire assembly & DIN A6 Japanese paper sheets)
        # Tiny clear filament drop at y=0..0.3 keeps point light at z=0.01 cleanly below the paper cloud for noise-free illumination
        b.add_box("sweethome3d_window_pane", "glasstransparent", -0.2, 0.2, 0.0, 0.3, -0.2, 0.2)
        cloud_y0 = 5.0
        cloud_h = min(80.0, height - 10.0)
        yc = cloud_y0 + 0.5 * cloud_h
        # Ceiling canopy + suspension cable
        b.add_cylinder_y("canopy", "silver", 0.0, 0.0, 5.5, 5.5, height - 2.4, height, n_sides=16)
        b.add_cylinder_y("cable", "silver", 0.0, 0.0, 0.3, 0.3, yc + 12.0, height - 2.4, n_sides=8)
        # Central frosted/translucent glass diffuser cylinder housing the 250W lamp
        b.add_cylinder_y("sweethome3d_window_pane", "glasstransparent", 0.0, 0.0, 6.8, 6.8, yc - 14.0, yc + 14.0, n_sides=16)
        b.add_cylinder_y("bulb_core", "bone", 0.0, 0.0, 3.2, 3.2, yc - 6.0, yc + 6.0, n_sides=12)
        b.add_cylinder_y("wire_hub_top", "silver", 0.0, 0.0, 7.6, 7.6, yc + 9.0, yc + 10.2, n_sides=16)
        b.add_cylinder_y("wire_hub_bot", "silver", 0.0, 0.0, 7.6, 7.6, yc - 10.2, yc - 9.0, n_sides=16)

        # 28 radiating fine stainless wires & DIN-A6 Japanese paper leaves (10.5 x 14.8 cm) in 3 concentric tiers
        golden_ang = 2.39996323
        n_sheets = 28
        max_rx = max(18.0, hx - 6.0)
        max_rz = max(18.0, hz - 6.0)
        for k in range(n_sheets):
            frac = (k + 0.5) / n_sheets
            ang = k * golden_ang
            ca, sa = math.cos(ang), math.sin(ang)
            rad_f = 0.55 + 0.43 * ((k * 7 % 11) / 10.0)
            px = ca * max_rx * rad_f
            pz = sa * max_rz * rad_f
            py = cloud_y0 + 8.0 + frac * (cloud_h - 18.0)

            # Fine stainless wire spoke from central hub toward paper clip
            wx0, wz0 = ca * 7.2, sa * 7.2
            wy0 = yc + (frac - 0.5) * 16.0
            v_w1 = b.add_vert(wx0, wy0, wz0)
            v_w2 = b.add_vert(wx0, wy0 + 0.35, wz0)
            v_w3 = b.add_vert(px, py + 5.5, pz)
            v_w4 = b.add_vert(px, py + 5.15, pz)
            b.add_face("wire", "silver", v_w1, v_w2, v_w3, v_w4)
            b.add_face("wire", "silver", v_w4, v_w3, v_w2, v_w1)

            # Tangential + slightly tilted DIN-A6 Japanese paper sheet (double-sided so visible from all angles!)
            tx, tz = -sa * 5.2, ca * 5.2
            tilt_x, tilt_z = ca * 1.4, sa * 1.4
            sh_h = 7.4
            mtl_p = "white" if (k % 3 != 0) else "bone"
            p1 = b.add_vert(px - tx + tilt_x, py - sh_h, pz - tz + tilt_z)
            p2 = b.add_vert(px + tx + tilt_x, py - sh_h, pz + tz + tilt_z)
            p3 = b.add_vert(px + tx - tilt_x, py + sh_h, pz + tz - tilt_z)
            p4 = b.add_vert(px - tx - tilt_x, py + sh_h, pz - tz - tilt_z)
            b.add_face("japan_paper", mtl_p, p1, p2, p3, p4)
            b.add_face("japan_paper_back", mtl_p, p4, p3, p2, p1)
        return b.to_bytes()

    if kind == "light_library_maos":
        # Bibliotheksleuchte Ma-OS (Ingo Maurer Oskar: anodized aluminum bookend + curved gooseneck + conical head)
        # Bookend base & vertical plate (-hz .. -hz + 14)
        b.add_box("bookend_foot", "silver", -hx, hx, 0.0, 0.5, -hz, -hz + 13.0)
        b.add_box("bookend_plate", "silver", -0.8, 0.8, 0.5, 19.5, -hz, -hz + 13.5)
        # Curved gooseneck arching forward (+Z) and up to y=height, then down to reflector head at +hz
        seg_pts = [
            (0.0, 16.0, -hz + 13.0),
            (0.0, 25.5, -hz + 17.5),
            (0.0, height - 1.0, 2.0),
            (0.0, height - 3.5, hz - 5.5),
            (0.0, height - 8.5, hz - 3.0),
        ]
        for i in range(len(seg_pts) - 1):
            _, ya, za = seg_pts[i]
            _, yb, zb = seg_pts[i + 1]
            ylo, yhi = min(ya, yb), max(ya, yb) + 0.7
            zlo, zhi = min(za, zb), max(za, zb) + 0.7
            b.add_box("gooseneck", "silver", -0.45, 0.45, ylo, yhi, zlo, zhi)
        # Conical anodized reflector shade aiming down/back toward books
        b.add_cylinder_y("reflector", "silver", 0.0, hz - 3.2, 3.0, 1.3, height - 12.5, height - 8.0, n_sides=12)
        b.add_cylinder_y("emitter", "bone", 0.0, hz - 3.2, 2.5, 2.5, height - 12.7, height - 12.3, n_sides=12)
        return b.to_bytes()

    if kind == "light_wall_mirror":
        # Linear bathroom/WC mirror luminaire (wall bracket + sleek opal diffuser bar)
        b.add_box("sweethome3d_window_pane", "glasstransparent", -0.15, 0.15, 0.0, 0.15, hz - 0.3, hz)
        y0 = 0.4
        b.add_box("wall_mount", "silver", -hx * 0.35, hx * 0.35, y0 + 0.3, height - 0.3, -hz, -hz + 2.2)
        b.add_box("endcap_l", "silver", -hx, -hx + 1.2, y0, height, -hz + 1.8, hz)
        b.add_box("endcap_r", "silver", hx - 1.2, hx, y0, height, -hz + 1.8, hz)
        b.add_box("opal_bar", "bone", -hx + 1.2, hx - 1.2, y0 + 0.1, height - 0.1, -hz + 2.0, hz - 0.15)
        return b.to_bytes()

    if kind == "light_wall_reading":
        # Bedside reading wall spotlight (DG-F-C1/C2, h=116 cm)
        b.add_box("sweethome3d_window_pane", "glasstransparent", -0.15, 0.15, 0.0, 0.15, 2.5, 2.8)
        b.add_box("wall_plate", "white", -hx, hx, 0.5, height, -hz, -hz + 1.4)
        b.add_box("arm", "charcoal", -0.8, 0.8, height * 0.48, height * 0.64, -hz + 1.4, 1.5)
        b.add_z_slanted_prism("spot_head", "charcoal", -1.8, 1.8, 1.4, height * 0.60, 1.0, 4.6, -0.5, 3.1)
        b.add_box("emitter", "bone", -1.4, 1.4, 1.15, 1.45, 1.3, 4.3)
        return b.to_bytes()

    # Fallback / light_wall_exterior (anthracite up/down architectural wall cube)
    b.add_box("sweethome3d_window_pane", "glasstransparent", -0.15, 0.15, 0.0, 0.15, -0.15, 0.15)
    b.add_box("housing", "charcoal", -hx, hx, 0.45, height - 0.2, -hz, hz)
    b.add_box("lens_top", "bone", -hx + 1.2, hx - 1.2, height - 0.2, height, -hz + 1.5, hz - 1.0)
    b.add_box("lens_bot", "bone", -hx + 1.2, hx - 1.2, 0.35, 0.45, -hz + 1.5, hz - 1.0)
    return b.to_bytes()


def build_spotlight_shield_obj(
    kind: str,
    width: float,
    depth: float,
    height: float,
    tilt_deg: float = 0.0,
) -> bytes:
    """Build nested opaque anti-glare reflector shield (HomePieceOfFurniture on level_ceilings).

    Because PhotoRenderer never strips <20 cm subparts from HomePieceOfFurniture, this nested 0.03 cm-inset
    reflector hood guarantees 100% physical ray-blocking in Sunflow for micro-downlights (System Dot 28,
    De_Li-EN_RD, We_Du-PL) and aimed magnetic spots (De_Li-SP_M26_LO) with zero OpenGL Z-fighting.
    """
    b = ObjBuilder(f"Directional Spotlight Ray Shield {kind} ({width}x{depth}x{height} cm, tilt={tilt_deg} deg)")
    hx = width / 2.0
    hz = depth / 2.0
    # Tiny clear corner anchors preserve identical [width x height x depth] normalization box
    b.add_box("sweethome3d_window_pane", "glasstransparent", -hx, -hx + 0.06, 0.0, 0.06, -hz, -hz + 0.06)
    b.add_box("sweethome3d_window_pane", "glasstransparent", hx - 0.06, hx, height - 0.06, height, hz - 0.06, hz)

    if kind == "light_shelf_uplight":
        # Open-top annular uplight reflector trough: blocks 100% of downward/lateral shelf glare while projecting
        # a warm upward cone onto the outward-flaring pleats of the decorative sculptural vase & rear wall!
        r_out = min(hx, hz) - 0.04
        b.add_cylinder_y("uplight_shield_bot", "bronze", 0.0, 0.0, r_out, r_out, 0.04, 0.40, n_sides=20)
        # Outer rim baffle (r_in -> r_out, Y = 0.40 .. height - 0.08)
        n_s = 20
        bo, to, bi, ti = [], [], [], []
        r_in = max(2.0, r_out - 0.45)
        y0_r, y1_r = 0.40, max(0.95, height - 0.08)
        for k in range(n_s):
            a = 2.0 * math.pi * k / n_s
            ca, sa = math.cos(a), math.sin(a)
            bo.append(b.add_vert(r_out * ca, y0_r, -r_out * sa))
            to.append(b.add_vert(r_out * ca, y1_r, -r_out * sa))
            bi.append(b.add_vert(r_in * ca, y0_r, -r_in * sa))
            ti.append(b.add_vert(r_in * ca, y1_r, -r_in * sa))
        for k in range(n_s):
            kn = (k + 1) % n_s
            b.add_face("uplight_rim_out", "bronze", bo[k], bo[kn], to[kn], to[k])
            b.add_face("uplight_rim_in", "bone", bi[k], ti[k], ti[kn], bi[kn])
            b.add_face("uplight_rim_top", "bronze", to[k], to[kn], ti[kn], ti[k])
        return b.to_bytes()

    if kind == "light_wall_viqu":
        # Wide-angle open-top uplight reflector trough: sphere spans Y=[2.00..2.90], front/side rims stop at Y=2.95 cm
        # so 0% of rays go downward onto the door while the full upper hemisphere illuminates the ceiling & upper walls!
        rim = 1.09
        y_rim_top = min(height - 0.38, 2.95)
        b.add_box("shield_bot", "white", -hx + 0.04, hx - 0.04, 0.29, 1.11, -hz + 0.04, hz - 0.04)
        b.add_box("shield_front", "white", -hx + 0.04, hx - 0.04, 1.11, y_rim_top, hz - rim, hz - 0.04)
        b.add_box("shield_back", "white", -hx + 0.04, hx - 0.04, 1.11, y_rim_top, -hz + 0.04, -hz + rim + 0.15)
        b.add_box("shield_left", "white", -hx + 0.04, -hx + rim, 1.11, y_rim_top, -hz + rim + 0.15, hz - rim)
        b.add_box("shield_right", "white", hx - rim, hx - 0.04, 1.11, y_rim_top, -hz + rim + 0.15, hz - rim)
        return b.to_bytes()

    if kind == "light_voute_brass":
        # Wall-grazing cove optical shield (HomePieceOfFurniture): opaque bottom shelf [-hz+0.04 .. +0.60] sits directly
        # below the R=0.16 cm sphere at Z=+0.42, Y=1.55 cm, blocking 100% of floor-ward rays while opening a wide sideways
        # hemisphere (+Z_local) onto the Flur North wall!
        z_lip = 0.60
        b.add_box("cove_shield_bot", "white", -hx + 0.04, hx - 0.04, 0.04, 0.52, -hz + 0.04, z_lip)
        b.add_box("cove_shield_rear", "bone", -hx + 0.04, hx - 0.04, 0.52, height - 0.48, -hz + 0.04, -hz + 0.52)
        b.add_box("cove_shield_top", "white", -hx + 0.04, hx - 0.04, height - 0.48, height - 0.04, -hz + 0.04, hz - 0.10)
        b.add_box("cove_shield_end_l", "white", -hx + 0.04, -hx + 0.45, 0.52, height - 0.48, -hz + 0.52, z_lip)
        b.add_box("cove_shield_end_r", "white", hx - 0.45, hx - 0.04, 0.52, height - 0.48, -hz + 0.52, z_lip)
        return b.to_bytes()

    if kind == "light_spot_magnetic":
        b.add_aimed_open_tube(
            "shield_out",
            "black",
            "shield_in",
            "black",
            0.0,
            height - 3.63,
            -0.98,
            math.radians(35.0),
            6.72,
            1.68,
            1.96,
            n_sides=14,
        )
        return b.to_bytes()

    if tilt_deg > 0.5 and kind in ("light_dot28", "light_downlight_sq", "light_downlight_rd"):
        if kind == "light_dot28":
            r_t_out = min(1.82, min(hx, hz) - 0.09)
            r_t_in = max(1.31, min(1.39, r_t_out - 0.36))
            y_t = min(height - 0.58, 3.97)
            t_len = 3.14
        else:
            r_t_out = 2.61
            r_t_in = 2.18
            y_t = min(height - 0.78, 3.97)
            t_len = 3.09
        b.add_aimed_open_tube(
            "shield_out",
            "black",
            "shield_in",
            "black",
            0.0,
            y_t,
            -0.43,
            math.radians(tilt_deg),
            t_len,
            r_t_in,
            r_t_out,
            n_sides=16,
        )
        return b.to_bytes()

    if kind == "light_dot28":
        r_out = min(hx, hz) - 0.04
        r_in = max(1.35, min(1.45, min(hx, hz) * 0.67 + 0.03))
    elif kind == "light_downlight_rd":
        r_out = min(hx, hz) - 0.04
        r_in = min(min(hx, hz) - 0.51, 2.68)
    else:
        rim = min(1.2, width * 0.15)
        r_out = min(hx - rim + 0.11, hz - rim + 0.11)
        r_in = min(r_out - 0.30, 2.48)

    b.add_open_tube_y("shield_out", "black", "shield_in", "black", 0.0, 0.0, r_in, r_out, 0.03, height - 0.04, height - 0.28, n_sides=16)
    return b.to_bytes()


def build_sloped_beam_bapi_obj(
    x_world: float,
    y_start: float,
    y_end: float,
    width: float,
    roof_cfg: dict[str, Any],
) -> tuple[bytes, float, float, float, float, float, float] | None:
    """Build sloped North-South beam indirect LED profile (DG-F-D1 in Schlafen) following the 40.36° roof slope."""
    ridge_y = float(roof_cfg.get("ridge_y", 785.0))
    apex = float(roof_cfg.get("apex_theoretical_cm", 470.5))
    main_tan = float(roof_cfg.get("main_slope_tan", 0.85))
    cap_h = float(roof_cfg.get("ridge_clear_height_cm", 466.0))

    ya, yb = min(y_start, y_end), max(y_start, y_end)
    # Place 8 cm below ceiling underside (on top/side of exposed timber rafter beam)
    za = min(cap_h, apex - main_tan * abs(ya - ridge_y)) - 8.0
    zb = min(cap_h, apex - main_tan * abs(yb - ridge_y)) - 8.0
    hx = width / 2.0
    xa, xb = x_world - hx, x_world + hx

    b = ObjBuilder(f"Sloped Beam LED Profile Ba-PI ({ya}..{yb} cm)")
    # Aluminum channel (bottom 1.6 cm) + glowing opal diffuser (top 1.4 cm)
    for grp, mtl, dz0, dz1 in (("alu_channel", "silver", 0.0, 1.6), ("opal_diffuser", "bone", 1.6, 3.0)):
        v1 = b.add_vert(xa, za + dz0, ya)
        v2 = b.add_vert(xb, za + dz0, ya)
        v3 = b.add_vert(xb, zb + dz0, yb)
        v4 = b.add_vert(xa, zb + dz0, yb)
        v5 = b.add_vert(xa, za + dz1, ya)
        v6 = b.add_vert(xb, za + dz1, ya)
        v7 = b.add_vert(xb, zb + dz1, yb)
        v8 = b.add_vert(xa, zb + dz1, yb)
        b.add_face(grp, mtl, v4, v3, v7, v8)
        b.add_face(grp, mtl, v2, v1, v5, v6)
        b.add_face(grp, mtl, v3, v2, v6, v7)
        b.add_face(grp, mtl, v1, v4, v8, v5)
        b.add_face(grp, mtl, v8, v7, v6, v5)
        b.add_face(grp, mtl, v1, v2, v3, v4)

    # Clear drop below midpoint keeps PointLight at z=0.01 completely unoccluded below the sloped beam
    ym = 0.5 * (ya + yb)
    zm_low = min(za, zb) - 4.0
    b.add_box("sweethome3d_window_pane", "glasstransparent", x_world - 0.15, x_world + 0.15, zm_low, zm_low + 0.2, ym - 0.15, ym + 0.15)

    return _finalize_world_mesh(b)



def build_dff_reveal_led_obj(
    rw: dict[str, Any],
    roof_cfg: dict[str, Any],
) -> tuple[bytes, float, float, float, float, float, float, list[tuple[float, float, float]]] | None:
    """Build recessed linear LED strips (Pr-ML_DryWall + Tr-LL_FL8_PRE) along BOTH long sloped side reveals of a DFF."""
    ridge_y = float(roof_cfg.get("ridge_y", 785.0))
    apex = float(roof_cfg.get("apex_theoretical_cm", 470.5))
    main_tan = float(roof_cfg.get("main_slope_tan", 0.85))
    cap_h = float(roof_cfg.get("ridge_clear_height_cm", 466.0))

    rx, ry = float(rw["x"]), float(rw["y"])
    rw_w = float(rw["width"])
    sloped_l = float(rw.get("sloped_length", 119.0))
    p_rad = math.radians(float(rw.get("pitch_deg", 40.36)))

    hx = max(10.0, rw_w / 2.0 - 5.5)
    hy = max(10.0, (sloped_l / 2.0 - 5.5) * math.cos(p_rad))
    dx0, dx1 = rx - hx, rx + hx
    ya, yb = ry - hy + 3.0, ry + hy - 3.0
    if yb <= ya + 4.0:
        return None

    za = min(cap_h, apex - main_tan * abs(ya - ridge_y))
    zb = min(cap_h, apex - main_tan * abs(yb - ridge_y))

    b = ObjBuilder(f"DFF Long-Edge Reveal LED Strips ({rw.get('id', 'dff')})")

    def add_sloped_bar(grp: str, mtl: str, xa: float, xb: float, dz0: float, dz1: float) -> None:
        v1 = b.add_vert(xa, za + dz0, ya)
        v2 = b.add_vert(xb, za + dz0, ya)
        v3 = b.add_vert(xb, zb + dz0, yb)
        v4 = b.add_vert(xa, zb + dz0, yb)
        v5 = b.add_vert(xa, za + dz1, ya)
        v6 = b.add_vert(xb, za + dz1, ya)
        v7 = b.add_vert(xb, zb + dz1, yb)
        v8 = b.add_vert(xa, zb + dz1, yb)
        b.add_face(grp, mtl, v4, v3, v7, v8)
        b.add_face(grp, mtl, v2, v1, v5, v6)
        b.add_face(grp, mtl, v3, v2, v6, v7)
        b.add_face(grp, mtl, v1, v4, v8, v5)
        b.add_face(grp, mtl, v8, v7, v6, v5)
        b.add_face(grp, mtl, v1, v2, v3, v4)

    # Recessed inside visible interior DFF frame reveal below glass pane (-4.25 .. -2.55 cm below z_slope)
    # Upper aluminum lip (-2.55 .. -2.25 cm) shields direct upward glare against the glass while washing the white Laibung
    add_sloped_bar("alu_profile_l", "silver", dx0 + 0.04, dx0 + 0.42, -4.25, -2.25)
    add_sloped_bar("alu_lip_l", "silver", dx0 + 0.42, dx0 + 1.35, -2.55, -2.25)
    add_sloped_bar("led_diffuser_l", "bone", dx0 + 0.42, dx0 + 1.05, -4.15, -2.55)

    add_sloped_bar("alu_profile_r", "silver", dx1 - 0.42, dx1 - 0.04, -4.25, -2.25)
    add_sloped_bar("alu_lip_r", "silver", dx1 - 1.35, dx1 - 0.42, -2.55, -2.25)
    add_sloped_bar("led_diffuser_r", "bone", dx1 - 1.05, dx1 - 0.42, -4.15, -2.55)

    fin = _finalize_world_mesh(b)
    if fin is None:
        return None
    raw_obj, cx, cy, min_z, w_box, d_box, h_box = fin
    min_x = cx - w_box / 2.0
    min_y = cy - d_box / 2.0

    # 4 evenly spaced LED points along EACH 119 cm long reveal edge (8 total per DFF) for continuous linear glow
    norm_sources: list[tuple[float, float, float]] = []
    n_pts_edge = 4
    for wx in (dx0 + 1.45, dx1 - 1.45):
        ls_x = max(0.02, min(0.98, (wx - min_x) / max(1.0, w_box)))
        for k in range(n_pts_edge):
            t = (k + 0.5) / n_pts_edge
            wy = ya + t * (yb - ya)
            wz = (za + t * (zb - za)) - 3.40
            ls_y = max(0.02, min(0.98, (wy - min_y) / max(1.0, d_box)))
            ls_z = max(0.05, min(0.95, (wz - min_z) / max(1.0, h_box)))
            norm_sources.append((ls_x, ls_y, ls_z))

    return (raw_obj, cx, cy, min_z, w_box, d_box, h_box, norm_sources)


def build_atelier_window_obj(
    width: float = 300.2,
    depth: float = 30.0,
    height: float = 200.0,
    cols: int = 6,
    rows: int = 4,
) -> bytes:
    """Build a 3D industrial Jansen steel Atelierfenster with `cols x rows` (6x4 = 24) square glass panes.

    Across 300.2 x 200.0 cm, 6 horizontal columns (~50 cm) x 4 vertical rows (~50 cm) produce 24 square
    loft glazing elements (~46.8 x 46.3 cm clear glass) in slim anthracite steel profiles.
    """
    b = ObjBuilder(f"Jansen Steel Atelierfenster {cols}x{rows} ({width}x{depth}x{height} cm)")
    hx = width / 2.0
    hz = depth / 2.0

    outer_w = 3.8  # outer steel perimeter frame face width
    mullion_w = 2.4  # vertical steel muntin post width (5 posts -> 6 columns)
    transom_h = 2.4  # horizontal steel muntin bar height (3 bars -> 4 rows)
    frame_z = min(3.4, hz)

    # 1. Exterior sill plate [-hz..frame_z] (leaves interior reveal [+frame_z..+hz] clear for 2 cm Nero Assoluto sill)
    sill_h = 2.0
    b.add_box("sill_plate", "charcoal", -hx, hx, 0.0, sill_h, -hz, frame_z)
    # Top lintel reveal anchor across [-hz..+hz] so bbox depth == wall thickness
    b.add_box("top_anchor", "charcoal", -hx, hx, height - 0.8, height, -hz, hz)

    # 2. Outer Jansen steel perimeter frame (left, right, bottom rail above 2 cm stone sill, top rail)
    bot_rail_y1 = sill_h + 2.8
    b.add_box("frame_left", "charcoal", -hx, -hx + outer_w, sill_h, height - 0.8, -frame_z, frame_z)
    b.add_box("frame_right", "charcoal", hx - outer_w, hx, sill_h, height - 0.8, -frame_z, frame_z)
    b.add_box("frame_bot", "charcoal", -hx + outer_w, hx - outer_w, sill_h, bot_rail_y1, -frame_z, frame_z)
    b.add_box("frame_top", "charcoal", -hx + outer_w, hx - outer_w, height - outer_w, height - 0.8, -frame_z, frame_z)

    ix0, ix1 = -hx + outer_w, hx - outer_w
    iy0, iy1 = bot_rail_y1, height - outer_w
    clear_w = ix1 - ix0
    clear_h = iy1 - iy0

    col_pitch = (clear_w - (cols - 1) * mullion_w) / max(1, cols)
    row_pitch = (clear_h - (rows - 1) * transom_h) / max(1, rows)

    # 3. Vertical Jansen steel mullions (cols - 1 = 3 posts -> 4 columns)
    for c in range(1, cols):
        mx0 = ix0 + c * col_pitch + (c - 1) * mullion_w
        b.add_box("mullion_v", "charcoal", mx0, mx0 + mullion_w, iy0, iy1, -frame_z * 0.88, frame_z * 0.88)

    # 4. Horizontal Jansen steel transoms (rows - 1 = 5 bars -> 6 rows) & 4x6 = 24 clear glass panes
    for c in range(cols):
        cx0 = ix0 + c * (col_pitch + mullion_w)
        cx1 = cx0 + col_pitch
        for r in range(rows):
            ry0 = iy0 + r * (row_pitch + transom_h)
            ry1 = ry0 + row_pitch
            if r > 0:
                ty0 = ry0 - transom_h
                b.add_box("transom_h", "charcoal", cx0, cx1, ty0, ry0, -frame_z * 0.72, frame_z * 0.72)
            # Clear rectangular glass pane
            b.add_box("sweethome3d_window_pane", "glasstransparent", cx0, cx1, ry0, ry1, -0.55, 0.55)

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
    recessed_spots: list[dict[str, Any]] | None = None,
) -> tuple[bytes, float, float, float, float, float, float] | None:
    """Build exact 3D white-painted interior ceiling + Gaubendecken + inner Gaubenwangen + DFF & flush spot cutouts."""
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
    knee_h = float(roof_cfg.get("kneewall_height_cm", 98.0))
    qg_y = float(roof_cfg.get("quergiebel_transition_y", 991.5))
    qg_side = str(roof_cfg.get("quergiebel_side", "south")).lower()
    qg_h = float(roof_cfg.get("quergiebel_ceiling_cm", 295.0))
    qg_gx0 = float(roof_cfg.get("quergiebel_gaube_x_min", 1115.0))
    qg_gx1 = float(roof_cfg.get("quergiebel_gaube_x_max", 1666.0))
    qg_knee_h = float(roof_cfg.get("quergiebel_side_kneewall_cm", 80.0))
    y_qg_knee = (
        round(ridge_y - (apex - qg_knee_h) / main_tan, 3)
        if qg_side == "north"
        else round(ridge_y + (apex - qg_knee_h) / main_tan, 3)
    )
    flat_h = float(room.get("ceiling_height", roof_cfg.get("flur_suspended_ceiling_cm", 257.0)))
    cap_h = float(room.get("ceiling_cap_cm", ridge_cap_h))

    room_dormers = [d for d in dormers if str(d.get("room", "")) == rname]
    room_dffs = [rw for rw in roof_windows if str(rw.get("room", "")) == rname]

    x_set: set[float] = {round(px, 3) for px, _ in poly}
    y_set: set[float] = {round(py, 3) for _, py in poly}

    min_px = min(px for px, _ in poly)
    max_px = max(px for px, _ in poly)
    min_py = min(py for _, py in poly)
    max_py = max(py for _, py in poly)

    # Global, kneewall & cap horizontal breaklines
    y_knee_n = ridge_y - (apex - knee_h) / main_tan
    y_knee_s = ridge_y + (apex - knee_h) / main_tan
    for yk_line in (y_knee_n, y_knee_s):
        if min_py < yk_line < max_py:
            y_set.add(round(yk_line, 3))
    for cap_val in {ridge_cap_h, cap_h}:
        if apex > cap_val:
            dy_cap = (apex - cap_val) / main_tan
            for yc in (ridge_y - dy_cap, ridge_y + dy_cap):
                if min_py < yc < max_py:
                    y_set.add(round(yc, 3))
    if min_py < ridge_y < max_py:
        y_set.add(round(ridge_y, 3))
    if ceil_mode == "sloped_with_quergiebel":
        if min_py < qg_y < max_py:
            y_set.add(round(qg_y, 3))
        if min_py < y_qg_knee < max_py:
            y_set.add(y_qg_knee)
        for qx in (qg_gx0, qg_gx1):
            if min_px < qx < max_px:
                x_set.add(round(qx, 3))

    # Dormer breaklines (include dormer window reveal even when lower radiator niche is closed in room.points)
    dormer_specs: list[tuple[float, float, float, float, float, float, str]] = []
    dormer_pockets: list[tuple[float, float, float, float]] = []
    for d in room_dormers:
        gx0 = float(d["x_inner_left"])
        gx1 = float(d["x_inner_right"])
        yf = float(d["y_front_inner"])
        yk = float(d["y_kneewall_inner"])
        yk_l = float(d.get("y_kneewall_left", yk))
        yk_r = float(d.get("y_kneewall_right", yk))
        fh = float(d.get("front_ceiling_height", 238.0))
        dtan = math.tan(math.radians(float(d.get("pitch_deg", 10.0))))
        side = str(d.get("side", "north")).lower()
        yi = compute_dormer_roof_intersection_y(d, roof_cfg, outer=False)
        dormer_specs.append((gx0, gx1, yf, yi, fh, dtan, side))
        if side == "north":
            dormer_pockets.append((gx0, gx1, yf, max(yk, yk_l, yk_r) + 0.5))
        else:
            dormer_pockets.append((gx0, gx1, min(yk, yk_l, yk_r) - 0.5, yf))
        x_set.update((round(gx0, 3), round(gx1, 3)))
        y_set.update((round(yf, 3), round(yk, 3), round(yk_l, 3), round(yk_r, 3)))
        if min(min_py, yf) - 0.1 <= yi <= max(max_py, yf) + 0.1:
            y_set.add(round(yi, 3))
        if cap_h > fh and dtan > 1e-6:
            y_dcap = yf + (cap_h - fh) / dtan if side == "north" else yf - (cap_h - fh) / dtan
            if min(min_py, yf) < y_dcap < max(max_py, yf):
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

    # Flush ceiling-recessed spotlight aperture cells ('alle Spots in den Decken und Gauben bündig mit der Decke')
    # tuple: (sx, sy, sx0, sx1, sy0, sy1, r_ap, is_round)
    spot_cells: list[tuple[float, float, float, float, float, float, float, bool]] = []
    for lt in recessed_spots or []:
        if str(lt.get("room", "")) != rname:
            continue
        if str(lt.get("mount", "")).lower() != "ceiling_recessed":
            continue
        sx, sy = float(lt["x"]), float(lt["y"])
        lkind = str(lt.get("kind", "light_downlight_rd"))
        if lkind == "light_dot28":
            box_r, r_ap, is_rnd = 2.35, 1.92, True
        elif lkind == "light_downlight_sq":
            box_r, r_ap, is_rnd = 3.05, 3.05, False
        else:
            box_r, r_ap, is_rnd = 4.20, 2.72, True
        sx0, sx1 = round(sx - box_r, 3), round(sx + box_r, 3)
        sy0, sy1 = round(sy - box_r, 3), round(sy + box_r, 3)
        spot_cells.append((sx, sy, sx0, sx1, sy0, sy1, r_ap, is_rnd))
        x_set.update((sx0, sx1))
        y_set.update((sy0, sy1))

    # Optional rectangular horizontal ceiling / recessed cove zones (e.g. flat ceiling over Couch & Flur cove slot)
    flat_zones: list[tuple[float, float, float, float, float]] = []
    for fz in room.get("flat_zones", []) or []:
        fx0, fx1 = round(float(fz["x_min"]), 3), round(float(fz["x_max"]), 3)
        fy0, fy1 = round(float(fz["y_min"]), 3), round(float(fz["y_max"]), 3)
        fh_z = float(fz.get("height_cm", qg_h))
        flat_zones.append((fx0, fx1, fy0, fy1, fh_z))
        x_set.update((fx0, fx1))
        y_set.update((fy0, fy1))

    xs = sorted(x_set)
    ys = sorted(y_set)

    def eval_z(x_eval: float, y_eval: float, xm_cell: float, ym_cell: float) -> float:
        for fx0, fx1, fy0, fy1, fh_z in flat_zones:
            if fx0 < xm_cell < fx1 and fy0 < ym_cell < fy1:
                return fh_z
        if ceil_mode == "flat":
            return flat_h
        if ceil_mode == "sloped_custom":
            c_tan = math.tan(math.radians(float(room.get("ceiling_pitch_deg", 22.0))))
            y_ref = float(room.get("ceiling_high_y", min_py))
            h_ref = float(room.get("ceiling_high_cm", flat_h))
            s_dir = str(room.get("ceiling_slope_dir", "south")).lower()
            dy_c = max(0.0, (y_eval - y_ref) if s_dir == "south" else (y_ref - y_eval))
            return max(knee_h, min(cap_h, h_ref - c_tan * dy_c))
        if ceil_mode == "sloped_with_quergiebel":
            in_qg = (ym_cell <= qg_y) if qg_side == "north" else (ym_cell >= qg_y)
            if in_qg:
                if qg_gx0 < xm_cell < qg_gx1:
                    return qg_h
                return max(qg_knee_h, min(cap_h, apex - main_tan * abs(y_eval - ridge_y)))
            in_kitchen_slope = (
                (xm_cell < qg_gx0 and ym_cell <= ridge_y)
                if qg_side == "north"
                else (xm_cell > qg_gx1 and ym_cell >= ridge_y)
            )
            if in_kitchen_slope:
                return max(qg_knee_h, min(cap_h, apex - main_tan * abs(y_eval - ridge_y)))
        z_main = max(knee_h, min(cap_h, apex - main_tan * abs(y_eval - ridge_y)))
        for gx0, gx1, yf, yi, fh, dtan, side in dormer_specs:
            if gx0 < xm_cell < gx1:
                in_y = (yf - 0.1 <= ym_cell <= yi + 0.1) if side == "north" else (yi - 0.1 <= ym_cell <= yf + 0.1)
                if in_y:
                    z_g = fh + dtan * abs(y_eval - yf)
                    return min(cap_h, max(z_main, z_g))
        return z_main

    def is_in_dff(xm: float, ym: float) -> bool:
        return any(dx0 < xm < dx1 and dy0 < ym < dy1 for dx0, dx1, dy0, dy1 in dff_holes)

    def is_in_spot_cell(xm: float, ym: float) -> bool:
        return any(sx0 < xm < sx1 and sy0 < ym < sy1 for _, _, sx0, sx1, sy0, sy1, _, _ in spot_cells)

    def is_in_dormer_pocket(xm: float, ym: float) -> bool:
        return any(px0 < xm < px1 and py0 < ym < py1 for px0, px1, py0, py1 in dormer_pockets)

    b = ObjBuilder(f"Interior 3D ceiling & dormer reveals for {rname}")

    # 1. Ceiling & dormer soffit faces (normals pointing DOWN/INWARD into room)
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
            if not (_point_in_polygon(xm, ym, poly) or is_in_dormer_pocket(xm, ym)) or is_in_dff(xm, ym) or is_in_spot_cell(xm, ym):
                continue
            # Behind the 80 cm drywall Kniestock in the two lateral side strips, the cavity is boxed in vertically
            if ceil_mode == "sloped_with_quergiebel" and (xm < qg_gx0 or xm > qg_gx1):
                behind_knee = (ym < y_qg_knee) if qg_side == "north" else (ym > y_qg_knee)
                if behind_knee:
                    continue
            z11 = eval_z(xa, ya, xm, ym)
            z21 = eval_z(xb, ya, xm, ym)
            z22 = eval_z(xb, yb, xm, ym)
            z12 = eval_z(xa, yb, xm, ym)
            v1 = b.add_vert(xa, z11, ya)
            v2 = b.add_vert(xb, z21, ya)
            v3 = b.add_vert(xb, z22, yb)
            v4 = b.add_vert(xa, z12, yb)
            b.add_face("ceiling", "white", v1, v2, v3, v4)

    # 1a. Coplanar flush spotlight apertures & dark recessed anti-glare inner reveal collars (0.00 mm protrusion!)
    for sx, sy, sx0, sx1, sy0, sy1, r_ap, is_rnd in spot_cells:
        if not (_point_in_polygon(sx, sy, poly) or is_in_dormer_pocket(sx, sy)):
            continue
        box_hx = 0.5 * (sx1 - sx0)
        box_hy = 0.5 * (sy1 - sy0)
        if is_rnd:
            n_seg = 16
            outer_r: list[int] = []
            inner_r: list[int] = []
            upper_r: list[int] = []
            for k in range(n_seg):
                ang = 2.0 * math.pi * k / n_seg
                ca, sa = math.cos(ang), math.sin(ang)
                m_inf = max(abs(ca), abs(sa), 1e-6)
                ox = sx + box_hx * (ca / m_inf)
                oy = sy + box_hy * (sa / m_inf)
                ix_p = sx + r_ap * ca
                iy_p = sy + r_ap * sa
                zo = eval_z(ox, oy, sx, sy)
                zi = eval_z(ix_p, iy_p, sx, sy)
                outer_r.append(b.add_vert(ox, zo, oy))
                inner_r.append(b.add_vert(ix_p, zi, iy_p))
                upper_r.append(b.add_vert(ix_p, zi + 1.1, iy_p))
            for k in range(n_seg):
                kn = (k + 1) % n_seg
                b.add_face("ceiling", "white", outer_r[k], outer_r[kn], inner_r[kn], inner_r[k])
                b.add_face("spot_reveal", "charcoal", inner_r[k], inner_r[kn], upper_r[kn], upper_r[k])
        else:
            # Square flush recessed opening (We_Du-PL) — 4 inward-facing recessed dark reveal walls above ceiling plane
            corners_xy = [(sx0, sy0), (sx1, sy0), (sx1, sy1), (sx0, sy1)]
            low_sq = [b.add_vert(px, eval_z(px, py, sx, sy), py) for px, py in corners_xy]
            hi_sq = [b.add_vert(px, eval_z(px, py, sx, sy) + 1.1, py) for px, py in corners_xy]
            for k in range(4):
                kn = (k + 1) % 4
                b.add_face("spot_reveal", "charcoal", low_sq[k], low_sq[kn], hi_sq[kn], hi_sq[k])

    # 1b. Closed 80 cm drywall Kniestock front & full-height Gaubenwange side cheeks for the two lateral slopes
    if ceil_mode == "sloped_with_quergiebel":
        if qg_side == "north":
            b.add_face(
                "kniestock_w",
                "white",
                b.add_vert(min_px, 0.0, y_qg_knee),
                b.add_vert(qg_gx0, 0.0, y_qg_knee),
                b.add_vert(qg_gx0, qg_knee_h, y_qg_knee),
                b.add_vert(min_px, qg_knee_h, y_qg_knee),
            )
            b.add_face(
                "kniestock_wange_w",
                "white",
                b.add_vert(qg_gx0, 0.0, y_qg_knee),
                b.add_vert(qg_gx0, 0.0, min_py),
                b.add_vert(qg_gx0, qg_knee_h, min_py),
                b.add_vert(qg_gx0, qg_knee_h, y_qg_knee),
            )
            b.add_face(
                "kniestock_e",
                "white",
                b.add_vert(qg_gx1, 0.0, y_qg_knee),
                b.add_vert(max_px, 0.0, y_qg_knee),
                b.add_vert(max_px, qg_knee_h, y_qg_knee),
                b.add_vert(qg_gx1, qg_knee_h, y_qg_knee),
            )
            b.add_face(
                "kniestock_wange_e",
                "white",
                b.add_vert(qg_gx1, 0.0, min_py),
                b.add_vert(qg_gx1, 0.0, y_qg_knee),
                b.add_vert(qg_gx1, qg_knee_h, y_qg_knee),
                b.add_vert(qg_gx1, qg_knee_h, min_py),
            )
        else:
            b.add_face(
                "kniestock_w",
                "white",
                b.add_vert(min_px, 0.0, y_qg_knee),
                b.add_vert(min_px, qg_knee_h, y_qg_knee),
                b.add_vert(qg_gx0, qg_knee_h, y_qg_knee),
                b.add_vert(qg_gx0, 0.0, y_qg_knee),
            )
            b.add_face(
                "kniestock_wange_w",
                "white",
                b.add_vert(qg_gx0, qg_knee_h, y_qg_knee),
                b.add_vert(qg_gx0, qg_knee_h, max_py),
                b.add_vert(qg_gx0, 0.0, max_py),
                b.add_vert(qg_gx0, 0.0, y_qg_knee),
            )
            b.add_face(
                "kniestock_e",
                "white",
                b.add_vert(qg_gx1, 0.0, y_qg_knee),
                b.add_vert(qg_gx1, qg_knee_h, y_qg_knee),
                b.add_vert(max_px, qg_knee_h, y_qg_knee),
                b.add_vert(max_px, 0.0, y_qg_knee),
            )
            b.add_face(
                "kniestock_wange_e",
                "white",
                b.add_vert(qg_gx1, 0.0, max_py),
                b.add_vert(qg_gx1, qg_knee_h, max_py),
                b.add_vert(qg_gx1, qg_knee_h, y_qg_knee),
                b.add_vert(qg_gx1, 0.0, y_qg_knee),
            )

    # 1c. Watertight side-wall upper gable closure when a room has a shallower custom roof pitch (e.g. WC 22° vs 40.36° main roof)
    if ceil_mode == "sloped_custom":
        for iy in range(len(ys) - 1):
            ya, yb = ys[iy], ys[iy + 1]
            if yb - ya < 0.05:
                continue
            ym = 0.5 * (ya + yb)
            z_ca = eval_z(min_px, ya, min_px + 0.5, ym)
            z_cb = eval_z(min_px, yb, min_px + 0.5, ym)
            z_ma = max(knee_h, min(cap_h, apex - main_tan * abs(ya - ridge_y)))
            z_mb = max(knee_h, min(cap_h, apex - main_tan * abs(yb - ridge_y)))
            if max(z_ca - z_ma, z_cb - z_mb) > 0.1:
                zb_a = min(z_ca - 0.2, z_ma - 1.0)
                zb_b = min(z_cb - 0.2, z_mb - 1.0)
                _add_world_y_prism(b, "custom_slope_cheek_w", "white", min_px - 15.0, min_px, ya, yb, zb_a, zb_b, z_ca, z_cb)

    # 2. Inner hanging triangular Gaubenwangen (vertical step faces along x = gx0, x = gx1, or flat_zone X edge)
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
            zla = eval_z(xi, ya, xi - 0.15, ym)
            zlb = eval_z(xi, yb, xi - 0.15, ym)
            zra = eval_z(xi, ya, xi + 0.15, ym)
            zrb = eval_z(xi, yb, xi + 0.15, ym)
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

    # 2b. Vertical bulkhead closure faces along Y breaklines (e.g. if a flat_zone steps vertically across Y)
    for yj in ys[1:-1]:
        for ix in range(len(xs) - 1):
            xa, xb = xs[ix], xs[ix + 1]
            if xb - xa < 0.05:
                continue
            xm = 0.5 * (xa + xb)
            in_n = _point_in_polygon(xm, yj - 0.15, poly)
            in_s = _point_in_polygon(xm, yj + 0.15, poly)
            if not (in_n and in_s):
                continue
            zn_a = eval_z(xa, yj, xm, yj - 0.15)
            zn_b = eval_z(xb, yj, xm, yj - 0.15)
            zs_a = eval_z(xa, yj, xm, yj + 0.15)
            zs_b = eval_z(xb, yj, xm, yj + 0.15)
            if max(abs(zs_a - zn_a), abs(zs_b - zn_b)) < 0.2:
                continue
            if (zs_a + zs_b) > (zn_a + zn_b):
                v1 = b.add_vert(xa, zs_a, yj)
                v2 = b.add_vert(xa, zn_a, yj)
                v3 = b.add_vert(xb, zn_b, yj)
                v4 = b.add_vert(xb, zs_b, yj)
                b.add_face("ceiling_step_y", "white", v1, v2, v3, v4)
            else:
                v1 = b.add_vert(xb, zn_b, yj)
                v2 = b.add_vert(xb, zs_b, yj)
                v3 = b.add_vert(xa, zs_a, yj)
                v4 = b.add_vert(xa, zn_a, yj)
                b.add_face("ceiling_step_y", "white", v1, v2, v3, v4)

    # 3. White skylight shaft reveals (DFF-Laibungen) around each DFF cutout
    collar_h = 5.5
    for dx0, dx1, dy0, dy1 in dff_holes:
        xm, ym = 0.5 * (dx0 + dx1), 0.5 * (dy0 + dy1)
        if not _point_in_polygon(xm, ym, poly):
            continue
        z0 = eval_z(xm, dy0, xm, ym)
        z1 = eval_z(xm, dy1, xm, ym)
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
    qg_y = float(roof_cfg.get("quergiebel_transition_y", 991.5))
    qg_side = str(roof_cfg.get("quergiebel_side", "south")).lower()
    qg_h_in = float(roof_cfg.get("quergiebel_ceiling_cm", 295.0))
    qg_gx0 = float(roof_cfg.get("quergiebel_gaube_x_min", 1115.0))
    qg_gx1 = float(roof_cfg.get("quergiebel_gaube_x_max", 1666.0))
    qg_knee_h = float(roof_cfg.get("quergiebel_side_kneewall_cm", 80.0))
    knee_h = float(roof_cfg.get("kneewall_height_cm", 98.0))
    cheek_w = float(roof_cfg.get("dormer_cheek_outer_thickness_cm", 25.0))
    qg_out_x0 = round(qg_gx0 - 15.0, 2)
    qg_out_x1 = round(qg_gx1 + 15.0, 2)

    # Building outer X/Y envelope (supports both original South-Quergiebel and 180-deg rotated North-Quergiebel)
    x_min, x_max = 0.0, 1786.0
    if qg_side == "north":
        y_min, y_max = 0.0, 974.0
        y_qg_eaves = 53.0
        x_wohnen_split = 801.0
        cutouts: list[tuple[float, float, float, float]] = [
            # Stairwell core & 22° WC roof extension (South-center after 180° rotation)
            (618.0, 1071.0, 663.0, 1298.0),
            # Roof terrace loggia open sky cutout (West roof x <= 104.0 remains as overhang over pushed-back wooden bench!)
            (104.0, 332.0, 736.0, 998.0),
        ]
    else:
        y_min, y_max = 324.0, 1298.0
        y_qg_eaves = 1245.0
        x_wohnen_split = 985.0
        cutouts = [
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

    x_set: set[float] = {x_min, x_wohnen_split, qg_out_x0, qg_out_x1, x_max}
    y_set: set[float] = {y_min, ridge_y, qg_y, y_qg_eaves, y_max}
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
    b = ObjBuilder("Exterior tiled roof (Frankfurter Pfanne) + breite Atelierfenster-Gaube")
    slab_t = 6.0
    z_qg_out = qg_h_in + r_thick

    def z_outer(y_eval: float, xm_cell: float, ym_cell: float) -> float:
        in_qg = (ym_cell <= qg_y) if qg_side == "north" else (ym_cell >= qg_y)
        if qg_out_x0 < xm_cell < qg_out_x1 and in_qg:
            return z_qg_out
        in_wohnen_x = (xm_cell <= x_wohnen_split) if qg_side == "north" else (xm_cell >= x_wohnen_split)
        min_eaves = (qg_knee_h if in_wohnen_x else knee_h) + r_thick
        return max(min_eaves, apex + v_offset - main_tan * abs(y_eval - ridge_y))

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
            if qg_side == "north":
                if xm > x_wohnen_split and ym < y_qg_eaves:
                    continue
            else:
                if xm < x_wohnen_split and ym > y_qg_eaves:
                    continue
            if any(cx0 < xm < cx1 and cy0 < ym < cy1 for cx0, cx1, cy0, cy1 in cutouts):
                continue
            za = z_outer(ya, xm, ym)
            zb = z_outer(yb, xm, ym)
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

    # Exterior vertical cheeks (Gaubenwangen) of the 5.81 m wide Atelierfenster-Gaube
    cheek_y_segs = ((y_min, y_qg_eaves), (y_qg_eaves, qg_y)) if qg_side == "north" else ((qg_y, y_qg_eaves), (y_qg_eaves, y_max))
    for x_cheek, is_left in ((qg_out_x0, True), (qg_out_x1, False)):
        for ya_c, yb_c in cheek_y_segs:
            z_low_a = min(z_qg_out, z_outer(ya_c, x_cheek - 1.0 if is_left else x_cheek + 1.0, 0.5 * (ya_c + yb_c)) - slab_t)
            z_low_b = min(z_qg_out, z_outer(yb_c, x_cheek - 1.0 if is_left else x_cheek + 1.0, 0.5 * (ya_c + yb_c)) - slab_t)
            c1 = b.add_vert(x_cheek, z_low_a, ya_c)
            c2 = b.add_vert(x_cheek, z_low_b, yb_c)
            c3 = b.add_vert(x_cheek, z_qg_out, yb_c)
            c4 = b.add_vert(x_cheek, z_qg_out, ya_c)
            if is_left:
                b.add_face("qg_cheek_ext", "redbrick", c1, c2, c3, c4)
            else:
                b.add_face("qg_cheek_ext", "redbrick", c2, c1, c4, c3)

    return _finalize_world_mesh(b)



def build_dark_timber_post_obj(
    width: float = 15.0,
    depth: float = 15.0,
    height_neg_z: float = 274.0,
    height_pos_z: float = 286.8,
) -> bytes:
    """Build a vertical dark historic 15x15 cm timber post ('Bestands-Holzbalken / Stütze Bestand').

    Features 45-deg chamfered corners (Fasen), subtle historic drying-check grooves, and a sloped top bevel
    (height_neg_z at -Z_local, height_pos_z at +Z_local) so the post meets the 40.36-deg sloped ceiling flush.
    """
    b = ObjBuilder(f"Bestands-Holzbalken {width}x{depth} cm (H={height_neg_z:.1f}..{height_pos_z:.1f} cm)")
    hx = width / 2.0
    hz = depth / 2.0
    ch = min(0.8, min(width, depth) * 0.055)

    def top_y(z_val: float) -> float:
        t = (z_val + hz) / max(depth, 1e-3)
        return height_neg_z + t * (height_pos_z - height_neg_z)

    # 8-point CCW footprint in (x, z) looking from +Y down:
    # front (+hz), right (+hx), back (-hz), left (-hx) so side quads have outward CCW normals
    ring_xz = [
        (-hx + ch, hz),
        (hx - ch, hz),
        (hx, hz - ch),
        (hx, -hz + ch),
        (hx - ch, -hz),
        (-hx + ch, -hz),
        (-hx, -hz + ch),
        (-hx, hz - ch),
    ]
    bot_v = [b.add_vert(px, 0.0, pz) for px, pz in ring_xz]
    top_y_vals = [top_y(pz) for _, pz in ring_xz]
    top_v = [b.add_vert(px, ty, pz) for (px, pz), ty in zip(ring_xz, top_y_vals)]

    # Continuous perimeter UV coordinates (60 cm wood texture repeat) so vertical wood grain renders cleanly on all 8 faces
    tex_rep = 60.0
    perim_u: list[float] = [0.0]
    for k in range(len(ring_xz)):
        x0_r, z0_r = ring_xz[k]
        x1_r, z1_r = ring_xz[(k + 1) % len(ring_xz)]
        perim_u.append(perim_u[-1] + math.hypot(x1_r - x0_r, z1_r - z0_r) / tex_rep)

    n_pts = len(ring_xz)
    for k in range(n_pts):
        kn = (k + 1) % n_pts
        uv00 = b.add_uv(perim_u[k], 0.0)
        uv10 = b.add_uv(perim_u[k + 1], 0.0)
        uv11 = b.add_uv(perim_u[k + 1], top_y_vals[kn] / tex_rep)
        uv01 = b.add_uv(perim_u[k], top_y_vals[k] / tex_rep)
        b.add_uv_face("timber_post", "tan", (bot_v[k], uv00), (bot_v[kn], uv10), (top_v[kn], uv11), (top_v[k], uv01))
    b.add_face("timber_top", "tan", *reversed(top_v))
    b.add_face("timber_bot", "tan", *bot_v)

    # Subtle dark historic shrinkage check recess on front/right faces
    y_chk_top = min(height_neg_z, height_pos_z) - 18.0
    if y_chk_top > 35.0:
        b.add_box("drying_check_f", "charcoal", -1.4, -0.9, 22.0, y_chk_top, hz - 0.35, hz + 0.02)
        b.add_box("drying_check_r", "charcoal", hx - 0.35, hx + 0.02, 34.0, y_chk_top - 12.0, 0.6, 1.1)

    return b.to_bytes()


def build_double_bed_obj(
    width: float = 180.0,
    depth: float = 200.0,
    height: float = 94.0,
) -> bytes:
    """Build a 180 x 200 cm bed with headboard at -Z_local (-hz) and foot end at +Z_local (+hz)."""
    b = ObjBuilder(f"Doppelbett {width}x{depth}x{height} cm")
    hx = width / 2.0
    hz = depth / 2.0

    leg_h = 16.0
    leg_w = 5.5
    rail_y0 = leg_h
    rail_y1 = 33.0
    rail_t = 3.8
    hb_d = 6.5

    # 1. Headboard at -hz (oiled oak frame + soft linen-upholstered backrest panel)
    b.add_box("headboard_wood", "tan", -hx, hx, leg_h * 0.5, height, -hz, -hz + 3.2)
    b.add_pillowed_box(
        "headboard_pad",
        "bone",
        -hx + 5.0,
        hx - 5.0,
        rail_y1 + 14.0,
        height - 4.5,
        -hz + 3.0,
        -hz + hb_d,
        bevel=2.0,
        crown=0.5,
    )

    # 2. Four solid oak corner legs & perimeter bed frame
    for lx0, lx1 in ((-hx + 2.0, -hx + 2.0 + leg_w), (hx - 2.0 - leg_w, hx - 2.0)):
        b.add_box("leg_head", "tan", lx0, lx1, 0.0, rail_y0, -hz, -hz + leg_w)
        b.add_box("leg_foot", "tan", lx0, lx1, 0.0, rail_y0, hz - leg_w - 1.5, hz - 1.5)

    b.add_box("rail_left", "tan", -hx, -hx + rail_t, rail_y0, rail_y1, -hz + 3.2, hz)
    b.add_box("rail_right", "tan", hx - rail_t, hx, rail_y0, rail_y1, -hz + 3.2, hz)
    b.add_box("rail_foot", "tan", -hx + rail_t, hx - rail_t, rail_y0, rail_y1, hz - rail_t, hz)
    b.add_box("slat_base", "tan", -hx + rail_t, hx - rail_t, rail_y0 + 3.0, rail_y0 + 6.0, -hz + 3.2, hz - rail_t)

    # 3. Mattress (inset inside rails, Y = 29 .. 51 cm)
    mx = hx - 2.4
    mz0 = -hz + hb_d + 0.4
    mz1 = hz - 2.4
    b.add_pillowed_box("mattress", "white", -mx, mx, 29.0, 51.0, mz0, mz1, bevel=2.8, crown=0.7)

    # 4. Two sleeping pillows at the headboard (-hz side)
    b.add_pillowed_box("pillow_l", "bone", -mx + 4.0, -3.0, 50.8, 63.0, mz0 + 2.5, mz0 + 40.5, bevel=3.5, crown=1.2)
    b.add_pillowed_box("pillow_r", "bone", 3.0, mx - 4.0, 50.8, 63.0, mz0 + 2.5, mz0 + 40.5, bevel=3.5, crown=1.2)

    # 5. Duvet / comforter + folded foot throw blanket
    b.add_pillowed_box("duvet", "bone", -mx - 1.2, mx + 1.2, 48.0, 55.8, mz0 + 43.0, mz1 + 1.0, bevel=3.2, crown=1.0)
    b.add_pillowed_box("throw", "dkblue", -mx - 1.6, mx + 1.6, 48.5, 57.2, mz1 - 46.0, mz1 + 1.4, bevel=2.0, crown=0.5)

    return b.to_bytes()


def _add_world_y_prism(
    b: ObjBuilder,
    grp: str,
    mtl: str,
    xa: float,
    xb: float,
    ya: float,
    yb: float,
    z0a: float,
    z0b: float,
    z1a: float,
    z1b: float,
) -> None:
    """Add a watertight world-space (x_plan, z_up, y_plan) prism segment with linearly varying top/bottom heights."""
    if xb <= xa + 0.02 or yb <= ya + 0.02:
        return
    if z1a <= z0a + 0.02 and z1b <= z0b + 0.02:
        return
    z1a_c = max(z0a + 0.05, z1a)
    z1b_c = max(z0b + 0.05, z1b)
    v1 = b.add_vert(xa, z0a, ya)
    v2 = b.add_vert(xb, z0a, ya)
    v3 = b.add_vert(xb, z0b, yb)
    v4 = b.add_vert(xa, z0b, yb)
    v5 = b.add_vert(xa, z1a_c, ya)
    v6 = b.add_vert(xb, z1a_c, ya)
    v7 = b.add_vert(xb, z1b_c, yb)
    v8 = b.add_vert(xa, z1b_c, yb)
    b.add_face(grp, mtl, v4, v3, v7, v8)  # +Y_plan (South)
    b.add_face(grp, mtl, v2, v1, v5, v6)  # -Y_plan (North)
    b.add_face(grp, mtl, v3, v2, v6, v7)  # +X_plan (East / wall)
    b.add_face(grp, mtl, v1, v4, v8, v5)  # -X_plan (West / into Bad)
    b.add_face(grp, mtl, v8, v7, v6, v5)  # +Z_up   (Top shelf / sloped top)
    b.add_face(grp, mtl, v1, v2, v3, v4)  # -Z_up   (Bottom)


def _add_world_uv_y_prism(
    b: ObjBuilder,
    grp: str,
    mtl: str,
    xa: float,
    xb: float,
    ya: float,
    yb: float,
    z0a: float,
    z0b: float,
    z1a: float,
    z1b: float,
    rep_u: float = 120.0,
    rep_v: float = 120.0,
) -> None:
    """Watertight world-space (x_plan, z_up, y_plan) prism with world-aligned planar UVs (zero skew on sloped tops!)."""
    if xb <= xa + 0.02 or yb <= ya + 0.02:
        return
    if z1a <= z0a + 0.02 and z1b <= z0b + 0.02:
        return
    z1a_c = max(z0a + 0.05, z1a)
    z1b_c = max(z0b + 0.05, z1b)
    v1 = b.add_vert(xa, z0a, ya)
    v2 = b.add_vert(xb, z0a, ya)
    v3 = b.add_vert(xb, z0b, yb)
    v4 = b.add_vert(xa, z0b, yb)
    v5 = b.add_vert(xa, z1a_c, ya)
    v6 = b.add_vert(xb, z1a_c, ya)
    v7 = b.add_vert(xb, z1b_c, yb)
    v8 = b.add_vert(xa, z1b_c, yb)

    # +Y_plan (South, y=yb) & -Y_plan (North, y=ya): u = x / rep_u, v = z / rep_v
    ts1 = b.add_uv(xa / rep_u, z0b / rep_v)
    ts2 = b.add_uv(xb / rep_u, z0b / rep_v)
    ts3 = b.add_uv(xb / rep_u, z1b_c / rep_v)
    ts4 = b.add_uv(xa / rep_u, z1b_c / rep_v)
    b.add_uv_face(grp, mtl, (v4, ts1), (v3, ts2), (v7, ts3), (v8, ts4))

    tn1 = b.add_uv(xb / rep_u, z0a / rep_v)
    tn2 = b.add_uv(xa / rep_u, z0a / rep_v)
    tn3 = b.add_uv(xa / rep_u, z1a_c / rep_v)
    tn4 = b.add_uv(xb / rep_u, z1a_c / rep_v)
    b.add_uv_face(grp, mtl, (v2, tn1), (v1, tn2), (v5, tn3), (v6, tn4))

    # +X_plan (East, x=xb) & -X_plan (West, x=xa): u = y / rep_u, v = z / rep_v
    te1 = b.add_uv(yb / rep_u, z0b / rep_v)
    te2 = b.add_uv(ya / rep_u, z0a / rep_v)
    te3 = b.add_uv(ya / rep_u, z1a_c / rep_v)
    te4 = b.add_uv(yb / rep_u, z1b_c / rep_v)
    b.add_uv_face(grp, mtl, (v3, te1), (v2, te2), (v6, te3), (v7, te4))

    tw1 = b.add_uv(ya / rep_u, z0a / rep_v)
    tw2 = b.add_uv(yb / rep_u, z0b / rep_v)
    tw3 = b.add_uv(yb / rep_u, z1b_c / rep_v)
    tw4 = b.add_uv(ya / rep_u, z1a_c / rep_v)
    b.add_uv_face(grp, mtl, (v1, tw1), (v4, tw2), (v8, tw3), (v5, tw4))

    # +Z_up (Top shelf) & -Z_up (Bottom): u = x / rep_u, v = y / rep_v
    tt1 = b.add_uv(xa / rep_u, yb / rep_v)
    tt2 = b.add_uv(xb / rep_u, yb / rep_v)
    tt3 = b.add_uv(xb / rep_u, ya / rep_v)
    tt4 = b.add_uv(xa / rep_u, ya / rep_v)
    b.add_uv_face(grp, mtl, (v8, tt1), (v7, tt2), (v6, tt3), (v5, tt4))
    b.add_uv_face(grp, mtl, (v1, tt4), (v2, tt3), (v3, tt2), (v4, tt1))


def build_bath_vorwand_120_obj(
    x_front: float,
    x_wall: float,
    y_north: float,
    y_south: float,
    ledge_height: float,
    roof_cfg: dict[str, Any],
) -> tuple[bytes, float, float, float, float, float, float] | None:
    """Build 120 cm high bathroom pre-wall box-out ('Abkofferung 120 cm, Ostwand unter Spiegel') tiled in
    60x60 cm Neogres ('sand_stone') with fine brushed stainless corner edge profile ('silver').
    """
    xa, xb = min(x_front, x_wall), max(x_front, x_wall)
    ya, yb = min(y_north, y_south), max(y_north, y_south)
    ridge_y = float(roof_cfg.get("ridge_y", 513.0))
    apex = float(roof_cfg.get("apex_theoretical_cm", 470.5))
    main_tan = float(roof_cfg.get("main_slope_tan", 0.85))
    qg_side = str(roof_cfg.get("quergiebel_side", "north")).lower()

    def z_ceil(yv: float) -> float:
        return apex - main_tan * abs(yv - ridge_y)

    dy_hit = (apex - ledge_height) / main_tan
    y_hit = (ridge_y + dy_hit) if qg_side == "north" else (ridge_y - dy_hit)

    b = ObjBuilder(f"Bad Abkofferung H={ledge_height} cm ({xa}..{xb}, {ya}..{yb}) mit Neogres 60x60 Fliesen")
    ys = sorted({ya, yb} | ({round(y_hit, 3)} if ya + 0.5 < y_hit < yb - 0.5 else set()))
    for i in range(len(ys) - 1):
        y0, y1 = ys[i], ys[i + 1]
        zt0 = min(ledge_height, z_ceil(y0) - 0.1)
        zt1 = min(ledge_height, z_ceil(y1) - 0.1)
        _add_world_uv_y_prism(b, "vorwand_120_tiles", "sand_stone", xa, xb, y0, y1, 0.0, 0.0, zt0, zt1, 120.0, 120.0)
        if abs(zt0 - ledge_height) < 0.25 and abs(zt1 - ledge_height) < 0.25:
            b.add_box("vorwand_edge_trim", "silver", xa - 0.04, xa + 0.22, ledge_height - 0.22, ledge_height + 0.02, y0, y1)

    return _finalize_world_mesh(b)



def build_sloped_mirror_cabinet_obj(
    x_front: float,
    x_wall: float,
    y_north: float,
    z_bot: float,
    z_top: float,
    roof_cfg: dict[str, Any],
) -> tuple[bytes, float, float, float, float, float, float] | None:
    """Build a custom bathroom mirror cabinet ('Spiegelschrank bis in die Dachschräge') with true raytraced mirrors.

    Uses Sweet Home 3D's native MIRROR_SHAPE_PREFIX ('sweethome3d_window_mirror_*') so both OpenGL 3D view
    and PhotoRenderer (Sunflow MirrorShader) render real 3D mirror reflections in a single-file OBJ.
    """
    xa, xb = min(x_front, x_wall), max(x_front, x_wall)
    ridge_y = float(roof_cfg.get("ridge_y", 513.0))
    apex = float(roof_cfg.get("apex_theoretical_cm", 470.5))
    main_tan = float(roof_cfg.get("main_slope_tan", 0.85))

    def z_slope(yv: float) -> float:
        return apex - main_tan * abs(yv - ridge_y)

    # Exact Y where the 40.36-deg sloped ceiling meets z_top and z_bot (on the South slope y > ridge_y)
    y_top_hit = ridge_y + (apex - (z_top + 0.25)) / main_tan
    y_bot_hit = ridge_y + (apex - (z_bot + 0.65)) / main_tan
    ya = float(y_north)
    yb = round(y_bot_hit, 2)
    if yb <= ya + 20.0:
        return None

    def z_cab_top(yv: float) -> float:
        return min(z_top, z_slope(yv) - 0.25)

    b = ObjBuilder(f"Spiegelschrank bis in die Dachschraege ({ya}..{yb} cm, H={z_bot}..{z_top} cm)")
    door_th = 1.25
    x_carc0 = xa + door_th + 0.15

    # 1. Matte-white recessed cabinet carcass (split at y_top_hit where flat top transitions into 40.36-deg roof slope)
    c_ys = sorted({ya, yb} | ({round(y_top_hit, 2)} if ya + 1.0 < y_top_hit < yb - 1.0 else set()))
    for i in range(len(c_ys) - 1):
        s0, s1 = c_ys[i], c_ys[i + 1]
        _add_world_y_prism(b, "cabinet_body", "white", x_carc0, xb, s0, s1, z_bot, z_bot, z_cab_top(s0), z_cab_top(s1))

    # 2. Four frameless raytraced mirror doors (3 full/trapezoidal doors + 1 triangular/trapezoidal door into the Dachschräge)
    n_doors = 4
    total_w = yb - ya
    door_step = total_w / n_doors
    gap = 0.28
    bevel_d = 0.30

    for k in range(n_doors):
        dy0 = ya + k * door_step + (gap if k > 0 else 0.0)
        dy1 = ya + (k + 1) * door_step - (gap if k < n_doors - 1 else 0.0)
        d_segs = sorted({round(dy0, 2), round(dy1, 2)} | ({round(y_top_hit, 2)} if dy0 + 0.5 < y_top_hit < dy1 - 0.5 else set()))
        for j in range(len(d_segs) - 1):
            sy0, sy1 = d_segs[j], d_segs[j + 1]
            zt_a = z_cab_top(sy0) - 0.2
            zt_b = z_cab_top(sy1) - 0.2
            zb_a = z_bot + 0.2
            zb_b = z_bot + 0.2
            if max(zt_a - zb_a, zt_b - zb_b) < 1.2:
                continue
            # Glass edge backing (xa + bevel_d .. xa + door_th)
            _add_world_y_prism(
                b,
                f"door_edge_{k}",
                "charcoal",
                xa + bevel_d,
                xa + door_th,
                sy0,
                sy1,
                zb_a,
                zb_b,
                max(zb_a + 0.4, zt_a),
                max(zb_b + 0.4, zt_b),
            )
            # Native Sweet Home 3D raytraced mirror front slab ('sweethome3d_window_mirror_*')
            _add_world_y_prism(
                b,
                f"sweethome3d_window_mirror_{k}_{j}",
                "silver",
                xa,
                xa + bevel_d,
                sy0,
                sy1,
                zb_a,
                zb_b,
                max(zb_a + 0.4, zt_a),
                max(zb_b + 0.4, zt_b),
            )

    return _finalize_world_mesh(b)


def build_dormer_niche_fill_obj(
    dormer: dict[str, Any],
    z_top: float = 95.0,
) -> tuple[bytes, float, float, float, float, float, float] | None:
    """Fill the lower radiator niche (Z = 0 .. z_top) across a Schleppgaube flush with the room's continuous kneewall plane."""
    gx0 = float(dormer["x_inner_left"])
    gx1 = float(dormer["x_inner_right"])
    yf = float(dormer["y_front_inner"])
    yk = float(dormer["y_kneewall_inner"])
    yk_l = float(dormer.get("y_kneewall_left", yk))
    yk_r = float(dormer.get("y_kneewall_right", yk))
    side = str(dormer.get("side", "north")).lower()

    if gx1 <= gx0 + 1.0 or z_top <= 1.0:
        return None

    # Overlap 0.25 cm laterally into the 15 cm dormer_cheek walls and 0.25 cm into the 25 cm dormer_front wall
    pad_x = 0.25
    xa, xb = gx0 - pad_x, gx1 + pad_x
    slope_yx = (yk_r - yk_l) / (gx1 - gx0)
    yk_xa = yk_l - slope_yx * pad_x
    yk_xb = yk_r + slope_yx * pad_x
    y_back = (yf - 0.25) if side == "north" else (yf + 0.25)

    b = ObjBuilder(f"Flush Dormer Kneewall Fill (no radiator niche) {dormer.get('id', 'gaube')} H=0..{z_top} cm")
    if side == "north":
        ya_l, ya_r = y_back, y_back
        yb_l, yb_r = max(y_back + 1.0, yk_xa), max(y_back + 1.0, yk_xb)
    else:
        ya_l, ya_r = min(y_back - 1.0, yk_xa), min(y_back - 1.0, yk_xb)
        yb_l, yb_r = y_back, y_back

    v1 = b.add_vert(xa, 0.0, ya_l)
    v2 = b.add_vert(xb, 0.0, ya_r)
    v3 = b.add_vert(xb, 0.0, yb_r)
    v4 = b.add_vert(xa, 0.0, yb_l)
    v5 = b.add_vert(xa, z_top, ya_l)
    v6 = b.add_vert(xb, z_top, ya_r)
    v7 = b.add_vert(xb, z_top, yb_r)
    v8 = b.add_vert(xa, z_top, yb_l)
    b.add_face("niche_wall_s", "white", v4, v3, v7, v8)
    b.add_face("niche_wall_n", "white", v2, v1, v5, v6)
    b.add_face("niche_wall_e", "white", v3, v2, v6, v7)
    b.add_face("niche_wall_w", "white", v1, v4, v8, v5)
    b.add_face("niche_wall_top", "white", v8, v7, v6, v5)
    b.add_face("niche_wall_bot", "white", v1, v2, v3, v4)

    return _finalize_world_mesh(b)


def build_stone_windowsill_obj(
    width: float = 125.0,
    depth: float = 16.0,
    height: float = 3.0,
) -> bytes:
    """Build a natural-stone window sill ('Fensterbrett') with fine 2.0 mm chamfered front & lateral edges (Fasen)."""
    b = ObjBuilder(f"Natural Stone Window Sill ({width}x{depth}x{height} cm)")
    hx = width / 2.0
    hz = depth / 2.0
    ch = min(0.20, height * 0.14, width * 0.02, depth * 0.03)

    def add_frustum_y(
        grp: str,
        mtl: str,
        y0: float,
        y1: float,
        xa0: float,
        xa1: float,
        za0: float,
        za1: float,
        xb0: float,
        xb1: float,
        zb0: float,
        zb1: float,
        cap_bot: bool,
        cap_top: bool,
    ) -> None:
        v1 = b.add_vert(xa0, y0, za0)
        v2 = b.add_vert(xa1, y0, za0)
        v3 = b.add_vert(xa1, y0, za1)
        v4 = b.add_vert(xa0, y0, za1)
        v5 = b.add_vert(xb0, y1, zb0)
        v6 = b.add_vert(xb1, y1, zb0)
        v7 = b.add_vert(xb1, y1, zb1)
        v8 = b.add_vert(xb0, y1, zb1)
        b.add_face(grp, mtl, v4, v3, v7, v8)  # Front (+Z)
        b.add_face(grp, mtl, v2, v1, v5, v6)  # Back (-Z)
        b.add_face(grp, mtl, v3, v2, v6, v7)  # Right (+X)
        b.add_face(grp, mtl, v1, v4, v8, v5)  # Left (-X)
        if cap_top:
            b.add_face(grp, mtl, v8, v7, v6, v5)
        if cap_bot:
            b.add_face(grp, mtl, v1, v2, v3, v4)

    add_frustum_y(
        "sill_chamfer_bot",
        "sand_stone",
        0.0,
        ch,
        -hx + ch,
        hx - ch,
        -hz,
        hz - ch,
        -hx,
        hx,
        -hz,
        hz,
        cap_bot=True,
        cap_top=False,
    )
    add_frustum_y(
        "sill_body",
        "sand_stone",
        ch,
        height - ch,
        -hx,
        hx,
        -hz,
        hz,
        -hx,
        hx,
        -hz,
        hz,
        cap_bot=False,
        cap_top=False,
    )
    add_frustum_y(
        "sill_top",
        "sand_stone",
        height - ch,
        height,
        -hx,
        hx,
        -hz,
        hz,
        -hx + ch,
        hx - ch,
        -hz,
        hz - ch,
        cap_bot=False,
        cap_top=True,
    )
    return b.to_bytes()


def build_riffelglas_shower_obj(
    width: float = 100.0,
    depth: float = 100.0,
    height: float = 210.0,
) -> bytes:
    """Build a 100x100x210 cm walk-in / corner shower cabin made of vertical fluted glass ('Riffelglas').

    At angle_deg=0 in the NW corner of Bad:
      - -X (-hx) sits against the West tiled shaft wall; -Z (-hz) sits against the North tiled bathroom wall.
      - +X (+hx) is the East Riffelglas front (fixed panel + hinged Riffelglas door with vertical bar handle).
      - +Z (+hz) is the South full-width Riffelglas side wall facing the freestanding DuraSenja bathtub.
      - Combines real 3D curved vertical refractive glass ribs ('sweethome3d_window_pane', eta=1.55) with fine
        textured Riffelglas valley micro-grooves ('usemtl riffelglas' -> plans/riffelglas.jpg).
    """
    b = ObjBuilder(f"Riffelglas Corner Shower Cabin ({width}x{depth}x{height} cm)")
    hx = width / 2.0
    hz = depth / 2.0

    tray_h = 2.4
    glass_y0 = tray_h
    glass_y1 = height - 3.5

    # 1. Ultra-flat 3.0 cm LAUFEN PRO Marbond white-matte shower tray + lateral white-matte stainless siphon cover (Pos. 109)
    b.add_box("shower_tray", "white", -hx, hx, 0.0, tray_h - 0.35, -hz, hz)
    rim_w = 3.5
    b.add_box("tray_rim_s", "white", -hx, hx, tray_h - 0.35, tray_h, hz - rim_w, hz)
    b.add_box("tray_rim_e", "white", hx - rim_w, hx, tray_h - 0.35, tray_h, -hz, hz - rim_w)
    b.add_box("tray_rim_n", "white", -hx, hx - rim_w, tray_h - 0.35, tray_h, -hz, -hz + rim_w)
    b.add_box("tray_rim_w", "white", -hx, -hx + 2.2, tray_h - 0.35, tray_h, -hz + rim_w, hz - rim_w)
    # Lateral drain recess + LAUFEN PRO Marbond white-matte stainless siphon cover ('LF Siphonabdeck. Edelstahl weiß matt')
    b.add_box("drain_slot_dark", "charcoal", -hx + 2.6, -hx + 8.8, tray_h - 0.35, tray_h - 0.12, -8.5, 8.5)
    b.add_box("drain_cover_marbond_white", "white", -hx + 3.0, -hx + 8.4, tray_h - 0.10, tray_h + 0.04, -8.1, 8.1)

    # 1b. Interior shower cabin wall tiles (60x60 cm plans/greige.jpg via 'sand_stone') on West (-X) & North (-Z) walls
    # Explicit box-projected UV coordinates (120 cm = 2x2 60x60 cm tile repeat) fix horizontal UV stretching on the West (-X) wall!
    tile_th = 0.45
    tile_repeat = 120.0

    def add_tiled_box(grp: str, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> None:
        v1 = b.add_vert(x0, y0, z0)
        v2 = b.add_vert(x1, y0, z0)
        v3 = b.add_vert(x1, y0, z1)
        v4 = b.add_vert(x0, y0, z1)
        v5 = b.add_vert(x0, y1, z0)
        v6 = b.add_vert(x1, y1, z0)
        v7 = b.add_vert(x1, y1, z1)
        v8 = b.add_vert(x0, y1, z1)
        # X-Y projection (Front +Z, Back -Z)
        ux0, ux1 = (x0 + hx) / tile_repeat, (x1 + hx) / tile_repeat
        uy0, uy1 = (y0 - tray_h) / tile_repeat, (y1 - tray_h) / tile_repeat
        uz0, uz1 = (z0 + hz) / tile_repeat, (z1 + hz) / tile_repeat
        t_xy00 = b.add_uv(ux0, uy0)
        t_xy10 = b.add_uv(ux1, uy0)
        t_xy11 = b.add_uv(ux1, uy1)
        t_xy01 = b.add_uv(ux0, uy1)
        # Z-Y projection (Right +X, Left -X) -> true 60x60 cm tiles on West shower wall!
        t_zy00 = b.add_uv(uz0, uy0)
        t_zy10 = b.add_uv(uz1, uy0)
        t_zy11 = b.add_uv(uz1, uy1)
        t_zy01 = b.add_uv(uz0, uy1)
        # X-Z projection (Top +Y, Bottom -Y)
        t_xz00 = b.add_uv(ux0, uz0)
        t_xz10 = b.add_uv(ux1, uz0)
        t_xz11 = b.add_uv(ux1, uz1)
        t_xz01 = b.add_uv(ux0, uz1)
        b.add_uv_face(grp, "sand_stone", (v4, t_xy00), (v3, t_xy10), (v7, t_xy11), (v8, t_xy01))  # +Z
        b.add_uv_face(grp, "sand_stone", (v2, t_xy10), (v1, t_xy00), (v5, t_xy01), (v6, t_xy11))  # -Z
        b.add_uv_face(grp, "sand_stone", (v3, t_zy10), (v2, t_zy00), (v6, t_zy01), (v7, t_zy11))  # +X (West wall face!)
        b.add_uv_face(grp, "sand_stone", (v1, t_zy00), (v4, t_zy10), (v8, t_zy11), (v5, t_zy01))  # -X
        b.add_uv_face(grp, "sand_stone", (v8, t_xz01), (v7, t_xz11), (v6, t_xz10), (v5, t_xz00))  # +Y
        b.add_uv_face(grp, "sand_stone", (v1, t_xz00), (v2, t_xz10), (v3, t_xz11), (v4, t_xz01))  # -Y

    add_tiled_box("shower_wall_tile_w", -hx, -hx + tile_th, tray_h, height, -hz, hz - 1.8)
    add_tiled_box("shower_wall_tile_n", -hx + tile_th, hx - 1.8, tray_h, height, -hz, -hz + tile_th)

    # 2. Slim brushed-chrome wall mounting channels & upper corner stabilizer bar
    b.add_box("wall_profile_sw", "silver", -hx, -hx + 1.8, glass_y0, glass_y1, hz - 2.2, hz)
    b.add_box("wall_profile_ne", "silver", hx - 2.2, hx, glass_y0, glass_y1, -hz, -hz + 1.8)
    b.add_box("corner_post", "silver", hx - 2.0, hx, glass_y0, glass_y1 + 0.6, hz - 2.0, hz)
    # Slim horizontal overhead stabilizer rods at y = glass_y1 + 0.6..2.0
    b.add_box("stabilizer_s", "silver", -hx, hx, glass_y1 + 0.5, glass_y1 + 1.9, hz - 1.7, hz - 0.4)
    b.add_box("stabilizer_e", "silver", hx - 1.7, hx - 0.4, glass_y1 + 0.5, glass_y1 + 1.9, -hz, hz)

    def add_fluted_panel_along_x(
        tag: str,
        x_start: float,
        x_end: float,
        y0: float,
        y1: float,
        z_in: float,
        z_base: float,
        flute_amp: float = 0.38,
        pitch: float = 1.75,
    ) -> None:
        """Vertical Riffelglas panel spanning X in [x_start..x_end], smooth inner face z_in, fluted outer face +Z."""
        span = x_end - x_start
        n_flutes = max(6, int(round(span / pitch)))
        dx = span / n_flutes
        groove_w = min(0.18, dx * 0.11)
        rib_w = dx - groove_w

        # Build continuous profile points (x, z_out) from left to right
        prof_pts: list[tuple[float, float, bool]] = []
        for k in range(n_flutes):
            xb = x_start + k * dx
            # 3-segment curved convex flute arch across [xb .. xb + rib_w]
            for s_idx in range(4):
                t = s_idx / 3.0
                xp = xb + t * rib_w
                zp = z_base + flute_amp * math.sin(math.pi * t)
                prof_pts.append((xp, zp, False))
            # Frosted valley fillet across [xb + rib_w .. xb + dx]
            prof_pts.append((xb + dx, z_base, True))

        bot_o = [b.add_vert(px, y0, pz) for px, pz, _ in prof_pts]
        top_o = [b.add_vert(px, y1, pz) for px, pz, _ in prof_pts]
        bot_i = [b.add_vert(px, y0, z_in) for px, _, _ in prof_pts]
        top_i = [b.add_vert(px, y1, z_in) for px, _, _ in prof_pts]

        for i in range(len(prof_pts) - 1):
            is_valley = prof_pts[i + 1][2]
            grp = f"{tag}_valley" if is_valley else f"sweethome3d_window_pane_{tag}"
            mtl = "riffelglas" if is_valley else "glasstransparent"
            # Outer fluted face (+Z), inner smooth glass face (-Z), top & bottom caps
            b.add_face(grp, mtl, bot_o[i], bot_o[i + 1], top_o[i + 1], top_o[i])
            b.add_face(f"sweethome3d_window_pane_{tag}_in", "glasstransparent", bot_i[i + 1], bot_i[i], top_i[i], top_i[i + 1])
            b.add_face(f"sweethome3d_window_pane_{tag}_top", "glasstransparent", top_o[i], top_o[i + 1], top_i[i + 1], top_i[i])
            b.add_face(f"sweethome3d_window_pane_{tag}_bot", "glasstransparent", bot_i[i], bot_i[i + 1], bot_o[i + 1], bot_o[i])

        b.add_face(f"sweethome3d_window_pane_{tag}_l", "glasstransparent", bot_i[0], bot_o[0], top_o[0], top_i[0])
        b.add_face(f"sweethome3d_window_pane_{tag}_r", "glasstransparent", bot_o[-1], bot_i[-1], top_i[-1], top_o[-1])

    def add_fluted_panel_along_z(
        tag: str,
        z_start: float,
        z_end: float,
        y0: float,
        y1: float,
        x_in: float,
        x_base: float,
        flute_amp: float = 0.38,
        pitch: float = 1.75,
    ) -> None:
        """Vertical Riffelglas panel spanning Z in [z_start..z_end], smooth inner face x_in, fluted outer face +X."""
        span = z_end - z_start
        n_flutes = max(6, int(round(span / pitch)))
        dz = span / n_flutes
        groove_w = min(0.18, dz * 0.11)
        rib_w = dz - groove_w

        prof_pts: list[tuple[float, float, bool]] = []
        for k in range(n_flutes):
            zb = z_start + k * dz
            for s_idx in range(4):
                t = s_idx / 3.0
                zp = zb + t * rib_w
                xp = x_base + flute_amp * math.sin(math.pi * t)
                prof_pts.append((xp, zp, False))
            prof_pts.append((x_base, zb + dz, True))

        bot_o = [b.add_vert(px, y0, pz) for px, pz, _ in prof_pts]
        top_o = [b.add_vert(px, y1, pz) for px, pz, _ in prof_pts]
        bot_i = [b.add_vert(x_in, y0, pz) for _, pz, _ in prof_pts]
        top_i = [b.add_vert(x_in, y1, pz) for _, pz, _ in prof_pts]

        for i in range(len(prof_pts) - 1):
            is_valley = prof_pts[i + 1][2]
            grp = f"{tag}_valley" if is_valley else f"sweethome3d_window_pane_{tag}"
            mtl = "riffelglas" if is_valley else "glasstransparent"
            # Note: along Z ascending (z_start -> z_end), outward normal is +X!
            b.add_face(grp, mtl, bot_o[i + 1], bot_o[i], top_o[i], top_o[i + 1])
            b.add_face(f"sweethome3d_window_pane_{tag}_in", "glasstransparent", bot_i[i], bot_i[i + 1], top_i[i + 1], top_i[i])
            b.add_face(f"sweethome3d_window_pane_{tag}_top", "glasstransparent", top_o[i + 1], top_o[i], top_i[i], top_i[i + 1])
            b.add_face(f"sweethome3d_window_pane_{tag}_bot", "glasstransparent", bot_i[i + 1], bot_i[i], bot_o[i], bot_o[i + 1])

        b.add_face(f"sweethome3d_window_pane_{tag}_n", "glasstransparent", bot_o[0], bot_i[0], top_i[0], top_o[0])
        b.add_face(f"sweethome3d_window_pane_{tag}_s", "glasstransparent", bot_i[-1], bot_o[-1], top_o[-1], top_i[-1])

    # 3. South Riffelglas Side Wall (+Z, x in [-hx+1.8 .. hx-2.0])
    add_fluted_panel_along_x("south_glass", -hx + 1.8, hx - 2.0, glass_y0, glass_y1, hz - 1.55, hz - 0.65)

    # 4. East Riffelglas Front (+X): 36 cm fixed glass panel (South) + 60 cm Riffelglas door (North) with narrow 0.4 cm gap
    z_split = 11.5
    add_fluted_panel_along_z("east_fixed", z_split + 0.25, hz - 2.0, glass_y0, glass_y1, hx - 1.55, hx - 0.65)
    add_fluted_panel_along_z("east_door", -hz + 1.8, z_split - 0.25, glass_y0 + 0.4, glass_y1 - 0.2, hx - 1.55, hx - 0.65)

    # Chrome glass-to-wall door hinges & sleek vertical door pull handle on East Riffelglas door
    for hy_c in (34.0, 174.0):
        b.add_box("door_hinge", "silver", hx - 2.1, hx + 0.1, hy_c - 2.8, hy_c + 2.8, -hz + 1.4, -hz + 6.2)
    z_hdl = z_split - 7.5
    for hy_s in (86.0, 126.0):
        b.add_box("handle_standoff", "silver", hx - 3.6, hx + 2.4, hy_s - 0.7, hy_s + 0.7, z_hdl - 0.7, z_hdl + 0.7)
    b.add_cylinder_y("handle_outer", "silver", hx + 2.0, z_hdl, 0.85, 0.85, 83.0, 129.0, n_sides=12)
    b.add_cylinder_y("handle_inner", "silver", hx - 3.2, z_hdl, 0.85, 0.85, 83.0, 129.0, n_sides=12)

    # 5. New Concealed GROHE Shower System (Nachtrag HLS Pos. 109) on West tiled shaft wall (xw = -hx + tile_th):
    #    - GROHE Essence Unterputz-Brausemischer Chrom for Rapido SmartBox (Ø 15.8 cm round wall plate, 3 outlets)
    #    - GROHE Rainshower Wandanschlussbogen (38 cm arm) + GROHE Euphoria 260 SmartControl Kopfbrause (Ø 26 cm, 3 sprays)
    #    - GROHE Rainshower 130 SmartActive Brausestangenset (60 cm glide bar, Chrom) + round wall outlet elbow + hose
    #    - KEUCO Eckschwammkorb Chrom (extra tief, abnehmbar) in NW tiled corner
    xw = -hx + tile_th
    # 5a. GROHE Essence concealed mixer (centered at Z = 0, Y = 110 cm)
    b.add_cylinder_x("grohe_essence_up_plate", "silver", 110.0, 0.0, 7.9, 7.9, xw, xw + 0.95, n_sides=28)
    # Upper 2/3-way diverter push-button & trim ring
    b.add_cylinder_x("grohe_essence_diverter", "silver", 114.2, 0.0, 1.45, 1.45, xw + 0.95, xw + 2.35, n_sides=18)
    # Lower cylindrical Essence mixer cartridge + slim cylindrical pin lever
    b.add_cylinder_x("grohe_essence_body", "silver", 107.2, 0.0, 2.25, 2.25, xw + 0.95, xw + 6.2, n_sides=22)
    b.add_cylinder_x("grohe_essence_cap", "silver", 107.2, 0.0, 2.25, 1.65, xw + 6.2, xw + 6.9, n_sides=22)
    b.add_cylinder_y("grohe_essence_lever", "silver", xw + 5.3, 0.0, 0.52, 0.45, 98.0, 106.0, n_sides=14)

    # 5b. GROHE Rainshower wall shower arm (Y = 203.2 cm, Z = 0) + Euphoria 260 SmartControl Ø 26 cm head
    b.add_cylinder_x("rainshower_arm_rosette", "silver", 203.2, 0.0, 3.25, 3.25, xw, xw + 0.85, n_sides=22)
    arm_pts = [
        (xw + 0.8, 203.2, 0.0),
        (xw + 32.0, 203.2, 0.0),
        (xw + 35.8, 202.7, 0.0),
        (xw + 37.6, 201.4, 0.0),
        (xw + 38.0, 199.8, 0.0),
    ]
    b.add_swept_tube("rainshower_wall_arm", "silver", arm_pts, radius=1.15, n_sides=16)
    b.add_cylinder_y("euphoria_ball_joint", "silver", xw + 38.0, 0.0, 1.6, 1.9, 198.4, 200.0, n_sides=16)
    # Contoured stepped Euphoria 260 chrome dome + white/grey 3-zone spray disc + central chrome SmartControl dial
    b.add_cylinder_y("euphoria_260_dome_top", "silver", xw + 38.0, 0.0, 12.6, 6.5, 197.7, 198.6, n_sides=32)
    b.add_cylinder_y("euphoria_260_rim", "silver", xw + 38.0, 0.0, 13.0, 12.6, 197.0, 197.7, n_sides=32)
    b.add_cylinder_y("euphoria_260_spray_plate", "white", xw + 38.0, 0.0, 12.3, 12.3, 196.75, 197.0, n_sides=32)
    b.add_cylinder_y("euphoria_260_smartcontrol_dial", "silver", xw + 38.0, 0.0, 1.95, 2.05, 196.15, 196.8, n_sides=20)

    # 5c. GROHE Rainshower 130 SmartActive 600 mm glide bar set (offset South at Z = +19.5 cm)
    zs = 19.5
    for ym in (115.0, 175.0):
        b.add_cylinder_x("rainshower_bar_mount", "silver", ym, zs, 1.35, 1.35, xw, xw + 4.8, n_sides=16)
    b.add_cylinder_y("rainshower_glide_bar_600", "silver", xw + 4.4, zs, 1.05, 1.05, 113.5, 176.5, n_sides=16)
    b.add_box("rainshower_slider", "silver", xw + 3.2, xw + 8.4, 141.5, 145.5, zs - 1.8, zs + 3.2)
    # Cylindrical handshower grip + Ø 13.0 cm round flat SmartActive spray head
    b.add_cylinder_y("rainshower_130_handle", "silver", xw + 7.6, zs + 2.4, 1.25, 1.40, 139.0, 152.5, n_sides=16)
    b.add_cylinder_x("rainshower_130_head_back", "silver", 157.5, zs + 2.4, 6.5, 6.1, xw + 6.8, xw + 8.5, n_sides=26)
    b.add_cylinder_x("rainshower_130_head_face", "white", 157.5, zs + 2.4, 6.0, 6.0, xw + 8.5, xw + 8.85, n_sides=26)
    # Round Rainshower wall outlet elbow (Y = 98 cm, Z = +19.5 cm) + smooth catenary chrome shower hose
    b.add_cylinder_x("rainshower_outlet_rosette", "silver", 98.0, zs, 2.9, 2.9, xw, xw + 0.8, n_sides=20)
    b.add_cylinder_x("rainshower_outlet_body", "silver", 98.0, zs, 1.5, 1.4, xw + 0.8, xw + 4.4, n_sides=16)
    hose_pts = [
        (xw + 3.5, 96.8, zs),
        (xw + 3.9, 90.0, zs + 0.5),
        (xw + 4.8, 84.5, zs + 1.3),
        (xw + 6.1, 86.0, zs + 2.0),
        (xw + 7.1, 96.0, zs + 2.3),
        (xw + 7.5, 116.0, zs + 2.4),
        (xw + 7.6, 139.2, zs + 2.4),
    ]
    b.add_swept_tube("rainshower_chrome_hose", "silver", hose_pts, radius=0.72, n_sides=12)

    # 5d. KEUCO deep chrome corner sponge basket ('KEUCO Eckschwammkorb chrom, extra tief') in NW corner (-hx, -hz)
    zn = -hz + tile_th
    basket_arc = [
        (xw + 0.2, 0.0, zn + 17.5),
        (xw + 5.5, 0.0, zn + 16.5),
        (xw + 11.2, 0.0, zn + 12.8),
        (xw + 15.5, 0.0, zn + 7.2),
        (xw + 17.5, 0.0, zn + 0.2),
    ]
    for yb_rail, rad_r in ((121.0, 0.42), (126.8, 0.48)):
        r_pts = [(px, yb_rail, pz) for px, _, pz in basket_arc]
        b.add_swept_tube("keuco_corner_basket_rim", "silver", r_pts, radius=rad_r, n_sides=10)
    b.add_box("keuco_basket_back_w", "silver", xw, xw + 0.7, 120.6, 127.2, zn + 0.4, zn + 17.4)
    b.add_box("keuco_basket_back_n", "silver", xw + 0.4, xw + 17.4, 120.6, 127.2, zn, zn + 0.7)
    for px, _, pz in basket_arc[1:-1]:
        b.add_cylinder_y("keuco_basket_strut", "silver", px, pz, 0.28, 0.28, 121.0, 126.8, n_sides=8)
        b.add_swept_tube("keuco_basket_floor", "silver", [(xw + 0.6, 120.9, zn + 0.6), (px, 120.9, pz)], radius=0.26, n_sides=8)

    return b.to_bytes()


def build_ikea_pax_kassette_obj(
    width: float = 100.0,
    depth: float = 60.0,
    height: float = 236.0,
    doors: int = 2,
    hinge_side: str = "left",
) -> bytes:
    """Build an IKEA PAX wardrobe unit (100 cm Doppelelement or 50 cm Einzelelement) in matte white
    with classic coffered panel doors ('Kassettenfront' BERGSBO/TYSSEDAL) and matte-black handles ('BAGGANÄS').
    """
    b = ObjBuilder(f"IKEA PAX Kassettenfront ({width}x{depth}x{height} cm, doors={doors}, hinge={hinge_side})")
    hx = width / 2.0
    hz = depth / 2.0

    door_t = 2.0
    z_corp_f = hz - door_t
    plinth_h = 7.0
    side_t = 1.8

    # 1. Recessed IKEA PAX toe-kick plinth & white corpus carcass (-hz .. z_corp_f)
    b.add_box("pax_plinth", "white", -hx + 0.15, hx - 0.15, 0.0, plinth_h, -hz, z_corp_f - 1.8)
    b.add_box("pax_corpus_back", "white", -hx, hx, plinth_h, height, -hz, z_corp_f - 0.35)
    b.add_box("pax_side_l", "white", -hx, -hx + side_t, 0.0, height, -hz, z_corp_f)
    b.add_box("pax_side_r", "white", hx - side_t, hx, 0.0, height, -hz, z_corp_f)
    b.add_box("pax_top_panel", "white", -hx + side_t, hx - side_t, height - side_t, height, -hz, z_corp_f)
    b.add_box("pax_bot_panel", "white", -hx + side_t, hx - side_t, plinth_h, plinth_h + side_t, -hz, z_corp_f)
    # Recessed dark-grey shadow reveal behind door gaps so individual 50 cm doors read crisp in raytracing
    b.add_box("pax_shadow_gap", "silver", -hx + 0.4, hx - 0.4, plinth_h + 0.2, height - 0.2, z_corp_f - 0.35, z_corp_f)

    def add_kassette_door(tag: str, dx0: float, dx1: float, handle_x: float) -> None:
        dy0 = plinth_h + 0.25
        dy1 = height - 0.25
        zf_frame = hz
        zf_molding = hz - 0.55
        zf_panel = hz - 1.05

        stile_w = 6.2
        bot_rail_h = 7.2
        top_rail_h = 6.8
        mid_rail_h = 5.4
        molding_w = 1.25

        # Outer vertical stiles (left & right) + bottom & top rails
        b.add_box(f"{tag}_stile_l", "white", dx0, dx0 + stile_w, dy0, dy1, z_corp_f, zf_frame)
        b.add_box(f"{tag}_stile_r", "white", dx1 - stile_w, dx1, dy0, dy1, z_corp_f, zf_frame)
        b.add_box(f"{tag}_rail_bot", "white", dx0 + stile_w, dx1 - stile_w, dy0, dy0 + bot_rail_h, z_corp_f, zf_frame)
        b.add_box(f"{tag}_rail_top", "white", dx0 + stile_w, dx1 - stile_w, dy1 - top_rail_h, dy1, z_corp_f, zf_frame)

        # 4 stacked coffered panels ('Kassetten') separated by 3 horizontal cross-rails
        ix0, ix1 = dx0 + stile_w, dx1 - stile_w
        iy0, iy1 = dy0 + bot_rail_h, dy1 - top_rail_h
        n_panels = 4
        panel_h = (iy1 - iy0 - (n_panels - 1) * mid_rail_h) / n_panels

        for p_idx in range(n_panels):
            py0 = iy0 + p_idx * (panel_h + mid_rail_h)
            py1 = py0 + panel_h
            if p_idx > 0:
                b.add_box(f"{tag}_rail_m{p_idx}", "white", ix0, ix1, py0 - mid_rail_h, py0, z_corp_f, zf_frame)

            # Stepped inner cassette profile molding ('bone' subtle shadow tint gives crisp 3D relief on white doors)
            b.add_box(f"{tag}_mold_b{p_idx}", "bone", ix0, ix1, py0, py0 + molding_w, z_corp_f, zf_molding)
            b.add_box(f"{tag}_mold_t{p_idx}", "bone", ix0, ix1, py1 - molding_w, py1, z_corp_f, zf_molding)
            b.add_box(
                f"{tag}_mold_l{p_idx}",
                "bone",
                ix0,
                ix0 + molding_w,
                py0 + molding_w,
                py1 - molding_w,
                z_corp_f,
                zf_molding,
            )
            b.add_box(
                f"{tag}_mold_r{p_idx}",
                "bone",
                ix1 - molding_w,
                ix1,
                py0 + molding_w,
                py1 - molding_w,
                z_corp_f,
                zf_molding,
            )
            # Recessed flat inner cassette panel ('Kassettenfüllung')
            b.add_box(
                f"{tag}_panel_{p_idx}",
                "white",
                ix0 + molding_w,
                ix1 - molding_w,
                py0 + molding_w,
                py1 - molding_w,
                z_corp_f,
                zf_panel,
            )

        # Matte-black IKEA BAGGANÄS vertical bar handle (15 cm long, Ø 1.1 cm, black standoffs)
        hy0, hy1 = 98.5, 113.5
        for sy in (hy0 + 1.6, hy1 - 1.6):
            b.add_box(f"{tag}_hdl_post", "black", handle_x - 0.55, handle_x + 0.55, sy - 0.55, sy + 0.55, zf_frame, zf_frame + 2.2)
        b.add_cylinder_y(f"{tag}_hdl_bar", "black", handle_x, zf_frame + 2.35, 0.62, 0.62, hy0, hy1, n_sides=10)

    if doors >= 2:
        gap = 0.22
        add_kassette_door("door_l", -hx + 0.18, -gap, -3.3)
        add_kassette_door("door_r", gap, hx - 0.18, 3.3)
    else:
        hx_hdl = (hx - 3.3) if hinge_side.lower() == "left" else (-hx + 3.3)
        add_kassette_door("door_s", -hx + 0.18, hx - 0.18, hx_hdl)

    return b.to_bytes()


def build_ikea_pax_wood_obj(
    width: float = 100.0,
    depth: float = 60.0,
    height: float = 236.0,
    doors: int = 2,
    drawers_bottom: int = 0,
    hinge_side: str = "right",
) -> bytes:
    """Build an IKEA PAX wardrobe unit with light-wood fronts ('helle Holzfront') and matte-black round knob handles
    ('schwarze Knopfgriffe').

    Supports:
      - Doppelelement (100x60x236 cm, doors=2, drawers_bottom=0): 2 full-height light-wood doors + 2 black knobs.
      - Einfachelement (50x60x236 cm, doors=1, drawers_bottom=4): bottom 4 exterior light-wood drawers (each with a
        centered black round knob handle) + top 1 light-wood door (with black round knob handle).
    """
    b = ObjBuilder(
        f"IKEA PAX Light Wood Front ({width}x{depth}x{height} cm, doors={doors}, drawers={drawers_bottom})",
        uv_repeat_cm=110.0,
    )
    hx = width / 2.0
    hz = depth / 2.0

    front_t = 1.9
    z_corp_f = hz - front_t
    plinth_h = 7.0
    side_t = 1.8

    # 1. Light-wood corpus sides, top, bottom & recessed plinth (non-overlapping inner bounds -> zero Z-fighting on side walls!)
    b.add_box("pax_plinth", "tan", -hx + side_t, hx - side_t, 0.0, plinth_h, -hz, z_corp_f - 1.8)
    b.add_box("pax_corpus_back", "tan", -hx + side_t, hx - side_t, plinth_h, height - side_t, -hz, -hz + 1.8)
    b.add_box("pax_side_l", "tan", -hx, -hx + side_t, 0.0, height, -hz, z_corp_f)
    b.add_box("pax_side_r", "tan", hx - side_t, hx, 0.0, height, -hz, z_corp_f)
    b.add_box("pax_top_panel", "tan", -hx + side_t, hx - side_t, height - side_t, height, -hz, z_corp_f)
    b.add_box("pax_bot_panel", "tan", -hx + side_t, hx - side_t, plinth_h, plinth_h + side_t, -hz + 1.8, z_corp_f)
    b.add_box("pax_shadow_gap", "charcoal", -hx + side_t, hx - side_t, plinth_h + 0.2, height - 0.2, z_corp_f - 0.35, z_corp_f)

    def add_black_knob(tag: str, kx: float, ky: float) -> None:
        # IKEA BAGGANÄS round matte-black knob (Ø 2.2 cm disc head + Ø 1.0 cm stem projecting 2.4 cm from front face hz)
        b.add_cylinder_z(f"{tag}_stem", "black", kx, ky, 0.52, hz, hz + 1.4, n_sides=12)
        b.add_cylinder_z(f"{tag}_head", "black", kx, ky, 1.18, hz + 1.4, hz + 2.4, n_sides=16)

    if drawers_bottom > 0:
        # Bottom N exterior drawers (e.g. 4 stacked ~20 cm light-wood drawers: Y = 7.25 .. 87.25 cm) + 1 upper door
        dr_zone_y0 = plinth_h + 0.25
        dr_pitch = 20.0
        gap_y = 0.35
        for d_idx in range(drawers_bottom):
            dy0 = dr_zone_y0 + d_idx * dr_pitch
            dy1 = dy0 + dr_pitch - gap_y
            b.add_box(f"drawer_front_{d_idx + 1}", "tan", -hx + 0.20, hx - 0.20, dy0, dy1, z_corp_f, hz)
            add_black_knob(f"knob_dr_{d_idx + 1}", 0.0, 0.5 * (dy0 + dy1))

        # Upper single door above the 4 drawers (Y = 87.60 .. 235.75 cm)
        door_y0 = dr_zone_y0 + drawers_bottom * dr_pitch + 0.05
        door_y1 = height - 0.25
        b.add_box("upper_door_front", "tan", -hx + 0.20, hx - 0.20, door_y0, door_y1, z_corp_f, hz)
        kx_door = (hx - 4.2) if hinge_side.lower() == "left" else (-hx + 4.2)
        add_black_knob("knob_upper_door", kx_door, max(door_y0 + 14.0, 104.0))
    elif doors >= 2:
        gap_x = 0.22
        dy0, dy1 = plinth_h + 0.25, height - 0.25
        b.add_box("door_wood_l", "tan", -hx + 0.20, -gap_x, dy0, dy1, z_corp_f, hz)
        b.add_box("door_wood_r", "tan", gap_x, hx - 0.20, dy0, dy1, z_corp_f, hz)
        add_black_knob("knob_door_l", -3.8, 104.0)
        add_black_knob("knob_door_r", 3.8, 104.0)
    else:
        dy0, dy1 = plinth_h + 0.25, height - 0.25
        b.add_box("door_wood_s", "tan", -hx + 0.20, hx - 0.20, dy0, dy1, z_corp_f, hz)
        kx_door = (hx - 4.2) if hinge_side.lower() == "left" else (-hx + 4.2)
        add_black_knob("knob_door_s", kx_door, 104.0)

    return b.to_bytes()


def adapt_slim_black_pendant_obj(raw_base_obj: bytes, target_height_cm: float) -> bytes:
    """Adjust suspension cable length of island_pendant_slim_black_ccby.obj to target_height_cm while keeping
    both the bottom slim black shade (Y <= 34.0 cm) and ceiling canopy (top 3.3 cm) at exact 1:1 proportions.
    """
    txt = raw_base_obj.decode("ascii")
    out_lines: list[str] = []
    # Base model height is ~87.85 cm: shade & clear anchor sit in Y [0.0 .. 34.0], cable in [34.0 .. 84.6], canopy in [84.6 .. 87.85]
    base_h = 87.85
    shade_top = 33.8
    canopy_bot = 84.5
    th = max(45.0, float(target_height_cm))
    new_canopy_bot = th - (base_h - canopy_bot)

    for line in txt.splitlines():
        if line.startswith("v "):
            p = line.split()
            vx, vy, vz = float(p[1]), float(p[2]), float(p[3])
            if vy <= shade_top:
                ny = vy
            elif vy >= canopy_bot:
                ny = vy + (th - base_h)
            else:
                t = (vy - shade_top) / max(1e-3, canopy_bot - shade_top)
                ny = shade_top + t * (new_canopy_bot - shade_top)
            out_lines.append(f"v {vx:.4f} {ny:.4f} {vz:.4f}")
        else:
            out_lines.append(line)
    out_lines.append("")
    return "\n".join(out_lines).encode("ascii")


def build_loggia_raised_floor_obj(
    plan: dict[str, Any],
) -> tuple[bytes, float, float, float, float, float, float] | None:
    """Build 3D raised wooden decking floor slab ('Holzrost Loggia +10 cm hoeher') inside the Loggia (Terrasse).

    Raises the finished Loggia wooden floor level to `floor_elevation_cm` (default 10.0 cm above apartment parquet
    at Z = 0.0 cm), leaving a crisp 2.0 cm threshold step below `door_terrasse` (`elevation = 12.0 cm`).
    """
    terrasse = next((r for r in plan.get("rooms", []) if str(r.get("id", "")) == "room_terrasse"), None)
    if terrasse is None:
        return None
    floor_elev = float(terrasse.get("floor_elevation_cm", 10.0))
    if floor_elev <= 0.1:
        return None
    pts = [(float(p[0]), float(p[1])) for p in terrasse.get("points", [])]
    if len(pts) < 4:
        return None

    x_w = min(p[0] for p in pts)   # 104.0
    x_e = max(p[0] for p in pts)   # 313.2
    y_n = min(p[1] for p in pts)   # 745.3
    y_s = max(p[1] for p in pts)   # 968.0

    b = ObjBuilder(f"Loggia Holzrost Boden +{floor_elev:.1f} cm hoeher (Laerche)")
    # Dark timber substructure / shadow base (0 .. floor_elev - 2.4 cm) + 2.4 cm horizontal larch decking top
    sub_h = max(0.0, floor_elev - 2.4)
    if sub_h > 0.2:
        b.add_box("loggia_deck_substructure", "charcoal", x_w, x_e, 0.0, sub_h, y_n, y_s)
    b.add_box("loggia_deck_planks", "tan", x_w, x_e, sub_h, floor_elev, y_n, y_s)
    return _finalize_world_mesh(b)


def build_loggia_wood_cladding_obj(
    plan: dict[str, Any],
) -> tuple[bytes, float, float, float, float, float, float] | None:
    """Build 3D wooden wall & parapet cladding ('Terrassenwaende mit Holzverkleidung') inside the Loggia (Terrasse).

    Clads all four interior Loggia wall surfaces (West sloped wall, East sloped wall, North terrace-door wall with
    exact cutout around door_terrasse, and South parapet inner wall + wooden parapet/cheek coping caps) starting cleanly
    at the raised Loggia floor elevation (`floor_elevation_cm`, default +10.0 cm) without affecting adjacent interior rooms.
    """
    terrasse = next((r for r in plan.get("rooms", []) if str(r.get("id", "")) == "room_terrasse"), None)
    if terrasse is None:
        return None
    pts = [(float(p[0]), float(p[1])) for p in terrasse.get("points", [])]
    if len(pts) < 4:
        return None

    z_floor = max(0.0, float(terrasse.get("floor_elevation_cm", 10.0)))
    x_w = min(p[0] for p in pts)   # 30.0 (pushed-back inner West face aligned with Kitchen West wall!)
    x_e = max(p[0] for p in pts)   # 313.2 (inner East face of Loggia)
    y_n = min(p[1] for p in pts)   # 745.3 (inner North face of Loggia)
    y_s = max(p[1] for p in pts)   # 968.0 (inner South parapet face of Loggia)
    x_overhang = float(terrasse.get("roof_overhang_east_x_cm", 104.0))

    # Sloped Loggia side walls run from H=286.0 cm at y=737.8 down to H=110.0 cm parapet at y=983.0
    y_wall_n, h_wall_n = 737.8, 286.0
    y_wall_s, h_wall_s = 983.0, 110.0

    def z_loggia_top(yv: float) -> float:
        t = max(0.0, min(1.0, (yv - y_wall_n) / (y_wall_s - y_wall_n)))
        return h_wall_n + t * (h_wall_s - h_wall_n)

    door_t = next((d for d in plan.get("doors", []) if str(d.get("id", "")) == "door_terrasse"), None)
    dx_c = float(door_t["x"]) if door_t else 202.6
    dw_h = float(door_t["width"]) * 0.5 if door_t else 98.85
    d_z0 = float(door_t.get("elevation", 12.0)) if door_t else 12.0
    d_z1 = d_z0 + (float(door_t.get("height", 221.0)) if door_t else 221.0)
    dx0 = max(x_w, dx_c - dw_h - 0.5)
    dx1 = min(x_e, dx_c + dw_h + 0.5)

    cl_t = 1.2  # 1.2 cm solid larch wood cladding thickness
    b = ObjBuilder("Loggia Terrassenwaende mit Holzverkleidung (Laerche)")

    # 1. West Loggia wall cladding (x in [x_w .. x_w + cl_t], y in [y_n .. y_s], sloped top beneath roof overhang)
    _add_world_y_prism(
        b,
        "loggia_clad_west",
        "tan",
        x_w - 0.05,
        x_w + cl_t,
        y_n,
        y_s,
        z_floor,
        z_floor,
        z_loggia_top(y_n),
        z_loggia_top(y_s),
    )

    # 2. East Loggia wall cladding (x in [x_e - cl_t .. x_e + 0.05], y in [y_n .. y_s], sloped top)
    _add_world_y_prism(
        b,
        "loggia_clad_east",
        "tan",
        x_e - cl_t,
        x_e + 0.05,
        y_n,
        y_s,
        z_floor,
        z_floor,
        z_loggia_top(y_n),
        z_loggia_top(y_s),
    )

    # 3. South parapet inner wood cladding (y in [y_s - cl_t .. y_s + 0.05], H = z_floor .. 110 cm) + top wooden coping board
    b.add_box("loggia_clad_south", "tan", x_w + cl_t, x_e - cl_t, z_floor, h_wall_s, y_s - cl_t, y_s + 0.05)
    coping_x0 = max(x_w - 15.0, x_overhang - 0.5) if x_overhang > x_w + 5.0 else (x_w - 15.0)
    b.add_box("loggia_coping_south", "tan", coping_x0, x_e + 18.5, h_wall_s, h_wall_s + 2.0, y_s - cl_t - 0.8, y_wall_s + 15.0)

    # Sloped wooden coping cap along open East Loggia wing wall (West wall is covered by the sloped roof overhang!)
    if x_overhang <= x_w + 5.0:
        _add_world_y_prism(
            b,
            "loggia_coping_west",
            "tan",
            x_w - 15.2,
            x_w + cl_t + 0.6,
            y_wall_n,
            y_s,
            z_loggia_top(y_wall_n),
            z_loggia_top(y_s),
            z_loggia_top(y_wall_n) + 1.8,
            z_loggia_top(y_s) + 1.8,
        )
    _add_world_y_prism(
        b,
        "loggia_coping_east",
        "tan",
        x_e - cl_t - 0.6,
        x_e + 18.8,
        y_wall_n,
        y_s,
        z_loggia_top(y_wall_n),
        z_loggia_top(y_s),
        z_loggia_top(y_wall_n) + 1.8,
        z_loggia_top(y_s) + 1.8,
    )

    # 4. North Loggia wall wood cladding around door_terrasse (threshold strip, side piers, upper lintel fascia)
    zn_top = z_loggia_top(y_n)
    if d_z0 > z_floor + 0.2:
        b.add_box("loggia_clad_north_bot", "tan", x_w + cl_t, x_e - cl_t, z_floor, d_z0, y_n - 0.05, y_n + cl_t)
    if dx0 > x_w + cl_t + 0.3:
        b.add_box("loggia_clad_north_pier_w", "tan", x_w + cl_t, dx0, max(z_floor, d_z0), d_z1, y_n - 0.05, y_n + cl_t)
    if x_e - cl_t > dx1 + 0.3:
        b.add_box("loggia_clad_north_pier_e", "tan", dx1, x_e - cl_t, max(z_floor, d_z0), d_z1, y_n - 0.05, y_n + cl_t)
    if zn_top > d_z1 + 0.3:
        b.add_box("loggia_clad_north_lintel", "tan", x_w + cl_t, x_e - cl_t, d_z1, zn_top, y_n - 0.05, y_n + cl_t)

    return _finalize_world_mesh(b)


def build_loggia_roof_overhang_obj(
    plan: dict[str, Any],
) -> tuple[bytes, float, float, float, float, float, float] | None:
    """Build 3D sloped roof overhang ('Dachueberstand Loggia West', x = 30.0 .. 104.0 cm) over the recessed wooden bench.

    When the West Loggia wall is pushed back to the Kitchen West wall line (x = 30.0 cm), the main roof remains at its
    previous Loggia opening line (x = 104.0 cm) as a protective sloped overhang over the built-in wooden bench.
    Placed on `level_ceilings` so the horizontal larch wood soffit & copper verge fascia are visible in all 3D views.
    """
    terrasse = next((r for r in plan.get("rooms", []) if str(r.get("id", "")) == "room_terrasse"), None)
    if terrasse is None:
        return None
    pts = [(float(p[0]), float(p[1])) for p in terrasse.get("points", [])]
    if len(pts) < 4:
        return None
    x_w = min(p[0] for p in pts)  # 30.0
    y_n = min(p[1] for p in pts)  # 745.3
    y_s = max(p[1] for p in pts)  # 968.0
    x_over = float(terrasse.get("roof_overhang_east_x_cm", 104.0))
    if x_over <= x_w + 4.0:
        return None

    y_wall_n, h_wall_n = 737.8, 286.0
    y_wall_s, h_wall_s = 983.0, 110.0

    def z_soffit(yv: float) -> float:
        t = max(0.0, min(1.0, (yv - y_wall_n) / (y_wall_s - y_wall_n)))
        return h_wall_n + t * (h_wall_s - h_wall_n)

    b = ObjBuilder(f"Loggia Dachueberstand ueber Holzbank (x={x_w:.1f}..{x_over:.1f} cm)")
    soffit_t = 3.2
    roof_deck_t = 15.5
    fascia_w = 2.6

    zn_s = z_soffit(y_n)
    zs_s = z_soffit(y_s)
    # 1. Horizontal larch wood soffit ('tan' -> loggia_wood_cladding) visible from inside the Loggia & bench alcove
    _add_world_y_prism(
        b,
        "overhang_wood_soffit",
        "tan",
        x_w,
        x_over,
        y_n - 0.5,
        y_s + 0.5,
        zn_s - soffit_t,
        zs_s - soffit_t,
        zn_s,
        zs_s,
    )
    # 2. Structural roof overhang slab & copper standing-seam verge fascia ('bronze') along x = x_over
    _add_world_y_prism(
        b,
        "overhang_roof_slab",
        "redbrick",
        0.0,
        x_over - fascia_w,
        y_wall_n,
        y_wall_s + 15.0,
        z_soffit(y_wall_n),
        z_soffit(y_wall_s + 15.0),
        z_soffit(y_wall_n) + roof_deck_t,
        z_soffit(y_wall_s + 15.0) + roof_deck_t,
    )
    _add_world_y_prism(
        b,
        "overhang_copper_verge",
        "bronze",
        x_over - fascia_w,
        x_over + 0.8,
        y_wall_n,
        y_wall_s + 15.0,
        z_soffit(y_wall_n) - soffit_t - 0.8,
        z_soffit(y_wall_s + 15.0) - soffit_t - 0.8,
        z_soffit(y_wall_n) + roof_deck_t + 1.2,
        z_soffit(y_wall_s + 15.0) + roof_deck_t + 1.2,
    )
    # South eaves fascia closing the front of the overhang above the 110 cm South parapet
    b.add_box(
        "overhang_south_eaves",
        "bronze",
        0.0,
        x_over + 0.8,
        h_wall_s - 2.0,
        z_soffit(y_wall_s + 15.0) + roof_deck_t + 1.2,
        y_s + 0.4,
        y_wall_s + 15.2,
    )
    return _finalize_world_mesh(b)


def build_loggia_pergola_obj(
    plan: dict[str, Any],
) -> tuple[bytes, float, float, float, float, float, float] | None:
    """Build 3D matte DB 703 steel Pergola, outer U-shaped 40 mm guardrail ('Absturzsicherung'), 20 cm tensioned
    stainless steel cables, and climbing vine ('Schlingpflanze') over the open Loggia / Balkon (`room_terrasse`).

    Architectural specifications:
      - Rear attachment ('hinten unter dem Dachansatz befestigt'): anchored at y = 746.5 cm (North larch-clad apartment
        wall) at Z = 268.0..272.0 cm right below the 280.6 cm roof onset, clear above the 233.0 cm terrace door.
      - Front columns ('vorne auf schmalen Stahlstützen quadratisch, 40mm Kantenlänge, senkrecht links und rechts auf
        der Innenseite der Brüstung'): two vertical 4.0 x 4.0 cm square steel posts on the inner face of the South
        parapet (y in [962.8..966.8 cm]), left (East: x in [307.8..311.8 cm]) and right (West edge of open balcony
        beside the roof overhang: x in [105.2..109.2 cm]), rising from the +10 cm Loggia deck to Z = 272.0 cm.
      - Outer guardrail ('auf der Außenseite der Brüstung verläuft die Absturzsicherung, U-förmig 40mm Stahl, an den
        Stützen befestigt'): 4.0 x 4.0 cm U-shaped steel bar attached to both posts at Z = 124.0..128.0 cm (16 cm above
        the 112 cm wooden parapet coping), projecting across the parapet and running along the exterior face
        (y in [1001.5..1005.5 cm]).
      - Finish: all 40x40 mm steel components in matte DB 703 micaceous iron oxide ('DB703 Eisenglimmer matt').
      - Overhead trellis & greenery ('oben in der Loggia dünne Stahlseile 20cm Abstand, überwachsen mit Schlingpflanze'):
        tensioned thin stainless steel cables at exact 20.0 cm spacing (Z = 270.0 cm) overgrown with organic twining
        vine stems and ~680 natural 3D folded leaves & blossoms.
    """
    import random

    terrasse = next((r for r in plan.get("rooms", []) if str(r.get("id", "")) == "room_terrasse"), None)
    if terrasse is None:
        return None
    pts = [(float(p[0]), float(p[1])) for p in terrasse.get("points", [])]
    if len(pts) < 4:
        return None

    z_floor = max(0.0, float(terrasse.get("floor_elevation_cm", 10.0)))
    x_e = max(p[0] for p in pts)  # 313.2
    y_n = min(p[1] for p in pts)  # 745.3
    y_s = max(p[1] for p in pts)  # 968.0
    x_over = float(terrasse.get("roof_overhang_east_x_cm", 104.0))

    cl_t = 1.2
    y_rear = y_n + cl_t          # 746.5 (inner North wall face)
    y_par_in = y_s - cl_t        # 966.8 (inner South parapet face)
    y_par_out = 983.0 + 15.0     # 998.0 (outer South parapet masonry/coping face)

    st = 4.0  # 40 mm square steel edge length (4.0 cm)
    # Right (West) post next to roof overhang verge (104.8 cm) & Left (East) post next to East cladding (312.0 cm)
    xr0, xr1 = x_over + 1.2, x_over + 1.2 + st     # [105.2 .. 109.2]
    xl0, xl1 = x_e - cl_t - 0.2 - st, x_e - cl_t - 0.2  # [307.8 .. 311.8]
    yp0, yp1 = y_par_in - st, y_par_in             # [962.8 .. 966.8] (on inner side of parapet!)

    z_perg0, z_perg1 = 268.0, 272.0  # 40 mm top frame right under the 280.6 cm roof onset ('unter dem Dachansatz')
    z_guard0, z_guard1 = 124.0, 128.0  # 40 mm U-guardrail ('Absturzsicherung', 16 cm above 112 cm coping)
    yu_out0, yu_out1 = y_par_out + 3.5, y_par_out + 3.5 + st  # [1001.5 .. 1005.5] outside parapet!

    # Note: In world-mesh ObjBuilder (`_finalize_world_mesh`), ObjBuilder (x, y, z) = (x_world, z_world_up, y_world_plan)!
    b = ObjBuilder("Loggia Pergola DB703 matt (40mm Stahl), U-Absturzsicherung, 20cm Stahlseile & Schlingpflanze")

    # 1. Two vertical 40x40 mm square steel posts on the inner side of the parapet + base & parapet brackets
    for tag, x0, x1 in (("right", xr0, xr1), ("left", xl0, xl1)):
        b.add_box(f"db703_post_{tag}", "charcoal", x0, x1, z_floor, z_perg0, yp0, yp1)
        # Base mounting plate on +10 cm Loggia deck & mid-height parapet tie plate
        b.add_box(f"db703_base_{tag}", "charcoal", x0 - 1.4, x1 + 1.4, z_floor, z_floor + 0.6, yp0 - 1.4, yp1)
        b.add_box(f"db703_tie_{tag}", "charcoal", x0 - 1.0, x1 + 1.0, 94.0, 98.0, yp1 - 0.2, yp1 + 0.3)

    # 2. Horizontal 40x40 mm Pergola frame anchored under rear roof onset (y_rear) and supported on front posts
    # Left & right longitudinal side beams
    b.add_box("db703_beam_right", "charcoal", xr0, xr1, z_perg0, z_perg1, y_rear, yp1)
    b.add_box("db703_beam_left", "charcoal", xl0, xl1, z_perg0, z_perg1, y_rear, yp1)
    # Front crossbeam over the two vertical posts
    b.add_box("db703_beam_front", "charcoal", xr0, xl1, z_perg0, z_perg1, yp0, yp1)
    # Rear wall ledger beam ('hinten unter dem Dachansatz befestigt') + 3 wall anchor consoles
    b.add_box("db703_beam_rear", "charcoal", xr1, xl0, z_perg0, z_perg1, y_rear, y_rear + st)
    for wx_c in (0.5 * (xr0 + xr1), 0.5 * (xr1 + xl0), 0.5 * (xl0 + xl1)):
        b.add_box("db703_wall_shoe", "charcoal", wx_c - 3.6, wx_c + 3.6, z_perg0 - 1.8, z_perg1 + 1.8, y_rear - 0.1, y_rear + 0.8)

    # 3. U-shaped 40x40 mm DB 703 steel Absturzsicherung on the OUTSIDE of the parapet, attached to both posts!
    b.add_box("db703_uguard_arm_right", "charcoal", xr0, xr1, z_guard0, z_guard1, yp1, yu_out1)
    b.add_box("db703_uguard_arm_left", "charcoal", xl0, xl1, z_guard0, z_guard1, yp1, yu_out1)
    b.add_box("db703_uguard_front_outer", "charcoal", xr1, xl0, z_guard0, z_guard1, yu_out0, yu_out1)

    # 4. Thin tensioned stainless steel cables at exact 20.0 cm spacing ('oben in der Loggia dünne Stahlseile 20cm Abstand')
    z_cable = 0.5 * (z_perg0 + z_perg1)  # 270.0 cm
    cable_ys: list[float] = []
    yc_cur = y_rear + st + 16.0  # 766.5 -> 786.5 -> ... -> 946.5 (10 cables @ 20.0 cm!)
    while yc_cur <= yp0 - 12.0:
        cable_ys.append(yc_cur)
        # Main Ø 3.8 mm transverse tensioned stainless cable + end turnbuckle tensioners ('Spannhülsen')
        b.add_cylinder_x("steel_cable_trans", "silver", z_cable, yc_cur, 0.19, 0.19, xr1, xl0, n_sides=8)
        b.add_cylinder_x("steel_cable_turnbuckle", "silver", z_cable, yc_cur, 0.45, 0.45, xr1, xr1 + 3.2, n_sides=8)
        b.add_cylinder_x("steel_cable_turnbuckle", "silver", z_cable, yc_cur, 0.45, 0.45, xl0 - 3.2, xl0, n_sides=8)
        yc_cur += 20.0

    cable_xs: list[float] = []
    xc_cur = xr1 + 19.8  # 129.0 -> 149.0 -> ... -> 289.0 (9 longitudinal wires @ 20.0 cm!)
    while xc_cur <= xl0 - 14.0:
        cable_xs.append(xc_cur)
        b.add_cylinder_z("steel_cable_long", "silver", xc_cur, z_cable, 0.14, y_rear + st, yp0, n_sides=8)
        xc_cur += 20.0

    # 5. Climbing vine ('überwachsen mit einer Schlingpflanze'):
    #    Compact DB 703 corner planter box tucked beside the left post + organic twining woody stems & 3D folded foliage
    px0, px1 = xl1 - 28.0, xl1 - 0.5
    py0, py1 = yp0 - 28.5, yp0 - 0.5
    pz1 = z_floor + 30.0
    pw_t = 1.6
    b.add_box("db703_vine_planter_b", "charcoal", px0, px1, z_floor, z_floor + 2.0, py0, py1)
    b.add_box("db703_vine_planter_n", "charcoal", px0, px1, z_floor + 2.0, pz1, py0, py0 + pw_t)
    b.add_box("db703_vine_planter_s", "charcoal", px0, px1, z_floor + 2.0, pz1, py1 - pw_t, py1)
    b.add_box("db703_vine_planter_w", "charcoal", px0, px0 + pw_t, z_floor + 2.0, pz1, py0 + pw_t, py1 - pw_t)
    b.add_box("db703_vine_planter_e", "charcoal", px1 - pw_t, px1, z_floor + 2.0, pz1, py0 + pw_t, py1 - pw_t)
    b.add_box("vine_soil", "tan", px0 + pw_t, px1 - pw_t, pz1 - 3.5, pz1 - 1.5, py0 + pw_t, py1 - pw_t)

    rng = random.Random(20261230)

    def add_folded_leaf(
        lx: float,
        lz_up: float,
        ly_plan: float,
        yaw_r: float,
        pitch_r: float,
        roll_r: float,
        length_cm: float,
        width_cm: float,
        fresh: bool,
    ) -> None:
        """Add a single-sided 3D V-folded pointed-ovate botanical leaf (2 quads = 4 tris, zero coplanar z-fighting)."""
        # Local leaf axes: +L along midrib, +-W across blade, +N upward normal with 24-deg V-fold
        cy, sy = math.cos(yaw_r), math.sin(yaw_r)
        cp, sp = math.cos(pitch_r), math.sin(pitch_r)
        cr, sr = math.cos(roll_r), math.sin(roll_r)

        def to_world(u_l: float, v_w: float, h_n: float) -> int:
            # Roll around L
            vw1 = v_w * cr - h_n * sr
            hn1 = v_w * sr + h_n * cr
            # Pitch around W
            ul2 = u_l * cp - hn1 * sp
            hn2 = u_l * sp + hn1 * cp
            # Yaw in horizontal plane (X_world, Y_plan)
            wx = lx + ul2 * cy - vw1 * sy
            wy = ly_plan + ul2 * sy + vw1 * cy
            wz = lz_up + hn2
            return b.add_vert(wx, wz, wy)

        hw = 0.5 * width_cm
        dihedral = 0.22 * hw
        v_base = to_world(0.0, 0.0, 0.0)
        v_mid = to_world(0.46 * length_cm, 0.0, -0.06 * length_cm)
        v_tip = to_world(length_cm, 0.0, -0.22 * length_cm)
        v_l1 = to_world(0.32 * length_cm, -0.82 * hw, dihedral)
        v_l2 = to_world(0.68 * length_cm, -0.64 * hw, 0.7 * dihedral - 0.08 * length_cm)
        v_r1 = to_world(0.32 * length_cm, +0.82 * hw, dihedral)
        v_r2 = to_world(0.68 * length_cm, +0.64 * hw, 0.7 * dihedral - 0.08 * length_cm)

        grp = "vine_leaf_fresh" if fresh else "vine_leaf_dark"
        mtl = "navy_blue" if fresh else "dkblue"
        b.add_face(grp, mtl, v_base, v_mid, v_l2, v_l1)
        b.add_face(grp, mtl, v_mid, v_tip, v_l2)
        b.add_face(grp, mtl, v_base, v_r1, v_r2, v_mid)
        b.add_face(grp, mtl, v_mid, v_r2, v_tip)

    def add_blossom(bx: float, bz_up: float, by_plan: float) -> None:
        """Small 5-petal cream-white climbing jasmine/clematis blossom cluster."""
        vc = b.add_vert(bx, bz_up - 0.3, by_plan)
        for k in range(5):
            a0 = 2.0 * math.pi * k / 5.0 + rng.uniform(-0.1, 0.1)
            v1 = b.add_vert(bx + 1.5 * math.cos(a0 - 0.28), bz_up - 0.7, by_plan + 1.5 * math.sin(a0 - 0.28))
            v2 = b.add_vert(bx + 2.5 * math.cos(a0), bz_up - 1.1, by_plan + 2.5 * math.sin(a0))
            v3 = b.add_vert(bx + 1.5 * math.cos(a0 + 0.28), bz_up - 0.7, by_plan + 1.5 * math.sin(a0 + 0.28))
            b.add_face("vine_blossom", "bone", vc, v1, v2, v3)

    # 5a. Two braided climbing vine trunks spiraling up the left (East) 40x40 mm vertical steel post onto the Pergola
    px_post = 0.5 * (xl0 + xl1)
    py_post = 0.5 * (yp0 + yp1)
    for strand_idx, phase in enumerate((0.0, math.pi)):
        trunk_pts: list[tuple[float, float, float]] = []
        n_st = 28
        for i in range(n_st + 1):
            t = i / n_st
            zz = (pz1 - 2.0) + t * (z_cable - (pz1 - 2.0))
            ang = phase + t * 5.2 * math.pi
            rad = 3.1 if t > 0.08 else (5.5 - 30.0 * t)
            cx_p = (0.5 * (px0 + px1)) * (1.0 - min(1.0, t * 5.0)) + px_post * min(1.0, t * 5.0)
            cy_p = (0.5 * (py0 + py1)) * (1.0 - min(1.0, t * 5.0)) + py_post * min(1.0, t * 5.0)
            vx = min(x_e - cl_t - 0.8, cx_p + rad * math.cos(ang))
            vy = cy_p + rad * math.sin(ang)
            trunk_pts.append((vx, zz, vy))
            if i >= 4 and (i % 2 == 0 or t > 0.62):
                n_lv = 2 if t < 0.65 else 3
                for _ in range(n_lv):
                    lyaw = ang + rng.uniform(-1.1, 1.1)
                    lpitch = rng.uniform(0.15, 0.75)
                    lroll = rng.uniform(-0.55, 0.55)
                    add_folded_leaf(
                        vx + rng.uniform(-1.5, 1.5),
                        zz + rng.uniform(-2.0, 2.0),
                        vy + rng.uniform(-1.5, 1.5),
                        lyaw,
                        lpitch,
                        lroll,
                        rng.uniform(5.8, 8.8),
                        rng.uniform(3.4, 5.2),
                        fresh=(rng.random() < 0.38),
                    )
        b.add_swept_tube(f"vine_stem_trunk_{strand_idx}", "tan", trunk_pts, radius=0.68 - 0.14 * strand_idx, n_sides=7)

    # 5b. Overhead twining vine runners creeping across the 20 cm steel cables + trailing leafy tendrils!
    runner_specs = [
        # (start_x, start_y, end_x, end_y, amp_y, freq, radius, leaf_density)
        (xl0, 946.5, 118.0, 946.5, 4.5, 4.5, 0.48, 34),
        (xl0, 926.5, 114.0, 906.5, 8.0, 4.0, 0.46, 36),
        (296.0, 946.5, 255.0, 766.5, 9.5, 3.8, 0.45, 34),
        (285.0, 906.5, 126.0, 866.5, 11.0, 4.2, 0.42, 36),
        (270.0, 886.5, 132.0, 826.5, 10.0, 3.6, 0.40, 34),
        (252.0, 846.5, 122.0, 786.5, 9.0, 3.8, 0.36, 30),
        (225.0, 926.5, 168.0, 768.0, 10.5, 3.5, 0.38, 32),
        (195.0, 946.5, 118.0, 886.5, 7.5, 3.0, 0.35, 24),
    ]
    for r_idx, (sx, sy, ex, ey, amp, freq, r_stem, n_clusters) in enumerate(runner_specs):
        r_pts: list[tuple[float, float, float]] = []
        n_seg = 26
        dx, dy = ex - sx, ey - sy
        plen = max(1.0, math.hypot(dx, dy))
        nx_p, ny_p = -dy / plen, dx / plen
        for i in range(n_seg + 1):
            t = i / n_seg
            wave = amp * math.sin(t * freq * math.pi + r_idx * 0.9)
            zz = z_cable + 1.15 * math.cos(t * freq * 2.2 * math.pi + r_idx)
            px = max(xr1 + 2.0, min(xl0 - 2.0, sx + t * dx + wave * nx_p))
            py = max(y_rear + st + 3.0, min(yp0 - 2.0, sy + t * dy + wave * ny_p))
            r_pts.append((px, zz, py))
        b.add_swept_tube(f"vine_stem_runner_{r_idx}", "tan", r_pts, radius=r_stem, n_sides=6)

        # Populate rich 3D leaf clusters & occasional hanging tendrils along each overhead runner
        for c_i in range(n_clusters):
            tc = (c_i + rng.uniform(0.1, 0.9)) / n_clusters
            seg_f = tc * n_seg
            s0 = min(n_seg - 1, int(seg_f))
            frac = seg_f - s0
            bx = r_pts[s0][0] * (1.0 - frac) + r_pts[s0 + 1][0] * frac
            bz = r_pts[s0][1] * (1.0 - frac) + r_pts[s0 + 1][1] * frac
            by = r_pts[s0][2] * (1.0 - frac) + r_pts[s0 + 1][2] * frac

            for _ in range(2):
                add_folded_leaf(
                    bx + rng.uniform(-5.5, 5.5),
                    bz + rng.uniform(-2.8, 2.4),
                    by + rng.uniform(-5.5, 5.5),
                    rng.uniform(0.0, 2.0 * math.pi),
                    rng.uniform(-0.25, 0.65),
                    rng.uniform(-0.60, 0.60),
                    rng.uniform(6.2, 9.8),
                    rng.uniform(3.8, 5.8),
                    fresh=(rng.random() < 0.44),
                )
            if rng.random() < 0.16:
                add_blossom(bx + rng.uniform(-3.5, 3.5), bz - rng.uniform(0.8, 2.5), by + rng.uniform(-3.5, 3.5))

            # Hanging trailing vine shoots ('herabhängende Ranken', 9..19 cm below the cables)
            if c_i % 5 == 2:
                drop_h = rng.uniform(9.5, 18.5)
                t_pts = [
                    (bx, bz - 0.3, by),
                    (bx + rng.uniform(-2.2, 2.2), bz - 0.5 * drop_h, by + rng.uniform(-2.2, 2.2)),
                    (bx + rng.uniform(-3.5, 3.5), bz - drop_h, by + rng.uniform(-3.5, 3.5)),
                ]
                b.add_swept_tube(f"vine_stem_tendril_{r_idx}_{c_i}", "tan", t_pts, radius=0.18, n_sides=5)
                for tp_idx, (tx, tz, ty) in enumerate(t_pts[1:]):
                    for _ in range(2):
                        add_folded_leaf(
                            tx + rng.uniform(-1.8, 1.8),
                            tz + rng.uniform(-1.2, 1.5),
                            ty + rng.uniform(-1.8, 1.8),
                            rng.uniform(0.0, 2.0 * math.pi),
                            rng.uniform(0.35, 0.95),
                            rng.uniform(-0.5, 0.5),
                            rng.uniform(5.2, 7.6),
                            rng.uniform(3.2, 4.6),
                            fresh=(tp_idx == 1 or rng.random() < 0.6),
                        )

    return _finalize_world_mesh(b)


def build_loggia_holzbank_obj(
    width: float = 220.3,
    depth: float = 72.8,
    height: float = 82.0,
    seat_height: float = 45.0,
) -> bytes:
    """Build built-in oiled larch wooden bench ('Holzbank Loggia') filling the recessed overhang alcove.

    Local OBJ convention (at angle_deg = 270 on West Loggia wall):
      - X in [-width/2 .. +width/2]: longitudinal span along the West wall (North-South, ~220.3 cm)
      - Y in [0 .. height]: height above raised +10 cm Loggia floor (seat at Y = 45.0 cm, backrest top at Y = 82.0 cm)
      - Z in [-depth/2 .. +depth/2]: -Z against West wood-clad wall (x=31.2), +Z facing East into Loggia (x=104.0)
    """
    b = ObjBuilder(f"Eingebaute Loggia-Holzbank Laerche ({width:.1f}x{depth:.1f}x{height:.1f} cm)")
    hx = width / 2.0
    hz = depth / 2.0

    plank_t = 3.8
    apron_z = hz - 3.2  # 3.2 cm floating shadow nose overhang at front edge

    # 1. Recessed dark substructure frame + horizontal larch front apron slats ('wie Boden/Wand waagrecht')
    b.add_box("bench_subframe", "charcoal", -hx + 1.5, hx - 1.5, 0.0, seat_height - plank_t, -hz + 0.5, apron_z - 1.4)
    n_apron_rows = 3
    apron_h = seat_height - plank_t - 1.2  # leave 1.2 cm shadow gap above Loggia deck
    row_step = apron_h / n_apron_rows
    for r_idx in range(n_apron_rows):
        ay0 = 1.2 + r_idx * row_step + 0.3
        ay1 = 1.2 + (r_idx + 1) * row_step - 0.3
        b.add_box(f"bench_apron_{r_idx}", "tan", -hx + 0.2, hx - 0.2, ay0, ay1, apron_z - 1.4, apron_z)

    # 2. Longitudinal solid larch bench seat planks (6 slats across 72.8 cm depth with crisp 0.75 cm shadow grooves)
    n_seat_slats = 6
    gap_z = 0.75
    slat_d = (depth - (n_seat_slats - 1) * gap_z) / n_seat_slats
    for s_idx in range(n_seat_slats):
        sz0 = -hz + s_idx * (slat_d + gap_z)
        sz1 = sz0 + slat_d
        b.add_box(f"bench_seat_slat_{s_idx}", "tan", -hx, hx, seat_height - plank_t, seat_height, sz0, sz1)

    # Front rounded/chamfered bullnose trim strip along +hz
    b.add_box("bench_front_nose", "tan", -hx, hx, seat_height - plank_t - 1.8, seat_height - plank_t, hz - 2.4, hz)

    # 3. Ergonomic slightly reclined 2-slat larch backrest along rear wall (-hz .. -hz + 7.5 cm, Y = 45 .. 82 cm)
    if height > seat_height + 12.0:
        for bx_post in (-hx + 18.0, -hx * 0.33, hx * 0.33, hx - 18.0):
            b.add_z_slanted_prism(
                "backrest_post",
                "charcoal",
                bx_post - 1.6,
                bx_post + 1.6,
                seat_height,
                height - 1.5,
                -hz + 3.2,
                -hz + 5.8,
                -hz + 0.4,
                -hz + 3.0,
            )
        for b_idx, (by0, by1, bz_f0, bz_f1) in enumerate(
            (
                (seat_height + 6.5, seat_height + 20.5, -hz + 5.2, -hz + 4.1),
                (seat_height + 22.5, height, -hz + 3.9, -hz + 2.6),
            )
        ):
            b.add_z_slanted_prism(
                f"backrest_slat_{b_idx}",
                "tan",
                -hx + 0.3,
                hx - 0.3,
                by0,
                by1,
                bz_f0 - 2.2,
                bz_f0,
                bz_f1 - 2.2,
                bz_f1,
            )

    return b.to_bytes()


def build_gruenderzeit_wardrobe_obj(
    width: float = 152.0,
    depth: float = 62.0,
    height: float = 212.0,
) -> bytes:
    """Build the antique Gruenderzeit 2-door wooden wardrobe estimated from plans/schrank.jpg & plans/schrank2.jpg.

    Photogrammetric proportions (calibrated against 180 cm uplighter standing beside it in schrank1/2.jpg):
      - Overall dimensions (over crown cornice): W = 152.0 cm, D = 62.0 cm, H = 212.0 cm
      - Main corpus: W_c = 138.0 cm (7.0 cm cornice overhang left & right), D_c = 55.0 cm (flat rear -hz against wall,
        7.0 cm front cornice overhang to +hz)
      - Turned bun feet (front) + block feet (rear): Y = 0 .. 6.2 cm
      - Profiled stepped plinth with fluted end blocks: Y = 6.2 .. 19.2 cm
      - Fluted left/right pilasters topped by carved scroll corbel capitals + fluted center astragal: Y = 19.2 .. 194.0 cm
      - Two hinged doors, each with 2 recessed fielded panels (lower square panel + tall upper rectangular panel),
        exposed iron barrel hinges ('Fitschenbaender') & antique keyhole escutcheon ('Schluesselschild') on right door
      - 5-stepped projecting Gruenderzeit crown cornice ('Kranzgesims') with corner blocks: Y = 194.0 .. 212.0 cm.
    """
    b = ObjBuilder(
        f"Antiker Gruenderzeit-Kleiderschrank ({width}x{depth}x{height} cm, plans/schrank.jpg)",
        uv_repeat_cm=80.0,
    )
    hx = width / 2.0
    hz = depth / 2.0

    over_x = min(7.0, width * 0.05)
    over_z = min(7.0, depth * 0.12)
    hx_c = hx - over_x           # 69.0 cm (138.0 cm corpus width)
    z_back = -hz                 # -31.0 cm (flat back flush against East wall!)
    z_corp_f = hz - over_z       # +24.0 cm (55.0 cm corpus depth)

    y_feet1 = 6.2
    y_plinth1 = 19.2
    y_corp1 = height - 18.0      # 194.0 cm

    # 1. Turned front bun feet ('Kugelfuesse') & rear timber block feet (Y = 0 .. 6.2 cm)
    for sx in (-1.0, 1.0):
        fx_c = sx * (hx_c - 7.5)
        fz_c = z_corp_f - 5.5
        b.add_cylinder_y("bun_foot_low", "sand_stone", fx_c, fz_c, 3.4, 5.6, 0.0, 2.8, n_sides=14)
        b.add_cylinder_y("bun_foot_hi", "sand_stone", fx_c, fz_c, 5.6, 4.4, 2.8, y_feet1, n_sides=14)
        # Rear block foot visible in schrank2.jpg
        rx0 = -hx_c + 1.5 if sx < 0 else hx_c - 9.5
        b.add_box("rear_block_foot", "sand_stone", rx0, rx0 + 8.0, 0.0, y_feet1, z_back + 1.0, z_back + 9.5)

    # 2. Projecting stepped plinth ('Sockel', Y = 6.2 .. 19.2 cm) with fluted corner blocks
    px = hx_c + 2.6
    pz_f = z_corp_f + 2.8
    b.add_box("plinth_lower", "white", -px, px, y_feet1, y_feet1 + 8.8, z_back, pz_f)
    b.add_box("plinth_step1", "bone", -px + 0.8, px - 0.8, y_feet1 + 8.8, y_feet1 + 11.0, z_back, pz_f - 0.9)
    b.add_box("plinth_step2", "white", -hx_c - 0.8, hx_c + 0.8, y_feet1 + 11.0, y_plinth1, z_back, z_corp_f + 0.9)
    # Fluted plinth end blocks under left & right pilasters (matching schrank.jpg bottom corners)
    for sx in (-1.0, 1.0):
        bx_mid = sx * (hx_c - 4.8)
        for fi in (-1, 0, 1):
            gx = bx_mid + fi * 1.9
            b.add_box("plinth_flute", "sand_stone", gx - 0.45, gx + 0.45, y_feet1 + 8.6, y_plinth1 - 0.3, pz_f - 1.1, pz_f + 0.15)

    # 3. Main Corpus Carcass (Y = 19.2 .. 194.0 cm) with non-overlapping framed side panels (zero Z-fighting, matching schrank2.jpg)
    door_t = 2.0
    z_door_b = z_corp_f - door_t
    side_recess = 0.55
    b.add_box("corpus_body", "white", -hx_c + side_recess, hx_c - side_recess, y_plinth1, y_corp1, z_back, z_door_b)
    for sx in (-1.0, 1.0):
        xa_s = -hx_c if sx < 0 else (hx_c - side_recess)
        xb_s = xa_s + side_recess
        zf_stile = 6.5
        zb_stile = 6.5
        # Perimeter stiles & rails around recessed side panel (matching schrank2.jpg side construction)
        b.add_box("side_stile_back", "white", xa_s, xb_s, y_plinth1, y_corp1, z_back, z_back + zb_stile)
        b.add_box("side_stile_front", "white", xa_s, xb_s, y_plinth1, y_corp1, z_door_b - zf_stile, z_door_b)
        b.add_box("side_rail_bot", "white", xa_s, xb_s, y_plinth1, y_plinth1 + 9.5, z_back + zb_stile, z_door_b - zf_stile)
        b.add_box("side_rail_mid", "white", xa_s, xb_s, y_plinth1 + 52.0, y_plinth1 + 61.5, z_back + zb_stile, z_door_b - zf_stile)
        b.add_box("side_rail_top", "white", xa_s, xb_s, y_corp1 - 10.5, y_corp1, z_back + zb_stile, z_door_b - zf_stile)

    # 4. Left & Right Fluted Pilasters ('kannelierte Lisenen') + Carved Corbel Capitals ('Konsolenkapitelle')
    pil_w = 9.6
    y_corbel0 = y_corp1 - 18.5
    for sx in (-1.0, 1.0):
        px0 = -hx_c if sx < 0 else (hx_c - pil_w)
        px1 = px0 + pil_w
        b.add_box("pilaster_stile", "white", px0, px1, y_plinth1, y_corp1, z_door_b, z_corp_f + 0.4)
        # 4 vertical carved flutes along each outer pilaster
        p_mid = 0.5 * (px0 + px1)
        for fk in (-1.5, -0.5, 0.5, 1.5):
            fx = p_mid + fk * 1.75
            b.add_box("pilaster_rib", "bone", fx - 0.35, fx + 0.35, y_plinth1 + 2.5, y_corbel0 - 1.5, z_corp_f + 0.4, z_corp_f + 0.95)
        # Stepped carved scroll corbel capital (Y = y_corbel0 .. y_corp1) projecting forward beneath cornice
        cx0, cx1 = px0 + 0.7, px1 - 0.7
        b.add_box("corbel_base_shield", "bone", cx0 + 0.8, cx1 - 0.8, y_corbel0 - 1.2, y_corbel0 + 2.5, z_corp_f + 0.4, z_corp_f + 1.5)
        b.add_z_slanted_prism(
            "corbel_scroll_low",
            "bone",
            cx0 + 0.4,
            cx1 - 0.4,
            y_corbel0 + 2.5,
            y_corbel0 + 11.5,
            z_corp_f + 0.4,
            z_corp_f + 1.8,
            z_corp_f + 0.4,
            z_corp_f + 3.6,
        )
        b.add_box("corbel_cap", "white", cx0, cx1, y_corbel0 + 11.5, y_corp1, z_corp_f + 0.4, z_corp_f + 4.0)
        for fk in (-1.0, 0.0, 1.0):
            fx = p_mid + fk * 1.8
            b.add_box("corbel_flute", "sand_stone", fx - 0.32, fx + 0.32, y_corbel0 + 3.2, y_corbel0 + 11.2, z_corp_f + 1.8, z_corp_f + 3.75)

    # Top frieze band between corbels above doors
    b.add_box("top_door_rail", "white", -hx_c + pil_w, hx_c - pil_w, y_corp1 - 3.2, y_corp1, z_door_b, z_corp_f + 0.3)
    b.add_box("bot_door_threshold", "white", -hx_c + pil_w, hx_c - pil_w, y_plinth1, y_plinth1 + 1.8, z_door_b, z_corp_f + 0.2)

    # 5. Two Hinged Coffered Doors ('2 Kassettentueren', each with lower square + tall upper fielded panel)
    dy0 = y_plinth1 + 2.0
    dy1 = y_corp1 - 3.4
    astragal_hw = 2.6

    def add_antique_door(tag: str, dx0: float, dx1: float, is_right: bool) -> None:
        stile_out = 8.2
        stile_in = 8.6
        rail_bot = 9.5
        rail_mid = 11.5
        rail_top = 8.8
        sx_l = dx0 + (stile_in if is_right else stile_out)
        sx_r = dx1 - (stile_out if is_right else stile_in)

        # Outer door stiles & horizontal rails
        b.add_box(f"{tag}_stile_l", "white", dx0, sx_l, dy0, dy1, z_door_b, z_corp_f)
        b.add_box(f"{tag}_stile_r", "white", sx_r, dx1, dy0, dy1, z_door_b, z_corp_f)
        py_low0 = dy0 + rail_bot
        py_low1 = py_low0 + 41.0
        py_hi0 = py_low1 + rail_mid
        py_hi1 = dy1 - rail_top
        b.add_box(f"{tag}_rail_bot", "white", sx_l, sx_r, dy0, py_low0, z_door_b, z_corp_f)
        b.add_box(f"{tag}_rail_mid", "white", sx_l, sx_r, py_low1, py_hi0, z_door_b, z_corp_f)
        b.add_box(f"{tag}_rail_top", "white", sx_l, sx_r, py_hi1, dy1, z_door_b, z_corp_f)

        # Lower square & upper tall recessed bevel-molded fielded panels ('Kassettenfuellungen')
        mw = 1.8
        bw = 2.4
        for p_name, ay0, ay1 in (("low", py_low0, py_low1), ("hi", py_hi0, py_hi1)):
            # Outer recessed cove molding frame
            b.add_box(f"{tag}_mold_{p_name}_b", "sand_stone", sx_l, sx_r, ay0, ay0 + mw, z_door_b, z_corp_f - 0.55)
            b.add_box(f"{tag}_mold_{p_name}_t", "sand_stone", sx_l, sx_r, ay1 - mw, ay1, z_door_b, z_corp_f - 0.55)
            b.add_box(f"{tag}_mold_{p_name}_l", "sand_stone", sx_l, sx_l + mw, ay0 + mw, ay1 - mw, z_door_b, z_corp_f - 0.55)
            b.add_box(f"{tag}_mold_{p_name}_r", "sand_stone", sx_r - mw, sx_r, ay0 + mw, ay1 - mw, z_door_b, z_corp_f - 0.55)
            # Inner raised fielded panel ('abgeplattete Fuellung')
            b.add_box(
                f"{tag}_field_base_{p_name}",
                "bone",
                sx_l + mw,
                sx_r - mw,
                ay0 + mw,
                ay1 - mw,
                z_door_b,
                z_corp_f - 0.95,
            )
            b.add_box(
                f"{tag}_field_center_{p_name}",
                "white",
                sx_l + mw + bw,
                sx_r - mw - bw,
                ay0 + mw + bw,
                ay1 - mw - bw,
                z_door_b,
                z_corp_f - 0.35,
            )

        # Exposed antique iron barrel hinges ('Fitschenbaender') at outer edge
        hx_hinge = dx1 + 0.1 if is_right else dx0 - 0.1
        for hy_c in (dy0 + 23.0, dy1 - 28.0):
            b.add_cylinder_y(f"{tag}_hinge", "charcoal", hx_hinge, z_corp_f + 0.35, 0.42, 0.42, hy_c - 4.0, hy_c + 4.0, n_sides=8)

    door_x_in = hx_c - pil_w - 0.25
    add_antique_door("door_l", -door_x_in, -0.25, is_right=False)
    add_antique_door("door_r", 0.25, door_x_in, is_right=True)

    # Fluted central meeting stile / astragal ('kannelierte Schlagleiste') + antique keyhole escutcheon on right door
    b.add_box("center_astragal", "white", -astragal_hw, astragal_hw, dy0 - 0.3, dy1 + 0.3, z_corp_f, z_corp_f + 1.05)
    for fk in (-1.0, 0.0, 1.0):
        fx = fk * 1.35
        b.add_box("astragal_flute", "bone", fx - 0.28, fx + 0.28, dy0 + 1.0, dy1 - 1.0, z_corp_f + 1.05, z_corp_f + 1.45)

    # Ornate dark-brass / iron keyhole escutcheon ('Schluesselschild') on right door at Y = 101 .. 113 cm (per schrank.jpg)
    kx = 6.2
    ky = 107.0
    b.add_box("escutcheon_body", "charcoal", kx - 1.1, kx + 1.1, ky - 3.6, ky + 3.6, z_corp_f, z_corp_f + 0.45)
    b.add_box("escutcheon_finial_t", "charcoal", kx - 0.55, kx + 0.55, ky + 3.6, ky + 5.6, z_corp_f, z_corp_f + 0.40)
    b.add_box("escutcheon_finial_b", "charcoal", kx - 0.55, kx + 0.55, ky - 5.6, ky - 3.6, z_corp_f, z_corp_f + 0.40)

    # 6. Multi-Stepped Gruenderzeit Crown Cornice ('Kranzgesims', Y = 194.0 .. 212.0 cm, flaring out to full 152 x 62 cm)
    # Rear stays flush at z_back (-hz) so wardrobe stands flush against wall!
    tiers = (
        ("cornice_frieze", "bone", hx_c + 1.2, z_corp_f + 1.4, y_corp1, y_corp1 + 3.6),
        ("cornice_dentil", "sand_stone", hx_c + 2.6, z_corp_f + 2.8, y_corp1 + 3.6, y_corp1 + 6.4),
        ("cornice_ove", "bone", hx_c + 4.4, z_corp_f + 4.5, y_corp1 + 6.4, y_corp1 + 10.4),
        ("cornice_cyma", "white", hx - 1.2, hz - 1.2, y_corp1 + 10.4, y_corp1 + 15.0),
        ("cornice_crown", "white", hx, hz, y_corp1 + 15.0, height),
    )
    for t_name, t_mtl, tx, tz_f, ty0, ty1 in tiers:
        b.add_box(t_name, t_mtl, -tx, tx, ty0, ty1, z_back, tz_f)

    # Faceted diamond corner blocks ('Eckwuerfel') above pilasters on lower cornice frieze (visible in schrank.jpg)
    for sx in (-1.0, 1.0):
        px0 = -hx_c - 0.4 if sx < 0 else (hx_c - pil_w + 0.4)
        px1 = px0 + pil_w
        b.add_box("cornice_corner_block", "white", px0, px1, y_corp1 + 0.4, y_corp1 + 6.8, z_corp_f + 1.4, z_corp_f + 4.2)
        pm = 0.5 * (px0 + px1)
        b.add_box("cornice_diamond", "bone", pm - 2.2, pm + 2.2, y_corp1 + 1.8, y_corp1 + 5.4, z_corp_f + 4.2, z_corp_f + 4.8)

    return b.to_bytes()


def build_wc_abkofferung_obj(
    x_west: float,
    x_east: float,
    y_front: float,
    y_back: float,
    height: float = 110.0,
) -> tuple[bytes, float, float, float, float, float, float] | None:
    """Build 110 cm high WC pre-wall box-out ('Abkofferung WC') clad on front & top with Skygres Bianco
    7.5x15x1 cm matte vertical stoneware tiles ('sand_stone', 90x60 cm world-aligned UV repeat).
    """
    xa, xb = min(x_west, x_east), max(x_west, x_east)
    ya, yb = min(y_front, y_back), max(y_front, y_back)
    if xb <= xa + 1.0 or yb <= ya + 1.0 or height <= 5.0:
        return None

    b = ObjBuilder(f"WC Abkofferung H={height} cm ({xa}..{xb}, {ya}..{yb}) mit Skygres Bianco 7,5x15 cm Fliesen")
    tile_t = 1.0
    b.add_box("wc_vorwand_core", "white", xa, xb, 0.0, height - tile_t, ya + tile_t, yb)
    b.add_uv_box("wc_vorwand_tile_front", "sand_stone", xa, xb, 0.0, height - 0.22, ya, ya + tile_t, 90.0, 60.0)
    b.add_uv_box("wc_vorwand_tile_top", "sand_stone", xa, xb, height - tile_t, height, ya + 0.22, yb, 90.0, 60.0)
    b.add_box("wc_vorwand_edge_trim", "silver", xa, xb, height - 0.24, height, ya, ya + 0.24)
    return _finalize_world_mesh(b)


def build_wc_tile_splashback_obj(
    width: float = 90.0,
    depth: float = 1.0,
    height: float = 120.0,
) -> bytes:
    """Build Skygres Bianco Matte Wand 7.5x15x1 cm tiled wall zone around the 50 cm WC washbasin
    with exact 90.0 x 60.0 cm anisotropic planar UVs.
    """
    b = ObjBuilder(f"WC Waschtisch Skygres Bianco 7,5x15 cm ({width}x{depth}x{height} cm)")
    hx = width / 2.0
    hz = depth / 2.0
    trim = 0.22
    b.add_uv_box("wc_basin_tiles", "sand_stone", -hx + trim, hx - trim, 0.0, height - trim, -hz, hz, 90.0, 60.0)
    b.add_box("tile_trim_top", "silver", -hx, hx, height - trim, height, -hz, hz)
    b.add_box("tile_trim_l", "silver", -hx, -hx + trim, 0.0, height - trim, -hz, hz)
    b.add_box("tile_trim_r", "silver", hx - trim, hx, 0.0, height - trim, -hz, hz)
    return b.to_bytes()


def build_parquet_baseboards_berlin_obj(
    plan: dict[str, Any],
    height_cm: float = 8.0,
    depth_cm: float = 1.8,
) -> tuple[bytes, float, float, float, float, float, float] | None:
    """Build 8.0 cm high white historic 'Modell Berlin' ('Berliner Profil') skirting boards / baseboards
    around all parquet-floored rooms, with exact mitered corners and clean cutouts for all doors and
    floor-standing built-in cabinetry.
    """
    roof_cfg = plan.get("roof_geometry", {})
    ridge_y = float(roof_cfg.get("ridge_y", 513.0))
    apex = float(roof_cfg.get("apex_theoretical_cm", 470.5))
    main_tan = float(roof_cfg.get("main_slope_tan", 0.85))
    qg_side = str(roof_cfg.get("quergiebel_side", "north")).lower()
    qg_gx0 = float(roof_cfg.get("quergiebel_gaube_x_min", 120.0))
    qg_gx1 = float(roof_cfg.get("quergiebel_gaube_x_max", 671.0))
    qg_knee_h = float(roof_cfg.get("quergiebel_side_kneewall_cm", 80.0))
    y_qg_knee = (
        round(ridge_y - (apex - qg_knee_h) / main_tan, 3)
        if qg_side == "north"
        else round(ridge_y + (apex - qg_knee_h) / main_tan, 3)
    )

    # Collect all doors: (x, y, orient, half_cut_width, max_perp_dist)
    door_cuts: list[tuple[float, float, str, float, float]] = []
    for d in plan.get("doors", []):
        dx, dy = float(d["x"]), float(d["y"])
        orient = str(d.get("wall_orientation", "horizontal")).lower()
        d_kind = str(d.get("kind", "interior_door"))
        w_th = float(d.get("wall_thickness", 15.0))
        if d_kind in ("interior_door", "front_door"):
            # Butt flush into outer edge of 15.2 cm Gruenderzeit door plinth blocks ('Sockelstuecke')
            tot_w = float(d["width"]) + 4.0
            ratio = (49.8 / 52.0) if d_kind == "front_door" else (44.8 / 47.0)
            hw_cut = 0.5 * tot_w * ratio
        else:
            hw_cut = 0.5 * float(d["width"]) + 0.5
        door_cuts.append((dx, dy, orient, hw_cut, 0.5 * w_th + 7.5))

    # Collect floor-standing flush built-in cabinetry footprints: (xmin, xmax, ymin, ymax)
    builtin_boxes: list[tuple[float, float, float, float]] = []
    all_fx: list[dict[str, Any]] = list(plan.get("fixtures", []) or [])
    for grp in plan.get("furniture_groups", []) or []:
        all_fx.extend(grp.get("items", []) or [])
    builtin_prefixes = ("kitchen_tall_", "kitchen_base_", "kitchen_sloped_", "builtin_bookcase", "ikea_pax_", "radiator_step")
    for fx in all_fx:
        fk = str(fx.get("kind", ""))
        if not fk.startswith(builtin_prefixes):
            continue
        if float(fx.get("elevation", 0.0)) > 1.5:
            continue
        fx_x, fx_y = float(fx.get("body_x", fx["x"])), float(fx.get("body_y", fx["y"]))
        fw = float(fx["width"])
        fd = float(fx.get("body_depth", fx.get("depth", 60.0)))
        ang_rad = math.radians(float(fx.get("angle_deg", 0.0)))
        ca, sa = abs(math.cos(ang_rad)), abs(math.sin(ang_rad))
        hx_w = 0.5 * (fw * ca + fd * sa)
        hy_w = 0.5 * (fw * sa + fd * ca)
        builtin_boxes.append((fx_x - hx_w, fx_x + hx_w, fx_y - hy_w, fx_y + hy_w))

    # 10-point authentic 80 x 18 mm 'Modell Berlin' (Berliner Profil) cross-section: (z_height_cm, d_inward_cm)
    prof: list[tuple[float, float]] = [
        (0.00, 0.00),                     # 0: wall-floor corner
        (0.00, depth_cm),                 # 1: front toe on parquet
        (height_cm * 0.575, depth_cm),    # 2: straight lower plinth top (4.60 cm)
        (height_cm * 0.640, depth_cm * 0.93),  # 3: lower ogee shoulder (5.12 cm)
        (height_cm * 0.725, depth_cm * 0.65),  # 4: Berliner concave cove ('Hohlkehle', 5.80 cm)
        (height_cm * 0.805, depth_cm * 0.62),  # 5: cove neck (6.44 cm)
        (height_cm * 0.865, depth_cm * 0.71),  # 6: classic upper Berliner round bead ('Rundstab', 6.92 cm)
        (height_cm * 0.930, depth_cm * 0.64),  # 7: bead upper shoulder (7.44 cm)
        (height_cm * 0.978, depth_cm * 0.38),  # 8: rounded top nose (7.82 cm)
        (height_cm, 0.00),                # 9: flush top against plaster wall (8.00 cm)
    ]
    # Segment material per profile edge k -> k+1 (subtle 'bone' shading inside concave cove highlights Berliner wave)
    seg_mtls = ["white", "white", "white", "bone", "bone", "white", "white", "white", "white", "white"]

    b = ObjBuilder(f"Weisse Randleisten Modell Berlin / Berliner Profil (H={height_cm} cm, T={depth_cm} cm)")

    for r in plan.get("rooms", []):
        fmat = str(r.get("floor_material", "")).lower()
        if "parkett" not in fmat:
            continue
        raw_pts = [(float(p[0]), float(p[1])) for p in r.get("points", [])]
        if len(raw_pts) < 3:
            continue

        # In Wohnen/Essen/Kochen, step the North baseboard perimeter around the visible 80 cm lateral kneewalls
        if str(r.get("ceiling_mode", "")).lower() == "sloped_with_quergiebel" and qg_side == "north":
            adj_pts: list[tuple[float, float]] = []
            for px, py in raw_pts:
                if abs(px - 30.0) < 0.5 and abs(py - 30.0) < 0.5:
                    adj_pts.extend(
                        [
                            (30.0, y_qg_knee),
                            (qg_gx0, y_qg_knee),
                            (qg_gx0, 30.0),
                        ]
                    )
                elif abs(px - 791.0) < 0.5 and abs(py - 30.0) < 0.5:
                    adj_pts.extend(
                        [
                            (qg_gx1, 30.0),
                            (qg_gx1, y_qg_knee),
                            (791.0, y_qg_knee),
                        ]
                    )
                else:
                    adj_pts.append((px, py))
            raw_pts = adj_pts

        # 1. Remove micro-steps (<0.5 cm) and merge collinear consecutive edges
        dedup: list[tuple[float, float]] = []
        for pt in raw_pts:
            if not dedup or math.hypot(pt[0] - dedup[-1][0], pt[1] - dedup[-1][1]) >= 0.5:
                dedup.append(pt)
        if len(dedup) >= 2 and math.hypot(dedup[0][0] - dedup[-1][0], dedup[0][1] - dedup[-1][1]) < 0.5:
            dedup.pop()
        if len(dedup) < 3:
            continue

        clean_poly: list[tuple[float, float]] = []
        m_len = len(dedup)
        for i in range(m_len):
            p_prev = dedup[(i - 1) % m_len]
            p_cur = dedup[i]
            p_next = dedup[(i + 1) % m_len]
            v1x, v1y = p_cur[0] - p_prev[0], p_cur[1] - p_prev[1]
            v2x, v2y = p_next[0] - p_cur[0], p_next[1] - p_cur[1]
            l1, l2 = math.hypot(v1x, v1y), math.hypot(v2x, v2y)
            if l1 > 0.1 and l2 > 0.1:
                cross = abs(v1x * v2y - v1y * v2x) / (l1 * l2)
                dot = (v1x * v2x + v1y * v2y) / (l1 * l2)
                if cross < 0.015 and dot > 0.98:
                    continue
            clean_poly.append(p_cur)

        n_v = len(clean_poly)
        if n_v < 3:
            continue

        # 2. Compute unit tangent t_i and verified inward normal n_i for each edge i (P_i -> P_{i+1})
        tangents: list[tuple[float, float]] = []
        normals: list[tuple[float, float]] = []
        lengths: list[float] = []
        for i in range(n_v):
            x1, y1 = clean_poly[i]
            x2, y2 = clean_poly[(i + 1) % n_v]
            elen = math.hypot(x2 - x1, y2 - y1)
            tx, ty = (x2 - x1) / elen, (y2 - y1) / elen
            nx, ny = -ty, tx
            mx, my = 0.5 * (x1 + x2), 0.5 * (y1 + y2)
            if not _point_in_polygon(mx + 0.5 * nx, my + 0.5 * ny, clean_poly):
                if _point_in_polygon(mx - 0.5 * nx, my - 0.5 * ny, clean_poly):
                    nx, ny = -nx, -ny
            tangents.append((tx, ty))
            normals.append((nx, ny))
            lengths.append(elen)

        # 3. Compute exact corner miter offset vectors u_i at each vertex P_i
        miters: list[tuple[float, float]] = []
        for i in range(n_v):
            n_prev = normals[(i - 1) % n_v]
            t_cur = tangents[i]
            n_cur = normals[i]
            denom = t_cur[0] * n_prev[0] + t_cur[1] * n_prev[1]
            if abs(denom) < 1e-3:
                alpha = 0.0
            else:
                alpha = (1.0 - (n_cur[0] * n_prev[0] + n_cur[1] * n_prev[1])) / denom
                alpha = max(-2.2, min(2.2, alpha))
            miters.append((n_cur[0] + alpha * t_cur[0], n_cur[1] + alpha * t_cur[1]))

        # 4. Subtract door & built-in cabinet cutouts along each edge and extrude Berliner Profil segments
        r_tag = str(r.get("id", "room"))
        for i in range(n_v):
            x1, y1 = clean_poly[i]
            elen = lengths[i]
            if elen < 2.0:
                continue
            tx, ty = tangents[i]
            nx, ny = normals[i]
            cuts: list[tuple[float, float]] = []

            # Door cutouts
            for dx, dy, d_orient, hw_cut, max_p in door_cuts:
                is_h_edge = abs(tx) >= abs(ty)
                if (d_orient == "horizontal" and not is_h_edge) or (d_orient == "vertical" and is_h_edge):
                    continue
                perp = abs((dx - x1) * (-ty) + (dy - y1) * tx)
                if perp <= max_p:
                    t_c = (dx - x1) * tx + (dy - y1) * ty
                    if -hw_cut < t_c < elen + hw_cut:
                        cuts.append((max(0.0, t_c - hw_cut), min(elen, t_c + hw_cut)))

            # Built-in floor cabinetry cutouts
            for bx0, bx1, by0, by1 in builtin_boxes:
                pad_p = 2.6
                # Sample overlap of edge segment P(t) = (x1 + t*tx, y1 + t*ty) with expanded box [bx0-pad..bx1+pad]
                t_lo, t_hi = 0.0, elen
                ok_box = True
                for p0, dp, lo_b, hi_b in ((x1, tx, bx0 - pad_p, bx1 + pad_p), (y1, ty, by0 - pad_p, by1 + pad_p)):
                    if abs(dp) < 1e-6:
                        if p0 < lo_b or p0 > hi_b:
                            ok_box = False
                            break
                    else:
                        ta = (lo_b - p0) / dp
                        tb = (hi_b - p0) / dp
                        if ta > tb:
                            ta, tb = tb, ta
                        t_lo = max(t_lo, ta)
                        t_hi = min(t_hi, tb)
                        if t_lo >= t_hi:
                            ok_box = False
                            break
                if ok_box and (t_hi - t_lo) > 1.0:
                    cuts.append((max(0.0, t_lo + pad_p * 0.8), min(elen, t_hi - pad_p * 0.8)))

            # Merge overlapping cut intervals and compute remaining baseboard sub-segments [sa, sb]
            cuts = [(ca, cb) for ca, cb in sorted(cuts) if cb > ca + 0.2]
            merged: list[tuple[float, float]] = []
            for ca, cb in cuts:
                if merged and ca <= merged[-1][1] + 0.5:
                    merged[-1] = (merged[-1][0], max(merged[-1][1], cb))
                else:
                    merged.append((ca, cb))

            spans: list[tuple[float, float]] = []
            cur_t = 0.0
            for ca, cb in merged:
                if ca - cur_t >= 2.0:
                    spans.append((cur_t, ca))
                cur_t = max(cur_t, cb)
            if elen - cur_t >= 2.0:
                spans.append((cur_t, elen))

            for sa, sb in spans:
                use_start_miter = sa <= 0.25
                use_end_miter = sb >= elen - 0.25
                dir_a = miters[i] if use_start_miter else (nx, ny)
                dir_b = miters[(i + 1) % n_v] if use_end_miter else (nx, ny)

                ax0, ay0 = x1 + sa * tx, y1 + sa * ty
                bx0, by0 = x1 + sb * tx, y1 + sb * ty

                ring_a: list[int] = []
                ring_b: list[int] = []
                for pz, pd in prof:
                    ring_a.append(b.add_vert(ax0 + pd * dir_a[0], pz, ay0 + pd * dir_a[1]))
                    ring_b.append(b.add_vert(bx0 + pd * dir_b[0], pz, by0 + pd * dir_b[1]))

                # Verify outward face winding: cross(P_b - P_a, P_next_a - P_a) should point into room (+Z_up or +n)
                # Note in world-space OBJ: X_obj = x_plan, Y_obj = z_up, Z_obj = y_plan.
                # Along edge t = (tx, 0, ty), going up profile (+Y_obj), t x (+Y_obj) = (-ty, 0, tx) = INWARD normal n!
                # Wait: only holds when (tx, ty) has n = (-ty, tx); if polygon was flipped, check sign of (-ty*nx + tx*ny):
                orient_sign = (-ty) * nx + tx * ny
                n_p = len(prof)
                for k in range(n_p):
                    kn = (k + 1) % n_p
                    mtl_s = seg_mtls[k]
                    if orient_sign >= 0.0:
                        b.add_face(f"berlin_{r_tag}", mtl_s, ring_a[k], ring_b[k], ring_b[kn], ring_a[kn])
                    else:
                        b.add_face(f"berlin_{r_tag}", mtl_s, ring_b[k], ring_a[k], ring_a[kn], ring_b[kn])

                # End caps when baseboard butts cleanly against a door Sockelstueck or built-in cabinet
                if not use_start_miter:
                    cap_a = ring_a if orient_sign < 0.0 else list(reversed(ring_a))
                    b.add_face(f"berlin_cap_{r_tag}", "white", *cap_a)
                if not use_end_miter:
                    cap_b = ring_b if orient_sign >= 0.0 else list(reversed(ring_b))
                    b.add_face(f"berlin_cap_{r_tag}", "white", *cap_b)

    return _finalize_world_mesh(b)


def build_grohe_essence_4hole_bath_obj(
    width: float = 60.0,
    depth: float = 24.0,
    height: float = 22.0,
) -> bytes:
    """Build GROHE Essence 4-Loch-Fliesenrandkombination Chrom (Nachtrag HLS Pos. 108, Art. 19578001).

    Mounted on top of the tiled Fliesenrand bench behind the freestanding DuraSenja bathtub (+Z faces over the tub):
      1. x = -21 cm: GROHE Essence single-lever bath mixer (beveled Ø 6.0 cm escutcheon, Ø 4.4 cm cylinder, pin lever)
      2. x =  -7 cm: GROHE Essence rotary/pull diverter knob
      3. x =  +7 cm: GROHE Essence curved tubular swan-neck bath spout overhanging +Z into the bathtub
      4. x = +21 cm: GROHE Euphoria Cosmopolitan Stick cylindrical chrome handshower in deck grommet
    """
    b = ObjBuilder(f"GROHE Essence 4-Loch-Fliesenrandkombination Chrom ({width}x{depth}x{height} cm)")
    z_deck = -5.5  # Deck mount centerline on tiled rim; spout reaches forward to +12.0 cm (+hz)

    def add_escutcheon(tag: str, xc: float, r_outer: float = 3.0) -> None:
        b.add_cylinder_y(f"{tag}_rosette_base", "silver", xc, z_deck, r_outer, r_outer - 0.15, 0.0, 0.45, n_sides=24)
        b.add_cylinder_y(f"{tag}_rosette_top", "silver", xc, z_deck, r_outer - 0.15, r_outer - 0.55, 0.45, 0.80, n_sides=24)

    # 1. Single-lever mixer (-21 cm)
    xm = -21.0
    add_escutcheon("mixer", xm, 3.0)
    b.add_cylinder_y("mixer_body", "silver", xm, z_deck, 2.15, 2.15, 0.80, 10.6, n_sides=24)
    b.add_cylinder_y("mixer_cap", "silver", xm, z_deck, 2.15, 1.55, 10.6, 11.4, n_sides=24)
    # Slim horizontal/angled Essence cylindrical pin lever pointing forward-left
    lever_pts = [(xm, 9.6, z_deck + 1.4), (xm - 2.2, 10.2, z_deck + 9.8)]
    b.add_swept_tube("mixer_pin_lever", "silver", lever_pts, radius=0.46, n_sides=14)

    # 2. Diverter knob (-7 cm)
    xd = -7.0
    add_escutcheon("diverter", xd, 2.85)
    b.add_cylinder_y("diverter_stem", "silver", xd, z_deck, 1.45, 1.45, 0.80, 4.2, n_sides=20)
    b.add_cylinder_y("diverter_knob", "silver", xd, z_deck, 1.85, 1.85, 4.2, 6.8, n_sides=22)

    # 3. Curved tubular GROHE Essence bath spout (+7 cm, arching forward to z = +12.0 cm over DuraSenja rim)
    xs = 7.0
    add_escutcheon("spout", xs, 3.0)
    spout_pts: list[tuple[float, float, float]] = [
        (xs, 0.8, z_deck),
        (xs, 9.5, z_deck),
        (xs, 13.5, z_deck + 0.4),
    ]
    # Smooth 180-deg arch of radius 8.5 cm from z = z_deck (+0.4) forward to z = +11.8 cm
    zc_arch = 0.5 * ((z_deck + 0.4) + 11.8)
    rz_arch = 0.5 * (11.8 - (z_deck + 0.4))
    for k in range(1, 11):
        th = math.pi * (1.0 - 0.88 * (k / 10.0))
        pz = zc_arch + rz_arch * math.cos(th)
        py = 13.5 + 7.2 * math.sin(th)
        spout_pts.append((xs, py, pz))
    b.add_swept_tube("essence_curved_spout", "silver", spout_pts, radius=1.38, n_sides=18)
    # Recessed dark aerator screen at spout tip
    tip_x, tip_y, tip_z = spout_pts[-1]
    b.add_cylinder_y("spout_aerator", "black", tip_x, tip_z - 0.15, 1.10, 1.10, tip_y - 0.25, tip_y + 0.1, n_sides=16)

    # 4. Euphoria Cosmopolitan Stick handshower (+21 cm) resting vertically in deck hose grommet
    xh = 21.0
    add_escutcheon("handshower", xh, 2.8)
    b.add_cylinder_y("hose_collar", "silver", xh, z_deck, 1.55, 1.32, 0.80, 3.6, n_sides=20)
    b.add_cylinder_y("stick_wand_body", "silver", xh, z_deck, 1.30, 1.30, 3.6, 21.4, n_sides=22)
    b.add_box("stick_nozzle_plate", "charcoal", xh - 0.92, xh + 0.92, 13.2, 20.8, z_deck + 1.12, z_deck + 1.38)

    return b.to_bytes()


def build_flur_voute_brass_strip_obj() -> tuple[bytes, float, float, float, float, float, float]:
    """Build the continuous straight vertical polished brass strip ('Messingblech an der Seitenwand die angestrahlt wird,
    nicht an der Decke') strictly on the vertical North wall of the Flur (y = 532.60 cm, x = 487.2 .. 1457.9 cm)
    at the Wi-VO_GI-ME light cove (Z = 251.5 .. 262.0 cm vertical wall band, zero horizontal ceiling flange).
    """
    b = ObjBuilder("Durchgehender senkrechter Messingstreifen an angestrahlter Flur-Nordwand Wi-VO_GI-ME")
    z0 = 251.5          # Visible 5.5 cm below 257 cm ceiling plane + 5.0 cm inside the illuminated vertical cove wall
    z1 = 262.0          # Purely vertical brass wall reflector on y = 532.60 cm (stops 1.5 cm below white 263.5 cm cove ceiling!)
    th = 0.24           # Proud of vertical plaster wall face by 2.4 mm (zero Z-fighting, zero horizontal ceiling flange!)

    b.add_box("brass_strip_flur_north", "bronze", 487.20, 1457.90, z0, z1, 532.60, 532.60 + th)

    return _finalize_world_mesh(b)


def build_door_thresholds_obj(plan: dict[str, Any]) -> tuple[bytes, float, float, float, float, float, float] | None:
    """Build oiled-oak / greige-tile floor threshold plates (Z = -0.30 .. -0.01 cm) inside all doorway wall cutouts
    so open or recessed doors never reveal the 360° HDRI sky void between adjacent room floor polygons."""
    doors = [d for d in (plan.get("doors") or []) if float(d.get("elevation", 0.0)) < 1.0]
    if not doors:
        return None
    b = ObjBuilder("Tuerschwellen Parkett Eiche / Greige-Fliese unter Wanddurchbruechen")
    for d in doors:
        xc = float(d["x"])
        yc = float(d["y"])
        hw = 0.5 * float(d["width"]) + 3.0
        hth = 0.5 * float(d.get("wall_thickness", 15.0)) + 0.8
        orient = str(d.get("wall_orientation", "horizontal")).lower()
        connects = " ".join(str(c).lower() for c in (d.get("connects") or []))
        is_wet = ("bad" in connects) or ("wc" in connects)
        mtl = "sand_stone" if is_wet else "tan"
        if orient == "horizontal":
            _add_world_uv_y_prism(b, f"thresh_{d['id']}", mtl, xc - hw, xc + hw, yc - hth, yc + hth, -0.32, -0.32, -0.01, -0.01, 60.0, 60.0)
        else:
            _add_world_uv_y_prism(b, f"thresh_{d['id']}", mtl, xc - hth, xc + hth, yc - hw, yc + hw, -0.32, -0.32, -0.01, -0.01, 60.0, 60.0)
    return _finalize_world_mesh(b)


def build_bad_neogres_wall_tiles_obj(
    roof_cfg: dict[str, Any],
) -> tuple[bytes, float, float, float, float, float, float]:
    """Build 60x60 cm Neogres wall tiling ('plans/neogres.png', 120x120 cm 2x2 rotated UV grid) in Bad:
      1. Westwand links neben der Dachschräge zwischen Dusche/Schacht und Dachschräge bzw. Badewanne
         (x = 1058.0, y = 765.6 .. 951.0, Z = 0 .. min(237.0, z_slope(y)), plus HLS-Schacht Südseite y = 765.6).
      2. Südwand unter Fenster in Gaube Bad (x = 1242.7 .. 1367.7, y = 959.1, Z = 0 .. 98.0 cm + Gaubenlaibung).
      3. Südwand hinter Badewanne ohne Dachschräge (x = 1058.0 .. 1242.7, y = 951.0, Z = 0 .. 98.2 cm) inkl.
         gefliester H=59.0 cm Fliesenrand-Konsole für die GROHE Essence 4-Loch-Wannenrandarmatur.
      (Ostwand unter Spiegel wird direkt über build_bath_vorwand_120_obj mit derselben 120 cm Neogres-UV befliest.)
    """
    ridge_y = float(roof_cfg.get("ridge_y", 513.0))
    apex = float(roof_cfg.get("apex_theoretical_cm", 470.5))
    main_tan = float(roof_cfg.get("main_slope_tan", 0.85))
    cap_z = 237.0

    def z_slope(yv: float) -> float:
        return apex - main_tan * abs(yv - ridge_y)

    y_cap_hit = round(ridge_y + (apex - cap_z) / main_tan, 3)  # ~787.706 cm
    z_knee_south = round(z_slope(951.0), 2)                     # ~98.20 cm (bottom of 40.36° Dachschräge)
    th = 0.60

    b = ObjBuilder("Bad Wandfliesen Neogres 60x60 cm (Westwand, Suedwand unter Fenster & hinter Badewanne)")

    # 1a. West wall between HLS shaft/shower (y = 765.6) and South kneewall/bathtub (y = 951.0) right up to 40.36° Dachschräge
    w_ys = [765.6, y_cap_hit, 951.0] if 766.0 < y_cap_hit < 950.5 else [765.6, 951.0]
    for i in range(len(w_ys) - 1):
        y0, y1 = w_ys[i], w_ys[i + 1]
        zt0 = min(cap_z, z_slope(y0) - 0.08)
        zt1 = min(cap_z, z_slope(y1) - 0.08)
        _add_world_uv_y_prism(b, "bad_tiles_west_wall", "sand_stone", 1058.0, 1058.0 + th, y0, y1, 0.0, 0.0, zt0, zt1, 120.0, 120.0)

    # 1b. HLS shaft South return face (y = 765.6, x = 1058.0 .. 1090.2, Z = 0 .. 237.0) connecting West wall to Riffelglas shower
    _add_world_uv_y_prism(b, "bad_tiles_shaft_south", "sand_stone", 1058.0, 1090.2, 765.6, 765.6 + th, 0.0, 0.0, cap_z, cap_z, 120.0, 120.0)

    # 2. South wall under Bad Gaube window (x = 1242.7 .. 1367.7, y = 959.1, Z = 0 .. 98.0 cm) + 7.9 cm West Gaube step
    _add_world_uv_y_prism(b, "bad_tiles_south_window", "sand_stone", 1242.7, 1367.7, 959.1 - th, 959.1, 0.0, 0.0, 98.0, 98.0, 120.0, 120.0)
    _add_world_uv_y_prism(b, "bad_tiles_gaube_step_w", "sand_stone", 1242.7, 1242.7 + th, 951.0 - th, 959.1, 0.0, 0.0, 98.0, 98.0, 120.0, 120.0)
    b.add_box("bad_tiles_window_trim", "silver", 1242.7, 1367.7, 97.78, 98.02, 959.1 - th - 0.02, 959.1)

    # 3a. South kneewall behind DuraSenja bathtub WITHOUT Dachschräge (x = 1058.0 .. 1242.7, y = 951.0, Z = 0 .. 98.2 cm)
    _add_world_uv_y_prism(
        b,
        "bad_tiles_south_behind_tub",
        "sand_stone",
        1058.0 + th,
        1242.7,
        951.0 - th,
        951.0,
        0.0,
        0.0,
        z_knee_south,
        z_knee_south,
        120.0,
        120.0,
    )
    b.add_box("bad_tiles_south_knee_trim", "silver", 1058.0 + th, 1242.7, z_knee_south - 0.22, z_knee_south + 0.02, 951.0 - th - 0.02, 951.0)

    # 3b. Tiled Fliesenrand-Konsole (H = 59.0 cm, y = 925.5 .. 950.4 cm) behind DuraSenja tub for GROHE Essence 4-hole rim mixer
    ledge_h = 59.0
    _add_world_uv_y_prism(
        b,
        "bad_tiles_tub_fliesenrand",
        "sand_stone",
        1058.0 + th,
        1242.7,
        925.5,
        951.0 - th,
        0.0,
        0.0,
        ledge_h,
        ledge_h,
        120.0,
        120.0,
    )
    b.add_box("bad_tiles_fliesenrand_trim", "silver", 1058.0 + th, 1242.7, ledge_h - 0.22, ledge_h + 0.02, 925.48, 925.72)

    return _finalize_world_mesh(b)






