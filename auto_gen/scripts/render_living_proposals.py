#!/usr/bin/env python3
"""Generate .sh3d archives and 2D/3D comparison renderings for all 5 living-room layout proposals."""

from __future__ import annotations

import copy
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
            ("plans_converted/renders_living_proposals/v1_ansicht_1.png", 1415.0, 885.0, 152.0, 30.0, 4.0, 90.0),
            ("plans_converted/renders_living_proposals/v1_ansicht_2.png", 1635.0, 1235.0, 148.0, 128.0, 2.0, 92.0),
        ],
    },
    {
        "id": 2,
        "yaml": "plans_converted/variants_living/vorschlag_2.yaml",
        "sh3d": "plans_converted/variants_living/vorschlag_2.sh3d",
        "plan_png": "plans_converted/renders_living_proposals/v2_grundriss.png",
        "views": [
            ("plans_converted/renders_living_proposals/v2_ansicht_1.png", 1320.0, 1135.0, 138.0, 106.0, 2.0, 92.0),
            ("plans_converted/renders_living_proposals/v2_ansicht_2.png", 1145.0, 875.0, 148.0, 348.0, 5.0, 92.0),
        ],
    },
    {
        "id": 3,
        "yaml": "plans_converted/variants_living/vorschlag_3.yaml",
        "sh3d": "plans_converted/variants_living/vorschlag_3.sh3d",
        "plan_png": "plans_converted/renders_living_proposals/v3_grundriss.png",
        "views": [
            ("plans_converted/renders_living_proposals/v3_ansicht_1.png", 1315.0, 1155.0, 138.0, 108.0, 3.5, 94.0),
            ("plans_converted/renders_living_proposals/v3_ansicht_2.png", 1330.0, 842.0, 150.0, 22.0, 5.0, 94.0),
        ],
    },
    {
        "id": 4,
        "yaml": "plans_converted/variants_living/vorschlag_4.yaml",
        "sh3d": "plans_converted/variants_living/vorschlag_4.sh3d",
        "plan_png": "plans_converted/renders_living_proposals/v4_grundriss.png",
        "views": [
            ("plans_converted/renders_living_proposals/v4_ansicht_1.png", 1150.0, 875.0, 150.0, 355.0, 5.0, 92.0),
            ("plans_converted/renders_living_proposals/v4_ansicht_2.png", 1490.0, 1240.0, 148.0, 124.0, 2.5, 92.0),
        ],
    },
    {
        "id": 5,
        "yaml": "plans_converted/variants_living/vorschlag_5.yaml",
        "sh3d": "plans_converted/variants_living/vorschlag_5.sh3d",
        "plan_png": "plans_converted/renders_living_proposals/v5_grundriss.png",
        "views": [
            ("plans_converted/renders_living_proposals/v5_ansicht_1.png", 1365.0, 1066.0, 148.0, 90.0, 5.0, 94.0),
            ("plans_converted/renders_living_proposals/v5_ansicht_2.png", 1365.0, 832.0, 152.0, 26.0, 5.0, 92.0),
        ],
    },
    {
        "id": 6,
        "yaml": "plans_converted/variants_living/vorschlag_6.yaml",
        "sh3d": "plans_converted/variants_living/vorschlag_6.sh3d",
        "plan_png": "plans_converted/renders_living_proposals/v6_grundriss.png",
        "views": [
            ("plans_converted/renders_living_proposals/v6_ansicht_1.png", 1165.0, 925.0, 144.0, 353.0, 5.0, 94.0),
            ("plans_converted/renders_living_proposals/v6_ansicht_2.png", 1535.0, 1218.0, 146.0, 125.0, 2.0, 92.0),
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
    for arg in sys.argv[1:]:
        if arg.startswith("--only="):
            only_ids = {int(x) for x in arg.split("=", 1)[1].split(",") if x.strip()}

    base_yaml = REPO_DIR / "plans_converted" / "clemensstr_73_grundriss_dg.yaml"

    # 1. Regenerate main .sh3d when running full batch (skipped when --only=... targets specific variants)
    if only_ids is None:
        sh3d_main, xml_main, rep_main = convert_yaml_to_sh3d(base_yaml)
        print(f"[OK] Main SH3D regenerated: {sh3d_main} (DTD={rep_main.dtd_valid}, Semantic={rep_main.semantic_valid})")

    base_plan = load_merged_plan(base_yaml)

    spec_lines: list[str] = []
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
            with zipfile.ZipFile(v_sh3d_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                zf.writestr("Home.xml", xml_bytes)
                zf.writestr("ContentDigests", bundler.build_content_digests())
                for ename, raw_b in bundler.entries.items():
                    zf.writestr(ename, raw_b)
        finally:
            bundler.close()

        print(f"[OK] Built & validated Proposal {prop['id']}: {v_sh3d_path}")
        if only_ids is not None and prop["id"] not in only_ids:
            continue
        spec_lines.append(f"SH3D|{v_sh3d_path}|{v_plan_png}")
        if only_ids is not None and prop["id"] in (1, 4):
            # Only 2D wall clearance changed slightly for 1 & 4; skip re-raytracing unchanged 3D views if PNGs exist
            if all((REPO_DIR / r).is_file() for r, *_ in prop["views"]):
                continue
        for out_rel, x, y, z, yaw, pitch, fov in prop["views"]:
            out_abs = REPO_DIR / out_rel
            spec_lines.append(f"VIEW|{out_abs}|{x}|{y}|{z}|{yaw}|{pitch}|{fov}")

    spec_file = REPO_DIR / "plans_converted" / "variants_living" / "_render_spec.txt"
    spec_file.write_text("\n".join(spec_lines) + "\n", encoding="utf-8")

    if "--build-only" in sys.argv:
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

    cmd = [
        str(java_exe),
        "--enable-native-access=ALL-UNNAMED",
        f"-Djava.library.path={lib_paths}",
        "-cp",
        classpath,
        str(java_src),
        str(spec_file),
    ]
    proc = subprocess.run(cmd, check=False)
    if spec_file.is_file():
        spec_file.unlink()
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
