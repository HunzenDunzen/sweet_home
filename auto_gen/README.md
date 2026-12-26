# Grundriss-Konvertierung nach Sweet Home 3D (`auto_gen`)

Werkzeugkette zur präzisen Konvertierung von CAD-Vektor-Grundrissen (PDF) über ein lesbares **YAML-Zwischenformat** in valide **Sweet Home 3D (`.sh3d`)**-Projektdateien inklusive **`Home.xml`-Validierung** und visuellen Kontrollskripten.

---

## Überblick & Pipeline

```text
PDF-Grundriss (1:50 Vektor-CAD)
   │  (scripts/inspect_pdf_vectors.py)
   ▼
YAML-Grundrissmodell (plans_converted/*.yaml)
   │  ├─► PDF-Overlay- & Flächenkontrolle (scripts/check_pdf_overlay.py)
   │  ▼
   ├─► Home.xml Zwischenformat (plans_converted/*.Home.xml)
   │      └─► DTD- & Semantik-Validierung (SweetHome3D.dtd + Topologie-Checks)
   ▼
Sweet Home 3D Archiv (plans_converted/*.sh3d)
      └─► Nativer Sweet-Home-3D-Engine- & 2D-Render-Check (scripts/check_sh3d_native.py)
```

### Aktueller Projektumfang (`Clemensstr. 73 – Grundriss DG`)
- **Vollständiges 3D-Dachgeschossmodell mit exakten Dachschrägen & Schleppgauben** (in 3 Sweet-Home-3D-Ebenen gegliedert: `Dachgeschoss`, `Dachschrägen & Gauben (3D)` sowie einblendbare `Ziegeldach Außenhaut`):
  - **Hauptdach**: **40,36°** Dachneigung (`tan = 0,85`), Firstachse bei `y = 785,0 cm`, lichte Höhe **466,0 cm**, Kniestock / Abseiten **98,0 cm** (`Schnitt A-A`, `B-B`, `C-C`).
  - **6 Schleppgauben mit Kupferverkleidung** (3 Nord, 3 Süd): **10,0°** Dachneigung, lichte Frontwandhöhe **238,0 cm**, Gaubenfenster `BRH = 98,0 cm`, `H = 135,0 cm`, innen mit exakt verschnittenen weißen **10°-Gaubendecken** und hängenden dreieckigen **Gaubenwangen** bis in die 40,36°-Dachschräge (`Detailplan Nr. 7 - Gaube`), außen mit `32,1 cm` starkem Stehfalz-Kupferdach, Frontblende und dreieckigen Kupferwangen.
  - **Flur & Bad Süd**: Feuerhemmende abgehängte GK-Unterdecke auf **257,0 cm** (`Schnitt B-B`).
  - **Quergiebel (`Wohnen / Essen / Kochen` Süd)**: 40,36°-Schräge vom First bis `y = 1026,8 cm`, ab dort waagerechte Decke auf **265,0 cm** (`Schnitt C-C`); 3 m Jansen-Stahl-Atelierfenster (`BRH = 83,0 cm`, `H = 145,0 cm`).
  - **Dachterrasse**: Brüstung Nord **110,0 cm**, Terrassentür `BRH = 12,0 cm` (über Stufenkonvektor), `H = 221,0 cm`.
  - **7 Dachflächenfenster (`DFF`)**: Geneigte 3D-Oberlichter (`69 × 119 cm` in der 40,36°-Dachschräge, `70 × 93,5 cm` in der 2D-Projektion) mit echten 3D-Deckenlaibungen, RAL-9016-Rahmen und Klarglas.
- **Oberflächen & Materialien**:
  - **Wände & Decken**: Gestrichen (mattweiß, `#F1F0EA`).
  - **Türen & Türrahmen**: Lackiert in **RAL 9016 Verkehrsweiß** (`#F1F0EA`, seidenmatt `shininess = 0.18`).
  - **Boden**: **Parkett Fischgrät mit Fries, Eiche massiv (um 90° gedrehtes Verlegemuster)** – raumgenau berechnete Texturen mit umlaufendem 14 cm Eichenfries entlang aller Wände/Gauben, 1,5 cm dunkler Räuchereiche-Ader und 45°-Fischgrätstäben (`10 × 50 cm`); Terrasse mit Holzrost.
