"""Convert a floorplan & roof-slope YAML file into a Sweet Home 3D (.sh3d) archive and validate Home.xml."""

from __future__ import annotations

import argparse
import base64
import hashlib
import math
import struct
import zipfile
import zlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml
from lxml import etree

from .models_3d import (
    adapt_slim_black_pendant_obj,
    build_atelier_window_obj,
    build_bad_neogres_wall_tiles_obj,
    build_bath_vorwand_120_obj,
    build_builtin_bookcase_obj,
    build_cosima_module_obj,
    build_dark_timber_post_obj,
    build_dff_reveal_led_obj,
    build_dining_chair_obj,
    build_door_thresholds_obj,
    build_dormer_exterior_obj,
    build_dormer_niche_fill_obj,
    build_double_bed_obj,
    build_exterior_main_roof_obj,
    build_flur_voute_brass_strip_obj,
    build_grohe_essence_4hole_bath_obj,
    build_gruenderzeit_wardrobe_obj,
    build_ikea_pax_kassette_obj,
    build_ikea_pax_wood_obj,
    build_kermi_x2_plan_radiator_obj,
    build_kitchen_unit_obj,
    build_leda_corna_ps_obj,
    build_loggia_holzbank_obj,
    build_loggia_pergola_obj,
    build_loggia_raised_floor_obj,
    build_loggia_roof_overhang_obj,
    build_loggia_wood_cladding_obj,
    build_luminaire_obj,
    build_midyou_barstool_obj,
    build_parquet_baseboards_berlin_obj,
    build_riffelglas_shower_obj,
    build_room_ceiling_obj,
    build_skogsta_table_obj,
    build_sloped_beam_bapi_obj,
    build_sloped_mirror_cabinet_obj,
    build_sloped_oak_vitrine_cabinet_obj,
    build_spotlight_shield_obj,
    build_steel_h_beam_lower_obj,
    build_stone_windowsill_obj,
    build_tv_65_inch_obj,
    build_tv_floor_stand_obj,
    build_tv_wall_shelf_obj,
    build_tv_wall_swivel_obj,
    build_wc_abkofferung_obj,
    build_wc_tile_splashback_obj,
    build_wooden_sideboard_obj,
    compute_dormer_roof_intersection_y,
    eval_ceiling_height_at,
)
from .textures import (
    generate_acacia_wood_png,
    generate_antique_chalk_paint_png,
    generate_brown_woven_fabric_png,
    generate_brushed_steel_png,
    generate_ceramic_tile_png,
    generate_chicco_greige_tile_png,
    generate_dark_aged_timber_png,
    generate_db703_micaceous_iron_png,
    generate_dekton_rem_png,
    generate_herringbone_oak_with_fries_png,
    generate_light_oak_wood_png,
    generate_loggia_wood_cladding_png,
    generate_neogres_60x60_tile_png,
    generate_oak_wood_png,
    generate_petrol_corduroy_png,
    generate_skygres_bianco_tile_png,
    generate_terrace_wood_deck_png,
    generate_vertical_staebchen_tile_png,
    generate_wicker_weave_png,
)

DEFAULT_WALL_HEIGHT_CM = 257.0
RAL_9016_HEX = "F1F0EA"
_HERRINGBONE_PNG_CACHE: dict[tuple[Any, ...], tuple[bytes, float, float]] = {}
DEFAULT_FURNITURE_JAR_PATHS = [
    Path(r"C:\tools\Sweet Home 3D\lib\Furniture.jar"),
    Path(r"C:\Program Files\Sweet Home 3D\lib\Furniture.jar"),
    Path(r"C:\Program Files (x86)\Sweet Home 3D\lib\Furniture.jar"),
]
DTD_PATH = Path(__file__).with_name("SweetHome3D.dtd")


@dataclass(frozen=True)
class SashSpec:
    x_axis: float
    y_axis: float
    width: float
    start_angle_deg: float
    end_angle_deg: float


@dataclass(frozen=True)
class CatalogTemplate:
    catalog_id: str
    name: str
    resource_stem: str
    default_height: float
    default_depth: float
    default_elevation: float = 0.0
    is_door_or_window: bool = False
    wall_thickness_ratio: float = 1.0
    wall_distance_ratio: float = 0.0
    cut_out_shape: str | None = None
    model_rotation: str | None = None
    sashes: tuple[SashSpec, ...] = ()
    paintable_materials: tuple[str, ...] = ()
    movable: bool = False


# Exact parameters derived from Sweet Home 3D DefaultFurnitureCatalog.properties
DOOR_WINDOW_TEMPLATES: dict[str, CatalogTemplate] = {
    "interior_door": CatalogTemplate(
        catalog_id="eTeks#door",
        name="Historische Gründerzeit-Kassettentür",
        resource_stem="door",
        default_height=215.5,
        default_depth=27.0,
        is_door_or_window=True,
        wall_thickness_ratio=15.0 / 27.0,
        wall_distance_ratio=6.0 / 27.0,
        cut_out_shape="M0.035,0 v1 h0.930 v-1 z",
        sashes=(SashSpec(9.0 / 94.0, 20.8 / 27.0, 76.0 / 94.0, 0.0, -90.0),),
        paintable_materials=("white",),
    ),
    "front_door": CatalogTemplate(
        catalog_id="eTeks#frontDoor",
        name="Historische Gründerzeit-Wohnungseingangstür",
        resource_stem="frontDoor",
        default_height=215.5,
        default_depth=42.0,
        is_door_or_window=True,
        wall_thickness_ratio=30.0 / 42.0,
        wall_distance_ratio=6.0 / 42.0,
        cut_out_shape="M0.032,0 v1 h0.936 v-1 z",
        sashes=(SashSpec(9.0 / 104.0, 35.8 / 42.0, 86.0 / 104.0, 0.0, -90.0),),
        paintable_materials=("white",),
    ),
    "terrace_double_door": CatalogTemplate(
        catalog_id="eTeks#doubleFrenchWindow126x200",
        name="Terrassentür",
        resource_stem="doubleFrenchWindow126x200",
        default_height=221.0,
        default_depth=34.0,
        default_elevation=12.0,
        is_door_or_window=True,
        wall_thickness_ratio=25.0 / 34.0,
        wall_distance_ratio=0.0,
        cut_out_shape="M0,0 v1 h1 v-1 z",
        sashes=(
            SashSpec(2.0 / 132.0, 25.0 / 34.0, 63.5 / 132.0, 0.0, -90.0),
            SashSpec(130.0 / 132.0, 25.0 / 34.0, 63.5 / 132.0, 180.0, 270.0),
        ),
        paintable_materials=("white",),
    ),
    "double_window": CatalogTemplate(
        catalog_id="eTeks#doubleWindow126x163",
        name="Doppelfenster",
        resource_stem="doubleWindow126x163",
        default_height=135.0,
        default_depth=34.0,
        default_elevation=98.0,
        is_door_or_window=True,
        wall_thickness_ratio=25.0 / 34.0,
        wall_distance_ratio=0.0,
        cut_out_shape="M0,0 v1 h1 v-1 z",
        sashes=(
            SashSpec(2.0 / 132.0, 25.0 / 34.0, 63.5 / 132.0, 0.0, -90.0),
            SashSpec(130.0 / 132.0, 25.0 / 34.0, 63.5 / 132.0, 180.0, 270.0),
        ),
        paintable_materials=("white",),
    ),
    "atelier_window": CatalogTemplate(
        catalog_id="eTeks#sliderWindow126x200",
        name="Atelierfenster",
        resource_stem="sliderWindow126x200",
        default_height=145.0,
        default_depth=31.5,
        default_elevation=83.0,
        is_door_or_window=True,
        wall_thickness_ratio=25.0 / 31.5,
        wall_distance_ratio=0.0,
        cut_out_shape="M0,0 v1 h1 v-1 z",
        paintable_materials=("white",),
    ),
}

FIXTURE_TEMPLATES: dict[str, CatalogTemplate] = {
    "bathtub": CatalogTemplate(
        catalog_id="eTeks#fittedBath",
        name="Badewanne",
        resource_stem="fittedBath",
        default_height=60.0,
        default_depth=70.0,
        model_rotation="0 0 -1 0 1 0 1 0 0",
    ),
    "shower": CatalogTemplate(
        catalog_id="eTeks#shower",
        name="Dusche",
        resource_stem="shower",
        default_height=210.0,
        default_depth=100.0,
    ),
    "toilet": CatalogTemplate(
        catalog_id="eTeks#toiletUnit",
        name="WC",
        resource_stem="toiletUnit",
        default_height=62.0,
        default_depth=56.0,
    ),
    "washbasin": CatalogTemplate(
        catalog_id="eTeks#washbasin",
        name="Waschtisch",
        resource_stem="washbasin",
        default_height=85.0,
        default_depth=48.0,
    ),
    "washer_dryer": CatalogTemplate(
        catalog_id="eTeks#clothesWasher",
        name="WM / WT",
        resource_stem="clothesWasher",
        default_height=85.0,
        default_depth=60.0,
    ),
    "radiator": CatalogTemplate(
        catalog_id="eTeks#hotWaterRadiator",
        name="Heizkörper",
        resource_stem="hotWaterRadiator",
        default_height=80.0,
        default_depth=10.0,
        default_elevation=10.0,
    ),
    "radiator_step": CatalogTemplate(
        catalog_id="eTeks#hotWaterRadiator",
        name="Heizkörper als Stufe",
        resource_stem="hotWaterRadiator",
        default_height=12.0,
        default_depth=22.0,
        default_elevation=0.0,
    ),
    "towel_radiator": CatalogTemplate(
        catalog_id="eTeks#electricRadiator",
        name="Handtuch-Heizkörper",
        resource_stem="electricRadiator",
        default_height=120.0,
        default_depth=8.0,
        default_elevation=80.0,
    ),
    "wood_stove": CatalogTemplate(
        catalog_id="eTeks#fireplace",
        name="Kaminofen",
        resource_stem="fireplace",
        default_height=115.0,
        default_depth=58.0,
    ),
    "wardrobe": CatalogTemplate(
        catalog_id="eTeks#slidingDoors",
        name="Schiebetürschrank",
        resource_stem="slidingDoors",
        default_height=240.0,
        default_depth=56.0,
        paintable_materials=("white",),
        movable=True,
    ),
    "bookcase": CatalogTemplate(
        catalog_id="eTeks#filledBookcase",
        name="Bücherregal",
        resource_stem="filledBookcase",
        default_height=220.0,
        default_depth=36.0,
        movable=True,
    ),
}


@dataclass
class AssetBundler:
    """Packs OBJ models, PNG icons, and generated floor textures into .sh3d."""

    furniture_jar: Path | None
    entries: dict[str, bytes] = field(default_factory=dict)
    _stem_cache: dict[str, tuple[str, str, int]] = field(default_factory=dict)
    _bytes_cache: dict[bytes, str] = field(default_factory=dict, repr=False)
    _jar_zip: zipfile.ZipFile | None = field(default=None, init=False, repr=False)

    def __post_init__(self) -> None:
        if self.furniture_jar and self.furniture_jar.is_file():
            try:
                self._jar_zip = zipfile.ZipFile(self.furniture_jar, "r")
            except (OSError, zipfile.BadZipFile):
                self._jar_zip = None

    def close(self) -> None:
        if self._jar_zip is not None:
            self._jar_zip.close()
            self._jar_zip = None

    def register_raw(self, raw_bytes: bytes) -> str:
        """Register arbitrary binary content (such as a PNG floor texture) and return its entry ID."""
        digest = hashlib.sha1(raw_bytes).digest()
        if digest in self._bytes_cache:
            return self._bytes_cache[digest]
        entry_name = str(len(self.entries) + 1)
        self.entries[entry_name] = raw_bytes
        self._bytes_cache[digest] = entry_name
        return entry_name

    def register_directory(self, files: dict[str, bytes], main_filename: str) -> tuple[str, int]:
        """Register a multi-file model directory (e.g. .obj + .mtl + .jpg) and return (main_entry_path, total_bytes)."""
        folder_id = str(len(self.entries) + 1)
        total_bytes = 0
        for fname, raw in files.items():
            self.entries[f"{folder_id}/{fname}"] = raw
            total_bytes += len(raw)
        return (f"{folder_id}/{main_filename}", total_bytes)

    def register(self, resource_stem: str) -> tuple[str, str, int]:
        """Return (icon_entry_name, model_entry_name, model_size_bytes)."""
        if resource_stem in self._stem_cache:
            return self._stem_cache[resource_stem]

        icon_bytes: bytes | None = None
        model_bytes: bytes | None = None
        if self._jar_zip is not None:
            icon_res = f"com/eteks/sweethome3d/io/resources/{resource_stem}.png"
            model_res = f"com/eteks/sweethome3d/io/resources/{resource_stem}.obj"
            jar_names = set(self._jar_zip.namelist())
            if icon_res in jar_names and model_res in jar_names:
                icon_bytes = self._jar_zip.read(icon_res)
                model_bytes = self._jar_zip.read(model_res)

        if icon_bytes is None or model_bytes is None:
            icon_bytes = _make_fallback_png()
            model_bytes = _make_fallback_box_obj()

        icon_name = self.register_raw(icon_bytes)
        model_name = self.register_raw(model_bytes)

        result = (icon_name, model_name, len(model_bytes))
        self._stem_cache[resource_stem] = result
        return result

    def build_content_digests(self) -> bytes:
        lines = ["ContentDigests-Version: 1.0", ""]
        for name, raw in self.entries.items():
            b64_sha1 = base64.b64encode(hashlib.sha1(raw).digest()).decode("ascii")
            lines.append(f"Name: {name}")
            lines.append(f"SHA-1-Digest: {b64_sha1}")
            lines.append("")
        return "\n".join(lines).encode("utf-8")


def _make_fallback_box_obj() -> bytes:
    obj = (
        "# Procedural unit box fallback\n"
        "v -0.5 -0.5 -0.5\nv 0.5 -0.5 -0.5\nv 0.5 0.5 -0.5\nv -0.5 0.5 -0.5\n"
        "v -0.5 -0.5 0.5\nv 0.5 -0.5 0.5\nv 0.5 0.5 0.5\nv -0.5 0.5 0.5\n"
        "usemtl white\n"
        "f 1 4 3 2\nf 5 6 7 8\nf 1 2 6 5\nf 2 3 7 6\nf 3 4 8 7\nf 4 1 5 8\n"
    )
    return obj.encode("ascii")


def _make_skylight_dff_obj(
    width_cm: float = 70.0,
    sloped_len_cm: float = 119.0,
    pitch_deg: float = 40.36,
) -> tuple[bytes, float, float, float, float, float]:
    """Create a pre-tilted 3D roof skylight OBJ (RAL 9016 frame + transparent glass pane).

    Baking the roof pitch directly into the OBJ mesh ensures:
      1. Exact 1:1 horizontal 2D plan footprint (~70 x 93.5 cm) matching the CAD DFF box.
      2. Unambiguous 3D slope orientation (at angle=0: North/-Z is ridge/high, South/+Z is eaves/low;
         at angle=pi: South/+Z is ridge/high, North/-Z is eaves/low).
      3. Built-in Sweet Home 3D `glasstransparent` material for clear skylight glass in 2D & 3D.

    Returns (obj_bytes, obj_width, obj_depth, obj_height, mid_y, mid_z).
    """
    theta = math.radians(pitch_deg)
    cos_t = math.cos(theta)
    sin_t = math.sin(theta)

    # Frame protrudes 4.0 cm below inner ceiling line (visible inside room) and 1.5 cm above
    n_in = -4.0
    n_out = 1.5
    rim = 5.5  # cm frame width

    hx_out = width_cm / 2.0
    hx_in = max(5.0, hx_out - rim)
    hs_out = sloped_len_cm / 2.0
    hs_in = max(5.0, hs_out - rim)

    def pt(x: float, s: float, n: float) -> tuple[float, float, float]:
        # s in [-hs..+hs] runs down-slope (+Z at angle=0); n is outward roof normal (+Y/+Z)
        y = -s * sin_t + n * cos_t
        z = s * cos_t + n * sin_t
        return (x, y, z)

    # 8 outer frame vertices (1..8) and 8 inner opening vertices (9..16)
    verts: list[tuple[float, float, float]] = [
        # Outer bottom (n_in): 1..4 (ridge-left, ridge-right, eaves-right, eaves-left)
        pt(-hx_out, -hs_out, n_in),
        pt(hx_out, -hs_out, n_in),
        pt(hx_out, hs_out, n_in),
        pt(-hx_out, hs_out, n_in),
        # Outer top (n_out): 5..8
        pt(-hx_out, -hs_out, n_out),
        pt(hx_out, -hs_out, n_out),
        pt(hx_out, hs_out, n_out),
        pt(-hx_out, hs_out, n_out),
        # Inner bottom (n_in): 9..12
        pt(-hx_in, -hs_in, n_in),
        pt(hx_in, -hs_in, n_in),
        pt(hx_in, hs_in, n_in),
        pt(-hx_in, hs_in, n_in),
        # Inner top (n_out): 13..16
        pt(-hx_in, -hs_in, n_out),
        pt(hx_in, -hs_in, n_out),
        pt(hx_in, hs_in, n_out),
        pt(-hx_in, hs_in, n_out),
    ]
    n_glass = 0.5 * (n_in + n_out)
    glass_verts = [
        pt(-hx_in, -hs_in, n_glass),
        pt(hx_in, -hs_in, n_glass),
        pt(hx_in, hs_in, n_glass),
        pt(-hx_in, hs_in, n_glass),
    ]
    all_verts = verts + glass_verts

    ys = [v[1] for v in all_verts]
    zs = [v[2] for v in all_verts]
    min_y, max_y = min(ys), max(ys)
    min_z, max_z = min(zs), max(zs)
    obj_width = width_cm
    obj_depth = max_z - min_z
    obj_height = max_y - min_y
    mid_y = 0.5 * (min_y + max_y)
    mid_z = 0.5 * (min_z + max_z)

    v_lines = "\n".join(f"v {vx:.4f} {vy:.4f} {vz:.4f}" for vx, vy, vz in verts)
    gv_lines = "\n".join(f"v {vx:.4f} {vy:.4f} {vz:.4f}" for vx, vy, vz in glass_verts)

    obj = (
        "# Sloped roof skylight (DFF) with RAL 9016 frame and transparent glass pane\n"
        "g frame\nusemtl white\n"
        f"{v_lines}\n"
        # Outer 4 perimeter faces
        "f 1 5 6 2\nf 2 6 7 3\nf 3 7 8 4\nf 4 8 5 1\n"
        # Inner 4 reveal faces
        "f 9 10 14 13\nf 10 11 15 14\nf 11 12 16 15\nf 12 9 13 16\n"
        # Outer roof-side rim (5..8 to 13..16)
        "f 5 13 14 6\nf 6 14 15 7\nf 7 15 16 8\nf 8 16 13 5\n"
        # Inner room-side rim (1..4 to 9..12)
        "f 1 2 10 9\nf 2 3 11 10\nf 3 4 12 11\nf 4 1 9 12\n"
        # Double-sided glass pane
        "g sweethome3d_window_pane\nusemtl glasstransparent\n"
        f"{gv_lines}\n"
        "f 17 18 19 20\nf 20 19 18 17\n"
    )
    return (obj.encode("ascii"), obj_width, obj_depth, obj_height, mid_y, mid_z)


def _make_fallback_png() -> bytes:
    width, height = 16, 16
    raw_rows = b"".join(b"\x00" + (b"\xf1\xf0\xea\xff" * width) for _ in range(height))

    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw_rows)) + chunk(b"IEND", b"")


def _fmt_float(val: float) -> str:
    s = f"{float(val):.6f}".rstrip("0")
    return s + "0" if s.endswith(".") else s


def _normalize_hex(hex_str: str | None, prefix: str = "FF", default_rgb: str = RAL_9016_HEX) -> str:
    if not hex_str:
        return prefix + default_rgb
    cleaned = hex_str.strip().lstrip("#").upper()
    if len(cleaned) == 6:
        return prefix + cleaned
    if len(cleaned) == 8:
        return prefix + cleaned[2:]
    return prefix + default_rgb


def find_furniture_jar(explicit_path: Path | None = None) -> Path | None:
    if explicit_path is not None:
        return explicit_path if explicit_path.is_file() else None
    for candidate in DEFAULT_FURNITURE_JAR_PATHS:
        if candidate.is_file():
            return candidate
    return None


def load_merged_plan(
    yaml_path: Path,
    extra_includes: list[Path] | None = None,
) -> dict[str, Any]:
    """Load a main floorplan YAML and recursively merge all modular YAML files from `includes:` and CLI `--include`."""
    yaml_path = Path(yaml_path).resolve()
    with yaml_path.open("r", encoding="utf-8") as f:
        plan: dict[str, Any] = yaml.safe_load(f) or {}

    list_keys = (
        "walls",
        "doors",
        "windows",
        "roof_windows",
        "dormers",
        "rooms",
        "fixtures",
        "furniture_groups",
        "lights",
        "lighting_groups",
    )
    visited: set[Path] = {yaml_path}

    def _merge_file(inc_file: Path) -> None:
        resolved = inc_file.resolve()
        if resolved in visited:
            return
        visited.add(resolved)
        with resolved.open("r", encoding="utf-8") as f:
            sub: dict[str, Any] = yaml.safe_load(f) or {}
        # Recursively resolve nested includes first (e.g. furniture_living_room.yaml -> couch_cosima.yaml)
        for nested in sub.get("includes", []) or []:
            np_path = Path(nested)
            if not np_path.is_absolute():
                np_path = resolved.parent / np_path
            _merge_file(np_path)
        for k in list_keys:
            if sub.get(k):
                plan.setdefault(k, []).extend(sub[k])
        excl_fx = set(sub.get("exclude_fixture_ids", []) or [])
        if excl_fx and plan.get("fixtures"):
            plan["fixtures"] = [f for f in plan["fixtures"] if str(f.get("id", "")) not in excl_fx]

    for inc in plan.get("includes", []) or []:
        inc_p = Path(inc)
        if not inc_p.is_absolute():
            inc_p = yaml_path.parent / inc_p
        _merge_file(inc_p)
    if extra_includes:
        for ep in extra_includes:
            _merge_file(Path(ep))

    return plan


def compute_wall_connections(walls: list[dict[str, Any]], tol: float = 0.25) -> dict[tuple[str, str], str]:
    """Compute symmetric 1-to-1 wallAtStart / wallAtEnd pairs at shared vertices."""
    eligible = [w for w in walls if w.get("kind") not in ("chimney", "shaft")]
    endpoints: list[tuple[str, str, float, float, float, float]] = []
    for w in eligible:
        wid = w["id"]
        x1, y1, x2, y2 = float(w["x_start"]), float(w["y_start"]), float(w["x_end"]), float(w["y_end"])
        th = float(w["thickness"])
        h_s = float(w.get("height", DEFAULT_WALL_HEIGHT_CM))
        h_e = float(w.get("height_at_end", h_s))
        endpoints.append((wid, "start", x1, y1, th, h_s))
        endpoints.append((wid, "end", x2, y2, th, h_e))

    candidate_pairs: list[tuple[float, int, int]] = []
    for i in range(len(endpoints)):
        w1, s1, x1, y1, th1, h1 = endpoints[i]
        for j in range(i + 1, len(endpoints)):
            w2, s2, x2, y2, th2, h2 = endpoints[j]
            if w1 == w2:
                continue
            dist = math.hypot(x2 - x1, y2 - y1)
            if dist <= tol:
                # Prefer matching wall height and thickness at shared corners/splits
                score = abs(h1 - h2) * 2.0 + abs(th1 - th2) * 5.0 + dist
                candidate_pairs.append((score, i, j))

    candidate_pairs.sort(key=lambda item: item[0])
    paired: dict[tuple[str, str], str] = {}
    used_endpoints: set[int] = set()
    for _, i, j in candidate_pairs:
        if i in used_endpoints or j in used_endpoints:
            continue
        w1, s1 = endpoints[i][0], endpoints[i][1]
        w2, s2 = endpoints[j][0], endpoints[j][1]
        paired[(w1, s1)] = w2
        paired[(w2, s2)] = w1
        used_endpoints.add(i)
        used_endpoints.add(j)

    return paired


def resolve_door_transform(door: dict[str, Any]) -> tuple[float, bool]:
    orient = door.get("wall_orientation", "horizontal").lower()
    swing = door.get("swing_towards", "south").lower()
    hinge = door.get("hinge", "west").lower()

    if orient == "horizontal":
        if swing == "south":
            return (0.0, hinge == "east")
        return (math.pi, hinge == "west")
    else:
        if swing == "west":
            return (math.pi / 2.0, hinge == "south")
        return (3.0 * math.pi / 2.0, hinge == "north")


def resolve_window_angle(win: dict[str, Any]) -> float:
    orient = win.get("wall_orientation", "horizontal").lower()
    facing = win.get("facing", "south").lower()
    if orient == "horizontal":
        return 0.0 if facing == "north" else math.pi
    return math.pi / 2.0 if facing == "east" else 3.0 * math.pi / 2.0


