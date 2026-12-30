#!/usr/bin/env python3
"""Generate studio-grade smooth 3D OBJ furniture assets for Clemensstr. 73 DG:
  1. `bolia_cosima_left.obj` & `bolia_cosima_right.obj` (153.0 x 123.0 x 66.0 cm):
     Subdivided organic Bolia Cosima lounge modules with smooth vertex normals (`vn`), 3D French piping seams,
     plush back bolster & corner throw pillow, and physical 38.0 cm box/wrap UV coordinates (`vt`) calibrated
     for Poly Haven's CC0 scanned `ribbed_corduroy` PBR texture set.
  2. `ehrenkind_hausbett_lille_betthimmel.obj` (207.0 x 97.5 x 151.0 cm):
     Floor-level Scandinavian solid-pine Ehrenkind Panorama-Hausbett 'Lille' with 3-sided + partial-front
     vertical-slat fall-protection railing, transverse panorama gable roof, organic CC-BY bedding + crescent
     cuddle pillow, draped sheer cotton-voile Betthimmel tied at all 4 corner posts, and 12-flag pastel
     bunting garland (`Wimpelkette`).

Run with `.venv` Python (pure NumPy/math high-poly subdivision & smooth-normal mesh compiler, zero external deps):
  .\\.venv\\Scripts\\python.exe scripts\\build_blender_furniture_assets.py
"""

from __future__ import annotations

import math
from pathlib import Path
import numpy as np

REPO_DIR = Path(__file__).resolve().parents[1]
ASSETS_DIR = REPO_DIR / "src" / "auto_gen" / "assets" / "models"


