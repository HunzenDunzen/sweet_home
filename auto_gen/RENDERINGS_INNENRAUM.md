# Innenraum-Renderings – Übersicht (`Clemensstr. 73 – Dachgeschoss`)

 Vollständige visuelle Raumübersicht aller Innenräume des Dachgeschosses aus dem automatisch generierten Sweet-Home-3D-Modell ([`plans_converted/clemensstr_73_grundriss_dg.sh3d`](plans_converted/clemensstr_73_grundriss_dg.sh3d)).

Alle Aufnahmen werden reproduzierbar (und mit `--workers 4` parallel über mehrere JVM-Prozesse) direkt über den nativen Raytracer (`PhotoRenderer` / Sunflow) von Sweet Home 3D erzeugt:

```powershell
uv run python scripts/check_sh3d_native.py plans_converted/clemensstr_73_grundriss_dg.sh3d --render-interior-dir --workers 4
```

> **Stand der Renderings**: Alle Aufnahmen zeigen die um **180° gedrehte Wohnung** (`ehemals Süden → jetzt Norden`), die **nach außen verschobenen, außenwand-bündigen Gaubenfenster** mit **entsprechend tieferen matten Fensterbrettern aus hellem Juramarmor (`3 cm` Dicke, `28,35–34,15 cm` Tiefe, `2,5 cm` Überstand, `plans/jura_marmor_hell.jpg`)** und **vor der Wandebene montierten Typ-33-Heizkörpern** in `Kind 1`, `Kind 2`, `Schlafen` und `priv. Arbeiten`, die **mit Holz verkleidete Loggia (`Terrassenwände mit Holzverkleidung`)**, in der **Küche die schmalen schwarzen Pendelleuchten (`Ø 10,5 cm`), die Küchenarmatur aus gebürstetem Edelstahl sowie die Online-3D-Modelle der Barhocker und Tonon-Esszimmerstühle**, in **`Kind 1` das `180 × 200 cm` Bett an der Nordwand (`5 cm` Abstand), den nach `plans/schrank.jpg` / `schrank2.jpg` geschätzten antiken Gründerzeitschrank (`152 × 62 × 212 cm`) an der Ostwand und die `3,00 m` weiße `PAX`-Schrankwand**, im **`Arbeitszimmer` Schreibtisch, Bürostuhl und kleines Bücherregal**, im **`Bad` die `60 × 60 cm` `plans/greige.jpg`-Wandfliesen in der Riffelglas-Duschkabine, den Sprossen-Handtuchheizkörper (Online-3D-Modell) und die nach oben an die Decke gerichteten Türleuchten** sowie im **`Flur` die Richtung Wand (nicht Richtung Boden) leuchtende Lichtvoute**.

---

## Raumübersicht

