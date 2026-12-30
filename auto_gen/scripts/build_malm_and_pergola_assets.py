#!/usr/bin/env python3
"""Compile official IKEA MALM 6-drawer dresser (160x48x78 cm, art. 604.035.84) + Wickelaufsatz OBJ asset.

Imports the official IKEA Draco-compressed GLB (`plans/ikea_malm_60403584.glb`, fetched from IKEA's rotera 3D CDN)
inside headless Blender 5.3+, converts to Sweet Home 3D's centimeter Y-up/+Z-front coordinate convention, and adds:
  - Full-width matte-white rear wall-spacer bridge ('Wandabstandsblende', 17.0 cm deep) so the 48.3 cm MALM sits
    flush with the 77.8 cm deep Wickelaufsatz against the bedroom wall without any open gap behind the dresser.
  - Matte-white MDF 'Wickelaufsatz fuer IKEA MALM 160x78' (82.0 x 77.8 x 10.5 cm) with smooth rounded safety side
    & back rails ('abgerundete Absturzkanten') mounted on the -X half of the dresser.
  - Soft cushioned 3-bolster baby changing mat ('Wickelauflage', 76.0 x 72.5 x 5.8 cm) in warm linen-cream fabric.
  - Neat baby-care accessories on the adjacent open half of the 160 cm MALM top (woven diaper caddy basket, stack of
    folded muslin cloths, and matte pump lotion dispenser).

Output:
  `src/auto_gen/assets/models/ikea_malm_6_wickelkommode.obj` (160.34 x 77.80 x 88.50 cm)
"""

from __future__ import annotations

import math
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

REPO_DIR = Path(__file__).resolve().parents[1]
GLB_PATH = REPO_DIR / "plans" / "ikea_malm_60403584.glb"
OUT_OBJ = REPO_DIR / "src" / "auto_gen" / "assets" / "models" / "ikea_malm_6_wickelkommode.obj"