def build_home_xml(
    plan: dict[str, Any],
    bundler: AssetBundler,
    home_name: str = "Grundriss_DG.sh3d",
    wall_height: float | None = None,
) -> etree._Element:
    """Construct the Sweet Home 3D <home> XML tree strictly following SweetHome3D.dtd element ordering."""
    roof_cfg = plan.get("roof_geometry", {})
    surfaces = plan.get("surfaces", {})
    if wall_height is None:
        wall_height = float(roof_cfg.get("flur_suspended_ceiling_cm", DEFAULT_WALL_HEIGHT_CM))

    wall_surf = surfaces.get("walls", {})
    wall_color_00 = _normalize_hex(wall_surf.get("color_hex"), prefix="00", default_rgb=RAL_9016_HEX)
    wall_shininess = _fmt_float(float(wall_surf.get("shininess", 0.0)))

    ceil_surf = surfaces.get("ceilings", {})
    ceil_color_00 = _normalize_hex(ceil_surf.get("color_hex"), prefix="00", default_rgb=RAL_9016_HEX)
    ceil_shininess = _fmt_float(float(ceil_surf.get("shininess", 0.0)))

    door_surf = surfaces.get("doors_and_frames", {})
    door_default_hex = door_surf.get("color_hex", f"#{RAL_9016_HEX}")
    door_shininess = _fmt_float(float(door_surf.get("shininess", 0.18)))

    win_surf = surfaces.get("windows", {})
    win_shininess = _fmt_float(float(win_surf.get("shininess", 0.2)))

    floor_cfg = surfaces.get("floor_default", {})
    floor_shininess = _fmt_float(float(floor_cfg.get("shininess", 0.0)))
    wet_floor_cfg = surfaces.get("floor_wet_rooms", {})
    wet_tile_cm = float(wet_floor_cfg.get("tile_width_cm", 30.0))
    stave_w = float(floor_cfg.get("stave_width_cm", 10.0))
    stave_l = float(floor_cfg.get("stave_length_cm", 50.0))
    fries_w = float(floor_cfg.get("fries_width_cm", 14.0))
    inlay_w = float(floor_cfg.get("inlay_width_cm", 1.5))
    hb_rot_90 = int(floor_cfg.get("herringbone_rotation_deg", 90)) % 180 == 90

    walls = plan.get("walls", [])
    all_xs = [float(w["x_start"]) for w in walls] + [float(w["x_end"]) for w in walls] or [0.0, 1000.0]
    all_ys = [float(w["y_start"]) for w in walls] + [float(w["y_end"]) for w in walls] or [0.0, 1000.0]
    cx = (min(all_xs) + max(all_xs)) / 2.0
    cy = (min(all_ys) + max(all_ys)) / 2.0

    home = etree.Element(
        "home",
        version="7400",
        name=home_name,
        camera="topCamera",
        selectedLevel="level_dg",
        wallHeight=_fmt_float(wall_height),
    )

    # 1. furnitureVisibleProperty*
    for prop_name in ("NAME", "WIDTH", "DEPTH", "HEIGHT", "VISIBLE"):
        etree.SubElement(home, "furnitureVisibleProperty", name=prop_name)

    # 2. environment?
    etree.SubElement(
        home,
        "environment",
        groundColor="00B8B8B4",
        skyColor="00D4E8FA",
        lightColor="00DCDCDC",
        ceillingLightColor="00DCDCDC",
        wallsAlpha="0.0",
        subpartSizeUnderLight="0.0",
        photoWidth="1024",
        photoHeight="768",
        photoAspectRatio="VIEW_3D_RATIO",
        photoQuality="0",
        videoWidth="640",
        videoAspectRatio="RATIO_4_3",
        videoQuality="0",
        videoFrameRate="25",
    )

    # 3. compass?
    etree.SubElement(
        home,
        "compass",
        x="-100.0",
        y="50.0",
        diameter="100.0",
        northDirection="0.0",
        timeZone="Europe/Berlin",
        visible="true",
    )

    # 4. (camera | observerCamera)*
    # Wide-angle observerCamera in wide Gaube looking diagonally across the open living/dining/kitchen space:
    is_north_qg = str(roof_cfg.get("quergiebel_side", "south")).lower() == "north"
    etree.SubElement(
        home,
        "observerCamera",
        attribute="observerCamera",
        lens="PINHOLE",
        x="141.0" if is_north_qg else "1645.0",
        y="60.0" if is_north_qg else "1238.0",
        z="148.0",
        yaw=_fmt_float(math.radians(316.0 if is_north_qg else 136.0)),
        pitch=_fmt_float(math.radians(1.5)),
        fieldOfView=_fmt_float(math.radians(92.0)),
    )
    etree.SubElement(
        home,
        "camera",
        attribute="topCamera",
        lens="PINHOLE",
        x=_fmt_float(cx),
        y=_fmt_float(max(all_ys) + 750.0),
        z="1550.0",
        yaw=_fmt_float(math.pi),
        pitch=_fmt_float(math.radians(52.0)),
        fieldOfView=_fmt_float(math.radians(63.0)),
    )

    # 4b. level* (Dachgeschoss 2D/3D base + 3D Dachschrägen & Gauben + toggleable exterior Ziegeldach)
    roof_lvl_elev = 98.0
    etree.SubElement(
        home,
        "level",
        id="level_dg",
        name="Dachgeschoss",
        elevation="0.0",
        floorThickness="24.0",
        height="466.0",
        elevationIndex="0",
        visible="true",
        viewable="true",
    )
    etree.SubElement(
        home,
        "level",
        id="level_ceilings",
        name="Dachschrägen & Gauben (3D)",
        elevation=_fmt_float(roof_lvl_elev),
        floorThickness="1.0",
        height="395.0",
        elevationIndex="1",
        visible="true",
        viewable="true",
    )
    etree.SubElement(
        home,
        "level",
        id="level_outer_roof",
        name="Ziegeldach Außenhaut (einblendbar)",
        elevation=_fmt_float(roof_lvl_elev),
        floorThickness="1.0",
        height="435.0",
        elevationIndex="2",
        visible="true",
        viewable="false",
    )

    # 5. (pieceOfFurniture | doorOrWindow)* -- MUST precede wall* per SweetHome3D.dtd!
    gz_door_dir = Path(__file__).resolve().parent / "assets" / "models"
    gz_door_cache: dict[str, tuple[str, str, int]] = {}
    for door in plan.get("doors", []):
        d_kind = str(door.get("kind", "interior_door"))
        tpl = DOOR_WINDOW_TEMPLATES.get(d_kind, DOOR_WINDOW_TEMPLATES["interior_door"])
        is_gruenderzeit = d_kind in ("interior_door", "front_door")
        if is_gruenderzeit:
            gz_fname = (
                "gruenderzeit_front_door_ccby.obj"
                if d_kind == "front_door"
                else "gruenderzeit_interior_door_ccby.obj"
            )
            if gz_fname not in gz_door_cache:
                raw_gz = (gz_door_dir / gz_fname).read_bytes()
                gz_door_cache[gz_fname] = (
                    bundler.register_raw(_make_fallback_png()),
                    bundler.register_raw(raw_gz),
                    len(raw_gz),
                )
            icon_id, model_id, model_size = gz_door_cache[gz_fname]
        else:
            icon_id, model_id, model_size = bundler.register(tpl.resource_stem)
        angle, mirrored = resolve_door_transform(door)

        wall_th = float(door.get("wall_thickness", 15.0))
        depth = wall_th / tpl.wall_thickness_ratio
        local_y_offset = (0.5 - (tpl.wall_distance_ratio + tpl.wall_thickness_ratio / 2.0)) * depth
        dx = -math.sin(angle) * local_y_offset
        dy = math.cos(angle) * local_y_offset

        width_door = float(door["width"]) + (4.0 if is_gruenderzeit else 0.0)
        height = float(door.get("height", tpl.default_height))
        if is_gruenderzeit and abs(height - 208.5) < 0.2:
            height = tpl.default_height
        elevation = float(door.get("elevation", tpl.default_elevation))
        door_color_ff = _normalize_hex(door.get("color_hex", door_default_hex), prefix="FF")

        attrs: dict[str, str] = {
            "id": str(door["id"]),
            "level": "level_dg",
            "catalogId": tpl.catalog_id,
            "name": str(door.get("label", tpl.name)),
            "creator": "Kator Legaz & Scopia (Gründerzeit-Kassettentür adaptiert, CC-BY 3.0)" if is_gruenderzeit else "eTeks",
            "license": "CC-BY 3.0 / GNU GPL",
            "model": model_id,
            "icon": icon_id,
            "modelSize": str(model_size),
            "x": _fmt_float(float(door["x"]) + dx),
            "y": _fmt_float(float(door["y"]) + dy),
            "elevation": _fmt_float(elevation),
            "angle": _fmt_float(angle),
            "width": _fmt_float(width_door),
            "depth": _fmt_float(depth),
            "height": _fmt_float(height),
            "movable": "false",
            "dropOnTopElevation": _fmt_float(-1.0 / height),
            "wallThickness": _fmt_float(tpl.wall_thickness_ratio),
            "wallDistance": _fmt_float(tpl.wall_distance_ratio),
            "cutOutShape": tpl.cut_out_shape or "M0,0 v1 h1 v-1 z",
            "wallCutOutOnBothSides": "true",
            "boundToWall": "true",
        }
        if mirrored:
            attrs["modelMirrored"] = "true"
        # Note: SweetHome3D.dtd child order for doorOrWindow is (sash*, property*, textStyle?, texture?, material*, transformation*)
        el = etree.SubElement(home, "doorOrWindow", **attrs)
        for sash in tpl.sashes:
            etree.SubElement(
                el,
                "sash",
                xAxis=_fmt_float(sash.x_axis),
                yAxis=_fmt_float(sash.y_axis),
                width=_fmt_float(sash.width),
                startAngle=_fmt_float(math.radians(sash.start_angle_deg)),
                endAngle=_fmt_float(math.radians(sash.end_angle_deg)),
            )
        if is_gruenderzeit:
            etree.SubElement(el, "material", name="white", color=door_color_ff, shininess="0.06")
            etree.SubElement(el, "material", name="bone", color="FFDFDCD3", shininess="0.0")
            etree.SubElement(el, "material", name="bronze", color="FFD2A648", shininess="0.68")
            etree.SubElement(el, "material", name="charcoal", color="FF1E2023", shininess="0.1")
        else:
            for mat_name in tpl.paintable_materials:
                etree.SubElement(el, "material", name=mat_name, color=door_color_ff, shininess=door_shininess)

    for win in plan.get("windows", []):
        w_kind = str(win.get("kind", "double_window"))
        angle = resolve_window_angle(win)
        wall_th = float(win.get("wall_thickness", 25.0))
        width_w = float(win["width"])
        default_win_hex = (
            win_surf.get("atelier_steel_color_hex", "#383E42")
            if w_kind == "atelier_window"
            else win_surf.get("gauben_color_hex", f"#{RAL_9016_HEX}")
        )
        win_color_ff = _normalize_hex(win.get("color_hex", default_win_hex), prefix="FF")

        if w_kind == "atelier_window":
            height = float(win.get("height", 200.0))
            elevation = float(win.get("elevation", 83.0))
            g_cols = int(win.get("grid_cols", 6))
            g_rows = int(win.get("grid_rows", 4))
            raw_aw = build_atelier_window_obj(width=width_w, depth=wall_th, height=height, cols=g_cols, rows=g_rows)
            model_id = bundler.register_raw(raw_aw)
            model_size = len(raw_aw)
            icon_id = bundler.register_raw(_make_fallback_png())
            el = etree.SubElement(
                home,
                "doorOrWindow",
                id=str(win["id"]),
                level="level_dg",
                name=str(win.get("label", f"Atelierfenster ({g_cols}×{g_rows})")),
                creator="Fa. Jansen Stahlkonstruktion (procedural)",
                model=model_id,
                icon=icon_id,
                modelSize=str(model_size),
                x=_fmt_float(float(win["x"])),
                y=_fmt_float(float(win["y"])),
                elevation=_fmt_float(elevation),
                angle=_fmt_float(angle),
                width=_fmt_float(width_w),
                depth=_fmt_float(wall_th),
                height=_fmt_float(height),
                movable="false",
                dropOnTopElevation=_fmt_float(-1.0 / height),
                wallThickness="1.0",
                wallDistance="0.0",
                cutOutShape="M0,0 v1 h1 v-1 z",
                wallCutOutOnBothSides="true",
                boundToWall="true",
            )
            etree.SubElement(el, "material", name="charcoal", color=win_color_ff, shininess="0.28")
            continue

        if w_kind == "wc_square_white_window":
            height = float(win.get("height", 50.4))
            elevation = float(win.get("elevation", 135.5))
            white_win_path = Path(__file__).resolve().parent / "assets" / "models" / "wc_square_white_window_no_cross.obj"
            raw_ww = white_win_path.read_bytes()
            model_id = bundler.register_raw(raw_ww)
            model_size = len(raw_ww)
            icon_id = bundler.register_raw(_make_fallback_png())
            wc_win_ff = _normalize_hex(win.get("color_hex", f"#{RAL_9016_HEX}"), prefix="FF")
            el = etree.SubElement(
                home,
                "doorOrWindow",
                id=str(win["id"]),
                level="level_dg",
                name=str(win.get("label", "Quadratisches Fenster WC weiß matt lackiert (ohne Kreuz)")),
                creator="Architektur 3D (RAL 9016 weiß matt, ohne Sprossenkreuz)",
                model=model_id,
                icon=icon_id,
                modelSize=str(model_size),
                x=_fmt_float(float(win["x"])),
                y=_fmt_float(float(win["y"])),
                elevation=_fmt_float(elevation),
                angle=_fmt_float(angle),
                width=_fmt_float(width_w),
                depth=_fmt_float(wall_th),
                height=_fmt_float(height),
                movable="false",
                dropOnTopElevation=_fmt_float(-1.0 / height),
                wallThickness="1.0",
                wallDistance="0.0",
                cutOutShape="M0,0 v1 h1 v-1 z",
                wallCutOutOnBothSides="true",
                boundToWall="true",
            )
            etree.SubElement(el, "material", name="white", color=wc_win_ff, shininess="0.0")
            etree.SubElement(el, "material", name="bone", color="FFE8E6DF", shininess="0.0")
            continue

        if w_kind == "wc_square_wood_window":
            height = float(win.get("height", 51.4))
            elevation = float(win.get("elevation", 123.0))
            wood_win_path = Path(__file__).resolve().parent / "assets" / "models" / "wc_square_wood_window_ccby.obj"
            raw_ww = wood_win_path.read_bytes()
            model_id = bundler.register_raw(raw_ww)
            model_size = len(raw_ww)
            icon_id = bundler.register_raw(_make_fallback_png())
            t_wood_png, tw_w, th_w = generate_oak_wood_png()
            t_wood_id = bundler.register_raw(t_wood_png)
            el = etree.SubElement(
                home,
                "doorOrWindow",
                id=str(win["id"]),
                level="level_dg",
                name=str(win.get("label", "Quadratisches Holzfenster WC")),
                creator="Sweet Home 3D Contributors (CC-BY / Free Art License)",
                license="CC-BY 3.0 / Free Art License",
                model=model_id,
                icon=icon_id,
                modelSize=str(model_size),
                x=_fmt_float(float(win["x"])),
                y=_fmt_float(float(win["y"])),
                elevation=_fmt_float(elevation),
                angle=_fmt_float(angle),
                width=_fmt_float(width_w),
                depth=_fmt_float(wall_th),
                height=_fmt_float(height),
                movable="false",
                dropOnTopElevation=_fmt_float(-1.0 / height),
                wallThickness="1.0",
                wallDistance="0.0",
                cutOutShape="M0,0 v1 h1 v-1 z",
                wallCutOutOnBothSides="true",
                boundToWall="true",
            )
            mat_wf = etree.SubElement(el, "material", name="tan", shininess="0.06")
            etree.SubElement(
                mat_wf,
                "texture",
                name="Holzfenster Eiche massiv matt",
                width=_fmt_float(tw_w),
                height=_fmt_float(th_w),
                image=t_wood_id,
            )
            continue

        tpl = DOOR_WINDOW_TEMPLATES.get(w_kind, DOOR_WINDOW_TEMPLATES["double_window"])
        if bool(win.get("flush_exterior", False)):
            sill_rec = float(win.get("sill_recess_cm", 0.0))
            gw_fname = (
                "gaube_double_window_flush_ext_sill3.obj"
                if sill_rec > 0.5
                else "gaube_double_window_flush_ext.obj"
            )
            gw_path = Path(__file__).resolve().parent / "assets" / "models" / gw_fname
            raw_gw = gw_path.read_bytes()
            model_id = bundler.register_raw(raw_gw)
            model_size = len(raw_gw)
            icon_id = bundler.register_raw(_make_fallback_png())
            height = float(win.get("height", tpl.default_height)) + sill_rec
            elevation = float(win.get("elevation", tpl.default_elevation)) - sill_rec
            wall_white_win_ff = _normalize_hex(wall_surf.get("color_hex", f"#{RAL_9016_HEX}"), prefix="FF")
            el = etree.SubElement(
                home,
                "doorOrWindow",
                id=str(win["id"]),
                level="level_dg",
                catalogId=tpl.catalog_id,
                name=str(win.get("label", tpl.name)),
                creator="eTeks (außenbündig adaptiert)",
                license="GNU GPL / CC-BY",
                model=model_id,
                icon=icon_id,
                modelSize=str(model_size),
                x=_fmt_float(float(win["x"])),
                y=_fmt_float(float(win["y"])),
                elevation=_fmt_float(elevation),
                angle=_fmt_float(angle),
                width=_fmt_float(width_w),
                depth=_fmt_float(wall_th),
                height=_fmt_float(height),
                movable="false",
                dropOnTopElevation=_fmt_float(-1.0 / height),
                wallThickness="1.0",
                wallDistance="0.0",
                cutOutShape="M0,0 v1 h1 v-1 z",
                wallCutOutOnBothSides="true",
                boundToWall="true",
            )
            for sash in tpl.sashes:
                etree.SubElement(
                    el,
                    "sash",
                    xAxis=_fmt_float(sash.x_axis),
                    yAxis="0.22",
                    width=_fmt_float(sash.width),
                    startAngle=_fmt_float(math.radians(sash.start_angle_deg)),
                    endAngle=_fmt_float(math.radians(sash.end_angle_deg)),
                )
            etree.SubElement(el, "material", name="white", color=win_color_ff, shininess=win_shininess)
            etree.SubElement(el, "material", name="silver", color=wall_white_win_ff, shininess=wall_shininess)
            continue

        icon_id, model_id, model_size = bundler.register(tpl.resource_stem)

        depth = wall_th / tpl.wall_thickness_ratio
        local_y_offset = (0.5 - (tpl.wall_distance_ratio + tpl.wall_thickness_ratio / 2.0)) * depth
        dx = -math.sin(angle) * local_y_offset
        dy = math.cos(angle) * local_y_offset

        height = float(win.get("height", tpl.default_height))
        elevation = float(win.get("elevation", tpl.default_elevation))

        attrs = {
            "id": str(win["id"]),
            "level": "level_dg",
            "catalogId": tpl.catalog_id,
            "name": str(win.get("label", tpl.name)),
            "creator": "eTeks",
            "license": "GNU GPL / CC-BY",
            "model": model_id,
            "icon": icon_id,
            "modelSize": str(model_size),
            "x": _fmt_float(float(win["x"]) + dx),
            "y": _fmt_float(float(win["y"]) + dy),
            "elevation": _fmt_float(elevation),
            "angle": _fmt_float(angle),
            "width": _fmt_float(float(win["width"])),
            "depth": _fmt_float(depth),
            "height": _fmt_float(height),
            "movable": "false",
            "dropOnTopElevation": _fmt_float(-1.0 / height),
            "wallThickness": _fmt_float(tpl.wall_thickness_ratio),
            "wallDistance": _fmt_float(tpl.wall_distance_ratio),
            "cutOutShape": tpl.cut_out_shape or "M0,0 v1 h1 v-1 z",
            "wallCutOutOnBothSides": "true",
            "boundToWall": "true",
        }
        el = etree.SubElement(home, "doorOrWindow", **attrs)
        for sash in tpl.sashes:
            etree.SubElement(
                el,
                "sash",
                xAxis=_fmt_float(sash.x_axis),
                yAxis=_fmt_float(sash.y_axis),
                width=_fmt_float(sash.width),
                startAngle=_fmt_float(math.radians(sash.start_angle_deg)),
                endAngle=_fmt_float(math.radians(sash.end_angle_deg)),
            )
        for mat_name in tpl.paintable_materials:
            etree.SubElement(el, "material", name=mat_name, color=win_color_ff, shininess=win_shininess)

    # Sloped 3D roof windows (DFF 69 x 119 cm) when center_elevation & pitch_deg are provided
    dff_items = [rw for rw in plan.get("roof_windows", []) if "center_elevation" in rw]
    if dff_items:
        dff_icon_id = bundler.register_raw(_make_fallback_png())
        ral9016_ff = _normalize_hex(door_default_hex, prefix="FF")
        dff_mesh_cache: dict[tuple[float, float, float], tuple[str, int, float, float, float, float, float]] = {}
        for rw in dff_items:
            rw_w = float(rw["width"])
            sloped_len = float(rw.get("sloped_length", 119.0))
            pitch_deg = float(rw.get("pitch_deg", 40.36))
            mesh_key = (round(rw_w, 2), round(sloped_len, 2), round(pitch_deg, 2))
            if mesh_key not in dff_mesh_cache:
                obj_bytes, ow, od, oh, mid_y, mid_z = _make_skylight_dff_obj(rw_w, sloped_len, pitch_deg)
                mid_id = bundler.register_raw(obj_bytes)
                dff_mesh_cache[mesh_key] = (mid_id, len(obj_bytes), ow, od, oh, mid_y, mid_z)
            dff_model_id, dff_model_size, ow, od, oh, mid_y, mid_z = dff_mesh_cache[mesh_key]

            side = str(rw.get("slope_side", "south")).lower()
            # South slope tilts down toward +Y (angle=0); North slope tilts down toward -Y (angle=pi)
            rw_angle = 0.0 if side == "south" else math.pi
            y_pos = float(rw["y"]) + (mid_z if side == "south" else -mid_z)
            elev_bottom = max(0.0, float(rw["center_elevation"]) + mid_y - oh / 2.0)
            dff_el = etree.SubElement(
                home,
                "pieceOfFurniture",
                id=f"skylight_{rw['id']}",
                level="level_ceilings",
                name=f"{rw.get('label', 'DFF')} ({rw.get('room', '')})".strip(),
                model=dff_model_id,
                icon=dff_icon_id,
                modelSize=str(dff_model_size),
                x=_fmt_float(float(rw["x"])),
                y=_fmt_float(y_pos),
                elevation=_fmt_float(elev_bottom - roof_lvl_elev),
                angle=_fmt_float(rw_angle),
                width=_fmt_float(ow),
                depth=_fmt_float(od),
                height=_fmt_float(oh),
                movable="false",
            )
            etree.SubElement(dff_el, "material", name="white", color=ral9016_ff, shininess=door_shininess)

    # 3D Schleppgauben (copper-clad 10° dormer roofs + fascia + triangular exterior cheeks)
    dormer_list = plan.get("dormers", [])
    arch_icon_id = bundler.register_raw(_make_fallback_png())
    cu_color_ff = _normalize_hex(roof_cfg.get("dormer_copper_color_hex", "#6B584C"), prefix="FF")
    ceil_white_ff = _normalize_hex(ceil_surf.get("color_hex", f"#{RAL_9016_HEX}"), prefix="FF")
    wall_white_ff = _normalize_hex(wall_surf.get("color_hex", f"#{RAL_9016_HEX}"), prefix="FF")
    tile_color_ff = _normalize_hex(roof_cfg.get("roof_tile_color_hex", "#8E4A3B"), prefix="FF")

    for d in dormer_list:
        if bool(d.get("no_radiator_niche", False)):
            niche_z_top = float(d.get("niche_fill_height_cm", 95.0))
            n_mesh = build_dormer_niche_fill_obj(d, z_top=niche_z_top)
            if n_mesh is not None:
                n_raw, ncx, ncy, n_min_z, nw, nd, nh = n_mesh
                n_mid = bundler.register_raw(n_raw)
                n_el = etree.SubElement(
                    home,
                    "pieceOfFurniture",
                    id=f"gaube_niche_fill_{d['id']}",
                    level="level_dg",
                    name=f"Durchgehende Kniestockwand unter Gaube ({d.get('room', d['id'])}, RAL 9016 matt)",
                    creator="Trockenbau Kniestock 3D",
                    model=n_mid,
                    icon=arch_icon_id,
                    modelSize=str(len(n_raw)),
                    x=_fmt_float(ncx),
                    y=_fmt_float(ncy),
                    elevation=_fmt_float(n_min_z),
                    angle="0.0",
                    width=_fmt_float(nw),
                    depth=_fmt_float(nd),
                    height=_fmt_float(nh),
                    movable="false",
                )
                etree.SubElement(n_el, "material", name="white", color=wall_white_ff, shininess=wall_shininess)

        d_mesh = build_dormer_exterior_obj(d, roof_cfg)
        if d_mesh is None:
            continue
        raw_obj, dcx, dcy, d_min_z, dw, dd, dh = d_mesh
        d_mid = bundler.register_raw(raw_obj)
        d_el = etree.SubElement(
            home,
            "pieceOfFurniture",
            id=f"gaube_ext_{d['id']}",
            level="level_ceilings",
            name=f"Schleppgaube CU ({d.get('room', d['id'])})",
            creator="Architektur 3D-Gaube",
            model=d_mid,
            icon=arch_icon_id,
            modelSize=str(len(raw_obj)),
            x=_fmt_float(dcx),
            y=_fmt_float(dcy),
            elevation=_fmt_float(d_min_z - roof_lvl_elev),
            angle="0.0",
            width=_fmt_float(dw),
            depth=_fmt_float(dd),
            height=_fmt_float(dh),
            movable="false",
        )
        etree.SubElement(d_el, "material", name="bronze", color=cu_color_ff, shininess="0.32")

    # 3D Raised Loggia Wooden Decking Floor (+10.0 cm higher than apartment floor)
    loggia_floor_mesh = build_loggia_raised_floor_obj(plan)
    if loggia_floor_mesh is not None:
        raw_lf, lfx, lfy, lf_min_z, lfw, lfd, lfh = loggia_floor_mesh
        lf_mid = bundler.register_raw(raw_lf)
        lf_png, lf_tw, lf_th = generate_terrace_wood_deck_png()
        lf_tex_id = bundler.register_raw(lf_png)
        lf_el = etree.SubElement(
            home,
            "pieceOfFurniture",
            id="arch_loggia_boden_10cm",
            level="level_ceilings",
            name="Loggia Holzrost-Boden (+10 cm höher, Lärche waagrecht)",
            creator="Architektur 3D-Terrassenboden (+10 cm)",
            model=lf_mid,
            icon=arch_icon_id,
            modelSize=str(len(raw_lf)),
            x=_fmt_float(lfx),
            y=_fmt_float(lfy),
            elevation=_fmt_float(lf_min_z - roof_lvl_elev),
            angle="0.0",
            width=_fmt_float(lfw),
            depth=_fmt_float(lfd),
            height=_fmt_float(lfh),
            movable="false",
        )
        mat_lf = etree.SubElement(lf_el, "material", name="tan", shininess="0.04")
        etree.SubElement(
            mat_lf,
            "texture",
            name="Holzrost Dachterrasse (+10 cm)",
            width=_fmt_float(lf_tw),
            height=_fmt_float(lf_th),
            image=lf_tex_id,
        )
        etree.SubElement(lf_el, "material", name="charcoal", color="FF2B2622", shininess="0.0")

    # 3D Loggia Wood Cladding ('Terrassenwände mit Holzverkleidung') on all interior walls of Terrasse
    loggia_clad_mesh = build_loggia_wood_cladding_obj(plan)
    if loggia_clad_mesh is not None:
        raw_lc, lcx, lcy, l_min_z, lw_w, lw_d, lw_h = loggia_clad_mesh
        lc_mid = bundler.register_raw(raw_lc)
        lc_png, lc_tw, lc_th = generate_loggia_wood_cladding_png()
        lc_tex_id = bundler.register_raw(lc_png)
        lc_el = etree.SubElement(
            home,
            "pieceOfFurniture",
            id="arch_loggia_holzverkleidung",
            level="level_ceilings",
            name="Loggia Holzverkleidung waagrecht (Terrassenwände & Brüstung Lärche)",
            creator="Architektur 3D-Holzfassade Loggia",
            model=lc_mid,
            icon=arch_icon_id,
            modelSize=str(len(raw_lc)),
            x=_fmt_float(lcx),
            y=_fmt_float(lcy),
            elevation=_fmt_float(l_min_z - roof_lvl_elev),
            angle="0.0",
            width=_fmt_float(lw_w),
            depth=_fmt_float(lw_d),
            height=_fmt_float(lw_h),
            movable="false",
        )
        mat_lc = etree.SubElement(lc_el, "material", name="tan", shininess="0.04")
        etree.SubElement(
            mat_lc,
            "texture",
            name="Holzverkleidung Loggia Lärche waagrecht",
            width=_fmt_float(lc_tw),
            height=_fmt_float(lc_th),
            image=lc_tex_id,
        )

    # 3D Sloped Loggia Roof Overhang ('Dachüberstand Loggia West', x = 30 .. 104 cm over recessed wooden bench)
    loggia_overhang_mesh = build_loggia_roof_overhang_obj(plan)
    if loggia_overhang_mesh is not None:
        raw_lo, lox, loy, lo_min_z, low_w, low_d, low_h = loggia_overhang_mesh
        lo_mid = bundler.register_raw(raw_lo)
        lo_png, lo_tw, lo_th = generate_loggia_wood_cladding_png()
        lo_tex_id = bundler.register_raw(lo_png)
        lo_el = etree.SubElement(
            home,
            "pieceOfFurniture",
            id="arch_loggia_dachueberstand",
            level="level_ceilings",
            name="Loggia Dachüberstand über Holzbank (Lärche-Untersicht & Kupfer-Ortgang)",
            creator="Architektur 3D-Dachüberstand Loggia",
            model=lo_mid,
            icon=arch_icon_id,
            modelSize=str(len(raw_lo)),
            x=_fmt_float(lox),
            y=_fmt_float(loy),
            elevation=_fmt_float(lo_min_z - roof_lvl_elev),
            angle="0.0",
            width=_fmt_float(low_w),
            depth=_fmt_float(low_d),
            height=_fmt_float(low_h),
            movable="false",
        )
        mat_lo = etree.SubElement(lo_el, "material", name="tan", shininess="0.04")
        etree.SubElement(
            mat_lo,
            "texture",
            name="Holz-Dachuntersicht Loggia Lärche waagrecht",
            width=_fmt_float(lo_tw),
            height=_fmt_float(lo_th),
            image=lo_tex_id,
        )
        etree.SubElement(lo_el, "material", name="bronze", color=cu_color_ff, shininess="0.32")
        etree.SubElement(lo_el, "material", name="redbrick", color=tile_color_ff, shininess="0.12")

    # 3D Matte DB 703 Steel Pergola, U-shaped 40 mm Guardrail ('Absturzsicherung'), 20 cm Steel Cables & Schlingpflanze
    loggia_pergola_mesh = build_loggia_pergola_obj(plan)
    if loggia_pergola_mesh is not None:
        raw_lp, lpx, lpy, lp_min_z, lpw, lpd, lph = loggia_pergola_mesh
        lp_mid = bundler.register_raw(raw_lp)
        lp_el = etree.SubElement(
            home,
            "pieceOfFurniture",
            id="arch_loggia_pergola_db703",
            level="level_ceilings",
            name="Loggia Pergola & U-Absturzsicherung (40×40 mm Stahl DB 703 matt, 20 cm Stahlseile & Schlingpflanze)",
            creator="Architektur 3D-Metallbau DB 703 & Begrünung",
            model=lp_mid,
            icon=arch_icon_id,
            modelSize=str(len(raw_lp)),
            x=_fmt_float(lpx),
            y=_fmt_float(lpy),
            elevation=_fmt_float(lp_min_z - roof_lvl_elev),
            angle="0.0",
            width=_fmt_float(lpw),
            depth=_fmt_float(lpd),
            height=_fmt_float(lph),
            movable="false",
        )
        etree.SubElement(lp_el, "material", name="charcoal", color="FF484B4E", shininess="0.08")
        etree.SubElement(lp_el, "material", name="silver", color="FFC4C9CE", shininess="0.52")
        etree.SubElement(lp_el, "material", name="tan", color="FF5E4833", shininess="0.04")
        etree.SubElement(lp_el, "material", name="dkblue", color="FF325C2A", shininess="0.10")
        etree.SubElement(lp_el, "material", name="navy_blue", color="FF528239", shininess="0.12")
        etree.SubElement(lp_el, "material", name="bone", color="FFF8F5EA", shininess="0.08")

    # 3D 8 cm White 'Modell Berlin' (Berliner Profil) Skirting Boards / Baseboards around all Parquet Rooms
    berlin_bb_mesh = build_parquet_baseboards_berlin_obj(plan, height_cm=8.0, depth_cm=1.8)
    if berlin_bb_mesh is not None:
        raw_bb, bbcx, bbcy, bb_min_z, bbw, bbd, bbh = berlin_bb_mesh
        bb_mid = bundler.register_raw(raw_bb)
        bb_white_ff = _normalize_hex(door_default_hex, prefix="FF")
        bb_el = etree.SubElement(
            home,
            "pieceOfFurniture",
            id="arch_berliner_sockelleisten",
            level="level_ceilings",
            name="Weiße Randleisten 8 cm (Modell Berlin / Berliner Profil, RAL 9016)",
            creator="Altbau-Profilleiste Berlin 80×18 mm",
            model=bb_mid,
            icon=arch_icon_id,
            modelSize=str(len(raw_bb)),
            x=_fmt_float(bbcx),
            y=_fmt_float(bbcy),
            elevation=_fmt_float(bb_min_z - roof_lvl_elev),
            angle="0.0",
            width=_fmt_float(bbw),
            depth=_fmt_float(bbd),
            height=_fmt_float(bbh),
            movable="false",
        )
        etree.SubElement(bb_el, "material", name="white", color=bb_white_ff, shininess="0.06")
        etree.SubElement(bb_el, "material", name="bone", color="FFDFDCD3", shininess="0.0")

    # Doorway Floor Thresholds (seals the 15-34 cm wall-cutout floor gap between adjacent room floor polygons)
    thresh_mesh = build_door_thresholds_obj(plan)
    if thresh_mesh is not None:
        raw_th, thcx, thcy, th_min_z, thw, thd, thh = thresh_mesh
        th_mid = bundler.register_raw(raw_th)
        th_oak_png, th_oak_w, th_oak_h = generate_oak_wood_png()
        th_oak_id = bundler.register_raw(th_oak_png)
        th_gr_png, th_gr_w, th_gr_h = generate_chicco_greige_tile_png()
        th_gr_id = bundler.register_raw(th_gr_png)
        th_el = etree.SubElement(
            home,
            "pieceOfFurniture",
            id="arch_tuerschwellen",
            level="level_dg",
            name="Türschwellen Eiche geölt / Greige-Fliese unter Türdurchbrüchen",
            creator="Boden-Schwellenanschluss 3D",
            model=th_mid,
            icon=arch_icon_id,
            modelSize=str(len(raw_th)),
            x=_fmt_float(thcx),
            y=_fmt_float(thcy),
            elevation=_fmt_float(th_min_z),
            angle="0.0",
            width=_fmt_float(thw),
            depth=_fmt_float(thd),
            height=_fmt_float(thh),
            movable="false",
        )
        mat_th_oak = etree.SubElement(th_el, "material", name="tan", shininess="0.04")
        etree.SubElement(
            mat_th_oak,
            "texture",
            name="Türschwelle Eiche massiv geölt",
            width=_fmt_float(th_oak_w),
            height=_fmt_float(th_oak_h),
            image=th_oak_id,
        )
        mat_th_gr = etree.SubElement(th_el, "material", name="sand_stone", shininess="0.0")
        etree.SubElement(
            mat_th_gr,
            "texture",
            name="Türschwelle Fliese Greige 30x30 cm",
            width=_fmt_float(th_gr_w),
            height=_fmt_float(th_gr_h),
            image=th_gr_id,
        )

    # Collect all ceiling_recessed lights so room ceilings include coplanar flush spotlight apertures
    all_plan_lights: list[dict[str, Any]] = list(plan.get("lights", []) or [])
    for lgrp_c in plan.get("lighting_groups", []) or []:
        all_plan_lights.extend(lgrp_c.get("items", []) or [])

    # 3D Interior Room Ceilings (40.36° Dachschrägen + 10° Gaubendecken + inner Gaubenwangen + DFF & flush spot cutouts)
    for r in plan.get("rooms", []):
        c_mesh = build_room_ceiling_obj(r, roof_cfg, dormer_list, plan.get("roof_windows", []), all_plan_lights)
        if c_mesh is None:
            continue
        raw_obj, rcx, rcy, r_min_z, rw_w, rw_d, rw_h = c_mesh
        c_mid = bundler.register_raw(raw_obj)
        c_el = etree.SubElement(
            home,
            "pieceOfFurniture",
            id=f"ceiling_{r['id']}",
            level="level_ceilings",
            name=f"Decke & Dachschräge ({r['name']})",
            creator="Architektur 3D-Decke",
            model=c_mid,
            icon=arch_icon_id,
            modelSize=str(len(raw_obj)),
            x=_fmt_float(rcx),
            y=_fmt_float(rcy),
            elevation=_fmt_float(r_min_z - roof_lvl_elev),
            angle="0.0",
            width=_fmt_float(rw_w),
            depth=_fmt_float(rw_d),
            height=_fmt_float(rw_h),
            backFaceShown="false",
            movable="false",
        )
        etree.SubElement(c_el, "material", name="white", color=ceil_white_ff, shininess=ceil_shininess)
        etree.SubElement(c_el, "material", name="charcoal", color="FF181A1D", shininess="0.0")

    # Toggleable 3D Exterior Tiled Roof (Frankfurter Pfanne + Quergiebel) on level_outer_roof (viewable=false by default)
    outer_roof_mesh = build_exterior_main_roof_obj(plan)
    if outer_roof_mesh is not None:
        raw_obj, ocx, ocy, o_min_z, ow, od, oh = outer_roof_mesh
        o_mid = bundler.register_raw(raw_obj)
        o_el = etree.SubElement(
            home,
            "pieceOfFurniture",
            id="outer_main_roof",
            level="level_outer_roof",
            name="Hauptdach & Quergiebel (Frankfurter Pfanne)",
            creator="Architektur 3D-Dachhaut",
            model=o_mid,
            icon=arch_icon_id,
            modelSize=str(len(raw_obj)),
            x=_fmt_float(ocx),
            y=_fmt_float(ocy),
            elevation=_fmt_float(o_min_z - roof_lvl_elev),
            angle="0.0",
            width=_fmt_float(ow),
            depth=_fmt_float(od),
            height=_fmt_float(oh),
            movable="false",
        )
        etree.SubElement(o_el, "material", name="redbrick", color=tile_color_ff, shininess="0.12")

    # Room illumination: if modular lighting.yaml (`lights` / `lighting_groups`) is loaded, real MWL <light>
    # fixtures provide both 3D luminaire geometry and calibrated room light sources; otherwise fall back to
    # invisible omnidirectional room light sources on level_ceilings.
    has_explicit_lighting = bool(plan.get("lights") or plan.get("lighting_groups"))
    if not has_explicit_lighting:
        light_icon_id, light_model_id, light_model_size = bundler.register("lightSource")
        room_lights_south_qg: list[tuple[str, str, float, float, float, float]] = [
            ("light_kind2", "Raumlicht Kind 2", 185.0, 580.0, 185.0, 0.24),
            ("light_bad", "Raumlicht Bad", 520.0, 500.0, 180.0, 0.24),
            ("light_wc", "Raumlicht WC", 1110.0, 535.0, 180.0, 0.18),
            ("light_arbeiten", "Raumlicht priv. Arbeiten", 1310.0, 515.0, 185.0, 0.24),
            ("light_flur_w", "Raumlicht Flur West", 590.0, 710.0, 185.0, 0.20),
            ("light_flur_e", "Raumlicht Flur Ost", 1060.0, 710.0, 185.0, 0.20),
            ("light_kind1", "Raumlicht Kind 1", 240.0, 990.0, 190.0, 0.26),
            ("light_schlafen_w", "Raumlicht Schlafen West", 600.0, 960.0, 180.0, 0.20),
            ("light_schlafen_e", "Raumlicht Schlafen Ost", 830.0, 960.0, 180.0, 0.20),
            ("light_wohnen_sofa", "Raumlicht Wohnbereich", 1165.0, 955.0, 175.0, 0.20),
            ("light_wohnen_esstisch", "Raumlicht Esstisch", 1442.0, 1112.0, 175.0, 0.19),
            ("light_wohnen_mitte", "Raumlicht Wohnen Mitte", 1410.0, 880.0, 205.0, 0.22),
            ("light_wohnen_kueche_gang", "Raumlicht Küchengang", 1645.0, 900.0, 185.0, 0.22),
        ]
        room_lights = (
            [(lid, lname, 1786.0 - lx, 1298.0 - ly, lz, lp) for lid, lname, lx, ly, lz, lp in room_lights_south_qg]
            if is_north_qg
            else room_lights_south_qg
        )
        for lid, lname, lx, ly, lz_world, lpow in room_lights:
            l_el = etree.SubElement(
                home,
                "light",
                id=lid,
                level="level_ceilings",
                catalogId="eTeks#lightSource",
                name=lname,
                creator="eTeks",
                model=light_model_id,
                icon=light_icon_id,
                modelSize=str(light_model_size),
                x=_fmt_float(lx),
                y=_fmt_float(ly),
                elevation=_fmt_float(lz_world - roof_lvl_elev),
                width="25.0",
                depth="25.0",
                height="25.0",
                power=_fmt_float(lpow),
                movable="true",
            )
            etree.SubElement(l_el, "lightSource", x="0.5", y="0.5", z="0.5", color="00FAF6EE", diameter="0.5")

    custom_icon_id: str | None = None
    custom_mesh_cache: dict[tuple[str, float, float, float], tuple[str, int]] = {}
    material_tex_cache: dict[str, tuple[str, float, float]] = {}

    def _get_custom_icon() -> str:
        nonlocal custom_icon_id
        if custom_icon_id is None:
            custom_icon_id = bundler.register_raw(_make_fallback_png())
        return custom_icon_id

    slab_candidates = [
        Path(__file__).resolve().parents[2] / "plans" / "slab.jpg",
        Path("plans/slab.jpg"),
    ]

    def _load_slab_texture() -> tuple[bytes, float, float]:
        for sp in slab_candidates:
            if sp.is_file():
                raw_b = sp.read_bytes()
                tw_cm = 321.6
                th_cm = 147.46
                try:
                    import pymupdf

                    pix = pymupdf.Pixmap(str(sp))
                    if pix.width > 0 and pix.height > 0:
                        th_cm = round(tw_cm * pix.height / pix.width, 2)
                except Exception:
                    pass
                return (raw_b, tw_cm, th_cm)
        return generate_dekton_rem_png()

    acacia_candidates = [
        Path(__file__).resolve().parents[2] / "plans" / "acacia_table.jpg",
        Path("plans/acacia_table.jpg"),
    ]

    def _load_acacia_texture() -> tuple[bytes, float, float]:
        for ap in acacia_candidates:
            if ap.is_file():
                return (ap.read_bytes(), 235.0, 115.0)
        return generate_acacia_wood_png()

    jura_candidates = [
        Path(__file__).resolve().parents[2] / "plans" / "jura_marmor_hell.jpg",
        Path("plans/jura_marmor_hell.jpg"),
    ]

    def _load_jura_marble_texture() -> tuple[bytes, float, float]:
        for jp in jura_candidates:
            if jp.is_file():
                return (jp.read_bytes(), 55.0, 35.0)
        return _load_slab_texture()

    nero_candidates = [
        Path(__file__).resolve().parents[2] / "plans" / "nero_assoluto_matt.jpg",
        Path("plans/nero_assoluto_matt.jpg"),
    ]

    def _load_nero_assoluto_texture() -> tuple[bytes, float, float]:
        for np_cand in nero_candidates:
            if np_cand.is_file():
                return (np_cand.read_bytes(), 32.0, 42.1)
        return generate_db703_micaceous_iron_png()

    riffelglas_candidates = [
        Path(__file__).resolve().parents[2] / "plans" / "riffelglas.jpg",
        Path("plans/riffelglas.jpg"),
    ]

    def _load_riffelglas_texture() -> tuple[bytes, float, float]:
        for rp in riffelglas_candidates:
            if rp.is_file():
                return (rp.read_bytes(), 38.0, 25.0)
        return generate_ceramic_tile_png("#DDE4E8", "#C3CDD3")

    def _get_material_tex(tex_key: str) -> tuple[str, float, float]:
        if tex_key not in material_tex_cache:
            if tex_key == "dekton_rem":
                png_b, tw, th = _load_slab_texture()
            elif tex_key == "petrol_corduroy":
                png_b, tw, th = generate_petrol_corduroy_png()
            elif tex_key == "oak_wood":
                png_b, tw, th = generate_oak_wood_png()
            elif tex_key == "light_oak_wood":
                png_b, tw, th = generate_light_oak_wood_png()
            elif tex_key == "acacia_wood":
                png_b, tw, th = _load_acacia_texture()
            elif tex_key == "brown_woven_fabric":
                png_b, tw, th = generate_brown_woven_fabric_png()
            elif tex_key == "db703_iron":
                png_b, tw, th = generate_db703_micaceous_iron_png()
            elif tex_key == "dark_aged_timber":
                png_b, tw, th = generate_dark_aged_timber_png()
            elif tex_key == "jura_marble":
                png_b, tw, th = _load_jura_marble_texture()
            elif tex_key == "nero_assoluto":
                png_b, tw, th = _load_nero_assoluto_texture()
            elif tex_key == "riffelglas":
                png_b, tw, th = _load_riffelglas_texture()
            elif tex_key == "greige_60x60":
                png_b, tw, th = generate_chicco_greige_tile_png(grid_cm=120.0, single_tile_cm=60.0, px_per_cm=8.0)
            elif tex_key == "antique_chalk_paint":
                png_b, tw, th = generate_antique_chalk_paint_png()
            elif tex_key == "brushed_steel":
                png_b, tw, th = generate_brushed_steel_png()
            elif tex_key == "vertical_staebchen_tile":
                png_b, tw, th = generate_vertical_staebchen_tile_png()
            elif tex_key == "skygres_bianco_75x15":
                png_b, tw, th = generate_skygres_bianco_tile_png()
            elif tex_key == "neogres_60x60":
                png_b, tw, th = generate_neogres_60x60_tile_png()
            elif tex_key == "wicker_weave":
                png_b, tw, th = generate_wicker_weave_png()
            else:
                raise ValueError(f"Unknown custom material texture key: {tex_key}")
            material_tex_cache[tex_key] = (bundler.register_raw(png_b), tw, th)
        return material_tex_cache[tex_key]

    def _emit_furniture_item(parent_el: etree._Element, fx: dict[str, Any]) -> None:
        assets_models_dir = Path(__file__).resolve().parent / "assets" / "models"
        kind = str(fx.get("kind", "radiator"))
        angle = math.radians(float(fx.get("angle_deg", 0.0)))
        width_val = float(fx["width"])
        elevation = float(fx.get("elevation", 0.0))

        if kind in ("cosima_corner_large_left", "cosima_corner_large_right"):
            side = "left" if kind.endswith("_left") else "right"
            depth_val = float(fx.get("depth", 123.0))
            height_val = float(fx.get("height", 66.0))
            cosima_asset = assets_models_dir / f"bolia_cosima_{side}.obj"
            mkey = (f"{kind}_hp", round(width_val, 2), round(depth_val, 2), round(height_val, 2))
            if mkey not in custom_mesh_cache:
                if cosima_asset.is_file():
                    raw_obj = cosima_asset.read_bytes()
                else:
                    raw_obj = build_cosima_module_obj(side=side, width=width_val, depth=depth_val, height=height_val)
                custom_mesh_cache[mkey] = (bundler.register_raw(raw_obj), len(raw_obj))
            model_id, model_size = custom_mesh_cache[mkey]
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(fx.get("label", f"Cosima Eckmodul Gross ({side})")),
                creator="Bolia (procedural)",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(model_size),
                x=_fmt_float(float(fx["x"])),
                y=_fmt_float(float(fx["y"])),
                elevation=_fmt_float(elevation),
                angle=_fmt_float(angle),
                width=_fmt_float(width_val),
                depth=_fmt_float(depth_val),
                height=_fmt_float(height_val),
                movable="true",
            )
            fab_hex = _normalize_hex(fx.get("fabric_color_hex", "#1D5E69"), prefix="FF")
            seam_hex = _normalize_hex(fx.get("seam_color_hex", "#123F47"), prefix="FF")
            fab_shine = _fmt_float(float(fx.get("shininess", 0.0)))
            if fx.get("fabric_texture") == "petrol_corduroy":
                # shininess="0.0" forces pure matte DiffuseShader in PhotoRenderer (zero mirror reflection on corduroy)
                mat_fab = etree.SubElement(fx_el, "material", name="navy_blue", shininess=fab_shine)
                t_id, tw, th = _get_material_tex("petrol_corduroy")
                etree.SubElement(
                    mat_fab,
                    "texture",
                    name="Cord-Stoff Petrol (matt)",
                    width=_fmt_float(tw),
                    height=_fmt_float(th),
                    image=t_id,
                )
            else:
                etree.SubElement(fx_el, "material", name="navy_blue", color=fab_hex, shininess=fab_shine)
            etree.SubElement(fx_el, "material", name="dkblue", color=seam_hex, shininess="0.0")
            etree.SubElement(fx_el, "material", name="charcoal", color="FF1E2022", shininess="0.06")
            return

        if kind == "kitchen_sloped_oak_vitrine":
            body_depth = float(fx.get("body_depth", fx.get("depth", 50.0)))
            height_high = float(fx.get("height", 184.5))
            height_low = float(fx.get("height_low", 79.8))
            mkey = (
                kind,
                round(width_val, 2),
                round(body_depth, 2),
                round(height_high, 2),
                round(height_low, 2),
            )
            if mkey not in custom_mesh_cache:
                raw_obj, tot_depth = build_sloped_oak_vitrine_cabinet_obj(
                    width=width_val,
                    body_depth=body_depth,
                    height_high=height_high,
                    height_low=height_low,
                )
                custom_mesh_cache[mkey] = (bundler.register_raw(raw_obj), len(raw_obj), tot_depth)
            model_id, model_size, tot_depth = custom_mesh_cache[mkey]
            # Shift center outward by half the handle projection so back face stays flush with wall
            extra_front = 0.5 * (tot_depth - body_depth)
            eff_x = float(fx.get("body_x", fx["x"])) - math.sin(angle) * extra_front
            eff_y = float(fx.get("body_y", fx["y"])) + math.cos(angle) * extra_front
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(
                    fx.get(
                        "label",
                        "Maßgefertigter Dachschrägen-Geschirr- & Vitrinenschrank Eiche massiv geölt (unten Holztüren, oben Glastüren)",
                    )
                ),
                creator="Schreinereinbau Eiche massiv geölt (procedural)",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(model_size),
                x=_fmt_float(eff_x),
                y=_fmt_float(eff_y),
                elevation=_fmt_float(elevation),
                angle=_fmt_float(angle),
                width=_fmt_float(width_val),
                depth=_fmt_float(tot_depth),
                height=_fmt_float(height_high),
                movable="true",
            )
            mat_oak = etree.SubElement(fx_el, "material", name="tan", shininess="0.0")
            t_oak, tw_o, th_o = _get_material_tex("oak_wood")
            etree.SubElement(
                mat_oak,
                "texture",
                name="Eiche massiv geölt",
                width=_fmt_float(tw_o),
                height=_fmt_float(th_o),
                image=t_oak,
            )
            handle_ff = _normalize_hex(fx.get("handle_color_hex", "#D4AA46"), prefix="FF")
            porcelain_ff = _normalize_hex(fx.get("porcelain_color_hex", "#F8F7F3"), prefix="FF")
            etree.SubElement(fx_el, "material", name="bronze", color=handle_ff, shininess="0.68")
            etree.SubElement(fx_el, "material", name="white", color=porcelain_ff, shininess="0.24")
            return

        if kind.startswith("kitchen_") and kind != "kitchen_faucet_brushed_steel":
            depth_val = float(fx.get("depth", 58.5))
            height_val = float(fx.get("height", 94.0))
            omit_wt = bool(fx.get("omit_worktop", False))
            mkey = (f"{kind}_nw{int(omit_wt)}", round(width_val, 2), round(depth_val, 2), round(height_val, 2))
            if mkey not in custom_mesh_cache:
                raw_obj = build_kitchen_unit_obj(
                    kind=kind,
                    width=width_val,
                    depth=depth_val,
                    height=height_val,
                    omit_worktop=omit_wt,
                )
                custom_mesh_cache[mkey] = (bundler.register_raw(raw_obj), len(raw_obj))
            model_id, model_size = custom_mesh_cache[mkey]
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(fx.get("label", kind)),
                creator="Schüller SAA Salona (procedural)",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(model_size),
                x=_fmt_float(float(fx["x"])),
                y=_fmt_float(float(fx["y"])),
                elevation=_fmt_float(elevation),
                angle=_fmt_float(angle),
                width=_fmt_float(width_val),
                depth=_fmt_float(depth_val),
                height=_fmt_float(height_val),
                movable="true",
            )
            front_ff = _normalize_hex(fx.get("front_color_hex", "#F3F2EE"), prefix="FF")
            handle_ff = _normalize_hex(fx.get("handle_color_hex", "#D4AA46"), prefix="FF")
            worktop_ff = _normalize_hex(fx.get("worktop_color_hex", "#EAE4D8"), prefix="FF")
            plinth_ff = _normalize_hex(fx.get("plinth_color_hex", "#E5E3DD"), prefix="FF")
            etree.SubElement(fx_el, "material", name="white", color=front_ff, shininess="0.0")
            etree.SubElement(fx_el, "material", name="bronze", color=handle_ff, shininess="0.68")
            if fx.get("worktop_texture", "dekton_rem") == "dekton_rem":
                mat_wt = etree.SubElement(fx_el, "material", name="sand_stone", shininess="0.16")
                t_id, tw, th = _get_material_tex("dekton_rem")
                # Align continuous full-slab veining across adjacent base cabinets, island & backsplash
                fx_x = float(fx["x"])
                fx_y = float(fx["y"])
                ang_d = round(float(fx.get("angle_deg", 0.0))) % 360
                if kind in ("kitchen_island_worktop", "kitchen_wall_worktop"):
                    x_off = 0.0
                elif ang_d == 270 and fx_x < 140.0:
                    x_off = ((498.8 - (fx_y + width_val / 2.0)) / tw) % 1.0
                elif ang_d == 90 and fx_x > 1650.0:
                    x_off = ((fx_y - width_val / 2.0 - 799.2) / tw) % 1.0
                elif ang_d == 90:
                    base_y = 338.1 if is_north_qg else 756.7
                    x_off = ((fx_y - width_val / 2.0 - base_y) / tw) % 1.0
                elif ang_d == 270:
                    top_y = 541.3 if is_north_qg else 959.9
                    x_off = ((top_y - (fx_y + width_val / 2.0)) / tw) % 1.0
                else:
                    x_off = 0.0
                etree.SubElement(
                    mat_wt,
                    "texture",
                    name="Cosentino Dekton REM (slab.jpg)",
                    width=_fmt_float(tw),
                    height=_fmt_float(th),
                    xOffset=_fmt_float(x_off),
                    image=t_id,
                )
            else:
                etree.SubElement(fx_el, "material", name="sand_stone", color=worktop_ff, shininess="0.16")
            etree.SubElement(fx_el, "material", name="bone", color=plinth_ff, shininess="0.05")
            if fx.get("wood_texture") == "oak_wood" or kind == "kitchen_wood_shelf":
                mat_oak = etree.SubElement(fx_el, "material", name="tan", shininess="0.0")
                t_oak, tw_o, th_o = _get_material_tex("oak_wood")
                etree.SubElement(
                    mat_oak,
                    "texture",
                    name="Eiche massiv geölt",
                    width=_fmt_float(tw_o),
                    height=_fmt_float(th_o),
                    image=t_oak,
                )
            etree.SubElement(fx_el, "material", name="black", color="FF1A1C1E", shininess="0.55")
            etree.SubElement(fx_el, "material", name="charcoal", color="FF2C3136", shininess="0.65")
            etree.SubElement(fx_el, "material", name="silver", color="FFBFC2C6", shininess="0.5")
            return

        if kind == "wooden_sideboard":
            depth_val = float(fx.get("depth", 44.0))
            height_val = float(fx.get("height", 58.0))
            mkey = (kind, round(width_val, 2), round(depth_val, 2), round(height_val, 2))
            if mkey not in custom_mesh_cache:
                raw_obj = build_wooden_sideboard_obj(width=width_val, depth=depth_val, height=height_val)
                custom_mesh_cache[mkey] = (bundler.register_raw(raw_obj), len(raw_obj))
            model_id, model_size = custom_mesh_cache[mkey]
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(fx.get("label", "Holz-Sideboard Eiche")),
                creator="Wohnzimmer 3D",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(model_size),
                x=_fmt_float(float(fx["x"])),
                y=_fmt_float(float(fx["y"])),
                elevation=_fmt_float(elevation),
                angle=_fmt_float(angle),
                width=_fmt_float(width_val),
                depth=_fmt_float(depth_val),
                height=_fmt_float(height_val),
                movable="true",
            )
            wood_ff = _normalize_hex(fx.get("wood_color_hex", "#B28656"), prefix="FF")
            shine_sb = _fmt_float(float(fx.get("shininess", 0.0)))
            if fx.get("wood_texture", "oak_wood") == "oak_wood":
                mat_wood = etree.SubElement(fx_el, "material", name="tan", shininess=shine_sb)
                t_id, tw, th = _get_material_tex("oak_wood")
                etree.SubElement(
                    mat_wood,
                    "texture",
                    name="Eiche massiv geölt",
                    width=_fmt_float(tw),
                    height=_fmt_float(th),
                    image=t_id,
                )
            else:
                etree.SubElement(fx_el, "material", name="tan", color=wood_ff, shininess=shine_sb)
            leg_ff = _normalize_hex(fx.get("leg_color_hex", "#222426"), prefix="FF")
            leg_shine = _fmt_float(float(fx.get("leg_shininess", 0.25)))
            etree.SubElement(fx_el, "material", name="charcoal", color=leg_ff, shininess=leg_shine)
            return

        if kind == "tv_wall_shelf":
            depth_val = float(fx.get("depth", 38.0))
            height_val = float(fx.get("height", 44.0))
            mkey = (kind, round(width_val, 2), round(depth_val, 2), round(height_val, 2))
            if mkey not in custom_mesh_cache:
                raw_obj = build_tv_wall_shelf_obj(width=width_val, depth=depth_val, height=height_val)
                custom_mesh_cache[mkey] = (bundler.register_raw(raw_obj), len(raw_obj))
            model_id, model_size = custom_mesh_cache[mkey]
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(fx.get("label", "Durchgehendes TV-Regal Eiche geölt")),
                creator="Wohnzimmer 3D",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(model_size),
                x=_fmt_float(float(fx["x"])),
                y=_fmt_float(float(fx["y"])),
                elevation=_fmt_float(elevation),
                angle=_fmt_float(angle),
                width=_fmt_float(width_val),
                depth=_fmt_float(depth_val),
                height=_fmt_float(height_val),
                movable="true",
            )
            wood_ff = _normalize_hex(fx.get("wood_color_hex", "#B28656"), prefix="FF")
            if fx.get("wood_texture", "oak_wood") == "oak_wood":
                mat_wood = etree.SubElement(fx_el, "material", name="tan", shininess="0.0")
                t_id, tw, th = _get_material_tex("oak_wood")
                etree.SubElement(
                    mat_wood,
                    "texture",
                    name="Eiche massiv geölt",
                    width=_fmt_float(tw),
                    height=_fmt_float(th),
                    image=t_id,
                )
            else:
                etree.SubElement(fx_el, "material", name="tan", color=wood_ff, shininess="0.0")
            etree.SubElement(fx_el, "material", name="charcoal", color="FF202225", shininess="0.06")
            etree.SubElement(fx_el, "material", name="bone", color="FFEBE4D6", shininess="0.0")
            etree.SubElement(fx_el, "material", name="navy_blue", color="FF1E3A52", shininess="0.0")
            etree.SubElement(fx_el, "material", name="dkblue", color="FF174B56", shininess="0.0")
            etree.SubElement(fx_el, "material", name="redbrick", color="FF9C4634", shininess="0.0")
            return

        if kind == "steel_h_beam_lower":
            depth_val = float(fx.get("depth", 20.0))
            height_val = float(fx.get("height", 10.0))
            mkey = (kind, round(width_val, 2), round(depth_val, 2), round(height_val, 2))
            if mkey not in custom_mesh_cache:
                raw_obj = build_steel_h_beam_lower_obj(width=width_val, depth=depth_val, height=height_val)
                custom_mesh_cache[mkey] = (bundler.register_raw(raw_obj), len(raw_obj))
            model_id, model_size = custom_mesh_cache[mkey]
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_ceilings",
                name=str(fx.get("label", "Stahlträger HEB 200 (untere Hälfte sichtbar, DB 703)")),
                creator="Tragwerksplanung 3D (DB 703)",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(model_size),
                x=_fmt_float(float(fx["x"])),
                y=_fmt_float(float(fx["y"])),
                elevation=_fmt_float(elevation - roof_lvl_elev),
                angle=_fmt_float(angle),
                width=_fmt_float(width_val),
                depth=_fmt_float(depth_val),
                height=_fmt_float(height_val),
                movable="false",
            )
            mat_steel = etree.SubElement(fx_el, "material", name="charcoal", shininess="0.22")
            t_id, tw, th = _get_material_tex("db703_iron")
            etree.SubElement(
                mat_steel,
                "texture",
                name="DB 703 Eisenglimmer lackiert",
                width=_fmt_float(tw),
                height=_fmt_float(th),
                image=t_id,
            )
            return

        if kind in ("tv_65_inch", "tv_58_inch"):
            depth_val = float(fx.get("depth", 24.0))
            height_val = float(fx.get("height", 88.8))
            mkey = ("tv_65_inch", round(width_val, 2), round(depth_val, 2), round(height_val, 2))
            if mkey not in custom_mesh_cache:
                raw_obj = build_tv_65_inch_obj(width=width_val, depth=depth_val, height=height_val)
                custom_mesh_cache[mkey] = (bundler.register_raw(raw_obj), len(raw_obj))
            model_id, model_size = custom_mesh_cache[mkey]
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(fx.get("label", "65-Zoll-Fernseher")),
                creator="Wohnzimmer 3D",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(model_size),
                x=_fmt_float(float(fx["x"])),
                y=_fmt_float(float(fx["y"])),
                elevation=_fmt_float(elevation),
                angle=_fmt_float(angle),
                width=_fmt_float(width_val),
                depth=_fmt_float(depth_val),
                height=_fmt_float(height_val),
                movable="true",
            )
            etree.SubElement(fx_el, "material", name="charcoal", color="FF24272A", shininess="0.3")
            etree.SubElement(fx_el, "material", name="black", color="FF0D0F12", shininess="0.85")
            return

        if kind == "tv_wall_swivel":
            depth_val = float(fx.get("depth", 26.0))
            height_val = float(fx.get("height", 82.8))
            mkey = (kind, round(width_val, 2), round(depth_val, 2), round(height_val, 2))
            if mkey not in custom_mesh_cache:
                raw_obj = build_tv_wall_swivel_obj(width=width_val, depth=depth_val, height=height_val)
                custom_mesh_cache[mkey] = (bundler.register_raw(raw_obj), len(raw_obj))
            model_id, model_size = custom_mesh_cache[mkey]
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(fx.get("label", "65-Zoll-TV mit schwenkbarer Wandhalterung")),
                creator="Wohnzimmer 3D",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(model_size),
                x=_fmt_float(float(fx["x"])),
                y=_fmt_float(float(fx["y"])),
                elevation=_fmt_float(elevation),
                angle=_fmt_float(angle),
                width=_fmt_float(width_val),
                depth=_fmt_float(depth_val),
                height=_fmt_float(height_val),
                movable="true",
            )
            etree.SubElement(fx_el, "material", name="charcoal", color="FF222528", shininess="0.28")
            etree.SubElement(fx_el, "material", name="black", color="FF0D0F12", shininess="0.85")
            return

        if kind == "tv_floor_stand":
            depth_val = float(fx.get("depth", 48.0))
            height_val = float(fx.get("height", 138.8))
            mkey = (kind, round(width_val, 2), round(depth_val, 2), round(height_val, 2))
            if mkey not in custom_mesh_cache:
                raw_obj = build_tv_floor_stand_obj(width=width_val, depth=depth_val, height=height_val)
                custom_mesh_cache[mkey] = (bundler.register_raw(raw_obj), len(raw_obj))
            model_id, model_size = custom_mesh_cache[mkey]
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(fx.get("label", "65-Zoll-TV auf Design-Stativständer")),
                creator="Wohnzimmer 3D",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(model_size),
                x=_fmt_float(float(fx["x"])),
                y=_fmt_float(float(fx["y"])),
                elevation=_fmt_float(elevation),
                angle=_fmt_float(angle),
                width=_fmt_float(width_val),
                depth=_fmt_float(depth_val),
                height=_fmt_float(height_val),
                movable="true",
            )
            etree.SubElement(fx_el, "material", name="charcoal", color="FF1E2023", shininess="0.25")
            etree.SubElement(fx_el, "material", name="black", color="FF0D0F12", shininess="0.85")
            mat_wood = etree.SubElement(fx_el, "material", name="tan", shininess="0.0")
            t_id, tw, th = _get_material_tex("oak_wood")
            etree.SubElement(mat_wood, "texture", name="Eiche massiv geölt", width=_fmt_float(tw), height=_fmt_float(th), image=t_id)
            return

        if kind in ("radiator", "radiator_step"):
            tpl_rad = FIXTURE_TEMPLATES[kind]
            depth_val = float(fx.get("depth", tpl_rad.default_depth))
            height_val = float(fx.get("height", tpl_rad.default_height))
            elev_val = float(fx.get("elevation", tpl_rad.default_elevation))
            mkey = ("kermi_x2_plan", round(width_val, 2), round(depth_val, 2), round(height_val, 2))
            if mkey not in custom_mesh_cache:
                raw_obj = build_kermi_x2_plan_radiator_obj(width=width_val, depth=depth_val, height=height_val)
                custom_mesh_cache[mkey] = (bundler.register_raw(raw_obj), len(raw_obj))
            model_id, model_size = custom_mesh_cache[mkey]
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(fx.get("label", "Kermi therm-x2 Plan-Vmulti")),
                creator="Kermi (procedural)",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(model_size),
                x=_fmt_float(float(fx["x"])),
                y=_fmt_float(float(fx["y"])),
                elevation=_fmt_float(elev_val),
                angle=_fmt_float(angle),
                width=_fmt_float(width_val),
                depth=_fmt_float(depth_val),
                height=_fmt_float(height_val),
                movable="false",
            )
            rad_white_ff = _normalize_hex(fx.get("color_hex", "#F4F3EE"), prefix="FF")
            etree.SubElement(fx_el, "material", name="white", color=rad_white_ff, shininess="0.22")
            etree.SubElement(fx_el, "material", name="silver", color="FFC6C9CE", shininess="0.55")
            etree.SubElement(fx_el, "material", name="charcoal", color="FF2B2E32", shininess="0.12")
            return

        if kind == "stone_windowsill":
            depth_val = float(fx.get("depth", 16.0))
            height_val = float(fx.get("height", 3.0))
            mkey = (kind, round(width_val, 2), round(depth_val, 2), round(height_val, 2))
            if mkey not in custom_mesh_cache:
                raw_obj = build_stone_windowsill_obj(width=width_val, depth=depth_val, height=height_val)
                custom_mesh_cache[mkey] = (bundler.register_raw(raw_obj), len(raw_obj))
            model_id, model_size = custom_mesh_cache[mkey]
            stone_tex = str(fx.get("stone_texture", "jura_marble"))
            default_label = (
                "Fensterbrett Nero Assoluto matt (2 cm, 2,5 cm Überstand)"
                if stone_tex == "nero_assoluto"
                else "Fensterbrett heller Juramarmor matt (3 cm, 2,5 cm Überstand)"
            )
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(fx.get("label", default_label)),
                creator="Naturstein-Fensterbank 3D (procedural)",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(model_size),
                x=_fmt_float(float(fx["x"])),
                y=_fmt_float(float(fx["y"])),
                elevation=_fmt_float(elevation),
                angle=_fmt_float(angle),
                width=_fmt_float(width_val),
                depth=_fmt_float(depth_val),
                height=_fmt_float(height_val),
                movable="false",
            )
            sill_shine = _fmt_float(float(fx.get("shininess", 0.0)))
            if stone_tex in ("jura_marble", "nero_assoluto"):
                mat_stone = etree.SubElement(fx_el, "material", name="sand_stone", shininess=sill_shine)
                t_id, tw, th = _get_material_tex(stone_tex)
                tex_label = (
                    "Nero Assoluto matt (plans/nero_assoluto_matt.jpg)"
                    if stone_tex == "nero_assoluto"
                    else "Heller Juramarmor matt (plans/jura_marmor_hell.jpg)"
                )
                etree.SubElement(
                    mat_stone,
                    "texture",
                    name=tex_label,
                    width=_fmt_float(tw),
                    height=_fmt_float(th),
                    image=t_id,
                )
            else:
                sill_ff = _normalize_hex(fx.get("color_hex", "#D6CCBA"), prefix="FF")
                etree.SubElement(fx_el, "material", name="sand_stone", color=sill_ff, shininess=sill_shine)
            return

        if kind == "skogsta_table":
            depth_val = float(fx.get("depth", 100.0))
            height_val = float(fx.get("height", 74.0))
            mkey = (kind, round(width_val, 2), round(depth_val, 2), round(height_val, 2))
            if mkey not in custom_mesh_cache:
                raw_obj = build_skogsta_table_obj(width=width_val, depth=depth_val, height=height_val)
                custom_mesh_cache[mkey] = (bundler.register_raw(raw_obj), len(raw_obj))
            model_id, model_size = custom_mesh_cache[mkey]
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(fx.get("label", "IKEA SKOGSTA Esstisch Akazie/schwarz (235×100 cm)")),
                creator="IKEA (procedural)",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(model_size),
                x=_fmt_float(float(fx["x"])),
                y=_fmt_float(float(fx["y"])),
                elevation=_fmt_float(elevation),
                angle=_fmt_float(angle),
                width=_fmt_float(width_val),
                depth=_fmt_float(depth_val),
                height=_fmt_float(height_val),
                movable="true",
            )
            wood_ff = _normalize_hex(fx.get("wood_color_hex", "#98663A"), prefix="FF")
            table_shine = _fmt_float(float(fx.get("shininess", 0.0)))
            if fx.get("wood_texture", "acacia_wood") == "acacia_wood":
                mat_wood = etree.SubElement(fx_el, "material", name="tan", shininess=table_shine)
                t_id, tw, th = _get_material_tex("acacia_wood")
                etree.SubElement(
                    mat_wood,
                    "texture",
                    name="Akazie massiv Bohlen matt (plans/acacia_table.jpg)",
                    width=_fmt_float(tw),
                    height=_fmt_float(th),
                    image=t_id,
                )
            else:
                etree.SubElement(fx_el, "material", name="tan", color=wood_ff, shininess=table_shine)
            base_ff = _normalize_hex(fx.get("base_color_hex", "#181A1C"), prefix="FF")
            etree.SubElement(fx_el, "material", name="charcoal", color=base_ff, shininess="0.06")
            return

        if kind == "dining_chair":
            depth_val = float(fx.get("depth", 52.0))
            height_val = float(fx.get("height", 82.2))
            dc_obj_path = Path(__file__).resolve().parent / "assets" / "models" / "dining_chair_tonon_ccby.obj"
            mkey = (f"{kind}_tonon", 0.0, 0.0, 0.0)
            if mkey not in custom_mesh_cache:
                raw_obj = (
                    dc_obj_path.read_bytes()
                    if dc_obj_path.is_file()
                    else build_dining_chair_obj(width=width_val, depth=depth_val, height=height_val)
                )
                custom_mesh_cache[mkey] = (bundler.register_raw(raw_obj), len(raw_obj))
            model_id, model_size = custom_mesh_cache[mkey]
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(fx.get("label", "Esszimmerstuhl Tonon Schwarz/Greige (Online-3D-Modell)")),
                creator="BlendSwap (Sweet Home 3D CC-BY 3.0)",
                license="CC-BY 3.0",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(model_size),
                x=_fmt_float(float(fx["x"])),
                y=_fmt_float(float(fx["y"])),
                elevation=_fmt_float(elevation),
                angle=_fmt_float(angle),
                width=_fmt_float(width_val),
                depth=_fmt_float(depth_val),
                height=_fmt_float(height_val),
                movable="true",
            )
            frame_ff = _normalize_hex(fx.get("frame_color_hex", "#181A1C"), prefix="FF")
            seat_ff = _normalize_hex(fx.get("seat_color_hex", "#C4BCB0"), prefix="FF")
            etree.SubElement(fx_el, "material", name="charcoal", color=frame_ff, shininess="0.12")
            etree.SubElement(fx_el, "material", name="bone", color=seat_ff, shininess="0.0")
            return

        if kind in ("dark_timber_post", "timber_post"):
            depth_val = float(fx.get("depth", 15.0))
            fx_x = float(fx["x"])
            fx_y = float(fx["y"])
            wood_tone = str(fx.get("wood_tone", "dark")).lower()
            is_light_wood = wood_tone in ("light", "hell", "light_oak_wood")
            r_post = next(
                (r for r in plan.get("rooms", []) if str(r.get("name", "")) == str(fx.get("room", ""))),
                None,
            )
            z_n = float(
                fx.get(
                    "height_north",
                    eval_ceiling_height_at(fx_x, fx_y - depth_val * 0.5, r_post, roof_cfg, dormer_list) + 0.3,
                )
            )
            z_s = float(
                fx.get(
                    "height_south",
                    eval_ceiling_height_at(fx_x, fx_y + depth_val * 0.5, r_post, roof_cfg, dormer_list) + 0.3,
                )
            )
            ang_d_post = round(float(fx.get("angle_deg", 0.0))) % 360
            h_neg_z, h_pos_z = (z_s, z_n) if ang_d_post == 180 else (z_n, z_s)
            height_val = max(h_neg_z, h_pos_z)
            mkey = (f"timber_post_{round(h_neg_z, 1)}_{round(h_pos_z, 1)}", round(width_val, 2), round(depth_val, 2), round(height_val, 2))
            if mkey not in custom_mesh_cache:
                raw_obj = build_dark_timber_post_obj(
                    width=width_val,
                    depth=depth_val,
                    height_neg_z=h_neg_z,
                    height_pos_z=h_pos_z,
                )
                custom_mesh_cache[mkey] = (bundler.register_raw(raw_obj), len(raw_obj))
            model_id, model_size = custom_mesh_cache[mkey]
            default_lbl = (
                "Bestands-Holzbalken hell (15×15 cm)"
                if is_light_wood
                else "Bestands-Holzbalken dunkel (15×15 cm)"
            )
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(fx.get("label", default_lbl)),
                creator="Dachstuhl Bestand (procedural)",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(model_size),
                x=_fmt_float(fx_x),
                y=_fmt_float(fx_y),
                elevation=_fmt_float(elevation),
                angle=_fmt_float(angle),
                width=_fmt_float(width_val),
                depth=_fmt_float(depth_val),
                height=_fmt_float(height_val),
                movable="false",
            )
            timb_shine = _fmt_float(float(fx.get("shininess", 0.0)))
            mat_timb = etree.SubElement(fx_el, "material", name="tan", shininess=timb_shine)
            if is_light_wood:
                t_id, tw, th = _get_material_tex("light_oak_wood")
                tex_lbl = "Bestands-Holzbalken hell matt"
                groove_col = "FF8F7B62"
            else:
                t_id, tw, th = _get_material_tex("dark_aged_timber")
                tex_lbl = "Bestands-Holzbalken dunkel matt"
                groove_col = "FF231710"
            etree.SubElement(
                mat_timb,
                "texture",
                name=tex_lbl,
                width=_fmt_float(tw),
                height=_fmt_float(th),
                image=t_id,
            )
            etree.SubElement(fx_el, "material", name="charcoal", color=groove_col, shininess="0.0")
            return

        if kind == "double_bed":
            depth_val = float(fx.get("depth", 200.0))
            height_val = float(fx.get("height", 94.0))
            mkey = (kind, round(width_val, 2), round(depth_val, 2), round(height_val, 2))
            if mkey not in custom_mesh_cache:
                raw_obj = build_double_bed_obj(width=width_val, depth=depth_val, height=height_val)
                custom_mesh_cache[mkey] = (bundler.register_raw(raw_obj), len(raw_obj))
            model_id, model_size = custom_mesh_cache[mkey]
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(fx.get("label", "Bett 180×200 cm")),
                creator="Schlaf-/Kinderzimmer 3D (procedural)",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(model_size),
                x=_fmt_float(float(fx["x"])),
                y=_fmt_float(float(fx["y"])),
                elevation=_fmt_float(elevation),
                angle=_fmt_float(angle),
                width=_fmt_float(width_val),
                depth=_fmt_float(depth_val),
                height=_fmt_float(height_val),
                movable="true",
            )
            mat_oak = etree.SubElement(fx_el, "material", name="tan", shininess="0.0")
            t_oak, tw_o, th_o = _get_material_tex("oak_wood")
            etree.SubElement(
                mat_oak,
                "texture",
                name="Eiche massiv geölt",
                width=_fmt_float(tw_o),
                height=_fmt_float(th_o),
                image=t_oak,
            )
            etree.SubElement(fx_el, "material", name="white", color="FFF6F4EE", shininess="0.0")
            etree.SubElement(fx_el, "material", name="bone", color="FFE8E2D5", shininess="0.0")
            etree.SubElement(fx_el, "material", name="dkblue", color="FF425662", shininess="0.0")
            return

        if kind in ("ikea_pax_double", "ikea_pax_single"):
            doors_cnt = 2 if kind == "ikea_pax_double" else 1
            hinge_s = str(fx.get("hinge_side", "left"))
            depth_val = float(fx.get("depth", 60.0))
            height_val = float(fx.get("height", 236.0))
            mkey = (f"{kind}_{hinge_s}", round(width_val, 2), round(depth_val, 2), round(height_val, 2))
            if mkey not in custom_mesh_cache:
                raw_obj = build_ikea_pax_kassette_obj(
                    width=width_val,
                    depth=depth_val,
                    height=height_val,
                    doors=doors_cnt,
                    hinge_side=hinge_s,
                )
                custom_mesh_cache[mkey] = (bundler.register_raw(raw_obj), len(raw_obj))
            model_id, model_size = custom_mesh_cache[mkey]
            default_pax_lbl = (
                "IKEA PAX Doppelelement weiß mit Kassettenfront & schwarzen Griffen (100×60×236 cm)"
                if doors_cnt == 2
                else "IKEA PAX Einzelelement weiß mit Kassettenfront & schwarzem Griff (50×60×236 cm)"
            )
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(fx.get("label", default_pax_lbl)),
                creator="IKEA PAX / TYSSEDAL-BERGSBO (procedural)",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(model_size),
                x=_fmt_float(float(fx["x"])),
                y=_fmt_float(float(fx["y"])),
                elevation=_fmt_float(elevation),
                angle=_fmt_float(angle),
                width=_fmt_float(width_val),
                depth=_fmt_float(depth_val),
                height=_fmt_float(height_val),
                movable="true",
            )
            pax_white_ff = _normalize_hex(fx.get("color_hex", "#F6F5F1"), prefix="FF")
            pax_molding_ff = _normalize_hex(fx.get("molding_color_hex", "#DFDCD3"), prefix="FF")
            pax_handle_ff = _normalize_hex(fx.get("handle_color_hex", "#141618"), prefix="FF")
            # shininess="0.0" activates pure matte DiffuseShader in PhotoRenderer (bright, crisp white without dark ceiling reflection)
            etree.SubElement(fx_el, "material", name="white", color=pax_white_ff, shininess="0.0")
            etree.SubElement(fx_el, "material", name="bone", color=pax_molding_ff, shininess="0.0")
            etree.SubElement(fx_el, "material", name="silver", color="FFBEBBAE", shininess="0.0")
            etree.SubElement(fx_el, "material", name="black", color=pax_handle_ff, shininess="0.08")
            return

        if kind in ("ikea_pax_wood_double", "ikea_pax_wood_single_4drawers", "ikea_pax_wood_single"):
            doors_cnt = 2 if kind == "ikea_pax_wood_double" else 1
            drawers_cnt = int(fx.get("drawers_bottom", 4 if kind == "ikea_pax_wood_single_4drawers" else 0))
            hinge_s = str(fx.get("hinge_side", "right"))
            depth_val = float(fx.get("depth", 60.0))
            height_val = float(fx.get("height", 236.0))
            mkey = (
                f"{kind}_d{doors_cnt}_dr{drawers_cnt}_{hinge_s}",
                round(width_val, 2),
                round(depth_val, 2),
                round(height_val, 2),
            )
            if mkey not in custom_mesh_cache:
                raw_obj = build_ikea_pax_wood_obj(
                    width=width_val,
                    depth=depth_val,
                    height=height_val,
                    doors=doors_cnt,
                    drawers_bottom=drawers_cnt,
                    hinge_side=hinge_s,
                )
                custom_mesh_cache[mkey] = (bundler.register_raw(raw_obj), len(raw_obj))
            model_id, model_size = custom_mesh_cache[mkey]
            default_wood_pax_lbl = (
                "IKEA PAX Doppelelement helle Holzfront, schwarze Knopfgriffe (100×60×236 cm)"
                if doors_cnt == 2
                else "IKEA PAX Einfachelement helle Holzfront (4 Schubladen + 1 Türe), schwarze Knopfgriffe (50×60×236 cm)"
            )
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(fx.get("label", default_wood_pax_lbl)),
                creator="IKEA PAX / FORSAND helle Holzfront (procedural)",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(model_size),
                x=_fmt_float(float(fx["x"])),
                y=_fmt_float(float(fx["y"])),
                elevation=_fmt_float(elevation),
                angle=_fmt_float(angle),
                width=_fmt_float(width_val),
                depth=_fmt_float(depth_val),
                height=_fmt_float(height_val),
                movable="true",
            )
            mat_lwood = etree.SubElement(fx_el, "material", name="tan", shininess="0.0")
            t_lw, tw_lw, th_lw = _get_material_tex("light_oak_wood")
            etree.SubElement(
                mat_lwood,
                "texture",
                name="Helle Holzfront Eiche weiß geölt matt",
                width=_fmt_float(tw_lw),
                height=_fmt_float(th_lw),
                image=t_lw,
            )
            knob_ff = _normalize_hex(fx.get("handle_color_hex", "#141618"), prefix="FF")
            etree.SubElement(fx_el, "material", name="charcoal", color="FF6E6558", shininess="0.0")
            etree.SubElement(fx_el, "material", name="black", color=knob_ff, shininess="0.08")
            return

        assets_models_dir = Path(__file__).resolve().parent / "assets" / "models"

        if kind == "bath_vorwand_120":
            x_front_v = float(fx.get("x_front", float(fx["x"]) - float(fx.get("depth", 32.3)) * 0.5))
            x_wall_v = float(fx.get("x_wall", float(fx["x"]) + float(fx.get("depth", 32.3)) * 0.5))
            y_north_v = float(fx.get("y_north", float(fx["y"]) - width_val * 0.5))
            y_south_v = float(fx.get("y_south", float(fx["y"]) + width_val * 0.5))
            ledge_h_v = float(fx.get("height", 120.0))
            vw_mesh = build_bath_vorwand_120_obj(x_front_v, x_wall_v, y_north_v, y_south_v, ledge_h_v, roof_cfg)
            if vw_mesh is None:
                return
            raw_obj, vcx, vcy, v_min_z, vw_w, vw_d, vw_h = vw_mesh
            model_id = bundler.register_raw(raw_obj)
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(fx.get("label", "Abkofferung / Vorwandinstallation H=120 cm (RAL 9016 matt)")),
                creator="Trockenbau Bad 3D",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(len(raw_obj)),
                x=_fmt_float(vcx),
                y=_fmt_float(vcy),
                elevation=_fmt_float(v_min_z),
                angle="0.0",
                width=_fmt_float(vw_w),
                depth=_fmt_float(vw_d),
                height=_fmt_float(vw_h),
                movable="false",
            )
            vw_color_ff = _normalize_hex(fx.get("color_hex", f"#{RAL_9016_HEX}"), prefix="FF")
            etree.SubElement(fx_el, "material", name="white", color=vw_color_ff, shininess="0.0")
            etree.SubElement(fx_el, "material", name="silver", color="FFD2CEC4", shininess="0.18")
            mat_ng = etree.SubElement(fx_el, "material", name="sand_stone", shininess="0.0")
            t_ng, tw_ng, th_ng = _get_material_tex("neogres_60x60")
            etree.SubElement(
                mat_ng,
                "texture",
                name="Wandfliese Bad Neogres 60x60 cm (plans/neogres.png)",
                width=_fmt_float(tw_ng),
                height=_fmt_float(th_ng),
                image=t_ng,
            )
            return

        if kind == "bad_neogres_wall_tiles":
            bt_res = build_bad_neogres_wall_tiles_obj(roof_cfg)
            raw_bt, bcx, bcy, b_min_z, bw_w, bw_d, bw_h = bt_res
            model_id = bundler.register_raw(raw_bt)
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(fx.get("label", "Wandfliesen Bad Neogres 60×60 cm (Westwand, Südwand unter Fenster & hinter Badewanne)")),
                creator="Bad-Fliesen 3D (plans/neogres.png)",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(len(raw_bt)),
                x=_fmt_float(bcx),
                y=_fmt_float(bcy),
                elevation=_fmt_float(b_min_z),
                angle="0.0",
                width=_fmt_float(bw_w),
                depth=_fmt_float(bw_d),
                height=_fmt_float(bw_h),
                movable="false",
            )
            etree.SubElement(fx_el, "material", name="silver", color="FFD2CEC4", shininess="0.18")
            mat_ng = etree.SubElement(fx_el, "material", name="sand_stone", shininess="0.0")
            t_ng, tw_ng, th_ng = _get_material_tex("neogres_60x60")
            etree.SubElement(
                mat_ng,
                "texture",
                name="Wandfliese Bad Neogres 60x60 cm (plans/neogres.png)",
                width=_fmt_float(tw_ng),
                height=_fmt_float(th_ng),
                image=t_ng,
            )
            return

        if kind == "flur_voute_brass_strip":
            bs_res = build_flur_voute_brass_strip_obj()
            raw_bs, fcx, fcy, f_min_z, fw_w, fw_d, fw_h = bs_res
            model_id = bundler.register_raw(raw_bs)
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(fx.get("label", "Polierter Messingstreifen 6 cm an Flur-Nordwand Lichtvoute Wi-VO_GI-ME")),
                creator="Markus Widmann Licht Wi-VO_GI-ME 3D",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(len(raw_bs)),
                x=_fmt_float(fcx),
                y=_fmt_float(fcy),
                elevation=_fmt_float(f_min_z),
                angle="0.0",
                width=_fmt_float(fw_w),
                depth=_fmt_float(fw_d),
                height=_fmt_float(fw_h),
                movable="false",
            )
            etree.SubElement(fx_el, "material", name="bronze", color="FFE8BE5A", shininess="0.95")
            return

        if kind == "modern_washbasin_vanity":
            depth_val = float(fx.get("depth", 46.0))
            height_val = float(fx.get("height", 98.0))
            n_faucets = int(fx.get("faucets", 1))
            vanity_obj_name = (
                "washbasin_vanity_90_dual_ccby.obj" if n_faucets >= 2 else "washbasin_vanity_ccby.obj"
            )
            mkey = (f"{kind}_f{n_faucets}", 0.0, 0.0, 0.0)
            if mkey not in custom_mesh_cache:
                raw_obj = (assets_models_dir / vanity_obj_name).read_bytes()
                custom_mesh_cache[mkey] = (bundler.register_raw(raw_obj), len(raw_obj))
            model_id, model_size = custom_mesh_cache[mkey]
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(fx.get("label", "Rechteckiges Waschbecken mit weiß stumpfmattem Unterschrank")),
                creator="LucaPresidente (Sweet Home 3D CC-BY 3.0)",
                license="CC-BY 3.0 / Free Art License",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(model_size),
                x=_fmt_float(float(fx["x"])),
                y=_fmt_float(float(fx["y"])),
                elevation=_fmt_float(elevation),
                angle=_fmt_float(angle),
                width=_fmt_float(width_val),
                depth=_fmt_float(depth_val),
                height=_fmt_float(height_val),
                movable="false",
            )
            cab_ff = _normalize_hex(fx.get("cabinet_color_hex", "#F4F3EF"), prefix="FF")
            if n_faucets >= 2:
                etree.SubElement(fx_el, "material", name="bone", color=cab_ff, shininess="0.0")
                etree.SubElement(fx_el, "material", name="white", color="FFFFFFFF", shininess="0.65")
                etree.SubElement(fx_el, "material", name="silver", color="FFD2D6DC", shininess="0.85")
                etree.SubElement(fx_el, "material", name="charcoal", color="FFD6D4CE", shininess="0.15")
            else:
                etree.SubElement(fx_el, "material", name="cabinet_matte_white", color=cab_ff, shininess="0.0")
                etree.SubElement(fx_el, "material", name="ceramic_basin", color="FFFFFFFF", shininess="0.65")
                etree.SubElement(fx_el, "material", name="chrome_faucet", color="FFD2D6DC", shininess="0.85")
                etree.SubElement(fx_el, "material", name="plinth_feet", color="FFD6D4CE", shininess="0.15")
            return

        if kind == "loggia_holzbank":
            depth_val = float(fx.get("depth", 72.8))
            height_val = float(fx.get("height", 82.0))
            seat_h_val = float(fx.get("seat_height_cm", 45.0))
            mkey = (f"{kind}_{round(seat_h_val, 1)}", round(width_val, 2), round(depth_val, 2), round(height_val, 2))
            if mkey not in custom_mesh_cache:
                raw_obj = build_loggia_holzbank_obj(
                    width=width_val,
                    depth=depth_val,
                    height=height_val,
                    seat_height=seat_h_val,
                )
                custom_mesh_cache[mkey] = (bundler.register_raw(raw_obj), len(raw_obj))
            model_id, model_size = custom_mesh_cache[mkey]
            hb_png, hb_tw, hb_th = generate_loggia_wood_cladding_png()
            hb_tex_id = bundler.register_raw(hb_png)
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(fx.get("label", "Eingebaute Holzbank Loggia unter Dachüberstand (Lärche)")),
                creator="Architektur 3D-Holzbank Loggia",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(model_size),
                x=_fmt_float(float(fx["x"])),
                y=_fmt_float(float(fx["y"])),
                elevation=_fmt_float(elevation),
                angle=_fmt_float(angle),
                width=_fmt_float(width_val),
                depth=_fmt_float(depth_val),
                height=_fmt_float(height_val),
                movable="false",
            )
            mat_hb = etree.SubElement(fx_el, "material", name="tan", shininess="0.04")
            etree.SubElement(
                mat_hb,
                "texture",
                name="Holzbank Lärche geölt (Loggia)",
                width=_fmt_float(hb_tw),
                height=_fmt_float(hb_th),
                image=hb_tex_id,
            )
            etree.SubElement(fx_el, "material", name="charcoal", color="FF2B2622", shininess="0.04")
            return

        if kind in (
            "hansgrohe_addstoris_q_ablage",
            "hansgrohe_addstoris_s_doppelhaken",
            "hansgrohe_addstoris_s_ersatzrollenhalter",
            "hansgrohe_addstoris_abfalleimer",
            "hansgrohe_addstoris_s_buerstenhalter",
        ):
            hg_files = {
                "hansgrohe_addstoris_q_ablage": (
                    "hansgrohe_addstoris_q_ablage_41772700.obj",
                    "hansgrohe AddStoris Q Papierrollenhalter mit Ablage, weiß matt (41772700)",
                    11.85,
                    12.8,
                ),
                "hansgrohe_addstoris_s_doppelhaken": (
                    "hansgrohe_addstoris_s_doppelhaken_41785700.obj",
                    "hansgrohe AddStoris S Handtuchhaken doppelt, weiß matt (41785700)",
                    3.69,
                    3.0,
                ),
                "hansgrohe_addstoris_s_ersatzrollenhalter": (
                    "hansgrohe_addstoris_s_ersatzrollenhalter_41786700.obj",
                    "hansgrohe AddStoris S Ersatzpapierrollenhalter, weiß matt (41786700)",
                    13.0,
                    14.6,
                ),
                "hansgrohe_addstoris_abfalleimer": (
                    "hansgrohe_addstoris_abfalleimer_41775700.obj",
                    "hansgrohe AddStoris Abfalleimer / Treteimer 3 l, weiß matt (41775700)",
                    22.4,
                    26.5,
                ),
                "hansgrohe_addstoris_s_buerstenhalter": (
                    "hansgrohe_addstoris_s_buerstenhalter_41782700.obj",
                    "hansgrohe AddStoris S Toilettenbürstenhalter Wandmontage, weiß matt (41782700)",
                    10.61,
                    37.6,
                ),
            }
            hg_fname, hg_default_lbl, hg_def_d, hg_def_h = hg_files[kind]
            depth_val = float(fx.get("depth", hg_def_d))
            height_val = float(fx.get("height", hg_def_h))
            mkey = (kind, 0.0, 0.0, 0.0)
            if mkey not in custom_mesh_cache:
                raw_obj = (assets_models_dir / hg_fname).read_bytes()
                custom_mesh_cache[mkey] = (bundler.register_raw(raw_obj), len(raw_obj))
            model_id, model_size = custom_mesh_cache[mkey]
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(fx.get("label", hg_default_lbl)),
                creator="hansgrohe AddStoris 3D (weiß matt)",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(model_size),
                x=_fmt_float(float(fx["x"])),
                y=_fmt_float(float(fx["y"])),
                elevation=_fmt_float(elevation),
                angle=_fmt_float(angle),
                width=_fmt_float(width_val),
                depth=_fmt_float(depth_val),
                height=_fmt_float(height_val),
                movable="true" if kind == "hansgrohe_addstoris_abfalleimer" else "false",
            )
            hg_white_ff = _normalize_hex(fx.get("color_hex", "#F5F4F0"), prefix="FF")
            etree.SubElement(fx_el, "material", name="white", color=hg_white_ff, shininess="0.03")
            etree.SubElement(fx_el, "material", name="bone", color="FFFAF9F5", shininess="0.02")
            etree.SubElement(fx_el, "material", name="tan", color="FFC4B299", shininess="0.0")
            etree.SubElement(fx_el, "material", name="charcoal", color="FF26282B", shininess="0.06")
            return

        if kind == "designfabrik_seifenspender_beige":
            depth_val = float(fx.get("depth", 9.0))
            height_val = float(fx.get("height", 16.5))
            mkey = (kind, 0.0, 0.0, 0.0)
            if mkey not in custom_mesh_cache:
                raw_obj = (assets_models_dir / "designfabrik_seifenspender_beige.obj").read_bytes()
                custom_mesh_cache[mkey] = (bundler.register_raw(raw_obj), len(raw_obj))
            model_id, model_size = custom_mesh_cache[mkey]
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(
                    fx.get(
                        "label",
                        "Designfabrik Hamburg Glas-Seifenspender Wandmontage ohne Bohren, Beige (250 ml)",
                    )
                ),
                creator="Designfabrik Hamburg 3D (Wandmontage Beige)",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(model_size),
                x=_fmt_float(float(fx["x"])),
                y=_fmt_float(float(fx["y"])),
                elevation=_fmt_float(elevation),
                angle=_fmt_float(angle),
                width=_fmt_float(width_val),
                depth=_fmt_float(depth_val),
                height=_fmt_float(height_val),
                movable="false",
            )
            beige_ff = _normalize_hex(fx.get("color_hex", "#CEC7BA"), prefix="FF")
            etree.SubElement(fx_el, "material", name="beige_metal", color=beige_ff, shininess="0.05")
            etree.SubElement(fx_el, "material", name="beige_glass", color="FFD6D0C4", shininess="0.08")
            etree.SubElement(fx_el, "material", name="bone", color="FFF8F6F0", shininess="0.0")
            etree.SubElement(fx_el, "material", name="charcoal", color="FF2B2B2B", shininess="0.04")
            return

        if kind == "wc_abkofferung_130":
            x_w_a = float(fx.get("x_west", 625.3))
            x_e_a = float(fx.get("x_east", 728.0))
            y_f_a = float(fx.get("y_front", 906.9))
            y_b_a = float(fx.get("y_back", 951.9))
            h_a = float(fx.get("height", 130.0))
            abk_res = build_wc_abkofferung_obj(x_w_a, x_e_a, y_f_a, y_b_a, h_a)
            if abk_res is None:
                return
            raw_abk, acx, acy, a_min_z, aw_w, aw_d, aw_h = abk_res
            model_id = bundler.register_raw(raw_abk)
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(fx.get("label", "WC-Abkofferung H=130 cm mit matten senkrechten Stäbchenfliesen")),
                creator="Trockenbau & Fliesen WC 3D",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(len(raw_abk)),
                x=_fmt_float(acx),
                y=_fmt_float(acy),
                elevation=_fmt_float(a_min_z),
                angle="0.0",
                width=_fmt_float(aw_w),
                depth=_fmt_float(aw_d),
                height=_fmt_float(aw_h),
                movable="false",
            )
            etree.SubElement(fx_el, "material", name="white", color=wall_white_ff, shininess="0.0")
            etree.SubElement(fx_el, "material", name="silver", color="FFD2CEC4", shininess="0.08")
            mat_st = etree.SubElement(fx_el, "material", name="sand_stone", shininess="0.0")
            t_st, tw_st, th_st = _get_material_tex("skygres_bianco_75x15")
            etree.SubElement(
                mat_st,
                "texture",
                name="11800007 Skygres Bianco Matte Wand 7,5x15x1 cm (plans/skygres_bianco.png)",
                width=_fmt_float(tw_st),
                height=_fmt_float(th_st),
                image=t_st,
            )
            return

        if kind == "wc_tile_splashback":
            depth_val = float(fx.get("depth", 1.0))
            height_val = float(fx.get("height", 120.0))
            mkey = (kind, round(width_val, 2), round(depth_val, 2), round(height_val, 2))
            if mkey not in custom_mesh_cache:
                raw_obj = build_wc_tile_splashback_obj(width=width_val, depth=depth_val, height=height_val)
                custom_mesh_cache[mkey] = (bundler.register_raw(raw_obj), len(raw_obj))
            model_id, model_size = custom_mesh_cache[mkey]
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(fx.get("label", "Fliesenspiegel WC-Waschtisch Skygres Bianco Matte Wand 7,5×15×1 cm")),
                creator="Fliesen WC 3D (plans/skygres_bianco.png)",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(model_size),
                x=_fmt_float(float(fx["x"])),
                y=_fmt_float(float(fx["y"])),
                elevation=_fmt_float(elevation),
                angle=_fmt_float(angle),
                width=_fmt_float(width_val),
                depth=_fmt_float(depth_val),
                height=_fmt_float(height_val),
                movable="false",
            )
            etree.SubElement(fx_el, "material", name="silver", color="FFD2CEC4", shininess="0.08")
            mat_st = etree.SubElement(fx_el, "material", name="sand_stone", shininess="0.0")
            t_st, tw_st, th_st = _get_material_tex("skygres_bianco_75x15")
            etree.SubElement(
                mat_st,
                "texture",
                name="11800007 Skygres Bianco Matte Wand 7,5x15x1 cm (plans/skygres_bianco.png)",
                width=_fmt_float(tw_st),
                height=_fmt_float(th_st),
                image=t_st,
            )
            return

        if kind == "modern_wall_wc_bowl_only":
            depth_val = float(fx.get("depth", 53.0))
            height_val = float(fx.get("height", 42.5))
            mkey = (kind, 0.0, 0.0, 0.0)
            if mkey not in custom_mesh_cache:
                raw_obj = (assets_models_dir / "modern_wall_wc_bowl_only_ccby.obj").read_bytes()
                custom_mesh_cache[mkey] = (bundler.register_raw(raw_obj), len(raw_obj))
            model_id, model_size = custom_mesh_cache[mkey]
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(fx.get("label", "Modernes Wand-WC vor 130cm-Abkofferung")),
                creator="LucaPresidente (Sweet Home 3D CC-BY 3.0)",
                license="CC-BY 3.0 / Free Art License",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(model_size),
                x=_fmt_float(float(fx["x"])),
                y=_fmt_float(float(fx["y"])),
                elevation=_fmt_float(elevation),
                angle=_fmt_float(angle),
                width=_fmt_float(width_val),
                depth=_fmt_float(depth_val),
                height=_fmt_float(height_val),
                movable="false",
            )
            etree.SubElement(fx_el, "material", name="white", color="FFFFFFFF", shininess="0.65")
            return

        if kind == "wc_top_flush_plate":
            depth_val = float(fx.get("depth", 15.4))
            height_val = float(fx.get("height", 0.95))
            mkey = (kind, 0.0, 0.0, 0.0)
            if mkey not in custom_mesh_cache:
                raw_obj = (assets_models_dir / "wc_top_flush_plate.obj").read_bytes()
                custom_mesh_cache[mkey] = (bundler.register_raw(raw_obj), len(raw_obj))
            model_id, model_size = custom_mesh_cache[mkey]
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(fx.get("label", "WC-Drückerplatte / Klospülung auf Oberseite der 130cm-Abkofferung")),
                creator="Sanitär 3D (Betätigung von oben)",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(model_size),
                x=_fmt_float(float(fx["x"])),
                y=_fmt_float(float(fx["y"])),
                elevation=_fmt_float(elevation),
                angle=_fmt_float(angle),
                width=_fmt_float(width_val),
                depth=_fmt_float(depth_val),
                height=_fmt_float(height_val),
                movable="false",
            )
            etree.SubElement(fx_el, "material", name="white", color="FFF5F4F0", shininess="0.0")
            etree.SubElement(fx_el, "material", name="bone", color="FFEBE9E1", shininess="0.0")
            etree.SubElement(fx_el, "material", name="silver", color="FFD0D4DA", shininess="0.78")
            return

        if kind in ("decor_espresso_kettle", "decor_sculptural_vase", "decor_bonsai_plant"):
            obj_map = {
                "decor_espresso_kettle": "decor_espresso_kettle_ccby.obj",
                "decor_sculptural_vase": "decor_sculptural_vase_ccby.obj",
                "decor_bonsai_plant": "decor_bonsai_plant_ccby.obj",
            }
            depth_val = float(fx.get("depth", 16.0))
            height_val = float(fx.get("height", 25.0))
            mkey = (kind, 0.0, 0.0, 0.0)
            if mkey not in custom_mesh_cache:
                raw_obj = (assets_models_dir / obj_map[kind]).read_bytes()
                custom_mesh_cache[mkey] = (bundler.register_raw(raw_obj), len(raw_obj))
            model_id, model_size = custom_mesh_cache[mkey]
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(fx.get("label", kind)),
                creator="BlendSwap / Scopia / Sweet Home 3D Contributors (CC-BY 3.0)",
                license="CC-BY 3.0",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(model_size),
                x=_fmt_float(float(fx["x"])),
                y=_fmt_float(float(fx["y"])),
                elevation=_fmt_float(elevation),
                angle=_fmt_float(angle),
                width=_fmt_float(width_val),
                depth=_fmt_float(depth_val),
                height=_fmt_float(height_val),
                movable="true",
            )
            if kind == "decor_espresso_kettle":
                mat_ek = etree.SubElement(fx_el, "material", name="silver", shininess="0.54")
                t_ek, tw_ek, th_ek = _get_material_tex("brushed_steel")
                etree.SubElement(
                    mat_ek,
                    "texture",
                    name="Aluminium gebürstet (Espressokocher)",
                    width=_fmt_float(tw_ek),
                    height=_fmt_float(th_ek),
                    image=t_ek,
                )
                etree.SubElement(fx_el, "material", name="black", color="FF181A1C", shininess="0.12")
                etree.SubElement(fx_el, "material", name="charcoal", color="FF3D4146", shininess="0.40")
            elif kind == "decor_sculptural_vase":
                vase_ff = _normalize_hex(fx.get("color_hex", "#FAF7F0"), prefix="FF")
                etree.SubElement(fx_el, "material", name="white", color=vase_ff, shininess="0.0")
            else:
                etree.SubElement(fx_el, "material", name="sand_stone", color="FFD8D2C6", shininess="0.0")
                etree.SubElement(fx_el, "material", name="charcoal", color="FF3B322A", shininess="0.0")
                etree.SubElement(fx_el, "material", name="tan", color="FF7D5C3E", shininess="0.0")
                etree.SubElement(fx_el, "material", name="dkblue", color="FF4C6E46", shininess="0.0")
            return

        if kind == "modern_wall_wc":
            depth_val = float(fx.get("depth", 53.0))
            height_val = float(fx.get("height", 107.2))
            mkey = (kind, 0.0, 0.0, 0.0)
            if mkey not in custom_mesh_cache:
                raw_obj = (assets_models_dir / "modern_wall_wc_ccby.obj").read_bytes()
                custom_mesh_cache[mkey] = (bundler.register_raw(raw_obj), len(raw_obj))
            model_id, model_size = custom_mesh_cache[mkey]
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(fx.get("label", "Modernes Wand-WC mit Unterputz-Spülkasten & Drückerplatte")),
                creator="LucaPresidente (Sweet Home 3D CC-BY 3.0)",
                license="CC-BY 3.0 / Free Art License",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(model_size),
                x=_fmt_float(float(fx["x"])),
                y=_fmt_float(float(fx["y"])),
                elevation=_fmt_float(elevation),
                angle=_fmt_float(angle),
                width=_fmt_float(width_val),
                depth=_fmt_float(depth_val),
                height=_fmt_float(height_val),
                movable="false",
            )
            etree.SubElement(fx_el, "material", name="ceramic_white", color="FFFFFFFF", shininess="0.65")
            etree.SubElement(fx_el, "material", name="flush_plate_frame", color="FFF4F3EF", shininess="0.06")
            etree.SubElement(fx_el, "material", name="flush_chrome", color="FFD0D4DA", shininess="0.82")
            etree.SubElement(fx_el, "material", name="flush_button", color="FFF8F7F4", shininess="0.12")
            return

        if kind == "wc_handwashbasin_50_side":
            depth_val = float(fx.get("depth", 25.0))
            height_val = float(fx.get("height", 27.0))
            elev_val = float(fx.get("elevation", 66.0))
            mkey = (kind, 0.0, 0.0, 0.0)
            if mkey not in custom_mesh_cache:
                raw_obj = (assets_models_dir / "wc_handwashbasin_50_ccby.obj").read_bytes()
                custom_mesh_cache[mkey] = (bundler.register_raw(raw_obj), len(raw_obj))
            model_id, model_size = custom_mesh_cache[mkey]
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(fx.get("label", "Handwaschbecken 50 cm mit seitlichem Einlauf & Raumsparsiphon")),
                creator="Scopia (Sweet Home 3D CC-BY 3.0)",
                license="CC-BY 3.0",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(model_size),
                x=_fmt_float(float(fx["x"])),
                y=_fmt_float(float(fx["y"])),
                elevation=_fmt_float(elev_val),
                angle=_fmt_float(angle),
                width=_fmt_float(width_val),
                depth=_fmt_float(depth_val),
                height=_fmt_float(height_val),
                movable="false",
            )
            etree.SubElement(fx_el, "material", name="ceramic_white", color="FFFFFFFF", shininess="0.65")
            etree.SubElement(fx_el, "material", name="chrome_faucet", color="FFD4D8DE", shininess="0.86")
            etree.SubElement(fx_el, "material", name="chrome_drain", color="FFD0D4DA", shininess="0.82")
            etree.SubElement(fx_el, "material", name="chrome_siphon", color="FFC9CDD3", shininess="0.80")
            etree.SubElement(fx_el, "material", name="drain_dark", color="FF1A1C1E", shininess="0.05")
            return

        if kind == "wc_handwashbasin_50_vanity":
            depth_val = float(fx.get("depth", 25.0))
            height_val = float(fx.get("height", 55.2))
            elev_val = float(fx.get("elevation", 38.0))
            mkey = (kind, 0.0, 0.0, 0.0)
            if mkey not in custom_mesh_cache:
                raw_obj = (assets_models_dir / "wc_handwashbasin_50_vanity_ccby.obj").read_bytes()
                custom_mesh_cache[mkey] = (bundler.register_raw(raw_obj), len(raw_obj))
            model_id, model_size = custom_mesh_cache[mkey]
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(fx.get("label", "Handwaschbecken WC 50×25 cm mit weißem, mattem Unterschrank")),
                creator="Scopia (Sweet Home 3D CC-BY 3.0)",
                license="CC-BY 3.0",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(model_size),
                x=_fmt_float(float(fx["x"])),
                y=_fmt_float(float(fx["y"])),
                elevation=_fmt_float(elev_val),
                angle=_fmt_float(angle),
                width=_fmt_float(width_val),
                depth=_fmt_float(depth_val),
                height=_fmt_float(height_val),
                movable="false",
            )
            cab_ff = _normalize_hex(fx.get("cabinet_color_hex", "#F4F3EF"), prefix="FF")
            etree.SubElement(fx_el, "material", name="bone", color=cab_ff, shininess="0.0")
            etree.SubElement(fx_el, "material", name="sand_stone", color="FFC4C1B8", shininess="0.0")
            etree.SubElement(fx_el, "material", name="white", color="FFFFFFFF", shininess="0.65")
            etree.SubElement(fx_el, "material", name="silver", color="FFD4D8DE", shininess="0.86")
            etree.SubElement(fx_el, "material", name="charcoal", color="FF1A1C1E", shininess="0.05")
            return

        if kind in ("round_mirror", "round_led_mirror"):
            is_led_m = kind == "round_led_mirror"
            depth_val = float(fx.get("depth", 3.2 if is_led_m else 1.8))
            height_val = float(fx.get("height", width_val))
            elev_val = float(fx.get("elevation", 108.0 if is_led_m else 104.0))
            mkey = (kind, 0.0, 0.0, 0.0)
            if mkey not in custom_mesh_cache:
                fname_m = "round_led_mirror_60_ccby.obj" if is_led_m else "round_mirror_60_ccby.obj"
                raw_obj = (assets_models_dir / fname_m).read_bytes()
                custom_mesh_cache[mkey] = (bundler.register_raw(raw_obj), len(raw_obj))
            model_id, model_size = custom_mesh_cache[mkey]
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(fx.get("label", "Runder Spiegel Ø 60 cm mit eingebautem LED-Randlicht" if is_led_m else "Runder Spiegel Ø 60 cm")),
                creator="Sweet Home 3D Contributors (CC-BY 3.0 / Free Art License)",
                license="CC-BY 3.0 / Free Art License",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(model_size),
                x=_fmt_float(float(fx["x"])),
                y=_fmt_float(float(fx["y"])),
                elevation=_fmt_float(elev_val),
                angle=_fmt_float(angle),
                width=_fmt_float(width_val),
                depth=_fmt_float(depth_val),
                height=_fmt_float(height_val),
                movable="false",
            )
            frame_ff = _normalize_hex(fx.get("frame_color_hex", "#F4F3EF"), prefix="FF")
            etree.SubElement(fx_el, "material", name="white", color=frame_ff, shininess="0.05")
            etree.SubElement(fx_el, "material", name="led_ring", color="FFFFF9EC", shininess="0.20")
            etree.SubElement(fx_el, "material", name="black", color="FF222426", shininess="0.0")
            return

        if kind == "ticaa_hochbett_rutsche":
            depth_val = float(fx.get("depth", 212.0))
            height_val = float(fx.get("height", 114.0))
            mkey = (kind, 0.0, 0.0, 0.0)
            if mkey not in custom_mesh_cache:
                raw_obj = (assets_models_dir / "ticaa_hochbett_rutsche_ccby.obj").read_bytes()
                custom_mesh_cache[mkey] = (bundler.register_raw(raw_obj), len(raw_obj))
            model_id, model_size = custom_mesh_cache[mkey]
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(fx.get("label", "TICAA Hochbett mit Rutsche (90×200 cm, Kiefer weiß)")),
                creator="Sweet Home 3D Contributors & BlendSwap (CC-BY 3.0)",
                license="CC-BY 3.0 / Free Art License",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(model_size),
                x=_fmt_float(float(fx["x"])),
                y=_fmt_float(float(fx["y"])),
                elevation=_fmt_float(elevation),
                angle=_fmt_float(angle),
                width=_fmt_float(width_val),
                depth=_fmt_float(depth_val),
                height=_fmt_float(height_val),
                movable="true",
            )
            etree.SubElement(fx_el, "material", name="white", color="FFF5F4EF", shininess="0.0")
            etree.SubElement(fx_el, "material", name="tan", color="FFF9F8F4", shininess="0.06")
            etree.SubElement(fx_el, "material", name="silver", color="FFF6F4EE", shininess="0.0")
            etree.SubElement(fx_el, "material", name="sand_stone", color="FFF2EFE8", shininess="0.0")
            etree.SubElement(fx_el, "material", name="bone", color="FFE7E0D2", shininess="0.0")
            duvet_ff = _normalize_hex(fx.get("duvet_color_hex", "#6D8F82"), prefix="FF")
            etree.SubElement(fx_el, "material", name="dkblue", color=duvet_ff, shininess="0.0")
            return

        if kind == "ikea_trofast_93x44x91":
            depth_val = float(fx.get("depth", 44.02))
            height_val = float(fx.get("height", 90.57))
            mkey = (kind, 0.0, 0.0, 0.0)
            if mkey not in custom_mesh_cache:
                raw_obj = (assets_models_dir / "ikea_trofast_93x44x91.obj").read_bytes()
                custom_mesh_cache[mkey] = (bundler.register_raw(raw_obj), len(raw_obj))
            model_id, model_size = custom_mesh_cache[mkey]
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(
                    fx.get(
                        "label",
                        "IKEA TROFAST Aufbewahrung mit Boxen, Raumteiler Kiefer weiß gebeizt / weiß (93×44×91 cm)",
                    )
                ),
                creator="IKEA 3D (TROFAST s19612571)",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(model_size),
                x=_fmt_float(float(fx["x"])),
                y=_fmt_float(float(fx["y"])),
                elevation=_fmt_float(elevation),
                angle=_fmt_float(angle),
                width=_fmt_float(width_val),
                depth=_fmt_float(depth_val),
                height=_fmt_float(height_val),
                movable="true",
            )
            mat_tpine = etree.SubElement(fx_el, "material", name="tan", shininess="0.02")
            t_tp, tw_tp, th_tp = _get_material_tex("light_oak_wood")
            etree.SubElement(
                mat_tpine,
                "texture",
                name="Kiefer weiß gebeizt hell matt (TROFAST)",
                width=_fmt_float(tw_tp),
                height=_fmt_float(th_tp),
                image=t_tp,
            )
            etree.SubElement(fx_el, "material", name="white", color="FFF8F8F5", shininess="0.04")
            return

        if kind == "ehrenkind_hausbett_lille":
            depth_val = float(fx.get("depth", 101.5))
            height_val = float(fx.get("height", 151.0))
            mkey = (kind, 0.0, 0.0, 0.0)
            if mkey not in custom_mesh_cache:
                raw_obj = (assets_models_dir / "ehrenkind_hausbett_lille_betthimmel.obj").read_bytes()
                custom_mesh_cache[mkey] = (bundler.register_raw(raw_obj), len(raw_obj))
            model_id, model_size = custom_mesh_cache[mkey]
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(fx.get("label", "Ehrenkind Panorama-Hausbett Lille mit Betthimmel-Set (90×200 cm, Kiefer natur)")),
                creator="Ehrenkind Panorama-Hausbett Lille 3D & CC-BY Bedding",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(model_size),
                x=_fmt_float(float(fx["x"])),
                y=_fmt_float(float(fx["y"])),
                elevation=_fmt_float(elevation),
                angle=_fmt_float(angle),
                width=_fmt_float(width_val),
                depth=_fmt_float(depth_val),
                height=_fmt_float(height_val),
                movable="true",
            )
            mat_pine = etree.SubElement(fx_el, "material", name="tan", shininess="0.04")
            t_lo, tw_lo, th_lo = _get_material_tex("light_oak_wood")
            etree.SubElement(
                mat_pine,
                "texture",
                name="Massivholz Kiefer natur geschliffen (matt)",
                width=_fmt_float(tw_lo),
                height=_fmt_float(th_lo),
                image=t_lo,
            )
            etree.SubElement(fx_el, "material", name="silver", color="FFF7F5F0", shininess="0.0")
            etree.SubElement(fx_el, "material", name="bone", color="FFEFE9DD", shininess="0.0")
            etree.SubElement(fx_el, "material", name="sand_stone", color="FFD8C8BC", shininess="0.0")
            etree.SubElement(fx_el, "material", name="white", color="FFEFE7DE", shininess="0.0")
            etree.SubElement(fx_el, "material", name="bronze", color="FFC58870", shininess="0.0")
            etree.SubElement(fx_el, "material", name="navy_blue", color="FFCBB8AA", shininess="0.0")
            etree.SubElement(fx_el, "material", name="dkblue", color="FFF5F2EB", shininess="0.0")
            return

        if kind == "ikea_kura_baldachin":
            depth_val = float(fx.get("depth", 99.0))
            height_val = float(fx.get("height", 165.0))
            mkey = (kind, 0.0, 0.0, 0.0)
            if mkey not in custom_mesh_cache:
                raw_obj = (assets_models_dir / "ikea_kura_baldachin_ccby.obj").read_bytes()
                custom_mesh_cache[mkey] = (bundler.register_raw(raw_obj), len(raw_obj))
            model_id, model_size = custom_mesh_cache[mkey]
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(fx.get("label", "IKEA KURA Kinderbett mit Baldachin (90×200 cm, Kiefer/weiß)")),
                creator="BlendSwap CC-BY 3.0 & IKEA KURA 3D",
                license="CC-BY 3.0",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(model_size),
                x=_fmt_float(float(fx["x"])),
                y=_fmt_float(float(fx["y"])),
                elevation=_fmt_float(elevation),
                angle=_fmt_float(angle),
                width=_fmt_float(width_val),
                depth=_fmt_float(depth_val),
                height=_fmt_float(height_val),
                movable="true",
            )
            mat_kpine = etree.SubElement(fx_el, "material", name="tan", shininess="0.0")
            t_kp, tw_kp, th_kp = _get_material_tex("light_oak_wood")
            etree.SubElement(
                mat_kpine,
                "texture",
                name="Kiefer massiv natur matt",
                width=_fmt_float(tw_kp),
                height=_fmt_float(th_kp),
                image=t_kp,
            )
            etree.SubElement(fx_el, "material", name="white", color="FFF5F4EF", shininess="0.0")
            canopy_ff = _normalize_hex(fx.get("canopy_color_hex", "#3C7082"), prefix="FF")
            etree.SubElement(fx_el, "material", name="navy_blue", color=canopy_ff, shininess="0.0")
            etree.SubElement(fx_el, "material", name="sand_stone", color="FFD8E6EB", shininess="0.0")
            etree.SubElement(fx_el, "material", name="dkblue", color="FF2B5463", shininess="0.0")
            etree.SubElement(fx_el, "material", name="silver", color="FFF6F4EE", shininess="0.0")
            etree.SubElement(fx_el, "material", name="bone", color="FFE7E0D2", shininess="0.0")
            etree.SubElement(fx_el, "material", name="bronze", color="FF5D8392", shininess="0.0")
            return

        if kind == "durasenja_freestanding_bath":
            depth_val = float(fx.get("depth", 80.0))
            height_val = float(fx.get("height", 58.5))
            mkey = (kind, 0.0, 0.0, 0.0)
            if mkey not in custom_mesh_cache:
                raw_obj = (assets_models_dir / "durasenja_freestanding_bath_ccby.obj").read_bytes()
                custom_mesh_cache[mkey] = (bundler.register_raw(raw_obj), len(raw_obj))
            model_id, model_size = custom_mesh_cache[mkey]
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(fx.get("label", "Duravit DuraSenja Badewanne Freistehend (170×80×58,5 cm, Sanitäracryl)")),
                creator="Scopia / Duravit DuraSenja (Sweet Home 3D CC-BY 3.0)",
                license="CC-BY 3.0",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(model_size),
                x=_fmt_float(float(fx["x"])),
                y=_fmt_float(float(fx["y"])),
                elevation=_fmt_float(elevation),
                angle=_fmt_float(angle),
                width=_fmt_float(width_val),
                depth=_fmt_float(depth_val),
                height=_fmt_float(height_val),
                movable="false",
            )
            etree.SubElement(fx_el, "material", name="acrylic_white", color="FFFCFCFA", shininess="0.58")
            etree.SubElement(fx_el, "material", name="chrome_overflow_drain", color="FFD4D8DE", shininess="0.85")
            etree.SubElement(fx_el, "material", name="overflow_slot_dark", color="FF1E2023", shininess="0.05")
            return

        if kind in ("durasenja_floor_tap", "grohe_essence_4hole_bath"):
            depth_val = float(fx.get("depth", 24.0))
            height_val = float(fx.get("height", 22.0 if kind == "grohe_essence_4hole_bath" else 88.0))
            mkey = (kind, round(width_val, 2), round(depth_val, 2), round(height_val, 2))
            if mkey not in custom_mesh_cache:
                if kind == "grohe_essence_4hole_bath":
                    raw_obj = build_grohe_essence_4hole_bath_obj(width=width_val, depth=depth_val, height=height_val)
                else:
                    raw_obj = (assets_models_dir / "durasenja_floor_tap_ccby.obj").read_bytes()
                custom_mesh_cache[mkey] = (bundler.register_raw(raw_obj), len(raw_obj))
            model_id, model_size = custom_mesh_cache[mkey]
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(fx.get("label", "GROHE Essence 4-Loch-Fliesenrandkombination mit Wanneneinlauf & Stab-Handbrause (Chrom)")),
                creator="GROHE Essence 3D (Nachtrag HLS Pos. 108)",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(model_size),
                x=_fmt_float(float(fx["x"])),
                y=_fmt_float(float(fx["y"])),
                elevation=_fmt_float(elevation),
                angle=_fmt_float(angle),
                width=_fmt_float(width_val),
                depth=_fmt_float(depth_val),
                height=_fmt_float(height_val),
                movable="false",
            )
            etree.SubElement(fx_el, "material", name="silver", color="FFDCE0E6", shininess="0.90")
            etree.SubElement(fx_el, "material", name="charcoal", color="FF6E737A", shininess="0.18")
            etree.SubElement(fx_el, "material", name="black", color="FF1E2023", shininess="0.06")
            return

        if kind == "riffelglas_shower":
            depth_val = float(fx.get("depth", 100.0))
            height_val = float(fx.get("height", 210.0))
            mkey = (kind, round(width_val, 2), round(depth_val, 2), round(height_val, 2))
            if mkey not in custom_mesh_cache:
                raw_obj = build_riffelglas_shower_obj(width=width_val, depth=depth_val, height=height_val)
                custom_mesh_cache[mkey] = (bundler.register_raw(raw_obj), len(raw_obj))
            model_id, model_size = custom_mesh_cache[mkey]
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(fx.get("label", "Walk-in / Eck-Duschkabine aus Riffelglas 100×100 cm")),
                creator="Bad-Architektur 3D (Riffelglas + Sunflow GlassShader)",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(model_size),
                x=_fmt_float(float(fx["x"])),
                y=_fmt_float(float(fx["y"])),
                elevation=_fmt_float(elevation),
                angle=_fmt_float(angle),
                width=_fmt_float(width_val),
                depth=_fmt_float(depth_val),
                height=_fmt_float(height_val),
                movable="false",
            )
            etree.SubElement(fx_el, "material", name="white", color="FFF7F6F2", shininess="0.08")
            etree.SubElement(fx_el, "material", name="silver", color="FFD2D6DC", shininess="0.82")
            etree.SubElement(fx_el, "material", name="charcoal", color="FF26292D", shininess="0.12")
            mat_sw = etree.SubElement(fx_el, "material", name="sand_stone", shininess="0.0")
            t_sw, tw_sw, th_sw = _get_material_tex("greige_60x60")
            etree.SubElement(
                mat_sw,
                "texture",
                name="Wandfliese Duschkabine Greige 60x60 cm (plans/greige.jpg)",
                width=_fmt_float(tw_sw),
                height=_fmt_float(th_sw),
                image=t_sw,
            )
            mat_rg = etree.SubElement(fx_el, "material", name="riffelglas", shininess="0.45")
            t_rg, tw_rg, th_rg = _get_material_tex("riffelglas")
            etree.SubElement(
                mat_rg,
                "texture",
                name="Riffelglas vertikal (plans/riffelglas.jpg)",
                width=_fmt_float(tw_rg),
                height=_fmt_float(th_rg),
                image=t_rg,
            )
            return

        if kind == "wicker_toilet_paper_basket":
            depth_val = float(fx.get("depth", 26.0))
            height_val = float(fx.get("height", 25.0))
            mkey = (kind, 0.0, 0.0, 0.0)
            if mkey not in custom_mesh_cache:
                raw_obj = (assets_models_dir / "wicker_toilet_paper_basket.obj").read_bytes()
                custom_mesh_cache[mkey] = (bundler.register_raw(raw_obj), len(raw_obj))
            model_id, model_size = custom_mesh_cache[mkey]
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(fx.get("label", "Weidenkorb mit Klopapierrollen (neben WC-Fenster)")),
                creator="Weidengeflecht-Korb 3D mit Toilettenpapierrollen",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(model_size),
                x=_fmt_float(float(fx["x"])),
                y=_fmt_float(float(fx["y"])),
                elevation=_fmt_float(elevation),
                angle=_fmt_float(angle),
                width=_fmt_float(width_val),
                depth=_fmt_float(depth_val),
                height=_fmt_float(height_val),
                movable="true",
            )
            mat_wk = etree.SubElement(fx_el, "material", name="tan", shininess="0.03")
            t_wk, tw_wk, th_wk = _get_material_tex("wicker_weave")
            etree.SubElement(
                mat_wk,
                "texture",
                name="Weidengeflecht natur handgeflochten",
                width=_fmt_float(tw_wk),
                height=_fmt_float(th_wk),
                image=t_wk,
            )
            etree.SubElement(fx_el, "material", name="white", color="FFFAF8F3", shininess="0.0")
            etree.SubElement(fx_el, "material", name="bone", color="FFF0ECE2", shininess="0.0")
            etree.SubElement(fx_el, "material", name="bronze", color="FFB48D62", shininess="0.0")
            etree.SubElement(fx_el, "material", name="charcoal", color="FF2C2620", shininess="0.0")
            return

        if kind in ("keuco_royal_lumos_90", "sloped_led_mirror_cabinet"):
            is_sloped_led = kind == "sloped_led_mirror_cabinet"
            depth_val = float(fx.get("depth", 33.8))
            height_val = float(fx.get("height", 83.8 if is_sloped_led else 67.5))
            elev_val = float(fx.get("elevation", 120.2))
            mkey = (kind, 0.0, 0.0, 0.0)
            if mkey not in custom_mesh_cache:
                obj_name = "bad_spiegelschrank_dachschraege_led.obj" if is_sloped_led else "keuco_royal_lumos_90.obj"
                raw_obj = (assets_models_dir / obj_name).read_bytes()
                custom_mesh_cache[mkey] = (bundler.register_raw(raw_obj), len(raw_obj))
            model_id, model_size = custom_mesh_cache[mkey]
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(
                    fx.get(
                        "label",
                        "Maß-Spiegelschrank unter Dachschräge mit umlaufendem LED-Lichtrahmen"
                        if is_sloped_led
                        else "KEUCO ROYAL LUMOS 14313 Wandeinbau-Spiegelschrank 90 cm mit umlaufendem LED-Randlicht",
                    )
                ),
                creator="Maß-Dachschrägen-Spiegelschrank 3D (sweethome3d_window_mirror + umlaufender LED-Lichtrahmen)",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(model_size),
                x=_fmt_float(float(fx["x"])),
                y=_fmt_float(float(fx["y"])),
                elevation=_fmt_float(elev_val),
                angle=_fmt_float(angle),
                width=_fmt_float(width_val),
                depth=_fmt_float(depth_val),
                height=_fmt_float(height_val),
                movable="false",
            )
            etree.SubElement(fx_el, "material", name="white", color="FFF4F3EF", shininess="0.0")
            etree.SubElement(fx_el, "material", name="silver", color="FFD8DCE0", shininess="0.45")
            etree.SubElement(fx_el, "material", name="charcoal", color="FF262A2E", shininess="0.25")
            etree.SubElement(fx_el, "material", name="bone", color="FFFFF8E8", shininess="0.20")
            return

        if kind == "sloped_mirror_cabinet":
            x_front_m = float(fx.get("x_front", 1381.0))
            x_wall_m = float(fx.get("x_wall", 1400.0))
            y_north_m = float(fx.get("y_north", 747.0))
            z_bot_m = float(fx.get("elevation", 120.1))
            z_top_m = float(fx.get("z_top", 206.0))
            mc_res = build_sloped_mirror_cabinet_obj(
                x_front_m, x_wall_m, y_north_m, z_bot_m, z_top_m, roof_cfg
            )
            if mc_res is None:
                return
            raw_mc, mcx, mcy, m_min_z, mw_w, mw_d, mw_h = mc_res
            model_id = bundler.register_raw(raw_mc)
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(fx.get("label", "Spiegelschrank über Abkofferung bis in die Dachschräge")),
                creator="Schreiner-Maßspiegelschrank 3D (sweethome3d_window_mirror)",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(len(raw_mc)),
                x=_fmt_float(mcx),
                y=_fmt_float(mcy),
                elevation=_fmt_float(m_min_z),
                angle="0.0",
                width=_fmt_float(mw_w),
                depth=_fmt_float(mw_d),
                height=_fmt_float(mw_h),
                movable="false",
            )
            etree.SubElement(fx_el, "material", name="white", color="FFF4F3EF", shininess="0.0")
            etree.SubElement(fx_el, "material", name="charcoal", color="FF6E7D80", shininess="0.45")
            return

        if kind == "leda_corna_ps":
            depth_val = float(fx.get("depth", 69.0))
            height_val = float(fx.get("height", 202.0))
            mkey = (kind, round(width_val, 2), round(depth_val, 2), round(height_val, 2))
            if mkey not in custom_mesh_cache:
                raw_obj = build_leda_corna_ps_obj(width=width_val, depth=depth_val, height=height_val)
                custom_mesh_cache[mkey] = (bundler.register_raw(raw_obj), len(raw_obj))
            model_id, model_size = custom_mesh_cache[mkey]
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(fx.get("label", "LEDA Corna PS Kaminofen (Gusseisen schwarz matt)")),
                creator="LEDA (procedural)",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(model_size),
                x=_fmt_float(float(fx["x"])),
                y=_fmt_float(float(fx["y"])),
                elevation=_fmt_float(elevation),
                angle=_fmt_float(angle),
                width=_fmt_float(width_val),
                depth=_fmt_float(depth_val),
                height=_fmt_float(height_val),
                movable="false",
            )
            cast_ff = _normalize_hex(fx.get("color_hex", "#1E2022"), prefix="FF")
            etree.SubElement(fx_el, "material", name="charcoal", color=cast_ff, shininess="0.14")
            etree.SubElement(fx_el, "material", name="black", color="FF0E1012", shininess="0.08")
            etree.SubElement(fx_el, "material", name="tan", color="FFD2B488", shininess="0.04")
            etree.SubElement(fx_el, "material", name="redbrick", color="FFE65C1C", shininess="0.35")
            return

        if kind == "midyou_barstool":
            depth_val = float(fx.get("depth", 46.0))
            height_val = float(fx.get("height", 86.0))
            bs_obj_path = assets_models_dir / "barstool_island_ccby.obj"
            mkey = (f"{kind}_ccby", 0.0, 0.0, 0.0)
            if mkey not in custom_mesh_cache:
                raw_obj = (
                    bs_obj_path.read_bytes()
                    if bs_obj_path.is_file()
                    else build_midyou_barstool_obj(width=width_val, depth=depth_val, height=height_val)
                )
                custom_mesh_cache[mkey] = (bundler.register_raw(raw_obj), len(raw_obj))
            model_id, model_size = custom_mesh_cache[mkey]
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(fx.get("label", "MID.YOU Barhocker Webstoff Braun / Eisen (Online-3D-Modell)")),
                creator="Scopia (Sweet Home 3D CC-BY 3.0)",
                license="CC-BY 3.0",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(model_size),
                x=_fmt_float(float(fx["x"])),
                y=_fmt_float(float(fx["y"])),
                elevation=_fmt_float(elevation),
                angle=_fmt_float(angle),
                width=_fmt_float(width_val),
                depth=_fmt_float(depth_val),
                height=_fmt_float(height_val),
                movable="true",
            )
            fab_ff = _normalize_hex(fx.get("fabric_color_hex", "#704F3A"), prefix="FF")
            if fx.get("fabric_texture", "brown_woven_fabric") == "brown_woven_fabric":
                mat_fab = etree.SubElement(fx_el, "material", name="tan", shininess="0.0")
                t_id, tw, th = _get_material_tex("brown_woven_fabric")
                etree.SubElement(
                    mat_fab,
                    "texture",
                    name="Webstoff Braun",
                    width=_fmt_float(tw),
                    height=_fmt_float(th),
                    image=t_id,
                )
            else:
                etree.SubElement(fx_el, "material", name="tan", color=fab_ff, shininess="0.0")
            seam_ff = _normalize_hex(fx.get("seam_color_hex", "#4C3425"), prefix="FF")
            iron_ff = _normalize_hex(fx.get("frame_color_hex", "#1A1C1E"), prefix="FF")
            etree.SubElement(fx_el, "material", name="bronze", color=seam_ff, shininess="0.0")
            etree.SubElement(fx_el, "material", name="charcoal", color=iron_ff, shininess="0.18")
            etree.SubElement(fx_el, "material", name="black", color="FF121315", shininess="0.08")
            return

        if kind == "towel_radiator":
            depth_val = float(fx.get("depth", 10.5))
            height_val = float(fx.get("height", 138.0))
            elev_val = float(fx.get("elevation", 52.0))
            tr_obj_path = assets_models_dir / "bathroom_towel_radiator_ccby.obj"
            if tr_obj_path.is_file():
                mkey = (f"{kind}_ccby", 0.0, 0.0, 0.0)
                if mkey not in custom_mesh_cache:
                    raw_obj = tr_obj_path.read_bytes()
                    custom_mesh_cache[mkey] = (bundler.register_raw(raw_obj), len(raw_obj))
                model_id, model_size = custom_mesh_cache[mkey]
                fx_el = etree.SubElement(
                    parent_el,
                    "pieceOfFurniture",
                    id=str(fx["id"]),
                    level="level_dg",
                    name=str(fx.get("label", "Sprossen-Handtuchheizkörper mit Handtüchern (Online-3D-Modell)")),
                    creator="BlendSwap (Sweet Home 3D CC-BY 3.0)",
                    license="CC-BY 3.0",
                    model=model_id,
                    icon=_get_custom_icon(),
                    modelSize=str(model_size),
                    x=_fmt_float(float(fx["x"])),
                    y=_fmt_float(float(fx["y"])),
                    elevation=_fmt_float(elev_val),
                    angle=_fmt_float(angle),
                    width=_fmt_float(width_val),
                    depth=_fmt_float(depth_val),
                    height=_fmt_float(height_val),
                    movable="false",
                )
                rail_ff = _normalize_hex(fx.get("color_hex", "#F4F3EE"), prefix="FF")
                etree.SubElement(fx_el, "material", name="white", color=rail_ff, shininess="0.22")
                etree.SubElement(fx_el, "material", name="silver", color="FFCFD3D8", shininess="0.65")
                etree.SubElement(fx_el, "material", name="bone", color="FFCFC7BA", shininess="0.0")
                etree.SubElement(fx_el, "material", name="sand_stone", color="FFBFB6A8", shininess="0.0")
                return

        if kind == "kitchen_faucet_brushed_steel":
            depth_val = float(fx.get("depth", 22.0))
            height_val = float(fx.get("height", 30.0))
            kf_obj_path = assets_models_dir / "kitchen_faucet_brushed_steel_ccby.obj"
            mkey = (kind, 0.0, 0.0, 0.0)
            if mkey not in custom_mesh_cache:
                raw_obj = kf_obj_path.read_bytes()
                custom_mesh_cache[mkey] = (bundler.register_raw(raw_obj), len(raw_obj))
            model_id, model_size = custom_mesh_cache[mkey]
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(fx.get("label", "Küchenarmatur aus gebürstetem Edelstahl (Online-3D-Modell)")),
                creator="Sweet Home 3D Contributors (CC-BY 3.0 / Free Art License)",
                license="CC-BY 3.0 / Free Art License",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(model_size),
                x=_fmt_float(float(fx["x"])),
                y=_fmt_float(float(fx["y"])),
                elevation=_fmt_float(elevation),
                angle=_fmt_float(angle),
                width=_fmt_float(width_val),
                depth=_fmt_float(depth_val),
                height=_fmt_float(height_val),
                movable="false",
            )
            mat_bs = etree.SubElement(fx_el, "material", name="silver", shininess="0.46")
            t_bs, tw_bs, th_bs = _get_material_tex("brushed_steel")
            etree.SubElement(
                mat_bs,
                "texture",
                name="Gebürsteter Edelstahl",
                width=_fmt_float(tw_bs),
                height=_fmt_float(th_bs),
                image=t_bs,
            )
            return

        if kind == "gruenderzeit_wardrobe":
            depth_val = float(fx.get("depth", 62.0))
            height_val = float(fx.get("height", 212.0))
            mkey = (kind, round(width_val, 2), round(depth_val, 2), round(height_val, 2))
            if mkey not in custom_mesh_cache:
                raw_obj = build_gruenderzeit_wardrobe_obj(width=width_val, depth=depth_val, height=height_val)
                custom_mesh_cache[mkey] = (bundler.register_raw(raw_obj), len(raw_obj))
            model_id, model_size = custom_mesh_cache[mkey]
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(fx.get("label", "Antiker Gründerzeit-Kleiderschrank (152×62×212 cm, plans/schrank.jpg)")),
                creator="Gründerzeit-Bestandsmöbel 3D (plans/schrank.jpg & schrank2.jpg)",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(model_size),
                x=_fmt_float(float(fx["x"])),
                y=_fmt_float(float(fx["y"])),
                elevation=_fmt_float(elevation),
                angle=_fmt_float(angle),
                width=_fmt_float(width_val),
                depth=_fmt_float(depth_val),
                height=_fmt_float(height_val),
                movable="true",
            )
            mat_ac = etree.SubElement(fx_el, "material", name="white", shininess="0.0")
            t_ac, tw_ac, th_ac = _get_material_tex("antique_chalk_paint")
            etree.SubElement(
                mat_ac,
                "texture",
                name="Kreidefarbe Antik-Weiß patiniert (plans/schrank.jpg)",
                width=_fmt_float(tw_ac),
                height=_fmt_float(th_ac),
                image=t_ac,
            )
            etree.SubElement(fx_el, "material", name="bone", color="FFCCC6BA", shininess="0.0")
            etree.SubElement(fx_el, "material", name="sand_stone", color="FFB8B1A3", shininess="0.0")
            etree.SubElement(fx_el, "material", name="charcoal", color="FF36312B", shininess="0.22")
            return

        if kind == "loggia_bistro_marble_table":
            depth_val = float(fx.get("depth", 76.0))
            height_val = float(fx.get("height", 73.0))
            mkey = (kind, 0.0, 0.0, 0.0)
            if mkey not in custom_mesh_cache:
                raw_obj = (assets_models_dir / "loggia_bistro_marble_table_ccby.obj").read_bytes()
                custom_mesh_cache[mkey] = (bundler.register_raw(raw_obj), len(raw_obj))
            model_id, model_size = custom_mesh_cache[mkey]
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(fx.get("label", "Französischer Bistro-Marmortisch Ø 76 cm mit Messingring (Online-3D-Modell)")),
                creator="Kator Legaz (Sweet Home 3D CC-BY 3.0)",
                license="CC-BY 3.0",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(model_size),
                x=_fmt_float(float(fx["x"])),
                y=_fmt_float(float(fx["y"])),
                elevation=_fmt_float(elevation),
                angle=_fmt_float(angle),
                width=_fmt_float(width_val),
                depth=_fmt_float(depth_val),
                height=_fmt_float(height_val),
                movable="true",
            )
            mat_bm = etree.SubElement(fx_el, "material", name="sand_stone", shininess="0.16")
            t_bm, tw_bm, th_bm = _get_material_tex("dekton_rem")
            etree.SubElement(
                mat_bm,
                "texture",
                name="Marmorplatte Bistrotisch geädert",
                width=_fmt_float(tw_bm * 0.45),
                height=_fmt_float(th_bm * 0.45),
                image=t_bm,
            )
            etree.SubElement(fx_el, "material", name="bronze", color="FFCFA448", shininess="0.62")
            etree.SubElement(fx_el, "material", name="charcoal", color="FF222528", shininess="0.18")
            etree.SubElement(fx_el, "material", name="black", color="FF141618", shininess="0.08")
            return

        if kind == "loggia_bistro_chair":
            depth_val = float(fx.get("depth", 46.5))
            height_val = float(fx.get("height", 82.0))
            mkey = (kind, 0.0, 0.0, 0.0)
            if mkey not in custom_mesh_cache:
                raw_obj = (assets_models_dir / "loggia_bistro_chair_ccby.obj").read_bytes()
                custom_mesh_cache[mkey] = (bundler.register_raw(raw_obj), len(raw_obj))
            model_id, model_size = custom_mesh_cache[mkey]
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(fx.get("label", "Passender französischer Bistrostuhl (Online-3D-Modell)")),
                creator="Kator Legaz (Sweet Home 3D CC-BY 3.0)",
                license="CC-BY 3.0",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(model_size),
                x=_fmt_float(float(fx["x"])),
                y=_fmt_float(float(fx["y"])),
                elevation=_fmt_float(elevation),
                angle=_fmt_float(angle),
                width=_fmt_float(width_val),
                depth=_fmt_float(depth_val),
                height=_fmt_float(height_val),
                movable="true",
            )
            slat_ff = _normalize_hex(fx.get("slat_color_hex", "#556B58"), prefix="FF")
            etree.SubElement(fx_el, "material", name="bone", color=slat_ff, shininess="0.08")
            etree.SubElement(fx_el, "material", name="charcoal", color="FF222528", shininess="0.18")
            return

        if kind == "office_desk":
            depth_val = float(fx.get("depth", 68.0))
            height_val = float(fx.get("height", 74.0))
            mkey = (kind, 0.0, 0.0, 0.0)
            if mkey not in custom_mesh_cache:
                raw_obj = (assets_models_dir / "office_desk_ccby.obj").read_bytes()
                custom_mesh_cache[mkey] = (bundler.register_raw(raw_obj), len(raw_obj))
            model_id, model_size = custom_mesh_cache[mkey]
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(fx.get("label", "Schreibtisch Eiche / Anthrazit")),
                creator="Scopia (Sweet Home 3D CC-BY 3.0)",
                license="CC-BY 3.0",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(model_size),
                x=_fmt_float(float(fx["x"])),
                y=_fmt_float(float(fx["y"])),
                elevation=_fmt_float(elevation),
                angle=_fmt_float(angle),
                width=_fmt_float(width_val),
                depth=_fmt_float(depth_val),
                height=_fmt_float(height_val),
                movable="true",
            )
            mat_dt = etree.SubElement(fx_el, "material", name="tan", shininess="0.0")
            t_dt, tw_dt, th_dt = _get_material_tex("oak_wood")
            etree.SubElement(
                mat_dt,
                "texture",
                name="Schreibtischplatte Eiche geölt matt",
                width=_fmt_float(tw_dt),
                height=_fmt_float(th_dt),
                image=t_dt,
            )
            leg_ff = _normalize_hex(fx.get("leg_color_hex", "#222528"), prefix="FF")
            etree.SubElement(fx_el, "material", name="charcoal", color=leg_ff, shininess="0.16")
            etree.SubElement(fx_el, "material", name="white", color="FFF4F3EF", shininess="0.0")
            return

        if kind == "office_chair":
            depth_val = float(fx.get("depth", 58.0))
            height_val = float(fx.get("height", 92.0))
            mkey = (kind, 0.0, 0.0, 0.0)
            if mkey not in custom_mesh_cache:
                raw_obj = (assets_models_dir / "office_chair_ccby.obj").read_bytes()
                custom_mesh_cache[mkey] = (bundler.register_raw(raw_obj), len(raw_obj))
            model_id, model_size = custom_mesh_cache[mkey]
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(fx.get("label", "Bürodrehstuhl Anthrazit")),
                creator="Kator Legaz (Sweet Home 3D CC-BY 3.0)",
                license="CC-BY 3.0",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(model_size),
                x=_fmt_float(float(fx["x"])),
                y=_fmt_float(float(fx["y"])),
                elevation=_fmt_float(elevation),
                angle=_fmt_float(angle),
                width=_fmt_float(width_val),
                depth=_fmt_float(depth_val),
                height=_fmt_float(height_val),
                movable="true",
            )
            etree.SubElement(fx_el, "material", name="charcoal", color="FF2E3338", shininess="0.0")
            etree.SubElement(fx_el, "material", name="black", color="FF181A1C", shininess="0.08")
            etree.SubElement(fx_el, "material", name="silver", color="FFC8CDD2", shininess="0.58")
            return

        if kind == "ikea_malm_6_wickelkommode":
            depth_val = float(fx.get("depth", 77.8))
            height_val = float(fx.get("height", 91.21))
            mkey = (kind, 0.0, 0.0, 0.0)
            if mkey not in custom_mesh_cache:
                raw_obj = (assets_models_dir / "ikea_malm_6_wickelkommode.obj").read_bytes()
                custom_mesh_cache[mkey] = (bundler.register_raw(raw_obj), len(raw_obj))
            model_id, model_size = custom_mesh_cache[mkey]
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(fx.get("label", "IKEA MALM Kommode mit 6 Schubladen (160×48×78 cm) & Wickelaufsatz")),
                creator="IKEA MALM 604.035.84 (3D GLB) + Wickelaufsatz",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(model_size),
                x=_fmt_float(float(fx["x"])),
                y=_fmt_float(float(fx["y"])),
                elevation=_fmt_float(elevation),
                angle=_fmt_float(angle),
                width=_fmt_float(width_val),
                depth=_fmt_float(depth_val),
                height=_fmt_float(height_val),
                movable="true",
            )
            white_ff = _normalize_hex(fx.get("color_hex", "#F4F3EF"), prefix="FF")
            etree.SubElement(fx_el, "material", name="white", color=white_ff, shininess="0.04")
            etree.SubElement(fx_el, "material", name="bone", color="FFEBE5D8", shininess="0.02")
            etree.SubElement(fx_el, "material", name="tan", color="FFC49A68", shininess="0.04")
            etree.SubElement(fx_el, "material", name="silver", color="FFC8CDD2", shininess="0.48")
            return

        if kind == "small_bookshelf":
            depth_val = float(fx.get("depth", 32.0))
            height_val = float(fx.get("height", 108.0))
            mkey = (kind, 0.0, 0.0, 0.0)
            if mkey not in custom_mesh_cache:
                raw_obj = (assets_models_dir / "small_bookshelf_ccby.obj").read_bytes()
                custom_mesh_cache[mkey] = (bundler.register_raw(raw_obj), len(raw_obj))
            model_id, model_size = custom_mesh_cache[mkey]
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(fx.get("label", "Kleines Bücherregal Eiche")),
                creator="Sweet Home 3D Contributors (CC-BY 3.0 / Free Art License)",
                license="CC-BY 3.0 / Free Art License",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(model_size),
                x=_fmt_float(float(fx["x"])),
                y=_fmt_float(float(fx["y"])),
                elevation=_fmt_float(elevation),
                angle=_fmt_float(angle),
                width=_fmt_float(width_val),
                depth=_fmt_float(depth_val),
                height=_fmt_float(height_val),
                movable="true",
            )
            mat_sh = etree.SubElement(fx_el, "material", name="tan", shininess="0.0")
            t_sh, tw_sh, th_sh = _get_material_tex("light_oak_wood" if fx.get("wood_texture") == "light_oak_wood" else "oak_wood")
            etree.SubElement(
                mat_sh,
                "texture",
                name="Kleines Regal Eiche geölt matt",
                width=_fmt_float(tw_sh),
                height=_fmt_float(th_sh),
                image=t_sh,
            )
            etree.SubElement(fx_el, "material", name="dkblue", color="FF264E5C", shininess="0.0")
            etree.SubElement(fx_el, "material", name="bone", color="FFEAE3D5", shininess="0.0")
            etree.SubElement(fx_el, "material", name="bronze", color="FFB67D43", shininess="0.0")
            etree.SubElement(fx_el, "material", name="redbrick", color="FF9E4735", shininess="0.0")
            return

        if kind == "builtin_bookcase":
            depth_val = float(fx.get("depth", 61.0))
            height_val = float(fx.get("height", 265.0))
            shelf_top_val = float(fx.get("shelf_top_cm", 230.0))
            mkey = (f"{kind}_{round(shelf_top_val, 1)}", round(width_val, 2), round(depth_val, 2), round(height_val, 2))
            if mkey not in custom_mesh_cache:
                raw_obj = build_builtin_bookcase_obj(
                    width=width_val,
                    depth=depth_val,
                    height=height_val,
                    shelf_top=shelf_top_val,
                )
                custom_mesh_cache[mkey] = (bundler.register_raw(raw_obj), len(raw_obj))
            model_id, model_size = custom_mesh_cache[mkey]
            fx_el = etree.SubElement(
                parent_el,
                "pieceOfFurniture",
                id=str(fx["id"]),
                level="level_dg",
                name=str(fx.get("label", "Einbau-Bücherregal weiß stumpfmatt mit Deckenklappen")),
                creator="Schreiner-Einbau 3D (procedural)",
                model=model_id,
                icon=_get_custom_icon(),
                modelSize=str(model_size),
                x=_fmt_float(float(fx["x"])),
                y=_fmt_float(float(fx["y"])),
                elevation=_fmt_float(elevation),
                angle=_fmt_float(angle),
                width=_fmt_float(width_val),
                depth=_fmt_float(depth_val),
                height=_fmt_float(height_val),
                movable="true",
            )
            white_ff = _normalize_hex(fx.get("color_hex", "#F4F3EF"), prefix="FF")
            shine_str = _fmt_float(float(fx.get("shininess", 0.0)))
            # Dead-matte white ('weiß stumpfmatt') carcass, shelves & handleless top flaps
            etree.SubElement(fx_el, "material", name="white", color=white_ff, shininess=shine_str)
            etree.SubElement(fx_el, "material", name="silver", color="FFBDBBB3", shininess="0.0")
            # Curated book spine & page block colors
            etree.SubElement(fx_el, "material", name="bone", color="FFEBE4D6", shininess="0.04")
            etree.SubElement(fx_el, "material", name="navy_blue", color="FF1E3A52", shininess="0.08")
            etree.SubElement(fx_el, "material", name="dkblue", color="FF174B56", shininess="0.08")
            etree.SubElement(fx_el, "material", name="tan", color="FFB68A56", shininess="0.08")
            etree.SubElement(fx_el, "material", name="redbrick", color="FF9C4634", shininess="0.08")
            etree.SubElement(fx_el, "material", name="charcoal", color="FF2C3035", shininess="0.08")
            etree.SubElement(fx_el, "material", name="bronze", color="FF786248", shininess="0.08")
            return

        tpl = FIXTURE_TEMPLATES.get(kind, FIXTURE_TEMPLATES["radiator"])
        icon_id, model_id, model_size = bundler.register(tpl.resource_stem)
        height_val = float(fx.get("height", tpl.default_height))
        elev_val = float(fx.get("elevation", tpl.default_elevation))
        attrs = {
            "id": str(fx["id"]),
            "level": "level_dg",
            "catalogId": tpl.catalog_id,
            "name": str(fx.get("label", tpl.name)),
            "creator": "eTeks",
            "license": "GNU GPL / CC-BY",
            "model": model_id,
            "icon": icon_id,
            "modelSize": str(model_size),
            "x": _fmt_float(float(fx["x"])),
            "y": _fmt_float(float(fx["y"])),
            "elevation": _fmt_float(elev_val),
            "angle": _fmt_float(angle),
            "width": _fmt_float(width_val),
            "depth": _fmt_float(float(fx.get("depth", tpl.default_depth))),
            "height": _fmt_float(height_val),
            "movable": "true" if tpl.movable else "false",
        }
        if tpl.model_rotation:
            attrs["modelRotation"] = tpl.model_rotation
        fx_el = etree.SubElement(parent_el, "pieceOfFurniture", **attrs)
        if tpl.paintable_materials:
            fx_color_ff = _normalize_hex(fx.get("color_hex", door_default_hex), prefix="FF")
            for mat_name in tpl.paintable_materials:
                etree.SubElement(fx_el, "material", name=mat_name, color=fx_color_ff, shininess=door_shininess)

    for fx in plan.get("fixtures", []):
        _emit_furniture_item(home, fx)

    for grp in plan.get("furniture_groups", []):
        grp_items = grp.get("items", [])
        if not grp_items:
            continue
        grp_el = etree.SubElement(
            home,
            "furnitureGroup",
            id=str(grp["id"]),
            level="level_dg",
            name=str(grp.get("name", grp["id"])),
            movable="true",
        )
        for item in grp_items:
            _emit_furniture_item(grp_el, item)

    room_lookup: dict[str, dict[str, Any]] = {str(r.get("name", "")): r for r in plan.get("rooms", [])}
    dff_lookup: dict[str, dict[str, Any]] = {str(rw.get("id", "")): rw for rw in plan.get("roof_windows", [])}

    def _emit_light_item(parent_el: etree._Element, lt: dict[str, Any]) -> None:
        kind = str(lt.get("kind", "light_downlight_rd"))
        mount = str(lt.get("mount", "ceiling_recessed")).lower()
        r_obj = room_lookup.get(str(lt.get("room", "")))
        angle = math.radians(float(lt.get("angle_deg", 0.0)))
        power_val = float(lt.get("power", 0.0))

        if kind == "light_dff_reveal_led" or mount == "dff_reveal":
            rw_item = dff_lookup.get(str(lt.get("dff_id", "")))
            if rw_item is None:
                return
            dff_mesh = build_dff_reveal_led_obj(rw_item, roof_cfg)
            if dff_mesh is None:
                return
            raw_obj, lcx, lcy, l_min_z, lw, ld, lh, light_sources = dff_mesh
            mid_id = bundler.register_raw(raw_obj)
            msize = len(raw_obj)
            x_pos, y_pos, elev_val = lcx, lcy, l_min_z
            width_val, depth_val, height_val = lw, ld, lh
            angle = 0.0
        elif kind == "light_sloped_bapi" or mount == "sloped_beam":
            xw = float(lt["x"])
            ys = float(lt["y_start"])
            ye = float(lt["y_end"])
            w_val = float(lt.get("width", 4.5))
            sloped_mesh = build_sloped_beam_bapi_obj(xw, ys, ye, w_val, roof_cfg)
            if sloped_mesh is None:
                return
            raw_obj, lcx, lcy, l_min_z, lw, ld, lh = sloped_mesh
            mid_id = bundler.register_raw(raw_obj)
            msize = len(raw_obj)
            x_pos, y_pos, elev_val = lcx, lcy, l_min_z
            width_val, depth_val, height_val = lw, ld, lh
            light_sources = [(0.5, 0.5, 0.005)]
        else:
            x_pos = float(lt["x"])
            y_pos = float(lt["y"])
            width_val = float(lt.get("width", 8.4))
            depth_val = float(lt.get("depth", width_val))
            z_ceil = eval_ceiling_height_at(x_pos, y_pos, r_obj, roof_cfg, dormer_list)
            n_sp = int(lt.get("n_spots", 3))
            tilt_deg = float(lt.get("tilt_deg", 0.0))

            if mount == "ceiling_recessed":
                # All ceiling & Gaube spots sit recessed ABOVE z_ceil (flush with the ceiling plane via coplanar
                # ceiling aperture cutouts in build_room_ceiling_obj — 0.00 mm protrusion below the ceiling!).
                if tilt_deg > 0.5:
                    height_val = 4.6 if width_val < 6.0 else 4.8
                    depth_val = max(depth_val, height_val)
                    width_val = max(width_val, height_val) if kind == "light_dot28" else width_val
                    elev_val = float(lt.get("elevation", z_ceil + 0.04))
                    t_rad = math.radians(tilt_deg)
                    y_top_t = min(height_val - (0.55 if kind == "light_dot28" else 0.75), 4.00)
                    s_lt_t = 1.45
                    ly_t = y_top_t - s_lt_t * math.cos(t_rad)
                    lz_t = -0.45 + s_lt_t * math.sin(t_rad)
                    light_sources = [
                        (
                            0.5,
                            max(0.05, min(0.95, 0.5 + lz_t / depth_val)),
                            max(0.05, min(0.95, ly_t / height_val)),
                        )
                    ]
                else:
                    # 4.2 cm open-bottom directional baffle tube recessed flush above z_ceil
                    height_val = 4.2
                    elev_val = float(lt.get("elevation", z_ceil + 0.34))
                    light_sources = [(0.5, 0.5, (height_val - 1.50) / height_val)]
            elif kind == "light_track_st6":
                height_val = float(lt.get("height", 12.5))
                elev_val = float(lt.get("elevation", z_ceil - height_val))
                cnt = max(2, n_sp)
                light_sources = [((k + 0.5) / cnt, 0.5, min(0.65, 2.5 / height_val)) for k in range(cnt)]
            elif kind == "light_spot_magnetic":
                height_val = float(lt.get("height", 11.5))
                elev_val = float(lt.get("elevation", z_ceil - height_val))
                s_lt = min(6.8 * 0.38, 0.55 + 1.85)
                ly_m = (height_val - 3.6) - s_lt * math.cos(math.radians(35.0))
                lz_m = -1.0 + s_lt * math.sin(math.radians(35.0))
                light_sources = [
                    (0.5, max(0.05, min(0.95, 0.5 + lz_m / depth_val)), max(0.05, min(0.95, ly_m / height_val)))
                ]
            elif kind == "light_shelf_uplight":
                height_val = float(lt.get("height", 1.4))
                elev_val = float(lt.get("elevation", 147.2))
                light_sources = [(0.5, 0.14, 0.58), (0.5, 0.86, 0.58)]
            elif kind == "light_kitchen_shelf_led":
                height_val = float(lt.get("height", 1.15))
                elev_val = float(lt.get("elevation", 144.0))
                light_sources = [((k + 0.5) / 10, 0.5, 0.35) for k in range(10)]
            elif mount == "cove_recessed" or kind == "light_voute_brass":
                depth_val = float(lt.get("depth", 8.2))
                height_val = float(lt.get("height", 6.2))
                elev_val = float(lt.get("elevation", z_ceil))
                n_pts = max(8, int(round(width_val / 36.0)))
                ls_y_voute = max(0.05, min(0.95, 0.5 + 0.42 / depth_val))
                ls_z_voute = max(0.05, min(0.95, 1.55 / height_val))
                light_sources = [((k + 0.5) / n_pts, ls_y_voute, ls_z_voute) for k in range(n_pts)]
            elif mount == "ceiling_surface":
                height_val = float(lt.get("height", 12.0))
                elev_val = float(lt.get("elevation", z_ceil - height_val))
                if kind == "light_linear_bapi" and width_val >= 150.0:
                    light_sources = [(frac, 0.5, 0.01) for frac in (0.125, 0.375, 0.625, 0.875)]
                else:
                    light_sources = [(0.5, 0.5, 0.01)]
            elif mount == "ceiling_pendant":
                bot_elev = float(lt.get("bottom_elevation", 170.0))
                height_val = max(25.0, z_ceil - bot_elev)
                elev_val = bot_elev
                if kind == "light_pendant_maze":
                    light_sources = [(0.38, 0.38, 0.005), (0.62, 0.62, 0.005)]
                elif kind == "light_pendant_island":
                    light_sources = [(0.5, 0.5, max(0.003, min(0.04, 1.0 / height_val)))]
                else:
                    light_sources = [(0.5, 0.5, 0.005)]
            elif kind == "light_wall_viqu":
                height_val = max(4.2, float(lt.get("height", 4.2)))
                elev_val = float(lt.get("elevation", 218.0))
                light_sources = [(0.5, 0.55, 2.45 / height_val)]
            elif kind == "light_wall_mirror":
                height_val = float(lt.get("height", 4.5))
                elev_val = float(lt.get("elevation", 172.0))
                # Two forward-offset opal-bar emitters clear of the mirror frame below for even basin & room illumination
                light_sources = [(0.24, 0.92, 0.22), (0.76, 0.92, 0.22)]
            elif kind == "light_mirror_cabinet_rim":
                height_val = float(lt.get("height", 67.5))
                depth_val = max(4.0, float(lt.get("depth", 4.0)))
                elev_val = float(lt.get("elevation", 120.2))
                # Forward-offset perimeter + washbasin light sources completely proud of mirror doors
                light_sources = [
                    (0.04, 0.92, 0.30),
                    (0.04, 0.92, 0.78),
                    (0.50, 0.92, 0.96),
                    (0.96, 0.92, 0.78),
                    (0.96, 0.92, 0.30),
                    (0.50, 0.85, 0.04),
                ]
            elif kind == "light_round_mirror_rim":
                # Expand light bounding box in front of & around the D=60 cm mirror (68 x 8.0 x 68 cm, rear flush with wall)
                # so all 8 full-flux SphereLights sit 100% outside the mirror mesh (both radially for the 360-deg wall halo
                # and forward for bright facial & washbasin illumination)!
                orig_d = depth_val
                width_val = width_val + 8.0      # 68.0 cm (-34..+34)
                height_val = float(lt.get("height", 60.0)) + 8.0  # 68.0 cm
                depth_val = orig_d + 4.8         # 8.0 cm (rear stays at wall, front extends +8.0 cm into room)
                elev_val = float(lt.get("elevation", 108.0)) - 4.0
                # Shift center +2.4 cm forward along local +Z = (-sin(angle), +cos(angle)) so rear plane stays on wall
                x_pos = x_pos - math.sin(angle) * 2.4
                y_pos = y_pos + math.cos(angle) * 2.4
                light_sources = []
                for k_r in range(8):
                    a_r = 2.0 * math.pi * k_r / 8.0
                    if k_r % 2 == 0:
                        # 4 outer perimeter wall-halo emitters (R=32.2 cm -> 32.2/68=0.474, 2.0 cm off wall -> y=0.25)
                        rr = 32.2 / width_val
                        yy = 0.25
                    else:
                        # 4 front rim emitters (R=28.5 cm -> 28.5/68=0.419, 6.2 cm off wall / 3.0 cm proud of mirror -> y=0.78)
                        rr = 28.5 / width_val
                        yy = 0.78
                    light_sources.append((0.5 + rr * math.cos(a_r), yy, 0.5 + rr * math.sin(a_r)))
            else:
                height_val = float(lt.get("height", 10.0))
                elev_val = float(lt.get("elevation", 180.0))
                if kind == "light_library_maos":
                    light_sources = [(0.5, 0.92, 0.55)]
                elif kind == "light_linear_bapi" and width_val >= 150.0:
                    light_sources = [(frac, 0.78, 0.01) for frac in (0.15, 0.50, 0.85)]
                else:
                    light_sources = [(0.5, 0.78, 0.01)]

            assets_dir_lt = Path(__file__).resolve().parent / "assets" / "models"
            pendant_ccby_path = assets_dir_lt / "island_pendant_slim_black_ccby.obj"
            round_led_ring_path = assets_dir_lt / "round_led_mirror_60_light_ring.obj"
            if kind in ("light_round_mirror_rim", "light_mirror_cabinet_rim"):
                # Tiny 0.1 cm transparent glass anchor so perimeter light emitters are 100% unoccluded!
                tkey = ("transparent_light_proxy_anchor", 0.0, 0.0, 0.0)
                if tkey not in custom_mesh_cache:
                    raw_tp = (
                        b"# Transparent light proxy\n"
                        b"v -0.5 0.0 -0.5\nv -0.499 0.001 -0.5\nv -0.5 0.0 -0.499\n"
                        b"v 0.5 1.0 0.5\nv 0.499 0.999 0.5\nv 0.5 1.0 0.499\n"
                        b"g sweethome3d_window_pane\nusemtl glasstransparent\n"
                        b"f 1 2 3\nf 4 5 6\n"
                    )
                    custom_mesh_cache[tkey] = (bundler.register_raw(raw_tp), len(raw_tp))
                mid_id, msize = custom_mesh_cache[tkey]
            elif kind == "light_pendant_island" and pendant_ccby_path.is_file():
                mkey = ("island_pendant_slim_black_ccby", round(width_val, 2), round(depth_val, 2), round(height_val, 2))
                if mkey not in custom_mesh_cache:
                    raw_obj = adapt_slim_black_pendant_obj(pendant_ccby_path.read_bytes(), height_val)
                    custom_mesh_cache[mkey] = (bundler.register_raw(raw_obj), len(raw_obj))
                mid_id, msize = custom_mesh_cache[mkey]
            else:
                mkey = (f"{kind}_{n_sp}_{round(tilt_deg, 1)}", round(width_val, 2), round(depth_val, 2), round(height_val, 2))
                if mkey not in custom_mesh_cache:
                    raw_obj = build_luminaire_obj(
                        kind=kind,
                        width=width_val,
                        depth=depth_val,
                        height=height_val,
                        n_spots=n_sp,
                        tilt_deg=tilt_deg,
                    )
                    custom_mesh_cache[mkey] = (bundler.register_raw(raw_obj), len(raw_obj))
                mid_id, msize = custom_mesh_cache[mkey]

            if kind in (
                "light_dot28",
                "light_downlight_rd",
                "light_downlight_sq",
                "light_spot_magnetic",
                "light_wall_viqu",
                "light_voute_brass",
                "light_shelf_uplight",
            ):
                skey = (f"shield_{kind}_{round(tilt_deg, 1)}", round(width_val, 2), round(depth_val, 2), round(height_val, 2))
                if skey not in custom_mesh_cache:
                    s_raw = build_spotlight_shield_obj(
                        kind=kind,
                        width=width_val,
                        depth=depth_val,
                        height=height_val,
                        tilt_deg=tilt_deg,
                    )
                    custom_mesh_cache[skey] = (bundler.register_raw(s_raw), len(s_raw))
                s_mid, s_size = custom_mesh_cache[skey]
                sh_el = etree.SubElement(
                    home,
                    "pieceOfFurniture",
                    id=f"shield_{lt['id']}",
                    level="level_ceilings",
                    name=f"Reflektortubus {lt.get('code', lt['id'])}",
                    creator="MWL Optik-Tubus",
                    model=s_mid,
                    icon=_get_custom_icon(),
                    modelSize=str(s_size),
                    x=_fmt_float(x_pos),
                    y=_fmt_float(y_pos),
                    elevation=_fmt_float(elev_val - roof_lvl_elev),
                    angle=_fmt_float(angle),
                    width=_fmt_float(width_val),
                    depth=_fmt_float(depth_val),
                    height=_fmt_float(height_val),
                    movable="false",
                )
                etree.SubElement(sh_el, "material", name="white", color=ceil_white_ff, shininess="0.0")
                etree.SubElement(sh_el, "material", name="black", color="FF0C0E10", shininess="0.0")
                etree.SubElement(sh_el, "material", name="bone", color="FFFFF7E4", shininess="0.05")

        l_el = etree.SubElement(
            parent_el,
            "light",
            id=str(lt["id"]),
            level="level_dg",
            name=str(lt.get("label", lt.get("code", lt["id"]))),
            creator="Markus Widmann Licht (MWL)",
            description=str(lt.get("product_type", kind)),
            model=mid_id,
            icon=_get_custom_icon(),
            modelSize=str(msize),
            x=_fmt_float(x_pos),
            y=_fmt_float(y_pos),
            elevation=_fmt_float(elev_val),
            angle=_fmt_float(angle),
            width=_fmt_float(width_val),
            depth=_fmt_float(depth_val),
            height=_fmt_float(height_val),
            power=_fmt_float(power_val),
            movable="true",
        )
        # Child order per SweetHome3D.dtd: (lightSource*, lightSourceMaterial*, property*, textStyle?, texture?, material*, transformation*)
        # For directional baffle spotlights, explicit diameter="0.20" shrinks PhotoRenderer's SphereLight radius from the
        # 1.55 cm default down to ~0.4-0.8 cm so the entire emitting sphere stays 100% inside the opaque reflector tube!
        light_color = _normalize_hex(lt.get("light_color_hex", "#FAF3E4"), prefix="00")
        spot_diam_map = {
            "light_dot28": "0.24",
            "light_downlight_rd": "0.20",
            "light_downlight_sq": "0.20",
            "light_spot_magnetic": "0.10",
            "light_wall_viqu": "0.056",
            "light_pendant_island": "0.12",
            "light_shelf_uplight": "0.05",
            "light_round_mirror_rim": "0.045",
            "light_mirror_cabinet_rim": "0.040",
        }
        spot_diam = spot_diam_map.get(kind)
        if kind == "light_voute_brass":
            # Sweet Home 3D scales <lightSource diameter> by piece width; 0.32 / width gives an exact 0.32 cm (R=0.16 cm) sphere
            # tucked completely above the opaque horizontal cove baffle so 100% of rays exit sideways toward the North wall!
            spot_diam = _fmt_float(0.32 / max(width_val, 1.0))
        for ls_x, ls_y, ls_z in light_sources:
            ls_attrs = {
                "x": _fmt_float(ls_x),
                "y": _fmt_float(ls_y),
                "z": _fmt_float(ls_z),
                "color": light_color,
            }
            if spot_diam is not None:
                ls_attrs["diameter"] = spot_diam
            etree.SubElement(l_el, "lightSource", **ls_attrs)
        if lt.get("code"):
            etree.SubElement(l_el, "property", name="MWLPosition", value=str(lt["code"]))
        if lt.get("product_type"):
            etree.SubElement(l_el, "property", name="Leuchtentyp", value=str(lt["product_type"]))

        # Hardware & diffuser materials (shininess="0.0" on black anti-glare baffle interior)
        shade_charcoal_ff = "FF141618" if kind == "light_pendant_island" else "FF1E2023"
        shade_shine = "0.10" if kind == "light_pendant_island" else "0.15"
        etree.SubElement(l_el, "material", name="white", color="FFF5F4F0", shininess="0.0")
        etree.SubElement(l_el, "material", name="led_ring", color="FFFFF9EC", shininess="0.25")
        etree.SubElement(l_el, "material", name="bone", color="FFFFF7E4", shininess="0.15")
        etree.SubElement(l_el, "material", name="charcoal", color=shade_charcoal_ff, shininess=shade_shine)
        etree.SubElement(l_el, "material", name="black", color="FF0C0E10", shininess="0.0")
        etree.SubElement(l_el, "material", name="silver", color="FFD2D5DA", shininess="0.55")
        etree.SubElement(l_el, "material", name="bronze", color="FFD4AA46", shininess="0.62")

        # Simulated ceiling-reflection diffuse bounce light ('Indirektes Decken-Streulicht') for shielded indirect
        # Vi-QU door uplights: PhotoRenderer.Quality.LOW traces 0 diffuse GI bounces, so without this secondary
        # ceiling-patch radiator the 1,527 lm upward wash onto the matte RAL-9016 ceiling would not illuminate the room.
        if kind == "light_wall_viqu" and power_val > 0.01:
            # Step 26 cm forward into the room (+Z_local = (-sin(angle), +cos(angle))) beneath the lit ceiling patch
            bx = x_pos - math.sin(angle) * 26.0
            by = y_pos + math.cos(angle) * 26.0
            bz_ceil = eval_ceiling_height_at(bx, by, r_obj, roof_cfg, dormer_list)
            default_bf = 0.65 if (bz_ceil - elev_val) <= 125.0 else 0.0
            bounce_factor = float(lt.get("ceiling_bounce_factor", default_bf))
            if bounce_factor > 0.01:
                b_icon_id, b_model_id, b_model_size = bundler.register("lightSource")
                bz_world = max(elev_val + 9.0, min(bz_ceil - 12.0, elev_val + 95.0))
                b_el = etree.SubElement(
                    home,
                    "light",
                    id=f"bounce_{lt['id']}",
                    level="level_ceilings",
                    catalogId="eTeks#lightSource",
                    name=f"Indirekte Deckenreflexion {lt.get('code', lt['id'])}",
                    creator="Physikalisches Decken-Streulicht (RAL 9016)",
                    model=b_model_id,
                    icon=b_icon_id,
                    modelSize=str(b_model_size),
                    x=_fmt_float(bx),
                    y=_fmt_float(by),
                    elevation=_fmt_float(bz_world - roof_lvl_elev),
                    width="24.0",
                    depth="24.0",
                    height="24.0",
                    power=_fmt_float(power_val * bounce_factor),
                    movable="false",
                )
                etree.SubElement(b_el, "lightSource", x="0.5", y="0.5", z="0.5", color=light_color, diameter="0.65")

    for lt in plan.get("lights", []):
        _emit_light_item(home, lt)

    for lgrp in plan.get("lighting_groups", []):
        litems = lgrp.get("items", [])
        if not litems:
            continue
        lgrp_el = etree.SubElement(
            home,
            "furnitureGroup",
            id=str(lgrp["id"]),
            level="level_dg",
            name=str(lgrp.get("name", lgrp["id"])),
            movable="true",
        )
        for litem in litems:
            _emit_light_item(lgrp_el, litem)

    # 6. wall* (painted white RAL 9016 + sloped height / heightAtEnd)
    connections = compute_wall_connections(walls)
    for w in walls:
        wid = str(w["id"])
        w_attrs: dict[str, str] = {"id": wid, "level": "level_dg"}
        if (wid, "start") in connections:
            w_attrs["wallAtStart"] = connections[(wid, "start")]
        if (wid, "end") in connections:
            w_attrs["wallAtEnd"] = connections[(wid, "end")]
        h_start = float(w.get("height", wall_height))
        h_end = float(w.get("height_at_end", h_start))
        w_attrs.update(
            {
                "xStart": _fmt_float(float(w["x_start"])),
                "yStart": _fmt_float(float(w["y_start"])),
                "xEnd": _fmt_float(float(w["x_end"])),
                "yEnd": _fmt_float(float(w["y_end"])),
                "height": _fmt_float(h_start),
                "thickness": _fmt_float(float(w["thickness"])),
                "pattern": "hatchUp",
                "topColor": wall_color_00,
                "leftSideColor": wall_color_00,
                "leftSideShininess": wall_shininess,
                "rightSideColor": wall_color_00,
                "rightSideShininess": wall_shininess,
            }
        )
        if abs(h_end - h_start) > 0.05:
            w_attrs["heightAtEnd"] = _fmt_float(h_end)
        etree.SubElement(home, "wall", **w_attrs)

    # 7. room* (with Parkett Fischgrät mit Fries Eiche massiv texture + sloped/flat/open ceiling)
    default_label_offsets: dict[str, tuple[float, float]] = (
        {
            "Bad": (25.0, -20.0),
            "WC": (0.0, -35.0),
            "Flur": (0.0, -12.0),
            "Wohnen / Essen / Kochen": (-95.0, -85.0),
        }
        if is_north_qg
        else {
            "Bad": (-25.0, 20.0),
            "WC": (0.0, 35.0),
            "Flur": (0.0, 12.0),
            "Wohnen / Essen / Kochen": (95.0, 85.0),
        }
    )
    terrace_tex_cache: tuple[str, float, float] | None = None
    tile_tex_cache: tuple[str, float, float] | None = None
    chicco_tex_cache: tuple[str, float, float] | None = None

    for r in plan.get("rooms", []):
        rname = str(r["name"])
        dx_lbl, dy_lbl = default_label_offsets.get(rname, (0.0, 0.0))
        nx_off = float(r.get("name_x_offset", dx_lbl))
        ny_off = float(r.get("name_y_offset", dy_lbl - 14.0))
        ax_off = float(r.get("area_x_offset", dx_lbl))
        ay_off = float(r.get("area_y_offset", dy_lbl + 14.0))

        room_el = etree.SubElement(
            home,
            "room",
            id=str(r["id"]),
            level="level_dg",
            name=rname,
            nameXOffset=_fmt_float(nx_off),
            nameYOffset=_fmt_float(ny_off),
            areaVisible="true",
            areaXOffset=_fmt_float(ax_off),
            areaYOffset=_fmt_float(ay_off),
            floorVisible="true",
            floorShininess=floor_shininess,
            ceilingVisible="false",
            ceilingColor=ceil_color_00,
            ceilingShininess=ceil_shininess,
            ceilingFlat="true",
        )
        # Child order per SweetHome3D.dtd: (property*, textStyle?, textStyle?, texture?, texture?, point+)
        etree.SubElement(room_el, "textStyle", attribute="nameStyle", fontSize="22.0", bold="true")
        etree.SubElement(room_el, "textStyle", attribute="areaStyle", fontSize="16.0")

        fmat = str(r.get("floor_material", "Parkett Fischgrät mit Fries, Eiche massiv")).lower()
        pts = r["points"]
        if "holzrost" in fmat:
            if terrace_tex_cache is None:
                png_b, tw, th = generate_terrace_wood_deck_png()
                terrace_tex_cache = (bundler.register_raw(png_b), tw, th)
            img_id, tw, th = terrace_tex_cache
            etree.SubElement(
                room_el,
                "texture",
                attribute="floorTexture",
                name="Holzrost Dachterrasse",
                width=_fmt_float(tw),
                height=_fmt_float(th),
                fittingArea="false",
                image=img_id,
            )
        elif "chicco" in fmat or "greige" in fmat:
            if chicco_tex_cache is None:
                png_b, tw, th = generate_chicco_greige_tile_png(
                    grid_cm=2.0 * wet_tile_cm,
                    single_tile_cm=wet_tile_cm,
                )
                chicco_tex_cache = (bundler.register_raw(png_b), tw, th)
            img_id, tw, th = chicco_tex_cache
            etree.SubElement(
                room_el,
                "texture",
                attribute="floorTexture",
                name="Bodenfliese Greige 30x30 cm (plans/greige.jpg)",
                width=_fmt_float(tw),
                height=_fmt_float(th),
                fittingArea="false",
                image=img_id,
            )
        elif "fliese" in fmat:
            if tile_tex_cache is None:
                png_b, tw, th = generate_ceramic_tile_png()
                tile_tex_cache = (bundler.register_raw(png_b), tw, th)
            img_id, tw, th = tile_tex_cache
            etree.SubElement(
                room_el,
                "texture",
                attribute="floorTexture",
                name="Feinsteinzeug Fliese",
                width=_fmt_float(tw),
                height=_fmt_float(th),
                fittingArea="false",
                image=img_id,
            )
        else:
            hb_key = (
                tuple((round(float(p[0]), 2), round(float(p[1]), 2)) for p in pts),
                round(stave_w, 2),
                round(stave_l, 2),
                round(fries_w, 2),
                round(inlay_w, 2),
                bool(hb_rot_90),
            )
            if hb_key not in _HERRINGBONE_PNG_CACHE:
                _HERRINGBONE_PNG_CACHE[hb_key] = generate_herringbone_oak_with_fries_png(
                    points=pts,
                    stave_w_cm=stave_w,
                    stave_l_cm=stave_l,
                    fries_w_cm=fries_w,
                    inlay_w_cm=inlay_w,
                    rotate_90=hb_rot_90,
                )
            png_b, bbox_w, bbox_h = _HERRINGBONE_PNG_CACHE[hb_key]
            img_id = bundler.register_raw(png_b)
            etree.SubElement(
                room_el,
                "texture",
                attribute="floorTexture",
                name="Parkett Fischgrät mit Fries Eiche massiv",
                width=_fmt_float(bbox_w),
                height=_fmt_float(bbox_h),
                fittingArea="true",
                image=img_id,
            )

        for pt in pts:
            etree.SubElement(room_el, "point", x=_fmt_float(float(pt[0])), y=_fmt_float(float(pt[1])))

    # 8. polyline* (2D dashed markings for roof windows / DFF & Gaubenwangen projection lines)
    for rw in plan.get("roof_windows", []):
        rx, ry = float(rw["x"]), float(rw["y"])
        rw_w, rw_d = float(rw["width"]), float(rw["depth"])
        poly_el = etree.SubElement(
            home,
            "polyline",
            id=f"poly_{rw['id']}",
            level="level_dg",
            thickness="1.5",
            dashStyle="DASH",
            color="FF555555",
            closedPath="true",
        )
        for px, py in (
            (rx - rw_w / 2.0, ry - rw_d / 2.0),
            (rx + rw_w / 2.0, ry - rw_d / 2.0),
            (rx + rw_w / 2.0, ry + rw_d / 2.0),
            (rx - rw_w / 2.0, ry + rw_d / 2.0),
        ):
            etree.SubElement(poly_el, "point", x=_fmt_float(px), y=_fmt_float(py))

    # 2D dashed Gaubenwangen projection lines matching CAD floorplan
    room_by_name = {str(r["name"]): r for r in plan.get("rooms", [])}
    for d in dormer_list:
        yk = float(d["y_kneewall_inner"])
        yi = compute_dormer_roof_intersection_y(d, roof_cfg, outer=False)
        r_obj = room_by_name.get(str(d.get("room", "")))
        if r_obj and "ceiling_cap_cm" in r_obj:
            cap_v = float(r_obj["ceiling_cap_cm"])
            apex_v = float(roof_cfg.get("apex_theoretical_cm", 470.5))
            mtan_v = float(roof_cfg.get("main_slope_tan", 0.85))
            ry_v = float(roof_cfg.get("ridge_y", 785.0))
            y_cap = ry_v - (apex_v - cap_v) / mtan_v if str(d.get("side", "north")).lower() == "north" else ry_v + (apex_v - cap_v) / mtan_v
            yi = min(yi, y_cap) if str(d.get("side", "north")).lower() == "north" else max(yi, y_cap)
        for side_lbl, gx in (("l", float(d["x_inner_left"])), ("r", float(d["x_inner_right"]))):
            gp_el = etree.SubElement(
                home,
                "polyline",
                id=f"poly_{d['id']}_{side_lbl}",
                level="level_dg",
                thickness="1.0",
                dashStyle="DASH",
                color="FF777777",
                closedPath="false",
            )
            etree.SubElement(gp_el, "point", x=_fmt_float(gx), y=_fmt_float(yk))
            etree.SubElement(gp_el, "point", x=_fmt_float(gx), y=_fmt_float(yi))

    # 2D dashed VK abgeh. Decke & Quergiebel Kehlen projection lines
    for r in plan.get("rooms", []):
        for idx_fz, fz in enumerate(r.get("flat_zones", []) or []):
            edge_line = fz.get("plan_edge_line")
            if edge_line and len(edge_line) == 4:
                fp_el = etree.SubElement(
                    home,
                    "polyline",
                    id=f"poly_flat_{r['id']}_{idx_fz}",
                    level="level_dg",
                    thickness="1.0",
                    dashStyle="DASH",
                    color="FF777777",
                    closedPath="false",
                )
                etree.SubElement(fp_el, "point", x=_fmt_float(float(edge_line[0])), y=_fmt_float(float(edge_line[1])))
                etree.SubElement(fp_el, "point", x=_fmt_float(float(edge_line[2])), y=_fmt_float(float(edge_line[3])))
        if str(r.get("ceiling_mode", "")).lower() == "sloped_with_quergiebel":
            qg_y_p = float(roof_cfg.get("quergiebel_transition_y", 991.5))
            qg_gx0_p = float(roof_cfg.get("quergiebel_gaube_x_min", 1115.0))
            qg_gx1_p = float(roof_cfg.get("quergiebel_gaube_x_max", 1666.0))
            y_qg_wall = 30.0 if is_north_qg else 1268.0
            for pid, p1, p2 in (
                (f"poly_qg_flat_{r['id']}", (qg_gx0_p, qg_y_p), (qg_gx1_p, qg_y_p)),
                (f"poly_qg_wange_w_{r['id']}", (qg_gx0_p, qg_y_p), (qg_gx0_p, y_qg_wall)),
                (f"poly_qg_wange_e_{r['id']}", (qg_gx1_p, qg_y_p), (qg_gx1_p, y_qg_wall)),
            ):
                kp_el = etree.SubElement(
                    home,
                    "polyline",
                    id=pid,
                    level="level_dg",
                    thickness="1.0",
                    dashStyle="DASH",
                    color="FF777777",
                    closedPath="false",
                )
                etree.SubElement(kp_el, "point", x=_fmt_float(p1[0]), y=_fmt_float(p1[1]))
                etree.SubElement(kp_el, "point", x=_fmt_float(p2[0]), y=_fmt_float(p2[1]))

    # 2D dashed Loggia roof overhang projection line ('Dachüberstand Loggia' over Holzbank)
    terrasse_r = next((r for r in plan.get("rooms", []) if str(r.get("id", "")) == "room_terrasse"), None)
    if terrasse_r is not None and "roof_overhang_east_x_cm" in terrasse_r:
        t_pts = [(float(p[0]), float(p[1])) for p in terrasse_r.get("points", [])]
        x_ov = float(terrasse_r["roof_overhang_east_x_cm"])
        if len(t_pts) >= 4 and x_ov > min(p[0] for p in t_pts) + 4.0:
            ov_el = etree.SubElement(
                home,
                "polyline",
                id="poly_loggia_dachueberstand",
                level="level_dg",
                thickness="1.2",
                dashStyle="DASH",
                color="FF6B584C",
                closedPath="false",
            )
            etree.SubElement(ov_el, "point", x=_fmt_float(x_ov), y=_fmt_float(min(p[1] for p in t_pts)))
            etree.SubElement(ov_el, "point", x=_fmt_float(x_ov), y=_fmt_float(max(p[1] for p in t_pts)))

    # 2D dashed projection lines for overhead structural steel H-beams & X-crosses for Bestands-Holzbalken
    for fx in plan.get("fixtures", []):
        fx_kind = str(fx.get("kind", ""))
        if fx_kind == "steel_h_beam_lower":
            bx, by = float(fx["x"]), float(fx["y"])
            bhw = float(fx["width"]) * 0.5
            bhd = float(fx.get("depth", 20.0)) * 0.5
            for side_lbl, py_b in (("n", by - bhd), ("s", by + bhd)):
                bp_el = etree.SubElement(
                    home,
                    "polyline",
                    id=f"poly_{fx['id']}_{side_lbl}",
                    level="level_dg",
                    thickness="1.2",
                    dashStyle="DASH",
                    color="FF3D4144",
                    closedPath="false",
                )
                etree.SubElement(bp_el, "point", x=_fmt_float(bx - bhw), y=_fmt_float(py_b))
                etree.SubElement(bp_el, "point", x=_fmt_float(bx + bhw), y=_fmt_float(py_b))
        elif fx_kind == "dark_timber_post":
            px_c, py_c = float(fx["x"]), float(fx["y"])
            phw = float(fx.get("width", 15.0)) * 0.5
            phd = float(fx.get("depth", 15.0)) * 0.5
            for diag_lbl, p_start, p_end in (
                ("d1", (px_c - phw, py_c - phd), (px_c + phw, py_c + phd)),
                ("d2", (px_c - phw, py_c + phd), (px_c + phw, py_c - phd)),
            ):
                dp_el = etree.SubElement(
                    home,
                    "polyline",
                    id=f"poly_{fx['id']}_{diag_lbl}",
                    level="level_dg",
                    thickness="1.2",
                    color="FF2C1D14",
                    closedPath="false",
                )
                etree.SubElement(dp_el, "point", x=_fmt_float(p_start[0]), y=_fmt_float(p_start[1]))
                etree.SubElement(dp_el, "point", x=_fmt_float(p_end[0]), y=_fmt_float(p_end[1]))

    # 9. label* (DFF labels)
    for rw in plan.get("roof_windows", []):
        lbl_el = etree.SubElement(
            home,
            "label",
            id=f"lbl_{rw['id']}",
            level="level_dg",
            x=_fmt_float(float(rw["x"])),
            y=_fmt_float(float(rw["y"])),
            color="FF555555",
        )
        etree.SubElement(lbl_el, "textStyle", fontSize="16.0")
        txt_el = etree.SubElement(lbl_el, "text")
        txt_el.text = str(rw.get("label", "DFF"))

    return home