| Nr. | Raum / Perspektive | Datei | Deckengeometrie | Zentrale Ausstattung, Materialien & Beleuchtung |
|---:|---|---|---|---|
| **01** | **Wohnen / Essen / Kochen – Gesamtansicht** | [`01_wohnen_gesamt.png`](plans_converted/renders_interior/01_wohnen_gesamt.png) | Matt RAL-9016 gestrichene 40,36°-Giebelschräge (First `466 cm`), **`5,51 m` breite Atelierfenster-Gaube (`295 cm`)**, **zur unteren Hälfte sichtbarer Stahlträger in DB 703 (`y = 991,5 cm`)** + **links `120 cm` und rechts `90 cm` breite 40,36°-Dachschräge (`80 cm` Kniestock)** | IKEA `SKOGSTA` Esstisch, mattes Bolia `Cosima` Sofa, `190 cm`-Bücherregal, **DB-703-Stahlträger mit Magnetspots**, **4× gerichtete Strahler `We_Du-PL`**, **DFF-Laibungs-LEDs**, **Eiche-Küchenregal mit Unterbau-LED** |
| **02** | **Küche & Spüleninsel – weiße Inselseiten & Holzregal mit 3 Deko-Objekten + Unterlicht** | [`02_kueche_dekton_rem.png`](plans_converted/renders_interior/02_kueche_dekton_rem.png) | **`90 cm` breite 40,36°-Hauptdachschräge** entlang der Westwand (`466 → 80 cm` Kniestock) mit vertikaler Gaubenwange zur `295 cm`-Gaube | Schüller `SAA Salona` Weiß matt mit Messinggriffen, **Kücheninsel seitlich komplett weiß matt**, Arbeitsplatte & **50 cm Rückwand (`plans/slab.jpg`)**, **Eiche-Regalbrett mit 3 Deko-Objekten (davon Skulpturvase von unten angestrahlt)** |
| **03** | **Wohn- & Esszimmer – Atelierfenster (`6×4`) & Nero-Assoluto-Fensterbrett** | [`03_wohnzimmer_atelierfenster.png`](plans_converted/renders_interior/03_wohnzimmer_atelierfenster.png) | **`5,51 m` breite Gaube (`295,0 cm`)** + **links `120 cm` und rechts `90 cm` breite 40,36°-Dachschräge mit vertikalen Gaubenwangen und `80 cm` Kniestock** | **`3,00 × 2,00 m` Jansen-Stahl-Atelierfenster (`6 × 4`)** mit **mattem `Nero Assoluto`-Fensterbrett (`2 cm`, `2,5 cm` Überstand)**, **4× gerichtete Strahler `We_Du-PL`**, `SKOGSTA` Esstisch + `Ma-ZE`, 65"-TV auf hellem Sideboard, mattes `Cosima` Sofa |
| **04** | **Schlafen – Doppel-Schleppgaube Nord & 2 Kinderbetten (`TICAA` Rutschbett + IKEA `KURA` mit Baldachin)** | [`04_schlafen_gauben.png`](plans_converted/renders_interior/04_schlafen_gauben.png) | Matt gestrichene 40,36°-Hauptdachschräge (`466 → 98 cm`) + 2× 10°-Schleppgauben (`238 cm`) & 2× DFF | **`TICAA` Hochbett mit Rutsche (links/Westwand)**, **IKEA `KURA` mit Baldachin (rechts/Ostwand)**, Bestands-Holzbalken, 2× Juramarmor-Fensterbretter & Typ-33-HK |
| **04b** | **Schlafen – Gegenblick auf `TICAA` Hochbett mit Rutsche & IKEA `KURA` mit Baldachin** | [`04b_schlafen_kinderbetten.png`](plans_converted/renders_interior/04b_schlafen_kinderbetten.png) | Matt gestrichene 40,36°-Hauptdachschräge bis First (`466 cm`) & 2× DFF | Vollansicht der beiden Online-3D-Kinderbetten: **`TICAA` Hochbett mit Rutsche (`90×200 cm`, Kiefer weiß)** & **IKEA `KURA` Wendebett mit gewölbtem Baldachin (`90×200 cm`)** |
| **05** | **Kind 1 – Bett neben dem Holzbalken & weiße IKEA-`PAX`-Kassettenfront-Schrankwand (`3,00 m`)** | [`05_kind1.png`](plans_converted/renders_interior/05_kind1.png) | Matt gestrichene 40,36°-Hauptdachschräge (`466 → 98 cm`) + 10°-Schleppgaube Nord (flächenbündige Spots) & 2× DFF | **`180×200 cm` Bett direkt neben den Bestands-Holzbalken geschoben**, an der Südseite **IKEA `PAX` weiß mit Kassettenfronten & schwarzen Griffen**, Gründerzeittür & `8 cm` Berliner Randleisten |
| **05b** | **Kind 1 – Antiker Gründerzeitschrank Ostwand, Bett neben Balken & flächenbündige Gaubenspots** | [`05b_kind1_antikschrank.png`](plans_converted/renders_interior/05b_kind1_antikschrank.png) | Matt gestrichene 40,36°-Hauptdachschräge (`466 → 98 cm`) + 10°-Schleppgaube Nord (bündige `Dot 28`-Spots) | **Antiker Gründerzeitschrank (`152×62×212 cm`) an Ostwand**, **Bett direkt neben dem dunklen Holzbalken**, **außenbündiges Gaubenfenster mit tiefem Juramarmor-Fensterbrett (`33,95 cm`)** |
| **06** | **Kind 2 – Schleppgaube Süd (außenbündiges Fenster, tiefes Juramarmor-Fensterbrett `28,35 cm`)** | [`06_kind2.png`](plans_converted/renders_interior/06_kind2.png) | Matt gestrichene 40,36°-Hauptdachschräge (`466 → 98 cm`) + 10°-Schleppgaube Süd & 1× DFF | **Außenbündiges Gaubenfenster**, **tiefes mattes Juramarmor-Fensterbrett (`28,35 cm`)**, **Kermi `X2 Plan` Typ-33-HK vor der Wandebene**, 48V-Schiene `St-ST6` |
| **06b** | **Kind 2 – IKEA `PAX` an Nordwand (helle Holzfront, schwarze Knopfgriffe, 4 Schubladen + Türe)** | [`06b_kind2_pax.png`](plans_converted/renders_interior/06b_kind2_pax.png) | Matt gestrichene 40,36°-Hauptdachschräge bis Firstwand (`466 cm`) & 1× DFF | **IKEA `PAX` an Nordwand (`100 cm` Doppelelement + `50 cm` Einfachelement mit unten 4 Schubladen und oben 1 Türe)**, **helle Holzfront & schwarze Knopfgriffe** |
| **07** | **Bad – `237 cm` abgehängte Decke (`-20 cm`), flächenbündige Spots, `90 cm`-Waschtisch & Spiegelschrank** | [`07_bad.png`](plans_converted/renders_interior/07_bad.png) | **Um `20 cm` niedriger abgehängte matte RAL-9016-GK-Decke auf `237,0 cm`** (mit bündigen `Dot 28`-Spots) + 40,36°-Schräge Süd | **`90 cm` Waschtisch mit 2 Wasserhähnen**, **bündig mit der Gaubenwand abschließender Spiegelschrank**, **außenbündiges Gaubenfenster**, **Duravit `DuraSenja BW Freistehend`** |
| **07b** | **Bad – `237 cm`-Decke mit bündigen Spots, Riffelglas-Dusche (`60×60 cm` Wandfliesen) & Handtuch-HK** | [`07b_bad_dusche_riffelglas.png`](plans_converted/renders_interior/07b_bad_dusche_riffelglas.png) | **Um `20 cm` niedriger abgehängte GK-Decke auf `237,0 cm`** mit **flächenbündigen Dusch-Spots** + 40,36°-Schräge Süd | **`100×100×210 cm` Riffelglas-Dusche mit `60×60 cm` `plans/greige.jpg`-Wandfliesen**, **Sprossen-Handtuchheizkörper**, **Gründerzeittür `Türe D` mit Tür-Uplights** |
| **08** | **Flur – Historische weiße Gründerzeit-Türen, `8 cm` Berliner Randleisten & Lichtvoute** | [`08_flur.png`](plans_converted/renders_interior/08_flur.png) | Feuerhemmende waagrechte matte RAL-9016-GK-Decke auf **`257,0 cm`** mit **nordseitiger Deckenvoute (`257,0 → 263,5 cm`) über die gesamte Flurlänge** | **Weiße historische Gründerzeit-Kassettentüren & profilierte Türrahmen**, **weiße `8 cm` Berliner Randleisten**, **`10×` Downlights `De_Li-EN_RD`** & **wandgerichtete Messing-Lichtvoute `Wi-VO_GI-ME`** |
| **09** | **priv. Arbeiten – Schreibtisch, kleines Regal, außenbündiges Gaubenfenster & tiefes Fensterbrett** | [`09_arbeiten.png`](plans_converted/renders_interior/09_arbeiten.png) | Matt gestrichene 40,36°-Hauptdachschräge (`352 → 98 cm`) + 10°-Schleppgaube Süd (`238 cm`) | **Schreibtisch (`135×68 cm`) mit Bürodrehstuhl**, **kleines Bücherregal (`82×32×108 cm`)**, **außenbündiges Gaubenfenster mit tiefem Juramarmor-Fensterbrett (`34,15 cm`)**, Typ-33-HK |
| **10** | **WC – Fassadenfenster rechts (weiß matt, ohne Kreuz), `130 cm` Abkofferung & Stäbchenfliesen** | [`10_wc.png`](plans_converted/renders_interior/10_wc.png) | Matt gestrichene **`22,0°`-Decke Süd (`309,0 → 191,2 cm`)** bis an die Außenfassade mit **weiß matt lackiertem Fenster rechts (`50,4 × 50,4 cm`, ohne Kreuz)** | **`130 cm` Abkofferung mit Klospülung oben**, **matte kleine senkrechte Stäbchenfliesen auf Abkofferung (oben & frontal) sowie um das `50 cm` Waschbecken (`2×20 cm` Überstand, `0–120 cm` Höhe)** |
| **11** | **Loggia / Terrasse – Waagrechte Holzverkleidung & Bistro-Marmortisch mit 4 Bistrostühlen** | [`11_loggia_holzverkleidung.png`](plans_converted/renders_interior/11_loggia_holzverkleidung.png) | Offene Dachterrasse / Loggia mit schrägen Seitenwangen (`286 → 110 cm`) & Südbrüstung (`110 cm`) | **Wie der Boden waagrecht verlegte Lärchen-Holzverkleidung aller Loggia-Innenwände**, **runder Bistro-Marmortisch (`Ø 76 cm`) mit 4 passenden französischen Bistrostühlen** |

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

