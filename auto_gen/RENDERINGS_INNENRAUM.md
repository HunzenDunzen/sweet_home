# Innenraum-Renderings – Übersicht (`Clemensstr. 73 – Dachgeschoss`)

Vollständige visuelle Raumübersicht aller Innenräume des Dachgeschosses aus dem automatisch generierten Sweet-Home-3D-Modell ([`plans_converted/clemensstr_73_grundriss_dg.sh3d`](plans_converted/clemensstr_73_grundriss_dg.sh3d)), fotorealistisch gerendert über die automatisierte **SH3D → Blender 4.3 Cycles GPU (`Intel Arc oneAPI` + `OpenImageDenoise`)**-Pipeline in `1200 × 826` HD-Auflösung:

```powershell
# Alle 4 Übersichts-3D-Ansichten + alle 15 Innenraum-Renderings (1200x826, Cycles GPU + OIDN):
uv run python scripts/render_blender.py --photos

# Gezielt einzelne Räume neu rendern (z. B. Bad & WC):
uv run python scripts/render_blender.py --photos --no-overview --filter 07_bad,10_wc
```

> **Stand der Renderings**: Alle Aufnahmen zeigen die um **180° gedrehte Wohnung** (`ehemals Süden → jetzt Norden`), die **nach außen verschobenen, außenwand-bündigen Gaubenfenster** mit **entsprechend tieferen matten Fensterbrettern aus hellem Juramarmor (`3 cm` Dicke, `28,35–34,15 cm` Tiefe, `2,5 cm` Überstand, `plans/jura_marmor_hell.jpg`)** und **vor der Wandebene montierten Typ-33-Heizkörpern** in `Kind 1`, `Kind 2`, `Schlafen` und `priv. Arbeiten`, die **mit Holz verkleidete Loggia (`Terrassenwände mit Holzverkleidung`)**, in der **Küche die schmalen schwarzen Pendelleuchten (`Ø 10,5 cm`), die Küchenarmatur aus gebürstetem Edelstahl sowie die Online-3D-Modelle der Barhocker und Tonon-Esszimmerstühle**, in **`Kind 1` das `180 × 200 cm` Bett an der Nordwand (`5 cm` Abstand), den nach `plans/schrank.jpg` / `schrank2.jpg` geschätzten antiken Gründerzeitschrank (`152 × 62 × 212 cm`) an der Ostwand und die `3,00 m` weiße `PAX`-Schrankwand**, im **`Arbeitszimmer` Schreibtisch, Bürostuhl und kleines Bücherregal**, im **`Bad` die `60 × 60 cm` `plans/greige.jpg`-Wandfliesen in der Riffelglas-Duschkabine, den Sprossen-Handtuchheizkörper (Online-3D-Modell) und die nach oben an die Decke gerichteten Türleuchten** sowie im **`Flur` die Richtung Wand (nicht Richtung Boden) leuchtende Lichtvoute**.

---

## Raumübersicht

