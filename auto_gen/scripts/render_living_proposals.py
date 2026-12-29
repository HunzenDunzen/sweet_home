#!/usr/bin/env python3
"""Generate .sh3d archives and 2D/3D comparison renderings for all 5 living-room layout proposals."""

from __future__ import annotations

import concurrent.futures
import copy
import math
import os
import subprocess
import sys
import zipfile
from pathlib import Path

import yaml

REPO_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_DIR / "src"))

from auto_gen.yaml_to_sh3d import (  # noqa: E402
    AssetBundler,
    build_home_xml,
    convert_yaml_to_sh3d,
    find_furniture_jar,
    load_merged_plan,
    serialize_home_xml,
    validate_home_xml,
)
from check_sh3d_native import find_java_exe, find_sh3d_dir  # noqa: E402

PROPOSALS = [
    {
        "id": 1,
        "yaml": "plans_converted/variants_living/vorschlag_1.yaml",
        "sh3d": "plans_converted/variants_living/vorschlag_1.sh3d",
        "plan_png": "plans_converted/renders_living_proposals/v1_grundriss.png",
        "views": [
            ("plans_converted/renders_living_proposals/v1_ansicht_1.png", 371.0, 413.0, 152.0, 210.0, 4.0, 90.0),
            ("plans_converted/renders_living_proposals/v1_ansicht_2.png", 151.0, 63.0, 148.0, 308.0, 2.0, 92.0),
        ],
    },
    {
        "id": 2,
        "yaml": "plans_converted/variants_living/vorschlag_2.yaml",
        "sh3d": "plans_converted/variants_living/vorschlag_2.sh3d",
        "plan_png": "plans_converted/renders_living_proposals/v2_grundriss.png",
        "views": [
            ("plans_converted/renders_living_proposals/v2_ansicht_1.png", 466.0, 163.0, 138.0, 286.0, 2.0, 92.0),
            ("plans_converted/renders_living_proposals/v2_ansicht_2.png", 641.0, 423.0, 148.0, 168.0, 5.0, 92.0),
        ],
    },
    {
        "id": 3,
        "yaml": "plans_converted/variants_living/vorschlag_3.yaml",
        "sh3d": "plans_converted/variants_living/vorschlag_3.sh3d",
        "plan_png": "plans_converted/renders_living_proposals/v3_grundriss.png",
        "views": [
            ("plans_converted/renders_living_proposals/v3_ansicht_1.png", 471.0, 143.0, 138.0, 288.0, 3.5, 94.0),
            ("plans_converted/renders_living_proposals/v3_ansicht_2.png", 456.0, 456.0, 150.0, 202.0, 5.0, 94.0),
        ],
    },
    {
        "id": 4,
        "yaml": "plans_converted/variants_living/vorschlag_4.yaml",
        "sh3d": "plans_converted/variants_living/vorschlag_4.sh3d",
        "plan_png": "plans_converted/renders_living_proposals/v4_grundriss.png",
        "views": [
            ("plans_converted/renders_living_proposals/v4_ansicht_1.png", 636.0, 423.0, 150.0, 175.0, 5.0, 92.0),
            ("plans_converted/renders_living_proposals/v4_ansicht_2.png", 296.0, 58.0, 148.0, 304.0, 2.5, 92.0),
        ],
    },
    {
        "id": 5,
        "yaml": "plans_converted/variants_living/vorschlag_5.yaml",
        "sh3d": "plans_converted/variants_living/vorschlag_5.sh3d",
        "plan_png": "plans_converted/renders_living_proposals/v5_grundriss.png",
        "views": [
            ("plans_converted/renders_living_proposals/v5_ansicht_1.png", 421.0, 232.0, 148.0, 270.0, 5.0, 94.0),
            ("plans_converted/renders_living_proposals/v5_ansicht_2.png", 421.0, 466.0, 152.0, 206.0, 5.0, 92.0),
        ],
    },
    {
        "id": 6,
        "yaml": "plans_converted/variants_living/vorschlag_6.yaml",
        "sh3d": "plans_converted/variants_living/vorschlag_6.sh3d",
        "plan_png": "plans_converted/renders_living_proposals/v6_grundriss.png",
        "views": [
            ("plans_converted/renders_living_proposals/v6_ansicht_1.png", 621.0, 373.0, 144.0, 173.0, 5.0, 94.0),
            ("plans_converted/renders_living_proposals/v6_ansicht_2.png", 251.0, 80.0, 146.0, 305.0, 2.0, 92.0),
        ],
    },
]

REPLACE_GROUP_IDS = {"group_couch_cosima", "group_living_tv_sideboard", "group_living_tv"}