def serialize_home_xml(home_el: etree._Element) -> bytes:
    xml_body = etree.tostring(home_el, pretty_print=True, encoding="unicode")
    return ("<?xml version='1.0' encoding='UTF-8'?>\n" + xml_body).encode("utf-8")


@dataclass
class ValidationReport:
    dtd_valid: bool
    semantic_valid: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    counts: dict[str, int] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return self.dtd_valid and self.semantic_valid and not self.errors


def validate_home_xml(
    xml_bytes: bytes,
    bundled_entries: dict[str, bytes] | None = None,
    dtd_path: Path = DTD_PATH,
) -> ValidationReport:
    """Validate Home.xml against SweetHome3D.dtd AND perform semantic/topological checks."""
    errors: list[str] = []
    warnings: list[str] = []

    try:
        doc = etree.fromstring(xml_bytes)
    except etree.XMLSyntaxError as exc:
        return ValidationReport(dtd_valid=False, semantic_valid=False, errors=[f"XML syntax error: {exc}"])

    # 1. Official DTD validation
    dtd = etree.DTD(str(dtd_path))
    dtd_valid = bool(dtd.validate(doc))
    if not dtd_valid:
        for err in dtd.error_log.filter_from_errors():
            errors.append(f"DTD line {err.line}: {err.message}")

    # 2. Semantic & geometric validation
    wall_els = doc.findall("wall")
    room_els = doc.findall("room")
    dow_els = doc.findall(".//doorOrWindow")
    furn_els = doc.findall(".//pieceOfFurniture")
    light_els = doc.findall(".//light")
    group_els = doc.findall(".//furnitureGroup")
    poly_els = doc.findall("polyline")
    lbl_els = doc.findall("label")
    tex_els = doc.findall(".//texture")

    sloped_walls = sum(1 for w in wall_els if w.get("heightAtEnd") is not None)
    counts = {
        "walls": len(wall_els),
        "sloped_walls": sloped_walls,
        "rooms": len(room_els),
        "doors_and_windows": len(dow_els),
        "furniture": len(furn_els),
        "lights": len(light_els),
        "furniture_groups": len(group_els),
        "textures": len(tex_els),
        "polylines": len(poly_els),
        "labels": len(lbl_els),
    }

    wall_by_id: dict[str, etree._Element] = {}
    for w in wall_els:
        wid = w.get("id", "")
        wall_by_id[wid] = w
        x1, y1 = float(w.get("xStart", "nan")), float(w.get("yStart", "nan"))
        x2, y2 = float(w.get("xEnd", "nan")), float(w.get("yEnd", "nan"))
        th = float(w.get("thickness", "nan"))
        h1 = float(w.get("height", "nan"))
        h2 = float(w.get("heightAtEnd", str(h1)))
        length = math.hypot(x2 - x1, y2 - y1)
        if not all(math.isfinite(v) for v in (x1, y1, x2, y2, th, h1, h2)):
            errors.append(f"Wall {wid} has non-finite coordinates or heights.")
        if length <= 0.1:
            errors.append(f"Wall {wid} has zero/tiny length ({length:.3f} cm).")
        if th <= 0.0 or h1 <= 0.0 or h2 <= 0.0:
            errors.append(f"Wall {wid} has non-positive thickness/height ({th}, {h1}, {h2}).")

    for wid, w in wall_by_id.items():
        for attr, wx, wy in (
            ("wallAtStart", float(w.get("xStart", "0")), float(w.get("yStart", "0"))),
            ("wallAtEnd", float(w.get("xEnd", "0")), float(w.get("yEnd", "0"))),
        ):
            ref_id = w.get(attr)
            if ref_id:
                if ref_id not in wall_by_id:
                    errors.append(f"Wall {wid} {attr}='{ref_id}' points to unknown wall.")
                    continue
                other = wall_by_id[ref_id]
                ox1, oy1 = float(other.get("xStart", "0")), float(other.get("yStart", "0"))
                ox2, oy2 = float(other.get("xEnd", "0")), float(other.get("yEnd", "0"))
                min_dist = min(math.hypot(wx - ox1, wy - oy1), math.hypot(wx - ox2, wy - oy2))
                if min_dist > 1.0:
                    errors.append(f"Wall {wid} {attr}='{ref_id}' endpoints are {min_dist:.2f} cm apart.")

    for r in room_els:
        rid = r.get("id", "<unnamed>")
        pts = [(float(p.get("x", "0")), float(p.get("y", "0"))) for p in r.findall("point")]
        if len(pts) < 3:
            errors.append(f"Room {rid} has fewer than 3 points.")
            continue
        shoelace = sum(
            pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1]
            for i in range(len(pts))
        )
        if abs(shoelace) < 100.0:
            errors.append(f"Room {rid} has degenerate area ({abs(shoelace)/20000:.4f} m²).")

    if bundled_entries is not None:
        for tex in tex_els:
            img_ref = tex.get("image")
            if img_ref and img_ref not in bundled_entries:
                errors.append(f"Texture '{tex.get('name')}' references missing ZIP image entry '{img_ref}'.")

    for el in [*dow_els, *furn_els, *light_els]:
        eid = el.get("id", el.get("name", "?"))
        for dim_attr in ("width", "depth", "height"):
            val = float(el.get(dim_attr, "0"))
            if not math.isfinite(val) or val <= 0.0:
                errors.append(f"Element {eid} has invalid {dim_attr}={val}.")
        if bundled_entries is not None:
            model_ref = el.get("model")
            icon_ref = el.get("icon")
            msize = el.get("modelSize")
            if model_ref and model_ref not in bundled_entries:
                errors.append(f"Element {eid} references missing ZIP model entry '{model_ref}'.")
            elif model_ref and msize:
                if "/" in model_ref:
                    prefix = model_ref.split("/", 1)[0] + "/"
                    expected_sz = sum(len(v) for k, v in bundled_entries.items() if k.startswith(prefix))
                else:
                    expected_sz = len(bundled_entries[model_ref])
                if int(msize) != expected_sz:
                    errors.append(
                        f"Element {eid} modelSize={msize} does not match ZIP entry size {expected_sz}."
                    )
            if icon_ref and icon_ref not in bundled_entries:
                errors.append(f"Element {eid} references missing ZIP icon entry '{icon_ref}'.")

    for d in dow_els:
        did = d.get("id", "?")
        dx, dy = float(d.get("x", "0")), float(d.get("y", "0"))
        best_dist = float("inf")
        for w in wall_els:
            x1, y1 = float(w.get("xStart", "0")), float(w.get("yStart", "0"))
            x2, y2 = float(w.get("xEnd", "0")), float(w.get("yEnd", "0"))
            vx, vy = x2 - x1, y2 - y1
            seg_len2 = vx * vx + vy * vy
            t = max(0.0, min(1.0, ((dx - x1) * vx + (dy - y1) * vy) / seg_len2)) if seg_len2 > 0 else 0.0
            px, py = x1 + t * vx, y1 + t * vy
            best_dist = min(best_dist, math.hypot(dx - px, dy - py))
        if best_dist > 25.0:
            warnings.append(f"doorOrWindow {did} is {best_dist:.1f} cm away from nearest wall centerline.")

    semantic_valid = len([e for e in errors if not e.startswith("DTD ")]) == 0
    return ValidationReport(
        dtd_valid=dtd_valid,
        semantic_valid=semantic_valid,
        errors=errors,
        warnings=warnings,
        counts=counts,
    )


