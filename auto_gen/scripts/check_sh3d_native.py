#!/usr/bin/env python3
"""Control script: verify a .sh3d file using Sweet Home 3D's native Java engine and optionally render 2D/3D views."""

from __future__ import annotations

import argparse
import concurrent.futures
import math
import os
import shutil
import subprocess
from pathlib import Path

ALL_INTERIOR_PREFIXES = (
    "01_wohnen",
    "02_kueche",
    "03_wohnzimmer",
    "04_schlafen",
    "04b_schlafen",
    "05_kind1",
    "05b_kind1",
    "06_kind2",
    "06b_kind2",
    "07_bad",
    "07b_bad",
    "08_flur",
    "09_arbeiten",
    "10_wc",
    "11_loggia",
)

DEFAULT_SH3D_DIRS = [
    Path(r"C:\tools\Sweet Home 3D"),
    Path(r"C:\Program Files\Sweet Home 3D"),
    Path(r"C:\Program Files (x86)\Sweet Home 3D"),
]

DEFAULT_JAVA_CANDIDATES = [
    Path(r"C:\Users\chris\AppData\Local\Programs\PyCharm\jbr\bin\java.exe"),
    Path(r"C:\Users\chris\AppData\Local\Programs\Android Studio\jbr\bin\java.exe"),
    Path(r"C:\Program Files\PDF24\jre\bin\java.exe"),
]


def find_sh3d_dir(explicit: str | None) -> Path:
    if explicit:
        p = Path(explicit)
        if (p / "lib" / "SweetHome3D.jar").is_file():
            return p
        raise FileNotFoundError(f"SweetHome3D.jar not found under {p}")
    for d in DEFAULT_SH3D_DIRS:
        if (d / "lib" / "SweetHome3D.jar").is_file():
            return d
    raise FileNotFoundError("Could not find Sweet Home 3D installation. Pass --sh3d-dir explicitly.")


