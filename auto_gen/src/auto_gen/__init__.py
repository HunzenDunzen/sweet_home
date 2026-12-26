"""auto_gen package for converting architectural PDF/YAML floor plans to Sweet Home 3D (.sh3d)."""

from .yaml_to_sh3d import cli_main, convert_yaml_to_sh3d, validate_home_xml

__all__ = ["cli_main", "convert_yaml_to_sh3d", "main", "validate_home_xml"]


def main() -> None:
    raise SystemExit(cli_main())