def convert_yaml_to_sh3d(
    yaml_path: Path,
    sh3d_path: Path | None = None,
    xml_out_path: Path | None = None,
    furniture_jar: Path | None = None,
    wall_height: float | None = None,
    extra_includes: list[Path] | None = None,
) -> tuple[Path, Path, ValidationReport]:
    """Convert a floorplan YAML file (plus included modular YAMLs) into Home.xml + .sh3d and validate."""
    yaml_path = Path(yaml_path)
    if sh3d_path is None:
        sh3d_path = yaml_path.with_suffix(".sh3d")
    if xml_out_path is None:
        xml_out_path = yaml_path.with_suffix(".Home.xml")

    plan = load_merged_plan(yaml_path, extra_includes=extra_includes)

    jar = find_furniture_jar(furniture_jar)
    bundler = AssetBundler(jar)
    try:
        home_el = build_home_xml(
            plan=plan,
            bundler=bundler,
            home_name=sh3d_path.name,
            wall_height=wall_height,
        )
        xml_bytes = serialize_home_xml(home_el)

        xml_out_path.parent.mkdir(parents=True, exist_ok=True)
        xml_out_path.write_bytes(xml_bytes)

        report = validate_home_xml(xml_bytes, bundled_entries=bundler.entries)
        if bundler._jar_zip is None:
            report.warnings.append(
                "Sweet Home 3D Furniture.jar not accessible; catalog fixtures/doors used procedural fallback boxes."
            )
        if not report.ok:
            err_msg = "\n  - ".join(report.errors)
            raise ValueError(f"Home.xml validation failed:\n  - {err_msg}")

        sh3d_path.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(sh3d_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("Home.xml", xml_bytes)
            zf.writestr("ContentDigests", bundler.build_content_digests())
            for entry_name, raw_bytes in bundler.entries.items():
                zf.writestr(entry_name, raw_bytes)
    finally:
        bundler.close()

    return sh3d_path, xml_out_path, report


def cli_main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Convert a floorplan & roof-slope YAML file to Sweet Home 3D (.sh3d) and validate Home.xml."
    )
    parser.add_argument(
        "yaml_input",
        nargs="?",
        default="plans_converted/clemensstr_73_grundriss_dg.yaml",
        help="Path to input YAML file (default: plans_converted/clemensstr_73_grundriss_dg.yaml)",
    )
    parser.add_argument("-o", "--output", default=None, help="Output .sh3d path (default: alongside YAML)")
    parser.add_argument("--xml-output", default=None, help="Intermediate Home.xml output path")
    parser.add_argument(
        "--include",
        action="append",
        default=[],
        help="Additional modular YAML file(s) to merge (on top of YAML `includes:`)",
    )
    parser.add_argument(
        "--wall-height",
        type=float,
        default=None,
        help="Override fallback flat wall/ceiling height in cm (default: from YAML roof_geometry or 257 cm)",
    )
    parser.add_argument("--check-only", action="store_true", help="Validate an existing Home.xml without writing .sh3d")

    args = parser.parse_args(argv)
    in_path = Path(args.yaml_input)

    if args.check_only:
        xml_bytes = in_path.read_bytes()
        rep = validate_home_xml(xml_bytes)
        print(f"DTD valid: {rep.dtd_valid} | Semantic valid: {rep.semantic_valid}")
        print(f"Element counts: {rep.counts}")
        for w in rep.warnings:
            print(f"WARNING: {w}")
        for e in rep.errors:
            print(f"ERROR: {e}")
        return 0 if rep.ok else 1

    sh3d_out = Path(args.output) if args.output else None
    xml_out = Path(args.xml_output) if args.xml_output else None
    extra_inc = [Path(p) for p in args.include] if args.include else None
    sh3d_file, xml_file, rep = convert_yaml_to_sh3d(
        yaml_path=in_path,
        sh3d_path=sh3d_out,
        xml_out_path=xml_out,
        wall_height=args.wall_height,
        extra_includes=extra_inc,
    )

    print(f"[OK] Intermediate XML written & validated: {xml_file}")
    print(f"     DTD validation     : {'PASSED' if rep.dtd_valid else 'FAILED'}")
    print(f"     Semantic validation: {'PASSED' if rep.semantic_valid else 'FAILED'}")
    print(
        f"     Elements           : {rep.counts['walls']} walls ({rep.counts['sloped_walls']} sloped), "
        f"{rep.counts['rooms']} rooms, {rep.counts['doors_and_windows']} doors/windows, "
        f"{rep.counts['furniture']} furniture/fixtures, {rep.counts['lights']} lights "
        f"({rep.counts['furniture_groups']} groups), {rep.counts['textures']} textures"
    )
    for w in rep.warnings:
        print(f"     Warning: {w}")
    print(f"[OK] Sweet Home 3D archive created: {sh3d_file} ({sh3d_file.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(cli_main())