def find_java_exe(explicit: str | None) -> Path:
    if explicit:
        p = Path(explicit)
        if p.is_file():
            return p
        raise FileNotFoundError(f"java executable not found at {p}")
    if os.environ.get("JAVA_HOME"):
        jh = Path(os.environ["JAVA_HOME"]) / "bin" / ("java.exe" if os.name == "nt" else "java")
        if jh.is_file():
            return jh
    which_java = shutil.which("java")
    if which_java:
        return Path(which_java)
    for cand in DEFAULT_JAVA_CANDIDATES:
        if cand.is_file():
            return cand
    raise FileNotFoundError("Could not locate a Java 11+ executable. Pass --java explicitly.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Load a .sh3d file directly via Sweet Home 3D's Java library and optionally render 2D/3D views."
    )
    parser.add_argument(
        "sh3d_input",
        nargs="?",
        default="plans_converted/clemensstr_73_grundriss_dg.sh3d",
        help="Path to .sh3d file (default: plans_converted/clemensstr_73_grundriss_dg.sh3d)",
    )
    parser.add_argument(
        "--render-png",
        nargs="?",
        const="AUTO",
        default=None,
        help="Render native Sweet Home 3D 2D PlanComponent to PNG (default: <sh3d>.sh3d_plan.png)",
    )
    parser.add_argument(
        "--render-3d",
        action="store_true",
        help="Also render 3D bird's-eye and interior PNG views using Sweet Home 3D PhotoRenderer",
    )
    parser.add_argument(
        "--render-interior-dir",
        nargs="?",
        const="AUTO",
        default=None,
        help="Render all interior room views into a directory (default: <sh3d_dir>/renders_interior)",
    )
    parser.add_argument(
        "--interior-filter",
        default=None,
        help="Optional comma-separated filename prefixes/substrings to filter interior gallery views (e.g. '01,02,03')",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=1,
        help="Number of parallel JVM worker processes (default: 1 persistent JVM using all 16/16 logical CPUs at 100%%)",
    )
    parser.add_argument("--sh3d-dir", default=None, help="Sweet Home 3D installation directory")
    parser.add_argument("--java", default=None, help="Path to Java 11+ executable")
    args = parser.parse_args(argv)

    sh3d_file = Path(args.sh3d_input).resolve()
    if not sh3d_file.is_file():
        raise FileNotFoundError(f".sh3d file not found: {sh3d_file}")

    sh3d_dir = find_sh3d_dir(args.sh3d_dir)
    java_exe = find_java_exe(args.java)
    java_src = Path(__file__).with_name("Sh3dNativeCheck.java").resolve()

    lib_dir = sh3d_dir / "lib"
    j3d_dir = lib_dir / "java3d-1.6"
    if not j3d_dir.is_dir():
        j3d_dir = lib_dir / "java3d-1.5"
    yafaray_dir = lib_dir / "yafaray"

    sep = ";" if os.name == "nt" else ":"
    classpath = f"{lib_dir / '*'}{sep}{j3d_dir / '*'}"
    lib_paths = f"{j3d_dir}{sep}{yafaray_dir}" if yafaray_dir.is_dir() else str(j3d_dir)

    png_2d = "-"
    if args.render_png is not None:
        png_2d = str(
            sh3d_file.with_suffix(".sh3d_plan.png")
            if args.render_png == "AUTO"
            else Path(args.render_png).resolve()
        )

    png_3d_top = str(sh3d_file.with_suffix(".sh3d_3d_top.png")) if args.render_3d else "-"
    png_3d_int = str(sh3d_file.with_suffix(".sh3d_3d_interior.png")) if args.render_3d else "-"
    png_3d_gauben = str(sh3d_file.with_suffix(".sh3d_3d_gauben.png")) if args.render_3d else "-"
    png_3d_roof = str(sh3d_file.with_suffix(".sh3d_3d_roof.png")) if args.render_3d else "-"
    int_dir = "-"
    if args.render_interior_dir is not None:
        int_dir = str(
            (sh3d_file.parent / "renders_interior")
            if args.render_interior_dir == "AUTO"
            else Path(args.render_interior_dir).resolve()
        )

    # Build independent JVM job tuples: (png_2d, top, int_v, gauben, roof, int_dir, filter_str)
    jobs: list[tuple[str, str, str, str, str, str, str]] = []
    max_w = max(1, int(args.workers))

    if max_w > 1 and (args.render_3d or int_dir != "-"):
        if int_dir != "-":
            if args.interior_filter:
                tokens = [t.strip() for t in args.interior_filter.split(",") if t.strip()]
            else:
                tokens = list(ALL_INTERIOR_PREFIXES)
        else:
            tokens = []

        if tokens:
            # Merge overview 2D/3D targets directly into the worker shards so exactly <= max_w JVMs load .sh3d once
            # and finish together without straggler shards leaving CPU cores idle!
            rem_workers = max(1, min(max_w, len(tokens)))
            ov_slots: list[tuple[str, str, str, str, str]] = [("-", "-", "-", "-", "-") for _ in range(rem_workers)]
            if png_2d != "-" or args.render_3d:
                if args.render_3d and rem_workers >= 4:
                    ov_slots[0] = (png_2d, png_3d_top, "-", "-", "-")
                    ov_slots[1] = ("-", "-", png_3d_int, "-", "-")
                    ov_slots[2] = ("-", "-", "-", png_3d_gauben, "-")
                    ov_slots[3] = ("-", "-", "-", "-", png_3d_roof)
                elif args.render_3d and rem_workers >= 2:
                    ov_slots[0] = (png_2d, png_3d_top, png_3d_int, "-", "-")
                    ov_slots[1] = ("-", "-", "-", png_3d_gauben, png_3d_roof)
                else:
                    ov_slots[0] = (png_2d, png_3d_top, png_3d_int, png_3d_gauben, png_3d_roof)
            for wi in range(rem_workers):
                shard = tokens[wi::rem_workers]
                ov = ov_slots[wi]
                jobs.append((*ov, int_dir, ",".join(shard)))
        elif png_2d != "-" or args.render_3d:
            if args.render_3d and max_w >= 4:
                jobs.append((png_2d, png_3d_top, "-", "-", "-", "-", "-"))
                jobs.append(("-", "-", png_3d_int, "-", "-", "-", "-"))
                jobs.append(("-", "-", "-", png_3d_gauben, "-", "-", "-"))
                jobs.append(("-", "-", "-", "-", png_3d_roof, "-", "-"))
            elif args.render_3d and max_w >= 2:
                jobs.append((png_2d, png_3d_top, png_3d_int, "-", "-", "-", "-"))
                jobs.append(("-", "-", "-", png_3d_gauben, png_3d_roof, "-", "-"))
            else:
                jobs.append((png_2d, png_3d_top, png_3d_int, png_3d_gauben, png_3d_roof, "-", "-"))
    else:
        jobs.append((png_2d, png_3d_top, png_3d_int, png_3d_gauben, png_3d_roof, int_dir, args.interior_filter or "-"))

    total_cpus = os.cpu_count() or 16
    active_workers = min(max_w, len(jobs))
    # Keep >= 1.5x NORM_PRIORITY Sunflow bucket threads across all logical processors (P + E + LP-E cores) so 100%
    # of all 16 logical CPUs stay saturated even during scene transitions or when one worker finishes slightly earlier.
    threads_per_jvm = (total_cpus + 2) if active_workers == 1 else max(6, math.ceil((total_cpus * 1.5) / active_workers))

    def _boost_win32_process(proc: subprocess.Popen[bytes] | subprocess.Popen[str]) -> None:
        if os.name != "nt":
            return
        try:
            import ctypes

            k32 = ctypes.windll.kernel32
            buf = (ctypes.c_uint32 * 3)(1, 1, 0)  # ProcessPowerThrottling: EXECUTION_SPEED = OFF (High QoS, NORMAL_PRIORITY_CLASS)
            k32.SetProcessInformation.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_uint32]
            handle = int(proc._handle)  # type: ignore[attr-defined]
            k32.SetProcessInformation(handle, 4, ctypes.byref(buf), ctypes.sizeof(buf))
        except Exception:
            pass

    def _run_indexed_job(item: tuple[int, tuple[str, str, str, str, str, str, str]]) -> int:
        wi, job = item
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
            str(sh3d_file),
            *job,
        ]
        proc = subprocess.Popen(cmd)
        _boost_win32_process(proc)
        return proc.wait()

    if active_workers == 1:
        return _run_indexed_job((0, jobs[0]))

    print(
        f"[INFO] Running {len(jobs)} Sweet Home 3D render shards across {active_workers} parallel JVM workers "
        f"({threads_per_jvm} High-QoS NORM_PRIORITY Sunflow threads/JVM across all {total_cpus}/16 logical processors)..."
    )
    with concurrent.futures.ThreadPoolExecutor(max_workers=active_workers) as pool:
        codes = list(pool.map(_run_indexed_job, enumerate(jobs)))
    return next((c for c in codes if c != 0), 0)


if __name__ == "__main__":
    raise SystemExit(main())
