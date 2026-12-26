"""Procedural floor texture generators for Sweet Home 3D (solid oak herringbone with perimeter Fries, wood deck, tile)."""

from __future__ import annotations

import math
import numpy as np
import pymupdf


def _encode_rgb_array_to_png(rgb: np.ndarray) -> bytes:
    """Encode an (H, W, 3) uint8 numpy RGB array to PNG bytes via PyMuPDF Pixmap."""
    h, w, _ = rgb.shape
    pix = pymupdf.Pixmap(pymupdf.csRGB, w, h, rgb.tobytes(), False)
    return pix.tobytes("png")


def generate_herringbone_oak_with_fries_png(
    points: list[list[float]],
    stave_w_cm: float = 10.0,
    stave_l_cm: float = 50.0,
    fries_w_cm: float = 14.0,
    inlay_w_cm: float = 1.5,
    px_per_cm: float = 2.0,
    rotate_90: bool = True,
) -> tuple[bytes, float, float]:
    """Generate a room-fitted PNG texture of massive oak herringbone parquet with perimeter Fries & dark inlay.

    Returns (png_bytes, bbox_width_cm, bbox_height_cm) suitable for Sweet Home 3D <texture fittingArea="true">.
    """
    xs = [float(p[0]) for p in points]
    ys = [float(p[1]) for p in points]
    xmin, xmax = min(xs), max(xs)
    ymin, ymax = min(ys), max(ys)
    width_cm = max(20.0, xmax - xmin)
    height_cm = max(20.0, ymax - ymin)

    # Cap pixel resolution for very large rooms so file sizes remain compact (~150-350 KB/room)
    max_dim_cm = max(width_cm, height_cm)
    eff_scale = min(px_per_cm, 1200.0 / max_dim_cm)
    eff_scale = max(1.2, eff_scale)

    w_px = max(32, int(round(width_cm * eff_scale)))
    h_px = max(32, int(round(height_cm * eff_scale)))

    # 1. Rasterize room polygon zones using PyMuPDF vector rendering:
    #    - Background / Fries zone = 1 (outer border inside room)
    #    - Inlay strip ('Ader')    = 2 (between fries_w and fries_w + inlay_w from walls)
    #    - Inner Herringbone field = 3 (eroded by fries_w + inlay_w from all walls)
    # Trick: fill polygon in green (inner field), stroke boundary with width 2*(fries_w + inlay_w) in red (inlay),
    # then stroke boundary with width 2*fries_w in blue (Fries)!
    doc = pymupdf.open()
    page = doc.new_page(width=w_px, height=h_px)
    poly_pts = [
        pymupdf.Point((float(p[0]) - xmin) / width_cm * w_px, (float(p[1]) - ymin) / height_cm * h_px)
        for p in points
    ]
    closed_pts = poly_pts + [poly_pts[0]]

    sh = page.new_shape()
    # Fill whole room green -> marks inner field
    sh.draw_polyline(closed_pts)
    sh.finish(color=None, fill=(0.0, 1.0, 0.0))
    # Stroke boundary with radius = (fries_w + inlay_w) in red -> marks inlay + fries
    r_inlay_px = 2.0 * (fries_w_cm + inlay_w_cm) * eff_scale
    sh.draw_polyline(closed_pts)
    sh.finish(color=(1.0, 0.0, 0.0), width=r_inlay_px, lineJoin=1, lineCap=1)
    # Stroke boundary with radius = fries_w in blue -> marks outer fries band
    r_fries_px = 2.0 * fries_w_cm * eff_scale
    sh.draw_polyline(closed_pts)
    sh.finish(color=(0.0, 0.0, 1.0), width=r_fries_px, lineJoin=1, lineCap=1)
    sh.commit()

    mask_pix = page.get_pixmap(alpha=False)
    zone_img = np.frombuffer(mask_pix.samples, dtype=np.uint8).reshape(mask_pix.height, mask_pix.width, 3)
    doc.close()

    # Ensure exact (h_px, w_px)
    zone_img = zone_img[:h_px, :w_px, :]
    is_fries = (zone_img[:, :, 2] > 160) & (zone_img[:, :, 0] < 100)
    is_inlay = (zone_img[:, :, 0] > 160) & (zone_img[:, :, 2] < 100)

    # 2. Vectorized 45° massive oak herringbone field (staves of stave_w_cm x stave_l_cm)
    n_ratio = max(2, int(round(stave_l_cm / stave_w_cm)))  # 50 / 10 = 5
    period = 2 * n_ratio

    xs_cm = xmin + (np.arange(w_px, dtype=np.float32) + 0.5) * (width_cm / w_px)
    ys_cm = ymin + (np.arange(h_px, dtype=np.float32) + 0.5) * (height_cm / h_px)
    xg, yg = np.meshgrid(xs_cm, ys_cm)

    inv_sqrt2 = np.float32(1.0 / math.sqrt(2.0))
    if rotate_90:
        # 90° rotated herringbone field: (x, y) -> (-y, x), so chevron rows run East-West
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

    # Unique stave indices (a, b) and normalized stave coordinates s in [0,1] (length), t in [0,1] (width)
    stave_a = np.where(u_orient, iv, iu)
    stave_b = np.where(u_orient, np.floor_divide(iu - iv, period), np.floor_divide(iu - iv - n_ratio, period))
    s_coord = np.where(u_orient, (d + fu) / n_ratio, (n_ratio - 1 - (d - n_ratio) + fv) / n_ratio)
    t_coord = np.where(u_orient, fv, fu)

    # Deterministic per-stave solid oak natural tone variation
    hval = (
        stave_a.astype(np.int64) * 73856093
        ^ stave_b.astype(np.int64) * 19349663
        ^ u_orient.astype(np.int64) * 83492791
    )
    plank_var = ((np.mod(hval, 1009).astype(np.float32) / 1009.0) - 0.5) * 2.0  # [-1, +1]
    orient_shade = np.where(u_orient, np.float32(3.5), np.float32(-3.5))  # subtle chatoyancy between 90° chevrons

    # Subtle longitudinal oak wood-grain fibers along s_coord (modulated across t_coord)
    grain_phase = t_coord * 28.0 + plank_var * 7.0 + np.sin(s_coord * 6.283) * 1.4
    grain = (np.sin(grain_phase) * 3.5 + np.sin(grain_phase * 2.7) * 1.8).astype(np.float32)

    # Base warm European solid oak RGB: ~(198, 154, 103)
    r_ch = np.float32(198.0) + plank_var * 11.0 + orient_shade + grain
    g_ch = np.float32(154.0) + plank_var * 9.5 + orient_shade * 0.85 + grain * 0.82
    b_ch = np.float32(103.0) + plank_var * 7.5 + orient_shade * 0.65 + grain * 0.60

    # Micro-bevel joints between individual 10x50 cm oak staves
    joint_w_t = 0.045  # ~0.45 cm along 10 cm width
    joint_w_s = 0.045 / n_ratio
    is_joint = (t_coord < joint_w_t) | (t_coord > 1.0 - joint_w_t) | (s_coord < joint_w_s) | (s_coord > 1.0 - joint_w_s)
    r_ch = np.where(is_joint, r_ch * 0.72, r_ch)
    g_ch = np.where(is_joint, g_ch * 0.70, g_ch)
    b_ch = np.where(is_joint, b_ch * 0.68, b_ch)

    # 3. Overlay perimeter oak Fries + dark smoked-oak inlay strip ('Ader')
    fries_grain = (np.sin(xg * 1.8) * 2.2 + np.sin(yg * 1.8) * 2.2).astype(np.float32)
    r_ch = np.where(is_fries, np.float32(194.0) + fries_grain, r_ch)
    g_ch = np.where(is_fries, np.float32(150.0) + fries_grain * 0.8, g_ch)
    b_ch = np.where(is_fries, np.float32(99.0) + fries_grain * 0.6, b_ch)

    # Dark walnut/smoked-oak inlay line framing the herringbone field
    r_ch = np.where(is_inlay, np.float32(112.0), r_ch)
    g_ch = np.where(is_inlay, np.float32(78.0), g_ch)
    b_ch = np.where(is_inlay, np.float32(46.0), b_ch)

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
    """Generate a seamless Cosentino Dekton REM (Natural Collection) worktop & backsplash texture.

    Dekton REM (inspired by Calacatta Lincoln marble) features a warm creamy off-white / alabaster background
    with distinct branching taupe-brown and warm golden-copper linear veining plus delicate grey-beige feathering.
    """
    n = int(round(tile_cm * px_per_cm))
    tau = np.float32(2.0 * math.pi)
    t = (np.arange(n, dtype=np.float32) + 0.5) / np.float32(n)
    tx, ty = np.meshgrid(t, t)

    # Periodic domain warp for organic natural marble veining movement (strictly tileable on [0, 1]^2)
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

    # Soft alabaster / warm ivory mineral cloudiness
    cloud = (
        np.sin(tau * (ux * 1.0 + uy * 1.0)) * 4.2
        + np.cos(tau * (ux * 2.0 - uy * 2.0)) * 2.8
        + np.sin(tau * (ux * 5.0 + uy * 3.0)) * 1.5
    )

    # Primary linear branching taupe-brown veins (ridged periodic bands + soft halo)
    p1 = np.abs(np.sin(math.pi * (ux * 2.0 + uy * 1.0 + 0.13 * np.sin(tau * (ux * 3.0 - uy * 2.0)))))
    vein_brown_core = np.exp(-((p1 / 0.026) ** 2)).astype(np.float32)
    vein_brown_halo = np.exp(-((p1 / 0.075) ** 2)).astype(np.float32) * 0.35

    # Secondary fine gold-copper / warm ochre veins slightly offset from primary veins
    p2 = np.abs(np.sin(math.pi * (ux * 2.0 + uy * 1.0 + 0.052 + 0.11 * np.cos(tau * (ux * 4.0 + uy * 2.0)))))
    vein_gold = np.exp(-((p2 / 0.022) ** 2)).astype(np.float32) * 0.88

    # Tertiary delicate diagonal hairline fissures
    p3 = np.abs(np.sin(math.pi * (ux * 3.0 - uy * 2.0 + 0.35 + 0.09 * np.sin(tau * (ux * 5.0 + uy * 4.0)))))
    vein_fine = np.exp(-((p3 / 0.017) ** 2)).astype(np.float32) * 0.52

    # Base creamy alabaster ivory RGB: ~(239, 234, 224)
    r = np.float32(239.0) + cloud
    g = np.float32(234.0) + cloud * 0.96
    b = np.float32(224.0) + cloud * 0.90

    # Soft taupe mineral feathering halo ~(175, 162, 148)
    r = r * (1.0 - vein_brown_halo) + 175.0 * vein_brown_halo
    g = g * (1.0 - vein_brown_halo) + 162.0 * vein_brown_halo
    b = b * (1.0 - vein_brown_halo) + 148.0 * vein_brown_halo

    # Distinct warm taupe-brown veins ~(96, 78, 63)
    r = r * (1.0 - 0.82 * vein_brown_core) + 96.0 * (0.82 * vein_brown_core)
    g = g * (1.0 - 0.82 * vein_brown_core) + 78.0 * (0.82 * vein_brown_core)
    b = b * (1.0 - 0.82 * vein_brown_core) + 63.0 * (0.82 * vein_brown_core)

    # Warm golden-copper accent veins ~(164, 118, 66)
    r = r * (1.0 - 0.72 * vein_gold) + 164.0 * (0.72 * vein_gold)
    g = g * (1.0 - 0.72 * vein_gold) + 118.0 * (0.72 * vein_gold)
    b = b * (1.0 - 0.72 * vein_gold) + 66.0 * (0.72 * vein_gold)

    # Fine mineral hairlines ~(152, 140, 126)
    r = r * (1.0 - 0.48 * vein_fine) + 152.0 * (0.48 * vein_fine)
    g = g * (1.0 - 0.48 * vein_fine) + 140.0 * (0.48 * vein_fine)
    b = b * (1.0 - 0.48 * vein_fine) + 126.0 * (0.48 * vein_fine)

    rgb = np.stack([np.clip(r, 0, 255), np.clip(g, 0, 255), np.clip(b, 0, 255)], axis=-1).astype(np.uint8)
    return _encode_rgb_array_to_png(rgb), tile_cm, tile_cm