## 4. Schlafen – Doppel-Schleppgaube Nord & 2 Kinderbetten (`TICAA` Hochbett mit Rutsche & IKEA `KURA` mit Baldachin)

Blick von der Flurtür (`Türe B`) nach Norden sowie Gegenblick von den Nordgauben: links an der Westwand das **`TICAA` Hochbett mit Rutsche (`90 × 200 cm`, Kiefer weiß)** mit freiem Rutschauslauf in den Raum, rechts an der Ostwand das **IKEA `KURA` Kinderbett mit gewölbtem Baldachin (`90 × 200 cm`, Kiefer natur/weiß)**, dazwischen der freistehende dunkle Bestands-Holzbalken und beide 10°-Schleppgauben.

![04 – Schlafen mit beiden Nord-Schleppgauben & Kinderbetten](plans_converted/renders_interior/04_schlafen_gauben.png)

![04b – Schlafen Gegenblick auf TICAA Hochbett mit Rutsche & IKEA KURA mit Baldachin](plans_converted/renders_interior/04b_schlafen_kinderbetten.png)

---

## 5. Kind 1 – Bett an der Nordwand (`5 cm` Abstand), antiker Gründerzeitschrank an der Ostwand & weiße `PAX`-Schrankwand

Blick aus der Nord-Gaube nach Süden (`05_kind1.png`) sowie Gegenblick von `Türe A` nach Nord-Ost (`05b_kind1_antikschrank.png`): das **`180 × 200 cm` Bett** steht mit dem Kopfende an der Nordwand mit **`5,0 cm` Abstand**, an der Ostwand steht der nach [`plans/schrank.jpg`](plans/schrank.jpg) / [`plans/schrank2.jpg`](plans/schrank2.jpg) maßgeschätzte **antike Gründerzeit-Kleiderschrank (`152 × 62 × 212 cm`)**, und in der Nord-Schleppgaube sitzt das **außenwand-bündige Gaubenfenster** mit **`33,95 cm` tiefem Juramarmor-Fensterbrett**.