class SmoothObjWriter:
    """High-resolution Wavefront OBJ writer supporting smooth per-group vertex normals (`vn`) and UVs (`vt`)."""

    def __init__(self, header: str) -> None:
        self.header = header
        self.verts: list[tuple[float, float, float]] = []
        self.uvs: list[tuple[float, float]] = []
        self.norms: list[tuple[float, float, float]] = []
        # (group, mtl) -> list of list of (vi, ti, ni) (1-based)
        self.faces: dict[tuple[str, str], list[list[tuple[int, int, int]]]] = {}

    def add_grid_patch(
        self,
        group: str,
        mtl: str,
        pos: np.ndarray,
        uv: np.ndarray,
        double_sided: bool = False,
        flip_winding: bool = False,
    ) -> None:
        """Add a smooth `(nu, nv, 3)` parametric surface patch with analytic vertex normals & `(nu, nv, 2)` UVs."""
        nu, nv, _ = pos.shape
        if flip_winding:
            pos = pos[:, ::-1, :].copy()
            uv = uv[:, ::-1, :].copy()

        # Tangent vectors along u and v by central differences
        du = np.empty_like(pos)
        du[1:-1] = 0.5 * (pos[2:] - pos[:-2])
        du[0] = pos[1] - pos[0]
        du[-1] = pos[-1] - pos[-2]

        dv = np.empty_like(pos)
        dv[:, 1:-1] = 0.5 * (pos[:, 2:] - pos[:, :-2])
        dv[:, 0] = pos[:, 1] - pos[:, 0]
        dv[:, -1] = pos[:, -1] - pos[:, -2]

        nrm = np.cross(du, dv)
        lengths = np.linalg.norm(nrm, axis=-1, keepdims=True)
        nrm = np.where(lengths > 1e-9, nrm / np.maximum(lengths, 1e-9), np.array([0.0, 1.0, 0.0]))

        v_base = len(self.verts) + 1
        t_base = len(self.uvs) + 1
        n_base = len(self.norms) + 1

        for i in range(nu):
            for j in range(nv):
                p = pos[i, j]
                t = uv[i, j]
                n = nrm[i, j]
                self.verts.append((float(p[0]), float(p[1]), float(p[2])))
                self.uvs.append((float(t[0]), float(t[1])))
                self.norms.append((float(n[0]), float(n[1]), float(n[2])))

        flist = self.faces.setdefault((group, mtl), [])
        for i in range(nu - 1):
            for j in range(nv - 1):
                k00 = i * nv + j
                k10 = (i + 1) * nv + j
                k11 = (i + 1) * nv + (j + 1)
                k01 = i * nv + (j + 1)
                flist.append(
                    [
                        (v_base + k00, t_base + k00, n_base + k00),
                        (v_base + k10, t_base + k10, n_base + k10),
                        (v_base + k11, t_base + k11, n_base + k11),
                        (v_base + k01, t_base + k01, n_base + k01),
                    ]
                )

        if double_sided:
            n_back_base = len(self.norms) + 1
            for i in range(nu):
                for j in range(nv):
                    n = -nrm[i, j]
                    self.norms.append((float(n[0]), float(n[1]), float(n[2])))
            flist_b = self.faces.setdefault((f"{group}_back", mtl), [])
            for i in range(nu - 1):
                for j in range(nv - 1):
                    k00 = i * nv + j
                    k10 = (i + 1) * nv + j
                    k11 = (i + 1) * nv + (j + 1)
                    k01 = i * nv + (j + 1)
                    flist_b.append(
                        [
                            (v_base + k00, t_base + k00, n_back_base + k00),
                            (v_base + k01, t_base + k01, n_back_base + k01),
                            (v_base + k11, t_base + k11, n_back_base + k11),
                            (v_base + k10, t_base + k10, n_back_base + k10),
                        ]
                    )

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
        rep_cm: float = 110.0,
        grain_axis: str = "x",
    ) -> None:
        """Add an axis-aligned solid box with crisp face normals and physical UVs (`1.0` UV = `rep_cm`)."""
        corners = [
            (x0, y0, z0),
            (x1, y0, z0),
            (x1, y0, z1),
            (x0, y0, z1),
            (x0, y1, z0),
            (x1, y1, z0),
            (x1, y1, z1),
            (x0, y1, z1),
        ]
        quads = [
            ((3, 2, 6, 7), (0.0, 0.0, 1.0), "xy"),   # +Z front
            ((1, 0, 4, 5), (0.0, 0.0, -1.0), "xy"),  # -Z back
            ((2, 1, 5, 6), (1.0, 0.0, 0.0), "zy"),   # +X right
            ((0, 3, 7, 4), (-1.0, 0.0, 0.0), "zy"),  # -X left
            ((7, 6, 5, 4), (0.0, 1.0, 0.0), "xz"),   # +Y top
            ((0, 1, 2, 3), (0.0, -1.0, 0.0), "xz"),  # -Y bottom
        ]
        flist = self.faces.setdefault((group, mtl), [])
        for idxs, nrm, plane in quads:
            ni = len(self.norms) + 1
            self.norms.append(nrm)
            f_trip = []
            for ci in idxs:
                px, py, pz = corners[ci]
                vi = len(self.verts) + 1
                self.verts.append((px, py, pz))
                if plane == "xy":
                    u, v = (px, py) if grain_axis == "x" else (py, px)
                elif plane == "zy":
                    u, v = (pz, py) if grain_axis != "y" else (py, pz)
                else:
                    u, v = (px, pz) if grain_axis == "x" else (pz, px)
                ti = len(self.uvs) + 1
                self.uvs.append((u / rep_cm, v / rep_cm))
                f_trip.append((vi, ti, ni))
            flist.append(f_trip)

    def add_oriented_beam(
        self,
        group: str,
        mtl: str,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        width_perp: float,
        height_perp: float,
        up_hint: tuple[float, float, float] = (0.0, 1.0, 0.0),
        rep_cm: float = 110.0,
    ) -> None:
        """Add an arbitrarily oriented rectangular timber beam (e.g. pitched roof rafter) with longitudinal grain UVs."""
        a = np.array(p0, dtype=np.float64)
        b = np.array(p1, dtype=np.float64)
        axis = b - a
        L = float(np.linalg.norm(axis))
        if L < 1e-6:
            return
        t_hat = axis / L
        up = np.array(up_hint, dtype=np.float64)
        side = np.cross(t_hat, up)
        if np.linalg.norm(side) < 1e-6:
            side = np.cross(t_hat, np.array([0.0, 0.0, 1.0]))
        side /= np.linalg.norm(side)
        n_up = np.cross(t_hat, side)
        n_up /= np.linalg.norm(n_up)

        hw = 0.5 * width_perp
        hh = 0.5 * height_perp
        offsets = [
            -hw * side - hh * n_up,
            +hw * side - hh * n_up,
            +hw * side + hh * n_up,
            -hw * side + hh * n_up,
        ]
        pts = [a + off for off in offsets] + [b + off for off in offsets]
        mid_beam = 0.5 * (a + b)
        faces_spec = [
            ([0, 1, 5, 4], width_perp),
            ([1, 2, 6, 5], height_perp),
            ([2, 3, 7, 6], width_perp),
            ([3, 0, 4, 7], height_perp),
            ([3, 2, 1, 0], width_perp),
            ([4, 5, 6, 7], width_perp),
        ]
        flist = self.faces.setdefault((group, mtl), [])
        for idxs, w_span in faces_spec:
            fn = np.cross(pts[idxs[1]] - pts[idxs[0]], pts[idxs[2]] - pts[idxs[0]])
            face_ctr = 0.25 * (pts[idxs[0]] + pts[idxs[1]] + pts[idxs[2]] + pts[idxs[3]])
            if float(np.dot(fn, face_ctr - mid_beam)) < 0.0:
                idxs = list(reversed(idxs))
                fn = -fn
            fn_len = float(np.linalg.norm(fn))
            n_vec = fn / max(fn_len, 1e-9)
            ni = len(self.norms) + 1
            self.norms.append((float(n_vec[0]), float(n_vec[1]), float(n_vec[2])))
            uv_local = [(0.0, 0.0), (0.0, w_span / rep_cm), (L / rep_cm, w_span / rep_cm), (L / rep_cm, 0.0)]
            trip = []
            for ci, (uu, vv) in zip(idxs, uv_local):
                p = pts[ci]
                vi = len(self.verts) + 1
                self.verts.append((float(p[0]), float(p[1]), float(p[2])))
                ti = len(self.uvs) + 1
                self.uvs.append((uu, vv))
                trip.append((vi, ti, ni))
            flist.append(trip)

    def add_tube_along_curve(
        self,
        group: str,
        mtl: str,
        curve_pts: np.ndarray,
        radius: float | np.ndarray,
        n_sides: int = 10,
        rep_cm: float = 38.0,
    ) -> None:
        """Sweep a smooth circular tube (e.g. 3D French piping seam or cotton bunting cord) along `curve_pts (N, 3)`."""
        n_pts = len(curve_pts)
        if n_pts < 2:
            return
        tangents = np.empty_like(curve_pts)
        tangents[1:-1] = curve_pts[2:] - curve_pts[:-2]
        tangents[0] = curve_pts[1] - curve_pts[0]
        tangents[-1] = curve_pts[-1] - curve_pts[-2]
        t_len = np.linalg.norm(tangents, axis=-1, keepdims=True)
        tangents = tangents / np.maximum(t_len, 1e-9)

        # Parallel-transport frame along curve
        ref = np.array([0.0, 1.0, 0.0])
        if abs(float(np.dot(tangents[0], ref))) > 0.92:
            ref = np.array([1.0, 0.0, 0.0])
        n0 = np.cross(tangents[0], ref)
        n0 /= np.linalg.norm(n0)

        normals = np.zeros_like(curve_pts)
        binormals = np.zeros_like(curve_pts)
        normals[0] = n0
        binormals[0] = np.cross(tangents[0], n0)
        for i in range(1, n_pts):
            proj = normals[i - 1] - np.dot(normals[i - 1], tangents[i]) * tangents[i]
            n_norm = np.linalg.norm(proj)
            normals[i] = proj / n_norm if n_norm > 1e-7 else normals[i - 1]
            binormals[i] = np.cross(tangents[i], normals[i])

        arc = np.zeros(n_pts, dtype=np.float64)
        arc[1:] = np.cumsum(np.linalg.norm(curve_pts[1:] - curve_pts[:-1], axis=-1))

        r_arr = np.full(n_pts, float(radius)) if np.ndim(radius) == 0 else np.asarray(radius, dtype=np.float64)
        angles = np.linspace(0.0, 2.0 * math.pi, n_sides + 1)
        pos = np.zeros((n_pts, n_sides + 1, 3), dtype=np.float64)
        uv = np.zeros((n_pts, n_sides + 1, 2), dtype=np.float64)
        for i in range(n_pts):
            ca = np.cos(angles)[:, None]
            sa = np.sin(angles)[:, None]
            pos[i] = curve_pts[i] + r_arr[i] * (ca * normals[i] + sa * binormals[i])
            uv[i, :, 0] = (angles * r_arr[i]) / rep_cm
            uv[i, :, 1] = arc[i] / rep_cm
        self.add_grid_patch(group, mtl, pos, uv, double_sided=False)

    def write(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        lines = [f"# {self.header}"]
        for vx, vy, vz in self.verts:
            lines.append(f"v {vx:.4f} {vy:.4f} {vz:.4f}")
        for u, v in self.uvs:
            lines.append(f"vt {u:.5f} {v:.5f}")
        for nx, ny, nz in self.norms:
            lines.append(f"vn {nx:.4f} {ny:.4f} {nz:.4f}")
        for (grp, mtl), flist in self.faces.items():
            lines.append(f"g {grp}")
            lines.append(f"usemtl {mtl}")
            for f in flist:
                lines.append("f " + " ".join(f"{vi}/{ti}/{ni}" for vi, ti, ni in f))
        lines.append("")
        path.write_text("\n".join(lines), encoding="ascii")


# ==============================================================================
# 1. BOLIA COSIMA MODULAR LOUNGE SOFA (LEFT & RIGHT CORNER MODULES, 153x123x66)
# ==============================================================================

def _add_plush_upholstered_block(
    w: SmoothObjWriter,
    group: str,
    mtl: str,
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    z0: float,
    z1: float,
    radius: float = 5.4,
    top_crown: float = 1.8,
    side_puff: float = 0.75,
    wale_axis: str = "x",  # 'x': wales run along Z/Y (across X); 'z': wales run along X/Y (across Z)
    rep_cm: float = 38.0,
    nu: int = 38,
    nv: int = 38,
) -> None:
    """Build a high-resolution rounded Bolia Cosima cloud-cushion block with smooth normals & continuous wrap UVs.

    In `polyhaven_ribbed_corduroy_diff.jpg`, corduroy ribs run vertically along `V` (repeating ~56 wales across `U`).
    - When `wale_axis == 'x'`, `U = X / rep_cm` and `V` wraps continuously up the front, across the top, and down the back!
    - When `wale_axis == 'z'`, `U = Z / rep_cm` and `V` wraps continuously up the inner side, across the top, and down the outer side!
    """
    cx = 0.5 * (x0 + x1)
    cy = 0.5 * (y0 + y1)
    cz = 0.5 * (z0 + z1)
    hx = 0.5 * (x1 - x0)
    hy = 0.5 * (y1 - y0)
    hz = 0.5 * (z1 - z0)
    rx = min(radius, 0.42 * hx)
    ry = min(radius, 0.45 * hy)
    rz = min(radius, 0.42 * hz)

    def _rounded_axis(s: np.ndarray, half_span: float, r_corner: float) -> np.ndarray:
        """Map s in [-1, 1] smoothly with denser sampling at rounded corners so bevels look silky smooth."""
        inner = max(0.05, half_span - r_corner)
        # Smooth cubic-fillet profile from flat center into quarter-circle corner
        abs_s = np.abs(s)
        sign_s = np.sign(s)
        split = 0.74
        out = np.where(
            abs_s <= split,
            sign_s * inner * (abs_s / split),
            sign_s * (inner + r_corner * np.sin(0.5 * math.pi * (abs_s - split) / (1.0 - split))),
        )
        return out

    def _rounded_height_offset(s: np.ndarray, r_corner: float) -> np.ndarray:
        abs_s = np.abs(s)
        split = 0.74
        return np.where(
            abs_s <= split,
            0.0,
            r_corner * (1.0 - np.cos(0.5 * math.pi * (abs_s - split) / (1.0 - split))),
        )

    u_lin = np.linspace(-1.0, 1.0, nu)
    v_lin = np.linspace(-1.0, 1.0, nv)
    ug, vg = np.meshgrid(u_lin, v_lin, indexing="ij")

    # Pillow crown bell function (zero at edges, smooth dome in cushion center + subtle natural fabric wave)
    dome = np.cos(0.5 * math.pi * ug) ** 1.35 * np.cos(0.5 * math.pi * vg) ** 1.35
    micro_wave = 0.14 * np.sin(math.pi * ug * 2.0) * (1.0 - ug**2) * (1.0 - vg**2)

    # 1. TOP CUSHION CAP (+Y)
    px = cx + _rounded_axis(ug, hx, rx)
    pz = cz + _rounded_axis(vg, hz, rz)
    drop = _rounded_height_offset(ug, ry * 0.72) + _rounded_height_offset(vg, ry * 0.72)
    py = (y1 - drop) + top_crown * dome + micro_wave
    pos_top = np.stack([px, py, pz], axis=-1)
    if wale_axis == "x":
        uv_top = np.stack([px / rep_cm, (pz - z0 + (y1 - y0)) / rep_cm], axis=-1)
    else:
        uv_top = np.stack([pz / rep_cm, (px - x0 + (y1 - y0)) / rep_cm], axis=-1)
    w.add_grid_patch(f"{group}_top", mtl, pos_top, uv_top, flip_winding=True)

    # 2. FRONT FACE (+Z)
    nv_h = max(20, nv // 2 + 4)
    uh, vh = np.meshgrid(u_lin, np.linspace(-1.0, 1.0, nv_h), indexing="ij")
    dome_s = np.cos(0.5 * math.pi * uh) ** 1.3 * np.cos(0.5 * math.pi * vh) ** 1.3
    px_f = cx + _rounded_axis(uh, hx, rx)
    py_f = cy + _rounded_axis(vh, hy, ry * 0.72)
    inset_f = _rounded_height_offset(uh, rz) + _rounded_height_offset(vh, rz * 0.72)
    pz_f = (z1 - inset_f) + side_puff * dome_s
    pos_front = np.stack([px_f, py_f, pz_f], axis=-1)
    uv_front = np.stack([px_f / rep_cm, (py_f - y0) / rep_cm], axis=-1)
    w.add_grid_patch(f"{group}_front", mtl, pos_front, uv_front, flip_winding=False)

    # 3. BACK FACE (-Z)
    pz_b = (z0 + inset_f) - side_puff * 0.65 * dome_s
    pos_back = np.stack([px_f, py_f, pz_b], axis=-1)
    uv_back = np.stack([px_f / rep_cm, (py_f - y0) / rep_cm], axis=-1)
    w.add_grid_patch(f"{group}_back", mtl, pos_back, uv_back, flip_winding=True)

    # 4. RIGHT FACE (+X)
    pz_r = cz + _rounded_axis(uh, hz, rz)
    py_r = cy + _rounded_axis(vh, hy, ry * 0.72)
    inset_r = _rounded_height_offset(uh, rx) + _rounded_height_offset(vh, rx * 0.72)
    px_r = (x1 - inset_r) + side_puff * dome_s
    pos_right = np.stack([px_r, py_r, pz_r], axis=-1)
    uv_right = np.stack([pz_r / rep_cm, (py_r - y0) / rep_cm], axis=-1)
    w.add_grid_patch(f"{group}_right", mtl, pos_right, uv_right, flip_winding=True)

    # 5. LEFT FACE (-X)
    px_l = (x0 + inset_r) - side_puff * dome_s
    pos_left = np.stack([px_l, py_r, pz_r], axis=-1)
    uv_left = np.stack([pz_r / rep_cm, (py_r - y0) / rep_cm], axis=-1)
    w.add_grid_patch(f"{group}_left", mtl, pos_left, uv_left, flip_winding=False)

    # 6. BOTTOM CLOSURE (-Y)
    w.add_box(f"{group}_bot", mtl, x0 + rx * 0.8, x1 - rx * 0.8, y0, y0 + 0.8, z0 + rz * 0.8, z1 - rz * 0.8, rep_cm=rep_cm)


def _add_soft_pillow(
    w: SmoothObjWriter,
    group: str,
    mtl: str,
    seam_mtl: str,
    center: tuple[float, float, float],
    half_extents: tuple[float, float, float],  # (hw_width, hh_height, hd_thickness)
    yaw_deg: float = 0.0,
    tilt_back_deg: float = 14.0,
    rep_cm: float = 38.0,
) -> None:
    """Build an organic pinched-edge feather throw/back cushion with perimeter French piping seam."""
    hw, hh, hd = half_extents
    nu, nv = 34, 28
    u = np.linspace(-1.0, 1.0, nu)
    v = np.linspace(-1.0, 1.0, nv)
    ug, vg = np.meshgrid(u, v, indexing="ij")

    # Pillow silhouette: subtly pinched sides with plump flared corners + fluffy center belly
    pinch_x = 1.0 + 0.045 * (vg**2 - 0.5)
    pinch_y = 1.0 + 0.040 * (ug**2 - 0.5)
    lx = hw * ug * pinch_x
    ly = hh * vg * pinch_y
    # Smooth pillow thickness profile (zero at perimeter seam `max(|u|,|v|)=1`, plump in middle)
    profile = np.maximum(0.0, (1.0 - ug**4) * (1.0 - vg**4)) ** 0.58
    crease = -0.35 * np.exp(-((ug * 2.2) ** 2)) * np.exp(-(((vg + 0.35) * 3.0) ** 2))
    lz_front = hd * profile + crease
    lz_back = -hd * 0.88 * profile

    # Rotate by tilt_back_deg around X, then yaw_deg around Y
    tr = math.radians(tilt_back_deg)
    yr = math.radians(yaw_deg)
    ct, st = math.cos(tr), math.sin(tr)
    cy, sy = math.cos(yr), math.sin(yr)

    def _xform(x_arr: np.ndarray, y_arr: np.ndarray, z_arr: np.ndarray) -> np.ndarray:
        # Tilt back: top (+y) leans toward -z
        yt = y_arr * ct + z_arr * st
        zt = -y_arr * st + z_arr * ct
        # Yaw around Y
        xw = x_arr * cy + zt * sy + center[0]
        yw = yt + center[1]
        zw = -x_arr * sy + zt * cy + center[2]
        return np.stack([xw, yw, zw], axis=-1)

    uv_p = np.stack([(lx + hw) / rep_cm, (ly + hh) / rep_cm], axis=-1)
    w.add_grid_patch(f"{group}_front", mtl, _xform(lx, ly, lz_front), uv_p, flip_winding=False)
    w.add_grid_patch(f"{group}_back", mtl, _xform(lx, ly, lz_back), uv_p, flip_winding=True)

    # Perimeter piping welt along the 4 pinched edges
    perim_u = np.concatenate([u, np.ones(nv), u[::-1], -np.ones(nv)])
    perim_v = np.concatenate([-np.ones(nu), v, np.ones(nu), v[::-1]])
    px = hw * perim_u * (1.0 + 0.045 * (perim_v**2 - 0.5))
    py = hh * perim_v * (1.0 + 0.040 * (perim_u**2 - 0.5))
    pz = np.zeros_like(px)
    seam_pts = _xform(px, py, pz)
    w.add_tube_along_curve(f"{group}_piping", seam_mtl, seam_pts, radius=0.42, n_sides=8, rep_cm=rep_cm)


def _rounded_rect_piping(
    x0: float,
    x1: float,
    y_const: float,
    z0: float,
    z1: float,
    r: float = 4.2,
    n_corner: int = 8,
) -> np.ndarray:
    """Closed horizontal rounded-rectangle 3D curve for Bolia Cosima top French piping welt seams."""
    pts: list[tuple[float, float, float]] = []
    corners = [
        (x1 - r, z1 - r, 0.0, 0.5 * math.pi),
        (x0 + r, z1 - r, 0.5 * math.pi, math.pi),
        (x0 + r, z0 + r, math.pi, 1.5 * math.pi),
        (x1 - r, z0 + r, 1.5 * math.pi, 2.0 * math.pi),
    ]
    for cx, cz, a0, a1 in corners:
        for a in np.linspace(a0, a1, n_corner):
            pts.append((cx + r * math.cos(a), y_const, cz + r * math.sin(a)))
    pts.append(pts[0])
    return np.array(pts, dtype=np.float64)


def build_bolia_cosima_module(
    side: str,
    out_path: Path,
    width: float = 153.0,
    depth: float = 123.0,
    height: float = 66.0,
) -> None:
    """Compile high-poly smooth `bolia_cosima_left.obj` or `bolia_cosima_right.obj`."""
    w = SmoothObjWriter(f"Bolia Cosima Eckmodul Gross ({side}) {width}x{depth}x{height} cm - High-Poly Corduroy PBR")
    hx = 0.5 * width   # 76.5
    hz = 0.5 * depth   # 61.5
    arm_w = 30.5
    back_d = 30.5
    base_h = 3.2
    seat_h = 40.2
    rep_cm = 38.0

    # Tiny anchor box inside plinth guarantees exact [153.0 x 66.0 x 123.0] normalization in Sweet Home 3D
    # without protruding outside the organic silhouette
    w.add_box("plinth_base", "charcoal", -hx + 5.5, hx - 5.5, 0.0, base_h + 0.4, -hz + 5.5, hz - 5.5, rep_cm=rep_cm)

    # 1. Full-width plush low block backrest (-hz .. -hz + back_d)
    _add_plush_upholstered_block(
        w,
        "cosima_backrest",
        "navy_blue",
        -hx + 0.5,
        hx - 0.5,
        base_h,
        height - 0.6,
        -hz + 0.5,
        -hz + back_d,
        radius=5.6,
        top_crown=0.6,
        side_puff=0.5,
        wale_axis="x",
        rep_cm=rep_cm,
        nu=44,
        nv=26,
    )
    w.add_tube_along_curve(
        "cosima_backrest_piping",
        "dkblue",
        _rounded_rect_piping(-hx + 2.4, hx - 2.4, height - 1.5, -hz + 2.4, -hz + back_d - 1.8, r=3.8),
        radius=0.42,
        n_sides=8,
        rep_cm=rep_cm,
    )

    # 2. Outer wide block armrest & extra-deep lounge seat cushion
    if side == "left":
        ax0, ax1 = -hx + 0.5, -hx + arm_w
        sx0, sx1 = -hx + arm_w + 0.45, hx - 0.35
    else:
        ax0, ax1 = hx - arm_w, hx - 0.5
        sx0, sx1 = -hx + 0.35, hx - arm_w - 0.45

    _add_plush_upholstered_block(
        w,
        "cosima_armrest",
        "navy_blue",
        ax0,
        ax1,
        base_h,
        height - 0.6,
        -hz + back_d + 0.35,
        hz - 0.5,
        radius=5.6,
        top_crown=0.6,
        side_puff=0.5,
        wale_axis="z",
        rep_cm=rep_cm,
        nu=26,
        nv=38,
    )
    w.add_tube_along_curve(
        "cosima_armrest_piping",
        "dkblue",
        _rounded_rect_piping(ax0 + 1.9, ax1 - 1.9, height - 1.5, -hz + back_d + 2.1, hz - 2.4, r=3.8),
        radius=0.42,
        n_sides=8,
        rep_cm=rep_cm,
    )

    _add_plush_upholstered_block(
        w,
        "cosima_seat",
        "navy_blue",
        sx0,
        sx1,
        base_h,
        seat_h - 1.6,
        -hz + back_d + 0.35,
        hz - 0.5,
        radius=6.2,
        top_crown=1.8,
        side_puff=0.5,
        wale_axis="x",
        rep_cm=rep_cm,
        nu=46,
        nv=42,
    )
    w.add_tube_along_curve(
        "cosima_seat_piping",
        "dkblue",
        _rounded_rect_piping(sx0 + 2.2, sx1 - 2.0, seat_h - 2.4, -hz + back_d + 2.2, hz - 2.5, r=4.2),
        radius=0.44,
        n_sides=8,
        rep_cm=rep_cm,
    )

    # Deep shadow cleft core between backrest, armrest & seat
    w.add_box("cosima_shadow_cleft", "dkblue", -hx + 4.0, hx - 4.0, base_h, seat_h - 4.5, -hz + back_d - 1.2, -hz + back_d + 1.2, rep_cm=rep_cm)

    # 3. Wide plush Bolia Cosima lounge back bolster pillow
    bc_x = 0.5 * (sx0 + sx1) + (3.5 if side == "left" else -3.5)
    bc_hw = 0.5 * (sx1 - sx0) - 7.5
    _add_soft_pillow(
        w,
        "cosima_back_pillow",
        "navy_blue",
        "dkblue",
        center=(bc_x, seat_h + 10.8, -hz + back_d + 9.2),
        half_extents=(bc_hw, 14.2, 8.2),
        yaw_deg=0.0,
        tilt_back_deg=15.0,
        rep_cm=rep_cm,
    )

    # 4. Angled corner scatter cushion nestled where armrest meets backrest
    corner_x = (ax1 + 14.5) if side == "left" else (ax0 - 14.5)
    corner_yaw = 34.0 if side == "left" else -34.0
    _add_soft_pillow(
        w,
        "cosima_corner_pillow",
        "navy_blue",
        "dkblue",
        center=(corner_x, seat_h + 11.2, -hz + back_d + 17.5),
        half_extents=(20.5, 13.8, 6.8),
        yaw_deg=corner_yaw,
        tilt_back_deg=13.0,
        rep_cm=rep_cm,
    )

    w.write(out_path)


# ==============================================================================
# 2. EHRENKIND PANORAMA-HAUSBETT 'LILLE' MIT BETTHIMMEL-SET (207 x 97.5 x 151)
# ==============================================================================

def _append_adapted_ccby_bedding(w: SmoothObjWriter, kura_obj_path: Path) -> None:
    """Extract the 10,554-face organic sculpted CC-BY mattress, sheet, pillow & duvet from `ikea_kura_baldachin_ccby.obj`,
    lower it from loft height (Y=78..102 cm) to floor-bed height (Y=15.8..39.8 cm), and mirror X so the sleeping pillow
    rests on the protected `+X` head side behind the front partial guard rail (matching the Ehrenkind Lille photo).
    """
    if not kura_obj_path.is_file():
        return
    src_lines = kura_obj_path.read_text(encoding="utf-8", errors="ignore").splitlines()
    src_verts: list[tuple[float, float, float]] = []
    cur_grp = ""
    cur_mtl = ""

    # Map original KURA bedding materials to recognized SH3D built-in slots
    mtl_map = {
        "silver": "silver",   # Mattress & fitted cotton sheet (#F7F5F0)
        "bone": "bone",       # Plush sleeping pillow (#EFE9DD)
        "bronze": "bone",     # Soft folded organic linen duvet (#EFE9DD)
    }

    vert_remap: dict[int, tuple[int, int, int]] = {}
    y_shift = -62.2  # 78.0 -> 15.8 cm (sits right on the 15.5 cm pine slatted base!)

    for line in src_lines:
        if line.startswith("v "):
            parts = line.split()
            src_verts.append((float(parts[1]), float(parts[2]), float(parts[3])))
        elif line.startswith("g "):
            cur_grp = line[2:].strip()
        elif line.startswith("usemtl "):
            cur_mtl = line[7:].strip()
        elif line.startswith("f ") and cur_grp.startswith("kura_bedding"):
            raw_idxs = [int(tok.split("/")[0]) - 1 for tok in line.split()[1:]]
            if len(raw_idxs) < 3:
                continue
            # Mirror X (`x -> -x`) so pillow moves from -X to +X; reverse winding to preserve outward normals!
            raw_idxs = list(reversed(raw_idxs))
            pts = []
            for idx in raw_idxs:
                sx, sy, sz = src_verts[idx]
                pts.append((-sx * 0.99, sy + y_shift, sz * 0.97))
            p0 = np.array(pts[0])
            p1 = np.array(pts[1])
            p2 = np.array(pts[2])
            fn = np.cross(p1 - p0, p2 - p0)
            fn_len = float(np.linalg.norm(fn))
            fn = fn / fn_len if fn_len > 1e-9 else np.array([0.0, 1.0, 0.0])

            ni = len(w.norms) + 1
            w.norms.append((float(fn[0]), float(fn[1]), float(fn[2])))
            out_mtl = mtl_map.get(cur_mtl, "bone")
            flist = w.faces.setdefault((cur_grp.replace("kura_", "lille_"), out_mtl), [])
            trip = []
            for idx, (px, py, pz) in zip(raw_idxs, pts):
                if idx not in vert_remap:
                    vi = len(w.verts) + 1
                    w.verts.append((px, py, pz))
                    ti = len(w.uvs) + 1
                    w.uvs.append(((px + 100.0) / 45.0, (pz + 50.0) / 45.0))
                    vert_remap[idx] = (vi, ti, ni)
                vi, ti, _ = vert_remap[idx]
                trip.append((vi, ti, ni))
            flist.append(trip)


def _add_crescent_cuddle_pillow(w: SmoothObjWriter) -> None:
    """Add the signature curved crescent/moon cuddle pillow ('Stillkissen / Hörnchen') leaning against the back slats."""
    n_arc = 30
    n_ring = 16
    s = np.linspace(-1.0, 1.0, n_arc)
    phi = np.linspace(0.0, 2.0 * math.pi, n_ring + 1)

    # Arching crescent centerline at X ~ +18 cm, Z ~ -31 cm, Y ~ 30..48 cm
    arch_ang = s * (0.82 * math.pi)
    R_arc = 16.5
    cx_c = 18.0 + R_arc * np.sin(arch_ang)
    cy_c = 30.5 + R_arc * (0.35 + 0.82 * np.cos(arch_ang * 0.65))
    cz_c = -32.5 + 3.5 * (s**2)
    centerline = np.stack([cx_c, cy_c, cz_c], axis=-1)

    # Tapered plump radius (thickest in middle 7.2 cm, tapering to rounded tips 1.6 cm)
    radii = 1.4 + 5.8 * np.maximum(0.0, 1.0 - s**2) ** 0.62
    w.add_tube_along_curve("lille_crescent_pillow", "sand_stone", centerline, radius=radii, n_sides=n_ring, rep_cm=32.0)


def _add_betthimmel_canopy(w: SmoothObjWriter, hx: float, hz: float, y_eave: float, y_ridge: float) -> None:
    """Build the sheer flowing cotton-voile Ehrenkind Betthimmel draped over the transverse ridge (`X = 0`),
    gliding down both long roof slopes (`X -> ±hx`) and splitting at each head/foot eave into front & back corner
    curtains tied with fabric ribbons around the 4 vertical corner posts at `Y = 48.5 cm`.
    """
    rep_cm = 42.0

    # 1. Upper roof-draped voile canopy (continuous over transverse ridge X = -101.8 .. +101.8, Z = -46.2 .. +46.2)
    nu_roof = 65
    nv_roof = 34
    u = np.linspace(-1.0, 1.0, nu_roof)  # -1 = foot eave (-X), 0 = center apex, +1 = head eave (+X)
    v = np.linspace(-1.0, 1.0, nv_roof)  # -1 = back (-Z), +1 = front (+Z)
    ug, vg = np.meshgrid(u, v, indexing="ij")

    x_eave_out = hx - 1.3  # 102.2 cm (wraps slightly around outer face of head/foot eaves beam)
    z_span = hz - 1.6      # 47.15 cm
    px = ug * x_eave_out
    pz = vg * z_span

    # Smooth ridge rounding near u=0 + natural catenary fabric sag ONLY between front/back rafters (zero wood intersection!)
    abs_u = np.sqrt(ug**2 + 0.0018) / math.sqrt(1.0018)
    y_linear = (y_ridge + 0.7) - ((y_ridge + 0.7) - (y_eave + 1.2)) * abs_u
    sag = -1.85 * np.sin(math.pi * np.clip(np.abs(ug), 0.0, 1.0)) * np.maximum(0.0, 1.0 - vg**2)
    pleats = 0.28 * np.sin(math.pi * vg * 7.0) * np.sin(math.pi * np.clip(np.abs(ug), 0.0, 1.0)) * np.maximum(0.0, 1.0 - vg**2)
    py = y_linear + sag + pleats

    pos_roof = np.stack([px, py, pz], axis=-1)
    uv_roof = np.stack([(px + hx) / rep_cm, (pz + hz) / rep_cm], axis=-1)
    w.add_grid_patch("betthimmel_roof_drape", "white", pos_roof, uv_roof, double_sided=False, flip_winding=True)

    # 2. Four corner gathered curtain panels (2 at -X foot end, 2 at +X head end; split at Z=0 at eave and gathered to each post!)
    y_tie = 48.5
    y_tail = 23.0
    nt = 34
    ns = 20
    t_param = np.linspace(0.0, 1.0, nt)  # 0 = eave (Y=96.2), 0.66 = knot at post (Y=48.5), 1.0 = loose flaring tail (Y=23.0)
    s_param = np.linspace(0.0, 1.0, ns)  # width across half-gable panel
    tg, sg = np.meshgrid(t_param, s_param, indexing="ij")

    t_knot = 0.66
    for sx_sign, end_tag in ((-1.0, "foot"), (1.0, "head")):
        post_x = sx_sign * (hx - 2.3)  # ±101.2
        eave_x = sx_sign * x_eave_out  # ±102.2
        for sz_sign, side_tag in ((-1.0, "back"), (1.0, "front")):
            post_z = sz_sign * (hz - 2.3)  # ±46.45
            # Vertical height profile from eave -> knot -> bottom tail
            y_curt = np.where(
                tg <= t_knot,
                (y_eave + 0.6) - ((y_eave + 0.6) - y_tie) * (tg / t_knot),
                y_tie - (y_tie - y_tail) * ((tg - t_knot) / (1.0 - t_knot)),
            )

            # At top (tg=0), curtain spans Z from center split (`0.04 * sz_sign * z_span`) out to corner (`sz_sign * z_span`).
            # At knot (`tg = t_knot`), fabric gathers tightly around the outer corner of `(post_x, post_z)`.
            # Below knot (`tg > t_knot`), loose tail flares gently outward & downward with soft cloth folds!
            gather = np.where(
                tg <= t_knot,
                1.0 - 0.88 * np.sin(0.5 * math.pi * np.clip(tg / t_knot, 0.0, 1.0)) ** 1.15,
                0.12 + 0.34 * np.maximum(0.0, (tg - t_knot) / (1.0 - t_knot)) ** 0.85,
            )

            z_top_inner = sz_sign * 1.5
            z_top_outer = sz_sign * z_span
            z_span_top = z_top_inner + sg * (z_top_outer - z_top_inner)
            z_knot_target = post_z + sz_sign * (2.6 + 1.1 * (sg - 0.5))

            z_curt = z_knot_target + gather * (z_span_top - z_knot_target)

            # X wraps slightly outward around the corner post + sinusoidal gathered pleats!
            pleat_amp = (0.35 + 1.15 * (1.0 - gather)) * np.sin(math.pi * sg * 5.0)
            billow_x = sx_sign * (1.8 * np.sin(math.pi * np.clip(tg / t_knot, 0.0, 1.0)) + 2.4 * np.maximum(0.0, (tg - t_knot) / (1.0 - t_knot)))
            x_curt = eave_x + billow_x + sx_sign * (0.8 * sg) + pleat_amp * 0.45
            z_curt = z_curt + sz_sign * (0.65 * (1.0 - sg) * (1.0 - gather)) + pleat_amp * 0.35

            pos_c = np.stack([x_curt, y_curt, z_curt], axis=-1)
            uv_c = np.stack([sg * (0.5 * depth_cm_ref() / rep_cm), (y_eave - y_curt) / rep_cm], axis=-1)
            flip = (sx_sign * sz_sign) < 0
            w.add_grid_patch(f"betthimmel_curtain_{end_tag}_{side_tag}", "white", pos_c, uv_c, double_sided=False, flip_winding=flip)

            # Tied fabric ribbon loop + dangling bow tails around each corner post at Y = y_tie
            ring_ang = np.linspace(0.0, 2.0 * math.pi, 18)
            rx_ring = post_x + sx_sign * 0.5 + 3.4 * np.cos(ring_ang)
            rz_ring = post_z + sz_sign * 0.5 + 3.4 * np.sin(ring_ang)
            ry_ring = np.full_like(rx_ring, y_tie)
            w.add_tube_along_curve(
                f"betthimmel_tie_{end_tag}_{side_tag}",
                "sand_stone",
                np.stack([rx_ring, ry_ring, rz_ring], axis=-1),
                radius=0.45,
                n_sides=8,
                rep_cm=rep_cm,
            )


def depth_cm_ref() -> float:
    return 97.5


def _add_wimpelkette_bunting(w: SmoothObjWriter, hx: float, hz: float, y_eave: float, y_ridge: float) -> None:
    """Add the 12-pennant Ehrenkind fabric bunting garland ('Wimpelkette') across the front Panorama gable (`+Z`)."""
    z_front = hz - 2.3  # +46.45 cm (right under the front pitched rafters!)
    palette = ["bronze", "navy_blue", "dkblue"]

    flag_idx = 0
    for slope_sign, tag in ((-1.0, "left"), (1.0, "right")):
        # Endpoints of cord along front rafter: from center apex (0, y_ridge - 4.2) to eave (slope_sign * 98.0, y_eave - 2.2)
        x_a, y_a = (slope_sign * 98.0, y_eave - 2.0) if slope_sign < 0 else (0.0, y_ridge - 4.2)
        x_b, y_b = (0.0, y_ridge - 4.2) if slope_sign < 0 else (slope_sign * 98.0, y_eave - 2.0)

        def _cord_xy(t_val: np.ndarray | float):
            xv = x_a + t_val * (x_b - x_a)
            yv = y_a + t_val * (y_b - y_a) - 3.6 * np.sin(math.pi * t_val)
            return xv, yv

        ts_cord = np.linspace(0.0, 1.0, 36)
        cx, cy = _cord_xy(ts_cord)
        cz = np.full_like(cx, z_front)
        w.add_tube_along_curve(f"wimpelkette_cord_{tag}", "sand_stone", np.stack([cx, cy, cz], axis=-1), radius=0.22, n_sides=6, rep_cm=20.0)

        # 6 triangular fabric pennants per slope = 12 pennants total!
        for k in range(6):
            t0 = 0.06 + k * 0.148
            t1 = t0 + 0.122
            tm = 0.5 * (t0 + t1)
            mtl = palette[flag_idx % len(palette)]
            flag_idx += 1

            # Build smooth 9x9 triangular/tapered cloth pennant grid hanging vertically with gentle fabric wave (single-sided = zero Z-fight!)
            nu_f, nv_f = 9, 9
            uf = np.linspace(0.0, 1.0, nu_f)  # 0 = top edge along cord, 1 = bottom pointed tip
            vf = np.linspace(-1.0, 1.0, nv_f)  # across flag width (shrinks to 0.02 at tip uf=1)
            ug, vg = np.meshgrid(uf, vf, indexing="ij")

            t_top = tm + 0.5 * (t1 - t0) * vg * (1.0 - 0.96 * ug)
            x_top, y_top = _cord_xy(t_top)
            drop_h = 15.2
            px = x_top
            py = y_top - ug * drop_h
            pz = z_front + 0.45 * np.sin(math.pi * ug) * np.cos(0.5 * math.pi * vg)
            pos_f = np.stack([px, py, pz], axis=-1)
            uv_f = np.stack([0.5 * (vg + 1.0), ug], axis=-1)
            w.add_grid_patch(f"wimpel_{flag_idx:02d}", mtl, pos_f, uv_f, double_sided=False)


def build_ehrenkind_hausbett_lille(
    out_path: Path,
    kura_bedding_source: Path,
    width: float = 207.0,
    depth: float = 97.5,
    height: float = 151.0,
) -> None:
    """Compile `ehrenkind_hausbett_lille_betthimmel.obj` (207.0 x 97.5 x 151.0 cm)."""
    w = SmoothObjWriter(
        "Ehrenkind Panorama-Hausbett Lille mit Betthimmel-Set & Wimpelkette (207x97.5x151 cm, Naturholz Kiefer)"
    )
    hx = 0.5 * width   # 103.5 cm
    hz = 0.5 * depth   # 48.75 cm
    post = 4.6         # 46 x 46 mm solid Scandinavian pine posts
    rail_th = 2.2      # 22 mm solid pine frame boards
    y_apron0, y_apron1 = 13.5, 22.0
    y_guard1 = 46.5
    y_guard_rail0 = 43.2
    y_eave = 95.8
    y_ridge = height   # 151.0 cm

    x_in = hx - post   # 98.9 cm
    z_in = hz - post   # 44.15 cm

    # 1. Four vertical corner posts (Y = 0 .. y_eave)
    for sx, tx in ((-1, "foot"), (1, "head")):
        x0 = -hx if sx < 0 else hx - post
        for sz, tz in ((-1, "back"), (1, "front")):
            z0 = -hz if sz < 0 else hz - post
            w.add_box(f"lille_post_{tx}_{tz}", "tan", x0, x0 + post, 0.0, y_eave, z0, z0 + post, grain_axis="y")

    # 2. Low floor-bed frame aprons (Y = 13.5 .. 22.0 cm) + internal pine slatted base ('Lattenrost')
    w.add_box("lille_apron_back", "tan", -x_in, x_in, y_apron0, y_apron1, -hz + 0.4, -hz + 0.4 + rail_th, grain_axis="x")
    w.add_box("lille_apron_front", "tan", -x_in, x_in, y_apron0, y_apron1, hz - 0.4 - rail_th, hz - 0.4, grain_axis="x")
    w.add_box("lille_apron_foot", "tan", -hx + 0.4, -hx + 0.4 + rail_th, y_apron0, y_apron1, -z_in, z_in, grain_axis="z")
    w.add_box("lille_apron_head", "tan", hx - 0.4 - rail_th, hx - 0.4, y_apron0, y_apron1, -z_in, z_in, grain_axis="z")

    for xs in np.linspace(-x_in + 6.0, x_in - 6.0, 16):
        w.add_box("lille_slat_base", "tan", float(xs - 3.2), float(xs + 3.2), 14.8, 16.3, -z_in + 0.5, z_in - 0.5, grain_axis="z")

    # 3. 3-Sided Panorama Fall-Protection Slat Railing + Partial Front Safety Guard (leaving ~93 cm entry opening on -X front!)
    # Top horizontal guard rails
    w.add_box("lille_guard_top_back", "tan", -x_in, x_in, y_guard_rail0, y_guard1, -hz + 0.6, -hz + 0.6 + rail_th, grain_axis="x")
    w.add_box("lille_guard_top_foot", "tan", -hx + 0.6, -hx + 0.6 + rail_th, y_guard_rail0, y_guard1, -z_in, z_in, grain_axis="z")
    w.add_box("lille_guard_top_head", "tan", hx - 0.6 - rail_th, hx - 0.6, y_guard_rail0, y_guard1, -z_in, z_in, grain_axis="z")

    # Front partial guard rail (X = -5.5 .. +x_in, matching photo where right/head ~55% has safety rail & left ~45% is open entry!)
    x_entry_post = -5.5
    w.add_box("lille_guard_front_post", "tan", x_entry_post, x_entry_post + 3.6, y_apron0, y_guard1, hz - 0.5 - rail_th - 0.4, hz - 0.3, grain_axis="y")
    w.add_box("lille_guard_front_top", "tan", x_entry_post + 3.6, x_in, y_guard_rail0, y_guard1, hz - 0.6 - rail_th, hz - 0.6, grain_axis="x")
    w.add_box("lille_guard_front_bot", "tan", x_entry_post + 3.6, x_in, y_apron1 + 1.4, y_apron1 + 4.2, hz - 0.6 - rail_th, hz - 0.6, grain_axis="x")

    slat_w = 4.0
    slat_th = 1.6
    # Back vertical flat slats (17 slats)
    for xs in np.linspace(-x_in + 8.0, x_in - 8.0, 17):
        w.add_box("lille_slat_back", "tan", float(xs - 0.5 * slat_w), float(xs + 0.5 * slat_w), y_apron1, y_guard_rail0, -hz + 0.9, -hz + 0.9 + slat_th, grain_axis="y")
    # Head & foot end vertical flat slats (7 slats each)
    for zs in np.linspace(-z_in + 6.5, z_in - 6.5, 7):
        w.add_box("lille_slat_foot", "tan", -hx + 0.9, -hx + 0.9 + slat_th, y_apron1, y_guard_rail0, float(zs - 0.5 * slat_w), float(zs + 0.5 * slat_w), grain_axis="y")
        w.add_box("lille_slat_head", "tan", hx - 0.9 - slat_th, hx - 0.9, y_apron1, y_guard_rail0, float(zs - 0.5 * slat_w), float(zs + 0.5 * slat_w), grain_axis="y")
    # Front partial guard vertical flat slats (9 slats)
    for xs in np.linspace(x_entry_post + 10.5, x_in - 7.5, 9):
        w.add_box("lille_slat_front", "tan", float(xs - 0.5 * slat_w), float(xs + 0.5 * slat_w), y_apron1 + 4.2, y_guard_rail0, hz - 0.9 - slat_th, hz - 0.9, grain_axis="y")

    # 4. Transverse Panorama Gable Roof (Head & foot eaves beams + 4 pitched rafters + transverse central ridge beam!)
    w.add_box("lille_eave_foot", "tan", -hx, -hx + post, y_eave - 4.2, y_eave, -z_in, z_in, grain_axis="z")
    w.add_box("lille_eave_head", "tan", hx - post, hx, y_eave - 4.2, y_eave, -z_in, z_in, grain_axis="z")
    w.add_box("lille_ridge_beam", "tan", -2.3, 2.3, y_ridge - 4.6, y_ridge, -hz, hz, grain_axis="z")

    for sz, tz in ((-1, "back"), (1, "front")):
        zc = -hz + 0.5 * post if sz < 0 else hz - 0.5 * post
        w.add_oriented_beam(
            f"lille_rafter_foot_{tz}",
            "tan",
            (-hx + 0.5 * post, y_eave - 2.0, zc),
            (-1.2, y_ridge - 2.2, zc),
            width_perp=post - 0.2,
            height_perp=4.3,
            up_hint=(0.0, 1.0, 0.0),
        )
        w.add_oriented_beam(
            f"lille_rafter_head_{tz}",
            "tan",
            (hx - 0.5 * post, y_eave - 2.0, zc),
            (1.2, y_ridge - 2.2, zc),
            width_perp=post - 0.2,
            height_perp=4.3,
            up_hint=(0.0, 1.0, 0.0),
        )

    # 5. Cozy organic CC-BY floor-level bedding + crescent cuddle pillow
    _append_adapted_ccby_bedding(w, kura_bedding_source)
    _add_crescent_cuddle_pillow(w)

    # 6. Ehrenkind Betthimmel-Set (flowing cream-sand cotton Voile canopy + 4 corner post ties + 12-flag Wimpelkette)
    _add_betthimmel_canopy(w, hx=hx, hz=hz, y_eave=y_eave, y_ridge=y_ridge)
    _add_wimpelkette_bunting(w, hx=hx, hz=hz, y_eave=y_eave, y_ridge=y_ridge)

    w.write(out_path)


# ==============================================================================
# 3. KEUCO ROYAL LUMOS 14313 WANDEINBAU-SPIEGELSCHRANK 90 CM MIT LED-RANDLICHT
# ==============================================================================

def build_keuco_royal_lumos_90(
    out_path: Path,
    width: float = 90.0,
    height: float = 67.5,
    depth: float = 33.8,
) -> None:
    """Build `keuco_royal_lumos_90.obj` (KEUCO ROYAL LUMOS 14313 Wandeinbau-Spiegelschrank 900 mm):
      - Flush/semi-recessed at Gaubenwand (`+Z` faces West into Bad; rear `Z = -16.9 .. +15.4` encloses the 32.3 cm
        Vorwand shelf back to `x = 1400.0`, front `Z = +15.4 .. +16.9` is the slim 15 mm silver-anodized aluminum frame).
      - 3-sided wrap-around glowing satin LED perimeter light frame (`g opal_led_rim`, 1.8 cm wide on left, top & right).
      - 2 frameless crystal double-mirror doors (`g sweethome3d_window_mirror`) with crisp 2.6 mm center shadow gap.
      - Open illuminated lower shelf niche (`H = 11.4 cm`) across full width with mirrored rear wall, dark anodized
        glass shelf floor, upper niche LED light strip + bottom washbasin downlight, and minimalist cosmetic flacons.
    """
    w = SmoothObjWriter(
        "KEUCO ROYAL LUMOS 14313 Wandeinbau-Spiegelschrank 90x67.5 cm mit umlaufendem LED-Randlicht & Ablagefach"
    )
    hx = 0.5 * width   # 45.0 cm
    hz = 0.5 * depth   # 16.9 cm
    z_gaube = hz - 1.5  # +15.4 cm (exact plane of Gaubenwand x = 1367.7 cm; front frame projects 1.5 cm to +16.9)

    bezel = 0.35       # Razor-thin 3.5 mm silver-anodized aluminum outer bezel
    led_w = 1.85       # 18.5 mm wrap-around satin-opal LED light frame (left, top, right)
    x_in = hx - bezel - led_w       # 42.8 cm (inner edge of LED frame)
    y_top_in = height - bezel - led_w  # 65.3 cm
    y_niche0 = 0.85
    y_niche1 = 11.8
    y_door0 = 12.45
    z_niche_back = 2.4  # 13.0 cm usable open shelf depth

    # 1. Rear built-in Vorwand enclosure (clean matte RAL-9016 side/top/back casing sitting on the 120 cm tiled ledge)
    w.add_box("lumos_rear_casing_back", "white", -hx + 0.1, hx - 0.1, 0.0, height - 0.1, -hz, -hz + 1.5)
    w.add_box("lumos_rear_casing_left", "white", -hx + 0.1, -hx + 1.8, 0.0, height - 0.1, -hz + 1.5, z_gaube)
    w.add_box("lumos_rear_casing_right", "white", hx - 1.8, hx - 0.1, 0.0, height - 0.1, -hz + 1.5, z_gaube)
    w.add_box("lumos_rear_casing_top", "white", -hx + 1.8, hx - 1.8, height - 1.6, height - 0.1, -hz + 1.5, z_gaube)
    w.add_box("lumos_inner_divider", "charcoal", -x_in, x_in, y_niche1, height - 1.6, z_niche_back - 1.0, z_gaube + 0.2)

    # 2. Slim 15 mm silver-anodized KEUCO extruded aluminum outer perimeter bezel (`alu_frame`)
    w.add_box("alu_frame_left", "silver", -hx, -hx + bezel, 0.0, height, z_gaube, hz)
    w.add_box("alu_frame_right", "silver", hx - bezel, hx, 0.0, height, z_gaube, hz)
    w.add_box("alu_frame_top", "silver", -hx + bezel, hx - bezel, height - bezel, height, z_gaube, hz)
    w.add_box("alu_frame_bot", "silver", -hx + bezel, hx - bezel, 0.0, y_niche0, z_gaube, hz)
    w.add_box("alu_frame_mid_shelf", "silver", -x_in, x_in, y_niche1, y_door0, z_gaube - 0.2, hz - 0.15)

    # Inner slim aluminum trim separating LED light frame from mirror doors & open niche
    trim_in = 0.22
    w.add_box("alu_frame_in_l", "silver", -x_in - trim_in, -x_in, y_niche0, y_top_in + trim_in, z_gaube + 0.2, hz - 0.12)
    w.add_box("alu_frame_in_r", "silver", x_in, x_in + trim_in, y_niche0, y_top_in + trim_in, z_gaube + 0.2, hz - 0.12)
    w.add_box("alu_frame_in_t", "silver", -x_in, x_in, y_top_in, y_top_in + trim_in, z_gaube + 0.2, hz - 0.12)

    # 3. Signature 3-sided wrap-around glowing satin-opal LED perimeter frame (`g opal_led_rim`)
    # Recessed 1.2 mm behind the aluminum bezel for crisp glare-free architectural light framing
    z_led0, z_led1 = z_gaube + 0.15, hz - 0.12
    w.add_box("opal_led_rim", "bone", -hx + bezel, -x_in - trim_in, y_niche0, height - bezel, z_led0, z_led1)
    w.add_box("opal_led_rim", "bone", x_in + trim_in, hx - bezel, y_niche0, height - bezel, z_led0, z_led1)
    w.add_box("opal_led_rim", "bone", -x_in - trim_in, x_in + trim_in, y_top_in + trim_in, height - bezel, z_led0, z_led1)

    # 4. Two frameless Crystal Double-Mirror Doors (`g sweethome3d_window_mirror` - exact SH3D mirror group name!)
    gap_mid = 0.14  # 2.8 mm center vertical shadow gap between left & right mirror doors
    w.add_box("door_backing_l", "charcoal", -x_in + 0.08, -gap_mid, y_door0 + 0.08, y_top_in - 0.08, z_gaube + 0.2, hz - 0.28)
    w.add_box("door_backing_r", "charcoal", gap_mid, x_in - 0.08, y_door0 + 0.08, y_top_in - 0.08, z_gaube + 0.2, hz - 0.28)
    w.add_box("sweethome3d_window_mirror", "silver", -x_in + 0.08, -gap_mid, y_door0 + 0.08, y_top_in - 0.08, hz - 0.28, hz - 0.04)
    w.add_box("sweethome3d_window_mirror", "silver", gap_mid, x_in - 0.08, y_door0 + 0.08, y_top_in - 0.08, hz - 0.28, hz - 0.04)

    # 5. Open Illuminated Lower Shelf Niche (`Y = 0.85 .. 11.8 cm`, mirrored back + smoked shelf + recessed LED ceiling)
    w.add_box("niche_floor_glass", "charcoal", -x_in, x_in, y_niche0, y_niche0 + 0.55, z_niche_back, hz - 0.18)
    w.add_box("niche_side_l", "silver", -x_in, -x_in + 0.35, y_niche0 + 0.55, y_niche1, z_niche_back, z_gaube + 0.2)
    w.add_box("niche_side_r", "silver", x_in - 0.35, x_in, y_niche0 + 0.55, y_niche1, z_niche_back, z_gaube + 0.2)
    w.add_box("sweethome3d_window_mirror", "silver", -x_in + 0.35, x_in - 0.35, y_niche0 + 0.55, y_niche1 - 0.45, z_niche_back, z_niche_back + 0.35)
    # Recessed LED ceiling inside open shelf niche + downward washbasin light bar
    w.add_box("opal_led_rim", "bone", -x_in + 1.2, x_in - 1.2, y_niche1 - 0.42, y_niche1, z_niche_back + 1.5, z_gaube - 0.6)
    w.add_box("opal_led_rim", "bone", -x_in + 3.0, x_in - 3.0, 0.0, 0.22, z_gaube + 0.25, hz - 0.35)

    # Minimalist cosmetic glass flacon & small cream jar inside the illuminated open shelf
    y_sh = y_niche0 + 0.55
    flacon_curve = np.array([[-24.0, y_sh, 9.5], [-24.0, y_sh + 6.2, 9.5]], dtype=np.float64)
    flacon_cap = np.array([[-24.0, y_sh + 6.2, 9.5], [-24.0, y_sh + 8.0, 9.5]], dtype=np.float64)
    jar_curve = np.array([[22.0, y_sh, 9.8], [22.0, y_sh + 3.6, 9.8]], dtype=np.float64)
    w.add_tube_along_curve("niche_flacon_body", "white", flacon_curve, radius=1.8, n_sides=16)
    w.add_tube_along_curve("alu_frame_flacon_cap", "silver", flacon_cap, radius=0.85, n_sides=14)
    w.add_tube_along_curve("niche_cream_jar", "white", jar_curve, radius=2.4, n_sides=16)

    w.write(out_path)


# ==============================================================================
# 4. MASS-SPIEGELSCHRANK UNTER 40.36° DACHSCHRAEGE MIT UMLAUFENDEM LED-RAHMEN
# ==============================================================================

def _add_extruded_xy_poly(
    w: SmoothObjWriter,
    group: str,
    mtl: str,
    poly_xy: list[tuple[float, float]],
    z0: float,
    z1: float,
    rep_cm: float = 80.0,
) -> None:
    """Extrude a convex CCW 2D polygon `(x, y)` in XY along `Z = z0 .. z1` with crisp outward normals & UVs."""
    n = len(poly_xy)
    if n < 3:
        return
    # Ensure CCW winding in XY so front (+Z) face has outward normal (0, 0, +1)
    area2 = sum(poly_xy[i][0] * poly_xy[(i + 1) % n][1] - poly_xy[(i + 1) % n][0] * poly_xy[i][1] for i in range(n))
    pts = list(poly_xy) if area2 > 0 else list(reversed(poly_xy))

    flist = w.faces.setdefault((group, mtl), [])
    # Front (+Z) fan of quads/tris & Back (-Z)
    nf = len(w.norms) + 1
    w.norms.append((0.0, 0.0, 1.0))
    nb = len(w.norms) + 1
    w.norms.append((0.0, 0.0, -1.0))

    front_ring = []
    back_ring = []
    for px, py in pts:
        vf = len(w.verts) + 1
        w.verts.append((px, py, z1))
        tf = len(w.uvs) + 1
        w.uvs.append((px / rep_cm, py / rep_cm))
        front_ring.append((vf, tf, nf))

        vb = len(w.verts) + 1
        w.verts.append((px, py, z0))
        tb = len(w.uvs) + 1
        w.uvs.append((px / rep_cm, py / rep_cm))
        back_ring.append((vb, tb, nb))

    for i in range(1, n - 1):
        flist.append([front_ring[0], front_ring[i], front_ring[i + 1]])
        flist.append([back_ring[0], back_ring[i + 1], back_ring[i]])

    # Perimeter side quads
    for i in range(n):
        j = (i + 1) % n
        x0, y0 = pts[i]
        x1, y1 = pts[j]
        dx, dy = x1 - x0, y1 - y0
        elen = math.hypot(dx, dy)
        if elen < 1e-6:
            continue
        # Outward 2D normal for CCW edge (dx, dy) is (dy, -dx) / elen
        ns = len(w.norms) + 1
        w.norms.append((dy / elen, -dx / elen, 0.0))
        quad_pts = [(x0, y0, z0), (x1, y1, z0), (x1, y1, z1), (x0, y0, z1)]
        uv_pts = [(0.0, z0 / rep_cm), (elen / rep_cm, z0 / rep_cm), (elen / rep_cm, z1 / rep_cm), (0.0, z1 / rep_cm)]
        trip = []
        for (qx, qy, qz), (uu, vv) in zip(quad_pts, uv_pts):
            vi = len(w.verts) + 1
            w.verts.append((qx, qy, qz))
            ti = len(w.uvs) + 1
            w.uvs.append((uu, vv))
            trip.append((vi, ti, ns))
        flist.append(trip)


def _add_extruded_ring_strip(
    w: SmoothObjWriter,
    group: str,
    mtl: str,
    outer_ccw: list[tuple[float, float]],
    inner_ccw: list[tuple[float, float]],
    z0: float,
    z1: float,
) -> None:
    """Build a closed N-sided frame/ring (`outer_ccw[i] -> inner_ccw[i]` quads) extruded from `z0` to `z1`."""
    n = len(outer_ccw)
    for i in range(n):
        j = (i + 1) % n
        quad = [outer_ccw[i], outer_ccw[j], inner_ccw[j], inner_ccw[i]]
        _add_extruded_xy_poly(w, group, mtl, quad, z0, z1)


def _inset_pentagon(
    x_l: float,
    x_r: float,
    y_b: float,
    y_t: float,
    x_knee: float,
    slope_tan: float,
    inset: float,
) -> list[tuple[float, float]]:
    """Inset the 5-vertex CCW sloped cabinet pentagon `(x_l, y_b) -> (x_r, y_b) -> (x_r, y_r) -> (x_knee, y_t) -> (x_l, y_t)`
    by perpendicular distance `inset` on all 5 edges!
     Sloped top-right line satisfies: `slope_tan * x + y = slope_tan * x_knee + y_t = C0`.
     Moving inward by perpendicular distance `inset` shifts `C = C0 - inset * sqrt(1 + slope_tan^2)`.
    """
    c0 = slope_tan * x_knee + y_t
    c_in = c0 - inset * math.hypot(1.0, slope_tan)
    xl = x_l + inset
    xr = x_r - inset
    yb = y_b + inset
    yt = y_t - inset
    xk_in = (c_in - yt) / slope_tan
    yr_in = c_in - slope_tan * xr
    return [
        (xl, yb),
        (xr, yb),
        (xr, max(yb + 0.4, yr_in)),
        (xk_in, yt),
        (xl, yt),
    ]


def build_sloped_led_mirror_cabinet(
    out_path: Path,
    width: float = 170.0,   # y_world = 746.0 .. 916.0 cm (centered at y = 831.0 cm)
    height: float = 83.8,   # Z_world = 120.2 .. 204.0 cm (2.2 cm clean shadow reveal under 40.36° Dachschräge!)
    depth: float = 33.8,    # x_world = 1366.2 .. 1400.0 cm (flush with Gaubenwand x = 1367.7 cm!)
    slope_tan: float = 0.85,
) -> None:
    """Build `bad_spiegelschrank_dachschraege_led.obj`: custom built-in bathroom mirror cabinet extending right under
    the 40.36° Dachschräge with a continuous 5-sided wrap-around glowing satin-opal LED perimeter light frame
    ('Spiegelschrank der unter die Dachschräge geht, mit umlaufendem Lichtrahmen') and 3 crystal mirror doors.
    """
    w = SmoothObjWriter(
        "Mass-Spiegelschrank Bad unter 40.36-Grad-Dachschraege mit umlaufendem 5-seitigem LED-Lichtrahmen (170x83.8 cm)"
    )
    hx = 0.5 * width    # 85.0 cm (-85 -> y=746.0, +85 -> y=916.0; washbasin center y=798.0 is at x_local = -33.0!)
    hz = 0.5 * depth    # 16.9 cm (+15.4 = Gaubenwand x=1367.7, +16.9 = front bezel x=1366.2, -16.9 = rear wall x=1400.0)
    z_gaube = hz - 1.5  # +15.4 cm
    x_knee = -7.06      # y_world = 823.94 cm where Z=204.0 meets (z_slope(y) - 2.2 cm)

    p_outer = _inset_pentagon(-hx, hx, 0.0, height, x_knee, slope_tan, 0.0)
    p_bezel_in = _inset_pentagon(-hx, hx, 0.0, height, x_knee, slope_tan, 0.36)
    p_led_in = _inset_pentagon(-hx, hx, 0.0, height, x_knee, slope_tan, 0.36 + 1.90)
    p_trim_in = _inset_pentagon(-hx, hx, 0.0, height, x_knee, slope_tan, 0.36 + 1.90 + 0.24)

    # 1. Enclosed rear built-in corpus sitting on the 120 cm Neogres-tiled Abkofferung right under the 40.36° roof slope
    p_corpus = _inset_pentagon(-hx, hx, 0.0, height, x_knee, slope_tan, 0.08)
    _add_extruded_xy_poly(w, "sloped_cab_corpus", "white", p_corpus, -hz, z_gaube)
    _add_extruded_xy_poly(w, "sloped_cab_backing", "charcoal", p_trim_in, z_gaube, hz - 0.30)

    # 2. Outer 3.6 mm & inner 2.4 mm silver-anodized extruded aluminum perimeter frame (`alu_frame`)
    _add_extruded_ring_strip(w, "alu_frame", "silver", p_outer, p_bezel_in, z_gaube, hz)
    _add_extruded_ring_strip(w, "alu_frame", "silver", p_led_in, p_trim_in, z_gaube + 0.20, hz - 0.10)

    # 3. Continuous 5-sided wrap-around glowing satin-opal LED perimeter light frame (`g opal_led_rim`)!
    _add_extruded_ring_strip(w, "opal_led_rim", "bone", p_bezel_in, p_led_in, z_gaube + 0.18, hz - 0.12)
    # Recessed downward washbasin LED strip under the washbasin zone (`x_local = -78 .. +12`)
    w.add_box("opal_led_rim", "bone", -78.0, 12.0, 0.0, 0.20, z_gaube - 1.8, z_gaube - 0.3)

    # 4. Three crystal mirror doors (`g sweethome3d_window_mirror`) aligned with the 90 cm double-faucet washbasin:
    #    - Joint 1 at x_local = -33.0 (y_world = 798.0 cm, exact centerline between the 2 washbasin faucets!)
    #    - Joint 2 at x_local = +12.0 (y_world = 843.0 cm, exact South edge of the 90 cm washbasin!)
    c_door = slope_tan * p_trim_in[3][0] + p_trim_in[3][1]
    xl_d = p_trim_in[0][0] + 0.08
    xr_d = p_trim_in[1][0] - 0.08
    yb_d = p_trim_in[0][1] + 0.08
    yt_d = p_trim_in[3][1] - 0.08
    xk_d = (c_door - 0.10 - yt_d) / slope_tan

    def y_top_at(xv: float) -> float:
        return yt_d if xv <= xk_d else max(yb_d + 0.3, (c_door - 0.10) - slope_tan * xv)

    j1 = -33.0  # y_world = 798.0 cm
    j2 = +12.0  # y_world = 843.0 cm
    gap = 0.15  # 3.0 mm crisp vertical shadow gap between mirror doors

    # Door 1: Left rectangular mirror door `[xl_d .. j1 - gap]`
    poly_d1 = [(xl_d, yb_d), (j1 - gap, yb_d), (j1 - gap, yt_d), (xl_d, yt_d)]
    _add_extruded_xy_poly(w, "sweethome3d_window_mirror", "silver", poly_d1, hz - 0.30, hz - 0.05)

    # Door 2: Center pentagonal mirror door `[j1 + gap .. j2 - gap]` (flat top turning into 40.36° slope at xk_d!)
    poly_d2 = [
        (j1 + gap, yb_d),
        (j2 - gap, yb_d),
        (j2 - gap, y_top_at(j2 - gap)),
        (xk_d, yt_d),
        (j1 + gap, yt_d),
    ]
    _add_extruded_xy_poly(w, "sweethome3d_window_mirror", "silver", poly_d2, hz - 0.30, hz - 0.05)

    # Door 3: Right trapezoidal sloped mirror door `[j2 + gap .. xr_d]` extending deep under the 40.36° Dachschräge!
    poly_d3 = [
        (j2 + gap, yb_d),
        (xr_d, yb_d),
        (xr_d, y_top_at(xr_d)),
        (j2 + gap, y_top_at(j2 + gap)),
    ]
    _add_extruded_xy_poly(w, "sweethome3d_window_mirror", "silver", poly_d3, hz - 0.30, hz - 0.05)

    w.write(out_path)


# ==============================================================================
# 5. WEIDENKORB MIT KLOPAPIERROLLEN (WC NEBEN DEM FENSTER, 29 x 26 x 25 CM)
# ==============================================================================

def _add_toilet_paper_roll(
    w: SmoothObjWriter,
    idx: int,
    center: tuple[float, float, float],
    tilt_x_deg: float = 0.0,
    tilt_z_deg: float = 0.0,
    yaw_deg: float = 0.0,
    r_outer: float = 5.7,
    r_core_out: float = 2.15,
    r_core_in: float = 1.92,
    roll_h: float = 9.8,
) -> None:
    """Add a realistic 3D toilet paper roll (soft quilted white paper cylinder, layered end faces, kraft cardboard tube
    & dark hollow core interior) at `center` with arbitrary 3D orientation."""
    rx = math.radians(tilt_x_deg)
    rz = math.radians(tilt_z_deg)
    ry = math.radians(yaw_deg)
    cx, sx = math.cos(rx), math.sin(rx)
    cz, sz = math.cos(rz), math.sin(rz)
    cy, sy = math.cos(ry), math.sin(ry)

    def _xf(px: np.ndarray, py: np.ndarray, pz: np.ndarray) -> np.ndarray:
        # Rotate around X, then Z, then Y, and translate to center
        y1 = py * cx - pz * sx
        z1 = py * sx + pz * cx
        x2 = px * cz - y1 * sz
        y2 = px * sz + y1 * cz
        x3 = x2 * cy + z1 * sy + center[0]
        y3 = y2 + center[1]
        z3 = -x2 * sy + z1 * cy + center[2]
        return np.stack([x3, y3, z3], axis=-1)

    n_th = 32
    n_h = 10
    th = np.linspace(0.0, 2.0 * math.pi, n_th)
    ys = np.linspace(-0.5 * roll_h, 0.5 * roll_h, n_h)
    tg, yg = np.meshgrid(th, ys, indexing="ij")

    # Subtle soft-tissue plumpness & gentle paper sheet edge bevel
    edge_soft = 1.0 - 0.028 * (np.abs(yg) / (0.5 * roll_h)) ** 4
    r_paper = r_outer * edge_soft * (1.0 + 0.008 * np.sin(3.0 * tg))
    pos_out = _xf(r_paper * np.cos(tg), yg, r_paper * np.sin(tg))
    uv_out = np.stack([(r_outer * tg) / 16.0, (yg + 0.5 * roll_h) / 16.0], axis=-1)
    w.add_grid_patch(f"tp_roll_{idx}_outer", "white", pos_out, uv_out, flip_winding=True)

    # Top & bottom annular paper end faces (`r_core_out .. r_outer`) with subtle concentric ply rings
    rs = np.linspace(r_core_out, r_outer * 0.972, 8)
    tg_e, rg_e = np.meshgrid(th, rs, indexing="ij")
    ply_ripple = 0.06 * np.sin(rg_e * 9.0)
    for sign_y, tag in ((1.0, "top"), (-1.0, "bot")):
        ye = sign_y * (0.5 * roll_h - 0.05) + sign_y * ply_ripple
        pos_end = _xf(rg_e * np.cos(tg_e), ye, rg_e * np.sin(tg_e))
        uv_end = np.stack([rg_e * np.cos(tg_e) / 12.0, rg_e * np.sin(tg_e) / 12.0], axis=-1)
        w.add_grid_patch(f"tp_roll_{idx}_end_{tag}", "bone", pos_end, uv_end, flip_winding=(sign_y < 0))

        # Kraft cardboard core rim (`r_core_in .. r_core_out`) protruding 0.8 mm cleanly inside paper roll
        rs_c = np.linspace(r_core_in, r_core_out, 3)
        tg_c, rg_c = np.meshgrid(th, rs_c, indexing="ij")
        yc = np.full_like(rg_c, sign_y * (0.5 * roll_h + 0.03))
        pos_crim = _xf(rg_c * np.cos(tg_c), yc, rg_c * np.sin(tg_c))
        uv_crim = np.stack([tg_c / (2.0 * math.pi), (rg_c - r_core_in) / 2.0], axis=-1)
        w.add_grid_patch(f"tp_roll_{idx}_corerim_{tag}", "bronze", pos_crim, uv_crim, flip_winding=(sign_y < 0))

    # Inner kraft cardboard cylinder wall (`r_core_in`, facing inward toward center axis!)
    ys_c = np.linspace(-0.5 * roll_h, 0.5 * roll_h, 5)
    tg_in, yg_in = np.meshgrid(th, ys_c, indexing="ij")
    pos_cin = _xf(r_core_in * np.cos(tg_in), yg_in, r_core_in * np.sin(tg_in))
    uv_cin = np.stack([tg_in / math.pi, (yg_in + 0.5 * roll_h) / 10.0], axis=-1)
    w.add_grid_patch(f"tp_roll_{idx}_core_inner", "bronze", pos_cin, uv_cin, flip_winding=False)

    # Dark recessed shadow disk mid-way inside tube so hollow center reads dark & deep
    rs_d = np.linspace(0.02, r_core_in * 0.98, 3)
    tg_d, rg_d = np.meshgrid(th, rs_d, indexing="ij")
    pos_dark = _xf(rg_d * np.cos(tg_d), np.zeros_like(rg_d), rg_d * np.sin(tg_d))
    w.add_grid_patch(f"tp_roll_{idx}_core_shadow", "charcoal", pos_dark, np.zeros((*rg_d.shape, 2)), flip_winding=False)


def build_wicker_toilet_paper_basket(out_path: Path) -> None:
    """Build `wicker_toilet_paper_basket.obj` (woven natural willow Weidenkorb filled with 6 toilet paper rolls)."""
    w = SmoothObjWriter("Geflochtener Weidenkorb mit Klopapierrollen (29x26x25 cm)")
    rep_cm = 16.0
    h_basket = 17.8

    # 1. Woven oval flared willow basket wall (outer & inner surfaces with 3D basketweave relief)
    n_u = 64
    n_v = 28
    th = np.linspace(0.0, 2.0 * math.pi, n_u)
    vf = np.linspace(0.0, 1.0, n_v)
    tg, vg = np.meshgrid(th, vf, indexing="ij")

    # Gentle organic flare from oval base (rx=10.4, rz=9.2) to wider top opening (rx=13.8, rz=12.3)
    flare = vg**0.78
    rx_mid = 10.4 + 3.4 * flare
    rz_mid = 9.2 + 3.1 * flare
    py = vg * h_basket

    # 3D woven willow relief: 20 vertical stakes around perimeter x 16 horizontal willow rows
    weave_3d = 0.24 * np.sin(16.0 * math.pi * vg) * np.cos(20.0 * tg) + 0.14 * np.cos(32.0 * math.pi * vg)
    wall_half_th = 0.55

    for sign_w, tag, flip_w in ((1.0, "outer", True), (-1.0, "inner", False)):
        rx_s = rx_mid + sign_w * (wall_half_th + weave_3d * 0.7)
        rz_s = rz_mid + sign_w * (wall_half_th + weave_3d * 0.7)
        pos_w = np.stack([rx_s * np.cos(tg), py, rz_s * np.sin(tg)], axis=-1)
        perim_approx = 12.2 * tg
        uv_w = np.stack([perim_approx / rep_cm, py / rep_cm], axis=-1)
        w.add_grid_patch(f"wicker_wall_{tag}", "tan", pos_w, uv_w, flip_winding=flip_w)

    # Woven basket floor disk
    rs_b = np.linspace(0.1, 1.0, 8)
    tg_b, rg_b = np.meshgrid(th, rs_b, indexing="ij")
    pos_bot = np.stack([10.4 * rg_b * np.cos(tg_b), np.full_like(rg_b, 0.7), 9.2 * rg_b * np.sin(tg_b)], axis=-1)
    uv_bot = np.stack([10.4 * rg_b * np.cos(tg_b) / rep_cm, 9.2 * rg_b * np.sin(tg_b) / rep_cm], axis=-1)
    w.add_grid_patch("wicker_floor_in", "tan", pos_bot, uv_bot, flip_winding=False)
    pos_bot_out = pos_bot.copy()
    pos_bot_out[..., 1] = 0.0
    w.add_grid_patch("wicker_floor_out", "tan", pos_bot_out, uv_bot, flip_winding=True)

    # 2. Thick braided willow rope top rim (`Y = h_basket`) + two arched braided side carry handles!
    rim_pts = np.stack([13.85 * np.cos(th), np.full_like(th, h_basket + 0.35), 12.35 * np.sin(th)], axis=-1)
    w.add_tube_along_curve("wicker_braided_rim", "tan", rim_pts, radius=0.92, n_sides=12, rep_cm=rep_cm)

    for sign_x, htag in ((-1.0, "left"), (1.0, "right")):
        s_h = np.linspace(-1.0, 1.0, 22)
        ang_h = (0.0 if sign_x > 0 else math.pi) + s_h * 0.34
        hx_c = 13.95 * np.cos(ang_h)
        hz_c = 12.45 * np.sin(ang_h)
        hy_c = (h_basket + 0.4) + 3.6 * np.cos(0.5 * math.pi * s_h) ** 1.2
        w.add_tube_along_curve(f"wicker_handle_{htag}", "tan", np.stack([hx_c, hy_c, hz_c], axis=-1), radius=0.68, n_sides=10, rep_cm=rep_cm)

    # 3. Six fluffy white toilet paper rolls stacked naturally inside & peeking above the woven willow basket
    # Lower layer tucked cleanly inside basket base
    _add_toilet_paper_roll(w, 1, center=(-3.5, 6.6, -1.5), tilt_x_deg=4.0, tilt_z_deg=-3.0, yaw_deg=15.0, r_outer=5.3)
    _add_toilet_paper_roll(w, 2, center=(3.6, 6.6, 1.4), tilt_x_deg=-4.0, tilt_z_deg=5.0, yaw_deg=-20.0, r_outer=5.3)
    # Upper visible layer peeking proudly above the 18.2 cm braided rim (showing both upright & tilted cores!)
    _add_toilet_paper_roll(w, 3, center=(-4.8, 15.8, 2.5), tilt_x_deg=16.0, tilt_z_deg=12.0, yaw_deg=24.0, r_outer=5.5)
    _add_toilet_paper_roll(w, 4, center=(4.7, 16.0, -2.2), tilt_x_deg=-14.0, tilt_z_deg=-15.0, yaw_deg=-18.0, r_outer=5.5)
    _add_toilet_paper_roll(w, 5, center=(0.4, 17.6, 3.8), tilt_x_deg=64.0, tilt_z_deg=10.0, yaw_deg=16.0, r_outer=5.5)
    _add_toilet_paper_roll(w, 6, center=(-0.3, 18.3, -4.0), tilt_x_deg=-22.0, tilt_z_deg=8.0, yaw_deg=42.0, r_outer=5.5)

    w.write(out_path)


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    left_p = ASSETS_DIR / "bolia_cosima_left.obj"
    right_p = ASSETS_DIR / "bolia_cosima_right.obj"
    lille_p = ASSETS_DIR / "ehrenkind_hausbett_lille_betthimmel.obj"
    lumos_p = ASSETS_DIR / "keuco_royal_lumos_90.obj"
    sloped_led_p = ASSETS_DIR / "bad_spiegelschrank_dachschraege_led.obj"
    basket_p = ASSETS_DIR / "wicker_toilet_paper_basket.obj"
    kura_src = ASSETS_DIR / "ikea_kura_baldachin_ccby.obj"

    build_bolia_cosima_module("left", left_p)
    build_bolia_cosima_module("right", right_p)
    build_ehrenkind_hausbett_lille(lille_p, kura_src)
    build_keuco_royal_lumos_90(lumos_p)
    build_sloped_led_mirror_cabinet(sloped_led_p)
    build_wicker_toilet_paper_basket(basket_p)

    for p in (left_p, right_p, lille_p, lumos_p, sloped_led_p, basket_p):
        lines = p.read_text(encoding="ascii").splitlines()
        vs = [[float(x) for x in l.split()[1:4]] for l in lines if l.startswith("v ")]
        n_f = sum(1 for l in lines if l.startswith("f "))
        spans = [max(v[i] for v in vs) - min(v[i] for v in vs) for i in range(3)]
        print(
            f"[OK] {p.name}: {len(vs):,} verts, {n_f:,} faces, {p.stat().st_size / 1024:.1f} KB | "
            f"Bounds WxHxD = {spans[0]:.1f} x {spans[1]:.1f} x {spans[2]:.1f} cm"
        )


if __name__ == "__main__":
    main()
