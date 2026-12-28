# Innenraum-Renderings – Übersicht (`Clemensstr. 73 – Dachgeschoss`)

 Vollständige visuelle Raumübersicht aller Innenräume des Dachgeschosses aus dem automatisch generierten Sweet-Home-3D-Modell ([`plans_converted/clemensstr_73_grundriss_dg.sh3d`](plans_converted/clemensstr_73_grundriss_dg.sh3d)).

Alle Aufnahmen werden reproduzierbar (und mit `--workers 4` parallel über mehrere JVM-Prozesse) direkt über den nativen Raytracer (`PhotoRenderer` / Sunflow) von Sweet Home 3D erzeugt:

```powershell
uv run python scripts/check_sh3d_native.py plans_converted/clemensstr_73_grundriss_dg.sh3d --render-interior-dir --workers 4
```

> **Stand der Renderings**: Alle Aufnahmen zeigen die um **180° gedrehte Wohnung** (`ehemals Süden → jetzt Norden`), die **durchgehenden Kniestock-Wandebenen ohne Heizkörpernischen** mit **vor der Wandebene montierten Heizkörpern** und **matten Fensterbrettern aus hellem Juramarmor (`3 cm` Dicke, `2,5 cm` Überstand, `plans/jura_marmor_hell.jpg`)** in `Kind 1`, `Kind 2`, `Schlafen` und `priv. Arbeiten`, das **matte `Nero Assoluto`-Fensterbrett (`2 cm` Dicke, `2,5 cm` Überstand, `plans/nero_assoluto_matt.jpg`)** unter dem Atelierfenster, die um **16° zu den seitlichen Gaubeninnenwänden geneigten Gauben-Spots**, die **freistehenden dunklen Bestands-Holzbalken (`15×15 cm`)** in `Schlafen` und `Kind 1`, das **`180 × 200 cm` Bett an der Westwand sowie die `3,00 m` weiße IKEA-`PAX`-Kassettenfront-Schrankwand (`2× 100 cm` + `2× 50 cm`) an der Südseite von `Kind 1`**, den **65"-Fernseher auf dem weiß stumpfmatten Sideboard**, die **durchgängige Dekton-REM-Inselarbeitsplatte** sowie die **Echtholz-Bohlentextur (`plans/acacia_table.jpg`)** auf dem `SKOGSTA`-Esstisch.

---

## Raumübersicht

