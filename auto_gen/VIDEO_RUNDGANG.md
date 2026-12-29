# Wohnungsrundgang-Video für Handy-Bildschirme (`9:16` Full-HD MP4)

Anleitung zur manuellen (On-Demand-)Erzeugung des vertikalen **`9:16`-Smartphone-Rundgang-Videos** (`1080 × 1920`, `30 fps`, H.264 MP4) durch das gesamte Dachgeschoss (`Clemensstr. 73 – DG`).

> **Wichtig:** Das Video-Skript [`scripts/render_walkthrough_video.py`](scripts/render_walkthrough_video.py) ist bewusst **eigenständig (Standalone)** gehalten und wird **niemals automatisch** bei Änderungen an den YAML-Dateien oder durch [`yaml_to_sh3d.py`](yaml_to_sh3d.py), [`scripts/check_sh3d_native.py`](scripts/check_sh3d_native.py) bzw. [`scripts/render_living_proposals.py`](scripts/render_living_proposals.py) ausgeführt.

---

## 1. Schnellstart (Video erzeugen)

Im Projektordner `C:\repos\sweet_home\auto_gen` ausführen:

```powershell
# Empfohlene Standardqualität (1080x1920 @ 30 fps, H.264 MP4, ca. 15–18 Min. auf 16 Kernen):
uv run python scripts/render_walkthrough_video.py

# Alternativ direkt über die virtuelle Umgebung:
.\.venv\Scripts\python.exe scripts\render_walkthrough_video.py
```

Standard-Ausgabedatei:
- **`plans_converted/rundgang_wohnung_handy.mp4`** (`1080 × 1920` Hochformat `9:16`, reine nativ gerenderte Frames ohne optische Zwischenbildberechnung, `H.264 High Profile`, `CRF 24`, max. `4,2 Mbit/s`, `yuv420p`, `-movflags +faststart` für sofortiges Abspielen auf iPhone, Android, WhatsApp/Signal/Telegram).

---

## 2. Qualitätsstufen & Optionen

| Preset (`--quality`) | Raytracing-Auflösung | Native FPS (ohne Interpolation) | Ausgabe-Video | Geschätzte Dauer (16 Kerne) | Einsatzzweck |
|---|---:|---:|---|---:|---|
| `preview` | `360 × 640` | `6 fps` (`293` Frames) | `1080 × 1920 @ 6 fps` | **ca. 8 – 10 Min.** | Schneller Test nach Kamerapfad- oder Möbeländerungen |
| `standard` *(Default)* | `450 × 800` | `10 fps` (`488` Frames) | `1080 × 1920 @ 10 fps` | **ca. 45 – 50 Min.** | Ausgewogene Qualität ohne optische Verzerrungsartefakte |
| `high` | `540 × 960` | `15 fps` (`732` Frames) | `1080 × 1920 @ 15 fps` | **ca. 75 – 90 Min.** | Maximale Detailzeichnung & flüssige Kamerafahrt |

### Unterbrechen & nahtlos Fortsetzen (`--frames-dir`)
Wenn ein Lauf unterbrochen werden soll und später **ohne Neuberechnung bereits fertiger Einzelbilder** fortgesetzt werden soll, einfach ein festes Frame-Cache-Verzeichnis angeben:

```powershell
# Startet oder setzt nahtlos beim nächsten fehlenden Frame fort:
uv run python scripts/render_walkthrough_video.py --frames-dir plans_converted/.walkthrough_frames_cache
```
> Hinweis: Nach grundlegenden Modell- oder Möbeländerungen in der `.sh3d`-Datei sollte der Cache-Ordner `plans_converted/.walkthrough_frames_cache` vor einem neuen Lauf gelöscht werden, damit alle Frames den aktuellen Stand zeigen.