def generate_petrol_corduroy_png(tile_cm: float = 24.0, px_per_cm: float = 12.0) -> tuple[bytes, float, float]:
    """Generate a seamless tactile Petrol wide-wale corduroy ('Cord-Stoff in Petrol') upholstery texture."""
    n = int(round(tile_cm * px_per_cm))
    tau = np.float32(2.0 * math.pi)
    t = (np.arange(n, dtype=np.float32) + 0.5) / np.float32(n)
    tx, ty = np.meshgrid(t, t)

    # 30 corduroy wales per 24 cm tile (~0.8 cm wide-wale Scandinavian furniture corduroy)
    n_wales = 30.0
    rib_cos = np.cos(tau * tx * n_wales)
    # Rounded velvety ridge profile: bright sheen on crest, deep shadow in narrow groove
    ridge = np.power(0.5 + 0.5 * rib_cos, 0.65).astype(np.float32)
    groove = np.exp(-(((1.0 + rib_cos) / 0.16) ** 2)).astype(np.float32)

    # Fine cross-tuft weave & soft velvet nap modulation
    weft = (np.sin(tau * ty * 120.0) * 0.04 + np.sin(tau * (tx * 7.0 + ty * 5.0)) * 0.035).astype(np.float32)
    shade = np.clip(0.68 + 0.44 * ridge - 0.34 * groove + weft, 0.30, 1.25)

    # Deep rich Petrol teal-blue RGB base: ~(19, 68, 78) -> crests ~(30, 92, 104), grooves ~(9, 32, 38)
    r = 19.0 * shade + 4.0 * np.maximum(0.0, ridge - 0.7)
    g = 68.0 * shade + 9.0 * np.maximum(0.0, ridge - 0.7)
    b = 78.0 * shade + 10.0 * np.maximum(0.0, ridge - 0.7)

    rgb = np.stack([np.clip(r, 0, 255), np.clip(g, 0, 255), np.clip(b, 0, 255)], axis=-1).astype(np.uint8)
    return _encode_rgb_array_to_png(rgb), tile_cm, tile_cm


