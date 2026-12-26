"""Convert a 2D floorplan YAML file into a Sweet Home 3D (.sh3d) archive and validate Home.xml."""

from __future__ import annotations

import argparse
import base64
import hashlib
import io
import math
import struct
import zipfile
import zlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml
from lxml import etree

DEFAULT_WALL_HEIGHT_CM = 250.0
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
    movable: bool = False


# Exact parameters derived from Sweet Home 3D DefaultFurnitureCatalog.properties
DOOR_WINDOW_TEMPLATES: dict[str, CatalogTemplate] = {
    "interior_door": CatalogTemplate(
        catalog_id="eTeks#door",
        name="Tür",
        resource_stem="door",
        default_height=208.5,
        default_depth=14.5,
        is_door_or_window=True,
        wall_thickness_ratio=7.5 / 14.5,
        wall_distance_ratio=1.0 / 14.5,
        cut_out_shape="M0,0 v1 h1 v-1 z",
        sashes=(SashSpec(5.0 / 91.5, 8.5 / 14.5, 81.5 / 91.5, 0.0, -90.0),),
    ),
    "front_door": CatalogTemplate(
        catalog_id="eTeks#frontDoor",
        name="Wohnungseingangstür",
        resource_stem="frontDoor",
        default_height=208.5,
        default_depth=23.0,
        is_door_or_window=True,
        wall_thickness_ratio=18.0 / 23.0,
        wall_distance_ratio=0.0,
        cut_out_shape="M0,0 v1 h1 v-1 z",
        sashes=(SashSpec(5.0 / 101.5, 18.0 / 23.0, 91.5 / 101.5, 0.0, -90.0),),
    ),
    "terrace_double_door": CatalogTemplate(
        catalog_id="eTeks#doubleFrenchWindow126x200",
        name="Terrassentür",
        resource_stem="doubleFrenchWindow126x200",
        default_height=210.0,
        default_depth=34.0,
        default_elevation=0.0,
        is_door_or_window=True,
        wall_thickness_ratio=25.0 / 34.0,
        wall_distance_ratio=0.0,
        cut_out_shape="M0,0 v1 h1 v-1 z",
        sashes=(
            SashSpec(2.0 / 132.0, 25.0 / 34.0, 63.5 / 132.0, 0.0, -90.0),
            SashSpec(130.0 / 132.0, 25.0 / 34.0, 63.5 / 132.0, 180.0, 270.0),
        ),
    ),
    "double_window": CatalogTemplate(
        catalog_id="eTeks#doubleWindow126x163",
        name="Doppelfenster",
        resource_stem="doubleWindow126x163",
        default_height=135.0,
        default_depth=34.0,
        default_elevation=85.0,
        is_door_or_window=True,
        wall_thickness_ratio=25.0 / 34.0,
        wall_distance_ratio=0.0,
        cut_out_shape="M0,0 v1 h1 v-1 z",
        sashes=(
            SashSpec(2.0 / 132.0, 25.0 / 34.0, 63.5 / 132.0, 0.0, -90.0),
            SashSpec(130.0 / 132.0, 25.0 / 34.0, 63.5 / 132.0, 180.0, 270.0),
        ),
    ),
    "atelier_window": CatalogTemplate(
        catalog_id="eTeks#sliderWindow126x200",
        name="Atelierfenster",
        resource_stem="sliderWindow126x200",
        default_height=160.0,
        default_depth=31.5,
        default_elevation=60.0,
        is_door_or_window=True,
        wall_thickness_ratio=25.0 / 31.5,
        wall_distance_ratio=0.0,
        cut_out_shape="M0,0 v1 h1 v-1 z",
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
        movable=True,
    ),
}


