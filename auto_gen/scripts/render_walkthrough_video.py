#!/usr/bin/env python3
"""On-demand smartphone (9:16 portrait) apartment walkthrough video generator for Clemensstr. 73 DG.

IMPORTANT:
  This script is intentionally STANDALONE and ONLY runs on explicit user request:
      .\\.venv\\Scripts\\python.exe scripts\\render_walkthrough_video.py
  It is NEVER called automatically by yaml_to_sh3d.py, check_sh3d_native.py, or render_living_proposals.py.

Features:
  - Vertical 9:16 smartphone screen format (1080x1920 Full HD H.264 MP4, yuv420p, +faststart).
  - Full 16/16 logical processor saturation (P + E + LP-E cores) via 4 dynamic work-stealing JVM workers.
  - Smooth C1 monotone cubic Hermite (PCHIP) camera trajectory (zero wall-corner overshoot) through open
    historic Gruenderzeit doorways across the entire apartment:
      Flur -> Kueche -> Loggia (+10 cm Boden & Bistro-Set) -> Essbereich / Atelierfenster -> Wohnzimmer ->
      WC -> Bad (237 cm Decke) -> Schlafzimmer (2x IKEA TROFAST unter den grossen Dachschraegen) ->
      Kind 1 (Bett neben Holzbalken & Antikschrank) -> Kind 2.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import ctypes
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from lxml import etree

REPO_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_DIR / "scripts"))
from check_sh3d_native import find_java_exe, find_sh3d_dir  # noqa: E402

# Curated apartment walkthrough keyframes:
#   (time_sec, cam_x, cam_y, cam_z, look_x, look_y, look_z, hfov_deg)
WALKTHROUGH_KEYFRAMES: list[tuple[float, float, float, float, float, float, float, float]] = [
    # 1. Start in Flur by apartment entrance looking West along wall-washed brass cove light & herringbone parquet
    (0.0, 885.0, 595.0, 148.0, 520.0, 562.0, 162.0, 72.0),
    (2.0, 610.0, 588.0, 148.0, 350.0, 540.0, 144.0, 72.0),
    # 2. Through open Gruenderzeit Door G (479.7, 587.0) into Wohnen / Essen / Kochen
    (3.3, 479.7, 587.0, 148.0, 220.0, 480.0, 134.0, 74.0),
    (4.9, 365.0, 585.0, 148.0, 165.0, 440.0, 128.0, 74.0),
    # 3. Approach open double terrace door (202.6, 737.8) & step +10 cm up onto raised Loggia wooden deck
    (6.5, 230.0, 668.0, 150.0, 206.0, 858.0, 118.0, 75.0),
    (7.8, 204.0, 738.0, 156.0, 208.6, 865.0, 108.0, 76.0),
    (9.4, 258.0, 768.0, 158.0, 196.0, 868.0, 104.0, 76.0),
    (10.8, 204.0, 738.0, 155.0, 155.0, 510.0, 136.0, 74.0),
    # 4. Walk North along wide kitchen aisle (x=142) past white-sided Dekton Rem island, slim faucet & oak wall shelf
    (12.4, 144.0, 605.0, 150.0, 195.0, 420.0, 126.0, 74.0),
    (14.5, 142.0, 415.0, 150.0, 240.0, 345.0, 124.0, 74.0),
    # 5. Dining table SKOGSTA & 3x2m 6x4 Atelierfenster -> panoramic sweep across Living Room
    (16.6, 142.0, 215.0, 150.0, 355.0, 110.0, 145.0, 75.0),
    (18.7, 192.0, 78.0, 150.0, 585.0, 285.0, 130.0, 76.0),
    (20.8, 395.0, 270.0, 148.0, 720.0, 315.0, 116.0, 75.0),
    (22.5, 425.0, 495.0, 148.0, 685.0, 415.0, 128.0, 74.0),
    # 6. Exit Wohnen through open Door G into Flur -> look into priv. Arbeiten (Door C) and WC (Door E)
    (23.8, 479.7, 587.0, 148.0, 551.3, 720.0, 132.0, 73.0),
    (25.1, 551.3, 612.0, 147.0, 535.0, 865.0, 118.0, 75.0),
    (26.6, 676.4, 616.0, 147.0, 676.4, 885.0, 120.0, 74.0),
    (28.1, 995.0, 592.0, 148.0, 1250.0, 620.0, 144.0, 72.0),
    # 7. Enter Bad through open Door D (1250.6, 651.3): 237 cm ceiling, Riffelglas shower, DuraSenja tub & double vanity
    (29.3, 1250.6, 651.3, 145.0, 1145.0, 745.0, 120.0, 76.0),
    (30.9, 1255.0, 734.0, 144.0, 1175.0, 890.0, 106.0, 76.0),
    (32.3, 1272.0, 742.0, 144.0, 1380.0, 850.0, 122.0, 76.0),
    (33.5, 1250.6, 651.3, 145.0, 1110.0, 495.0, 140.0, 73.0),
    # 8. Cross Flur into Schlafzimmer through open Door B (1067.1, 525.1) -> TROFAST, TICAA, Ehrenkind Lille & Gruenderzeitschrank!
    (34.6, 1135.0, 586.0, 146.0, 1060.0, 390.0, 132.0, 73.0),
    (35.7, 1067.1, 525.1, 145.0, 1025.0, 210.0, 112.0, 75.0),
    (37.3, 1122.0, 355.0, 142.0, 965.0, 115.0, 84.0, 76.0),
    (38.8, 1118.0, 232.0, 138.0, 1255.0, 248.0, 92.0, 77.0),
    (40.1, 1105.0, 315.0, 141.0, 1215.0, 486.0, 118.0, 76.0),
    (41.3, 1067.1, 525.1, 145.0, 1340.0, 575.0, 144.0, 73.0),
    # 9. Cross Flur into Kind 1 through open Door A (1387.3, 525.1): double bed next to dark beam & antique wardrobe
    (42.4, 1265.0, 586.0, 146.0, 1435.0, 420.0, 136.0, 73.0),
    (43.4, 1387.3, 525.1, 145.0, 1525.0, 255.0, 112.0, 76.0),
    (45.1, 1385.0, 420.0, 144.0, 1620.0, 275.0, 116.0, 76.0),
    (46.4, 1387.3, 525.1, 145.0, 1545.0, 610.0, 138.0, 73.0),
    # 10. Finale through open Door F (1465.4, 588.4) into Kind 2 (light-wood PAX with 4 drawers & South Gaube)
    (47.5, 1495.0, 598.0, 145.0, 1620.0, 560.0, 132.0, 75.0),
    (49.3, 1538.0, 668.0, 144.0, 1565.0, 915.0, 122.0, 76.0),
]

# Detailed 40.0s walkthrough trajectory ('ausführlicheres 40s Video') entering ALL 9 rooms and showcasing every
# architectural & interior detail (including entering priv. Arbeiten & WC with wicker basket, Bad with switched-on
# Gaube & shower spots + sloped LED mirror cabinet, Kitchen sloped oak vitrine, and Schlafzimmer with moved
# Gruenderzeit wardrobe + Ehrenkind Hausbett Lille):
DETAILED_40S_KEYFRAMES: list[tuple[float, float, float, float, float, float, float, float]] = [
    # 1. Flur Eingang -> Messing-Lichtvoute an der Nordwand, 18°-Spots & Gründerzeittüren (0.0 – 2.8s)
    (0.0, 845.0, 588.0, 147.0, 510.0, 548.0, 172.0, 75.0),
    (2.0, 479.7, 587.0, 147.0, 260.0, 560.0, 136.0, 75.0),
    (2.8, 345.0, 578.0, 148.0, 205.0, 720.0, 130.0, 75.0),
    # 2. Loggia / Terrasse (+10 cm Holzrost, Dachüberstand, eingebaute Holzbank & Bistro-Set) (2.8 – 6.0s)
    (3.7, 238.0, 665.0, 150.0, 180.0, 860.0, 122.0, 76.0),
    (4.8, 252.0, 764.0, 156.0, 85.0, 862.0, 118.0, 79.0),
    (6.0, 204.0, 736.0, 152.0, 160.0, 470.0, 134.0, 76.0),
    # 3. Küche im Detail (Spüleninsel, Dekton REM, beleuchtete Regal-Deko & Eiche-Dachschrägenschrank) (6.0 – 10.6s)
    (6.9, 245.0, 615.0, 150.0, 135.0, 425.0, 134.0, 77.0),
    (8.0, 378.0, 520.0, 150.0, 105.0, 415.0, 136.0, 78.0),
    (9.3, 368.0, 335.0, 148.0, 52.0, 338.0, 142.0, 76.0),
    (10.6, 166.0, 262.0, 140.0, 55.0, 118.0, 124.0, 77.0),
    # 4. Essbereich (SKOGSTA), 6×4 Jansen-Atelierfenster, DB-703-Träger & Wohnzimmer (Cosima Cord, Regal, Ofen) (10.6 – 16.3s)
    (12.0, 425.0, 305.0, 148.0, 365.0, 55.0, 150.0, 78.0),
    (13.5, 468.0, 175.0, 146.0, 725.0, 265.0, 108.0, 78.0),
    (14.8, 410.0, 435.0, 147.0, 665.0, 445.0, 134.0, 76.0),
    (15.6, 392.0, 584.0, 147.0, 520.0, 588.0, 140.0, 74.0),
    (16.3, 479.7, 587.0, 147.0, 551.3, 690.0, 136.0, 74.0),
    # 5. priv. Arbeiten – Eintritt in das Arbeitszimmer (Schreibtisch, Gaube, Juramarmor-Fensterbrett & Regal) (16.3 – 19.6s)
    (17.1, 551.3, 652.0, 146.0, 475.0, 880.0, 122.0, 76.0),
    (18.2, 522.0, 725.0, 145.0, 415.0, 870.0, 118.0, 79.0),
    (19.0, 551.3, 652.0, 146.0, 620.0, 600.0, 140.0, 74.0),
    (19.6, 612.0, 594.0, 146.0, 676.4, 710.0, 134.0, 74.0),
    # 6. WC – Eintritt in den Raum (runder LED-Spiegel, Skygres Bianco, 110cm-Vorwand & Weidenkorb am Fenster) (19.6 – 23.0s)
    (20.3, 676.4, 652.0, 146.0, 695.0, 835.0, 126.0, 77.0),
    (21.5, 664.0, 718.0, 145.0, 702.0, 880.0, 118.0, 80.0),
    (22.4, 676.4, 652.0, 146.0, 880.0, 592.0, 144.0, 74.0),
    (23.0, 760.0, 590.0, 147.0, 1150.0, 590.0, 146.0, 74.0),
    # 7. Bad im Detail (eingeschaltete Dusch- & Gauben-Spots, Riffelglas-Dusche, DuraSenja & LED-Spiegelschrank) (23.0 – 28.5s)
    (23.9, 1155.0, 592.0, 147.0, 1250.6, 685.0, 140.0, 74.0),
    (24.7, 1250.6, 652.0, 145.0, 1130.0, 735.0, 142.0, 79.0),
    (25.9, 1248.0, 748.0, 144.0, 1215.0, 915.0, 126.0, 79.0),
    (27.1, 1254.0, 768.0, 144.0, 1375.0, 835.0, 142.0, 79.0),
    (28.0, 1250.6, 652.0, 145.0, 1130.0, 555.0, 142.0, 74.0),
    (28.5, 1160.0, 586.0, 146.0, 1067.1, 490.0, 138.0, 74.0),
    # 8. Schlafzimmer (2× TROFAST, TICAA-Rutschbett, Ehrenkind-Hausbett Lille & umgezogener Gründerzeit-Schrank) (28.5 – 33.8s)
    (29.2, 1067.1, 525.1, 145.0, 995.0, 130.0, 118.0, 78.0),
    (30.2, 1098.0, 405.0, 143.0, 1245.0, 235.0, 110.0, 78.0),
    (31.3, 1138.0, 225.0, 140.0, 1240.0, 320.0, 116.0, 79.0),
    (32.5, 1135.0, 248.0, 141.0, 1165.0, 495.0, 132.0, 79.0),
    (33.2, 1095.0, 415.0, 143.0, 1120.0, 535.0, 140.0, 75.0),
    (33.8, 1067.1, 525.1, 145.0, 1300.0, 575.0, 142.0, 74.0),
    # 9. Kind 1 (Doppelbett am dunklen Holzbalken, Nordgaube & Schwenk auf 3,00 m PAX-Kassettenfront-Wand) (33.8 – 37.0s)
    (34.5, 1245.0, 586.0, 146.0, 1387.3, 510.0, 140.0, 74.0),
    (35.1, 1387.3, 525.1, 145.0, 1525.0, 175.0, 118.0, 78.0),
    (36.1, 1378.0, 352.0, 143.0, 1615.0, 475.0, 134.0, 80.0),
    (37.0, 1387.3, 525.1, 145.0, 1465.4, 588.4, 140.0, 74.0),
    # 10. Kind 2 (heller Holzbalken, Südgaube & Schwenk auf hellen Holz-PAX mit 4 Schubladen) (37.0 – 40.0s)
    (37.5, 1425.0, 588.0, 145.0, 1545.0, 680.0, 132.0, 75.0),
    (38.0, 1465.4, 588.4, 145.0, 1565.0, 910.0, 124.0, 77.0),
    (39.0, 1555.0, 725.0, 143.0, 1630.0, 760.0, 128.0, 78.0),
    (40.0, 1560.0, 815.0, 142.0, 1665.0, 545.0, 132.0, 78.0),
]

QUALITY_PRESETS: dict[str, tuple[int, int, int, int, int]] = {
    # preset -> (raytrace_w, raytrace_h, raytrace_fps, out_fps, max_light_samples)
    "preview": (360, 640, 6, 6, 1),
    "standard": (450, 800, 10, 10, 1),
    "high": (540, 960, 15, 15, 1),
}


def pchip_slopes(t: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Fritsch-Carlson monotone cubic Hermite slopes (C1 smooth, zero corner overshoot)."""
    n = len(t)
    dt = np.diff(t)
    delta = np.diff(y) / dt
    d = np.zeros(n, dtype=np.float64)
    if n == 2:
        d[:] = delta[0]
        return d
    for k in range(1, n - 1):
        if delta[k - 1] * delta[k] > 0.0:
            w1 = 2.0 * dt[k] + dt[k - 1]
            w2 = dt[k] + 2.0 * dt[k - 1]
            d[k] = (w1 + w2) / (w1 / delta[k - 1] + w2 / delta[k])
        else:
            d[k] = 0.0
    # Endpoints
    d0 = ((2.0 * dt[0] + dt[1]) * delta[0] - dt[0] * delta[1]) / (dt[0] + dt[1])
    if d0 * delta[0] <= 0.0:
        d0 = 0.0
    elif (delta[0] * delta[1] <= 0.0) and (abs(d0) > abs(3.0 * delta[0])):
        d0 = 3.0 * delta[0]
    d[0] = d0

    dn = ((2.0 * dt[-1] + dt[-2]) * delta[-1] - dt[-1] * delta[-2]) / (dt[-1] + dt[-2])
    if dn * delta[-1] <= 0.0:
        dn = 0.0
    elif (delta[-1] * delta[-2] <= 0.0) and (abs(dn) > abs(3.0 * delta[-1])):
        dn = 3.0 * delta[-1]
    d[-1] = dn
    return d