| Nr. | Raum / Perspektive | Datei | Deckengeometrie | Zentrale Ausstattung, Materialien & Beleuchtung |
|---:|---|---|---|---|
| **01** | **Wohnen / Essen / Kochen – Gesamtansicht** | [`01_wohnen_gesamt.png`](plans_converted/renders_interior/01_wohnen_gesamt.png) | Matt RAL-9016 gestrichene 40,36°-Giebelschräge (First `466 cm`), **`5,51 m` breite Atelierfenster-Gaube (`295 cm`)**, **zur unteren Hälfte sichtbarer Stahlträger in DB 703 (`y = 991,5 cm`)** + **links `120 cm` und rechts `90 cm` breite 40,36°-Dachschräge (`80 cm` Kniestock)** | IKEA `SKOGSTA` Esstisch, mattes Bolia `Cosima` Sofa, `190 cm`-Bücherregal, **DB-703-Stahlträger mit Magnetspots**, **4× gerichtete Strahler `We_Du-PL`**, **DFF-Laibungs-LEDs**, **Eiche-Küchenregal mit Unterbau-LED** |
| **02** | **Küche & Spüleninsel – weiße Inselseiten, Holzregal mit 3 Deko-Objekten & Dachschrägen-Eichenschrank** | [`02_kueche_dekton_rem.png`](plans_converted/renders_interior/02_kueche_dekton_rem.png) | **`90 cm` breite 40,36°-Hauptdachschräge** entlang der Westwand (`466 → 80 cm` Kniestock) mit vertikaler Gaubenwange zur `295 cm`-Gaube | Schüller `SAA Salona` Weiß matt mit Messinggriffen, **Kücheninsel seitlich komplett weiß matt**, Arbeitsplatte & **50 cm Rückwand (`plans/slab.jpg`)**, **Eiche-Regalbrett mit 3 Deko-Objekten**, **maßgefertigter `50 cm` tiefer Eiche-Geschirr-/Vitrinenschrank in der NW-Schräge** |
| **02b** | **Küche Nord-West-Ecke – Maßgefertigter Eichenholz-Geschirr- & Vitrinenschrank unter 40,36°-Schräge** | [`02b_kueche_eichenschrank.png`](plans_converted/renders_interior/02b_kueche_eichenschrank.png) | **`90 cm` breite 40,36°-Dachschräge** (`184,5 → 79,8 cm` am `80 cm`-Kniestock) neben der vertikalen Gaubenwange (`x = 120 cm`) | **`123,2 × 50,0 cm` Schrank aus geölter Eiche (`H = 79,8 → 184,5 cm`)**, **unten geschlossene Eichenholztüren für Geschirr**, **oben abgeschrägte Eiche-Glastüren mit Blick auf Weingläser, Sektflöten, Wassergläser & Karaffe**, Messinggriffe |
| **02c** | **Küche – Alternative Perspektive 2 mit 3× Rahmenglas-Oberschränken (`80 cm`) statt Eiche-Regalbrett** | [`02c_kueche_oberschraenke.png`](plans_converted/renders_interior/02c_kueche_oberschraenke.png) | **`90 cm` breite 40,36°-Hauptdachschräge** entlang der Westwand (`466 → 80 cm` Kniestock) | **3× Schüller `SAA Salona` Rahmenglas-Oberschränke (`80×37×90,5 cm`, `2×40 cm` Glastüren mit Sprosse & Messinggriffen, `OK = 238 cm` bündig zu den Hochschränken) anstelle des Eiche-Regalbretts**, Unterbau-LED & `53,5 cm` `Dekton REM`-Rückwand |
| **03** | **Wohn- & Esszimmer – Atelierfenster (`6×4`) & Nero-Assoluto-Fensterbrett** | [`03_wohnzimmer_atelierfenster.png`](plans_converted/renders_interior/03_wohnzimmer_atelierfenster.png) | **`5,51 m` breite Gaube (`295,0 cm`)** + **links `120 cm` und rechts `90 cm` breite 40,36°-Dachschräge mit vertikalen Gaubenwangen und `80 cm` Kniestock** | **`3,00 × 2,00 m` Jansen-Stahl-Atelierfenster (`6 × 4`)** mit **mattem `Nero Assoluto`-Fensterbrett (`2 cm`, `2,5 cm` Überstand)**, **4× gerichtete Strahler `We_Du-PL`**, `SKOGSTA` Esstisch + `Ma-ZE`, 65"-TV auf hellem Sideboard, mattes `Cosima` Sofa |
| **04** | **Schlafen – Doppel-Schleppgaube Nord, 2× IKEA `TROFAST` Raumteiler (`93×44×91 cm`), `TICAA` Rutschbett & Ehrenkind-Hausbett `Lille`** | [`04_schlafen_gauben.png`](plans_converted/renders_interior/04_schlafen_gauben.png) | Matt gestrichene 40,36°-Hauptdachschräge (`466 → 98 cm`) + 2× 10°-Schleppgauben (`238 cm`, bündige Spots) & 2× DFF | **Unter beiden großen 40,36°-Dachschrägen je 1× IKEA `TROFAST` (`93×44×91 cm`)**, **`TICAA` Hochbett mit Rutsche** (Westwand), **Ehrenkind Panorama-Hausbett `Lille` mit Betthimmel & Wimpelkette** (Ostwand), Bestands-Holzbalken |
| **04b** | **Schlafen – Gegenblick auf antiken Gründerzeitschrank, IKEA `MALM` Wickelkommode (6 Schubladen), Hausbett `Lille` & `TICAA`-Bett** | [`04b_schlafen_kinderbetten.png`](plans_converted/renders_interior/04b_schlafen_kinderbetten.png) | Matt gestrichene 40,36°-Hauptdachschräge bis First (`466 cm`) & 2× DFF | **Historischer Gründerzeit-Kleiderschrank (`152×62×212 cm`)** & **IKEA `MALM` Kommode mit 6 Schubladen (`160×48×78 cm`) + Wickelaufsatz** an der Südwand beidseitig von `Türe B`, **Ehrenkind-Hausbett `Lille`**, **`TICAA` Rutschbett** |
| **05** | **Kind 1 – Bett neben dem Holzbalken & weiße IKEA-`PAX`-Kassettenfront-Schrankwand (`3,00 m`)** | [`05_kind1.png`](plans_converted/renders_interior/05_kind1.png) | Matt gestrichene 40,36°-Hauptdachschräge (`466 → 98 cm`) + 10°-Schleppgaube Nord (flächenbündige Spots) & 2× DFF | **`180×200 cm` Bett direkt neben den Bestands-Holzbalken geschoben**, an der Südseite **IKEA `PAX` weiß mit Kassettenfronten & schwarzen Griffen**, Gründerzeittür & `8 cm` Berliner Randleisten |
| **05b** | **Kind 1 – Blick auf Bett neben dunklem Holzbalken, freie Ostwand & Gaube mit tiefem Juramarmor-Fensterbrett** | [`05b_kind1_antikschrank.png`](plans_converted/renders_interior/05b_kind1_antikschrank.png) | Matt gestrichene 40,36°-Hauptdachschräge (`466 → 98 cm`) + 10°-Schleppgaube Nord (bündige `Dot 28`-Spots) | **Bett direkt neben dem dunklen Holzbalken** (Gründerzeitschrank ins Schlafzimmer umgezogen), **außenbündiges Gaubenfenster mit tiefem Juramarmor-Fensterbrett (`33,95 cm`)** |
| **06** | **Kind 2 – Schleppgaube Süd (außenbündiges Fenster, tiefes Juramarmor-Fensterbrett `28,35 cm`)** | [`06_kind2.png`](plans_converted/renders_interior/06_kind2.png) | Matt gestrichene 40,36°-Hauptdachschräge (`466 → 98 cm`) + 10°-Schleppgaube Süd & 1× DFF | **Außenbündiges Gaubenfenster**, **tiefes mattes Juramarmor-Fensterbrett (`28,35 cm`)**, **Kermi `X2 Plan` Typ-33-HK vor der Wandebene**, 48V-Schiene `St-ST6` |
| **06b** | **Kind 2 – IKEA `PAX` an Nordwand (helle Holzfront, schwarze Knopfgriffe, 4 Schubladen + Türe)** | [`06b_kind2_pax.png`](plans_converted/renders_interior/06b_kind2_pax.png) | Matt gestrichene 40,36°-Hauptdachschräge bis Firstwand (`466 cm`) & 1× DFF | **IKEA `PAX` an Nordwand (`100 cm` Doppelelement + `50 cm` Einfachelement mit unten 4 Schubladen und oben 1 Türe)**, **helle Holzfront & schwarze Knopfgriffe** |
| **07** | **Bad – `60×60 cm` `Neogres`-Wandfliesen, eingeschaltete Gauben-Spots, `GROHE Essence` 4-Loch-Wannenrandarmatur & `90 cm`-Waschtisch** | [`07_bad.png`](plans_converted/renders_interior/07_bad.png) | **Um `20 cm` niedriger abgehängte matte RAL-9016-GK-Decke auf `237,0 cm`** (mit **eingeschalteten, `20°` geneigten `Dot 28`-Gaubenstrahlern**) + 40,36°-Schräge Süd | **`60×60 cm` `plans/neogres.png` an Ostwand unter Spiegel sowie Südwand unter Fenster & hinter Badewanne (ohne Dachschräge)**, **Duravit `DuraSenja` mit `GROHE Essence` 4-Loch-Fliesenrandkombination**, `AddStoris` Weiß matt & beiger Seifenspender |
| **07b** | **Bad – Riffelglas-Dusche mit eingeschalteten Dusch-Spots, `GROHE Essence UP / Euphoria 260`-System & gefliester Westwand (`Neogres`)** | [`07b_bad_dusche_riffelglas.png`](plans_converted/renders_interior/07b_bad_dusche_riffelglas.png) | **Um `20 cm` niedriger abgehängte GK-Decke auf `237,0 cm`** mit **eingeschalteten flächenbündigen `Dot 28 Wet IP44` Dusch-Spots** + 40,36°-Schräge Süd | **`100×100×210 cm` Riffelglas-Dusche mit `GROHE Essence UP` + `Euphoria 260 SmartControl` + `Rainshower 130` + `KEUCO` Eckkorb**, **Westwand zwischen Dusche und Dachschräge/Wanne mit `60×60 cm` `Neogres` gefliest** |
| **08** | **Flur – `6 cm` polierter Messingstreifen an der Lichtvoute, dünnere Fries-Fuge & Gründerzeit-Türen** | [`08_flur.png`](plans_converted/renders_interior/08_flur.png) | Feuerhemmende waagrechte matte RAL-9016-GK-Decke auf **`257,0 cm`** mit **nordseitiger Deckenvoute (`257,0 → 263,5 cm`) über die gesamte Flurlänge** | **`6 cm` breiter polierter Messingstreifen oben an der Nordwand an der Lichtvoute `Wi-VO_GI-ME`**, **feinere Fries-Fuge (`8,5 mm`) im Fischgrätparkett**, weiße Gründerzeit-Türen & `8 cm` Berliner Randleisten |
| **09** | **priv. Arbeiten – Schreibtisch, kleines Regal, außenbündiges Gaubenfenster & tiefes Fensterbrett** | [`09_arbeiten.png`](plans_converted/renders_interior/09_arbeiten.png) | Matt gestrichene 40,36°-Hauptdachschräge (`352 → 98 cm`) + 10°-Schleppgaube Süd (`238 cm`) | **Schreibtisch (`135×68 cm`) mit Bürodrehstuhl**, **kleines Bücherregal (`82×32×108 cm`)**, **außenbündiges Gaubenfenster mit tiefem Juramarmor-Fensterbrett (`34,15 cm`)**, Typ-33-HK |
| **10** | **WC – `Skygres Bianco Matte Wand 7,5×15×1 cm`, runder LED-Spiegel & `110 cm` Abkofferung** | [`10_wc.png`](plans_converted/renders_interior/10_wc.png) | Matt gestrichene **`22,0°`-Decke Süd (`309,0 → 191,2 cm`)** bis an die Außenfassade mit **weiß matt lackiertem Fenster rechts (`50,4 × 50,4 cm`, ohne Kreuz)** | **`11800007 Skygres Bianco Matte Wand 7,5×15×1 cm` (`plans/skygres_bianco.png`) um Waschbecken & auf `110 cm`-Abkofferung**, **runder `Ø 60 cm`-LED-Spiegel**, heller Holzbalken, beiger Seifenspender & `AddStoris` Weiß matt |
| **11** | **Loggia / Terrasse – `DB 703` Stahl-Pergola (`40×40 mm`), U-Absturzsicherung, `20 cm` Stahlseile mit Schlingpflanze, Holzbank & Bistro-Set** | [`11_loggia_holzverkleidung.png`](plans_converted/renders_interior/11_loggia_holzverkleidung.png) | **`40×40 mm` Stahl-Pergola in `DB 703` Eisenglimmer matt** (hinten unter Dachansatz, vorne auf senkrechten Stützen innen an der Brüstung) + **`20 cm` Stahlseile mit Schlingpflanze** + `74 cm` Dachüberstand | **U-förmige `40×40 mm` `DB 703` Absturzsicherung außen vor der Brüstung (an den Stützen befestigt)**, **eingebaute Lärchen-Holzbank**, **`+10 cm` Holzrost**, **Bistro-Marmortisch mit 4 Stühlen** |