def generate_oak_wood_png(tile_cm: float = 80.0, px_per_cm: float = 5.0) -> tuple[bytes, float, float]:
    """Generate a seamless warm solid oak furniture wood texture for the living room sideboard."""
    n = int(round(tile_cm * px_per_cm))
    tau = np.float32(2.0 * math.pi)
    t = (np.arange(n, dtype=np.float32) + 0.5) / np.float32(n)
    tx, ty = np.meshgrid(t, t)

    # Longitudinal wood grain along X with gentle cathedral arch waves along Y
    ring = ty * 14.0 + 0.55 * np.sin(tau * tx * 1.0) + 0.18 * np.cos(tau * (tx * 2.0 + ty * 3.0))
    grain = (np.sin(tau * ring) * 6.5 + np.sin(tau * ring * 2.3) * 3.0 + np.sin(tau * ty * 85.0) * 1.8).astype(
        np.float32
    )

    r = np.float32(178.0) + grain
    g = np.float32(134.0) + grain * 0.82
    b = np.float32(86.0) + grain * 0.60
    rgb = np.stack([np.clip(r, 0, 255), np.clip(g, 0, 255), np.clip(b, 0, 255)], axis=-1).astype(np.uint8)
    return _encode_rgb_array_to_png(rgb), tile_cm, tile_cm


