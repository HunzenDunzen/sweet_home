# 6 Einrichtungsvorschläge fürs Wohnzimmer (Position Sofa & 65"-TV)

Grundlage aller 6 Varianten sind die aktualisierten Raummaße und Oberflächen (**inkl. 180°-Drehung der gesamten Wohnung, sodass ehemals Süden jetzt Norden ist**):
- **180°-Drehung (`ehem. Süd → Nord`), geneigte Gauben-Spots (`16°`), durchgängige Insel-Arbeitsplatte & Esstisch-Textur**: Die Atelierfenster-Fassade von `Wohnen / Essen / Kochen` liegt im **Norden (`y = 30,0 cm`)**, die Küche mit **komplett durchgängiger Dekton-REM-Insel- und Zeilen-Arbeitsplatte** an der **Westwand (`x = 30,0 cm`)**, der `SKOGSTA`-Esstisch nutzt die hochauflösende Bohlentextur [`plans/acacia_table.jpg`](plans/acacia_table.jpg), und die Wohnzimmerwand mit Bücherregal/Sofa/TV liegt an der **Ostwand (`x = 791,0 cm`)**; alle 4 Gaubenstrahler `We_Du-PL` in der Wohnzimmer-Gaube sind um **`16°` Richtung der seitlichen Gaubeninnenwände** geneigt.
- **Sichtbarer Stahlträger unter der Decke (`fix_stahltraeger_wohnen`)**: Über die gesamte Raumbreite (`x = 30,0 .. 791,0 cm` bei `y = 306,5 cm`) verläuft der **HEB-200-Stahlträger**, der **zur unteren Hälfte (`10,0 cm`, `Z = 285,0 .. 295,0 cm`) unter der Decke herausschaut** und in **DB 703 Eisenglimmer (`#3D4144`)** lackiert ist (inkl. direkt am Unterflansch haftender Magnetstrahler `DG-E-G1`).
- **Einbau-Bücherregal (`living_buecherregal`)**: **`190,0 × 61,0 × 295,0 cm`** in Weiß stumpfmatt (`shininess = 0.0`, bis `2,30 m` offenes Regal mit rückseitiger Kaminausklinkung, darüber grifflose Klappen bis zur `2,95 m`-Decke).
- **Dachschrägen neben der breiten Atelierfenster-Gaube**: **Ostseite (neben TV/Sofa, ehem. West) `120,0 cm` breit** (`x = 671,0 .. 791,0 cm`, Kniestock `H = 80,0 cm`), **Westseite (Küche, ehem. Ost) `90,0 cm` breit** (`x = 30,0 .. 120,0 cm`, Kniestock `H = 80,0 cm`), dazwischen die **`5,51 m` breite Gaube (`H = 295,0 cm`)** mit dem `3,00 × 2,00 m` (`6 × 4` quadratischen) Jansen-Atelierfenster (verbleibender voller Wandpfeiler östlich vom Atelierfenster: **`119,0 cm`** von `x = 552,0` bis `671,0 cm`).
- **Sofa-Module & matte Oberflächen**: 2× **Bolia `Cosima Eckmodul - Gross`** (`je 153 × 123 × 66 cm`) in **komplett mattem Cord-Stoff Petrol (`shininess = 0.0`, ohne Spiegelung)** – wahlweise **zusammen (`306 × 123 cm`)** oder **getrennt (`2× 153 × 123 cm`)** – auf **matt geöltem Echtholz-Eichen-Fischgrätparkett mit Fries** ([`plans/oak_oiled.jpg`](plans/oak_oiled.jpg)) vor **matt mit RAL 9016 gestrichenen Wänden und Dachschrägen**.

> Alle 6 Vorschläge liegen zusätzlich als direkt in Sweet Home 3D begehbare `.sh3d`-Dateien unter [`plans_converted/variants_living/`](plans_converted/variants_living/) bereit.

---

## Schnellvergleich der 6 Vorschläge