---

## 1. Wohnen / Essen / Kochen – Gesamtansicht (`SO → NW`)

Blick aus der Süd-Ost-Ecke am Atelierfenster diagonal durch den offenen Wohn-, Ess- und Kochbereich: vorne rechts der **IKEA `SKOGSTA` Esstisch (`235 × 100 cm`, Akazie/schwarz)** unter der Pendelleuchte `Ma-ZE`, links das **Bolia `Cosima` Sofa in Petrol-Cord** und das bis unter die auf **`295,0 cm`** erhöhte waagrechte Decke reichende **stumpfmatte Einbau-Bücherregal** (bis `2,30 m` offene Regalfächer, darüber `2,30–2,95 m` grifflose Klappen), mittig der gusseiserne **`LEDA Corna PS` Kaminofen** am Kaminblock und rechts die **Schüller-Küche mit Spüleninsel** unter der hohen 40,36°-Giebelschräge (`466 cm`) mit zwei Dachflächenfenstern.

![01 – Wohnen / Essen / Kochen Gesamtansicht](plans_converted/renders_interior/01_wohnen_gesamt.png)

---

## 2. Küche & Spüleninsel – Cosentino `Dekton REM` (`slab.jpg`) & Eiche-Regalbrett mit Unterseiten-LED (`W → OSO`)