- **Modulare Einrichtung & Küchenplanung (`includes:`, rekursiv aufgelöst)**:
  - **Küche (`plans_converted/kueche_familie_haupt.yaml`)**: Maßstabsgetreu aus `plans/Installationsplan Küche Familie Haupt.pdf` extrahierte **Schüller 2026 `SAA Salona`**-Küche (Front `K102L Weiß matt AFP`, `410 Bügelgriff Bronzefarben dunkel`), mit prozeduraler **Cosentino `Dekton REM`**-Arbeitsplattentextur (cremeweißer Stein mit feiner braun-goldener Marmorierung, Arbeitshöhe `94 cm`), 5,53 m Ost-Wandzeile sowie freistehender **Spüleninsel mit Sitztheke** (`203,2 × 118,5 × 94,0 cm`).
  - **Wohnzimmer (`plans_converted/furniture_living_room.yaml`)**: Bindet modular **`plans_converted/couch_cosima.yaml`** (**Bolia `Cosima Eckmodul - Gross`**, Kombi aus linkem und rechtem Modul à `153 × 123 × 66 cm` = `306 × 123 × 66 cm`, bezogen mit **Cord-Stoff in Petrol** `#144852`) ein und ergänzt ein **Eiche-Massivholz-Sideboard (`175 × 44 × 58 cm`) mit 58-Zoll-Fernseher (`16:9 4K`)**.
- **Ohne Schlafgalerien**: Die gestrichelten Schlafgalerien und Leitern in *Kind 1* und *Kind 2* sind gemäß Vorgabe ausgeklammert.

---

## Verzeichnisstruktur

```text
auto_gen/
├── plans/                                         # Quell-PDFs (Grundriss DG & Schnitte A-A, B-B, C-C)
├── plans_converted/
│   ├── clemensstr_73_grundriss_dg.yaml            # Haupt-Grundriss- & Dachschrägenmodell (bindet Teil-YAMLs via includes ein)
│   ├── kueche_familie_haupt.yaml                  # Modulare Küchen-YAML (Schüller SAA Salona, Arbeitsplatte Dekton REM)
│   ├── furniture_living_room.yaml                 # Modulare Wohnzimmer-YAML (bindet couch_cosima.yaml ein + Sideboard & 58"-TV)
│   ├── couch_cosima.yaml                          # Modulare Sofa-YAML (Bolia Cosima Eckmodul Gross links+rechts, Cord Petrol)
│   ├── clemensstr_73_grundriss_dg.Home.xml        # Validiertes Sweet-Home-3D-XML-Zwischenformat
│   ├── clemensstr_73_grundriss_dg.sh3d            # Fertiges Sweet-Home-3D-Projektarchiv
│   ├── clemensstr_73_grundriss_dg.overlay.png     # Kontrollbild: YAML-Geometrie über Original-PDF
│   ├── clemensstr_73_grundriss_dg.sh3d_plan.png   # Kontrollbild: 2D-Ansicht direkt aus Sweet Home 3D
│   ├── clemensstr_73_grundriss_dg.sh3d_3d_top.png # Kontrollbild: 3D-Vogelperspektive (Cutaway mit Gauben)
│   ├── clemensstr_73_grundriss_dg.sh3d_3d_interior.png # Kontrollbild: 3D-Innenansicht Wohnen / Küche / Cosima / TV
│   ├── clemensstr_73_grundriss_dg.sh3d_3d_gauben.png   # Kontrollbild: 3D-Innenansicht Schleppgauben & Dachschräge
│   └── clemensstr_73_grundriss_dg.sh3d_3d_roof.png     # Kontrollbild: 3D-Außenansicht Ziegeldach, Quergiebel & Gauben
├── scripts/
│   ├── check_pdf_overlay.py                       # Flächen-/Umfangskontrolle & PDF-Overlay-Generator
│   ├── check_sh3d_native.py                       # Nativer Ladetest & 2D/3D-Renderer über SweetHome3D.jar
│   ├── Sh3dNativeCheck.java                       # Java-Hilfsklasse für HomeRecorder, PlanComponent & PhotoRenderer
│   └── inspect_pdf_vectors.py                     # Analyse-CLI für Vektorlinien, Türbögen & Maßstab im PDF
├── src/auto_gen/
│   ├── __init__.py
│   ├── models_3d.py                               # Prozedurale 3D-OBJ-Modelle (Schüller-Küchenmodule & Bolia Cosima Sofa)
│   ├── textures.py                                # Prozeduraler Texturgenerator (Fischgrät-Parkett mit Fries, Holzrost)
│   ├── yaml_to_sh3d.py                            # Kernlogik: YAML (+ includes) -> Home.xml -> .sh3d + XML-Validator
│   └── SweetHome3D.dtd                            # Offizielles DTD-Schema (inkl. Syntaxkorrektur für libxml2)
├── yaml_to_sh3d.py                                # Direkt ausführbares CLI-Skript
└── pyproject.toml                                 # Python-Abhängigkeiten (uv: pyyaml, lxml, pymupdf, numpy)
```