@dataclass
class AssetBundler:
    """Packs OBJ models and PNG icons from Furniture.jar (with procedural fallback) into .sh3d."""

    furniture_jar: Path | None
    entries: dict[str, bytes] = field(default_factory=dict)
    _stem_cache: dict[str, tuple[str, str, int]] = field(default_factory=dict)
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

        icon_name = str(len(self.entries) + 1)
        self.entries[icon_name] = icon_bytes
        model_name = str(len(self.entries) + 1)
        self.entries[model_name] = model_bytes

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
        "f 1 4 3 2\nf 5 6 7 8\nf 1 2 6 5\nf 2 3 7 6\nf 3 4 8 7\nf 4 1 5 8\n"
    )
    return obj.encode("ascii")


def _make_fallback_png() -> bytes:
    width, height = 16, 16
    raw_rows = b"".join(b"\x00" + (b"\xd8\xd8\xd8\xff" * width) for _ in range(height))

    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw_rows)) + chunk(b"IEND", b"")


def _fmt(val: float) -> str:
    return f"{float(val):.4f}".rstrip("0").rstrip(".") if "." in f"{float(val):.4f}" else f"{float(val):.1f}"


def _fmt_float(val: float) -> str:
    s = f"{float(val):.6f}".rstrip("0")
    return s + "0" if s.endswith(".") else s


def find_furniture_jar(explicit_path: Path | None = None) -> Path | None:
    if explicit_path is not None:
        return explicit_path if explicit_path.is_file() else None
    for candidate in DEFAULT_FURNITURE_JAR_PATHS:
        if candidate.is_file():
            return candidate
    return None


def compute_wall_connections(walls: list[dict[str, Any]], tol: float = 0.25) -> dict[tuple[str, str], str]:
    """Compute symmetric 1-to-1 wallAtStart / wallAtEnd pairs at shared vertices.

    Excludes thick chimney/shaft blocks (thickness >= 32 cm unless stairwell masonry)
    so thin 15 cm drywall partitions don't get distorted miter cuts against 60 cm chimneys.
    """
    eligible = [w for w in walls if w.get("kind") not in ("chimney", "shaft")]
    endpoints: list[tuple[str, str, float, float, float, float, float]] = []
    for w in eligible:
        wid = w["id"]
        x1, y1, x2, y2 = float(w["x_start"]), float(w["y_start"]), float(w["x_end"]), float(w["y_end"])
        th = float(w["thickness"])
        ang = math.atan2(y2 - y1, x2 - x1)
        endpoints.append((wid, "start", x1, y1, ang, th, math.hypot(x2 - x1, y2 - y1)))
        endpoints.append((wid, "end", x2, y2, ang + math.pi, th, math.hypot(x2 - x1, y2 - y1)))

    candidate_pairs: list[tuple[float, int, int]] = []
    for i in range(len(endpoints)):
        w1, s1, x1, y1, a1, th1, _ = endpoints[i]
        for j in range(i + 1, len(endpoints)):
            w2, s2, x2, y2, a2, th2, _ = endpoints[j]
            if w1 == w2:
                continue
            dist = math.hypot(x2 - x1, y2 - y1)
            if dist <= tol:
                # Prefer matching thickness and clean 90°/180° junctions
                th_diff = abs(th1 - th2)
                candidate_pairs.append((th_diff * 10.0 + dist, i, j))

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
    """Return (angle_radians, model_mirrored) in Sweet Home 3D's clockwise plan system.

    Base orientation (angle=0, mirrored=False):
      Horizontal wall, door swings South (+Y), hinge on West (-X).
    """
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
        # Facing north means outside is -Y, room interior (sash swing) is +Y (angle=0)
        return 0.0 if facing == "north" else math.pi
    return math.pi / 2.0 if facing == "east" else 3.0 * math.pi / 2.0


def floor_color_for_material(material: str | None) -> str:
    if not material:
        return "00E5D3B3"
    m = material.lower()
    if "fliese" in m:
        return "00DCE3E6"
    if "holzrost" in m:
        return "00C29B6B"
    return "00E5CAA4"


