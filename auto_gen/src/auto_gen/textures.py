"""Floor and furniture texture generators for Sweet Home 3D (oiled oak herringbone with Fries, Chicco Greige 30x30 tile, etc.)."""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pymupdf

_REPO_PLANS_DIR = Path(__file__).resolve().parents[2] / "plans"
_OAK_OILED_CACHE: np.ndarray | None = None
_GREIGE_TILE_CACHE: dict[tuple[int, int], tuple[bytes, float, float]] = {}
_NEOGRES_TILE_CACHE: dict[tuple[int, int], tuple[bytes, float, float]] = {}
_SKYGRES_TILE_CACHE: tuple[bytes, float, float] | None = None
_CORDUROY_PETROL_CACHE: tuple[bytes, float, float] | None = None


def _encode_rgb_array_to_png(rgb: np.ndarray) -> bytes:
    """Encode an (H, W, 3) uint8 numpy RGB array to PNG bytes via PyMuPDF Pixmap."""
    rgb_c = np.ascontiguousarray(rgb, dtype=np.uint8)
    h, w, _ = rgb_c.shape
    pix = pymupdf.Pixmap(pymupdf.csRGB, w, h, rgb_c.tobytes(), False)
    return pix.tobytes("png")


def _box_blur_3x3(arr: np.ndarray) -> np.ndarray:
    """Fast 3x3 wrap-around box filter on (H, W, 3) float32 array for anti-aliased downsampling."""
    acc = np.zeros_like(arr, dtype=np.float32)
    for dy in (-1, 0, 1):
        shifted_y = np.roll(arr, dy, axis=0)
        for dx in (-1, 0, 1):
            acc += np.roll(shifted_y, dx, axis=1)
    return acc * np.float32(1.0 / 9.0)


