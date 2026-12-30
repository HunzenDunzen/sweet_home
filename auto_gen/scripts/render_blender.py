#!/usr/bin/env python3
"""Automated Sweet Home 3D (.sh3d) -> Blender 4.3 Cycles GPU (oneAPI + OIDN) pipeline for Clemensstr. 73 DG.

Keeps `plans_converted/*.yaml` -> `yaml_to_sh3d.py` -> `.sh3d` as the Single Source of Truth, exports 100% of
Sweet Home 3D's native CSG walls, floors, dormers, furniture, and lights via `Sh3dBlenderExporter.java`, and
renders photorealistic architectural interior/overview photos and the on-demand 9:16 Full-HD smartphone video
on the Intel Arc GPU using Blender 4.3 Cycles + OpenImageDenoise.

Usage:
  # Render all 4 overview 3D views + all 15 interior gallery views:
  .\\.venv\\Scripts\\python.exe scripts\\render_blender.py --photos

  # Render specific interior views only (fast iteration):
  .\\.venv\\Scripts\\python.exe scripts\\render_blender.py --photos --no-overview --filter 01_wohnen,07_bad,10_wc

  # Render the standalone 9:16 Full-HD smartphone walkthrough video (open doors, native frames, NO minterpolate):
  .\\.venv\\Scripts\\python.exe scripts\\render_blender.py --video
"""

from __future__ import annotations

import argparse
import copy
import json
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
import yaml

REPO_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_DIR / "src"))
sys.path.insert(0, str(REPO_DIR / "scripts"))
from auto_gen.yaml_to_sh3d import (  # noqa: E402
    AssetBundler,
    build_home_xml,
    find_furniture_jar,
    load_merged_plan,
    serialize_home_xml,
)
from check_sh3d_native import find_java_exe, find_sh3d_dir  # noqa: E402
from render_walkthrough_video import (  # noqa: E402
    generate_camera_frames,
    prepare_walkthrough_temp_sh3d,
)