def generate_chicco_greige_tile_png(
    grid_cm: float = 60.0,
    single_tile_cm: float = 30.0,
    px_per_cm: float = 8.0,
) -> tuple[bytes, float, float]:
    """Generate a seamless 2x2 tile grid of 41zero42 'Chicco Greige' 30x30x0.9 cm porcelain tiles.

    Features a warm greige matte colorbody with fine mineral granite/terrazzo grit speckles ('grits effect')
    and narrow 1.8 mm rectified grout joints.
    """
    n = int(round(grid_cm * px_per_cm))
    xs_cm = (np.arange(n, dtype=np.float32) + 0.5) * (grid_cm / n)
    ys_cm = (np.arange(n, dtype=np.float32) + 0.5) * (grid_cm / n)
    xg, yg = np.meshgrid(xs_cm, ys_cm)

    # Tile indices (2x2 tiles of 30x30 cm) for subtle per-tile natural firing tone variation
    tx_idx = np.floor(xg / single_tile_cm).astype(np.int32)
    ty_idx = np.floor(yg / single_tile_cm).astype(np.int32)
    tile_hash = ((tx_idx * 73856093 ^ ty_idx * 19349663) % 97).astype(np.float32) / 97.0 - 0.5

    # Local coordinates within each 30x30 cm tile
    lx = np.mod(xg, single_tile_cm)
    ly = np.mod(yg, single_tile_cm)
    grout_half = 0.09  # 1.8 mm rectified narrow grout joint
    is_grout = (lx < grout_half) | (lx > single_tile_cm - grout_half) | (ly < grout_half) | (ly > single_tile_cm - grout_half)

    # Soft stone cloudiness
    tau = np.float32(2.0 * math.pi)
    cloud = (
        np.sin(tau * xg / grid_cm * 2.0) * np.cos(tau * yg / grid_cm * 2.0) * 2.2
        + np.sin(tau * (xg + yg) / grid_cm * 5.0) * 1.4
    ).astype(np.float32)

    # Deterministic pixel-level mineral grit field ('Chicco grits effect')
    rng = np.random.default_rng(41042)
    grit_field = rng.random((n, n), dtype=np.float32)
    grit_field2 = rng.random((n, n), dtype=np.float32)
    # Smooth slightly with 2x2 box average so grits are 1.5-3 mm mineral fragments rather than single-pixel noise
    grit_macro = 0.25 * (
        grit_field
        + np.roll(grit_field, 1, axis=0)
        + np.roll(grit_field, 1, axis=1)
        + np.roll(np.roll(grit_field, 1, axis=0), 1, axis=1)
    )

    # Base warm Greige matte porcelain RGB: ~(182, 174, 163)
    r = np.float32(182.0) + tile_hash * 4.5 + cloud
    g = np.float32(174.0) + tile_hash * 4.2 + cloud * 0.96
    b = np.float32(163.0) + tile_hash * 3.8 + cloud * 0.92

    # Dark mineral grits (~8% coverage), medium taupe grits (~14%), light quartz flecks (~10%)
    dark_grit = grit_macro > 0.74
    med_grit = (grit_field2 > 0.86) & (~dark_grit)
    light_grit = grit_macro < 0.24

    r = np.where(med_grit, r - 18.0, r)
    g = np.where(med_grit, g - 17.0, g)
    b = np.where(med_grit, b - 15.0, b)

    r = np.where(dark_grit, r - 38.0, r)
    g = np.where(dark_grit, g - 36.0, g)
    b = np.where(dark_grit, b - 33.0, b)

    r = np.where(light_grit, r + 16.0, r)
    g = np.where(light_grit, g + 15.0, g)
    b = np.where(light_grit, b + 14.0, b)

    # Narrow rectified warm-greige grout line
    r = np.where(is_grout, np.float32(148.0), r)
    g = np.where(is_grout, np.float32(141.0), g)
    b = np.where(is_grout, np.float32(132.0), b)

    rgb = np.stack([np.clip(r, 0, 255), np.clip(g, 0, 255), np.clip(b, 0, 255)], axis=-1).astype(np.uint8)
    return _encode_rgb_array_to_png(rgb), grid_cm, grid_cm