| Nr. | Raum / Perspektive | Datei | Deckengeometrie | Zentrale Ausstattung, Materialien & Beleuchtung |
|---:|---|---|---|---|
| **01** | **Wohnen / Essen / Kochen – Gesamtansicht** | [`01_wohnen_gesamt.png`](plans_converted/renders_interior/01_wohnen_gesamt.png) | Matt RAL-9016 gestrichene 40,36°-Giebelschräge (First `466 cm`), **`5,51 m` breite Atelierfenster-Gaube (`295 cm`)**, **zur unteren Hälfte sichtbarer Stahlträger in DB 703 (`y = 991,5 cm`)** + **links `120 cm` und rechts `90 cm` breite 40,36°-Dachschräge (`80 cm` Kniestock)** | IKEA `SKOGSTA` Esstisch, mattes Bolia `Cosima` Sofa, `190 cm`-Bücherregal, **DB-703-Stahlträger mit Magnetspots**, **4× gerichtete Strahler `We_Du-PL`**, **DFF-Laibungs-LEDs**, **Eiche-Küchenregal mit Unterbau-LED** |
| **02** | **Küche & Spüleninsel – `slab.jpg` & Holzregal mit LED** | [`02_kueche_dekton_rem.png`](plans_converted/renders_interior/02_kueche_dekton_rem.png) | **`90 cm` breite 40,36°-Hauptdachschräge** entlang der Ostwand (`466 → 80 cm` Kniestock) mit vertikaler Gaubenwange zur `295 cm`-Gaube | Schüller `SAA Salona` Weiß matt mit Messinggriffen, Arbeitsplatte & **50 cm Rückwand (`plans/slab.jpg`)**, darüber **geöltes Eiche-Regalbrett (`321,6×24 cm`) mit eingelassenem Unterseiten-LED-Streifen**, Spüleninsel mit 2× `MID.YOU` Barhockern |
| **03** | **Wohn- & Esszimmer – Atelierfenster (`6×4`) & Nero-Assoluto-Fensterbrett** | [`03_wohnzimmer_atelierfenster.png`](plans_converted/renders_interior/03_wohnzimmer_atelierfenster.png) | **`5,51 m` breite Gaube (`295,0 cm`)** + **links `120 cm` und rechts `90 cm` breite 40,36°-Dachschräge mit vertikalen Gaubenwangen und `80 cm` Kniestock** | **`3,00 × 2,00 m` Jansen-Stahl-Atelierfenster (`6 × 4`)** mit **mattem `Nero Assoluto`-Fensterbrett (`2 cm`, `2,5 cm` Überstand)**, **4× gerichtete Strahler `We_Du-PL`**, `SKOGSTA` Esstisch + `Ma-ZE`, 65"-TV auf hellem Sideboard, mattes `Cosima` Sofa |
| **04** | **Schlafen – Doppel-Schleppgaube Nord (ohne HK-Nischen, Juramarmor-Fensterbretter)** | [`04_schlafen_gauben.png`](plans_converted/renders_interior/04_schlafen_gauben.png) | Matt gestrichene 40,36°-Hauptdachschräge (`460 → 98 cm`) + 2× 10°-Schleppgauben (`238 cm`) & 2× DFF | Durchgehende Kniestockwand ohne Nischen, **2× matte Fensterbretter aus hellem Juramarmor (`3 cm`, `2,5 cm` Überstand)**, **2× Kermi `X2 Plan` Heizkörper vor der Wandebene**, Bestands-Holzbalken, **je 2× `System Dot 28`** |
| **05** | **Kind 1 – Bett an Westwand & weiße IKEA-`PAX`-Kassettenfront-Schrankwand (`3,00 m`) an Südseite** | [`05_kind1.png`](plans_converted/renders_interior/05_kind1.png) | Matt gestrichene 40,36°-Hauptdachschräge (`466 → 98 cm`) + 10°-Schleppgaube Nord & 2× DFF | **`180×200 cm` Bett mit Kopfende an Westwand**, an der Südseite **IKEA `PAX` weiß mit Kassettenfronten & schwarzen Griffen (`2× 100 cm` Doppelelement + `2× 50 cm` Einzelelement)**, Bestands-Holzbalken, Juramarmor-Fensterbrett & Typ-33-HK |
| **06** | **Kind 2 – Schleppgaube Süd (ohne HK-Nische, Juramarmor-Fensterbrett) & Stromschiene** | [`06_kind2.png`](plans_converted/renders_interior/06_kind2.png) | Matt gestrichene 40,36°-Hauptdachschräge (`466 → 98 cm`) + 10°-Schleppgaube Süd & 1× DFF | Durchgehende Kniestockwand ohne Nische, **mattes Juramarmor-Fensterbrett (`3 cm`, `2,5 cm` Überstand)**, **Kermi `X2 Plan` Heizkörper vor der Wandebene**, 48V-Schiene `St-ST6`, DFF-LED |
| **07** | **Bad – `DuraSenja` Freistehend, `120 cm` Abkofferung, Spiegelschrank & weißmatter Waschtisch** | [`07_bad.png`](plans_converted/renders_interior/07_bad.png) | Abgehängte matte RAL-9016-GK-Decke `257 cm` + 40,36°-Schräge Süd & 10°-Schleppgaube (`238 cm`) | **Duravit `DuraSenja BW Freistehend` (`170×80×58,5 cm`)**, **`120 cm` Abkofferung an linker Gaubenwand**, **Spiegelschrank bis in die Dachschräge**, **weißmatter Waschtisch**, **Wand-WC**, `greige.jpg` Fliesen (`30×30`) |
| **07b** | **Bad – Duschkabine aus Riffelglas (`100×100 cm`) & `DuraSenja` Freistehend** | [`07b_bad_dusche_riffelglas.png`](plans_converted/renders_interior/07b_bad_dusche_riffelglas.png) | Abgehängte matte RAL-9016-GK-Decke `257 cm` + 40,36°-Schräge Süd | **`100 × 100 × 210 cm` Duschkabine aus Riffelglas (`plans/riffelglas.jpg` + 3D-Riffelung)** mit Regendusche & Duschrinne sowie **Duravit `DuraSenja BW Freistehend`** mit Standarmatur |
| **08** | **Flur – 10 gerichtete Downlights & durchlaufende Messing-Lichtvoute Süd (`9,71 m`)** | [`08_flur.png`](plans_converted/renders_interior/08_flur.png) | Feuerhemmende waagrechte matte RAL-9016-GK-Decke auf **`257,0 cm`** mit **südseitiger `12,5 mm`-Deckenvoute (`257,0 → 261,5 cm`) über die gesamte Flurlänge (`x = 328,1 .. 1298,8 cm`)** | **Alle `10×` gerichteten Downlights `De_Li-EN_RD` (`DG-A-A1..A6`) aktiv**, wand- und deckenbündig eingelassene **Messing-Lichtvoute `Wi-VO_GI-ME` über die gesamte Südseite (`9,71 m`)**, RAL-9016-Innentüren |
| **09** | **priv. Arbeiten – Schleppgaube Süd (ohne HK-Nische, Juramarmor-Fensterbrett) & Stromschiene** | [`09_arbeiten.png`](plans_converted/renders_interior/09_arbeiten.png) | Matt gestrichene 40,36°-Hauptdachschräge (`352 → 98 cm`) + 10°-Schleppgaube Süd (`238 cm`) | Durchgehende Kniestockwand ohne Nische, **mattes Juramarmor-Fensterbrett (`3 cm`, `2,5 cm` Überstand)**, **Kermi `X2 Plan` Heizkörper vor der Wandebene**, 48V-Schiene `St-ST6` |
| **10** | **WC – `50 cm` Handwaschbecken mit seitl. Einlauf, `greige.jpg` Fliesen & bündige Vorwand** | [`10_wc.png`](plans_converted/renders_interior/10_wc.png) | Matt gestrichene 40,36°-Dachschräge Süd (`352 → 135,8 cm` bündig an Vorwand) | **`50 × 25 cm` Handwaschbecken mit seitlichem Einlauf & Siphon**, matte **`30 × 30 cm` Bodenfliese (`plans/greige.jpg`)**, lückenlos an die Dachschräge anschließende Vorwand (`H = 135,8 cm`) mit Wand-WC |