def build_home_xml(
    plan: dict[str, Any],
    bundler: AssetBundler,
    home_name: str = "Grundriss_DG.sh3d",
    wall_height: float = DEFAULT_WALL_HEIGHT_CM,
) -> etree._Element:
    """Construct the Sweet Home 3D <home> XML tree strictly following SweetHome3D.dtd element ordering."""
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
        wallHeight=_fmt_float(wall_height),
    )

    # 1. furnitureVisibleProperty*
    for prop_name in ("NAME", "WIDTH", "DEPTH", "HEIGHT", "VISIBLE"):
        etree.SubElement(home, "furnitureVisibleProperty", name=prop_name)

    # 2. environment?
    etree.SubElement(
        home,
        "environment",
        groundColor="00B0B0B0",
        skyColor="00CCE4FC",
        lightColor="00D0D0D0",
        ceillingLightColor="00D0D0D0",
        wallsAlpha="0.0",
        photoWidth="800",
        photoHeight="600",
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
    etree.SubElement(
        home,
        "observerCamera",
        attribute="observerCamera",
        lens="PINHOLE",
        x=_fmt_float(cx),
        y=_fmt_float(cy),
        z="170.0",
        yaw="0.0",
        pitch="0.2",
        fieldOfView=_fmt_float(math.radians(63.0)),
    )
    etree.SubElement(
        home,
        "camera",
        attribute="topCamera",
        lens="PINHOLE",
        x=_fmt_float(cx),
        y=_fmt_float(max(all_ys) + 650.0),
        z="1450.0",
        yaw=_fmt_float(math.pi),
        pitch=_fmt_float(math.radians(50.0)),
        fieldOfView=_fmt_float(math.radians(63.0)),
    )

    # 5. (pieceOfFurniture | doorOrWindow)*  -- MUST precede wall* per SweetHome3D.dtd!
    for door in plan.get("doors", []):
        tpl = DOOR_WINDOW_TEMPLATES.get(door.get("kind", "interior_door"), DOOR_WINDOW_TEMPLATES["interior_door"])
        icon_id, model_id, model_size = bundler.register(tpl.resource_stem)
        angle, mirrored = resolve_door_transform(door)

        wall_th = float(door.get("wall_thickness", 15.0))
        depth = wall_th / tpl.wall_thickness_ratio
        # Offset center perpendicular to wall so cutout [wallDistance .. wallDistance + wallThickness] centers on wall
        local_y_offset = (0.5 - (tpl.wall_distance_ratio + tpl.wall_thickness_ratio / 2.0)) * depth
        dx = -math.sin(angle) * local_y_offset
        dy = math.cos(angle) * local_y_offset

        height = float(door.get("height", tpl.default_height))
        elevation = float(door.get("elevation", tpl.default_elevation))

        attrs: dict[str, str] = {
            "id": str(door["id"]),
            "catalogId": tpl.catalog_id,
            "name": str(door.get("label", tpl.name)),
            "creator": "eTeks",
            "license": "GNU GPL / CC-BY",
            "model": model_id,
            "icon": icon_id,
            "modelSize": str(model_size),
            "x": _fmt_float(float(door["x"]) + dx),
            "y": _fmt_float(float(door["y"]) + dy),
            "elevation": _fmt_float(elevation),
            "angle": _fmt_float(angle),
            "width": _fmt_float(float(door["width"])),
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

    for win in plan.get("windows", []):
        tpl = DOOR_WINDOW_TEMPLATES.get(win.get("kind", "double_window"), DOOR_WINDOW_TEMPLATES["double_window"])
        icon_id, model_id, model_size = bundler.register(tpl.resource_stem)
        angle = resolve_window_angle(win)

        wall_th = float(win.get("wall_thickness", 25.0))
        depth = wall_th / tpl.wall_thickness_ratio
        local_y_offset = (0.5 - (tpl.wall_distance_ratio + tpl.wall_thickness_ratio / 2.0)) * depth
        dx = -math.sin(angle) * local_y_offset
        dy = math.cos(angle) * local_y_offset

        height = float(win.get("height", tpl.default_height))
        elevation = float(win.get("elevation", tpl.default_elevation))

        attrs = {
            "id": str(win["id"]),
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

    for fx in plan.get("fixtures", []):
        tpl = FIXTURE_TEMPLATES.get(fx.get("kind", "radiator"), FIXTURE_TEMPLATES["radiator"])
        icon_id, model_id, model_size = bundler.register(tpl.resource_stem)
        angle = math.radians(float(fx.get("angle_deg", 0.0)))
        height = float(fx.get("height", tpl.default_height))
        elevation = float(fx.get("elevation", tpl.default_elevation))
        attrs = {
            "id": str(fx["id"]),
            "catalogId": tpl.catalog_id,
            "name": str(fx.get("label", tpl.name)),
            "creator": "eTeks",
            "license": "GNU GPL / CC-BY",
            "model": model_id,
            "icon": icon_id,
            "modelSize": str(model_size),
            "x": _fmt_float(float(fx["x"])),
            "y": _fmt_float(float(fx["y"])),
            "elevation": _fmt_float(elevation),
            "angle": _fmt_float(angle),
            "width": _fmt_float(float(fx["width"])),
            "depth": _fmt_float(float(fx.get("depth", tpl.default_depth))),
            "height": _fmt_float(height),
            "movable": "true" if tpl.movable else "false",
        }
        if tpl.model_rotation:
            attrs["modelRotation"] = tpl.model_rotation
        etree.SubElement(home, "pieceOfFurniture", **attrs)

    # 6. wall*
    connections = compute_wall_connections(walls)
    for w in walls:
        wid = str(w["id"])
        w_attrs: dict[str, str] = {
            "id": wid,
        }
        if (wid, "start") in connections:
            w_attrs["wallAtStart"] = connections[(wid, "start")]
        if (wid, "end") in connections:
            w_attrs["wallAtEnd"] = connections[(wid, "end")]
        w_attrs.update(
            {
                "xStart": _fmt_float(float(w["x_start"])),
                "yStart": _fmt_float(float(w["y_start"])),
                "xEnd": _fmt_float(float(w["x_end"])),
                "yEnd": _fmt_float(float(w["y_end"])),
                "height": _fmt_float(float(w.get("height", wall_height))),
                "thickness": _fmt_float(float(w["thickness"])),
                "pattern": "hatchUp",
            }
        )
        if "height_at_end" in w:
            w_attrs["heightAtEnd"] = _fmt_float(float(w["height_at_end"]))
        etree.SubElement(home, "wall", **w_attrs)

    # 7. room*
    default_label_offsets: dict[str, tuple[float, float]] = {
        "Bad": (-25.0, 20.0),
        "WC": (0.0, 35.0),
        "Flur": (0.0, 12.0),
        "Wohnen / Essen / Kochen": (95.0, 85.0),
    }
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
            name=rname,
            nameXOffset=_fmt_float(nx_off),
            nameYOffset=_fmt_float(ny_off),
            areaVisible="true",
            areaXOffset=_fmt_float(ax_off),
            areaYOffset=_fmt_float(ay_off),
            floorVisible="true",
            floorColor=floor_color_for_material(r.get("floor_material")),
            ceilingVisible="true",
            ceilingFlat="true",
        )
        etree.SubElement(room_el, "textStyle", attribute="nameStyle", fontSize="22.0", bold="true")
        etree.SubElement(room_el, "textStyle", attribute="areaStyle", fontSize="16.0")
        for pt in r["points"]:
            etree.SubElement(room_el, "point", x=_fmt_float(float(pt[0])), y=_fmt_float(float(pt[1])))

    # 8. polyline* (2D dashed markings for roof windows / DFF while heights & roofs are ignored)
    for rw in plan.get("roof_windows", []):
        rx, ry = float(rw["x"]), float(rw["y"])
        rw_w, rw_d = float(rw["width"]), float(rw["depth"])
        poly_el = etree.SubElement(
            home,
            "polyline",
            id=f"poly_{rw['id']}",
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

    # 9. label* (DFF labels)
    for rw in plan.get("roof_windows", []):
        lbl_el = etree.SubElement(
            home,
            "label",
            id=f"lbl_{rw['id']}",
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
    dow_els = doc.findall("doorOrWindow")
    furn_els = doc.findall("pieceOfFurniture")
    poly_els = doc.findall("polyline")
    lbl_els = doc.findall("label")

    counts = {
        "walls": len(wall_els),
        "rooms": len(room_els),
        "doors_and_windows": len(dow_els),
        "furniture": len(furn_els),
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
        length = math.hypot(x2 - x1, y2 - y1)
        if not all(math.isfinite(v) for v in (x1, y1, x2, y2, th)):
            errors.append(f"Wall {wid} has non-finite coordinates.")
        if length <= 0.1:
            errors.append(f"Wall {wid} has zero/tiny length ({length:.3f} cm).")
        if th <= 0.0:
            errors.append(f"Wall {wid} has non-positive thickness ({th}).")

    # Verify wallAtStart / wallAtEnd symmetry and geometrical proximity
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

    # Verify rooms have >= 3 points and positive area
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

    # Verify doors/windows sit on a wall and asset references match bundled entries
    for el in [*dow_els, *furn_els]:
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
            elif model_ref and msize and int(msize) != len(bundled_entries[model_ref]):
                errors.append(
                    f"Element {eid} modelSize={msize} does not match ZIP entry size {len(bundled_entries[model_ref])}."
                )
            if icon_ref and icon_ref not in bundled_entries:
                errors.append(f"Element {eid} references missing ZIP icon entry '{icon_ref}'.")

    for d in dow_els:
        did = d.get("id", "?")
        dx, dy = float(d.get("x", "0")), float(d.get("y", "0"))
        # Distance to nearest wall centerline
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
    wall_height: float = DEFAULT_WALL_HEIGHT_CM,
) -> tuple[Path, Path, ValidationReport]:
    """Convert a floorplan YAML file into Home.xml + .sh3d and validate the XML intermediate format."""
    yaml_path = Path(yaml_path)
    if sh3d_path is None:
        sh3d_path = yaml_path.with_suffix(".sh3d")
    if xml_out_path is None:
        xml_out_path = yaml_path.with_suffix(".Home.xml")

    with yaml_path.open("r", encoding="utf-8") as f:
        plan = yaml.safe_load(f)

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

        # Save intermediate Home.xml for direct inspection
        xml_out_path.parent.mkdir(parents=True, exist_ok=True)
        xml_out_path.write_bytes(xml_bytes)

        # Validate intermediate XML against SweetHome3D.dtd + semantic rules
        report = validate_home_xml(xml_bytes, bundled_entries=bundler.entries)
        if not report.ok:
            err_msg = "\n  - ".join(report.errors)
            raise ValueError(f"Home.xml validation failed:\n  - {err_msg}")

        # Package .sh3d ZIP archive (Home.xml + ContentDigests + embedded OBJ/PNG entries)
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
        description="Convert a 2D floorplan YAML file to Sweet Home 3D (.sh3d) and validate Home.xml."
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
        "--wall-height",
        type=float,
        default=DEFAULT_WALL_HEIGHT_CM,
        help=f"Uniform default wall height in cm while heights are ignored (default: {DEFAULT_WALL_HEIGHT_CM})",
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
    sh3d_file, xml_file, rep = convert_yaml_to_sh3d(
        yaml_path=in_path,
        sh3d_path=sh3d_out,
        xml_out_path=xml_out,
        wall_height=args.wall_height,
    )

    print(f"[OK] Intermediate XML written & validated: {xml_file}")
    print(f"     DTD validation     : {'PASSED' if rep.dtd_valid else 'FAILED'}")
    print(f"     Semantic validation: {'PASSED' if rep.semantic_valid else 'FAILED'}")
    print(
        f"     Elements           : {rep.counts['walls']} walls, {rep.counts['rooms']} rooms, "
        f"{rep.counts['doors_and_windows']} doors/windows, {rep.counts['furniture']} fixtures, "
        f"{rep.counts['polylines']} roof-window markings"
    )
    for w in rep.warnings:
        print(f"     Warning: {w}")
    print(f"[OK] Sweet Home 3D archive created: {sh3d_file} ({sh3d_file.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(cli_main())