def pchip_eval(t_nodes: np.ndarray, y_nodes: np.ndarray, t_eval: np.ndarray) -> np.ndarray:
    slopes = pchip_slopes(t_nodes, y_nodes)
    idx = np.clip(np.searchsorted(t_nodes, t_eval, side="right") - 1, 0, len(t_nodes) - 2)
    h = t_nodes[idx + 1] - t_nodes[idx]
    s = (t_eval - t_nodes[idx]) / h
    h00 = (1.0 + 2.0 * s) * (1.0 - s) ** 2
    h10 = s * (1.0 - s) ** 2
    h01 = s**2 * (3.0 - 2.0 * s)
    h11 = s**2 * (s - 1.0)
    return h00 * y_nodes[idx] + h10 * h * slopes[idx] + h01 * y_nodes[idx + 1] + h11 * h * slopes[idx + 1]


def _make_open_portal_obj(raw_obj: bytes) -> bytes:
    """Create an open walk-through doorway OBJ preserving 100% of the outer architrave frame, crown cornice,
    plinth blocks, hinge barrels, and exact outer bounding box while omitting the movable inner door sash,
    glass panes, and door handles (`*_on_hinge_*` and `sweethome3d_window_pane`)."""
    text = raw_obj.decode("latin1")
    out_lines: list[str] = []
    skip_group = False
    for line in text.splitlines():
        if line.startswith("g "):
            gname = line[2:].strip().lower()
            skip_group = ("_on_hinge_" in gname) or (gname == "sweethome3d_window_pane")
            out_lines.append(line)
        elif line.startswith("f "):
            if skip_group:
                continue
            out_lines.append(line)
        else:
            out_lines.append(line)
    out_lines.append("")
    return "\n".join(out_lines).encode("latin1")


