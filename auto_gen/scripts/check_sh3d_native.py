#!/usr/bin/env python3
"""Control script: verify a .sh3d file using Sweet Home 3D's native Java engine and optionally render its 2D plan."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
from pathlib import Path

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
        description="Load a .sh3d file directly via Sweet Home 3D's Java library and optionally render its 2D plan."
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
        help="Render native Sweet Home 3D 2D PlanComponent to PNG (default path: <sh3d>.plan.png if flag given)",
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

    sep = ";" if os.name == "nt" else ":"
    classpath = f"{lib_dir / '*'}{sep}{j3d_dir / '*'}"

    cmd = [
        str(java_exe),
        "--enable-native-access=ALL-UNNAMED",
        f"-Djava.library.path={j3d_dir}",
        "-cp",
        classpath,
        str(java_src),
        str(sh3d_file),
    ]

    if args.render_png is not None:
        png_path = (
            sh3d_file.with_suffix(".sh3d_plan.png")
            if args.render_png == "AUTO"
            else Path(args.render_png).resolve()
        )
        cmd.append(str(png_path))

    proc = subprocess.run(cmd, check=False)
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