Detailansicht der Küche (`plans_converted/kueche_familie_haupt.yaml`):
- **Arbeitsplatten, 50 cm Rückwand & Eiche-Wandregal mit Unterseiten-LED**: Sowohl die Insel- und Zeilen-Arbeitsplatte (`H = 94,0 cm`) als auch die **50 cm hohe Wand-Nischenrückwand (`321,6 × 50,0 cm`, `H = 94,0–144,0 cm`)** verwenden die Großformat-Plattentextur **`plans/slab.jpg`**. Direkt darüber schließt ein **geöltes Eiche-Regalbrett (`321,6 × 24,0 × 3,8 cm`, `UK = 144,0 cm`)** mit **auf der Unterseite eingefrästem, blendfrei gerichtetem LED-Streifen (`DG-E-K1`)** an, der die Rückwand und Arbeitsplatte warmweiß ausleuchtet.
- **Fronten & Beschläge**: Schüller `SAA Salona` Weiß matt (`K102L`) ohne Oberschränke und ohne Aufsatz-Gerätegarage, ausgestattet mit **gebürsteten Messinggriffen**, freistehender Spüleninsel, **2× `MID.YOU` Barhockern (`Webstoff Braun / Eisen`)**, zwei Insel-Pendelleuchten sowie **beidseitigen LED-Streifen in den langen Laibungskanten der beiden Dachflächenfenster**.
- **Maßgefertigter Dachschrägen-Geschirr- & Vitrinenschrank in der Nord-West-Ecke (`kueche_eichenschrank_schraege`)**: Schließt an der Westwand direkt nördlich an die `60 cm` tiefe Küchenzeile an (`123,2 × 50,0 cm`, `y = 53,8..177,0 cm`) und schmiegt sich von `184,5 cm` exakt unter der `40,36°`-Dachschräge bis an den `80,0 cm` hohen Nord-Kniestock (`79,8 cm`). Unten geschlossene geölte Eichenholztüren (`H = 90 cm`, bündig zur Korpuslinie der Küche) mit Fachböden für Geschirr; darüber zwei trapezförmige Eiche-Rahmenglastüren mit Klarglas und Blick auf Gläser, Sektflöten, Weingläser und Karaffe (alle Türen auf der jeweils höheren Südseite angeschlagen, mit gebürsteten Messinggriffen).