---

## Koordinatensystem & Maßstab

- **Einheit**: Zentimeter (`cm`), passend zur internen Einheit von Sweet Home 3D.
- **Achsenorientierung**:
  - Ursprung `(0, 0)` an der äußeren Nord-West-Ecke (oben links) des Gebäudes
  - `+X` nach rechts (**Ost**)
  - `+Y` nach unten (**Süd**) – identisch zur 2D-Planansicht in PDF und Sweet Home 3D
- **Exakte PDF-Umrechnung (Maßstab 1:50)**:
  $$\text{1 PDF-Punkt} = \frac{25{,}4\text{ mm}}{72} \cdot 50 = \frac{127}{72}\text{ cm} \approx 1{,}76388889\text{ cm}$$

---

## YAML-Formatbeschreibung

Eine Grundriss-YAML-Datei besteht aus folgenden Sektionen:

### 1. `metadata`
Name, Quell-PDF, Maßstab (`1:50`) und die exakte Rücktransformation (`pt_to_cm`, `origin_pt`) für PDF-Overlays.

### 2. `walls` (Wände, Gaubenwangen, Kamine & Schächte)
Jede Wand wird über ihre **Wandmittelachse** und **Wandstärke** definiert:
```yaml
- id: w_bad_flur_door
  x_start: 320.6
  y_start: 646.7
  x_end: 585.0
  y_end: 646.7
  thickness: 15.0
  kind: interior_drywall
  comment: Wand Bad / Flur (mit Türe D)
```
> Optional für spätere Dachschrägen: `height` und `height_at_end` (in `cm`).  
> Sich treffende Wandenden werden vom Konverter automatisch paarweise über `wallAtStart` / `wallAtEnd` auf Gehrung verbunden (massive Kamin-/Schachtblöcke `kind: chimney | shaft` werden davon ausgenommen, damit dünne Trockenbauwände keine verzerrten Gehrungsschnitte erhalten).

### 3. `doors` (Türen)
Position `(x, y)` auf der Wandachse, Rohbaubreite `width`, `wall_thickness`, `wall_orientation` (`horizontal` | `vertical`), Anschlagseite (`hinge`: `west` | `east` | `north` | `south` | `double`) und Öffnungsrichtung (`swing_towards`):
- Unterstützte `kind`-Werte: `interior_door`, `front_door`, `terrace_double_door`.
- Der Konverter berechnet daraus automatisch Drehwinkel (`angle`), Spiegelung (`modelMirrored`), Türblatt-`<sash>`-Bögen sowie den senkrechten Versatz zur Wandachse, sodass der Wanddurchbruch (`cutOutShape`) exakt mittig in der Wand sitzt.

### 4. `windows` & `roof_windows` (Fassaden-/Gaubenfenster & Dachflächenfenster)
- `windows`: Wandgebundene Fenster (`kind: double_window | atelier_window`) mit `x`, `y`, `width`, `wall_thickness`, `wall_orientation` und Außenrichtung `facing` (`north` | `south` | `east` | `west`).
- `roof_windows`: Dachflächenfenster (`DFF`, `70 × 93,5 cm`) mit `x`, `y`, `width`, `depth`. Solange Dachflächen/Höhen ignoriert werden, erzeugt der Konverter dafür gestrichelte 2D-`<polyline>`-Markierungen samt `<label>` (`DFF`) analog zum Architektenplan.

### 5. `rooms` (Räume)
Geschlossene Raumpolygone (`points: [[x, y], ...]`), Bodenmaterial (`floor_material` für automatische Farbzuordnung Parkett / Fliese / Holzrost) sowie optionale Referenzflächen (`area_plan_living_m2`, `area_plan_floor_m2`) für das Kontrollskript.