| Vorschlag | Sofa-Aufstellung (`Cosima`) | 65"-TV-Montage & Position | Sehabstand | Größte Stärke | Zu beachten |
|---|---|---|---|---|---|
| **[Vorschlag 1](#vorschlag-1--westwand-sofa--schwenkbarer-wand-tv-am-gaubenpfeiler-ohne-sideboard)** | **Zusammen (`306 cm`)** an der Ostwand (Blick West) | **Stehend auf weiß stumpfmattem Sideboard (`152×40×54 cm`)** an der Nord-Gaube (`22°` zum Sofa eingedreht) | `2,0 – 2,8 m` | Offener Raumfluss zu Kamin, Küche & Esstisch; Stauraum im weiß-matten Sideboard ganz ohne Wandhalterung | Leicht seitlicher Blickwinkel vom südlichen Sofaplatz (durch `22°`-Drehung des TVs ausgeglichen) |
| **[Vorschlag 2](#vorschlag-2--freistehendes-raumteiler-sofa--frontal-tv-flach-an-der-westwand-ohne-sideboard)** | **Zusammen (`306 cm`)** freistehend als Raumteiler (Blick West) | **Flache Wandhalterung (ohne Sideboard)** mittig an der hohen Westwand (`y = 1038 cm`) | **`2,45 m` frontal** | **Beste TV-/Heimkino-Ergonomie (`0°` frontal)** von allen Plätzen; keinerlei Fensterblendung auf dem Screen | Sofa-Rücken zeigt zum Essbereich (klare Zonierung, `62 cm` hinter Sofa zum Tisch / `1,08 m` zu Stühlen) |
| **[Vorschlag 3](#vorschlag-3--ohne-ofen-raumteiler-sofa-blick-west-links-direkt-an-heizung--65-tv-über-durchgehendem-tv-regal)** | **Zusammen (`306 cm`)** freistehend (**Blick West**, linkes/südliches Ende **direkt an Heizung**, **ohne Kaminofen**) | **Flache Wandhalterung (`UK = 52 cm`, Bildmitte `93,4 cm`) + durchgehendes TV-Regal (`389×38×44 cm`)** an der Westwand | **`2,55 m` frontal** | **`0°` Frontalblick** auf den 65"-TV + **großzügiger `1,06 m`-Durchgang** im Norden (ohne Ofen) + durchgehender Stauraum über die gesamte Westwand | Verzicht auf den Kaminofen zugunsten freier Zugänglichkeit zum Wohnbereich & `190 cm`-Bücherregal |
| **[Vorschlag 4](#vorschlag-4--getrennte-sofa-module-über-eck-offene-l-lounge--schwenk-tv-westwand-ohne-sideboard)** | **Getrennt (`2× 153 cm`) über Eck (`90°`)**: 1× Süd-Gaube (Blick Nord), 1× frei (Blick West) | **Schwenkbare Wandhalterung (ohne Sideboard)** an der Westwand (`20°` eingedreht) | `2,1 – 2,5 m` | Luftige, kommunikative Eck-Lounge; gesamtes `190 cm`-Bücherregal & `120 cm`-Dachschräge bleiben frei zugänglich | Ein Modul schaut frontal, das Eckmodul leicht schräg zum TV |
| **[Vorschlag 5](#vorschlag-5--ohne-ofen-getrennte-sofa-module-vis-à-vis-kurze-lehne-beim-tisch--65-tv-über-durchgehendem-tv-regal)** | **Getrennt (`2× 153 cm`) Vis-à-Vis** (Nord ↔ Süd, **kurze Lehne Ost beim Tisch, offen zum TV**, **ohne Kaminofen**) | **Wandhalterung + durchgehendes TV-Regal (`389×38×44 cm`) über die gesamte Westwand** | `2,2 – 2,4 m` | Durchgehender Stauraum vom Bücherregal bis zum Kniestock; man lehnt sich an die Ost-Lehne (beim Tisch) und schaut völlig frei auf den 65"-TV; sehr großzügiger Durchgang ohne Ofen | Verzicht auf den Kaminofen zugunsten maximaler Offenheit |
| **[Vorschlag 6](#vorschlag-6--sofa-auf-der-nordseite-blick-süd--65-tv-gegenüber-an-der-südwand-ein-stückchen-vor-heizung--fenster)** | **Zusammen (`306 cm`) auf der Südseite** (**Blick Richtung Norden**, `~79 cm` Lesegang vor dem `190 cm`-Regal) | **Stehend auf weiß stumpfmattem Sideboard (`152×40×54 cm`)** gegenüber an der Nord-Gaube (`x = 594, y = 78 cm`) | **`2,25 m` frontal** | **Volle Raumhöhe (`2,39–2,95 m`)** auf dem Sofa + frontaler Blick nach Norden zu TV & Atelierfenster + **keine Wandhalterung vor Fenster/Heizung nötig** | Sideboard steht mit `22 cm` Konvektionsabstand frei vor dem rechten Heizkörperende |

---

## Vorschlag 1 – Westwand-Sofa & Schwenkbarer Wand-TV am Gaubenpfeiler (ohne Sideboard)

- **Dateien**: [`vorschlag_1.yaml`](plans_converted/variants_living/vorschlag_1.yaml) | [`vorschlag_1.sh3d`](plans_converted/variants_living/vorschlag_1.sh3d)
- **Konzept**: Durch die Verbreiterung der linken Dachschräge auf **`120 cm`** ist der verbleibende hohe Gaubenwandpfeiler links vom Atelierfenster genau **`119 cm`** breit (`x = 1115 .. 1234 cm`). Ohne Sideboard lässt sich der `145,4 cm` breite 65"-TV dort über eine **schwenkbare Doppelgelenk-Wandhalterung** (`28°` Richtung Sofa eingedreht) aufhängen, ohne mit der Gaubenwange (`x = 1115 cm`), dem `80 cm`-Kniestock oder dem Heizkörper zu kollidieren.

| 2D-Grundrissausschnitt | 3D-Ansicht A (Blick auf Schwenk-TV, Sofa & 120cm-Schräge) |
|---|---|
| ![Vorschlag 1 Grundriss](plans_converted/renders_living_proposals/v1_grundriss.png) | ![Vorschlag 1 Ansicht 1](plans_converted/renders_living_proposals/v1_ansicht_1.png) |

![Vorschlag 1 Ansicht 2 – Raumüberblick mit 190cm Bücherregal & Kaminofen](plans_converted/renders_living_proposals/v1_ansicht_2.png)

---

## Vorschlag 2 – Freistehendes Raumteiler-Sofa & Frontal-TV an der Westwand (ohne Sideboard)

- **Dateien**: [`vorschlag_2.yaml`](plans_converted/variants_living/vorschlag_2.yaml) | [`vorschlag_2.sh3d`](plans_converted/variants_living/vorschlag_2.sh3d)
- **Konzept**: Das `306 cm` Sofa rückt als **freistehender Raumteiler** in die Raummitte (`x = 1246 cm`) und blickt nach **Westen**. Dadurch hängt der **65"-TV (`145,4 × 82,8 cm`) flach ohne Sideboard direkt an der Westwand** (`y = 1040 cm`, mit über `40 cm` Luft unter der Dachschräge). Alle Sitzplätze schauen im **exakten `90°`-Winkel (`~2,45 m` Sehabstand)** ohne Seitenlicht-Spiegelung auf den Bildschirm, während das `6×4`-Atelierfenster komplett frei im Raum wirkt.

| 2D-Grundrissausschnitt | 3D-Ansicht A (Blick vom Atelierfenster zwischen TV & Sofa zum 190cm-Regal) |
|---|---|
| ![Vorschlag 2 Grundriss](plans_converted/renders_living_proposals/v2_grundriss.png) | ![Vorschlag 2 Ansicht 1](plans_converted/renders_living_proposals/v2_ansicht_1.png) |

![Vorschlag 2 Ansicht 2 – Blick vom Kamin über das Raumteiler-Sofa zur TV-Westwand](plans_converted/renders_living_proposals/v2_ansicht_2.png)

---

## Vorschlag 3 – Ohne Ofen: Raumteiler-Sofa (Blick West, links direkt an Heizung) & 65"-TV über durchgehendem TV-Regal

- **Dateien**: [`vorschlag_3.yaml`](plans_converted/variants_living/vorschlag_3.yaml) | [`vorschlag_3.sh3d`](plans_converted/variants_living/vorschlag_3.sh3d)
- **Konzept**: Das `306 cm` breite `Cosima`-Sofa schaut als **freistehender Raumteiler nach Westen** (`x = 1246 cm`), rückt aber nach Süden, sodass sein **linkes (südliches) Ende direkt bündig an den Heizkörper** vor dem Atelierfenster anschließt (`y = 935,8 .. 1241,8 cm`). Gleichzeitig **entfällt der Kaminofen**, wodurch am Kaminpfeiler ein **`1,06 m` breiter, völlig freier Durchgang** vor dem `190 cm`-Bücherregal in den Wohnbereich entsteht. An der Westwand läuft das **durchgehende Eiche-TV-Regal (`389 × 38 × 44 cm`)** über die gesamte Wandlänge; exakt mittig gegenüber dem Sofa (`y = 1088,8 cm`) hängt der **65"-TV auf optimaler Sitz-Augenhöhe (`UK = 52 cm` / `8 cm` über dem TV-Regal, Bildmitte `93,4 cm`, `15,7 cm` Luft unter der `40,36°`-Dachschräge)**.

| 2D-Grundrissausschnitt | 3D-Ansicht A (Blick über das Sofa auf den mittigen 65"-TV, 3,89m-TV-Regal & 190cm-Bücherregal) |
|---|---|
| ![Vorschlag 3 Grundriss](plans_converted/renders_living_proposals/v3_grundriss.png) | ![Vorschlag 3 Ansicht 1](plans_converted/renders_living_proposals/v3_ansicht_1.png) |

![Vorschlag 3 Ansicht 2 – Blick durch den freien 1,06m-Durchgang (ohne Ofen) auf Sofa an Heizung, durchgehendes TV-Regal & Atelierfenster](plans_converted/renders_living_proposals/v3_ansicht_2.png)

---

## Vorschlag 4 – Getrennte Sofa-Module über Eck (Offene L-Lounge) & Schwenk-TV Westwand (ohne Sideboard)

- **Dateien**: [`vorschlag_4.yaml`](plans_converted/variants_living/vorschlag_4.yaml) | [`vorschlag_4.sh3d`](plans_converted/variants_living/vorschlag_4.sh3d)
- **Konzept**: Die beiden `153 × 123 cm` großen `Cosima`-Module werden **getrennt** und im **90°-Winkel als offene Eck-Lounge** gestellt: ein Modul steht vor dem linken Gaubenbereich mit Blick nach Norden zu Kamin & Bücherregal, das zweite steht luftig frei im Raum mit Blick nach Westen. Der **65"-TV hängt ohne Sideboard an einer um `18°` geschwenkten Wandhalterung an der Westwand**, sodass man von beiden Modulen bequem fernsieht und vor dem `190 cm`-Bücherregal über `1,10 m` freie Lesefläche bleibt.

| 2D-Grundrissausschnitt | 3D-Ansicht A (Blick vom Bücherregal in die offene Eck-Lounge & zum Wand-TV) |
|---|---|
| ![Vorschlag 4 Grundriss](plans_converted/renders_living_proposals/v4_grundriss.png) | ![Vorschlag 4 Ansicht 1](plans_converted/renders_living_proposals/v4_ansicht_1.png) |

![Vorschlag 4 Ansicht 2 – Diagonale Raumansicht über beide getrennten Cosima-Module](plans_converted/renders_living_proposals/v4_ansicht_2.png)

---

## Vorschlag 5 – Ohne Ofen: Getrennte Sofa-Module Vis-à-Vis (kurze Lehne beim Tisch) & 65"-TV über durchgehendem TV-Regal

- **Dateien**: [`vorschlag_5.yaml`](plans_converted/variants_living/vorschlag_5.yaml) | [`vorschlag_5.sh3d`](plans_converted/variants_living/vorschlag_5.sh3d)
- **Konzept**: Der **Kaminofen entfällt**, wodurch der Übergang zwischen Eingang/Küche und Wohnbereich völlig frei wird. Beide `153 cm`-`Cosima`-Module stehen sich **Vis-à-Vis (Nord ↔ Süd)** gegenüber – mit **getauschten Seiten**, sodass die **kurze Seitenlehne (`30 cm`) jeweils auf der Ostseite beim Esstisch** liegt (als gemütliche Rückenlehne zum Fernsehen!) und beide Sofas **zum Fernseher hin komplett offen** sind. Unter dem **65"-Wand-TV** läuft ein **durchgehendes geöltes Eiche-TV-Regal (`389,0 × 38,0 × 44,0 cm`, 6 Felder mit offenen Regalfächern & grifflosen Schubladen)** über die **gesamte freie Länge der Westwand** – nahtlos vom `190 cm`-Bücherregal (`y = 855,4 cm`) bis zum `80 cm`-Kniestock (`y = 1244,4 cm`).

| 2D-Grundrissausschnitt | 3D-Ansicht A (Blick zwischen den zum TV offenen Vis-à-Vis-Modulen auf das 3,89m-TV-Regal & 65"-TV) |
|---|---|
| ![Vorschlag 5 Grundriss](plans_converted/renders_living_proposals/v5_grundriss.png) | ![Vorschlag 5 Ansicht 1](plans_converted/renders_living_proposals/v5_ansicht_1.png) |

![Vorschlag 5 Ansicht 2 – Blick vom offenen Kaminpfeiler (ohne Ofen) über Lounge & durchgehendes TV-Regal zum Atelierfenster](plans_converted/renders_living_proposals/v5_ansicht_2.png)

---

## Vorschlag 6 – Sofa auf der Nordseite (Blick Süd) & 65"-TV gegenüber an der Südwand (ein Stückchen vor Heizung / Fenster)

- **Dateien**: [`vorschlag_6.yaml`](plans_converted/variants_living/vorschlag_6.yaml) | [`vorschlag_6.sh3d`](plans_converted/variants_living/vorschlag_6.sh3d)
- **Konzept**: Beide `Cosima`-Module stehen zusammen (`306 × 123 × 66 cm`) auf der **Nordseite** des Wohnbereichs (`x = 996,0 .. 1302,0 cm`, `y = 934,0 .. 1057,0 cm`) und **schauen nach Süden** Richtung Atelierfenster. Hinter dem Sofa verbleibt ein bequemer **`78,6 cm` breiter Lesegang** vor dem `190 cm`-Bücherregal, und auch unter der westlichen `120 cm`-Dachschräge besteht auf der gesamten Sofatiefe volle Stehhöhe (`2,39–2,95 m`). Direkt gegenüber auf der **Südwand** ist die Wandplatte der Halterung fest im massiven **`119 cm` breiten Mauerwerkspfeiler links vom Atelierfenster (`x = 1174 .. 1210 cm`)** verankert; über die `32 cm` tiefe Abstandshalterung schwebt das **65"-Display (`x = 1119,3 .. 1264,7 cm`, `UK = 62 cm`, Bildmitte `103,4 cm`)** kollisionsfrei **`6,0 cm` vor der Vorderkante des Heizkörpers** und `~31 cm` vor dem linken Rand des Atelierfensters (`~2,45 m` frontaler Sehabstand).

| 2D-Grundrissausschnitt | 3D-Ansicht A (Blick über das Nord-Sofa nach Süden auf den Wand-TV vor Heizung/Atelierfenster & DB-703-Träger) |
|---|---|
| ![Vorschlag 6 Grundriss](plans_converted/renders_living_proposals/v6_grundriss.png) | ![Vorschlag 6 Ansicht 1](plans_converted/renders_living_proposals/v6_ansicht_1.png) |

![Vorschlag 6 Ansicht 2 – Diagonale Raumansicht von Südost über Wand-TV, Nord-Sofa, Kaminofen & DB-703-Stahlträger](plans_converted/renders_living_proposals/v6_ansicht_2.png)