def add_rounded_rail_panel(
    name: str,
    mtl_name: str,
    x0: float,
    x1: float,
    z_front: float,
    z_back: float,
    y_bot: float,
    y_top_front: float,
    y_top_mid: float,
    r_front: float = 4.5,
    n_arc: int = 12,
) -> bpy.types.Object:
    """Create a smooth rounded side safety rail ('Wickelaufsatz-Seitenwange') in Blender Z-up meters (inputs in cm)."""
    # Note: In Blender Z-up space before OBJ export (forward_axis='NEGATIVE_Z', up_axis='Y'):
    #   X_sh3d -> +X_bl
    #   Y_up_sh3d -> +Z_bl
    #   +Z_front_sh3d -> -Y_bl   (so y_bl = -z_sh3d)
    prof_2d: list[tuple[float, float]] = []
    # Bottom-back -> bottom-front -> rounded front nose -> sloped/curved top -> top-back
    prof_2d.append((z_back, y_bot))
    prof_2d.append((z_front, y_bot))
    # Quarter-circle rounded nose at front top (center at z_front - r_front, y_top_front - r_front)
    cz = z_front - r_front
    cy = max(y_bot + 0.5, y_top_front - r_front)
    for i in range(n_arc + 1):
        ang = 0.5 * math.pi * (i / n_arc)
        pz = cz + r_front * math.cos(ang)
        py = cy + r_front * math.sin(ang)
        prof_2d.append((pz, py))
    # Gentle ergonomic rise to y_top_mid and straight back to z_back
    z_plateau_front = cz - 4.0
    prof_2d.append((z_plateau_front, y_top_mid))
    prof_2d.append((z_back + 2.0, y_top_mid))
    prof_2d.append((z_back, y_top_mid - 1.2))

    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    v_left = [bm.verts.new((0.01 * x0, -0.01 * pz, 0.01 * py)) for (pz, py) in prof_2d]
    v_right = [bm.verts.new((0.01 * x1, -0.01 * pz, 0.01 * py)) for (pz, py) in prof_2d]
    n = len(prof_2d)
    bm.faces.new(v_left[::-1])
    bm.faces.new(v_right)
    for i in range(n):
        inext = (i + 1) % n
        bm.faces.new((v_left[i], v_left[inext], v_right[inext], v_right[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    mat = bpy.data.materials.get(mtl_name) or bpy.data.materials.new(mtl_name)
    obj.data.materials.append(mat)
    return obj


def add_box_cm(
    name: str,
    mtl_name: str,
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    z0: float,
    z1: float,
    bevel_cm: float = 0.0,
    bevel_segs: int = 2,
) -> bpy.types.Object:
    """Create a box specified in SH3D cm (X right, Y up, +Z front) inside Blender Z-up meters."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx = 0.01 * (x1 - x0)
    sy = 0.01 * (z1 - z0)
    sz = 0.01 * (y1 - y0)
    cx = 0.005 * (x0 + x1)
    cy = -0.005 * (z0 + z1)
    cz = 0.005 * (y0 + y1)
    for v in bm.verts:
        v.co.x = cx + v.co.x * sx
        v.co.y = cy + v.co.y * sy
        v.co.z = cz + v.co.z * sz
    if bevel_cm > 0.0:
        bmesh.ops.bevel(
            bm,
            geom=list(bm.edges),
            offset=0.01 * bevel_cm,
            segments=bevel_segs,
            affect="EDGES",
        )
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    mat = bpy.data.materials.get(mtl_name) or bpy.data.materials.new(mtl_name)
    obj.data.materials.append(mat)
    if bevel_cm > 0.15:
        for p in obj.data.polygons:
            p.use_smooth = True
    return obj


def add_changing_mat_cm(
    name: str,
    mtl_name: str,
    xc: float,
    w_cm: float,
    y_base: float,
    z_back: float,
    z_front: float,
) -> bpy.types.Object:
    """Create an organic soft padded 3-sided wedge bolster baby changing mat ('Wickelauflage')."""
    nu, nv = 34, 28
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    hw = 0.5 * w_cm
    grid: list[list[bmesh.types.BMVert]] = []
    for i in range(nu):
        u = -1.0 + 2.0 * i / (nu - 1)  # -1 (left) .. +1 (right)
        row: list[bmesh.types.BMVert] = []
        for j in range(nv):
            v = j / (nv - 1)  # 0 (back) .. 1 (front)
            px = xc + hw * u
            pz = z_back + (z_front - z_back) * v
            # Soft base pad thickness (2.4 cm) + raised side bolsters (up to +3.6 cm near |u|>0.72) + soft rear pillow
            edge_fade = (1.0 - u**12) * (1.0 - (2.0 * v - 1.0) ** 12)
            side_bolster = 3.4 * math.exp(-(((abs(u) - 0.84) / 0.13) ** 2)) * (1.0 - 0.25 * v**4)
            rear_bolster = 2.2 * math.exp(-((v / 0.14) ** 2)) * (1.0 - u**6)
            center_quilt = 0.18 * math.sin(u * math.pi * 3.0) * math.sin(v * math.pi * 4.0) * max(0.0, 0.72 - abs(u))
            h_top = y_base + max(0.3, (2.3 + side_bolster + rear_bolster + center_quilt) * (0.28 + 0.72 * edge_fade))
            row.append(bm.verts.new((0.01 * px, -0.01 * pz, 0.01 * h_top)))
        grid.append(row)

    # Bottom perimeter ring so mat is watertight
    bot_grid: list[list[bmesh.types.BMVert]] = []
    for i in range(nu):
        u = -1.0 + 2.0 * i / (nu - 1)
        px = xc + hw * u
        bot_grid.append(
            [
                bm.verts.new((0.01 * px, -0.01 * z_back, 0.01 * y_base)),
                bm.verts.new((0.01 * px, -0.01 * z_front, 0.01 * y_base)),
            ]
        )

    for i in range(nu - 1):
        for j in range(nv - 1):
            bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
        # Back & front skirt
        bm.faces.new((bot_grid[i][0], bot_grid[i + 1][0], grid[i + 1][0], grid[i][0]))
        bm.faces.new((grid[i][-1], grid[i + 1][-1], bot_grid[i + 1][1], bot_grid[i][1]))
        bm.faces.new((bot_grid[i][1], bot_grid[i + 1][1], bot_grid[i + 1][0], bot_grid[i][0]))

    # Left & right skirt caps
    for side_idx, flip in ((0, False), (nu - 1, True)):
        b_back, b_front = bot_grid[side_idx][0], bot_grid[side_idx][1]
        for j in range(nv - 1):
            b_curr = b_back if j < nv // 2 else b_front
            tri = (grid[side_idx][j], grid[side_idx][j + 1], b_curr)
            bm.faces.new(tri[::-1] if flip else tri)
        tri_mid = (b_back, grid[side_idx][nv // 2], b_front)
        bm.faces.new(tri_mid if flip else tri_mid[::-1])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    mat = bpy.data.materials.get(mtl_name) or bpy.data.materials.new(mtl_name)
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    return obj


def add_cylinder_cm(
    name: str,
    mtl_name: str,
    xc: float,
    zc: float,
    y0: float,
    y1: float,
    r_bot: float,
    r_top: float,
    segs: int = 24,
) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segs,
        radius1=0.01 * r_bot,
        radius2=0.01 * r_top,
        depth=0.01 * (y1 - y0),
    )
    for v in bm.verts:
        v.co.x += 0.01 * xc
        v.co.y += -0.01 * zc
        v.co.z += 0.005 * (y0 + y1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    mat = bpy.data.materials.get(mtl_name) or bpy.data.materials.new(mtl_name)
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    return obj


def main() -> None:
    import tempfile
    import urllib.request

    glb_src = GLB_PATH
    tmp_glb: Path | None = None
    if not glb_src.is_file():
        url = "https://web-api.ikea.com/us/en/rotera/static/models/60403584-mini.glb"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Referer": "https://www.ikea.com/"})
        raw_glb = urllib.request.urlopen(req, timeout=20).read()
        tmp_glb = Path(tempfile.gettempdir()) / "ikea_malm_60403584.glb"
        tmp_glb.write_bytes(raw_glb)
        glb_src = tmp_glb

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(glb_src))
    if tmp_glb and tmp_glb.is_file():
        tmp_glb.unlink(missing_ok=True)

    malm_obj = next(o for o in bpy.data.objects if o.type == "MESH")
    # Apply world transforms so vertices are in meters: X[-0.8017..+0.8017], Y[-0.2416..+0.2416], Z[0..0.7801]
    # Front 6-drawer face is at Y = -0.2416 m (+Z_sh3d = +24.16 cm).
    # Shift MALM forward by +2.26 cm in +Z_sh3d (-0.0226 m in Y_bl) so total Wickelkommode depth [-38.90..+38.90 cm]
    # is centered symmetrically:
    #   z_wall_back = -38.90 cm
    #   MALM back   = -21.90 cm (17.00 cm white rear wall-spacer bridge behind MALM)
    #   MALM front  = +26.42 cm (48.32 cm official IKEA MALM depth)
    #   Wickel front= +38.90 cm (12.48 cm ergonomic front changing overhang, total Wickelaufsatz depth = 77.80 cm!)
    bpy.context.view_layer.objects.active = malm_obj
    malm_obj.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for v in malm_obj.data.vertices:
        v.co.y -= 0.0226
    malm_obj.name = "malm_60403584_corpus"
    mat_white = bpy.data.materials.new("white")
    malm_obj.data.materials.clear()
    malm_obj.data.materials.append(mat_white)

    hx = 80.17
    y_malm_top = 78.01
    z_wall = -38.90
    z_malm_back = -21.90
    z_wickel_front = 38.90

    # 1. Full-width matte-white rear wall-spacer bridge ('Wandabstandsblende' for 160 cm MALM)
    add_box_cm("malm_wall_spacer_top", "white", -hx, hx, y_malm_top - 2.0, y_malm_top, z_wall, z_malm_back + 0.4, bevel_cm=0.12)
    add_box_cm("malm_wall_spacer_side_l", "white", -hx, -hx + 1.8, 0.0, y_malm_top - 2.0, z_wall, z_malm_back + 0.4)
    add_box_cm("malm_wall_spacer_side_r", "white", hx - 1.8, hx, 0.0, y_malm_top - 2.0, z_wall, z_malm_back + 0.4)

    # 2. Wickelaufsatz (82.0 cm wide x 77.8 cm deep, mounted on the -X half [-74.0 .. +8.0 cm])
    wx0, wx1 = -74.0, 8.0
    rail_t = 1.8
    y_board_top = y_malm_top + 1.6
    # Base changing board resting on MALM top + under-lip front/rear clamp cleats
    add_box_cm("wickelaufsatz_base", "white", wx0, wx1, y_malm_top, y_board_top, z_wall, z_wickel_front, bevel_cm=0.20)
    add_box_cm("wickelaufsatz_front_apron", "white", wx0, wx1, y_malm_top - 2.4, y_malm_top, z_wickel_front - 1.8, z_wickel_front, bevel_cm=0.15)
    # Left & right rounded safety side rails (height +10.5 cm -> total height 88.5 cm)
    add_rounded_rail_panel("wickelaufsatz_rail_l", "white", wx0, wx0 + rail_t, z_wickel_front, z_wall, y_malm_top - 2.4, 86.2, 88.5, r_front=4.2)
    add_rounded_rail_panel("wickelaufsatz_rail_r", "white", wx1 - rail_t, wx1, z_wickel_front, z_wall, y_malm_top - 2.4, 86.2, 88.5, r_front=4.2)
    # Rear safety backboard along wall
    add_box_cm("wickelaufsatz_rail_back", "white", wx0 + rail_t, wx1 - rail_t, y_board_top, 88.5, z_wall, z_wall + rail_t, bevel_cm=0.20)

    # 3. Soft quilted 3-bolster Wickelauflage changing mat inside the Wickelaufsatz
    add_changing_mat_cm("wickelauflage_pad", "bone", 0.5 * (wx0 + wx1), (wx1 - wx0) - 2 * rail_t - 1.2, y_board_top, z_wall + rail_t + 0.8, z_wickel_front - 1.5)

    # 4. Neat baby-care details on the open +X shelf half (+20 .. +72 cm) of the 160 cm MALM
    # Small woven storage basket for diapers/creams ('tan') + folded muslin cloths ('bone') + pump bottle ('white'/'silver')
    add_cylinder_cm("baby_care_basket", "tan", 54.0, 2.0, y_malm_top, y_malm_top + 11.5, 9.5, 11.2, segs=24)
    add_box_cm("baby_muslin_cloth_1", "bone", 22.0, 38.0, y_malm_top, y_malm_top + 2.4, -4.0, 14.0, bevel_cm=0.6)
    add_box_cm("baby_muslin_cloth_2", "white", 22.8, 37.2, y_malm_top + 2.4, y_malm_top + 4.6, -3.2, 13.2, bevel_cm=0.6)
    add_cylinder_cm("baby_lotion_bottle", "bone", 43.0, 11.0, y_malm_top, y_malm_top + 11.0, 3.0, 2.8, segs=18)
    add_cylinder_cm("baby_lotion_pump", "silver", 43.0, 11.0, y_malm_top + 11.0, y_malm_top + 13.2, 0.8, 0.7, segs=12)

    # Export in centimeters (`global_scale=100.0`) with Y-up, +Z-front (`forward_axis='NEGATIVE_Z', up_axis='Y'`)
    OUT_OBJ.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.obj_export(
        filepath=str(OUT_OBJ),
        export_selected_objects=False,
        global_scale=100.0,
        forward_axis="NEGATIVE_Z",
        up_axis="Y",
        export_materials=False,
        export_uv=True,
        export_normals=True,
    )

    # Post-process exported OBJ: ensure `usemtl <mat>` is preserved per object group (Blender's obj_export omits `usemtl`
    # when `export_materials=False`, so we inject `usemtl <mat>` right after each `o <name>` using our object->material map!)
    obj_mtl_map = {o.name: (o.data.materials[0].name if o.data.materials else "white") for o in bpy.data.objects if o.type == "MESH"}
    raw_lines = OUT_OBJ.read_text(encoding="utf-8").splitlines()
    fixed_lines = [
        "# Official IKEA MALM Kommode mit 6 Schubladen (160x48x78 cm, 604.035.84) + Wickelaufsatz & Wickelauflage"
    ]
    xs, ys, zs = [], [], []
    for ln in raw_lines:
        if ln.startswith("#") or ln.startswith("mtllib "):
            continue
        if ln.startswith("v "):
            _, sx, sy, sz = ln.split()[:4]
            xs.append(float(sx))
            ys.append(float(sy))
            zs.append(float(sz))
            fixed_lines.append(ln)
        elif ln.startswith("o "):
            oname = ln[2:].strip()
            mtl = obj_mtl_map.get(oname, "white")
            fixed_lines.append(f"g {oname}")
            fixed_lines.append(f"usemtl {mtl}")
        elif ln.startswith("usemtl "):
            continue
        else:
            fixed_lines.append(ln)
    OUT_OBJ.write_text("\n".join(fixed_lines) + "\n", encoding="utf-8")
    print(
        f"[OK] Wrote {OUT_OBJ.name} ({OUT_OBJ.stat().st_size:,} bytes) | "
        f"W={max(xs)-min(xs):.2f} cm [{min(xs):.2f}..{max(xs):.2f}], "
        f"H={max(ys)-min(ys):.2f} cm [{min(ys):.2f}..{max(ys):.2f}], "
        f"D={max(zs)-min(zs):.2f} cm [{min(zs):.2f}..{max(zs):.2f}]"
    )


if __name__ == "__main__":
    main()