---

## 1. Wohnen / Essen / Kochen – Gesamtansicht (`SO → NW`)

Blick aus der Süd-Ost-Ecke am Atelierfenster diagonal durch den offenen Wohn-, Ess- und Kochbereich: vorne rechts der **IKEA `SKOGSTA` Esstisch (`235 × 100 cm`, Akazie/schwarz)** unter der Pendelleuchte `Ma-ZE`, links das **Bolia `Cosima` Sofa in Petrol-Cord** und das bis unter die auf **`295,0 cm`** erhöhte waagrechte Decke reichende **stumpfmatte Einbau-Bücherregal** (bis `2,30 m` offene Regalfächer, darüber `2,30–2,95 m` grifflose Klappen), mittig der gusseiserne **`LEDA Corna PS` Kaminofen** am Kaminblock und rechts die **Schüller-Küche mit Spüleninsel** unter der hohen 40,36°-Giebelschräge (`466 cm`) mit zwei Dachflächenfenstern.

![01 – Wohnen / Essen / Kochen Gesamtansicht](plans_converted/renders_interior/01_wohnen_gesamt.png)

---

## 2. Küche & Spüleninsel – Cosentino `Dekton REM` (`slab.jpg`) & Eiche-Regalbrett mit Unterseiten-LED (`W → OSO`)

Detailansicht der Küche (`plans_converted/kueche_familie_haupt.yaml`):
- **Arbeitsplatten, 50 cm Rückwand & Eiche-Wandregal mit Unterseiten-LED**: Sowohl die Insel- und Zeilen-Arbeitsplatte (`H = 94,0 cm`) als auch die **50 cm hohe Wand-Nischenrückwand (`321,6 × 50,0 cm`, `H = 94,0–144,0 cm`)** verwenden die Großformat-Plattentextur **`plans/slab.jpg`**. Direkt darüber schließt ein **geöltes Eiche-Regalbrett (`321,6 × 24,0 × 3,8 cm`, `UK = 144,0 cm`)** mit **auf der Unterseite eingefrästem, blendfrei gerichtetem LED-Streifen (`DG-E-K1`)** an, der die Rückwand und Arbeitsplatte warmweiß ausleuchtet.
- **Fronten & Beschläge**: Schüller `SAA Salona` Weiß matt (`K102L`) ohne Oberschränke und ohne Aufsatz-Gerätegarage, ausgestattet mit **gebürsteten Messinggriffen**, freistehender Spüleninsel, **2× `MID.YOU` Barhockern (`Webstoff Braun / Eisen`)**, zwei Insel-Pendelleuchten sowie **beidseitigen LED-Streifen in den langen Laibungskanten der beiden Dachflächenfenster**.

![02 – Küche mit Cosentino Dekton REM Arbeitsplatte & 50 cm Nischenrückwand](plans_converted/renders_interior/02_kueche_dekton_rem.png)