![02 – Küche mit Cosentino Dekton REM Arbeitsplatte & 50 cm Nischenrückwand](plans_converted/renders_interior/02_kueche_dekton_rem.png)

![02b – Maßgefertigter Eichenholz-Geschirr- und Vitrinenschrank in der Nord-West-Dachschräge](plans_converted/renders_interior/02b_kueche_eichenschrank.png)

![02c – Alternative Perspektive 2 mit 3× Schüller Rahmenglas-Oberschränken anstelle des Eiche-Regalbretts](plans_converted/renders_interior/02c_kueche_oberschraenke.png)

---

## 3. Wohn- & Esszimmer – 2,00 m Jansen-Atelierfenster (`6 × 4` quadratisch) & breite Gaube mit `120 cm` / `90 cm` Seitenschrägen (`N → S`)

Blick vom Übergang Küche/Kaminofen Richtung Südfassade:
- **Atelierfenster (`win_atelier_south`)**: Nach oben auf **`2,00 m` Höhe** vergrößertes **Jansen-Stahl-Atelierfenster (`300,2 × 200,0 cm`, `BRH = 83,0 cm`, Sturzoberkante `283,0 cm`)** mit **`6 × 4` (= 24) quadratischen Fensterelementen** (`je ca. 50 × 50 cm`) in anthrazitfarbenen Stahlprofilen (`#383E42`).
- **Breite Gaube (`5,51 m`) mit `120 cm` (West) / `90 cm` (Ost) seitlichen Dachschrägen & `80 cm` Kniestock**: Die matt weiß gestrichene waagrechte Decke auf **`295,0 cm`** erstreckt sich wie eine breite Gaube über `x = 1115,0 .. 1666,0 cm`; **links (`x = 995,0 .. 1115,0 cm`, Breite `120,0 cm`) und rechts (`x = 1666,0 .. 1756,0 cm`, Breite `90,0 cm`) läuft die `40,36°`-Dachschräge von einem `80,0 cm` hohen Kniestock schräg nach oben** bis zum H-Träger (`y = 991,5 cm`), seitlich eingefasst durch vertikale weiße **Gaubenwangen** (`x = 1115,0 cm` und `x = 1666,0 cm`). Über dem **`190 cm` breiten** Bücherregal und nördlichen Sofamodul (`x ≤ 1313,8 cm`, `y ≤ 991,5 cm`) bleibt die abgehängte Decke waagrecht auf `295,0 cm`.
- **Möblierung & matte Oberflächen**: Der **IKEA `SKOGSTA` Esstisch** mit 6 Stühlen und Pendelleuchte `Ma-ZE` ist um `45 cm` Richtung Küchenzeile gerückt (`x = 1487,0 cm`); am linken Gaubenpfeiler hängt der **65-Zoll-TV (`145,4 × 82,8 cm`) an einer schwenkbaren Gelenkarm-Wandhalterung** (Standardvariante – alle 5 Varianten siehe [`VORSCHLAEGE_WOHNZIMMER.md`](VORSCHLAEGE_WOHNZIMMER.md)) gegenüber dem **matten Bolia `Cosima` Sofa** (Cord Petrol) auf **matt geöltem Echtholz-Eichen-Fischgrätparkett mit Fries** ([`plans/oak_oiled.jpg`](plans/oak_oiled.jpg)).