### Weitere CLI-Parameter
```powershell
uv run python scripts/render_walkthrough_video.py `
  plans_converted/clemensstr_73_grundriss_dg.sh3d `
  --output plans_converted/rundgang_wohnung_handy.mp4 `
  --quality standard `
  --workers 1 `
  --keep-frames
```
- **`sh3d_input`** *(optional)*: Beliebige `.sh3d`-Datei – funktioniert z. B. auch für jede der 6 Wohnzimmer-Varianten (`plans_converted/variants_living/vorschlag_1.sh3d` .. `vorschlag_6.sh3d`).
- **`-o` / `--output`**: Zielpfad der `.mp4`-Datei.
- **`--workers`**: Anzahl persistenter JVM-Prozesse (Default `1` mit `-Xmx3584m` und `18` High-QoS-Threads lastet alle `16/16` logischen Prozessoren ohne mehrfachen RAM-Verbrauch voll aus).
- **`--keep-frames`**: Speichert die gerenderten Einzel-PNGs nach dem MP4-Encoding in `<output>.frames/`.

---

## 3. Kameraroute durch die Wohnung (`48,8 s`)

Der Rundgang nutzt eine überschwingungsfreie, $C^1$-stetige **PCHIP-Spline-Interpolation** (`WALKTHROUGH_KEYFRAMES` in [`scripts/render_walkthrough_video.py`](scripts/render_walkthrough_video.py)) und führt durch **alle 9 Räume**:

1. **`0,0 – 3,3 s` – Flur (Westgang)**: Start am Wohnungseingang mit Blick entlang der wandgerichteten Messing-Lichtvoute (`Wi-VO_GI-ME`), weißen `8 cm` Berliner Randleisten, Fischgrätparkett mit Fries und weißen historischen Gründerzeit-Türen.
2. **`3,3 – 6,5 s` – Eintritt Küche / Wohnen (`Türe G`)**: Gang durch die geöffnete Gründerzeittür `Türe G` vorbei an der weiß wangierten Kücheninsel.
3. **`6,5 – 10,8 s` – Loggia / Dachterrasse (`+10 cm` Boden, Dachüberstand & Holzbank)**: Durch die geöffnete zweiflügelige Terrassentür `+10 cm` hinauf auf den erhöhten Holzrostboden mit zurückversetzter Westwand auf Küchenwand-Flucht, Dachüberstand, eingebauter Lärchen-Holzbank, waagrechter Lärchen-Wandverkleidung und rundem Bistro-Marmortisch samt 4 Bistrostühlen.
4. **`10,8 – 16,6 s` – Küchenzeile & Spüleninsel**: Blick auf die `Dekton REM`-Arbeitsplatte und `50 cm`-Rückwand, schlanke Edelstahlarmatur, schwarze Insel-Pendelleuchten und das geölte Eiche-Wandregalbrett mit Unterbau-LED und den 3 Deko-Objekten (inkl. von unten angestrahlter Alabaster-Vase).
5. **`16,6 – 23,8 s` – Essplatz, `6 × 4`-Atelierfenster & Wohnzimmer**: Vorbei am `SKOGSTA`-Esstisch und `3 × 2 m` Jansen-Stahl-Atelierfenster (`Nero Assoluto`-Fensterbrett, `90 cm` / `120 cm` Seitenschrägen, `DB 703`-Stahlträger) mit Schwenk über 65"-TV auf hellem Sideboard, mattes Petrol-Cord-Sofa `Cosima`, `190 cm`-Einbauregal und `LEDA Corna PS` Kaminofen.
6. **`23,8 – 28,1 s` – Flur, `priv. Arbeiten` (`Türe C`) & `WC` (`Türe E`)**: Rückkehr in den Flur mit Blick durch die geöffneten Türen in das Arbeitszimmer (Schreibtisch, Bürostuhl, Regal, Süd-Gaube) sowie in das Gäste-WC (`22°`-Decke, Fassadenfenster rechts ohne Kreuz, `110 cm`-Abkofferung mit Drückerplatte oben, neutrale Greige-Bodenfliesen, senkrechte Stäbchenfliesen & `hansgrohe AddStoris` Weiß matt).
7. **`28,1 – 34,6 s` – Bad (`Türe D`)**: Eintritt unter die auf `237 cm` abgehängte Decke mit bündigen Spots; Blick auf `100 × 100 cm` Riffelglas-Dusche (neutrale `60 × 60 cm` Greige-Wandfliesen), Handtuchheizkörper, freistehende `DuraSenja`-Wanne, `90 cm`-Doppelwaschtisch mit gaubenbündigem Spiegelschrank & `hansgrohe AddStoris` Weiß matt.
8. **`34,6 – 40,7 s` – Schlafzimmer (`Türe B`)**: Gang in das Schlafzimmer mit freiem Blick auf beide Nord-Schleppgauben, die **2× IKEA `TROFAST`-Raumteiler (`93 × 44 × 91 cm`, Kiefer weiß gebeizt / 9 weiße Boxen) unter den beiden großen `40,36°`-Dachschrägen**, `TICAA`-Hochbett mit Rutsche und `KURA`-Baldachinbett.
9. **`40,7 – 45,9 s` – Kind 1 (`Türe A`)**: Blick auf das direkt neben den dunklen Bestands-Holzbalken geschobene `180 × 200 cm` Doppelbett, den antiken Gründerzeit-Kleiderschrank an der Ostwand und die `3,00 m` weiße `PAX`-Schrankwand.
10. **`45,9 – 48,8 s` – Kind 2 (`Türe F`)**: Abschluss mit Blick auf den `1,50 m` `PAX`-Schrank in heller Holzoptik (4 Schubladen + Türe, schwarze Knopfgriffe) und die helle Süd-Schleppgaube.

---

## 4. Technische Funktionsweise

- **Geöffnete Türen ohne Änderung der Original-`.sh3d`**: `prepare_walkthrough_temp_sh3d()` erzeugt im Temp-Ordner eine temporäre Kopie der `.sh3d`, in der bei allen Innentüren (`door_a` .. `door_g`) und der `Terrassentür` nur die beweglichen Türflügel-/Glas-/Drücker-Gruppen (`*_on_hinge_*`, `sweethome3d_window_pane`) ausgeblendet werden, während die profilierten weißen Gründerzeit-Zargen, Bekrönungen und Wanddurchbrüche 1:1 erhalten bleiben.
- **16/16-Kern-Raytracing & räumliches Light-Culling ([`scripts/Sh3dWalkthroughRenderer.java`](scripts/Sh3dWalkthroughRenderer.java))**:
  - Deaktiviert Windows-11-`EcoQoS` (`ProcessPowerThrottling`) bei regulärer `NORMAL_PRIORITY_CLASS` (alle `6` P-Kerne + `8` E-Kerne aktiv, System & IDE bleiben flüssig bedienbar) und weckt über Thread-Affinität gezielt die `2` `LP-E`-Kerne für Sunflow-`BucketThread`s auf (`16/16` logische Prozessoren).
  - Konsolidiert fein unterteilte LED-Linienlichter unter Beibehaltung der exakt gleichen Gesamtleistung (`power`) und filtert pro Frame auf Lichtquellen im Umkreis von `8,0 m` um die Kamera.
- **FFmpeg-Postprocessing (`1080 × 1920` ohne optische Zwischenbildberechnung)**: Nutzt das über `imageio-ffmpeg` in `.venv` enthaltene `ffmpeg`-Binary (kein separates System-Install nötig) für sanftes 3D-Denoising (`hqdn3d`) und scharfes `Lanczos`-Upscaling auf `1080 × 1920` direkt aus den nativen Raytracing-Frames (ohne `minterpolate`, daher keinerlei Warping-Artefakte an feinen Linien wie Riffelglas oder Türprofilen).