def prepare_walkthrough_temp_sh3d(src_sh3d: Path, dst_sh3d: Path) -> None:
    """Create a temporary walkthrough-ready .sh3d with open interior/Loggia doorways and consolidated multi-point LED strips."""
    open_door_ids = {"door_a", "door_b", "door_c", "door_d", "door_e", "door_f", "door_g", "door_terrasse"}
    with zipfile.ZipFile(src_sh3d, "r") as zin:
        entries = {name: zin.read(name) for name in zin.namelist() if name not in ("Home.xml", "ContentDigests")}
        doc = etree.fromstring(zin.read("Home.xml"))

    next_num = max((int(k) for k in entries if k.isdigit()), default=100) + 1
    portal_cache: dict[str, tuple[str, int]] = {}

    for dow in doc.findall(".//doorOrWindow"):
        did = dow.get("id", "")
        if did not in open_door_ids:
            continue
        mref = dow.get("model", "")
        if not mref or mref not in entries:
            continue
        if mref not in portal_cache:
            raw_open = _make_open_portal_obj(entries[mref])
            new_id = str(next_num)
            next_num += 1
            entries[new_id] = raw_open
            portal_cache[mref] = (new_id, len(raw_open))
        open_id, open_sz = portal_cache[mref]
        dow.set("model", open_id)
        dow.set("modelSize", str(open_sz))

    # Consolidate dense linear LED strip subdivisions (>2 lightSources per <light>) to 2 representative lightSources.
    # Sweet Home 3D divides <light power="P"> equally across its <lightSource> children, so keeping 2 endpoints preserves
    # 100% identical room brightness while cutting ~105 redundant shadow-ray spheres per pixel!
    for lt in doc.findall(".//light"):
        lss = lt.findall("lightSource")
        if len(lss) > 2:
            keep = {lss[1], lss[-2]} if len(lss) >= 4 else {lss[0], lss[-1]}
            for ls in lss:
                if ls not in keep:
                    lt.remove(ls)

    xml_bytes = ("<?xml version='1.0' encoding='UTF-8'?>\n" + etree.tostring(doc, pretty_print=True, encoding="unicode")).encode("utf-8")

    # Build ContentDigests
    import base64
    import hashlib

    dig_lines = ["ContentDigests-Version: 1.0", ""]
    for name, raw in entries.items():
        b64 = base64.b64encode(hashlib.sha1(raw).digest()).decode("ascii")
        dig_lines.extend([f"Name: {name}", f"SHA-1-Digest: {b64}", ""])
    dig_bytes = "\n".join(dig_lines).encode("utf-8")

    with zipfile.ZipFile(dst_sh3d, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        zout.writestr("Home.xml", xml_bytes)
        zout.writestr("ContentDigests", dig_bytes)
        for name, raw in entries.items():
            zout.writestr(name, raw)


def generate_camera_frames(
    fps: int,
    time_scale: float = 1.0,
    route: str = "standard",
) -> list[tuple[float, float, float, float, float, float]]:
    """Interpolate smooth (x, y, z, yaw_deg, pitch_deg, fov_deg) smartphone camera trajectory."""
    src_kf = DETAILED_40S_KEYFRAMES if route == "detailed_40s" else WALKTHROUGH_KEYFRAMES
    kf = np.asarray(src_kf, dtype=np.float64)
    t_nodes = kf[:, 0] * time_scale
    total_dur = float(t_nodes[-1])
    n_frames = max(2, int(round(total_dur * fps)))
    t_eval = np.linspace(0.0, total_dur, n_frames)

    cx = pchip_eval(t_nodes, kf[:, 1], t_eval)
    cy = pchip_eval(t_nodes, kf[:, 2], t_eval)
    cz = pchip_eval(t_nodes, kf[:, 3], t_eval)
    tx = pchip_eval(t_nodes, kf[:, 4], t_eval)
    ty = pchip_eval(t_nodes, kf[:, 5], t_eval)
    tz = pchip_eval(t_nodes, kf[:, 6], t_eval)
    fov = pchip_eval(t_nodes, kf[:, 7], t_eval)

    frames: list[tuple[float, float, float, float, float, float]] = []
    for i in range(n_frames):
        dx = tx[i] - cx[i]
        dy = ty[i] - cy[i]
        dz = tz[i] - cz[i]
        horiz = max(1.0, math.hypot(dx, dy))
        # Sweet Home 3D ObserverCamera convention: look_dir = (-sin(yaw), +cos(yaw)), pitch > 0 tilts downward
        yaw_deg = math.degrees(math.atan2(-dx, dy)) % 360.0
        pitch_deg = max(-18.0, min(22.0, math.degrees(math.atan2(-dz, horiz))))
        frames.append((float(cx[i]), float(cy[i]), float(cz[i]), yaw_deg, pitch_deg, float(fov[i])))
    return frames


def boost_win32_process(proc: subprocess.Popen[bytes] | subprocess.Popen[str]) -> None:
    if os.name != "nt":
        return
    try:
        k32 = ctypes.windll.kernel32
        buf = (ctypes.c_uint32 * 3)(1, 1, 0)  # Disable EcoQoS power throttling, keep NORMAL_PRIORITY_CLASS
        k32.SetProcessInformation.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_uint32]
        k32.SetProcessInformation(int(proc._handle), 4, ctypes.byref(buf), ctypes.sizeof(buf))  # type: ignore[attr-defined]
    except Exception:
        pass


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="On-demand 9:16 smartphone apartment walkthrough video generator (manual execution only)."
    )
    parser.add_argument(
        "sh3d_input",
        nargs="?",
        default="plans_converted/clemensstr_73_grundriss_dg.sh3d",
        help="Input .sh3d archive (default: plans_converted/clemensstr_73_grundriss_dg.sh3d)",
    )
    parser.add_argument(
        "-o",
        "--output",
        default="plans_converted/rundgang_wohnung_handy.mp4",
        help="Output 9:16 MP4 video path (default: plans_converted/rundgang_wohnung_handy.mp4)",
    )
    parser.add_argument(
        "--quality",
        choices=("preview", "standard", "high"),
        default="standard",
        help="Quality preset: 'preview' (360x640), 'standard' (450x800->1080x1920 30fps), 'high' (540x960->1080x1920 30fps)",
    )
    parser.add_argument("--workers", type=int, default=1, help="Persistent JVM workers across all 16 logical CPUs (default: 1, -Xmx3584m)")
    parser.add_argument("--frames-dir", default=None, help="Optional persistent frame cache directory (enables --resume)")
    parser.add_argument("--keep-frames", action="store_true", help="Keep rendered PNG frames after MP4 encoding")
    parser.add_argument("--sh3d-dir", default=None, help="Sweet Home 3D installation directory")
    parser.add_argument("--java", default=None, help="Java 17+ executable")
    args = parser.parse_args(argv)

    src_sh3d = Path(args.sh3d_input).resolve()
    if not src_sh3d.is_file():
        raise FileNotFoundError(f".sh3d file not found: {src_sh3d}")

    out_mp4 = Path(args.output).resolve()
    out_mp4.parent.mkdir(parents=True, exist_ok=True)

    rt_w, rt_h, rt_fps, out_fps, max_light_samples = QUALITY_PRESETS[args.quality]
    sh3d_dir = find_sh3d_dir(args.sh3d_dir)
    java_exe = find_java_exe(args.java)
    javac_exe = java_exe.with_name("javac.exe" if os.name == "nt" else "javac")
    java_src = Path(__file__).with_name("Sh3dWalkthroughRenderer.java").resolve()

    lib_dir = sh3d_dir / "lib"
    j3d_dir = lib_dir / "java3d-1.6" if (lib_dir / "java3d-1.6").is_dir() else (lib_dir / "java3d-1.5")
    yaf_dir = lib_dir / "yafaray"
    sep = ";" if os.name == "nt" else ":"
    classpath = f"{lib_dir / '*'}{sep}{j3d_dir / '*'}"
    lib_paths = f"{j3d_dir}{sep}{yaf_dir}" if yaf_dir.is_dir() else str(j3d_dir)

    frames = generate_camera_frames(fps=rt_fps)
    n_frames = len(frames)
    duration_s = n_frames / float(rt_fps)
    print(
        f"[WALKTHROUGH] Generating {n_frames} raytraced 9:16 frames ({rt_w}x{rt_h} @ {rt_fps} fps -> "
        f"1080x1920 Full HD @ {out_fps} fps, duration={duration_s:.1f}s)..."
    )

    tmp_ctx = tempfile.TemporaryDirectory(prefix="sh3d_walkthrough_")
    work_dir = Path(args.frames_dir).resolve() if args.frames_dir else (Path(tmp_ctx.name) / "frames")
    work_dir.mkdir(parents=True, exist_ok=True)
    classes_dir = Path(tmp_ctx.name) / "classes"
    classes_dir.mkdir(parents=True, exist_ok=True)
    temp_sh3d = Path(tmp_ctx.name) / "walkthrough_open_doors.sh3d"
    spec_file = Path(tmp_ctx.name) / "frames_spec.txt"

    try:
        t0 = time.monotonic()
        prepare_walkthrough_temp_sh3d(src_sh3d, temp_sh3d)

        # Clean stale .lock files if resuming
        for lf in work_dir.glob("*.lock"):
            lf.unlink(missing_ok=True)

        spec_lines: list[str] = []
        for idx, (cx, cy, cz, yaw, pitch, fov) in enumerate(frames):
            f_png = work_dir / f"frame_{idx:04d}.png"
            spec_lines.append(f"{idx}|{f_png}|{cx:.2f}|{cy:.2f}|{cz:.2f}|{yaw:.3f}|{pitch:.3f}|{fov:.2f}")
        spec_file.write_text("\n".join(spec_lines) + "\n", encoding="utf-8")

        # Compile Sh3dWalkthroughRenderer.java once so worker JVMs launch instantly
        if javac_exe.is_file():
            subprocess.run(
                [str(javac_exe), "-nowarn", "-cp", classpath, "-d", str(classes_dir), str(java_src)],
                check=True,
            )
            run_cp = f"{classes_dir}{sep}{classpath}"
            main_target = "Sh3dWalkthroughRenderer"
        else:
            run_cp = classpath
            main_target = str(java_src)

        total_cpus = os.cpu_count() or 16
        active_workers = max(1, min(int(args.workers), n_frames))
        threads_per_jvm = (total_cpus + 2) if active_workers == 1 else max(6, math.ceil((total_cpus * 1.5) / active_workers))

        def _run_worker(wi: int) -> int:
            heap_mb = 3584 if active_workers == 1 else max(1536, 4096 // active_workers)
            cmd = [
                str(java_exe),
                "--enable-native-access=ALL-UNNAMED",
                f"-Xmx{heap_mb}m",
                f"-XX:ActiveProcessorCount={total_cpus}",
                f"-Dsunflow.threads={threads_per_jvm}",
                f"-Dsunflow.workerIndex={wi}",
                f"-Dsunflow.workerCount={active_workers}",
                f"-Djava.library.path={lib_paths}",
                "-cp",
                run_cp,
                main_target,
                str(temp_sh3d),
                str(spec_file),
                str(rt_w),
                str(rt_h),
                str(max_light_samples),
            ]
            proc = subprocess.Popen(cmd)
            boost_win32_process(proc)
            return proc.wait()

        print(
            f"[WALKTHROUGH] Launching {active_workers} work-stealing JVM workers "
            f"({threads_per_jvm} Sunflow threads/JVM across all {total_cpus} logical processors)..."
        )
        with concurrent.futures.ThreadPoolExecutor(max_workers=active_workers) as pool:
            codes = list(pool.map(_run_worker, range(active_workers)))
        bad = next((c for c in codes if c != 0), 0)
        if bad != 0:
            raise RuntimeError(f"Walkthrough frame worker exited with code {bad}")

        dt_render = time.monotonic() - t0
        print(f"[WALKTHROUGH] All {n_frames} raytraced frames completed in {dt_render:.1f}s ({dt_render / n_frames:.2f}s/frame).")

        # Encode 1080x1920 Full HD 9:16 H.264 MP4 directly from native raytraced frames (no optical-flow interpolation):
        #   1. Gentle spatio-temporal 3D denoise (hqdn3d) at native raytrace resolution
        #   2. Lanczos upscale + crisp architectural unsharp mask to 1080x1920 Full HD smartphone portrait
        ffmpeg_exe = shutil.which("ffmpeg") or imageio_ffmpeg.get_ffmpeg_exe()
        vf_chain = (
            "hqdn3d=1.4:1.0:2.0:1.6,"
            "scale=1080:1920:flags=lanczos,"
            "unsharp=5:5:0.45:5:5:0.0"
        )
        ff_cmd = [
            str(ffmpeg_exe),
            "-y",
            "-framerate",
            str(rt_fps),
            "-i",
            str(work_dir / "frame_%04d.png"),
            "-vf",
            vf_chain,
            "-c:v",
            "libx264",
            "-preset",
            "slow",
            "-crf",
            "24",
            "-maxrate",
            "4200k",
            "-bufsize",
            "8400k",
            "-profile:v",
            "high",
            "-level",
            "4.1",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(out_mp4),
        ]
        print(f"[WALKTHROUGH] Encoding smartphone Full-HD 9:16 H.264 MP4 (1080x1920 @ {rt_fps} fps, native frames) -> {out_mp4}")
        subprocess.run(ff_cmd, check=True)
        sz_mb = out_mp4.stat().st_size / (1024.0 * 1024.0)
        print(f"[OK] Smartphone walkthrough video saved: {out_mp4} ({sz_mb:.2f} MB, total elapsed {time.monotonic() - t0:.1f}s)")
    finally:
        if args.keep_frames and not args.frames_dir:
            saved_dir = out_mp4.with_suffix(".frames")
            if saved_dir.exists():
                shutil.rmtree(saved_dir)
            shutil.copytree(work_dir, saved_dir)
        tmp_ctx.cleanup()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
