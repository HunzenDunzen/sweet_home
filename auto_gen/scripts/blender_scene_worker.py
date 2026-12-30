#!/usr/bin/env python3
"""Blender 4.3+ headless Cycles GPU (Intel Arc oneAPI + OIDN) architectural renderer for Clemensstr. 73 DG.

Executed inside Blender:
    blender.exe --background --python scripts/blender_scene_worker.py -- --jobs <jobs.json>

Features:
  - Imports native Sweet Home 3D CSG geometry (`scene.obj` + textures) at exact meter scale (1 cm -> 0.01 m).
  - Enables Intel Arc GPU hardware raytracing (`ONEAPI` / `OPTIX` / `CUDA` / `HIP` auto-detect) + OpenImageDenoise
    with Albedo & Normal passes (`RGB_ALBEDO_NORMAL`) and `use_persistent_data = True` so all 19 photos or 600+
    video frames keep meshes, BVH, and textures resident in VRAM across renders.
  - Upgrades all 160+ materials to physically-based Cycles shaders:
      * Architectural daylight-portal window/skylight glass (Fresnel glossy reflection + zero-noise shadow rays)
      * True raytraced chrome mirrors (`Bad` 4-door Spiegelschrank & `WC` frameless Ø60 cm round LED mirror)
      * Refractive 3D vertical-fluted Riffelglas shower cabin (`fix_bad_dusche`)
      * Emissive warm-white opal LED diffusers & perimeter WC mirror halo
      * Matte RAL-9016 walls/ceilings, velvety petrol corduroy Cosima sofa (with microfiber sheen & rib bump),
        oiled herringbone oak parquet with subtle wood grain micro-bump, matte Greige 30×30/60×60 tiles,
        Cosentino Dekton REM countertops, brushed stainless steel, brass handles, and aged copper Gauben.
  - Builds physical architectural lights directly from `scene_lights.json` + `plans_converted/lighting.yaml`:
      * Directional `SPOT` lights (including 16° inward-tilted Gaube spots, 48V track spots, magnetic H-beam spots,
        kitchen island pendants, upward `Vi-QU` ceiling washers, and mini brass vase uplight)
      * Smooth linear `AREA` lights (`Wi-VO_GI-ME` Flur wall-grazing brass cove, `Ba-PI` indirect ridge/beam LEDs,
        recessed oak kitchen shelf LED, `Bad` mirror bar, and 7× `DFF` skylight reveal LEDs)
      * Soft circular `DISK` `AREA` light for the round WC LED mirror + Nishita Daylight Sky & Sun.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

import bpy
import mathutils
from mathutils import Vector


def set_bsdf(bsdf: bpy.types.Node, names: tuple[str, ...], value) -> None:
    for nm in names:
        if nm in bsdf.inputs:
            bsdf.inputs[nm].default_value = value
            return


def sh3d_pos_to_blender(x_cm: float, y_cm: float, z_cm: float) -> Vector:
    return Vector((0.01 * float(x_cm), -0.01 * float(y_cm), 0.01 * float(z_cm)))


def sh3d_cam_rot_to_blender(yaw_rad: float, pitch_rad: float) -> mathutils.Euler:
    """Convert Sweet Home 3D Camera (yaw_rad, pitch_rad) to Blender camera Euler rotation.
    In SH3D: yaw=0 looks South (+y_sh3d -> -Y_bl), yaw=90° looks West (-x_sh3d -> -X_bl),
    yaw=180° looks North (-y_sh3d -> +Y_bl), and pitch > 0 tilts downward (-Z_bl)."""
    cp = math.cos(pitch_rad)
    dx = -math.sin(yaw_rad) * cp
    dy = -math.cos(yaw_rad) * cp
    dz = -math.sin(pitch_rad)
    fwd = Vector((dx, dy, dz))
    if fwd.length_squared < 1e-9:
        fwd = Vector((0.0, -1.0, 0.0))
    fwd.normalize()
    return fwd.to_track_quat("-Z", "Y").to_euler()


def configure_cycles_gpu(
    samples: int = 96,
    adaptive_threshold: float = 0.022,
    denoise_prefilter: str = "ACCURATE",
    fast_gi_mode: bool = False,
) -> str:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.render.use_persistent_data = True

    cycles_prefs = bpy.context.preferences.addons["cycles"].preferences
    chosen_backend = "CPU"
    for backend in ("ONEAPI", "OPTIX", "CUDA", "HIP", "METAL"):
        try:
            cycles_prefs.compute_device_type = backend
            cycles_prefs.get_devices()
            gpu_devs = [d for d in cycles_prefs.devices if d.type == backend]
            if gpu_devs:
                for d in cycles_prefs.devices:
                    # Enable dedicated/integrated GPU devices exclusively so slow CPU tiles don't bottleneck GPU frames
                    d.use = d.type == backend
                chosen_backend = f"{backend} ({', '.join(d.name for d in gpu_devs)})"
                break
        except Exception:
            continue

    scene.cycles.device = "GPU" if chosen_backend != "CPU" else "CPU"
    scene.cycles.samples = int(samples)
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = float(adaptive_threshold)
    scene.cycles.adaptive_min_samples = max(12, min(32, int(samples) // 3))

    # Multi-bounce physical Global Illumination (critical for upward Vi-QU & Ba-PI ceiling washers!)
    if hasattr(scene.cycles, "use_light_tree"):
        scene.cycles.use_light_tree = True
    if fast_gi_mode:
        scene.cycles.max_bounces = 4
        scene.cycles.diffuse_bounces = 2
        scene.cycles.glossy_bounces = 2
        scene.cycles.transmission_bounces = 4
        scene.cycles.transparent_max_bounces = 6
    else:
        scene.cycles.max_bounces = 8
        scene.cycles.diffuse_bounces = 4
        scene.cycles.glossy_bounces = 4
        scene.cycles.transmission_bounces = 8
        scene.cycles.transparent_max_bounces = 24

    scene.cycles.caustics_reflective = False
    scene.cycles.caustics_refractive = False
    if hasattr(scene.cycles, "blur_glossy"):
        scene.cycles.blur_glossy = 0.8
    elif hasattr(scene.cycles, "filter_glossy"):
        scene.cycles.filter_glossy = 0.8
    scene.cycles.sample_clamp_direct = 14.0
    scene.cycles.sample_clamp_indirect = 6.0
    if hasattr(scene.cycles, "light_sampling_threshold"):
        scene.cycles.light_sampling_threshold = 0.015

    # OpenImageDenoise with Albedo + Normal AOV guidance for crisp wood grain, herringbone & tile joints
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    if hasattr(scene.cycles, "denoising_input_passes"):
        scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    if hasattr(scene.cycles, "denoising_prefilter"):
        scene.cycles.denoising_prefilter = denoise_prefilter
    if hasattr(scene.cycles, "denoising_use_gpu"):
        scene.cycles.denoising_use_gpu = chosen_backend != "CPU"

    # Photographic tone mapping (AgX / Filmic)
    vs = scene.view_settings
    try:
        vs.view_transform = "AgX"
        vs.look = "AgX - Medium High Contrast"
    except Exception:
        vs.view_transform = "Filmic"
        vs.look = "Medium High Contrast"
    vs.exposure = 0.35
    vs.gamma = 1.0

    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.render.image_settings.compression = 15
    return chosen_backend


def _build_arch_glass_shader(mat: bpy.types.Material, tint=(0.985, 0.994, 1.0, 1.0), smoked: bool = False) -> None:
    """Zero-noise architectural window/skylight glass:
    Shadow & diffuse GI rays pass straight through `Transparent BSDF`, while camera & glossy rays see crisp Fresnel reflections."""
    if mat.node_tree is None:
        mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lp = nt.nodes.new("ShaderNodeLightPath")
    math_max = nt.nodes.new("ShaderNodeMath")
    math_max.operation = "MAXIMUM"
    nt.links.new(lp.outputs["Is Shadow Ray"], math_max.inputs[0])
    nt.links.new(lp.outputs["Is Diffuse Ray"], math_max.inputs[1])

    trans_gi = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans_gi.inputs["Color"].default_value = (0.32, 0.33, 0.35, 1.0) if smoked else (0.985, 0.992, 1.0, 1.0)

    trans_cam = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans_cam.inputs["Color"].default_value = (0.12, 0.13, 0.15, 1.0) if smoked else tint

    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.inputs["Color"].default_value = (0.95, 0.98, 1.0, 1.0)
    glossy.inputs["Roughness"].default_value = 0.015

    # Suppress backface Fresnel Total Internal Reflection (>41.1 deg) on non-refracting thin-box glass panes & curved stemware!
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    fresnel = nt.nodes.new("ShaderNodeFresnel")
    fresnel.inputs["IOR"].default_value = 1.46

    fres_mask = nt.nodes.new("ShaderNodeMix")
    fres_mask.data_type = "FLOAT"
    fres_mask.inputs["B"].default_value = 0.015
    nt.links.new(geom.outputs["Backfacing"], fres_mask.inputs["Factor"])
    nt.links.new(fresnel.outputs["Fac"], fres_mask.inputs["A"])

    mix_cam = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fres_mask.outputs["Result"], mix_cam.inputs["Fac"])
    nt.links.new(trans_cam.outputs["BSDF"], mix_cam.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], mix_cam.inputs[2])

    mix_final = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(math_max.outputs["Value"], mix_final.inputs["Fac"])
    nt.links.new(mix_cam.outputs["Shader"], mix_final.inputs[1])
    nt.links.new(trans_gi.outputs["BSDF"], mix_final.inputs[2])

    nt.links.new(mix_final.outputs["Shader"], out.inputs["Surface"])


def _build_riffelglas_shader(mat: bpy.types.Material) -> None:
    """Crystal-clear refractive vertical-fluted Riffelglas for Bad shower cabin (16 mm vertical flutes, zero TIR darkening)."""
    if mat.node_tree is None:
        mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lp = nt.nodes.new("ShaderNodeLightPath")
    math_max = nt.nodes.new("ShaderNodeMath")
    math_max.operation = "MAXIMUM"
    nt.links.new(lp.outputs["Is Shadow Ray"], math_max.inputs[0])
    nt.links.new(lp.outputs["Is Diffuse Ray"], math_max.inputs[1])

    trans_gi = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans_gi.inputs["Color"].default_value = (0.96, 0.985, 0.98, 1.0)

    # Vertical sinusoidal flutes across both X and Y horizontal axes (~16 mm reed pitch)
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tex_coord.outputs["Object"], sep.inputs["Vector"])

    add_xy = nt.nodes.new("ShaderNodeMath")
    add_xy.operation = "ADD"
    nt.links.new(sep.outputs["X"], add_xy.inputs[0])
    nt.links.new(sep.outputs["Y"], add_xy.inputs[1])

    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(add_xy.outputs["Value"], comb.inputs["X"])

    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "X"
    wave.wave_profile = "SIN"
    wave.inputs["Scale"].default_value = 36.0
    wave.inputs["Distortion"].default_value = 0.0
    nt.links.new(comb.outputs["Vector"], wave.inputs["Vector"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.42
    bump.inputs["Distance"].default_value = 0.006
    nt.links.new(wave.outputs["Color"], bump.inputs["Height"])

    # Thin-slab effective IOR=1.13 prevents double-box Total Internal Reflection darkening while visibly fluting the tiles/shower inside!
    refract = nt.nodes.new("ShaderNodeBsdfRefraction")
    refract.inputs["Color"].default_value = (0.965, 0.992, 0.988, 1.0)
    refract.inputs["Roughness"].default_value = 0.045
    refract.inputs["IOR"].default_value = 1.13
    nt.links.new(bump.outputs["Normal"], refract.inputs["Normal"])

    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.inputs["Color"].default_value = (0.98, 0.995, 1.0, 1.0)
    glossy.inputs["Roughness"].default_value = 0.025
    nt.links.new(bump.outputs["Normal"], glossy.inputs["Normal"])

    fresnel = nt.nodes.new("ShaderNodeFresnel")
    fresnel.inputs["IOR"].default_value = 1.50
    nt.links.new(bump.outputs["Normal"], fresnel.inputs["Normal"])

    mix_cam = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fresnel.outputs["Fac"], mix_cam.inputs["Fac"])
    nt.links.new(refract.outputs["BSDF"], mix_cam.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], mix_cam.inputs[2])

    mix_final = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(math_max.outputs["Value"], mix_final.inputs["Fac"])
    nt.links.new(mix_cam.outputs["Shader"], mix_final.inputs[1])
    nt.links.new(trans_gi.outputs["BSDF"], mix_final.inputs[2])
    nt.links.new(mix_final.outputs["Shader"], out.inputs["Surface"])


def upgrade_materials_to_pbr(enable_bevel: bool = True) -> None:
    """Convert all OBJ/MTL imported materials into realistic architectural PBR shaders."""
    for mat in list(bpy.data.materials):
        if not mat.node_tree:
            continue
        nm = mat.name.lower()
        nt = mat.node_tree

        # 1. Special glass & Riffelglas shaders
        if nm == "pbr_riffelglas":
            _build_riffelglas_shader(mat)
            continue
        if nm in ("glasstransparent", "flltgrey") or "sweethome3d_window_pane" in nm:
            _build_arch_glass_shader(mat, smoked=False)
            continue
        if nm == "smoked_glass":
            _build_arch_glass_shader(mat, smoked=True)
            continue

        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None:
            continue

        # Ensure all Image Texture nodes wrap negative UVs (`[-1, 0]` from SH3D Room3D) cleanly with REPEAT
        img_node = next((n for n in nt.nodes if n.type == "TEX_IMAGE"), None)
        if img_node is not None:
            img_node.extension = "REPEAT"
            img_node.interpolation = "Smart"

        # Helper to attach subtle micro-bump from existing diffuse image texture
        def attach_texture_bump(strength: float = 0.08, distance: float = 0.003, bevel_radius: float = 0.0) -> None:
            eff_bevel = bevel_radius if enable_bevel else 0.0
            if img_node is None and eff_bevel <= 0.0:
                return
            base_normal = None
            if eff_bevel > 0.0:
                bev = nt.nodes.new("ShaderNodeBevel")
                bev.samples = 4
                bev.inputs["Radius"].default_value = eff_bevel
                base_normal = bev.outputs["Normal"]
            if img_node is not None:
                bump = nt.nodes.new("ShaderNodeBump")
                bump.inputs["Strength"].default_value = strength
                bump.inputs["Distance"].default_value = distance
                nt.links.new(img_node.outputs["Color"], bump.inputs["Height"])
                if base_normal is not None:
                    nt.links.new(base_normal, bump.inputs["Normal"])
                nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
            elif base_normal is not None:
                nt.links.new(base_normal, bsdf.inputs["Normal"])

        def attach_roughness_variation(min_rough: float, max_rough: float, invert: bool = True) -> None:
            """Derive physically-plausible surface roughness from diffuse luminance (matte grout/pores vs satin grain/tile)."""
            if img_node is None:
                set_bsdf(bsdf, ("Roughness",), 0.5 * (min_rough + max_rough))
                return
            rgb2bw = nt.nodes.new("ShaderNodeRGBToBW")
            nt.links.new(img_node.outputs["Color"], rgb2bw.inputs["Color"])
            rmap = nt.nodes.new("ShaderNodeMapRange")
            rmap.inputs["From Min"].default_value = 0.12
            rmap.inputs["From Max"].default_value = 0.88
            rmap.inputs["To Min"].default_value = max_rough if invert else min_rough
            rmap.inputs["To Max"].default_value = min_rough if invert else max_rough
            nt.links.new(rgb2bw.outputs["Val"], rmap.inputs["Value"])
            nt.links.new(rmap.outputs["Result"], bsdf.inputs["Roughness"])

        # 2. True raytraced Mirrors (`fix_bad_spiegelschrank` & `fix_wc_spiegel_rund`)
        if "sweethome3d_window_mirror" in nm:
            set_bsdf(bsdf, ("Base Color",), (0.96, 0.97, 0.975, 1.0))
            set_bsdf(bsdf, ("Metallic",), 1.0)
            set_bsdf(bsdf, ("Roughness",), 0.006)
            continue

        # 3. Emissive warm-white LED rims, switched-on recessed spot optics & luminaire emitters
        if nm == "pbr_spot_optic_lit":
            set_bsdf(bsdf, ("Base Color",), (1.0, 0.96, 0.88, 1.0))
            set_bsdf(bsdf, ("Roughness",), 0.22)
            set_bsdf(bsdf, ("Emission Color", "Emission"), (1.0, 0.90, 0.72, 1.0))
            set_bsdf(bsdf, ("Emission Strength",), 32.0)
            continue
        if nm == "pbr_led_emitter_warm" or "emitter" in nm or "opal_bar" in nm or "opal_led" in nm:
            set_bsdf(bsdf, ("Base Color",), (1.0, 0.97, 0.90, 1.0))
            set_bsdf(bsdf, ("Roughness",), 0.35)
            set_bsdf(bsdf, ("Emission Color", "Emission"), (1.0, 0.94, 0.82, 1.0))
            set_bsdf(bsdf, ("Emission Strength",), 14.0 if nm == "pbr_led_emitter_warm" else 7.5)
            continue

        # Ma-ZE Japanese Washi paper dining lantern shade
        if "light_dg_e_e2" in nm and ("white" in nm or "bone" in nm or "paper" in nm or "shade" in nm):
            set_bsdf(bsdf, ("Base Color",), (0.99, 0.97, 0.92, 1.0))
            set_bsdf(bsdf, ("Roughness",), 0.84)
            set_bsdf(bsdf, ("Transmission Weight", "Transmission"), 0.28)
            set_bsdf(bsdf, ("Emission Color", "Emission"), (1.0, 0.92, 0.76, 1.0))
            set_bsdf(bsdf, ("Emission Strength",), 1.15)
            continue

        # Fireplace embers subtle glow
        if "embers" in nm:
            set_bsdf(bsdf, ("Emission Color", "Emission"), (1.0, 0.36, 0.08, 1.0))
            set_bsdf(bsdf, ("Emission Strength",), 2.0)
            continue

        # 4. Semantic custom PBR materials from exporter
        if nm == "pbr_beige_frosted_glass":
            set_bsdf(bsdf, ("Base Color",), (0.84, 0.81, 0.76, 1.0))
            set_bsdf(bsdf, ("Roughness",), 0.24)
            set_bsdf(bsdf, ("Transmission Weight", "Transmission"), 0.42)
            set_bsdf(bsdf, ("IOR",), 1.51)
            continue
        if nm == "pbr_beige_matte_metal":
            set_bsdf(bsdf, ("Base Color",), (0.81, 0.78, 0.73, 1.0))
            set_bsdf(bsdf, ("Metallic",), 0.15)
            set_bsdf(bsdf, ("Roughness",), 0.68)
            continue
        if nm == "pbr_sanitary_ceramic":
            set_bsdf(bsdf, ("Base Color",), (0.975, 0.975, 0.965, 1.0))
            set_bsdf(bsdf, ("Roughness",), 0.14)
            set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), 0.35)
            set_bsdf(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.06)
            continue
        if nm == "pbr_polished_chrome":
            set_bsdf(bsdf, ("Base Color",), (0.86, 0.88, 0.90, 1.0))
            set_bsdf(bsdf, ("Metallic",), 0.98)
            set_bsdf(bsdf, ("Roughness",), 0.055)
            continue
        if nm == "pbr_brushed_alu":
            set_bsdf(bsdf, ("Base Color",), (0.82, 0.84, 0.86, 1.0))
            set_bsdf(bsdf, ("Metallic",), 0.94)
            set_bsdf(bsdf, ("Roughness",), 0.21)
            attach_texture_bump(strength=0.0, bevel_radius=0.001)
            continue
        if nm == "pbr_polished_brass":
            # Brushed/polished architectural brass sheet ('Messingblech' on illuminated Flur North wall)
            set_bsdf(bsdf, ("Base Color",), (0.86, 0.58, 0.14, 1.0))
            set_bsdf(bsdf, ("Metallic",), 0.96)
            set_bsdf(bsdf, ("Roughness",), 0.28)
            continue
        if nm == "pbr_dark_metal":
            set_bsdf(bsdf, ("Base Color",), (0.12, 0.13, 0.15, 1.0))
            set_bsdf(bsdf, ("Metallic",), 0.65)
            set_bsdf(bsdf, ("Roughness",), 0.38)
            continue
        if nm == "pbr_db703_matt":
            # DB 703 Eisenglimmer matt powder-coated 40x40 mm Pergola & U-guardrail steel
            set_bsdf(bsdf, ("Base Color",), (0.078, 0.082, 0.088, 1.0))
            set_bsdf(bsdf, ("Metallic",), 0.56)
            set_bsdf(bsdf, ("Roughness",), 0.54)
            attach_texture_bump(strength=0.0, bevel_radius=0.0014)
            continue
        if nm == "pbr_stainless_cable":
            set_bsdf(bsdf, ("Base Color",), (0.76, 0.79, 0.82, 1.0))
            set_bsdf(bsdf, ("Metallic",), 0.95)
            set_bsdf(bsdf, ("Roughness",), 0.22)
            continue
        if nm == "pbr_vine_wood":
            set_bsdf(bsdf, ("Base Color",), (0.11, 0.075, 0.045, 1.0))
            set_bsdf(bsdf, ("Metallic",), 0.0)
            set_bsdf(bsdf, ("Roughness",), 0.88)
            continue
        if nm in ("pbr_vine_foliage_dark", "pbr_vine_foliage_fresh"):
            # True Cycles two-sided botanical leaf shader: Principled BSDF (top cuticle + diffuse) mixed with
            # `ShaderNodeBsdfTranslucent` so overhead sunlight glows vibrant chlorophyll-green through the undersides!
            is_fresh = nm.endswith("_fresh")
            nt.nodes.clear()
            out_n = nt.nodes.new("ShaderNodeOutputMaterial")
            p_leaf = nt.nodes.new("ShaderNodeBsdfPrincipled")
            set_bsdf(p_leaf, ("Base Color",), (0.16, 0.42, 0.08, 1.0) if is_fresh else (0.085, 0.27, 0.055, 1.0))
            set_bsdf(p_leaf, ("Roughness",), 0.38 if is_fresh else 0.44)
            set_bsdf(p_leaf, ("Specular IOR Level", "Specular"), 0.35)
            transl = nt.nodes.new("ShaderNodeBsdfTranslucent")
            transl.inputs["Color"].default_value = (0.34, 0.66, 0.12, 1.0) if is_fresh else (0.20, 0.48, 0.08, 1.0)
            mix_l = nt.nodes.new("ShaderNodeMixShader")
            mix_l.inputs["Fac"].default_value = 0.44 if is_fresh else 0.38
            nt.links.new(p_leaf.outputs["BSDF"], mix_l.inputs[1])
            nt.links.new(transl.outputs["BSDF"], mix_l.inputs[2])
            nt.links.new(mix_l.outputs["Shader"], out_n.inputs["Surface"])
            continue
        if nm == "pbr_vine_blossom":
            set_bsdf(bsdf, ("Base Color",), (0.96, 0.94, 0.86, 1.0))
            set_bsdf(bsdf, ("Metallic",), 0.0)
            set_bsdf(bsdf, ("Roughness",), 0.62)
            set_bsdf(bsdf, ("Subsurface Weight", "Subsurface"), 0.35)
            continue

        # 5. Room floors (oiled herringbone oak parquet vs matte Chicco Greige tiles vs Larch Loggia deck)
        if nm.startswith("room_"):
            set_bsdf(bsdf, ("Metallic",), 0.0)
            if "bad" in nm or "wc" in nm:
                # Matte Chicco Greige 30×30 floor tiles (matte grout lines + silk-matte porcelain body)
                attach_roughness_variation(0.64, 0.84, invert=True)
                set_bsdf(bsdf, ("Specular IOR Level", "Specular"), 0.28)
                attach_texture_bump(strength=0.09, distance=0.003)
            elif "terrasse" in nm:
                attach_roughness_variation(0.74, 0.88, invert=True)
                attach_texture_bump(strength=0.14, distance=0.005)
            else:
                # Oiled herringbone solid oak parquet with Fries (satin-oiled wood fibers + matte oak pores)
                attach_roughness_variation(0.45, 0.68, invert=True)
                set_bsdf(bsdf, ("Specular IOR Level", "Specular"), 0.36)
                attach_texture_bump(strength=0.075, distance=0.0025)
            continue

        # 6. Matte RAL-9016 walls & ceilings (with 1.8 mm architectural plaster corner micro-bevel)
        if nm.startswith("wall_") or "ceiling_" in nm:
            set_bsdf(bsdf, ("Metallic",), 0.0)
            set_bsdf(bsdf, ("Roughness",), 0.93)
            set_bsdf(bsdf, ("Specular IOR Level", "Specular"), 0.20)
            attach_texture_bump(strength=0.0, bevel_radius=0.0018)
            continue

        # 7. Cosima Petrol Corduroy Sofa (CC0 Poly Haven `ribbed_corduroy` normal + roughness maps + microfiber sheen!)
        if "cosima" in nm:
            set_bsdf(bsdf, ("Metallic",), 0.0)
            set_bsdf(bsdf, ("Specular IOR Level", "Specular"), 0.10)
            set_bsdf(bsdf, ("Sheen Weight", "Sheen"), 0.72)
            set_bsdf(bsdf, ("Sheen Roughness",), 0.56)
            set_bsdf(bsdf, ("Sheen Tint",), (0.30, 0.62, 0.68, 1.0))

            repo_plans = Path(__file__).resolve().parents[1] / "plans"
            nor_jpg = repo_plans / "polyhaven_ribbed_corduroy_nor_gl.jpg"
            rough_jpg = repo_plans / "polyhaven_ribbed_corduroy_rough.jpg"

            if img_node is not None and nor_jpg.is_file():
                tex_coord = nt.nodes.new("ShaderNodeTexCoord")
                nor_tex = nt.nodes.new("ShaderNodeTexImage")
                nor_img = bpy.data.images.get(nor_jpg.name) or bpy.data.images.load(str(nor_jpg))
                nor_img.colorspace_settings.name = "Non-Color"
                nor_tex.image = nor_img
                nor_tex.extension = "REPEAT"
                nor_tex.interpolation = "Smart"
                nt.links.new(tex_coord.outputs["UV"], nor_tex.inputs["Vector"])

                nor_map = nt.nodes.new("ShaderNodeNormalMap")
                nor_map.inputs["Strength"].default_value = 0.92
                nt.links.new(nor_tex.outputs["Color"], nor_map.inputs["Color"])
                nt.links.new(nor_map.outputs["Normal"], bsdf.inputs["Normal"])

                if rough_jpg.is_file():
                    r_tex = nt.nodes.new("ShaderNodeTexImage")
                    r_img = bpy.data.images.get(rough_jpg.name) or bpy.data.images.load(str(rough_jpg))
                    r_img.colorspace_settings.name = "Non-Color"
                    r_tex.image = r_img
                    r_tex.extension = "REPEAT"
                    nt.links.new(tex_coord.outputs["UV"], r_tex.inputs["Vector"])
                    r_map = nt.nodes.new("ShaderNodeMapRange")
                    r_map.inputs["From Min"].default_value = 0.0
                    r_map.inputs["From Max"].default_value = 1.0
                    r_map.inputs["To Min"].default_value = 0.88
                    r_map.inputs["To Max"].default_value = 0.98
                    nt.links.new(r_tex.outputs["Color"], r_map.inputs["Value"])
                    nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])
                else:
                    set_bsdf(bsdf, ("Roughness",), 0.95)
            else:
                set_bsdf(bsdf, ("Roughness",), 0.95)
                attach_texture_bump(strength=0.22, distance=0.004)
            continue

        # 7b. Sheer soft cotton-voile canopy ('Betthimmel' on Ehrenkind Panorama-Hausbett Lille)
        if nm == "pbr_cotton_voile" or "canopy_voile" in nm:
            set_bsdf(bsdf, ("Base Color",), (0.945, 0.915, 0.875, 1.0))
            set_bsdf(bsdf, ("Metallic",), 0.0)
            set_bsdf(bsdf, ("Roughness",), 0.92)
            set_bsdf(bsdf, ("Specular IOR Level", "Specular"), 0.12)
            set_bsdf(bsdf, ("Sheen Weight", "Sheen"), 0.65)
            set_bsdf(bsdf, ("Sheen Roughness",), 0.62)
            set_bsdf(bsdf, ("Subsurface Weight", "Subsurface"), 0.42)
            set_bsdf(bsdf, ("Transmission Weight", "Transmission"), 0.16)
            continue

        # 8. 65-inch TV screen & sleek dark OLED rear chassis/bezel
        if "tv_65_inch" in nm:
            if "screen" in nm:
                set_bsdf(bsdf, ("Base Color",), (0.015, 0.017, 0.022, 1.0))
                set_bsdf(bsdf, ("Metallic",), 0.0)
                set_bsdf(bsdf, ("Roughness",), 0.08)
                set_bsdf(bsdf, ("Specular IOR Level", "Specular"), 0.55)
            else:
                set_bsdf(bsdf, ("Base Color",), (0.032, 0.034, 0.038, 1.0))
                set_bsdf(bsdf, ("Metallic",), 0.25)
                set_bsdf(bsdf, ("Roughness",), 0.42)
            continue

        # 9. Metals: Brass handles & cove lip, Chrome/Brushed Stainless taps, Copper Gauben, DB-703 H-Beam, Jansen Steel
        if "gaube" in nm and "bronze" in nm:
            # Patinated copper Schleppgauben cladding
            set_bsdf(bsdf, ("Metallic",), 0.88)
            set_bsdf(bsdf, ("Roughness",), 0.36)
            continue
        if nm.startswith("bronze") and ("handle" in nm or "brass" in nm or nm == "bronze"):
            # Brushed brass kitchen handles & Flur cove lip
            set_bsdf(bsdf, ("Base Color",), (0.83, 0.66, 0.28, 1.0))
            set_bsdf(bsdf, ("Metallic",), 0.94)
            set_bsdf(bsdf, ("Roughness",), 0.24)
            continue
        if "armatur" in nm or "faucet" in nm or "moka_metal" in nm or "sink_basin" in nm:
            # Brushed stainless steel kitchen faucet, sink & Bialetti espresso maker
            set_bsdf(bsdf, ("Metallic",), 0.93)
            set_bsdf(bsdf, ("Roughness",), 0.24)
            attach_texture_bump(strength=0.04, distance=0.0015)
            continue
        if nm.startswith("silver") and any(
            k in nm for k in ("dusche", "waschtisch", "handtuch_hk", "alu_channel", "spiegelleuchte")
        ):
            set_bsdf(bsdf, ("Metallic",), 0.97 if "dusche" in nm or "waschtisch" in nm else 0.94)
            set_bsdf(bsdf, ("Roughness",), 0.07 if "dusche" in nm or "waschtisch" in nm else 0.14)
            continue
        if "stahltraeger" in nm:
            # DB 703 micaceous iron oxide lacquer
            set_bsdf(bsdf, ("Metallic",), 0.58)
            set_bsdf(bsdf, ("Roughness",), 0.44)
            attach_texture_bump(strength=0.08, distance=0.002)
            continue
        if "win_atelier" in nm and "charcoal" in nm:
            # Jansen dark steel mullions
            set_bsdf(bsdf, ("Metallic",), 0.65)
            set_bsdf(bsdf, ("Roughness",), 0.38)
            continue

        # 10. Ceramic washbasins, shower tray, bathtub & glazed porcelain dishes inside oak vitrine
        if ("waschtisch" in nm and "rectangle09" in nm) or ("dusche" in nm and "tray" in nm) or "porcelain_" in nm:
            set_bsdf(bsdf, ("Roughness",), 0.14 if "porcelain_" in nm else 0.16)
            set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), 0.35 if "porcelain_" in nm else 0.30)
            continue

        # 11. Matte Stone, Tiles & Timber (Dekton REM, Jura marble, Nero Assoluto, Greige 60×60, Stäbchenfliesen, Wood)
        if img_node is not None:
            set_bsdf(bsdf, ("Metallic",), 0.0)
            if any(k in nm for k in ("fensterbrett", "bistrotisch", "sand_stone", "abkofferung")):
                # Matte honed stone / Dekton REM / matte Skygres & Neogres wall tiles
                attach_roughness_variation(0.58, 0.82, invert=True)
                set_bsdf(bsdf, ("Specular IOR Level", "Specular"), 0.32)
                attach_texture_bump(strength=0.075, distance=0.0025, bevel_radius=0.0012)
            elif any(k in nm for k in ("eichenschrank", "wandregal_eiche", "tuerschwellen")):
                # Satin-oiled solid oak bespoke kitchen cabinet & wall shelf matching oiled herringbone oak parquet
                attach_roughness_variation(0.46, 0.68, invert=True)
                set_bsdf(bsdf, ("Specular IOR Level", "Specular"), 0.35)
                attach_texture_bump(strength=0.08, distance=0.0025, bevel_radius=0.0015)
            else:
                # Matte solid timber beams, SKOGSTA acacia table, PAX light wood, Gründerzeit chalk-paint wardrobe, Loggia larch
                attach_roughness_variation(0.70, 0.86, invert=True)
                set_bsdf(bsdf, ("Specular IOR Level", "Specular"), 0.24)
                attach_texture_bump(strength=0.09, distance=0.003, bevel_radius=0.0012)
            continue

        # 12. Default matte architectural lacquer/furniture (RAL 9016 doors, baseboards, matte white kitchen/bookshelf/PAX/AddStoris)
        set_bsdf(bsdf, ("Metallic",), 0.0)
        if any(k in nm for k in ("doorwin_", "randleiste", "kermi", "heizkoerper")):
            # Satin-matte RAL-9016 lacquered historic Gründerzeit doors, Berlin baseboards & Kermi radiators
            set_bsdf(bsdf, ("Roughness",), 0.58)
            set_bsdf(bsdf, ("Specular IOR Level", "Specular"), 0.35)
            attach_texture_bump(strength=0.0, bevel_radius=0.0015)
        else:
            # Stumpfmatt furniture & textiles
            set_bsdf(bsdf, ("Roughness",), 0.84)
            set_bsdf(bsdf, ("Specular IOR Level", "Specular"), 0.22)
            attach_texture_bump(strength=0.0, bevel_radius=0.0012)


def setup_world_daylight() -> str:
    """Create real 360-degree HDRI Munich/European daylight sky (`plans/clemensstr_73_sky_env_2k.hdr`) + soft directional
    Sun for Clemensstr. 73 DG (with Nishita Sky fallback if HDRI file is absent)."""
    scene = bpy.context.scene
    world = bpy.data.worlds.new("ArchDaylightHDRI")
    scene.world = world
    if world.node_tree is None:
        world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    repo_plans = Path(__file__).resolve().parents[1] / "plans"
    hdri_path = repo_plans / "clemensstr_73_sky_env_2k.hdr"

    if hdri_path.is_file():
        tex_coord = nt.nodes.new("ShaderNodeTexCoord")
        mapping = nt.nodes.new("ShaderNodeMapping")
        # Rotate 360° HDRI azimuth so 48°-elevation sun enters from South-Southwest (matching Clemensstr. 73 Munich compass!)
        mapping.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(-118.0))
        nt.links.new(tex_coord.outputs["Generated"], mapping.inputs["Vector"])

        env_tex = nt.nodes.new("ShaderNodeTexEnvironment")
        env_tex.image = bpy.data.images.load(str(hdri_path))
        env_tex.interpolation = "Smart"
        nt.links.new(mapping.outputs["Vector"], env_tex.inputs["Vector"])

        # Camera & Glossy mirror/glass reflection rays see crisp unclipped 360° blue sky & cumulus clouds (Strength 1.05),
        # while Diffuse/Shadow GI rays use balanced physical sky intensity (0.68) paired with Exterior_Sun!
        bg_gi = nt.nodes.new("ShaderNodeBackground")
        bg_gi.inputs["Strength"].default_value = 0.68
        nt.links.new(env_tex.outputs["Color"], bg_gi.inputs["Color"])

        bg_vis = nt.nodes.new("ShaderNodeBackground")
        bg_vis.inputs["Strength"].default_value = 1.05
        nt.links.new(env_tex.outputs["Color"], bg_vis.inputs["Color"])

        lp = nt.nodes.new("ShaderNodeLightPath")
        vis_or_gloss = nt.nodes.new("ShaderNodeMath")
        vis_or_gloss.operation = "MAXIMUM"
        nt.links.new(lp.outputs["Is Camera Ray"], vis_or_gloss.inputs[0])
        nt.links.new(lp.outputs["Is Glossy Ray"], vis_or_gloss.inputs[1])

        mix_bg = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(vis_or_gloss.outputs["Value"], mix_bg.inputs["Fac"])
        nt.links.new(bg_gi.outputs["Background"], mix_bg.inputs[1])
        nt.links.new(bg_vis.outputs["Background"], mix_bg.inputs[2])
        nt.links.new(mix_bg.outputs["Shader"], out.inputs["Surface"])

        # Supplemental crisp direct Sun shadow key aligned with HDRI sun azimuth (South-Southwest)
        sun_data = bpy.data.lights.new("Exterior_Sun", type="SUN")
        sun_data.energy = 1.85
        sun_data.color = (1.0, 0.968, 0.915)
        sun_data.angle = math.radians(2.6)
        sun_obj = bpy.data.objects.new("Exterior_Sun", sun_data)
        bpy.context.collection.objects.link(sun_obj)
        sun_dir = Vector((0.32, 0.62, -0.72)).normalized()
        sun_obj.rotation_euler = sun_dir.to_track_quat("-Z", "Y").to_euler()
        return f"360-HDRI ({hdri_path.name})"

    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.55
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "NISHITA"
    sky.sun_disc = False
    sky.sun_elevation = math.radians(48.0)
    sky.sun_rotation = math.radians(28.0)
    sky.altitude = 520.0
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    sun_data = bpy.data.lights.new("Exterior_Sun", type="SUN")
    sun_data.energy = 2.4
    sun_data.color = (1.0, 0.965, 0.91)
    sun_data.angle = math.radians(2.8)
    sun_obj = bpy.data.objects.new("Exterior_Sun", sun_data)
    bpy.context.collection.objects.link(sun_obj)
    sun_dir = Vector((0.32, 0.62, -0.72)).normalized()
    sun_obj.rotation_euler = sun_dir.to_track_quat("-Z", "Y").to_euler()
    return "Nishita-Sky"


def setup_compositor_glare(strength: float = 0.052, threshold: float = 1.45, size: float = 0.38) -> str:
    """Enable subtle GPU Compositor camera bloom ('Subtiler Blender-Compositor-Glare') on bright LED rims & light coves.
    Uses Blender 5.3+ native `scene.compositor_effects` (zero deprecation warnings) with Blender 4.x fallback."""
    scene = bpy.context.scene
    scene.render.use_compositing = True
    if hasattr(scene.render, "compositor_device"):
        scene.render.compositor_device = "GPU"

    # Blender 5.2 / 5.3+ modern Compositor Effects pipeline
    if hasattr(scene, "compositor_effects") and hasattr(bpy.ops.scene, "add_compositor_effect"):
        bpy.ops.scene.add_compositor_effect()
        bpy.ops.scene.new_compositor_effect_node_group()
        ef = scene.compositor_effects[0]
        ef.name = "SubtleArchBloom"
        ng = ef.node_group
        gi = next(n for n in ng.nodes if n.bl_idname == "NodeGroupInput")
        go = next(n for n in ng.nodes if n.bl_idname == "NodeGroupOutput")
        gl = ng.nodes.new("CompositorNodeGlare")
        gl.inputs["Type"].default_value = "Bloom"
        gl.inputs["Quality"].default_value = "High"
        gl.inputs["Threshold"].default_value = float(threshold)
        gl.inputs["Strength"].default_value = float(strength)
        gl.inputs["Size"].default_value = float(size)
        ng.links.clear()
        ng.links.new(gi.outputs["Image"], gl.inputs["Image"])
        ng.links.new(gl.outputs["Image"], go.inputs["Image"])
        return "GPU-Bloom-5.3"

    # Blender 4.x fallback
    if hasattr(scene, "use_nodes"):
        scene.use_nodes = True
    nt = getattr(scene, "node_tree", None)
    if nt is not None:
        rl = next((n for n in nt.nodes if n.type == "R_LAYERS"), None) or nt.nodes.new("CompositorNodeRLayers")
        comp = next((n for n in nt.nodes if n.type == "COMPOSITE"), None) or nt.nodes.new("CompositorNodeComposite")
        gl = nt.nodes.new("CompositorNodeGlare")
        if hasattr(gl, "glare_type"):
            gl.glare_type = "FOG_GLOW"
            gl.quality = "HIGH"
            gl.threshold = float(threshold)
            gl.mix = -0.85
            gl.size = 7
        nt.links.new(rl.outputs["Image"], gl.inputs["Image"])
        nt.links.new(gl.outputs["Image"], comp.inputs["Image"])
        return "FogGlow-4.x"
    return "None"


def _aim_light(obj: bpy.types.Object, direction: Vector) -> None:
    d = direction.normalized() if direction.length_squared > 1e-9 else Vector((0.0, 0.0, -1.0))
    obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def _int_color_to_rgb(c_int: int, warm_default=(1.0, 0.86, 0.68)) -> tuple[float, float, float]:
    if not c_int:
        return warm_default
    r = ((c_int >> 16) & 0xFF) / 255.0
    g = ((c_int >> 8) & 0xFF) / 255.0
    b = (c_int & 0xFF) / 255.0
    # Convert sRGB hex tint slightly warmer toward true 2700K-2900K architectural LED spectrum
    return (min(1.0, r * 1.02), g * 0.94, b * 0.82)


def build_architectural_lights(lights_json_path: Path, lighting_yaml_map: dict[str, dict]) -> int:
    """Create physical Blender SPOT, AREA & POINT lights from `scene_lights.json` + `lighting.yaml`."""
    meta = json.loads(lights_json_path.read_text(encoding="utf-8"))
    coll = bpy.data.collections.new("ArchitecturalLights")
    bpy.context.scene.collection.children.link(coll)

    # Prevent luminaire 3D housing meshes from self-occluding physical light emitters, AND completely hide
    # Sunflow-only `furn_shield_*` ray-blocker shells so they never occlude cove/spot lights in Cycles!
    for obj in bpy.data.objects:
        if obj.name.startswith("furn_shield_"):
            obj.hide_render = True
            obj.hide_viewport = True
            obj.visible_shadow = False
        elif obj.name.startswith("luminaire_"):
            obj.visible_shadow = False

    count = 0
    for lt in meta.get("lights", []):
        lid = lt["id"]
        yinfo = lighting_yaml_map.get(lid, {})
        kind = yinfo.get("kind", "")
        x_cm = float(lt["x"])
        y_cm = float(lt["y"])
        elev_cm = float(lt["groundElevation"])
        w_cm = float(lt["width"])
        d_cm = float(lt["depth"])
        h_cm = float(lt["height"])
        ang = float(lt["angle_rad"])
        srcs = lt.get("sources", [])
        rgb = _int_color_to_rgb(srcs[0]["color"]) if srcs else (1.0, 0.86, 0.68)

        # Horizontal forward unit vector in Blender world coordinates for SH3D `angle_rad`
        horiz = Vector((-math.sin(ang), -math.cos(ang), 0.0))
        if horiz.length_squared < 1e-9:
            horiz = Vector((0.0, -1.0, 0.0))
        horiz.normalize()

        # 1. Recessed / surface directional ceiling & Gaube spots (`Dot 28`, `De_Li-EN_RD`, `We_Du-PL`)
        if kind in ("light_dot28", "light_downlight_rd", "light_downlight_sq"):
            tilt_deg = float(yinfo.get("tilt_deg") or 0.0)
            is_bad_switched = bool(yinfo.get("switched_on")) or (kind == "light_dot28" and yinfo.get("room") == "Bad")
            ldata = bpy.data.lights.new(f"BL_{lid}", type="SPOT")
            ldata.color = (1.0, 0.84, 0.62) if is_bad_switched else rgb
            if kind == "light_dot28":
                if is_bad_switched:
                    # Explicitly switched-on Bad spots (2× in Bad Gaube + 2× over Riffelglas shower cabin)
                    ldata.energy = 48.0 if lid.startswith("light_dg_j_c1_") else 46.0
                    ldata.spot_size = math.radians(60.0 if lid.startswith("light_dg_j_c1_") else 66.0)
                    ldata.spot_blend = 0.35
                    ldata.shadow_soft_size = 0.028
                else:
                    ldata.energy = 11.5
                    ldata.spot_size = math.radians(62.0)
                    ldata.spot_blend = 0.52
                    ldata.shadow_soft_size = 0.03
            elif kind == "light_downlight_rd":
                ldata.energy = 15.0
                ldata.spot_size = math.radians(72.0)
                ldata.spot_blend = 0.58
                ldata.shadow_soft_size = 0.045
            else:
                ldata.energy = 18.0
                ldata.spot_size = math.radians(68.0)
                ldata.spot_blend = 0.52
                ldata.shadow_soft_size = 0.045

            lobj = bpy.data.objects.new(f"BL_{lid}", ldata)
            coll.objects.link(lobj)
            # Place 2.5 cm below recessed ceiling housing so ceiling cutout edge never clips beam
            lobj.location = sh3d_pos_to_blender(x_cm, y_cm, elev_cm - 2.2)
            if tilt_deg > 0.1:
                tr = math.radians(tilt_deg)
                aim = horiz * math.sin(tr) + Vector((0.0, 0.0, -math.cos(tr)))
            elif lid.startswith("light_dg_j_c1_"):
                # Shower spots: slight 10° aim toward tiled North/West shower corner & GROHE Euphoria 260 overhead shower
                aim = Vector((-0.10, 0.14, -0.985))
            else:
                aim = Vector((0.0, 0.0, -1.0))
            _aim_light(lobj, aim)
            count += 1
            continue

        # 2. Flur wall-grazing brass cove (`Wi-VO_GI-ME`, 5.62 m + 4.09 m along North Flur wall):
        #    LED channel sits tucked behind the matte-white 257 cm ceiling edge (y = 539.6 cm, Z = 258.6 cm) and aims
        #    horizontally/downward onto the vertical brass sheet ('Messingblech an der Seitenwand') at y = 532.6 cm!
        if kind == "light_voute_brass":
            ldata = bpy.data.lights.new(f"BL_{lid}", type="AREA")
            ldata.shape = "RECTANGLE"
            ldata.size = max(0.25, 0.01 * w_cm * 0.96)
            ldata.size_y = 0.028
            ldata.color = (1.0, 0.80, 0.48)
            ldata.energy = 5.4 * (0.01 * w_cm)
            lobj = bpy.data.objects.new(f"BL_{lid}", ldata)
            coll.objects.link(lobj)
            lobj.location = sh3d_pos_to_blender(x_cm, y_cm + 2.8, elev_cm + 1.6)
            aim = (horiz * 0.78 + Vector((0.0, 0.0, -0.62))).normalized()
            z_axis = -aim
            x_axis = Vector((1.0, 0.0, 0.0))
            y_axis = z_axis.cross(x_axis).normalized()
            x_axis = y_axis.cross(z_axis).normalized()
            rot_mat = mathutils.Matrix((x_axis, y_axis, z_axis)).transposed()
            lobj.rotation_euler = rot_mat.to_euler()
            count += 1
            continue

        # 3. Upward over-door wall washers (`Vi-QU` in WC, Bad, Schlafzimmer — indirect ceiling illumination!)
        if kind == "light_wall_viqu":
            ldata = bpy.data.lights.new(f"BL_{lid}", type="SPOT")
            ldata.color = rgb
            # Single Vi-QU in WC gets slightly stronger output so sloped 22° WC ceiling is bright & inviting!
            ldata.energy = 34.0 if yinfo.get("room") == "WC" else 24.0
            ldata.spot_size = math.radians(135.0)
            ldata.spot_blend = 0.70
            ldata.shadow_soft_size = 0.08
            lobj = bpy.data.objects.new(f"BL_{lid}", ldata)
            coll.objects.link(lobj)
            lobj.location = sh3d_pos_to_blender(x_cm, y_cm, elev_cm + h_cm + 2.5) + horiz * 0.03
            _aim_light(lobj, horiz * 0.25 + Vector((0.0, 0.0, 0.968)))
            count += 1
            continue

        # 4. Round Ø60 cm WC Mirror built-in perimeter LED light (`light_dg_b_spiegel`)
        if kind == "light_round_mirror_rim":
            ldata = bpy.data.lights.new(f"BL_{lid}", type="AREA")
            ldata.shape = "DISK"
            ldata.size = 0.62
            ldata.color = (1.0, 0.90, 0.76)
            ldata.energy = 16.0
            lobj = bpy.data.objects.new(f"BL_{lid}", ldata)
            coll.objects.link(lobj)
            # Center of Ø60 cm mirror is at `elev + height/2 = 104 + 34 = 138 cm`, slightly in front of mirror face
            lobj.location = sh3d_pos_to_blender(x_cm, y_cm, elev_cm + 0.5 * h_cm) + horiz * 0.04
            _aim_light(lobj, horiz)
            count += 1
            continue

        # 5. Linear mirror light (`light_wall_mirror`) or KEUCO ROYAL LUMOS wrap-around LED rim (`light_mirror_cabinet_rim`)
        if kind == "light_mirror_cabinet_rim":
            # 5a. Forward soft rectangular area light representing the 3-sided glowing KEUCO ROYAL LUMOS LED frame
            ldata_f = bpy.data.lights.new(f"BL_{lid}_rim", type="AREA")
            ldata_f.shape = "RECTANGLE"
            ldata_f.size = max(0.40, 0.01 * w_cm * 0.96)
            ldata_f.size_y = max(0.35, 0.01 * h_cm * 0.94)
            ldata_f.color = (1.0, 0.93, 0.82)
            ldata_f.energy = 15.5
            if hasattr(ldata_f, "spread"):
                ldata_f.spread = math.radians(150.0)
            lobj_f = bpy.data.objects.new(f"BL_{lid}_rim", ldata_f)
            coll.objects.link(lobj_f)
            lobj_f.location = sh3d_pos_to_blender(x_cm, y_cm, elev_cm + 0.52 * h_cm) + horiz * 0.035
            z_axis = -horiz
            x_axis = Vector((0.0, 1.0, 0.0))
            y_axis = z_axis.cross(x_axis).normalized()
            x_axis = y_axis.cross(z_axis).normalized()
            lobj_f.rotation_euler = mathutils.Matrix((x_axis, y_axis, z_axis)).transposed().to_euler()
            count += 1

            # 5b. Downward washbasin & open-shelf LED bar illuminating the 90 cm double-faucet vanity below
            ldata_d = bpy.data.lights.new(f"BL_{lid}_down", type="AREA")
            ldata_d.shape = "RECTANGLE"
            ldata_d.size = max(0.40, 0.01 * w_cm * 0.88)
            ldata_d.size_y = 0.08
            ldata_d.color = (1.0, 0.92, 0.80)
            ldata_d.energy = 8.5
            lobj_d = bpy.data.objects.new(f"BL_{lid}_down", ldata_d)
            coll.objects.link(lobj_d)
            lobj_d.location = sh3d_pos_to_blender(x_cm, y_cm, elev_cm - 0.8) + horiz * 0.02
            lobj_d.rotation_euler = (0.0, 0.0, math.pi * 0.5)
            count += 1
            continue

        if kind == "light_wall_mirror":
            ldata = bpy.data.lights.new(f"BL_{lid}", type="AREA")
            ldata.shape = "RECTANGLE"
            ldata.size = max(0.30, 0.01 * w_cm * 0.95)
            ldata.size_y = 0.05
            ldata.color = (1.0, 0.91, 0.78)
            ldata.energy = 18.0
            lobj = bpy.data.objects.new(f"BL_{lid}", ldata)
            coll.objects.link(lobj)
            lobj.location = sh3d_pos_to_blender(x_cm, y_cm, elev_cm) + horiz * 0.05
            aim = (horiz * 0.65 + Vector((0.0, 0.0, -0.76))).normalized()
            # Long axis runs North-South (`Y_bl`) along East wall of Bad
            z_axis = -aim
            x_axis = Vector((0.0, 1.0, 0.0))
            y_axis = z_axis.cross(x_axis).normalized()
            x_axis = y_axis.cross(z_axis).normalized()
            lobj.rotation_euler = mathutils.Matrix((x_axis, y_axis, z_axis)).transposed().to_euler()
            count += 1
            continue

        # 6. Recessed under-shelf LED strip on kitchen oak wall shelf (`3.16 m` along West kitchen wall)
        if kind == "light_kitchen_shelf_led":
            ldata = bpy.data.lights.new(f"BL_{lid}", type="AREA")
            ldata.shape = "RECTANGLE"
            ldata.size = max(0.50, 0.01 * w_cm * 0.96)
            ldata.size_y = 0.035
            ldata.color = rgb
            ldata.energy = 24.0
            lobj = bpy.data.objects.new(f"BL_{lid}", ldata)
            coll.objects.link(lobj)
            lobj.location = sh3d_pos_to_blender(x_cm, y_cm, elev_cm - 1.5)
            # Long axis runs North-South (`Y_bl`) along West kitchen wall, aiming straight down `-Z_bl`
            lobj.rotation_euler = (0.0, 0.0, math.pi * 0.5)
            count += 1
            continue

        # 7. Mini upward spot inside kitchen oak shelf illuminating sculptural pleated vase (`DG-E-K2`)
        if kind == "light_shelf_uplight":
            ldata = bpy.data.lights.new(f"BL_{lid}", type="SPOT")
            ldata.color = (1.0, 0.88, 0.68)
            ldata.energy = 4.5
            ldata.spot_size = math.radians(56.0)
            ldata.spot_blend = 0.50
            ldata.shadow_soft_size = 0.018
            lobj = bpy.data.objects.new(f"BL_{lid}", ldata)
            coll.objects.link(lobj)
            lobj.location = sh3d_pos_to_blender(x_cm, y_cm, elev_cm + 0.6)
            _aim_light(lobj, Vector((0.0, 0.0, 1.0)))
            count += 1
            continue

        # 8. Slim black kitchen island pendants (2×) & Ma-ZE dining table lantern
        if kind == "light_pendant_island":
            ldata = bpy.data.lights.new(f"BL_{lid}", type="SPOT")
            ldata.color = rgb
            ldata.energy = 16.0
            ldata.spot_size = math.radians(92.0)
            ldata.spot_blend = 0.58
            ldata.shadow_soft_size = 0.045
            lobj = bpy.data.objects.new(f"BL_{lid}", ldata)
            coll.objects.link(lobj)
            lobj.location = sh3d_pos_to_blender(x_cm, y_cm, elev_cm - 1.5)
            _aim_light(lobj, Vector((0.0, 0.0, -1.0)))
            count += 1
            continue

        if kind == "light_pendant_maze":
            ldata = bpy.data.lights.new(f"BL_{lid}", type="POINT")
            ldata.color = rgb
            ldata.energy = 28.0
            ldata.shadow_soft_size = 0.25
            lobj = bpy.data.objects.new(f"BL_{lid}", ldata)
            coll.objects.link(lobj)
            lobj.location = sh3d_pos_to_blender(x_cm, y_cm, elev_cm + 22.0)
            count += 1
            continue

        # 9. 48V Track rails (`St-ST6`, 3 or 4 directional spots spaced along track)
        if kind == "light_track_st6":
            n_sp = max(2, int(yinfo.get("n_spots") or len(srcs) or 3))
            # Track long axis runs East-West (`X_bl`)
            half_len_cm = 0.36 * w_cm
            for si in range(n_sp):
                frac = -1.0 + 2.0 * si / max(1, n_sp - 1)
                sx = x_cm + frac * half_len_cm
                ldata = bpy.data.lights.new(f"BL_{lid}_{si}", type="SPOT")
                ldata.color = rgb
                ldata.energy = 12.0
                ldata.spot_size = math.radians(68.0)
                ldata.spot_blend = 0.55
                ldata.shadow_soft_size = 0.035
                lobj = bpy.data.objects.new(f"BL_{lid}_{si}", ldata)
                coll.objects.link(lobj)
                lobj.location = sh3d_pos_to_blender(sx, y_cm, elev_cm - 3.0)
                alt_y = 0.25 if (si % 2 == 0) else -0.25
                _aim_light(lobj, Vector((0.0, alt_y, -0.968)))
                count += 1
            continue

        # 10. Magnetic H-beam spots aimed at white matte living room bookshelf (`DG-E-G1`)
        if kind == "light_spot_magnetic":
            ldata = bpy.data.lights.new(f"BL_{lid}", type="SPOT")
            ldata.color = rgb
            ldata.energy = 18.0
            ldata.spot_size = math.radians(58.0)
            ldata.spot_blend = 0.50
            ldata.shadow_soft_size = 0.035
            lobj = bpy.data.objects.new(f"BL_{lid}", ldata)
            coll.objects.link(lobj)
            lobj.location = sh3d_pos_to_blender(x_cm, y_cm, elev_cm - 2.0)
            _aim_light(lobj, horiz * 0.76 + Vector((0.0, 0.0, -0.65)))
            count += 1
            continue

        # 11. Indirect linear `Ba-PI` LED profiles on ridge beams / purlins / H-beam
        if kind in ("light_linear_bapi", "light_sloped_bapi"):
            ldata = bpy.data.lights.new(f"BL_{lid}", type="AREA")
            ldata.shape = "RECTANGLE"
            len_m = max(0.50, 0.01 * max(w_cm, d_cm) * 0.90)
            ldata.size = len_m
            ldata.size_y = 0.06
            ldata.color = rgb
            ldata.energy = 5.5 * len_m
            lobj = bpy.data.objects.new(f"BL_{lid}", ldata)
            coll.objects.link(lobj)
            z_mid = elev_cm + (0.45 * h_cm if kind == "light_sloped_bapi" else 3.0)
            lobj.location = sh3d_pos_to_blender(x_cm, y_cm, z_mid)
            if kind == "light_sloped_bapi":
                # Sloped North-South gable beam in Schlafzimmer: aim upward & horizontally
                lobj.rotation_euler = (math.pi, 0.0, math.pi * 0.5)
            else:
                # Aim straight UP (+Z_bl) into pitched roof ceiling
                lobj.rotation_euler = (math.pi, 0.0, 0.0)
            count += 1
            continue

        # 12. 7× Pitched-roof skylight (`DFF`) reveal LED strips
        if kind == "light_dff_reveal_led":
            ldata = bpy.data.lights.new(f"BL_{lid}", type="AREA")
            ldata.shape = "RECTANGLE"
            ldata.size = 0.52
            ldata.size_y = 0.65
            ldata.color = rgb
            ldata.energy = 7.5
            lobj = bpy.data.objects.new(f"BL_{lid}", ldata)
            coll.objects.link(lobj)
            lobj.location = sh3d_pos_to_blender(x_cm, y_cm, elev_cm + 0.35 * h_cm)
            _aim_light(lobj, Vector((0.0, 0.0, -1.0)))
            count += 1
            continue

        # 13. Fallback accent lights (`Ma-OS` bookshelf lamp, bedside reading lamps, Loggia exterior sconces)
        ldata = bpy.data.lights.new(f"BL_{lid}", type="POINT")
        ldata.color = rgb
        ldata.energy = 7.5
        ldata.shadow_soft_size = 0.06
        lobj = bpy.data.objects.new(f"BL_{lid}", ldata)
        coll.objects.link(lobj)
        lobj.location = sh3d_pos_to_blender(x_cm, y_cm, elev_cm + 0.4 * h_cm) + horiz * 0.04
        count += 1

    return count


def build_daylight_portals(portals: list[dict]) -> int:
    """Create Cycles `is_portal = True` AREA lights over all exterior windows, Loggia glass doors & 7 DFF skylights.
    Light portals add zero artificial light energy — they guide Nishita Sky GI sampling rays cleanly through every
    aperture, cutting interior indirect-light noise by 3-5x and preserving crisp textures after OIDN denoising."""
    if not portals:
        return 0
    coll = bpy.data.collections.new("DaylightPortals")
    bpy.context.scene.collection.children.link(coll)
    n_p = 0
    for idx, p in enumerate(portals):
        pid = p.get("id", f"portal_{idx}")
        ldata = bpy.data.lights.new(f"Portal_{pid}", type="AREA")
        ldata.shape = "RECTANGLE"
        ldata.size = max(0.30, 0.01 * float(p["w_cm"]))
        ldata.size_y = max(0.30, 0.01 * float(p["h_cm"]))
        ldata.cycles.is_portal = True

        pobj = bpy.data.objects.new(f"Portal_{pid}", ldata)
        coll.objects.link(pobj)
        pobj.location = sh3d_pos_to_blender(p["x_cm"], p["y_cm"], p["z_cm"])

        inward = Vector((float(p["nx"]), float(p["ny"]), float(p["nz"]))).normalized()
        z_axis = -inward  # Blender AREA light emits/guides along local -Z
        up_ref = Vector((0.0, 0.0, 1.0)) if abs(inward.z) < 0.92 else Vector((0.0, 1.0, 0.0))
        x_axis = up_ref.cross(z_axis).normalized()
        y_axis = z_axis.cross(x_axis).normalized()
        pobj.rotation_euler = mathutils.Matrix((x_axis, y_axis, z_axis)).transposed().to_euler()
        n_p += 1
    return n_p


def apply_visibility_mode(mode: str) -> None:
    """Toggle `outerroof_*` and `ceiling_*` per shot without reloading the scene:
    - 'interior' (default): hide outer roof shell, show all interior ceilings & dormers.
    - 'cutaway_top': hide outer roof shell AND interior ceiling shells (bird's-eye floorplan view).
    - 'exterior_roof': show outer roof shell AND interior ceilings (exterior roof & copper Gauben view).
    """
    show_roof = mode == "exterior_roof"
    show_ceil = mode != "cutaway_top"
    for obj in bpy.data.objects:
        if obj.name.startswith("outerroof_"):
            obj.hide_render = not show_roof
        elif obj.name.startswith("ceiling_"):
            obj.hide_render = not show_ceil


def main() -> None:
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []

    parser = argparse.ArgumentParser(description="Blender 4.3 Cycles GPU architectural scene worker")
    parser.add_argument("--jobs", required=True, help="Path to JSON batch specification file")
    args = parser.parse_args(argv)

    spec = json.loads(Path(args.jobs).read_text(encoding="utf-8"))
    obj_path = Path(spec["obj_path"]).resolve()
    lights_json = Path(spec["lights_json"]).resolve()
    lighting_yaml_map = spec.get("lighting_yaml_map", {})

    t0 = time.perf_counter()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    # Import SH3D exported Wavefront OBJ in meters (`0.01 * cm`)
    bpy.ops.wm.obj_import(
        filepath=str(obj_path),
        global_scale=0.01,
        forward_axis="NEGATIVE_Z",
        up_axis="Y",
        use_split_objects=True,
        use_split_groups=False,
    )

    fast_gi = bool(spec.get("fast_gi_mode", False))
    upgrade_materials_to_pbr(enable_bevel=not fast_gi)
    sky_mode = setup_world_daylight()
    glare_mode = setup_compositor_glare()
    n_portals = build_daylight_portals(spec.get("daylight_portals", []))
    n_lights = build_architectural_lights(lights_json, lighting_yaml_map)

    backend = configure_cycles_gpu(
        samples=int(spec.get("samples", 96)),
        adaptive_threshold=float(spec.get("adaptive_threshold", 0.022)),
        denoise_prefilter=str(spec.get("denoise_prefilter", "ACCURATE")),
        fast_gi_mode=fast_gi,
    )

    # Create render camera
    cam_data = bpy.data.cameras.new("RenderCam")
    cam_data.sensor_fit = "HORIZONTAL"
    cam_data.clip_start = 0.05
    cam_data.clip_end = 120.0
    cam_obj = bpy.data.objects.new("RenderCam", cam_data)
    bpy.context.scene.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj

    print(
        f"[BLENDER {bpy.app.version_string}] Scene ready in {time.perf_counter() - t0:.2f}s | "
        f"Objects: {len(bpy.data.objects)} | Materials: {len(bpy.data.materials)} | "
        f"Lights: {n_lights} (+{n_portals} portals) | Sky: {sky_mode} | Glare: {glare_mode} | Backend: {backend}",
        flush=True,
    )

    scene = bpy.context.scene
    cur_mode = None
    cur_res = (0, 0)
    views = spec.get("views", [])
    total = len(views)

    for idx, v in enumerate(views, 1):
        tv = time.perf_counter()
        out_path = Path(v["output"]).resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)

        w = int(v.get("width", spec.get("width", 900)))
        h = int(v.get("height", spec.get("height", 620)))
        if (w, h) != cur_res:
            scene.render.resolution_x = w
            scene.render.resolution_y = h
            scene.render.resolution_percentage = 100
            cur_res = (w, h)

        mode = str(v.get("mode", "interior"))
        if mode != cur_mode:
            apply_visibility_mode(mode)
            cur_mode = mode

        # Update camera pose & horizontal FOV
        cam_obj.location = sh3d_pos_to_blender(v["x"], v["y"], v["z"])
        yaw_rad = float(v["yaw_rad"]) if "yaw_rad" in v else math.radians(float(v["yaw_deg"]))
        pitch_rad = float(v["pitch_rad"]) if "pitch_rad" in v else math.radians(float(v["pitch_deg"]))
        fov_rad = float(v["fov_rad"]) if "fov_rad" in v else math.radians(float(v["fov_deg"]))
        cam_obj.rotation_euler = sh3d_cam_rot_to_blender(yaw_rad, pitch_rad)
        cam_data.angle = fov_rad

        scene.render.filepath = str(out_path)
        bpy.ops.render.render(write_still=True)
        dt = time.perf_counter() - tv
        print(f"[BLENDER] [{idx}/{total}] Rendered {out_path.name} ({w}x{h}, {mode}) in {dt:.2f}s", flush=True)

    save_blend = spec.get("save_blend_path")
    if save_blend:
        blend_out = Path(save_blend).resolve()
        blend_out.parent.mkdir(parents=True, exist_ok=True)
        apply_visibility_mode("interior")
        bpy.ops.wm.save_as_mainfile(filepath=str(blend_out), compress=True)
        print(f"[BLENDER] Saved ready-to-walk 3D Blender scene -> {blend_out}", flush=True)


if __name__ == "__main__":
    main()