def _sample_bilinear_periodic(
    tex: np.ndarray,
    v_norm: np.ndarray,
    u_norm: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Vectorized periodic bilinear lookup on an (H, W, 3) float32 texture for v_norm, u_norm in [0, 1)."""
    th, tw, _ = tex.shape
    vy = np.mod(v_norm, 1.0) * np.float32(th)
    ux = np.mod(u_norm, 1.0) * np.float32(tw)

    y0 = np.floor(vy).astype(np.int32) % th
    x0 = np.floor(ux).astype(np.int32) % tw
    y1 = (y0 + 1) % th
    x1 = (x0 + 1) % tw

    fy = (vy - np.floor(vy)).astype(np.float32)
    fx = (ux - np.floor(ux)).astype(np.float32)

    w00 = (1.0 - fy) * (1.0 - fx)
    w01 = (1.0 - fy) * fx
    w10 = fy * (1.0 - fx)
    w11 = fy * fx

    c00 = tex[y0, x0]
    c01 = tex[y0, x1]
    c10 = tex[y1, x0]
    c11 = tex[y1, x1]

    r = c00[..., 0] * w00 + c01[..., 0] * w01 + c10[..., 0] * w10 + c11[..., 0] * w11
    g = c00[..., 1] * w00 + c01[..., 1] * w01 + c10[..., 1] * w10 + c11[..., 1] * w11
    b = c00[..., 2] * w00 + c01[..., 2] * w01 + c10[..., 2] * w10 + c11[..., 2] * w11
    return r, g, b


def _load_oak_oiled_array() -> np.ndarray:
    """Load and tone-calibrate `plans/oak_oiled.jpg` (CC0 natural European oak veneer, vertical grain) as float32."""
    global _OAK_OILED_CACHE
    if _OAK_OILED_CACHE is not None:
        return _OAK_OILED_CACHE

    candidates = [
        _REPO_PLANS_DIR / "oak_oiled.jpg",
        Path("plans/oak_oiled.jpg"),
    ]
    for cand in candidates:
        if cand.is_file():
            pix = pymupdf.Pixmap(str(cand))
            if pix.n != 3:
                pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
            raw = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, 3).astype(np.float32)
            # Pre-smooth slightly with 3x3 box filter so downsampling to room resolution has zero moiré
            smoothed = _box_blur_3x3(raw)
            # Calibrate raw oak veneer to warm natural oiled European oak ('Eiche massiv geölt')
            mean_rgb = smoothed.mean(axis=(0, 1), keepdims=True)
            calibrated = (smoothed - mean_rgb) * np.float32(1.12) + np.array(
                [[[185.0, 146.0, 99.0]]], dtype=np.float32
            )
            _OAK_OILED_CACHE = np.clip(calibrated, 0.0, 255.0)
            return _OAK_OILED_CACHE

    # Fallback procedural sheet if plans/oak_oiled.jpg is absent
    n = 512
    tau = np.float32(2.0 * math.pi)
    t = (np.arange(n, dtype=np.float32) + 0.5) / np.float32(n)
    ux, vy = np.meshgrid(t, t)
    ring = ux * 14.0 + 0.55 * np.sin(tau * vy * 1.0) + 0.18 * np.cos(tau * (vy * 2.0 + ux * 3.0))
    grain = (np.sin(tau * ring) * 7.5 + np.sin(tau * ring * 2.3) * 3.5 + np.sin(tau * ux * 85.0) * 2.0).astype(
        np.float32
    )
    _OAK_OILED_CACHE = np.stack(
        [
            np.clip(185.0 + grain, 0.0, 255.0),
            np.clip(146.0 + grain * 0.82, 0.0, 255.0),
            np.clip(99.0 + grain * 0.60, 0.0, 255.0),
        ],
        axis=-1,
    ).astype(np.float32)
    return _OAK_OILED_CACHE


def generate_herringbone_oak_with_fries_png(
    points: list[list[float]],
    stave_w_cm: float = 10.0,
    stave_l_cm: float = 50.0,
    fries_w_cm: float = 14.0,
    inlay_w_cm: float = 0.85,
    px_per_cm: float = 3.0,
    rotate_90: bool = True,
) -> tuple[bytes, float, float]:
    """Generate a room-fitted PNG texture of oiled massive oak herringbone parquet with perimeter Fries & dark inlay.

    Uses real photographic oak wood grain from `plans/oak_oiled.jpg` oriented individually along each 10x50 cm
    herringbone stave as well as parallel to every room wall along the 14 cm perimeter Fries.
    Returns (png_bytes, bbox_width_cm, bbox_height_cm) suitable for Sweet Home 3D <texture fittingArea="true">.
    """
    xs = [float(p[0]) for p in points]
    ys = [float(p[1]) for p in points]
    xmin, xmax = min(xs), max(xs)
    ymin, ymax = min(ys), max(ys)
    width_cm = max(20.0, xmax - xmin)
    height_cm = max(20.0, ymax - ymin)

    # Keep crisp real oak wood grain (~2.2-3.0 px/cm) even in large open-plan living rooms
    max_dim_cm = max(width_cm, height_cm)
    eff_scale = min(px_per_cm, 2100.0 / max_dim_cm)
    eff_scale = max(1.8, eff_scale)

    w_px = max(32, int(round(width_cm * eff_scale)))
    h_px = max(32, int(round(height_cm * eff_scale)))

    # 1. Rasterize room polygon zones using PyMuPDF vector rendering:
    #    - Outer Fries zone        = blue
    #    - Inlay strip ('Ader')    = red
    #    - Inner Herringbone field = green
    doc = pymupdf.open()
    page = doc.new_page(width=w_px, height=h_px)
    poly_pts = [
        pymupdf.Point((float(p[0]) - xmin) / width_cm * w_px, (float(p[1]) - ymin) / height_cm * h_px)
        for p in points
    ]
    closed_pts = poly_pts + [poly_pts[0]]

    sh = page.new_shape()
    sh.draw_polyline(closed_pts)
    sh.finish(color=None, fill=(0.0, 1.0, 0.0))
    r_inlay_px = 2.0 * (fries_w_cm + inlay_w_cm) * eff_scale
    sh.draw_polyline(closed_pts)
    sh.finish(color=(1.0, 0.0, 0.0), width=r_inlay_px, lineJoin=1, lineCap=1)
    r_fries_px = 2.0 * fries_w_cm * eff_scale
    sh.draw_polyline(closed_pts)
    sh.finish(color=(0.0, 0.0, 1.0), width=r_fries_px, lineJoin=1, lineCap=1)
    sh.commit()

    mask_pix = page.get_pixmap(alpha=False)
    zone_img = np.frombuffer(mask_pix.samples, dtype=np.uint8).reshape(mask_pix.height, mask_pix.width, 3)
    doc.close()

    zone_img = zone_img[:h_px, :w_px, :]
    is_fries = (zone_img[:, :, 2] > 160) & (zone_img[:, :, 0] < 100)
    is_inlay = (zone_img[:, :, 0] > 160) & (zone_img[:, :, 2] < 100)

    # 2. Vectorized 45° massive oiled oak herringbone field (staves of stave_w_cm x stave_l_cm)
    oak_tex = _load_oak_oiled_array()
    sheet_l_cm = np.float32(115.0)
    sheet_w_cm = np.float32(115.0)

    n_ratio = max(2, int(round(stave_l_cm / stave_w_cm)))  # 50 / 10 = 5
    period = 2 * n_ratio

    xs_cm = xmin + (np.arange(w_px, dtype=np.float32) + 0.5) * (width_cm / w_px)
    ys_cm = ymin + (np.arange(h_px, dtype=np.float32) + 0.5) * (height_cm / h_px)
    xg, yg = np.meshgrid(xs_cm, ys_cm)

    inv_sqrt2 = np.float32(1.0 / math.sqrt(2.0))
    if rotate_90:
        u = (xg - yg) * inv_sqrt2 / np.float32(stave_w_cm)
        v = (xg + yg) * inv_sqrt2 / np.float32(stave_w_cm)
    else:
        u = (xg + yg) * inv_sqrt2 / np.float32(stave_w_cm)
        v = (-xg + yg) * inv_sqrt2 / np.float32(stave_w_cm)

    iu = np.floor(u).astype(np.int32)
    iv = np.floor(v).astype(np.int32)
    fu = u - iu
    fv = v - iv

    d = np.mod(iu - iv, period)
    u_orient = d < n_ratio

    # Unique stave indices (a, b) and normalized stave coordinates s_coord in [0,1] (length), t_coord in [0,1] (width)
    stave_a = np.where(u_orient, iv, iu)
    stave_b = np.where(u_orient, np.floor_divide(iu - iv, period), np.floor_divide(iu - iv - n_ratio, period))
    s_coord = np.where(u_orient, (d + fu) / n_ratio, (n_ratio - 1 - (d - n_ratio) + fv) / n_ratio)
    t_coord = np.where(u_orient, fv, fu)

    # Deterministic per-stave patch offsets & natural oak board-to-board tone variation
    hval = np.abs(
        stave_a.astype(np.int64) * 73856093
        ^ stave_b.astype(np.int64) * 19349663
        ^ u_orient.astype(np.int64) * 83492791
    )
    off_s = (np.mod(hval, 1009).astype(np.float32) / np.float32(1009.0))
    off_t = (np.mod(hval // 1009, 1013).astype(np.float32) / np.float32(1013.0))
    plank_var = (off_s - np.float32(0.5)) * np.float32(2.0)  # [-1, +1]

    flip_s = np.mod(hval, 2) == 1
    flip_t = np.mod(hval // 2, 2) == 1
    s_eff = np.where(flip_s, np.float32(1.0) - s_coord, s_coord)
    t_eff = np.where(flip_t, np.float32(1.0) - t_coord, t_coord)

    # Sample real photographic vertical oak grain along stave length (s_eff) and across stave width (t_eff)
    v_tex = off_s + s_eff * (np.float32(stave_l_cm) / sheet_l_cm)
    u_tex = off_t + t_eff * (np.float32(stave_w_cm) / sheet_w_cm)
    r_oak, g_oak, b_oak = _sample_bilinear_periodic(oak_tex, v_tex, u_tex)

    # Subtle natural board-to-board tone variation & 90° chevron fiber chatoyancy (matte oiled finish)
    tone_mul = np.float32(1.0) + plank_var * np.float32(0.048)
    orient_shade = np.where(u_orient, np.float32(2.2), np.float32(-2.2))
    r_ch = r_oak * tone_mul + orient_shade
    g_ch = g_oak * tone_mul + orient_shade * np.float32(0.85)
    b_ch = b_oak * tone_mul + orient_shade * np.float32(0.65)

    # Fine micro-bevel joints between individual 10x50 cm oak staves
    joint_w_t = 0.038
    joint_w_s = 0.038 / n_ratio
    is_joint = (t_coord < joint_w_t) | (t_coord > 1.0 - joint_w_t) | (s_coord < joint_w_s) | (s_coord > 1.0 - joint_w_s)
    r_ch = np.where(is_joint, r_ch * np.float32(0.75), r_ch)
    g_ch = np.where(is_joint, g_ch * np.float32(0.73), g_ch)
    b_ch = np.where(is_joint, b_ch * np.float32(0.71), b_ch)

    # 3. Overlay perimeter oiled oak Fries + dark smoked-oak inlay strip ('Ader') with wall-parallel real oak grain
    border_mask = is_fries | is_inlay
    if np.any(border_mask):
        xb = xg[border_mask]
        yb = yg[border_mask]
        best_d2 = np.full(xb.shape, np.float32(1e12), dtype=np.float32)
        second_d2 = np.full(xb.shape, np.float32(1e12), dtype=np.float32)
        best_tx = np.ones(xb.shape, dtype=np.float32)
        best_ty = np.zeros(xb.shape, dtype=np.float32)
        best_idx = np.zeros(xb.shape, dtype=np.int32)

        n_pts = len(points)
        for idx_e in range(n_pts):
            x1, y1 = float(points[idx_e][0]), float(points[idx_e][1])
            x2, y2 = float(points[(idx_e + 1) % n_pts][0]), float(points[(idx_e + 1) % n_pts][1])
            dx_e = x2 - x1
            dy_e = y2 - y1
            seg_l2 = dx_e * dx_e + dy_e * dy_e
            if seg_l2 < 1.0:
                continue
            seg_l = math.sqrt(seg_l2)
            tx_e = np.float32(dx_e / seg_l)
            ty_e = np.float32(dy_e / seg_l)
            t_proj = np.clip(((xb - x1) * dx_e + (yb - y1) * dy_e) / np.float32(seg_l2), 0.0, 1.0)
            px_e = x1 + t_proj * dx_e
            py_e = y1 + t_proj * dy_e
            d2 = (xb - px_e) ** 2 + (yb - py_e) ** 2

            closer = d2 < best_d2
            second_d2 = np.where(closer, best_d2, np.minimum(second_d2, d2))
            best_tx = np.where(closer, tx_e, best_tx)
            best_ty = np.where(closer, ty_e, best_ty)
            best_idx = np.where(closer, idx_e, best_idx)
            best_d2 = np.where(closer, d2, best_d2)

        nx_b = -best_ty
        ny_b = best_tx
        along_cm = xb * best_tx + yb * best_ty
        across_cm = xb * nx_b + yb * ny_b
        edge_off = (best_idx.astype(np.float32) * np.float32(0.29)) % np.float32(1.0)

        rf_oak, gf_oak, bf_oak = _sample_bilinear_periodic(
            oak_tex,
            along_cm / sheet_l_cm + edge_off,
            across_cm / sheet_w_cm + edge_off * np.float32(0.61),
        )
        # Subtle 45° miter seam where two perimeter Fries boards meet at room corners
        miter_seam = np.abs(np.sqrt(best_d2) - np.sqrt(second_d2)) < np.float32(0.22)
        miter_mul = np.where(miter_seam, np.float32(0.82), np.float32(0.985))

        is_inlay_b = is_inlay[border_mask]
        # Smoked oak ('Räuchereiche') inlay retains real oak pores in deep espresso-walnut tone
        r_border = np.where(is_inlay_b, rf_oak * np.float32(0.56), rf_oak * miter_mul)
        g_border = np.where(is_inlay_b, gf_oak * np.float32(0.49), gf_oak * miter_mul)
        b_border = np.where(is_inlay_b, bf_oak * np.float32(0.42), bf_oak * miter_mul)

        r_ch[border_mask] = r_border
        g_ch[border_mask] = g_border
        b_ch[border_mask] = b_border

    rgb = np.stack(
        [
            np.clip(r_ch, 0, 255).astype(np.uint8),
            np.clip(g_ch, 0, 255).astype(np.uint8),
            np.clip(b_ch, 0, 255).astype(np.uint8),
        ],
        axis=-1,
    )
    return _encode_rgb_array_to_png(rgb), width_cm, height_cm


def generate_terrace_wood_deck_png(tile_cm: float = 60.0, px_per_cm: float = 4.0) -> tuple[bytes, float, float]:
    """Generate a seamless wooden terrace decking ('Holzrost') PNG tile."""
    n = int(round(tile_cm * px_per_cm))
    ys = (np.arange(n, dtype=np.float32) + 0.5) / px_per_cm
    xs = (np.arange(n, dtype=np.float32) + 0.5) / px_per_cm
    xg, yg = np.meshgrid(xs, ys)

    slat_pitch = 12.0  # 12 cm decking boards
    slat_idx = np.floor(yg / slat_pitch).astype(np.int32)
    slat_pos = (yg / slat_pitch) - slat_idx
    gap = (slat_pos < 0.06) | (slat_pos > 0.94)
    grain = np.sin(yg * 9.0 + np.sin(xg * 0.4) * 1.5) * 4.0 + ((slat_idx % 3) - 1) * 4.0

    r = np.where(gap, 72.0, 168.0 + grain)
    g = np.where(gap, 54.0, 128.0 + grain * 0.8)
    b = np.where(gap, 38.0, 86.0 + grain * 0.6)
    rgb = np.stack([np.clip(r, 0, 255), np.clip(g, 0, 255), np.clip(b, 0, 255)], axis=-1).astype(np.uint8)
    return _encode_rgb_array_to_png(rgb), tile_cm, tile_cm


def generate_ceramic_tile_png(tile_cm: float = 60.0, px_per_cm: float = 4.0) -> tuple[bytes, float, float]:
    """Generate a seamless light-grey large-format ceramic tile PNG."""
    n = int(round(tile_cm * px_per_cm))
    ys = (np.arange(n, dtype=np.float32) + 0.5) / px_per_cm
    xs = (np.arange(n, dtype=np.float32) + 0.5) / px_per_cm
    xg, yg = np.meshgrid(xs, ys)
    grout = (xg < 0.35) | (xg > tile_cm - 0.35) | (yg < 0.35) | (yg > tile_cm - 0.35)
    mottle = (np.sin(xg * 0.35) * np.cos(yg * 0.35)) * 2.5
    val = np.where(grout, 188.0, 224.0 + mottle)
    rgb = np.stack([np.clip(val, 0, 255), np.clip(val + 1, 0, 255), np.clip(val + 3, 0, 255)], axis=-1).astype(np.uint8)
    return _encode_rgb_array_to_png(rgb), tile_cm, tile_cm


def generate_dekton_rem_png(tile_cm: float = 130.0, px_per_cm: float = 6.0) -> tuple[bytes, float, float]:
    """Generate a seamless Cosentino Dekton REM (Natural Collection) worktop & backsplash texture."""
    n = int(round(tile_cm * px_per_cm))
    tau = np.float32(2.0 * math.pi)
    t = (np.arange(n, dtype=np.float32) + 0.5) / np.float32(n)
    tx, ty = np.meshgrid(t, t)

    wx = (
        0.082 * np.sin(tau * (tx * 1.0 + ty * 1.0))
        + 0.038 * np.cos(tau * (tx * 2.0 - ty * 1.0 + 0.23))
        + 0.018 * np.sin(tau * (tx * 4.0 + ty * 3.0 + 0.61))
    )
    wy = (
        0.074 * np.cos(tau * (tx * 1.0 - ty * 1.0 + 0.41))
        + 0.035 * np.sin(tau * (tx * 1.0 + ty * 2.0 + 0.17))
        + 0.017 * np.cos(tau * (tx * 3.0 - ty * 4.0 + 0.79))
    )
    ux = tx + wx
    uy = ty + wy

    cloud = (
        np.sin(tau * (ux * 1.0 + uy * 1.0)) * 4.2
        + np.cos(tau * (ux * 2.0 - uy * 2.0)) * 2.8
        + np.sin(tau * (ux * 5.0 + uy * 3.0)) * 1.5
    )

    p1 = np.abs(np.sin(math.pi * (ux * 2.0 + uy * 1.0 + 0.13 * np.sin(tau * (ux * 3.0 - uy * 2.0)))))
    vein_brown_core = np.exp(-((p1 / 0.026) ** 2)).astype(np.float32)
    vein_brown_halo = np.exp(-((p1 / 0.075) ** 2)).astype(np.float32) * 0.35

    p2 = np.abs(np.sin(math.pi * (ux * 2.0 + uy * 1.0 + 0.052 + 0.11 * np.cos(tau * (ux * 4.0 + uy * 2.0)))))
    vein_gold = np.exp(-((p2 / 0.022) ** 2)).astype(np.float32) * 0.88

    p3 = np.abs(np.sin(math.pi * (ux * 3.0 - uy * 2.0 + 0.35 + 0.09 * np.sin(tau * (ux * 5.0 + uy * 4.0)))))
    vein_fine = np.exp(-((p3 / 0.017) ** 2)).astype(np.float32) * 0.52

    r = np.float32(239.0) + cloud
    g = np.float32(234.0) + cloud * 0.96
    b = np.float32(224.0) + cloud * 0.90

    r = r * (1.0 - vein_brown_halo) + 175.0 * vein_brown_halo
    g = g * (1.0 - vein_brown_halo) + 162.0 * vein_brown_halo
    b = b * (1.0 - vein_brown_halo) + 148.0 * vein_brown_halo

    r = r * (1.0 - 0.82 * vein_brown_core) + 96.0 * (0.82 * vein_brown_core)
    g = g * (1.0 - 0.82 * vein_brown_core) + 78.0 * (0.82 * vein_brown_core)
    b = b * (1.0 - 0.82 * vein_brown_core) + 63.0 * (0.82 * vein_brown_core)

    r = r * (1.0 - 0.72 * vein_gold) + 164.0 * (0.72 * vein_gold)
    g = g * (1.0 - 0.72 * vein_gold) + 118.0 * (0.72 * vein_gold)
    b = b * (1.0 - 0.72 * vein_gold) + 66.0 * (0.72 * vein_gold)

    r = r * (1.0 - 0.48 * vein_fine) + 152.0 * (0.48 * vein_fine)
    g = g * (1.0 - 0.48 * vein_fine) + 140.0 * (0.48 * vein_fine)
    b = b * (1.0 - 0.48 * vein_fine) + 126.0 * (0.48 * vein_fine)

    rgb = np.stack([np.clip(r, 0, 255), np.clip(g, 0, 255), np.clip(b, 0, 255)], axis=-1).astype(np.uint8)
    return _encode_rgb_array_to_png(rgb), tile_cm, tile_cm


def generate_petrol_corduroy_png(tile_cm: float = 38.0, px_per_cm: float = 12.0) -> tuple[bytes, float, float]:
    """Build a seamless matte Petrol wide-wale corduroy ('Cord-Stoff in Petrol') upholstery texture from
    Poly Haven's CC0 scanned `plans/polyhaven_ribbed_corduroy_diff.jpg` (with procedural fallback).
    """
    global _CORDUROY_PETROL_CACHE
    if _CORDUROY_PETROL_CACHE is not None and abs(tile_cm - 38.0) < 1e-3:
        return _CORDUROY_PETROL_CACHE

    candidates = [
        _REPO_PLANS_DIR / "polyhaven_ribbed_corduroy_diff.jpg",
        Path("plans/polyhaven_ribbed_corduroy_diff.jpg"),
    ]
    for cand in candidates:
        if cand.is_file():
            pix = pymupdf.Pixmap(str(cand))
            if pix.n != 3:
                pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
            raw = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, 3).astype(np.float32)
            # Extract scanned luminance (corduroy wale ridges, deep shadow grooves & cotton nap mottling)
            lum = 0.299 * raw[..., 0] + 0.587 * raw[..., 1] + 0.114 * raw[..., 2]
            mean_lum = float(np.mean(lum))
            rel = (lum - mean_lum) / max(mean_lum, 1.0)
            # Accentuate real scanned wide-wale rib contrast while staying velvety matte
            shade = np.clip(1.0 + 1.55 * rel, 0.34, 1.38)
            crest = np.maximum(0.0, shade - 1.04)
            # Bolia Globa Corduroy Petrol (#144852 -> RGB 20, 72, 82) with soft velvety microfiber crest lift
            r = 20.5 * shade + 11.0 * crest
            g = 73.0 * shade + 24.0 * crest
            b = 83.5 * shade + 27.0 * crest
            rgb_scan = np.stack([np.clip(r, 0, 255), np.clip(g, 0, 255), np.clip(b, 0, 255)], axis=-1).astype(np.uint8)
            res = (_encode_rgb_array_to_png(rgb_scan), tile_cm, tile_cm)
            if abs(tile_cm - 38.0) < 1e-3:
                _CORDUROY_PETROL_CACHE = res
            return res

    n = int(round(tile_cm * px_per_cm))
    tau = np.float32(2.0 * math.pi)
    t = (np.arange(n, dtype=np.float32) + 0.5) / np.float32(n)
    tx, ty = np.meshgrid(t, t)

    n_wales = 48.0
    rib_cos = np.cos(tau * tx * n_wales)
    ridge = np.power(0.5 + 0.5 * rib_cos, 0.72).astype(np.float32)
    groove = np.exp(-(((1.0 + rib_cos) / 0.17) ** 2)).astype(np.float32)

    weft = (np.sin(tau * ty * 132.0) * 0.045 + np.sin(tau * (tx * 7.0 + ty * 5.0)) * 0.035).astype(np.float32)
    shade = np.clip(0.72 + 0.36 * ridge - 0.32 * groove + weft, 0.34, 1.16)

    r = 20.0 * shade + 2.5 * np.maximum(0.0, ridge - 0.75)
    g = 70.0 * shade + 6.5 * np.maximum(0.0, ridge - 0.75)
    b = 80.0 * shade + 7.5 * np.maximum(0.0, ridge - 0.75)

    rgb = np.stack([np.clip(r, 0, 255), np.clip(g, 0, 255), np.clip(b, 0, 255)], axis=-1).astype(np.uint8)
    return _encode_rgb_array_to_png(rgb), tile_cm, tile_cm


def generate_oak_wood_png(tile_cm: float = 110.0, px_per_cm: float = 5.0) -> tuple[bytes, float, float]:
    """Generate a seamless oiled solid oak furniture texture from `plans/oak_oiled.jpg` (horizontal grain)."""
    oak_arr = _load_oak_oiled_array()
    # Rotate 90° so longitudinal oak grain runs horizontally along furniture width (X)
    horiz = np.rot90(oak_arr, 1)
    n = max(128, int(round(tile_cm * px_per_cm)))
    t = (np.arange(n, dtype=np.float32) + 0.5) / np.float32(n)
    ux, vy = np.meshgrid(t, t)
    r, g, b = _sample_bilinear_periodic(horiz, vy, ux)
    rgb = np.stack([np.clip(r, 0, 255), np.clip(g, 0, 255), np.clip(b, 0, 255)], axis=-1).astype(np.uint8)
    return _encode_rgb_array_to_png(rgb), tile_cm, tile_cm


def generate_light_oak_wood_png(tile_cm: float = 110.0, px_per_cm: float = 5.0) -> tuple[bytes, float, float]:
    """Generate a bright Scandinavian white-stained light oak / ash wood front texture ('helle Holzfront', vertical grain)."""
    oak_arr = _load_oak_oiled_array()
    # Keep natural vertical cabinet-door wood grain and calibrate to bright light white-oiled oak (~RGB 218, 193, 156)
    mean_rgb = oak_arr.mean(axis=(0, 1), keepdims=True)
    light_arr = (oak_arr - mean_rgb) * np.float32(0.82) + np.array([[[218.0, 193.0, 156.0]]], dtype=np.float32)
    light_arr = np.clip(light_arr, 0.0, 255.0)
    n = max(128, int(round(tile_cm * px_per_cm)))
    t = (np.arange(n, dtype=np.float32) + 0.5) / np.float32(n)
    ux, vy = np.meshgrid(t, t)
    r, g, b = _sample_bilinear_periodic(light_arr, vy, ux)
    rgb = np.stack([np.clip(r, 0, 255), np.clip(g, 0, 255), np.clip(b, 0, 255)], axis=-1).astype(np.uint8)
    return _encode_rgb_array_to_png(rgb), tile_cm, tile_cm


def generate_chicco_greige_tile_png(
    grid_cm: float = 60.0,
    single_tile_cm: float = 30.0,
    px_per_cm: float = 12.0,
) -> tuple[bytes, float, float]:
    """Build a seamless 2x2 floor grid (60x60 cm) of 30x30 cm tiles from `plans/greige.jpg` for Bad & WC.

    Automatically trims any white outer image border from `plans/greige.jpg`, arranges 2x2 rotated 30x30 cm
    tiles (0°, 90°, 270°, 180°) for natural non-repetitive terrazzo variation, and adds narrow 2.0 mm rectified
    warm-greige grout lines so the exact 30 cm x 30 cm tile grid is clearly visible.
    """
    m = max(64, int(round(single_tile_cm * px_per_cm)))
    cache_key = (int(round(single_tile_cm * 10)), m)
    if cache_key in _GREIGE_TILE_CACHE:
        return _GREIGE_TILE_CACHE[cache_key]

    candidates = [
        _REPO_PLANS_DIR / "greige.jpg",
        Path("plans/greige.jpg"),
    ]
    for cand in candidates:
        if cand.is_file():
            pix = pymupdf.Pixmap(str(cand))
            if pix.n != 3:
                pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
            arr = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, 3)

            # Auto-trim any pure-white outer margin around plans/greige.jpg
            non_white = (arr < 245).any(axis=-1)
            valid_rows = np.where(non_white.mean(axis=1) > 0.25)[0]
            valid_cols = np.where(non_white.mean(axis=0) > 0.25)[0]
            if len(valid_rows) > 64 and len(valid_cols) > 64:
                r0 = min(int(valid_rows[0]) + 4, arr.shape[0] // 4)
                r1 = max(int(valid_rows[-1]) - 3, arr.shape[0] * 3 // 4)
                c0 = min(int(valid_cols[0]) + 4, arr.shape[1] // 4)
                c1 = max(int(valid_cols[-1]) - 3, arr.shape[1] * 3 // 4)
                arr = arr[r0:r1, c0:c1, :]

            # Smooth with 3x3 box filter before resampling to (m, m) for crisp terrazzo aggregate detail
            arr_f = _box_blur_3x3(arr.astype(np.float32))
            th, tw, _ = arr_f.shape
            ty = np.clip((np.arange(m, dtype=np.float32) + 0.5) * (th / m) - 0.5, 0.0, th - 1.001)
            tx = np.clip((np.arange(m, dtype=np.float32) + 0.5) * (tw / m) - 0.5, 0.0, tw - 1.001)
            gx, gy = np.meshgrid(tx, ty)
            x0 = np.floor(gx).astype(np.int32)
            y0 = np.floor(gy).astype(np.int32)
            x1 = np.minimum(x0 + 1, tw - 1)
            y1 = np.minimum(y0 + 1, th - 1)
            fx = (gx - x0)[..., None]
            fy = (gy - y0)[..., None]
            tile = (
                arr_f[y0, x0] * (1.0 - fy) * (1.0 - fx)
                + arr_f[y0, x1] * (1.0 - fy) * fx
                + arr_f[y1, x0] * fy * (1.0 - fx)
                + arr_f[y1, x1] * fy * fx
            )

            # Remove reddish/salmon cast ('zu viel Rotstich') from raw plans/greige.jpg (median RGB ~231, 218, 203)
            # and calibrate to true architectural neutral stone Greige (~RGB 210, 208, 200) while preserving chip detail
            r_raw = tile[..., 0]
            g_raw = tile[..., 1]
            b_raw = tile[..., 2]
            rg_excess = np.maximum(np.float32(0.0), r_raw - g_raw)
            r_cal = (r_raw - np.float32(0.82) * rg_excess) * np.float32(0.955)
            g_cal = (g_raw - np.float32(0.08) * rg_excess) * np.float32(0.962)
            b_cal = (b_raw + np.float32(0.20) * rg_excess) * np.float32(0.975)
            tile = np.stack(
                [
                    np.clip(r_cal, 0.0, 255.0),
                    np.clip(g_cal, 0.0, 255.0),
                    np.clip(b_cal, 0.0, 255.0),
                ],
                axis=-1,
            )

            # Build 2x2 grid (each quadrant = 30.0 cm x 30.0 cm) with 90° rotations so adjacent tiles never look cloned
            grid = np.zeros((2 * m, 2 * m, 3), dtype=np.float32)
            q00 = tile * np.float32(1.000)
            q01 = np.rot90(tile, 1) * np.float32(0.990)
            q10 = np.rot90(tile, 3) * np.float32(1.008)
            q11 = np.rot90(tile, 2) * np.float32(0.995)

            # Apply rectified 2.0 mm warm-greige grout joint around every 30x30 cm tile
            grout_rgb = np.median(tile.reshape(-1, 3), axis=0) * np.float32(0.84)
            grout_px = max(1, int(round(0.10 * px_per_cm)))  # ~1.0 mm per tile side -> 2.0 mm total joint

            for qy, qx, q_arr in ((0, 0, q00), (0, 1, q01), (1, 0, q10), (1, 1, q11)):
                q_mod = q_arr.copy()
                # Subtle micro-chamfer 1 px inside grout line
                q_mod[grout_px : grout_px + 1, :, :] *= np.float32(0.93)
                q_mod[-grout_px - 1 : -grout_px, :, :] *= np.float32(0.93)
                q_mod[:, grout_px : grout_px + 1, :] *= np.float32(0.93)
                q_mod[:, -grout_px - 1 : -grout_px, :] *= np.float32(0.93)
                # Grout joint border
                q_mod[:grout_px, :, :] = grout_rgb
                q_mod[-grout_px:, :, :] = grout_rgb
                q_mod[:, :grout_px, :] = grout_rgb
                q_mod[:, -grout_px:, :] = grout_rgb
                grid[qy * m : (qy + 1) * m, qx * m : (qx + 1) * m, :] = q_mod

            total_cm = 2.0 * float(single_tile_cm)
            res = (_encode_rgb_array_to_png(np.clip(grid, 0, 255).astype(np.uint8)), total_cm, total_cm)
            _GREIGE_TILE_CACHE[cache_key] = res
            return res

    # Fallback procedural 30x30 grid if plans/greige.jpg is unavailable
    n = 2 * m
    total_cm = 2.0 * float(single_tile_cm)
    xs_cm = (np.arange(n, dtype=np.float32) + 0.5) * (total_cm / n)
    ys_cm = (np.arange(n, dtype=np.float32) + 0.5) * (total_cm / n)
    xg, yg = np.meshgrid(xs_cm, ys_cm)
    lx = np.mod(xg, single_tile_cm)
    ly = np.mod(yg, single_tile_cm)
    is_grout = (lx < 0.10) | (lx > single_tile_cm - 0.10) | (ly < 0.10) | (ly > single_tile_cm - 0.10)
    r = np.where(is_grout, np.float32(160.0), np.float32(206.0))
    g = np.where(is_grout, np.float32(158.0), np.float32(204.0))
    b = np.where(is_grout, np.float32(150.0), np.float32(195.0))
    rgb = np.stack([r, g, b], axis=-1).astype(np.uint8)
    return _encode_rgb_array_to_png(rgb), total_cm, total_cm


def generate_acacia_wood_png(tile_cm: float = 120.0, px_per_cm: float = 4.0) -> tuple[bytes, float, float]:
    """Generate a seamless solid Acacia plank wood texture for the IKEA SKOGSTA dining table."""
    n = int(round(tile_cm * px_per_cm))
    tau = np.float32(2.0 * math.pi)
    t = (np.arange(n, dtype=np.float32) + 0.5) / np.float32(n)
    tx, ty = np.meshgrid(t, t)

    n_planks = 6.0
    plank_idx = np.floor(ty * n_planks).astype(np.int32)
    plank_pos = ty * n_planks - plank_idx
    plank_seam = (plank_pos < 0.022) | (plank_pos > 0.978)
    plank_tone = ((plank_idx * 37 % 7) - 3.0).astype(np.float32)

    wave = ty * 22.0 + 0.85 * np.sin(tau * tx * 1.0 + plank_idx * 1.3) + 0.30 * np.cos(tau * tx * 2.0)
    streak = np.sin(tau * wave)
    sapwood = np.exp(-(((plank_pos - 0.12) / 0.11) ** 2)).astype(np.float32) * (plank_idx % 2).astype(np.float32)

    r = np.float32(152.0) + plank_tone * 4.5 + streak * 16.0 + sapwood * 32.0
    g = np.float32(102.0) + plank_tone * 3.5 + streak * 12.5 + sapwood * 26.0
    b = np.float32(58.0) + plank_tone * 2.5 + streak * 8.5 + sapwood * 18.0

    r = np.where(plank_seam, r * 0.62, r)
    g = np.where(plank_seam, g * 0.60, g)
    b = np.where(plank_seam, b * 0.58, b)

    rgb = np.stack([np.clip(r, 0, 255), np.clip(g, 0, 255), np.clip(b, 0, 255)], axis=-1).astype(np.uint8)
    return _encode_rgb_array_to_png(rgb), tile_cm, tile_cm


def generate_brown_woven_fabric_png(tile_cm: float = 16.0, px_per_cm: float = 16.0) -> tuple[bytes, float, float]:
    """Generate a seamless vintage-brown woven upholstery fabric ('Webstoff Braun') for MID.YOU barstools."""
    n = int(round(tile_cm * px_per_cm))
    tau = np.float32(2.0 * math.pi)
    t = (np.arange(n, dtype=np.float32) + 0.5) / np.float32(n)
    tx, ty = np.meshgrid(t, t)

    warp = np.sin(tau * tx * 48.0)
    weft = np.sin(tau * ty * 48.0)
    weave = (0.5 * (warp * np.sign(weft + 1e-4) + weft) * 0.08 + (warp * weft) * 0.05).astype(np.float32)
    mottle = (
        np.sin(tau * (tx * 2.0 + ty * 1.0)) * 0.045
        + np.cos(tau * (tx * 3.0 - ty * 2.0)) * 0.035
    ).astype(np.float32)

    shade = np.clip(1.0 + weave + mottle, 0.72, 1.26)
    r = np.float32(112.0) * shade
    g = np.float32(79.0) * shade
    b = np.float32(58.0) * shade

    rgb = np.stack([np.clip(r, 0, 255), np.clip(g, 0, 255), np.clip(b, 0, 255)], axis=-1).astype(np.uint8)
    return _encode_rgb_array_to_png(rgb), tile_cm, tile_cm


def generate_db703_micaceous_iron_png(tile_cm: float = 24.0, px_per_cm: float = 12.0) -> tuple[bytes, float, float]:
    """Generate a seamless DB 703 Eisenglimmer (micaceous iron oxide anthracite-metallic) steel coating texture."""
    n = int(round(tile_cm * px_per_cm))
    rng = np.random.default_rng(7032026)

    # Fine micro-crystalline metallic iron-mica sparkle flakes over DB 703 anthracite base (~RGB 61, 65, 68)
    fine_mica = rng.normal(0.0, 4.8, size=(n, n)).astype(np.float32)
    bright_flakes = (rng.random((n, n)) > 0.935).astype(np.float32) * rng.uniform(7.0, 15.0, size=(n, n)).astype(
        np.float32
    )
    dark_flakes = (rng.random((n, n)) < 0.055).astype(np.float32) * rng.uniform(-9.0, -4.0, size=(n, n)).astype(
        np.float32
    )
    tau = np.float32(2.0 * math.pi)
    t = (np.arange(n, dtype=np.float32) + 0.5) / np.float32(n)
    tx, ty = np.meshgrid(t, t)
    roll_sheen = (np.sin(tau * tx * 2.0) * 1.4 + np.cos(tau * ty * 1.0) * 0.9).astype(np.float32)

    delta = fine_mica + bright_flakes + dark_flakes + roll_sheen
    raw = np.stack(
        [
            np.float32(61.0) + delta * np.float32(0.96),
            np.float32(65.0) + delta * np.float32(1.00),
            np.float32(68.0) + delta * np.float32(1.04),
        ],
        axis=-1,
    )
    # Soft 50% blend with 3x3 neighbor average for crisp realistic metallic grit without aliasing
    blended = np.clip(0.65 * raw + 0.35 * _box_blur_3x3(raw), 32.0, 108.0).astype(np.uint8)
    return _encode_rgb_array_to_png(blended), tile_cm, tile_cm


def generate_dark_aged_timber_png(tile_cm: float = 40.0, px_per_cm: float = 14.0) -> tuple[bytes, float, float]:
    """Generate a seamless dark aged historic timber beam texture ('Bestands-Holzbalken dunkel')."""
    n = int(round(tile_cm * px_per_cm))
    rng = np.random.default_rng(1898073)
    tau = np.float32(2.0 * math.pi)
    t = (np.arange(n, dtype=np.float32) + 0.5) / np.float32(n)
    tx, ty = np.meshgrid(t, t)

    # Vertical wood fibers (along Y) + wavy annual latewood/earlywood rings + dry-ice-blasted relief
    wave = np.sin(tau * ty * 2.0) * 0.035 + np.cos(tau * ty * 5.0) * 0.015
    rings = np.sin(tau * (tx * 7.0 + wave)) * 0.11 + np.sin(tau * (tx * 19.0 - wave * 1.4)) * 0.05
    fibers = np.sin(tau * tx * 88.0 + np.cos(tau * ty * 4.0) * 0.9) * 0.045
    fine_grain = rng.normal(0.0, 0.035, size=(n, n)).astype(np.float32)

    # Subtle historic vertical shrinkage check (Trockenriss)
    crack_dist = np.abs((tx - np.float32(0.37) + np.sin(tau * ty * 1.0) * np.float32(0.008) + 0.5) % 1.0 - 0.5)
    crack = np.where(crack_dist < 0.006, -0.28, 0.0).astype(np.float32)

    shade = np.clip(1.0 + rings + fibers + fine_grain + crack, 0.52, 1.30)
    raw = np.stack(
        [
            np.float32(64.0) * shade,
            np.float32(45.0) * shade,
            np.float32(33.0) * shade,
        ],
        axis=-1,
    )
    blended = np.clip(0.75 * raw + 0.25 * _box_blur_3x3(raw), 16.0, 110.0).astype(np.uint8)
    return _encode_rgb_array_to_png(blended), tile_cm, tile_cm


def generate_loggia_wood_cladding_png(tile_cm: float = 96.0, px_per_cm: float = 6.0) -> tuple[bytes, float, float]:
    """Generate a seamless horizontal larch / thermo-wood facade cladding ('Terrassenwände mit Holzverkleidung, waagrecht') PNG.

    Matches the 12.0 cm horizontal slat rhythm and warm wood tone of the Loggia floor decking ('wie der Boden, waagrecht verlegt').
    """
    oak_arr = np.rot90(_load_oak_oiled_array(), 1)  # Horizontal wood fiber direction along X
    n = max(192, int(round(tile_cm * px_per_cm)))
    xs_cm = (np.arange(n, dtype=np.float32) + 0.5) * (tile_cm / n)
    ys_cm = (np.arange(n, dtype=np.float32) + 0.5) * (tile_cm / n)
    xg, yg = np.meshgrid(xs_cm, ys_cm)

    # 8 horizontal tongue-and-groove larch profile boards per 96 cm tile (12.0 cm horizontal pitch matching floor slats)
    board_h = 12.0
    b_idx = np.floor(yg / board_h).astype(np.int32)
    b_pos = (yg / board_h) - b_idx

    # Sample real wood grain oriented horizontally along X with deterministic per-board grain offset & tone variation
    off_u = np.mod(b_idx * 37, 101).astype(np.float32) / np.float32(101.0)
    off_v = np.mod(b_idx * 53, 97).astype(np.float32) / np.float32(97.0)
    r_w, g_w, b_w = _sample_bilinear_periodic(
        oak_arr,
        b_pos * (np.float32(board_h) / np.float32(115.0)) + off_v,
        xg / np.float32(115.0) + off_u,
    )

    # Calibrate tone to warm oiled larch / terrace wood cladding matching the Holzrost floor (~RGB 170, 128, 84)
    board_tone = (np.mod(b_idx * 19, 7).astype(np.float32) - np.float32(3.0)) * np.float32(0.024)
    r = (r_w * np.float32(0.94) + np.float32(2.0)) * (np.float32(1.0) + board_tone)
    g = (g_w * np.float32(0.88) + np.float32(1.0)) * (np.float32(1.0) + board_tone)
    b = (b_w * np.float32(0.82)) * (np.float32(1.0) + board_tone)

    # Horizontal shadow groove ('Schattenfuge') & subtle chamfer bevel matching floor slat gaps
    is_groove = (b_pos < 0.045) | (b_pos > 0.955)
    is_chamfer = (~is_groove) & ((b_pos < 0.075) | (b_pos > 0.925))
    r = np.where(is_groove, np.float32(72.0), np.where(is_chamfer, r * np.float32(0.78), r))
    g = np.where(is_groove, np.float32(54.0), np.where(is_chamfer, g * np.float32(0.76), g))
    b = np.where(is_groove, np.float32(38.0), np.where(is_chamfer, b * np.float32(0.74), b))

    rgb = np.stack([np.clip(r, 0, 255), np.clip(g, 0, 255), np.clip(b, 0, 255)], axis=-1).astype(np.uint8)
    return _encode_rgb_array_to_png(rgb), tile_cm, tile_cm


def generate_antique_chalk_paint_png(tile_cm: float = 80.0, px_per_cm: float = 6.0) -> tuple[bytes, float, float]:
    """Generate a clean matte antique chalk-white / warm ivory wood paint texture matching plans/schrank.jpg & schrank2.jpg."""
    oak_arr = _load_oak_oiled_array()
    n = max(192, int(round(tile_cm * px_per_cm)))
    rng = np.random.default_rng(189501)
    tau = np.float32(2.0 * math.pi)
    t = (np.arange(n, dtype=np.float32) + 0.5) / np.float32(n)
    tx, ty = np.meshgrid(t, t)

    # Subtle underlying vertical softwood grain (gentle wood-pore relief beneath matte chalk paint, no blotches)
    rw, gw, bw = _sample_bilinear_periodic(oak_arr, ty, tx)
    wood_mean = float(rw.mean())
    wood_relief = np.clip((rw - np.float32(wood_mean)) / np.float32(55.0), -0.45, 0.45).astype(np.float32)

    # Fine vertical dry-brushed chalk-paint strokes without dark diagonal mottling
    brush = (
        np.sin(tau * tx * 82.0 + np.sin(tau * ty * 2.0) * 0.4) * 0.055
        + np.sin(tau * tx * 176.0 + np.cos(tau * ty * 3.0) * 0.5) * 0.035
        + np.cos(tau * tx * 6.0) * 0.030
    ).astype(np.float32)
    fine = rng.normal(0.0, 0.022, size=(n, n)).astype(np.float32)
    coat = np.clip(0.76 + brush + fine + wood_relief * 0.14, 0.46, 0.98)

    # Blend between warm antique putty-cream undertone (206, 199, 186) and matte chalk-ivory topcoat (234, 231, 223)
    r = np.float32(206.0) * (1.0 - coat) + np.float32(234.0) * coat
    g = np.float32(199.0) * (1.0 - coat) + np.float32(231.0) * coat
    b = np.float32(186.0) * (1.0 - coat) + np.float32(223.0) * coat

    raw = np.stack([r, g, b], axis=-1)
    smoothed = np.clip(0.75 * raw + 0.25 * _box_blur_3x3(raw), 188.0, 242.0).astype(np.uint8)
    return _encode_rgb_array_to_png(smoothed), tile_cm, tile_cm


def generate_brushed_steel_png(tile_cm: float = 16.0, px_per_cm: float = 18.0) -> tuple[bytes, float, float]:
    """Generate a seamless directional satin brushed stainless-steel ('gebürsteter Edelstahl') texture."""
    n = max(128, int(round(tile_cm * px_per_cm)))
    rng = np.random.default_rng(304316)
    tau = np.float32(2.0 * math.pi)
    t = (np.arange(n, dtype=np.float32) + 0.5) / np.float32(n)
    tx, ty = np.meshgrid(t, t)

    # Fine circumferential/horizontal brushed hairline streaks + soft metallic sheen gradient
    row_noise = rng.normal(0.0, 5.2, size=(n, 1)).astype(np.float32)
    micro = rng.normal(0.0, 1.8, size=(n, n)).astype(np.float32)
    hairlines = (
        row_noise
        + np.sin(tau * ty * 92.0) * 2.2
        + np.cos(tau * tx * 2.0) * 2.8
        + micro
    ).astype(np.float32)

    raw = np.stack(
        [
            np.float32(196.0) + hairlines * np.float32(0.96),
            np.float32(200.0) + hairlines * np.float32(0.99),
            np.float32(205.0) + hairlines * np.float32(1.03),
        ],
        axis=-1,
    )
    blended = np.clip(0.70 * raw + 0.30 * _box_blur_3x3(raw), 158.0, 236.0).astype(np.uint8)
    return _encode_rgb_array_to_png(blended), tile_cm, tile_cm


def generate_vertical_staebchen_tile_png(
    tile_cm: float = 30.0,
    px_per_cm: float = 18.0,
) -> tuple[bytes, float, float]:
    """Generate a seamless matte small vertical finger/stick mosaic ('matte kleine senkrechte Stäbchenfliesen') PNG.

    Models a 30x30 cm mosaic sheet of 15 x 2 vertical ceramic fingers (each 2.0 cm wide x 15.0 cm high) in soft
    matte warm stone-offwhite / light greige with subtle stick-to-stick artisan glaze variation, gentle convex
    pillowed edges, and crisp 1.8 mm recessed matte mortar joints.
    """
    n = max(240, int(round(tile_cm * px_per_cm)))
    rng = np.random.default_rng(202640)
    xs_cm = (np.arange(n, dtype=np.float32) + 0.5) * (tile_cm / n)
    ys_cm = (np.arange(n, dtype=np.float32) + 0.5) * (tile_cm / n)
    xg, yg = np.meshgrid(xs_cm, ys_cm)

    n_cols = 15  # 30.0 / 15 = 2.0 cm narrow stick width
    n_rows = 2   # 30.0 / 2  = 15.0 cm vertical stick length
    stick_w = tile_cm / n_cols
    stick_h = tile_cm / n_rows

    col_idx = np.minimum(n_cols - 1, np.floor(xg / stick_w).astype(np.int32))
    row_idx = np.minimum(n_rows - 1, np.floor(yg / stick_h).astype(np.int32))
    u = (xg - col_idx * stick_w) / np.float32(stick_w)  # [0, 1] across 2.0 cm stick width
    v = (yg - row_idx * stick_h) / np.float32(stick_h)  # [0, 1] along 15.0 cm stick height

    # Deterministic per-stick matte ceramic tone variation (+-3.6%)
    stick_hash = (col_idx * 37 + row_idx * 91) % 29
    stick_delta = ((stick_hash.astype(np.float32) / np.float32(28.0)) - np.float32(0.5)) * np.float32(13.0)

    # Subtle pillowed 3D ceramic relief across each 2.0 cm stick + fine mineral micro-grain
    crown_x = np.sin(np.float32(math.pi) * np.clip(u, 0.0, 1.0)) ** np.float32(0.45)
    crown_y = np.sin(np.float32(math.pi) * np.clip(v, 0.0, 1.0)) ** np.float32(0.18)
    edge_hi = np.exp(-(((u - np.float32(0.24)) / np.float32(0.18)) ** 2)) * np.float32(4.2)
    micro = rng.normal(0.0, 1.6, size=(n, n)).astype(np.float32)
    relief = (crown_x * crown_y - np.float32(0.75)) * np.float32(16.0) + edge_hi + stick_delta + micro

    # 1.8 mm matte warm-grey grout joint (0.09 cm on each stick edge)
    jx = np.float32(0.095 / stick_w)
    jy = np.float32(0.095 / stick_h)
    is_grout = (u < jx) | (u > (1.0 - jx)) | (v < jy) | (v > (1.0 - jy))
    is_bevel = (~is_grout) & (
        (u < jx * 1.9) | (u > (1.0 - jx * 1.9)) | (v < jy * 2.1) | (v > (1.0 - jy * 2.1))
    )

    # Matte neutral chalk-greige ceramic sticks (~RGB 215, 213, 205) + matte cement grout (~RGB 155, 153, 146)
    r_st = np.float32(215.0) + relief * np.float32(0.96)
    g_st = np.float32(213.0) + relief * np.float32(0.96)
    b_st = np.float32(205.0) + relief * np.float32(0.93)

    r = np.where(is_grout, np.float32(155.0) + micro * 0.6, np.where(is_bevel, r_st * np.float32(0.90), r_st))
    g = np.where(is_grout, np.float32(153.0) + micro * 0.6, np.where(is_bevel, g_st * np.float32(0.90), g_st))
    b = np.where(is_grout, np.float32(146.0) + micro * 0.6, np.where(is_bevel, b_st * np.float32(0.90), b_st))

    raw = np.stack([r, g, b], axis=-1)
    smoothed = np.clip(0.80 * raw + 0.20 * _box_blur_3x3(raw), 115.0, 246.0).astype(np.uint8)
    return _encode_rgb_array_to_png(smoothed), tile_cm, tile_cm


def generate_skygres_bianco_tile_png(
    px_per_cm: float = 8.0,
) -> tuple[bytes, float, float]:
    """Load `plans/skygres_bianco.png` (11800007 Skygres Bianco Matte Wand 7,5x15x1 cm Steingut) as a seamless
    12 x 4 vertical-tile sheet (physical repeat: 90.0 cm wide x 60.0 cm high -> exact 7.5 x 15.0 cm per tile).
    """
    global _SKYGRES_TILE_CACHE
    if _SKYGRES_TILE_CACHE is not None:
        return _SKYGRES_TILE_CACHE

    width_cm = 90.0   # 12 tiles * 7.5 cm
    height_cm = 60.0  # 4 tiles * 15.0 cm
    candidates = [
        _REPO_PLANS_DIR / "skygres_bianco.png",
        Path("plans/skygres_bianco.png"),
    ]
    for cand in candidates:
        if cand.is_file():
            pix = pymupdf.Pixmap(str(cand))
            if pix.n != 3:
                pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
            arr = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, 3).astype(np.float32)

            # Resample (400, 397) -> (480, 720) so every 7.5 x 15.0 cm tile has true 1:2 aspect ratio (60 x 120 px)
            out_w = max(240, int(round(width_cm * px_per_cm)))
            out_h = max(160, int(round(height_cm * px_per_cm)))
            th, tw, _ = arr.shape
            ty = np.clip((np.arange(out_h, dtype=np.float32) + 0.5) * (th / out_h) - 0.5, 0.0, th - 1.001)
            tx = np.clip((np.arange(out_w, dtype=np.float32) + 0.5) * (tw / out_w) - 0.5, 0.0, tw - 1.001)
            gx, gy = np.meshgrid(tx, ty)
            x0 = np.floor(gx).astype(np.int32)
            y0 = np.floor(gy).astype(np.int32)
            x1 = np.minimum(x0 + 1, tw - 1)
            y1 = np.minimum(y0 + 1, th - 1)
            fx = (gx - x0)[..., None]
            fy = (gy - y0)[..., None]
            res_img = (
                arr[y0, x0] * (1.0 - fy) * (1.0 - fx)
                + arr[y0, x1] * (1.0 - fy) * fx
                + arr[y1, x0] * fy * (1.0 - fx)
                + arr[y1, x1] * fy * fx
            )

            # Complete the missing vertical grout line at the periodic left/right wrap seam (x=0 / x=out_w-1)
            # matching the interior grout lines of skygres_bianco.png (~RGB 182, 180, 175)
            grout_col = np.array([182.0, 180.0, 175.0], dtype=np.float32)
            res_img[:, 0, :] = 0.25 * res_img[:, 0, :] + 0.75 * grout_col
            res_img[:, -1, :] = 0.35 * res_img[:, -1, :] + 0.65 * grout_col
            res_img[:, 1, :] *= np.float32(0.95)

            _SKYGRES_TILE_CACHE = (
                _encode_rgb_array_to_png(np.clip(res_img, 0.0, 255.0).astype(np.uint8)),
                width_cm,
                height_cm,
            )
            return _SKYGRES_TILE_CACHE

    return generate_vertical_staebchen_tile_png(tile_cm=30.0, px_per_cm=16.0)


def generate_neogres_60x60_tile_png(
    single_tile_cm: float = 60.0,
    px_per_cm: float = 8.0,
) -> tuple[bytes, float, float]:
    """Build a seamless 2x2 wall-tile grid (120x120 cm) of 60x60 cm tiles from `plans/neogres.png` for Bad.

    Rotates the 4 quadrants (0°, 90°, 270°, 180°) for natural non-repetitive stone/plaster variation and adds
    fine 2.0 mm rectified warm-beige grout lines around every 60x60 cm tile.
    """
    m = max(128, int(round(single_tile_cm * px_per_cm)))
    cache_key = (int(round(single_tile_cm * 10)), m)
    if cache_key in _NEOGRES_TILE_CACHE:
        return _NEOGRES_TILE_CACHE[cache_key]

    candidates = [
        _REPO_PLANS_DIR / "neogres.png",
        Path("plans/neogres.png"),
    ]
    for cand in candidates:
        if cand.is_file():
            pix = pymupdf.Pixmap(str(cand))
            if pix.n != 3:
                pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
            arr = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, 3).astype(np.float32)
            arr_f = _box_blur_3x3(arr)
            th, tw, _ = arr_f.shape
            ty = np.clip((np.arange(m, dtype=np.float32) + 0.5) * (th / m) - 0.5, 0.0, th - 1.001)
            tx = np.clip((np.arange(m, dtype=np.float32) + 0.5) * (tw / m) - 0.5, 0.0, tw - 1.001)
            gx, gy = np.meshgrid(tx, ty)
            x0 = np.floor(gx).astype(np.int32)
            y0 = np.floor(gy).astype(np.int32)
            x1 = np.minimum(x0 + 1, tw - 1)
            y1 = np.minimum(y0 + 1, th - 1)
            fx = (gx - x0)[..., None]
            fy = (gy - y0)[..., None]
            tile = (
                arr_f[y0, x0] * (1.0 - fy) * (1.0 - fx)
                + arr_f[y0, x1] * (1.0 - fy) * fx
                + arr[y1, x0] * fy * (1.0 - fx)
                + arr[y1, x1] * fy * fx
            )

            grid = np.zeros((2 * m, 2 * m, 3), dtype=np.float32)
            q00 = tile * np.float32(1.000)
            q01 = np.rot90(tile, 1) * np.float32(0.992)
            q10 = np.rot90(tile, 3) * np.float32(1.006)
            q11 = np.rot90(tile, 2) * np.float32(0.996)

            grout_rgb = np.median(tile.reshape(-1, 3), axis=0) * np.float32(0.86)
            grout_px = max(1, int(round(0.10 * px_per_cm)))  # ~1.0 mm per side -> 2.0 mm rectified joint

            for qy, qx, q_arr in ((0, 0, q00), (0, 1, q01), (1, 0, q10), (1, 1, q11)):
                q_mod = q_arr.copy()
                q_mod[grout_px : grout_px + 1, :, :] *= np.float32(0.94)
                q_mod[-grout_px - 1 : -grout_px, :, :] *= np.float32(0.94)
                q_mod[:, grout_px : grout_px + 1, :] *= np.float32(0.94)
                q_mod[:, -grout_px - 1 : -grout_px, :] *= np.float32(0.94)
                q_mod[:grout_px, :, :] = grout_rgb
                q_mod[-grout_px:, :, :] = grout_rgb
                q_mod[:, :grout_px, :] = grout_rgb
                q_mod[:, -grout_px:, :] = grout_rgb
                grid[qy * m : (qy + 1) * m, qx * m : (qx + 1) * m, :] = q_mod

            total_cm = 2.0 * float(single_tile_cm)
            res = (_encode_rgb_array_to_png(np.clip(grid, 0.0, 255.0).astype(np.uint8)), total_cm, total_cm)
            _NEOGRES_TILE_CACHE[cache_key] = res
            return res

    return generate_ceramic_tile_png(tile_cm=single_tile_cm, px_per_cm=4.0)


def generate_wicker_weave_png(tile_cm: float = 16.0, px_per_cm: float = 24.0) -> tuple[bytes, float, float]:
    """Generate a seamless natural woven willow/rattan basket texture ('Weidengeflecht') for the WC wicker basket."""
    n = int(round(tile_cm * px_per_cm))
    tau = np.float32(2.0 * math.pi)
    t = (np.arange(n, dtype=np.float32) + 0.5) / np.float32(n)
    tx, ty = np.meshgrid(t, t)

    # 8 vertical willow stakes x 18 horizontal woven willow rods per 16 cm tile (~0.89 cm willow rod thickness)
    n_stakes = 8.0
    n_rods = 18.0
    stake_idx = np.floor(tx * n_stakes).astype(np.int32)
    rod_idx = np.floor(ty * n_rods).astype(np.int32)
    u_cell = (tx * n_stakes) - stake_idx  # [0, 1) across one stake pitch
    v_cell = (ty * n_rods) - rod_idx      # [0, 1) across one horizontal rod pitch

    # Alternating over/under basketweave phase per (stake_idx + rod_idx) % 2
    parity = ((stake_idx + rod_idx) % 2).astype(np.float32)
    arch_phase = np.where(parity > 0.5, np.sin(math.pi * u_cell), 0.35 + 0.65 * np.cos(math.pi * (u_cell - 0.5)))

    # Cylindrical cross-section of horizontal willow rod + deep shadow gap between rows
    rod_profile = np.maximum(0.0, 1.0 - ((v_cell - 0.5) / 0.44) ** 2) ** 0.55
    gap_mask = np.abs(v_cell - 0.5) > 0.43

    # Vertical stake peeking through in the 'under' valleys
    stake_profile = np.maximum(0.0, 1.0 - ((u_cell - 0.5) / 0.24) ** 2) ** 0.6
    under_valley = (1.0 - parity) * np.exp(-(((u_cell - 0.5) / 0.26) ** 2))

    # Natural rod-to-rod honey-tan willow bark variation + fine longitudinal wood fiber grain
    rod_tone = (((rod_idx * 7 + stake_idx * 3) % 5) - 2.0) * 0.038
    fiber = 0.032 * np.sin(tau * (ty * n_rods * 7.0 + 0.2 * np.sin(tau * tx * 4.0)))

    shade = (0.52 + 0.50 * rod_profile * arch_phase + rod_tone + fiber).astype(np.float32)
    shade = np.where(under_valley > 0.35, 0.46 + 0.42 * stake_profile + fiber * 0.6, shade)
    shade = np.where(gap_mask, 0.22 + 0.16 * stake_profile, shade)
    shade = np.clip(shade, 0.18, 1.22)

    # Warm natural unbleached willow / rattan palette (~RGB 186, 146, 98)
    r = 188.0 * shade + 10.0 * np.maximum(0.0, shade - 0.95)
    g = 147.0 * shade + 7.0 * np.maximum(0.0, shade - 0.95)
    b = 98.0 * shade + 4.0 * np.maximum(0.0, shade - 0.95)
    rgb = np.stack([np.clip(r, 0, 255), np.clip(g, 0, 255), np.clip(b, 0, 255)], axis=-1).astype(np.uint8)
    return _encode_rgb_array_to_png(rgb), tile_cm, tile_cm




