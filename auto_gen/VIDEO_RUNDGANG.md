# Wohnungsrundgang-Video für Handy-Bildschirme (`9:16` Full-HD MP4 via Blender 4.3 GPU)

Anleitung zur manuellen (On-Demand-)Erzeugung des vertikalen **`9:16`-Smartphone-Rundgang-Videos** (`1080 × 1920`, H.264 MP4, ohne optische Zwischenbildberechnung) durch das gesamte Dachgeschoss (`Clemensstr. 73 – DG`) mit der **Sweet Home 3D → Blender 4.3 Cycles GPU (`Intel Arc oneAPI` + `OpenImageDenoise`)**-Pipeline.

> **Wichtig:** Der Video-Modus (`scripts/render_blender.py --video`) ist bewusst **eigenständig (On-Demand)** gehalten und wird **niemals automatisch** bei Änderungen an den YAML-Dateien oder durch [`yaml_to_sh3d.py`](yaml_to_sh3d.py), [`scripts/check_sh3d_native.py`](scripts/check_sh3d_native.py) bzw. `scripts/render_blender.py --photos` ausgeführt.

---

## 1. Schnellstart (Video mit Blender GPU erzeugen)

Im Projektordner `C:\repos\sweet_home\auto_gen` ausführen:

```powershell
# 1. Standard-Rundgang via Blender 5.3 Cycles GPU + OIDN (1080x1920, 49,3 s @ 12 fps):
uv run python scripts/render_blender.py --video

# 2. Zusätzliches ausführlicheres 40-Sekunden-Video durch ALLE 9 Räume (1080x1920, exakt 40,0 s @ 15 fps, 576x1024 / 24 Samples):
uv run python scripts/render_blender.py --video --video-route detailed_40s
```

Ausgabedateien (`9:16` Full-HD `1080 × 1920`, `H.264 High Profile`, `CRF 24`, `yuv420p`, `+faststart`, ohne `minterpolate`):
- **`plans_converted/rundgang_wohnung_handy.mp4`** (`49,3 s @ 12 fps`) – Standard-Wohnungsrundgang.
- **`plans_converted/rundgang_wohnung_ausfuehrlich_40s.mp4`** (`40,0 s @ 15 fps`, `576 × 1024` / `24 Samples`) – **Ausführlicherer 40-Sekunden-Rundgang**, der zusätzlich direkt **in `priv. Arbeiten` und `WC` hineingeht** (Weidenkorb am Fenster, runder LED-Spiegel, `Skygres Bianco`), in der Küche den **Eichen-Dachschrägenschrank** nah zeigt, im Bad die **eingeschalteten Gauben- und Dusch-Spots** samt Dachschrägen-LED-Spiegelschrank einfängt, im Schlafzimmer den **umgezogenen historischen Gründerzeit-Schrank** und das **Ehrenkind-Hausbett `Lille`** zeigt und in `Kind 1` sowie `Kind 2` jeweils auch auf die `PAX`-Schrankwände schwenkt.

---

## 2. Qualitätsstufen & Optionen (`scripts/render_blender.py --video`)

| Preset (`--video-quality`) | Cycles-GPU-Auflösung | Samples + OIDN | Native FPS (ohne Interpolation) | Ausgabe-Video | Dauer (Intel Arc 140T GPU) |
|---|---:|---:|---:|---|---:|
| `preview` | `450 × 800` | `16` + OIDN | `8 fps` (`390` Frames) | `1080 × 1920 @ 8 fps` | **ca. 8 – 10 Min.** |
| `standard` | `540 × 960` | `20` + OIDN | `10 fps` (`488` Frames) | `1080 × 1920 @ 10 fps` | **ca. 14 – 17 Min.** |
| `high` *(Default Standard)* | `540 × 960` | `22` + OIDN | `12 fps` (`592` Frames) | `1080 × 1920 @ 12 fps` | **ca. 18 – 22 Min.** |
| `detailed` *(Default 40s)* | `576 × 1024` | `24` + OIDN | `15 fps` (`600` Frames) | `1080 × 1920 @ 15 fps` | **ca. 22 – 26 Min.** |
| `ultra` | `720 × 1280` | `32` + OIDN | `15 fps` (`732` Frames) | `1080 × 1920 @ 15 fps` | **ca. 40 – 50 Min.** |

> **CPU-Fallback ohne Blender:** Das bisherige reine Sweet-Home-3D-Java/Sunflow-Skript [`scripts/render_walkthrough_video.py`](scripts/render_walkthrough_video.py) bleibt weiterhin als Fallback erhalten, während `WALKTHROUGH_KEYFRAMES` und `prepare_walkthrough_temp_sh3d()` von beiden Pipelines gemeinsam genutzt werden.

---

## 3. Kameraroute durch die Wohnung (`48,8 s`)

Der Rundgang nutzt eine überschwingungsfreie, $C^1$-stetige **PCHIP-Spline-Interpolation** (`WALKTHROUGH_KEYFRAMES` in [`scripts/render_walkthrough_video.py`](scripts/render_walkthrough_video.py)) und führt durch **alle Räume**:

1. **`0,0 – 3,3 s` – Flur (Westgang)**: Start am Wohnungseingang mit Blick entlang der wandgerichteten Messing-Lichtvoute (`Wi-VO_GI-ME`), weißen `8 cm` Berliner Randleisten, Fischgrätparkett mit Fries und weißen historischen Gründerzeit-Türen.
2. **`3,3 – 6,5 s` – Eintritt Küche / Wohnen (`Türe G`)**: Gang durch die geöffnete Gründerzeittür `Türe G` vorbei an der weiß wangierten Kücheninsel.
3. **`6,5 – 10,8 s` – Loggia / Dachterrasse (`+10 cm` Boden, Dachüberstand & Holzbank)**: Durch die geöffnete zweiflügelige Terrassentür `+10 cm` hinauf auf den erhöhten Holzrostboden mit zurückversetzter Westwand auf Küchenwand-Flucht, Dachüberstand, eingebauter Lärchen-Holzbank, waagrechter Lärchen-Wandverkleidung und rundem Bistro-Marmortisch samt 4 Bistrostühlen.
4. **`10,8 – 16,6 s` – Küchenzeile & Spüleninsel**: Blick auf die `Dekton REM`-Arbeitsplatte und `50 cm`-Rückwand, schlanke Edelstahlarmatur, schwarze Insel-Pendelleuchten und das geölte Eiche-Wandregalbrett mit Unterbau-LED und den 3 Deko-Objekten (inkl. von unten angestrahlter Alabaster-Vase).
5. **`16,6 – 23,8 s` – Essplatz, `6 × 4`-Atelierfenster & Wohnzimmer**: Vorbei am `SKOGSTA`-Esstisch und `3 × 2 m` Jansen-Stahl-Atelierfenster (`Nero Assoluto`-Fensterbrett, `90 cm` / `120 cm` Seitenschrägen, `DB 703`-Stahlträger) mit Schwenk über 65"-TV auf hellem Sideboard, mattes Petrol-Cord-Sofa `Cosima`, `190 cm`-Einbauregal und `LEDA Corna PS` Kaminofen.
6. **`23,8 – 28,1 s` – Flur, `priv. Arbeiten` (`Türe C`) & `WC` (`Türe E`)**: Rückkehr in den Flur mit Blick durch die geöffneten Türen in das Arbeitszimmer sowie in das Gäste-WC (`22°`-Decke, Fassadenfenster rechts ohne Kreuz, `110 cm`-Abkofferung, runder `Ø 60 cm`-Spiegel mit eingebautem LED-Randlicht, beigefarbener `Designfabrik Hamburg`-Seifenspender, Bestands-Holzbalken hell, neutrale Greige-Bodenfliesen, senkrechte Stäbchenfliesen & `hansgrohe AddStoris` Weiß matt mit WC-Bürste an der Südwand).
7. **`28,1 – 34,6 s` – Bad (`Türe D`)**: Eintritt unter die auf `237 cm` abgehängte Decke; Blick auf `100 × 100 cm` Riffelglas-Dusche (`60 × 60 cm` Greige-Wandfliesen), dunklen Bestands-Holzbalken, freistehende `DuraSenja`-Wanne, `90 cm`-Doppelwaschtisch mit beigefarbenem Seifenspender, gaubenbündigem Spiegelschrank & `hansgrohe AddStoris` Weiß matt.
8. **`34,6 – 40,7 s` – Schlafzimmer (`Türe B`)**: Gang in das Schlafzimmer mit beiden Nord-Schleppgauben, 2× IKEA `TROFAST`-Raumteilern unter den Dachschrägen, `TICAA`-Hochbett mit Rutsche, `KURA`-Baldachinbett und nach oben gerichteten `Vi-QU`-Türleuchten.
9. **`40,7 – 45,9 s` – Kind 1 (`Türe A`)**: Blick auf das `180 × 200 cm` Doppelbett neben dem dunklen Bestands-Holzbalken, den antiken Gründerzeit-Kleiderschrank an der Ostwand und die `3,00 m` weiße `PAX`-Schrankwand.
10. **`45,9 – 48,8 s` – Kind 2 (`Türe F`)**: Abschluss am hellen Bestands-Holzbalken vorbei auf den `1,50 m` `PAX`-Schrank in heller Holzoptik (4 Schubladen + Türe, schwarze Knopfgriffe) und die Süd-Schleppgaube.

---

## 4. Technische Funktionsweise der Blender-Video-Pipeline

- **Geöffnete Türen ohne Änderung der Original-`.sh3d`**: `prepare_walkthrough_temp_sh3d()` erzeugt im Temp-Ordner eine temporäre `.sh3d`, in der bei allen Innentüren (`door_a` .. `door_g`) und der `Terrassentür` nur die beweglichen Türflügel-/Glas-/Drücker-Gruppen (`*_on_hinge_*`, `sweethome3d_window_pane`) ausgeblendet werden, während die profilierten weißen Gründerzeit-Zargen, Bekrönungen und Wanddurchbrüche 1:1 erhalten bleiben.
- **Persistenter GPU-VRAM-Modus (`use_persistent_data = True`)**: `Sh3dBlenderExporter.java` exportiert die temporäre `.sh3d` einmalig nach OBJ/MTL + `scene_lights.json`; Blender 4.3 lädt Meshes, BVH-Beschleunigungsstruktur, 161 PBR-Materialien und alle Texturen **nur ein einziges Mal** in den Speicher der Intel Arc 140T GPU (`16 GB` VRAM) und rendert anschließend alle 586 Frames rauschfrei mit `OpenImageDenoise` (`RGB_ALBEDO_NORMAL`).
- **FFmpeg-Encoding (`1080 × 1920` ohne optische Zwischenbildberechnung)**: Skaliert die rauschfreien GPU-Frames per `Lanczos` + `unsharp` auf `1080 × 1920` und encodiert mit `libx264` (`CRF 24`, `-maxrate 4200k`, `yuv420p`, `+faststart`) ohne `minterpolate` (keinerlei Warping-Artefakte an Türprofilen, Fischgrätparkett oder Riffelglas).