![03 – Wohnzimmer mit 2,00 m Jansen-Atelierfenster (4x6) und 295 cm Decke](plans_converted/renders_interior/03_wohnzimmer_atelierfenster.png)

---

## 4. Schlafen – Doppel-Schleppgaube Nord, 2× IKEA `TROFAST` Raumteiler (`93 × 44 × 91 cm`) & 2 Kinderbetten

Blick von der Flurtür (`Türe B`) nach Norden sowie Gegenblick von den Nordgauben: unter den **beiden großen `40,36°`-Dachschrägen** (westlich der Westgaube und mittig zwischen beiden Gauben) steht jeweils **1× IKEA `TROFAST` Aufbewahrung mit 9 weißen Boxen (`s19612571`, Raumteiler Kiefer weiß gebeizt, hell / weiß, `93 × 44 × 91 cm`, offizielles 3D-Modell)**, links an der Westwand das **`TICAA` Hochbett mit Rutsche (`90 × 200 cm`, Kiefer weiß)**, rechts an der Ostwand das **IKEA `KURA` Kinderbett mit Baldachin (`90 × 200 cm`)** und mittig der dunkle Bestands-Holzbalken.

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

## 10. WC – `110 cm` Abkofferung (`-20 cm`), hellere Ausleuchtung, neutrale Greige-Fliesen & `hansgrohe AddStoris` Weiß matt