def main() -> int:
    sh3d_dir = find_sh3d_dir(None)
    java_exe = find_java_exe(None)
    jar = find_furniture_jar()
    if jar is not None and "--allow-fallback" not in sys.argv:
        with zipfile.ZipFile(jar, "r"):
            pass

    only_ids: set[int] | None = None
    max_workers = 2
    for arg in sys.argv[1:]:
        if arg.startswith("--only="):
            only_ids = {int(x) for x in arg.split("=", 1)[1].split(",") if x.strip()}
        elif arg.startswith("--workers="):
            max_workers = max(1, int(arg.split("=", 1)[1]))

    base_yaml = REPO_DIR / "plans_converted" / "clemensstr_73_grundriss_dg.yaml"

    # 1. Regenerate main .sh3d when running full batch (skipped when --only=... targets specific variants)
    if only_ids is None:
        sh3d_main, xml_main, rep_main = convert_yaml_to_sh3d(base_yaml)
        print(f"[OK] Main SH3D regenerated: {sh3d_main} (DTD={rep_main.dtd_valid}, Semantic={rep_main.semantic_valid})")

    base_plan = load_merged_plan(base_yaml)

    proposal_blocks: list[list[str]] = []
    for prop in PROPOSALS:
        if only_ids is not None and prop["id"] not in only_ids:
            continue
        v_yaml_path = REPO_DIR / prop["yaml"]
        v_sh3d_path = REPO_DIR / prop["sh3d"]
        v_plan_png = REPO_DIR / prop["plan_png"]
        v_data = yaml.safe_load(v_yaml_path.read_text(encoding="utf-8"))

        plan_copy = copy.deepcopy(base_plan)
        excl_fx = set(v_data.get("exclude_fixture_ids", []) or [])
        if excl_fx:
            plan_copy["fixtures"] = [
                f for f in plan_copy.get("fixtures", []) if str(f.get("id", "")) not in excl_fx
            ]
        kept_groups = [
            g for g in plan_copy.get("furniture_groups", []) if str(g.get("id", "")) not in REPLACE_GROUP_IDS
        ]
        kept_groups.extend(v_data.get("furniture_groups", []))
        plan_copy["furniture_groups"] = kept_groups

        bundler = AssetBundler(jar)
        try:
            home_el = build_home_xml(plan=plan_copy, bundler=bundler, home_name=v_sh3d_path.name)
            xml_bytes = serialize_home_xml(home_el)
            rep = validate_home_xml(xml_bytes, bundled_entries=bundler.entries)
            if not rep.ok:
                raise ValueError(f"Validation failed for {v_yaml_path}: {rep.errors}")
            v_sh3d_path.parent.mkdir(parents=True, exist_ok=True)
            tmp_zip = v_sh3d_path.with_suffix(".sh3d.tmp")
            with zipfile.ZipFile(tmp_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                zf.writestr("Home.xml", xml_bytes)
                zf.writestr("ContentDigests", bundler.build_content_digests())
                for ename, raw_b in bundler.entries.items():
                    zf.writestr(ename, raw_b)
            import time
            for attempt in range(5):
                try:
                    os.replace(tmp_zip, v_sh3d_path)
                    break
                except OSError:
                    if attempt == 4:
                        raise
                    time.sleep(0.25)
        finally:
            bundler.close()

        print(f"[OK] Built & validated Proposal {prop['id']}: {v_sh3d_path}")
        block = [f"SH3D|{v_sh3d_path}|{v_plan_png}"]
        for out_rel, x, y, z, yaw, pitch, fov in prop["views"]:
            out_abs = REPO_DIR / out_rel
            block.append(f"VIEW|{out_abs}|{x}|{y}|{z}|{yaw}|{pitch}|{fov}")
        proposal_blocks.append(block)

    if "--build-only" in sys.argv or not proposal_blocks:
        return 0

    java_src = Path(__file__).with_name("Sh3dBatchProposals.java").resolve()

    lib_dir = sh3d_dir / "lib"
    j3d_dir = lib_dir / "java3d-1.6"
    if not j3d_dir.is_dir():
        j3d_dir = lib_dir / "java3d-1.5"
    yafaray_dir = lib_dir / "yafaray"

    sep = ";" if os.name == "nt" else ":"
    classpath = f"{lib_dir / '*'}{sep}{j3d_dir / '*'}"
    lib_paths = f"{j3d_dir}{sep}{yafaray_dir}" if yafaray_dir.is_dir() else str(j3d_dir)

    total_cpus = os.cpu_count() or 16
    active_workers = min(max_workers, len(proposal_blocks))
    threads_per_jvm = (total_cpus + 2) if active_workers == 1 else max(6, math.ceil((total_cpus * 1.5) / active_workers))
    spec_files: list[Path] = []
    for wi in range(active_workers):
        shard_blocks = proposal_blocks[wi::active_workers]
        sf = REPO_DIR / "plans_converted" / "variants_living" / f"_render_spec_w{wi}.txt"
        sf.write_text("\n".join(line for blk in shard_blocks for line in blk) + "\n", encoding="utf-8")
        spec_files.append(sf)

    def _boost_win32_process(proc: subprocess.Popen[bytes] | subprocess.Popen[str]) -> None:
        if os.name != "nt":
            return
        try:
            import ctypes

            k32 = ctypes.windll.kernel32
            buf = (ctypes.c_uint32 * 3)(1, 1, 0)
            k32.SetProcessInformation.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_uint32]
            handle = int(proc._handle)  # type: ignore[attr-defined]
            k32.SetProcessInformation(handle, 4, ctypes.byref(buf), ctypes.sizeof(buf))
        except Exception:
            pass

    def _run_shard(item: tuple[int, Path]) -> int:
        wi, sf = item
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
            classpath,
            str(java_src),
            str(sf),
        ]
        try:
            proc = subprocess.Popen(cmd)
            _boost_win32_process(proc)
            return proc.wait()
        finally:
            if sf.is_file():
                sf.unlink()

    if active_workers == 1:
        return _run_shard((0, spec_files[0]))

    print(
        f"[INFO] Rendering {len(proposal_blocks)} proposals across {active_workers} parallel JVM workers "
        f"({threads_per_jvm} High-QoS NORM_PRIORITY Sunflow threads/JVM across all {total_cpus}/16 logical processors)..."
    )
    with concurrent.futures.ThreadPoolExecutor(max_workers=active_workers) as pool:
        codes = list(pool.map(_run_shard, enumerate(spec_files)))
    return next((c for c in codes if c != 0), 0)


if __name__ == "__main__":
    raise SystemExit(main())