![05 – Kind 1 mit Bett an Nordwand und PAX-Schrankwand](plans_converted/renders_interior/05_kind1.png)

![05b – Kind 1 mit antikem Gründerzeitschrank an Ostwand, Bett an Nordwand und außenbündigem Gaubenfenster](plans_converted/renders_interior/05b_kind1_antikschrank.png)

---

## 6. Kind 2 – Schleppgaube Süd & IKEA `PAX` an der Nordwand (helle Holzfront, schwarze Knopfgriffe)

Blick aus dem Firstbereich Richtung Süd-Schleppgaube (`06_kind2.png`) sowie Gegenblick auf die Nordwand (`06b_kind2_pax.png`): an der Nordwand steht der **`1,50 m` breite IKEA-`PAX`-Kleiderschrank mit heller Holzfront und schwarzen Knopfgriffen** (`100 cm` Doppelelement + `50 cm` Einfachelement mit **unten 4 Schubladen und oben einer Türe**, `H = 236 cm`).

![06 – Kind 2 mit Schleppgaube Süd und 48V-Stromschiene](plans_converted/renders_interior/06_kind2.png)

![06b – Kind 2 mit IKEA PAX an der Nordwand (helle Holzfront & schwarze Knopfgriffe)](plans_converted/renders_interior/06b_kind2_pax.png)

---

## 7. Bad – `90 cm`-Waschtisch mit 2 Wasserhähnen, bündiger Spiegelschrank, Riffelglas-Dusche & `DuraSenja` Freistehend

Blick vom Badeingang (`Türe D`) über den mit der **matten `30 × 30 × 0,9 cm` Fliese aus [`plans/greige.jpg`](plans/greige.jpg)** gefliesten Boden: links der **`90 cm` breite Waschtisch mit 2 Wasserhähnen und weiß stumpfmattem Unterschrank** vor der `120 cm`-Abkofferung und dem **bündig mit der linken Gaubenwand (`x = 1367,7 cm`) abschließenden Spiegelschrank bis in die Dachschräge**, dahinter das moderne Wand-WC mit Unterputz-Spülkasten, geradeaus die Schleppgaube (`238 cm`) und rechts die freistehende **Duravit `DuraSenja BW Freistehend` (`170 × 80 × 58,5 cm`)** sowie die **`100 × 100 cm` Riffelglas-Dusche**.