def generate_acacia_wood_png(tile_cm: float = 120.0, px_per_cm: float = 4.0) -> tuple[bytes, float, float]:
    """Generate a seamless solid Acacia plank wood texture for the IKEA SKOGSTA dining table."""
    n = int(round(tile_cm * px_per_cm))
    tau = np.float32(2.0 * math.pi)
    t = (np.arange(n, dtype=np.float32) + 0.5) / np.float32(n)
    tx, ty = np.meshgrid(t, t)

    # 6 longitudinal acacia planks across 120 cm (~20 cm plank width)
    n_planks = 6.0
    plank_idx = np.floor(ty * n_planks).astype(np.int32)
    plank_pos = ty * n_planks - plank_idx
    plank_seam = (plank_pos < 0.022) | (plank_pos > 0.978)
    plank_tone = ((plank_idx * 37 % 7) - 3.0).astype(np.float32)

    # Characteristic lively acacia heartwood/sapwood streaks & cathedral grain
    wave = ty * 22.0 + 0.85 * np.sin(tau * tx * 1.0 + plank_idx * 1.3) + 0.30 * np.cos(tau * tx * 2.0)
    streak = np.sin(tau * wave)
    sapwood = np.exp(-(((plank_pos - 0.12) / 0.11) ** 2)).astype(np.float32) * (plank_idx % 2).astype(np.float32)

    # Rich warm golden-brown acacia base RGB ~(152, 102, 58) with darker umber streaks & lighter sapwood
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

    # Fine basketweave warp & weft threads (48 threads per 16 cm -> ~3 threads/cm) + subtle vintage mottling
    warp = np.sin(tau * tx * 48.0)
    weft = np.sin(tau * ty * 48.0)
    weave = (0.5 * (warp * np.sign(weft + 1e-4) + weft) * 0.08 + (warp * weft) * 0.05).astype(np.float32)
    mottle = (
        np.sin(tau * (tx * 2.0 + ty * 1.0)) * 0.045
        + np.cos(tau * (tx * 3.0 - ty * 2.0)) * 0.035
    ).astype(np.float32)

    shade = np.clip(1.0 + weave + mottle, 0.72, 1.26)
    # Warm espresso/cognac vintage brown base RGB ~(112, 79, 58)
    r = np.float32(112.0) * shade
    g = np.float32(79.0) * shade
    b = np.float32(58.0) * shade

    rgb = np.stack([np.clip(r, 0, 255), np.clip(g, 0, 255), np.clip(b, 0, 255)], axis=-1).astype(np.uint8)
    return _encode_rgb_array_to_png(rgb), tile_cm, tile_cm