---

## 3. Wohn- & Esszimmer – 2,00 m Jansen-Atelierfenster (`6 × 4` quadratisch) & breite Gaube mit `120 cm` / `90 cm` Seitenschrägen (`N → S`)

Blick vom Übergang Küche/Kaminofen Richtung Südfassade:
- **Atelierfenster (`win_atelier_south`)**: Nach oben auf **`2,00 m` Höhe** vergrößertes **Jansen-Stahl-Atelierfenster (`300,2 × 200,0 cm`, `BRH = 83,0 cm`, Sturzoberkante `283,0 cm`)** mit **`6 × 4` (= 24) quadratischen Fensterelementen** (`je ca. 50 × 50 cm`) in anthrazitfarbenen Stahlprofilen (`#383E42`).
- **Breite Gaube (`5,51 m`) mit `120 cm` (West) / `90 cm` (Ost) seitlichen Dachschrägen & `80 cm` Kniestock**: Die matt weiß gestrichene waagrechte Decke auf **`295,0 cm`** erstreckt sich wie eine breite Gaube über `x = 1115,0 .. 1666,0 cm`; **links (`x = 995,0 .. 1115,0 cm`, Breite `120,0 cm`) und rechts (`x = 1666,0 .. 1756,0 cm`, Breite `90,0 cm`) läuft die `40,36°`-Dachschräge von einem `80,0 cm` hohen Kniestock schräg nach oben** bis zum H-Träger (`y = 991,5 cm`), seitlich eingefasst durch vertikale weiße **Gaubenwangen** (`x = 1115,0 cm` und `x = 1666,0 cm`). Über dem **`190 cm` breiten** Bücherregal und nördlichen Sofamodul (`x ≤ 1313,8 cm`, `y ≤ 991,5 cm`) bleibt die abgehängte Decke waagrecht auf `295,0 cm`.
- **Möblierung & matte Oberflächen**: Der **IKEA `SKOGSTA` Esstisch** mit 6 Stühlen und Pendelleuchte `Ma-ZE` ist um `45 cm` Richtung Küchenzeile gerückt (`x = 1487,0 cm`); am linken Gaubenpfeiler hängt der **65-Zoll-TV (`145,4 × 82,8 cm`) an einer schwenkbaren Gelenkarm-Wandhalterung** (Standardvariante – alle 5 Varianten siehe [`VORSCHLAEGE_WOHNZIMMER.md`](VORSCHLAEGE_WOHNZIMMER.md)) gegenüber dem **matten Bolia `Cosima` Sofa** (Cord Petrol) auf **matt geöltem Echtholz-Eichen-Fischgrätparkett mit Fries** ([`plans/oak_oiled.jpg`](plans/oak_oiled.jpg)).

![03 – Wohnzimmer mit 2,00 m Jansen-Atelierfenster (4x6) und 295 cm Decke](plans_converted/renders_interior/03_wohnzimmer_atelierfenster.png)

---

## 4. Schlafen – Doppel-Schleppgaube Süd & Dachschräge (`N → S`)

Blick von der Flurtür (`Türe B`) nach Süden auf die **40,36°-Hauptdachschräge** mit den zwei geneigten Dachflächenfenstern (`DFF`) sowie beide **10°-Schleppgauben** (`H = 238,0 cm`) inklusive dreieckiger innerer Gaubenwangen, `Kermi therm-x2 Plan-Vmulti` Heizkörpern und `System Dot 28` Deckeneinbaustrahlern.

![04 – Schlafen mit beiden Süd-Schleppgauben](plans_converted/renders_interior/04_schlafen_gauben.png)

---

## 5. Kind 1 – Schleppgaube Süd & Dachflächenfenster (`NNO → SSW`)

Blick von `Türe A` in `Kind 1` (`18,87 m²` Bodenfläche, ohne Schlafgalerie): 40,36°-Dachschräge bis zum `98 cm` Kniestock, Süd-Schleppgaube mit zweiflügeligem RAL-9016-Fenster, `Kermi X2 Plan` Heizkörper, `System Dot 28` Gaubenspots, zwei Dachflächenfenstern und um 90° gedrehtem Eiche-Fischgrätparkett mit umlaufendem Fries.

![05 – Kind 1 mit Schleppgaube Süd und DFF](plans_converted/renders_interior/05_kind1.png)

---

## 6. Kind 2 – Schleppgaube Nord & 48V-Stromschiene (`SSO → NNW`)