![07 – Bad mit 90cm-Doppelarmatur-Waschtisch, bündigem Spiegelschrank und DuraSenja](plans_converted/renders_interior/07_bad.png)

![07b – Bad Riffelglas-Duschkabine und DuraSenja](plans_converted/renders_interior/07b_bad_dusche_riffelglas.png)

---

## 8. Flur – Downlight-Achse & Messing-Lichtvoute (`W → O`)

Blick von `Türe F` (`Kind 2`) durch den `9,7 m` langen Flur Richtung Glastür / `Türe G` zum Wohnbereich: waagrechte Brandschutz-Unterdecke auf **`257,0 cm`** mit paarweise angeordneten Einbaustrahlern **`De_Li-EN_RD` (`DG-A-A2..A6`)**, rechts entlang der gesamten Südwand die warme **Messing-Lichtvoute `Wi-VO_GI-ME` (`DG-A-B1`)**, links und rechts die lackierten **RAL-9016-Türen** und am Boden Eiche-Fischgrätparkett mit Fries.

![08 – Flur mit Einbaustrahlern und Messing-Lichtvoute](plans_converted/renders_interior/08_flur.png)

---

## 9. priv. Arbeiten – Schleppgaube Nord & Stromschiene (`SSW → NNO`)

Blick von `Türe C` in das Arbeitszimmer (`priv. Arbeiten`, `7,68 m²`): 40,36°-Dachschräge mit 48V-Stromschiene **`St-ST6` (`DG-C-A1`)**, Nord-Schleppgaube mit zweiflügeligem Fenster, `System Dot 28` Gaubenstrahlern und `Kermi X2 Plan` Heizkörper sowie rechts die gedämmte Wandwange zur Dachterrasse.

![09 – priv. Arbeiten mit Nord-Gaube und Stromschiene](plans_converted/renders_interior/09_arbeiten.png)

---

## 10. WC – Fassadenfenster rechts (weiß matt, ohne Kreuz), `130 cm` Abkofferung mit Klospülung oben & matte senkrechte Stäbchenfliesen

Blick von `Türe E` nach Süden in das Gäste-WC: das Fenster sitzt **außen an der Fassade (`y = 959,4 cm`) auf der von innen gesehen rechten Seite (`50,4 × 50,4 cm`, weiß matt lackiert, ohne inneres Sprossenkreuz)**; das WC bleibt an seiner Position vor der dadurch entstehenden **`130 cm` hohen Abkofferung**, auf deren **Oberseite die Klospülung (`Drückerplatte`)** eingelassen ist. Rund um das **`50 × 25 cm` Handwaschbecken** (mit **`20 cm` seitlichem Überstand links und rechts = `90 cm` Breite** und **von `120 cm` Höhe bis zum Boden**) sowie **auf der WC-Abkofferung oben und frontal** sind **matte kleine senkrechte Stäbchenfliesen** verlegt.

![10 – WC mit 22°-Decke, quadratischem Holzfenster, rundem 60cm-Spiegel und Unterschrank](plans_converted/renders_interior/10_wc.png)

---

## 11. Loggia / Dachterrasse – Holzverkleidung der Terrassenwände & Brüstung

Blick in die südwestliche Loggia (`Terrasse`): alle **umschließenden Loggia-Innenwände und Brüstungsabdeckungen sind mit vertikaler Lärchen-Holzverkleidung** (`Terrassenwände mit Holzverkleidung`) bekleidet, passend zum Terrassen-Holzrost und den beiden auf der Holzverkleidung montierten Außenwandleuchten (`h = 1,60 m`).

![11 – Loggia mit Holzverkleidung der Terrassenwände und Brüstung](plans_converted/renders_interior/11_loggia_holzverkleidung.png)

---

## Ergänzende Gesamtansichten (Vogelperspektive & Dach)

| 3D-Vogelperspektive (Cutaway ohne Dachhaut) | 3D-Außenansicht (Ziegeldach, Quergiebel & 6 Kupfer-Schleppgauben) |
|---|---|
| ![3D-Vogelperspektive](plans_converted/clemensstr_73_grundriss_dg.sh3d_3d_top.png) | ![3D-Außenansicht Dach](plans_converted/clemensstr_73_grundriss_dg.sh3d_3d_roof.png) |