DEFAULT_BLENDER_CANDIDATES = [
    Path(r"C:\tools\Blender\blender-5.3.1-windows-x64\blender.exe"),
    Path(r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"),
    Path(r"C:\Program Files\Blender Foundation\Blender 4.3\blender.exe"),
]

# Exact 15 interior gallery camera definitions matching Sh3dNativeCheck.java:
# (filename, x_cm, y_cm, z_cm, yaw_deg, pitch_deg, hfov_deg)
INTERIOR_GALLERY_VIEWS: list[tuple[str, float, float, float, float, float, float]] = [
    ("01_wohnen_gesamt.png", 141.0, 60.0, 148.0, 316.0, 1.5, 92.0),
    ("02_kueche_dekton_rem.png", 431.0, 278.0, 152.0, 74.0, 4.0, 92.0),
    ("02b_kueche_eichenschrank.png", 168.0, 258.0, 136.0, 138.0, 5.0, 82.0),
    ("03_wohnzimmer_atelierfenster.png", 402.0, 483.0, 152.0, 182.0, 1.5, 94.0),
    ("04_schlafen_gauben.png", 1067.0, 505.0, 145.0, 180.0, 1.0, 96.0),
    ("04b_schlafen_kinderbetten.png", 1175.0, 105.0, 136.0, 16.0, 4.0, 98.0),
    ("05_kind1.png", 1560.0, 108.0, 138.0, 18.0, 1.0, 98.0),
    ("05b_kind1_antikschrank.png", 1375.0, 465.0, 142.0, 218.0, 3.0, 98.0),
    ("06_kind2.png", 1521.0, 553.0, 142.0, 349.0, -1.0, 86.0),
    ("06b_kind2_pax.png", 1548.0, 922.0, 138.0, 198.0, -1.0, 88.0),
    ("07_bad.png", 1211.0, 680.0, 145.0, 336.0, 4.0, 88.0),
    ("07b_bad_dusche_riffelglas.png", 1295.0, 918.0, 132.0, 150.0, -1.0, 88.0),
    ("08_flur.png", 1431.0, 589.0, 145.0, 90.0, 1.0, 84.0),
    ("09_arbeiten.png", 485.0, 676.0, 144.0, 2.0, 5.0, 96.0),
    ("10_wc.png", 674.0, 676.0, 146.0, 358.0, 8.0, 96.0),
    ("11_loggia_holzverkleidung.png", 296.0, 756.0, 156.0, 39.0, 7.5, 102.0),
]

VIDEO_PRESETS: dict[str, tuple[int, int, int, int]] = {
    # preset -> (render_w, render_h, fps, cycles_samples)
    "preview": (450, 800, 8, 16),
    "standard": (540, 960, 10, 20),
    "high": (540, 960, 12, 22),
    "detailed": (576, 1024, 15, 24),
    "ultra": (720, 1280, 15, 32),
}


def find_blender_exe(explicit: str | None = None) -> Path:
    if explicit:
        p = Path(explicit)
        if p.is_file():
            return p
        raise FileNotFoundError(f"Blender executable not found at {p}")
    env_b = os.environ.get("BLENDER_EXE")
    if env_b and Path(env_b).is_file():
        return Path(env_b)
    # Auto-discover newest installed Blender (5.x / 4.5 LTS / 4.3+) across C:\tools\Blender and Program Files
    dynamic_cands: list[Path] = []
    for root in (Path(r"C:\tools\Blender"), Path(r"C:\Program Files\Blender Foundation")):
        if root.is_dir():
            dynamic_cands.extend(sorted(root.glob("*/blender.exe"), reverse=True))
    for cand in dynamic_cands + DEFAULT_BLENDER_CANDIDATES:
        if cand.is_file():
            return cand
    which_b = shutil.which("blender")
    if which_b:
        return Path(which_b)
    raise FileNotFoundError("Could not locate Blender 4.2+ executable. Pass --blender explicitly.")


def extract_daylight_portals(plan_yaml: Path) -> list[dict]:
    """Extract Cycles daylight light-portal descriptors for all exterior windows, Loggia doors & 7 DFF skylights."""
    if not plan_yaml.is_file():
        return []
    data = yaml.safe_load(plan_yaml.read_text(encoding="utf-8")) or {}
    portals: list[dict] = []

    for win in data.get("windows", []):
        facing = str(win.get("facing", "south")).lower()
        x = float(win["x"])
        y = float(win["y"])
        w = float(win["width"])
        h = float(win["height"])
        elev = float(win.get("elevation", 98.0))
        th = float(win.get("wall_thickness", 25.0))
        # Place portal 4 cm outside exterior wall face aiming inward into the room
        if facing == "north":
            # Exterior is North (-y_sh3d -> +Y_bl); inward ray goes South (+y_sh3d -> -Y_bl)
            py = y - 0.5 * th - 4.0
            nx, ny, nz = 0.0, -1.0, 0.0
        else:
            # Exterior is South (+y_sh3d -> -Y_bl); inward ray goes North (-y_sh3d -> +Y_bl)
            py = y + 0.5 * th + 4.0
            nx, ny, nz = 0.0, 1.0, 0.0
        portals.append(
            {
                "id": str(win["id"]),
                "x_cm": x,
                "y_cm": py,
                "z_cm": elev + 0.5 * h,
                "w_cm": w + 8.0,
                "h_cm": h + 8.0,
                "nx": nx,
                "ny": ny,
                "nz": nz,
            }
        )

    for door in data.get("doors", []):
        if door.get("kind") == "terrace_double_door":
            portals.append(
                {
                    "id": str(door["id"]),
                    "x_cm": float(door["x"]),
                    "y_cm": float(door["y"]) + 14.0,
                    "z_cm": float(door.get("elevation", 12.0)) + 0.5 * float(door["height"]),
                    "w_cm": float(door["width"]) + 10.0,
                    "h_cm": float(door["height"]) + 10.0,
                    "nx": 0.0,
                    "ny": 1.0,
                    "nz": 0.0,
                }
            )

    for dff in data.get("roof_windows", []):
        slope_side = str(dff.get("slope_side", "north")).lower()
        pitch_rad = math.radians(float(dff.get("pitch_deg", 40.36)))
        sp, cp = math.sin(pitch_rad), math.cos(pitch_rad)
        # Normal pointing INWARD (downward -Z_bl and away from roof slope)
        if slope_side == "north":
            # North roof pitches down toward North (+Y_bl); outward normal is (0, +sin, +cos), inward is (0, -sin, -cos)
            ny, nz = -sp, -cp
            off_y_cm = -18.0 * sp
        else:
            # South roof pitches down toward South (-Y_bl); outward normal is (0, -sin, +cos), inward is (0, +sin, -cos)
            ny, nz = +sp, -cp
            off_y_cm = +18.0 * sp
        portals.append(
            {
                "id": str(dff["id"]),
                "x_cm": float(dff["x"]),
                "y_cm": float(dff["y"]) + off_y_cm,
                "z_cm": float(dff["center_elevation"]) + 18.0 * cp,
                "w_cm": float(dff["width"]) + 10.0,
                "h_cm": float(dff.get("sloped_length", 119.0)) + 10.0,
                "nx": 0.0,
                "ny": ny,
                "nz": nz,
            }
        )
    return portals


def load_lighting_yaml_map(lighting_yaml: Path) -> dict[str, dict]:
    if not lighting_yaml.is_file():
        return {}
    data = yaml.safe_load(lighting_yaml.read_text(encoding="utf-8")) or {}
    out: dict[str, dict] = {}
    for grp in data.get("lighting_groups", []):
        for it in grp.get("items", []):
            lid = it.get("id")
            if lid:
                out[str(lid)] = dict(it)
    return out


def export_sh3d_to_blender_cache(
    sh3d_file: Path,
    cache_dir: Path,
    sh3d_dir: Path,
    java_exe: Path,
    force: bool = False,
) -> tuple[Path, Path]:
    obj_file = cache_dir / "scene.obj"
    lights_json = cache_dir / "scene_lights.json"
    exporter_java = REPO_DIR / "scripts" / "Sh3dBlenderExporter.java"

    if (
        not force
        and obj_file.is_file()
        and lights_json.is_file()
        and obj_file.stat().st_mtime >= sh3d_file.stat().st_mtime
        and obj_file.stat().st_mtime >= exporter_java.stat().st_mtime
    ):
        return obj_file, lights_json

    cache_dir.mkdir(parents=True, exist_ok=True)
    # Clean old cached textures/obj before fresh export
    for old in cache_dir.iterdir():
        if old.is_file() and old.suffix.lower() in (".obj", ".mtl", ".png", ".jpg", ".jpeg", ".json"):
            old.unlink()

    lib_dir = sh3d_dir / "lib"
    j3d_dir = lib_dir / "java3d-1.6"
    if not j3d_dir.is_dir():
        j3d_dir = lib_dir / "java3d-1.5"
    yafaray_dir = lib_dir / "yafaray"
    sep = ";" if os.name == "nt" else ":"
    classpath = f"{lib_dir / '*'}{sep}{j3d_dir / '*'}"
    lib_paths = f"{j3d_dir}{sep}{yafaray_dir}" if yafaray_dir.is_dir() else str(j3d_dir)

    cmd = [
        str(java_exe),
        "--enable-native-access=ALL-UNNAMED",
        "-Xmx3072m",
        f"-Djava.library.path={lib_paths}",
        "-cp",
        classpath,
        str(exporter_java),
        str(sh3d_file),
        str(obj_file),
        str(lights_json),
    ]
    print(f"[EXPORT] Exporting {sh3d_file.name} -> {obj_file} ...")
    subprocess.run(cmd, check=True)
    return obj_file, lights_json


def run_blender_jobs(blender_exe: Path, spec: dict, jobs_json_path: Path) -> None:
    jobs_json_path.parent.mkdir(parents=True, exist_ok=True)
    jobs_json_path.write_text(json.dumps(spec, indent=2), encoding="utf-8")
    worker_py = REPO_DIR / "scripts" / "blender_scene_worker.py"
    cmd = [
        str(blender_exe),
        "--background",
        "--python-exit-code",
        "1",
        "--python",
        str(worker_py),
        "--",
        "--jobs",
        str(jobs_json_path),
    ]
    subprocess.run(cmd, check=True)


def render_photos(
    sh3d_file: Path,
    blender_exe: Path,
    sh3d_dir: Path,
    java_exe: Path,
    lighting_map: dict[str, dict],
    width: int = 1200,
    height: int = 826,
    samples: int = 96,
    include_overview: bool = True,
    interior_filter: str | None = None,
    force_export: bool = False,
) -> None:
    cache_dir = sh3d_file.parent / ".blender_cache"
    obj_file, lights_json = export_sh3d_to_blender_cache(
        sh3d_file, cache_dir, sh3d_dir, java_exe, force=force_export
    )
    meta = json.loads(lights_json.read_text(encoding="utf-8"))
    top_cam = meta["topCamera"]
    obs_cam = meta["observerCamera"]

    views: list[dict] = []
    if include_overview:
        views.extend(
            [
                {
                    "output": str(sh3d_file.with_suffix(".sh3d_3d_top.png")),
                    "mode": "cutaway_top",
                    "x": top_cam["x"],
                    "y": top_cam["y"],
                    "z": top_cam["z"],
                    "yaw_rad": top_cam["yaw_rad"],
                    "pitch_rad": top_cam["pitch_rad"],
                    "fov_rad": top_cam["fov_rad"],
                },
                {
                    "output": str(sh3d_file.with_suffix(".sh3d_3d_interior.png")),
                    "mode": "interior",
                    "x": obs_cam["x"],
                    "y": obs_cam["y"],
                    "z": obs_cam["z"],
                    "yaw_rad": obs_cam["yaw_rad"],
                    "pitch_rad": obs_cam["pitch_rad"],
                    "fov_rad": obs_cam["fov_rad"],
                },
                {
                    "output": str(sh3d_file.with_suffix(".sh3d_3d_gauben.png")),
                    "mode": "interior",
                    "x": 1086.0,
                    "y": 473.0,
                    "z": 145.0,
                    "yaw_deg": 180.0,
                    "pitch_deg": -3.0,
                    "fov_deg": 86.0,
                },
                {
                    "output": str(sh3d_file.with_suffix(".sh3d_3d_roof.png")),
                    "mode": "exterior_roof",
                    "x": top_cam["x"],
                    "y": top_cam["y"],
                    "z": top_cam["z"],
                    "yaw_rad": top_cam["yaw_rad"],
                    "pitch_rad": top_cam["pitch_rad"],
                    "fov_rad": top_cam["fov_rad"],
                },
            ]
        )

    interior_dir = sh3d_file.parent / "renders_interior"
    tokens = [t.strip() for t in interior_filter.split(",") if t.strip()] if interior_filter else []

    for fname, x, y, z, yaw_deg, pitch_deg, fov_deg in INTERIOR_GALLERY_VIEWS:
        if tokens and not any(fname.startswith(t) or f"_{t}" in fname for t in tokens):
            continue
        views.append(
            {
                "output": str(interior_dir / fname),
                "mode": "interior",
                "x": x,
                "y": y,
                "z": z,
                "yaw_deg": yaw_deg,
                "pitch_deg": pitch_deg,
                "fov_deg": fov_deg,
            }
        )

    alt_fname = "02c_kueche_oberschraenke.png"
    want_alt_kueche = not tokens or any(alt_fname.startswith(t) or f"_{t}" in alt_fname for t in tokens)

    if not views and not want_alt_kueche:
        print("[WARN] No views matched filter.")
        return

    plan_yaml = sh3d_file.with_suffix(".yaml")
    daylight_portals = extract_daylight_portals(plan_yaml)
    if views:
        spec = {
            "obj_path": str(obj_file),
            "lights_json": str(lights_json),
            "lighting_yaml_map": lighting_map,
            "daylight_portals": daylight_portals,
            "width": width,
            "height": height,
            "samples": samples,
            "adaptive_threshold": 0.02,
            "denoise_prefilter": "ACCURATE",
            "fast_gi_mode": False,
            "save_blend_path": str(sh3d_file.with_suffix(".blend")),
            "views": views,
        }
        t0 = time.perf_counter()
        run_blender_jobs(blender_exe, spec, cache_dir / "photo_jobs.json")
        print(f"[DONE] Rendered {len(views)} architectural Blender photos in {time.perf_counter() - t0:.1f}s.")

    if want_alt_kueche:
        render_alt_kitchen_oberschraenke_photo(
            plan_yaml=plan_yaml,
            out_png=interior_dir / alt_fname,
            blender_exe=blender_exe,
            sh3d_dir=sh3d_dir,
            java_exe=java_exe,
            lighting_map=lighting_map,
            daylight_portals=daylight_portals,
            width=width,
            height=height,
            samples=samples,
        )


def render_alt_kitchen_oberschraenke_photo(
    plan_yaml: Path,
    out_png: Path,
    blender_exe: Path,
    sh3d_dir: Path,
    java_exe: Path,
    lighting_map: dict[str, dict],
    daylight_portals: list[dict],
    width: int = 1200,
    height: int = 826,
    samples: int = 96,
) -> None:
    """Render alternative Perspective 2 (`02c_kueche_oberschraenke.png`) with the 3 Schüller framed-glass upper cabinets
    (`kueche_os_glas_1..3`) instead of the oak wall shelf (`kueche_wandregal_eiche`)."""
    alt_kitchen_yaml = plan_yaml.parent / "kueche_familie_haupt_oberschraenke.yaml"
    if not alt_kitchen_yaml.is_file():
        return

    t0 = time.perf_counter()
    base_plan = load_merged_plan(plan_yaml)
    alt_kueche_data = yaml.safe_load(alt_kitchen_yaml.read_text(encoding="utf-8")) or {}
    replace_kitchen_groups = {
        "group_kueche_wandzeile",
        "group_kueche_insel",
        "group_kueche_barhocker",
        "group_kueche_regal_deko",
    }
    plan = copy.deepcopy(base_plan)
    plan["furniture_groups"] = [
        g for g in plan.get("furniture_groups", []) if g.get("id") not in replace_kitchen_groups
    ] + copy.deepcopy(alt_kueche_data.get("furniture_groups", []))

    alt_lighting_map = copy.deepcopy(lighting_map)
    for grp in plan.get("lighting_groups", []):
        new_items = []
        for it in grp.get("items", []):
            if it.get("id") == "light_dg_e_regal_deko_spot":
                alt_lighting_map.pop("light_dg_e_regal_deko_spot", None)
                continue
            if it.get("id") == "light_dg_e_kueche_led":
                it = dict(it)
                it["label"] = "DG-E-K1 – Unterbau-LED-Streifen unter den 3 Rahmenglas-Oberschränken (2,36m)"
                it["x"] = 47.0
                it["y"] = 378.8
                it["width"] = 236.0
                it["elevation"] = 147.3
                alt_lighting_map["light_dg_e_kueche_led"] = dict(it)
            new_items.append(it)
        grp["items"] = new_items

    with tempfile.TemporaryDirectory(prefix="sh3d_alt_kueche_", ignore_cleanup_errors=True) as tmp_str:
        tmp_dir = Path(tmp_str)
        alt_sh3d = tmp_dir / "alt_kueche_oberschraenke.sh3d"
        bundler = AssetBundler(find_furniture_jar())
        try:
            home_el = build_home_xml(plan=plan, bundler=bundler, home_name=alt_sh3d.name)
            xml_bytes = serialize_home_xml(home_el)
            with zipfile.ZipFile(alt_sh3d, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                zf.writestr("Home.xml", xml_bytes)
                zf.writestr("ContentDigests", bundler.build_content_digests())
                for entry_name, raw_bytes in bundler.entries.items():
                    zf.writestr(entry_name, raw_bytes)
        finally:
            bundler.close()

        alt_cache = tmp_dir / "blender_cache"
        obj_file, lights_json = export_sh3d_to_blender_cache(
            alt_sh3d, alt_cache, sh3d_dir, java_exe, force=True
        )
        out_png.parent.mkdir(parents=True, exist_ok=True)
        # Exact Perspective 2 (`02_kueche_dekton_rem.png`) camera for 1:1 comparison:
        spec = {
            "obj_path": str(obj_file),
            "lights_json": str(lights_json),
            "lighting_yaml_map": alt_lighting_map,
            "daylight_portals": daylight_portals,
            "width": width,
            "height": height,
            "samples": samples,
            "adaptive_threshold": 0.02,
            "denoise_prefilter": "ACCURATE",
            "fast_gi_mode": False,
            "views": [
                {
                    "output": str(out_png),
                    "mode": "interior",
                    "x": 431.0,
                    "y": 278.0,
                    "z": 152.0,
                    "yaw_deg": 74.0,
                    "pitch_deg": 4.0,
                    "fov_deg": 92.0,
                }
            ],
        }
        run_blender_jobs(blender_exe, spec, tmp_dir / "alt_kueche_job.json")
    print(f"[DONE] Rendered alternative Perspective 2 ({out_png.name}) in {time.perf_counter() - t0:.1f}s.")


def render_walkthrough_video(
    sh3d_file: Path,
    out_mp4: Path,
    blender_exe: Path,
    sh3d_dir: Path,
    java_exe: Path,
    lighting_map: dict[str, dict],
    quality: str = "high",
    time_scale: float = 1.0,
    route: str = "standard",
) -> None:
    rw, rh, fps, samples = VIDEO_PRESETS[quality]
    frames = generate_camera_frames(fps=fps, time_scale=time_scale, route=route)
    n_frames = len(frames)
    dur_s = n_frames / float(fps)

    print("=" * 84)
    print("Blender 5.3 Cycles GPU Smartphone Walkthrough Video (9:16 Full-HD 1080x1920)")
    print(f"  Source .sh3d   : {sh3d_file}")
    print(f"  Output .mp4    : {out_mp4}")
    print(f"  Camera route   : {route} ({dur_s:.2f} s)")
    print(f"  Quality preset : {quality} (Cycles GPU {rw}x{rh} @ {fps} fps, {samples} samples + OIDN -> 1080x1920)")
    print(f"  Frames         : {n_frames} native frames ({dur_s:.2f} s, NO minterpolate optical-flow)")
    print("=" * 84)

    t0 = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="sh3d_blender_vid_", ignore_cleanup_errors=True) as tmp_str:
        tmp_dir = Path(tmp_str)
        open_sh3d = tmp_dir / "walkthrough_open_doors.sh3d"
        prepare_walkthrough_temp_sh3d(sh3d_file, open_sh3d)

        vid_cache = tmp_dir / "blender_export"
        obj_file, lights_json = export_sh3d_to_blender_cache(
            open_sh3d, vid_cache, sh3d_dir, java_exe, force=True
        )

        frames_dir = tmp_dir / "frames"
        frames_dir.mkdir(parents=True, exist_ok=True)

        views = [
            {
                "output": str(frames_dir / f"frame_{idx:05d}.png"),
                "mode": "interior",
                "x": cx,
                "y": cy,
                "z": cz,
                "yaw_deg": yaw,
                "pitch_deg": pitch,
                "fov_deg": fov,
            }
            for idx, (cx, cy, cz, yaw, pitch, fov) in enumerate(frames)
        ]

        daylight_portals = extract_daylight_portals(sh3d_file.with_suffix(".yaml"))
        spec = {
            "obj_path": str(obj_file),
            "lights_json": str(lights_json),
            "lighting_yaml_map": lighting_map,
            "daylight_portals": daylight_portals,
            "width": rw,
            "height": rh,
            "samples": samples,
            "adaptive_threshold": 0.032,
            "denoise_prefilter": "FAST",
            "fast_gi_mode": True,
            "views": views,
        }
        run_blender_jobs(blender_exe, spec, tmp_dir / "video_jobs.json")

        # Encode compact H.264 1080x1920 smartphone MP4 WITHOUT optical-flow minterpolate
        ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
        out_mp4.parent.mkdir(parents=True, exist_ok=True)
        vf_chain = "scale=1080:1920:flags=lanczos,unsharp=5:5:0.45:5:5:0.0"
        ff_cmd = [
            ffmpeg_exe,
            "-y",
            "-framerate",
            str(fps),
            "-i",
            str(frames_dir / "frame_%05d.png"),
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
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(out_mp4),
        ]
        print("[FFMPEG] Encoding 1080x1920 H.264 MP4 (CRF 24, maxrate 4200k, +faststart, no minterpolate)...")
        subprocess.run(ff_cmd, check=True)

    size_mb = out_mp4.stat().st_size / (1024.0 * 1024.0)
    print(f"[DONE] Walkthrough video saved to {out_mp4} ({size_mb:.2f} MB) in {(time.perf_counter() - t0) / 60.0:.1f} min.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Sweet Home 3D -> Blender 4.3 Cycles GPU rendering pipeline.")
    parser.add_argument(
        "sh3d_input",
        nargs="?",
        default="plans_converted/clemensstr_73_grundriss_dg.sh3d",
        help="Input .sh3d file (default: plans_converted/clemensstr_73_grundriss_dg.sh3d)",
    )
    parser.add_argument("--photos", action="store_true", help="Render overview & interior gallery photos via Blender")
    parser.add_argument("--no-overview", action="store_true", help="Skip the 4 overview 3D views when running --photos")
    parser.add_argument("--filter", default=None, help="Comma-separated interior view prefix filter (e.g. 01_wohnen,10_wc)")
    parser.add_argument("--width", type=int, default=1200, help="Photo width in pixels (default: 1200)")
    parser.add_argument("--height", type=int, default=826, help="Photo height in pixels (default: 826)")
    parser.add_argument("--samples", type=int, default=96, help="Cycles max samples per photo (default: 96)")
    parser.add_argument("--force-export", action="store_true", help="Force re-exporting .sh3d to .blender_cache")
    parser.add_argument("--video", action="store_true", help="Render 9:16 Full-HD smartphone walkthrough video via Blender")
    parser.add_argument(
        "--video-route",
        choices=("standard", "detailed_40s"),
        default="standard",
        help="Walkthrough camera route: 'standard' (49.3s) or 'detailed_40s' (40.0s entering all 9 rooms in detail)",
    )
    parser.add_argument(
        "--video-output",
        default=None,
        help="Output walkthrough MP4 path (defaults to rundgang_wohnung_handy.mp4 or rundgang_wohnung_ausfuehrlich_40s.mp4)",
    )
    parser.add_argument(
        "--video-quality",
        choices=("preview", "standard", "high", "detailed", "ultra"),
        default=None,
        help="Walkthrough video quality preset (default: 'detailed' for detailed_40s, else 'high')",
    )
    parser.add_argument("--time-scale", type=float, default=1.0, help="Walkthrough duration multiplier (default: 1.0)")
    parser.add_argument("--blender", default=None, help="Path to Blender 4.2+ executable")
    parser.add_argument("--sh3d-dir", default=None, help="Path to Sweet Home 3D installation")
    parser.add_argument("--java", default=None, help="Path to Java 11+ executable")
    args = parser.parse_args(argv)

    if not args.photos and not args.video:
        parser.error("Specify --photos and/or --video.")

    sh3d_file = (REPO_DIR / args.sh3d_input).resolve() if not Path(args.sh3d_input).is_absolute() else Path(args.sh3d_input).resolve()
    if not sh3d_file.is_file():
        raise FileNotFoundError(f".sh3d file not found: {sh3d_file}")

    blender_exe = find_blender_exe(args.blender)
    sh3d_dir = find_sh3d_dir(args.sh3d_dir)
    java_exe = find_java_exe(args.java)
    lighting_map = load_lighting_yaml_map(sh3d_file.parent / "lighting.yaml")

    if args.photos:
        render_photos(
            sh3d_file=sh3d_file,
            blender_exe=blender_exe,
            sh3d_dir=sh3d_dir,
            java_exe=java_exe,
            lighting_map=lighting_map,
            width=args.width,
            height=args.height,
            samples=args.samples,
            include_overview=not args.no_overview,
            interior_filter=args.filter,
            force_export=args.force_export,
        )

    if args.video:
        default_mp4 = (
            "plans_converted/rundgang_wohnung_ausfuehrlich_40s.mp4"
            if args.video_route == "detailed_40s"
            else "plans_converted/rundgang_wohnung_handy.mp4"
        )
        vid_out_str = args.video_output or default_mp4
        vid_qual = args.video_quality or ("detailed" if args.video_route == "detailed_40s" else "high")
        out_mp4 = (REPO_DIR / vid_out_str).resolve() if not Path(vid_out_str).is_absolute() else Path(vid_out_str).resolve()
        render_walkthrough_video(
            sh3d_file=sh3d_file,
            out_mp4=out_mp4,
            blender_exe=blender_exe,
            sh3d_dir=sh3d_dir,
            java_exe=java_exe,
            lighting_map=lighting_map,
            quality=vid_qual,
            time_scale=args.time_scale,
            route=args.video_route,
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