Blick aus dem Firstbereich von `Kind 2` (`13,60 m²` Bodenfläche, ohne Schlafgalerie) Richtung Nord-Schleppgaube: oben an der 40,36°-Dachschräge die weiße **48V-Aufbau-Stromschiene `St-ST6`** mit drei zylindrischen Strahlern `De_Li-SP_M26_LO` (`DG-G-A1`), links das Nord-Dachflächenfenster, hinten die Gaube mit `Kermi X2 Plan` Heizkörper.

![06 – Kind 2 mit Schleppgaube Nord und 48V-Stromschiene](plans_converted/renders_interior/06_kind2.png)

---

## 7. Bad – `greige.jpg` Bodenfliesen (`30×30`), Wanne, gedrehte Dusche & Gaube (`SSO → NNW`)

Blick vom Badeingang (`Türe D`) über den mit der **matten `30 × 30 × 0,9 cm` Terrazzo-/Greige-Fliese aus [`plans/greige.jpg`](plans/greige.jpg)** gefliesten Boden: links WM/WT, **Waschtisch mit Spiegelleuchte (`h = 1,80 m`)** und **WC**, geradeaus die Nord-Schleppgaube (`238 cm`), rechts die **Badewanne (`170 × 70 cm`)** unter der 40,36°-Dachschräge sowie vorne rechts die um 90° gegen den Uhrzeigersinn gedrehte **Walk-in-Dusche (`100 × 100 cm`)** mit `System Dot 28 Wet` Einbaustrahler.

![07 – Bad mit Chicco Greige Fliesen, Wanne, Dusche und Gaube](plans_converted/renders_interior/07_bad.png)

---

## 8. Flur – Downlight-Achse & Messing-Lichtvoute (`W → O`)

Blick von `Türe F` (`Kind 2`) durch den `9,7 m` langen Flur Richtung Glastür / `Türe G` zum Wohnbereich: waagrechte Brandschutz-Unterdecke auf **`257,0 cm`** mit paarweise angeordneten Einbaustrahlern **`De_Li-EN_RD` (`DG-A-A2..A6`)**, rechts entlang der gesamten Südwand die warme **Messing-Lichtvoute `Wi-VO_GI-ME` (`DG-A-B1`)**, links und rechts die lackierten **RAL-9016-Türen** und am Boden Eiche-Fischgrätparkett mit Fries.

![08 – Flur mit Einbaustrahlern und Messing-Lichtvoute](plans_converted/renders_interior/08_flur.png)

---

## 9. priv. Arbeiten – Schleppgaube Nord & Stromschiene (`SSW → NNO`)

Blick von `Türe C` in das Arbeitszimmer (`priv. Arbeiten`, `7,68 m²`): 40,36°-Dachschräge mit 48V-Stromschiene **`St-ST6` (`DG-C-A1`)**, Nord-Schleppgaube mit zweiflügeligem Fenster, `System Dot 28` Gaubenstrahlern und `Kermi X2 Plan` Heizkörper sowie rechts die gedämmte Wandwange zur Dachterrasse.

![09 – priv. Arbeiten mit Nord-Gaube und Stromschiene](plans_converted/renders_interior/09_arbeiten.png)

---

## 10. WC – `greige.jpg` Bodenfliesen (`30×30`) & Vorwand unter Dachschräge (`S → N`)

Blick von `Türe E` in das Gäste-WC (`2,53 m²`): matte **`30 × 30 × 0,9 cm` Bodenfliesen aus [`plans/greige.jpg`](plans/greige.jpg)**, links das Handwaschbecken mit Spiegelleuchte (`h = 1,80 m`) und Handtuch-Heizkörper, stirnseitig die `129,3 cm` hohe Vorwandinstallation mit WC unter der 40,36°-Nord-Dachschräge, beleuchtet durch die Wandleuchte `Vi-QU MINI` über der Tür.

![10 – WC mit Chicco Greige Fliesen und Vorwand unter Dachschräge](plans_converted/renders_interior/10_wc.png)

---

## Ergänzende Gesamtansichten (Vogelperspektive & Dach)

| 3D-Vogelperspektive (Cutaway ohne Dachhaut) | 3D-Außenansicht (Ziegeldach, Quergiebel & 6 Kupfer-Schleppgauben) |
|---|---|
| ![3D-Vogelperspektive](plans_converted/clemensstr_73_grundriss_dg.sh3d_3d_top.png) | ![3D-Außenansicht Dach](plans_converted/clemensstr_73_grundriss_dg.sh3d_3d_roof.png) |