Blick von `Türe E` nach Süden in das Gäste-WC: das Fenster sitzt **außen an der Fassade (`y = 959,4 cm`) auf der von innen gesehen rechten Seite (`50,4 × 50,4 cm`, weiß matt lackiert, ohne inneres Sprossenkreuz)**; das WC bleibt an seiner Position vor der **um `20 cm` auf `110 cm` Höhe abgesenkten Abkofferung**, auf deren **Oberseite die Klospülung (`Drückerplatte`)** eingelassen ist. Rund um das **`50 × 25 cm` Handwaschbecken** (`90 × 120 cm` Fliesenspiegel) sowie **auf der `110 cm`-Abkofferung oben und frontal** sind **matte kleine senkrechte Stäbchenfliesen** verlegt, kombiniert mit **neutralisierten `30 × 30 cm` Greige-Bodenfliesen ohne Rotstich** und allen 5 **`hansgrohe AddStoris` Elementen in Weiß matt** (`Q mit Ablage`, `S Handtuchhaken doppelt`, `S Ersatzpapierrollenhalter`, `Abfalleimer` und `S Toilettenbürstenhalter Wandmontage`).

![10 – WC mit 110cm-Abkofferung, neutralen Greige-Fliesen und hansgrohe AddStoris Weiß matt](plans_converted/renders_interior/10_wc.png)

---

## 11. Loggia / Dachterrasse – Zurückversetzte Westwand auf Küchenwand-Flucht, Dachüberstand, Holzbank & Bistro-Set

Blick in die südwestliche Loggia (`Terrasse`): auf der rechten Seite (Westen) ist die **Loggia-Wand nach hinten auf die Verlängerung der Küchen-Westwand (`x = 30,0 cm`) verschoben**, während **das schräge Dach an der bisherigen Öffnungslinie (`x = 104,0 cm`) als Dachüberstand** stehen bleibt; der überdachte Bereich darunter ist als **eingebaute Holzbank aus geölter Lärche (`220,3 × 72,8 × 82 cm`)** auf dem **`+10,0 cm` erhöhten Holzrost-Boden** ausgebildet, ergänzt durch die **waagrecht verlegte Lärchen-Holzverkleidung** aller Innenwände und den **runden Bistro-Marmortisch (`Ø 76 × 73 cm`) mit 4 passenden französischen Bistrostühlen**.

![11 – Loggia mit zurückversetzter Westwand, Dachüberstand, Holzbank und Bistro-Set](plans_converted/renders_interior/11_loggia_holzverkleidung.png)

---

## Ergänzende Gesamtansichten (Vogelperspektive & Dach)

| 3D-Vogelperspektive (Cutaway ohne Dachhaut) | 3D-Außenansicht (Ziegeldach, Quergiebel & 6 Kupfer-Schleppgauben) |
|---|---|
| ![3D-Vogelperspektive](plans_converted/clemensstr_73_grundriss_dg.sh3d_3d_top.png) | ![3D-Außenansicht Dach](plans_converted/clemensstr_73_grundriss_dg.sh3d_3d_roof.png) |