### 6. `fixtures` (Sanitär, Heizkörper, Kaminofen, Einbauten)
Einrichtungs- und Sanitärgegenstände mit Mittelpunkt `(x, y)`, `width`, `depth` und `angle_deg`.
- Unterstützte `kind`-Werte: `bathtub`, `shower`, `toilet`, `washbasin`, `washer_dryer`, `radiator`, `radiator_step`, `towel_radiator`, `wood_stove`, `wardrobe`.

---

## Benutzung & Kontrollskripte

Alle Befehle werden im Ordner `auto_gen` über `uv run` ausgeführt:

### 1. YAML nach `.sh3d` konvertieren (inkl. `Home.xml`-Validierung)
```powershell
uv run python yaml_to_sh3d.py plans_converted/clemensstr_73_grundriss_dg.yaml
```
Optional kann eine bestehende `Home.xml`-Datei auch isoliert geprüft werden:
```powershell
uv run python yaml_to_sh3d.py --check-only plans_converted/clemensstr_73_grundriss_dg.Home.xml
```
**Was dabei geprüft wird:**
- **DTD-Validierung**: Strikte Prüfung gegen `src/auto_gen/SweetHome3D.dtd` mittels `lxml.etree.DTD` (Elementreihenfolge, Pflichtattribute, eindeutige XML-`ID`s und gültige `IDREF`-Wandverweise).
- **Semantische & geometrische Prüfung**: Endliche Koordinaten, Wandlängen/-stärken `> 0`, Abstand verbundener Wandenden `<= 1 cm`, nicht-degenerierte Raumpolygone, Wandnähe aller `doorOrWindow`-Elemente sowie Bytegrößen-Abgleich (`modelSize`) und SHA-1-Digests (`ContentDigests`) aller eingebetteten 3D-Modelle und Icons.

### 2. Visuelle PDF-Overlay- & Flächenkontrolle
```powershell
uv run python scripts/check_pdf_overlay.py plans_converted/clemensstr_73_grundriss_dg.yaml
```
Vergleicht alle Raumpolygonflächen (`m²`) und Umfänge (`m`) mit den Planangaben und zeichnet alle extrahierten Wände (blau), Räume (grün), Türen (orange), Fenster (gelb), DFFs (violett gestrichelt) und Einbauten (magenta) transparent über den Original-PDF-Grundriss:

![PDF-Overlay-Kontrolle](plans_converted/clemensstr_73_grundriss_dg.overlay.png)

### 3. Nativer Sweet-Home-3D-Engine-Check & 2D/3D-Rendering
```powershell
uv run python scripts/check_sh3d_native.py plans_converted/clemensstr_73_grundriss_dg.sh3d --render-png --render-3d
```
Lädt das erzeugte `.sh3d`-Archiv direkt mit der lokalen Sweet-Home-3D-Java-Bibliothek (`SweetHome3D.getHomeRecorder().readHome(...)`), prüft `home.isRepaired() == false` sowie alle schrägen Wände und Raumpolygone und rendert sowohl die 2D-Planansicht (`PlanComponent`) als auch zwei 3D-Raytracing-Ansichten (`PhotoRenderer`):

![Sweet Home 3D 2D-Ansicht](plans_converted/clemensstr_73_grundriss_dg.sh3d_plan.png)

![Sweet Home 3D 3D-Vogelperspektive](plans_converted/clemensstr_73_grundriss_dg.sh3d_3d_top.png)

![Sweet Home 3D 3D-Innenansicht Wohnen & Küche](plans_converted/clemensstr_73_grundriss_dg.sh3d_3d_interior.png)

![Sweet Home 3D 3D-Innenansicht Gauben & Dachschräge](plans_converted/clemensstr_73_grundriss_dg.sh3d_3d_gauben.png)

![Sweet Home 3D 3D-Außenansicht Dach & Gauben](plans_converted/clemensstr_73_grundriss_dg.sh3d_3d_roof.png)

### 4. PDF-Vektoranalyse für neue Pläne / Schnitte
```powershell
uv run python scripts/inspect_pdf_vectors.py "plans/Clemensstr. 73  Grundriss DG 9.9.2026 (2).pdf" --min-len 50
# Optional auf einen Ausschnitt (in cm) eingrenzen:
uv run python scripts/inspect_pdf_vectors.py "plans/Clemensstr. 73  Grundriss DG 9.9.2026 (2).pdf" --zone 300 520 760 810 --min-len 15
```
