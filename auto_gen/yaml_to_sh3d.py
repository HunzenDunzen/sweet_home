#!/usr/bin/env python3
"""Standalone CLI script to convert a floorplan YAML file into Sweet Home 3D (.sh3d) and validate Home.xml."""

from auto_gen.yaml_to_sh3d import cli_main

if __name__ == "__main__":
    raise SystemExit(cli_main())
