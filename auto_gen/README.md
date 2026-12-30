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
      ├─► Nativer Sweet-Home-3D-Engine- & 2D-Render-Check (scripts/check_sh3d_native.py)
      └─► Fotorealistische Blender-4.3-Cycles-GPU-Pipeline + OIDN (scripts/render_blender.py)
             ├─► 4× 3D-Übersichten + 15× HD-Innenraum-Renderings (1200×826)
             └─► On-Demand 9:16-Full-HD-Handy-Rundgang-Video (1080×1920 MP4)
```

### Aktueller Projektumfang (`Clemensstr. 73 – Grundriss DG`, um 180° gedreht: ehem. Süd → Nord)
- **180°-Drehung der gesamten Wohnung (`Süden → Norden`)**: Das gesamte Modell (Grundriss, Schnitte, Küche, Möblierung, alle 6 Wohnzimmer-Varianten, Beleuchtung und Kameras) ist starr um **180°** um das Gebäudezentrum `(893,0; 649,0 cm)` gedreht (`x' = 1786,0 - x`, `y' = 1298,0 - y`, `angle' = angle + 180°`), sodass die Seite mit **Atelierfenster, Wohnen/Essen/Kochen, Schlafen und Kind 1 nun im Norden (`y ≈ 0..513 cm`, im Plan oben)** und die Seite mit **Terrasse, priv. Arbeiten, WC, Treppenhaus, Bad und Kind 2 nun im Süden (`y ≈ 513..1298 cm`, im Plan unten)** liegt.
- **Vollständiges 3D-Dachgeschossmodell mit exakten Dachschrägen & Schleppgauben** (in 3 Sweet-Home-3D-Ebenen gegliedert: `Dachgeschoss`, `Dachschrägen & Gauben (3D)` sowie einblendbare `Ziegeldach Außenhaut`):
  - **Hauptdach**: **40,36°** Dachneigung (`tan = 0,85`), Firstachse bei `y = 513,0 cm`, lichte Höhe **466,0 cm**, Kniestock / Abseiten **98,0 cm** (`Schnitt A-A`, `B-B`, `C-C`).
  - **6 Schleppgauben mit Kupferverkleidung & außenbündigen Gaubenfenstern** (3 Nord: Schlafen 2×, Kind 1; 3 Süd: Arbeiten, Bad, Kind 2): **10,0°** Dachneigung, lichte Frontwandhöhe **238,0 cm**, Gaubenfenster `BRH = 98,0 cm`, `H = 135,0 cm` **nach außen verschoben und bündig mit der Außenwand (`flush_exterior: true`)** (mit `18,0 cm` tiefer innerer Fensterlaibung), innen mit exakt verschnittenen weißen **10°-Gaubendecken** und hängenden dreieckigen **Gaubenwangen** bis in die 40,36°-Dachschräge (`Detailplan Nr. 7 - Gaube`), außen mit `32,1 cm` starkem Stehfalz-Kupferdach, Frontblende und dreieckigen Kupferwangen. In **`Kind 1`, `Kind 2`, `Schlafen` (beide Gauben) und `priv. Arbeiten`** läuft der `98 cm`-Kniestock unterhalb des Fensters **ohne Heizkörpernische flächenbündig als durchgehende Wandebene** durch; darüber liegen entsprechend **tiefere matte Fensterbretter aus hellem Juramarmor (`plans/jura_marmor_hell.jpg`, `3,0 cm` Dicke, `28,35–34,15 cm` Tiefe bis an den außenbündigen Fensterstock, `2,5 cm` Überstand, `shininess = 0.0`)** und die Heizkörper sitzen **vor der Wandebene**.
  - **Flur, Bad Nord (`237,0 cm`) & WC (`22°`-Decke, `110 cm`-Abkofferung & Fassadenfenster)**: Feuerhemmende abgehängte GK-Unterdecke im Flur auf **257,0 cm** und im **Bad um `20 cm` niedriger abgehängt auf `237,0 cm`**, im Flur mit durchlaufender Deckenrand-Voutennut (`257,0 → 263,5 cm`) über die gesamte `9,71 m` lange Nordseite; im **WC** verläuft die Decke mit **22,0° Neigung** (`309,0 → 191,2 cm`) nach Süden bis an die Außenfassade (`y = 959,4 cm`), wo das **weiß matt lackierte quadratische Fenster ohne Sprossenkreuz (`50,4 × 50,4 cm`, von innen gesehen auf der rechten Seite)** sitzt, während das WC an seiner bisherigen Stelle (`y = 880,4 cm`) vor einer **um `20 cm` niedrigeren, `110 cm` hohen Abkofferung** bleibt (mit **Klospülung / Drückerplatte auf der Oberseite der `110 cm`-Abkofferung** sowie heller Raumausleuchtung über Spiegelleuchte und indirekte `Vi-QU`-Deckenreflexion).
  - **Breite Atelierfenster-Gaube (`5,51 m`), DB-703-Stahlträger, `90 cm` / `120 cm` Seitenschrägen & abgehängte Decke (`Wohnen / Essen / Kochen`)**: Im nördlichen Wohn-/Essbereich bildet die waagrechte **`295,0 cm`**-Decke eine **`5,51 m` breite Gaube (`x = 120,0 .. 671,0 cm`)** mit dem nach oben auf **2,00 m Höhe** vergrößerten **3,00 m × 2,00 m Jansen-Stahl-Atelierfenster mit `6 × 4` (= 24) quadratischen Fensterelementen** (`BRH = 83,0 cm`, `OK = 283,0 cm`), darunter einem **Fensterbrett aus mattem `Nero Assoluto` (`plans/nero_assoluto_matt.jpg`, `2,0 cm` Dicke, `2,5 cm` Überstand, `shininess = 0.0`)**, und vertikalen weißen **Gaubenwangen**; am Deckenübergang (`y = 306,5 cm`, `x = 30,0 .. 791,0 cm`) schaut der **HEB-200-Stahlträger zur unteren Hälfte (`10,0 cm`, `Z = 285,0 .. 295,0 cm`) unter der Decke heraus und ist in DB 703 Eisenglimmer (`#3D4144`) lackiert**; **westlich neben der Gaube bei der Küche (`x = 30,0 .. 120,0 cm`, Breite `90,0 cm`) und östlich neben TV/Sofa (`x = 671,0 .. 791,0 cm`, Breite `120,0 cm`) läuft die `40,36°`-Dachschräge von einem `80,0 cm` hohen Kniestock schräg nach oben** bis zum Stahlträger (`y = 306,5 cm`, an der Küchen-Westwand weiter bis zum First `466,0 cm`); zusätzlich über **Couch und Bücherregal** (`x ≥ 472,2 cm, y ≥ 306,5 cm`, gemäß `VK abgeh. Decke`) durchgehend **waagrechte Decke auf 295,0 cm**.
  - **Dachterrasse / Loggia mit zurückversetzter Westwand, Dachüberstand, eingebauter Holzbank, `+10 cm` erhöhtem Boden & Bistro-Marmortisch-Set**: Auf der rechten Seite (Westseite, beim Blick nach Süden in die Loggia) ist die **Loggia-Wand auf die exakte Verlängerung der Küchen-Westwand (`x = 30,0 cm` statt `104,0 cm`) nach hinten verschoben**, während **das schräge Dach an der bisherigen Öffnungskante (`x = 104,0 cm`) als `74 cm` tiefer Dachüberstand (`Dachüberstand` mit waagrechter Lärchen-Untersicht und Kupfer-Ortgangblende) bestehen bleibt**; der dadurch gewonnene überdachte Bereich (`x = 30,0 .. 104,0 cm`) ist als **eingebaute Holzbank aus geölter Lärche (`220,3 × 72,8 × 82 cm`, Sitzhöhe `45 cm` über dem `+10 cm` Loggia-Holzrostboden, mit geneigter Rückenlehne)** ausgeführt. Alle **Loggia-Innenwände und Brüstungsabdeckungen ab `+10,0 cm`** sind wie der Terrassenboden mit **waagrecht verlegter Lärchen-Holzverkleidung (`12 cm`-Lattung)** bekleidet; daneben steht der **runde französische Bistro-Marmortisch (`Ø 76 × 73 cm`, Messingeinfassung) mit 4 passenden Bistrostühlen** (Online-3D-Modelle, auf `Z = +10,0 cm`).
  - **7 Dachflächenfenster (`DFF`)**: Geneigte 3D-Oberlichter (`69 × 119 cm` in der 40,36°-Dachschräge, `70 × 93,5 cm` in der 2D-Projektion) mit echten 3D-Deckenlaibungen, RAL-9016-Rahmen und Klarglas.
- **Oberflächen & Materialien**:
  - **Wände & Decken**: Komplett **matt in RAL 9016 gestrichen** (`#F1F0EA`, `shininess = 0.0` ohne Spiegelung, auf allen 68 Wänden sowie allen 8 Raumdecken, 40,36°-Dachschrägen, Gaubendecken und Gaubenwangen).
  - **Türen, Türrahmen & Parkett-Randleisten**: Alle Wohnungs- und Zimmertüren als **weiße historische Gründerzeit-Kassettentüren mit beidseitig profilierten Türrahmen, kannelierten Bekleidungen, `15 cm` Sockelstücken, Gesimsbekrönung und Altbau-Messingdrückern** in **RAL 9016 Verkehrsweiß** (`#F1F0EA`, `shininess = 0.06`, Online-3D-Modelle adaptiert); entlang aller Parketträume **weiße `8 cm` hohe Randleisten im Modell `Berlin` (`Berliner Profil 80 × 18 mm`, RAL 9016)**.
  - **Boden**: **Parkett Fischgrät mit Fries, Eiche massiv geölt & matt (`floorShininess = 0.0`, um 90° gedrehtes Verlegemuster)** – raumgenau aus der echten Eichenholztextur **[`plans/oak_oiled.jpg`](plans/oak_oiled.jpg)** berechnete Texturen mit wandparallelem 14 cm Eichenfries auf Gehrung entlang aller Wände/Gauben, feiner 8,5-mm-Räuchereiche-Fuge/Ader und einzeln gemaserten 45°-Fischgrätstäben (`10 × 50 cm`); in **Bad und WC** farbkalibrierte, neutrale matte **`30 × 30 × 0,9 cm` Greige-Bodenfliesen aus [`plans/greige.jpg`](plans/greige.jpg) (ohne Rotstich)** (`2 × 2` gedrehtes 60×60-cm-Fliesenraster mit feiner 2-mm-Fuge); Terrasse mit Holzrost.
  - **Heizkörper (Typ 33), matte Bestands-Holzbalken, Kinder-/Schlaf-/Arbeitszimmer-Möblierung, Sanitär & Kaminofen**: Alle Raum- und Stufenheizkörper in prozeduraler **Kermi `therm-x2 Plan-Vmulti`**-Designoptik – in **`Kind 1`, `Kind 2`, `Schlafen` (2×) und `priv. Arbeiten` als `Typ 33` (`15,5 cm` 3-Platten-/3-Konvektor-Bautiefe + `2,5 cm` Wandkonsole = `18,0 cm` vor der Wandebene)** sowie im **WC links neben der Eingangstür (`Türe E`) an der Ostwand als `45 × 100 cm` Heizkörper** und im **Bad als Sprossen-Handtuchheizkörper mit Handtüchern (Online-3D-Modell, `60 × 138 cm`)**; **komplett matte, freistehende senkrechte dunkle Bestands-Holzbalken (`15 × 15 cm`, `shininess = 0.0`)** in der Raummitte von `Schlafen` und `Kind 1`; in **`Kind 1` ein direkt neben den Bestands-Holzbalken (`x = 1566,0 cm`) geschobenes `180 × 200 cm` Bett (Kopfende Richtung Nordwand, beidseitig zugänglich)**, an der Ostwand der nach [`plans/schrank.jpg`](plans/schrank.jpg) / [`plans/schrank2.jpg`](plans/schrank2.jpg) maßgeschätzte antike Gründerzeit-Kleiderschrank (`Korpus ca. 138 × 55 cm`, `über Kranzgesims ca. 152 × 62 cm`, `H = 212 cm`, antik-weiß patiniert) und an der Südseite eine `3,00 m` breite weiße IKEA-`PAX`-Kleiderschrankwand mit Kassettenfronten und schwarzen Griffen (`2× 100 cm` Doppelelemente + `2× 50 cm` einfache Elemente, `H = 236 cm`)**; in **`Kind 2` an der Nordwand ein `1,50 m` breiter IKEA-`PAX`-Schrank mit heller Holzfront und schwarzen Knopfgriffen (`1× 100 cm` Doppelelement + `1× 50 cm` Einfachelement mit unten 4 Schubladen und oben 1 Türe, `H = 236 cm`)**; im **`Schlafzimmer` 2 Kinderbetten aus Online-3D-Modellen (`TICAA` Hochbett mit Rutsche `90×200 cm` an der Westwand + IKEA `KURA` Bett mit Baldachin `90×200 cm` an der Ostwand) sowie unter den beiden großen `40,36°`-Dachschrägen (westlich der Westgaube und mittig zwischen beiden Gauben) je 1× offizielles 3D-Modell IKEA `TROFAST` Aufbewahrung mit 9 weißen Boxen (`s19612571`, Raumteiler Kiefer weiß gebeizt, hell / weiß, `93 × 44 × 91 cm`)**; im **`Arbeitszimmer` (`priv. Arbeiten`) ein Schreibtisch (`135 × 68 × 74 cm`) mit Bürodrehstuhl sowie ein kleines Bücherregal (`82 × 32 × 108 cm`, Online-3D-Modelle)**; im **Bad** die freistehende Oval-Badewanne **Duravit `DuraSenja BW Freistehend` (`170 × 80 × 58,5 cm`, Sanitäracryl) mit `GROHE Essence` 4-Loch-Fliesenrandkombination (Wanneneinlauf, Einhandmischer, Umsteller & Stab-Handbrause in Chrom auf gefliester Konsole)**, eine **`100 × 100 × 210 cm` Duschkabine aus Riffelglas ([`plans/riffelglas.jpg`](plans/riffelglas.jpg) + echte 3D-Riffelglas-Brechung) mit `GROHE Essence` Unterputz-Brausemischer (`Rapido SmartBox`), `GROHE Euphoria 260 SmartControl` Kopfbrause, `GROHE Rainshower 130 SmartActive` Brausestangenset, `KEUCO` Eckschwammkorb Chrom, weiß matter Marbond-Ablaufabdeckung und neutralisierten `60 × 60 cm` [`plans/greige.jpg`](plans/greige.jpg)-Duschwandfliesen**, **`60 × 60 cm` Wandfliesen aus [`plans/neogres.jpg` / `plans/neogres.png`](plans/neogres.png)** auf der **Westwand zwischen Dusche/Schacht und Dachschräge bzw. Badewanne, der Ostwand unter dem Spiegelschrank (`H = 120 cm`) sowie der Südwand unter dem Gaubenfenster und hinter der Badewanne (ohne Dachschräge)**, ein **`90 cm` breiter Waschtisch mit 2 Wasserhähnen und weiß stumpfmattem Unterschrank** sowie ein **bündig mit der linken Gaubenwand (`x = 1367,7 cm`) abschließender Spiegelschrank** über der `120 cm`-Abkofferung bis in die Dachschräge; im **WC** ein **`50 × 25 cm` Handwaschbecken mit seitlichem Einlauf, weißem mattem Unterschrank und rundem `Ø 60 cm`-LED-Spiegel**, eingefasst von **matten Steingut-Wandfliesen `11800007 Skygres Bianco Matte Wand 7,5 × 15 × 1 cm` ([`plans/skygres_bianco.png`](plans/skygres_bianco.png), bis `120 cm` Höhe)** – die **gleichen `Skygres Bianco 7,5 × 15 cm`-Fliesen** bekleiden auch die **`110 cm` hohe WC-Abkofferung oben und frontal**; sowohl in **Bad** als auch in **WC** sind alle 5 **`hansgrohe AddStoris` Accessoires in Weiß matt** (`AddStoris Q mit Ablage` `41772700`, `AddStoris S Handtuchhaken doppelt` `41785700`, `AddStoris S Ersatzpapierrollenhalter` `41786700`, `AddStoris Abfalleimer 3 l` `41775700` und `AddStoris S Toilettenbürstenhalter Wandmontage` `41782700`) sowie der beigefarbene `Designfabrik Hamburg` Glas-Seifenspender als maßgenaue 3D-Objekte installiert; Kaminofen als **LEDA `Corna PS`**.
- **Modulare Einrichtung & Küchenplanung (`includes:`, rekursiv aufgelöst)**:
  - **Küche (`plans_converted/kueche_familie_haupt.yaml`)**: Maßstabsgetreu aus `plans/Installationsplan Küche Familie Haupt.pdf` extrahierte **Schüller 2026 `SAA Salona`**-Küche (Front `K102L Weiß matt AFP`, **Bügelgriffe aus gebürstetem Messing** `#D4AA46`), mit **durchgängigen, fugenlosen Großformat-Arbeitsplatten aus `plans/slab.jpg` (`Cosentino Dekton REM`)** sowohl auf der **gesamten Spüleninsel (`203,2 × 118,5 × 4,0 cm`, seitliche Inselwangen komplett in Weiß matt statt Steintextur)** als auch auf der **gesamten Küchenzeile (`321,6 × 60,0 × 4,0 cm`, Arbeitshöhe `94 cm`)**, einer **50 cm hohen Nischenrückwand (`321,6 × 50,0 cm`, `H = 94–144 cm`)**, einem darüber montierten **geölten Eiche-Wandregalbrett (`321,6 × 24,0 × 3,8 cm`, `UK = 144,0 cm`) mit auf der Unterseite eingefrästem LED-Streifen (`DG-E-K1`) sowie 3 Deko-Objekten (Espressokocher, skulpturale Alabaster-Faltenvase – von einer kleinen Lichtquelle `DG-E-K2` im Regalbrett von unten angestrahlt – und Bonsai-Pflanze, Online-3D-Modelle)**, West-Wandzeile (Hochschrankblock Süd + offene Unterschrankzeile ohne Oberschränke und ohne Aufsatz-Gerätegarage unter der Dachschräge), **in der Nord-West-Ecke direkt nördlich an die Küchenzeile anschließend einem maßgefertigten `50,0 cm` tiefen Dachschrägen-Geschirr- & Vitrinenschrank aus geöltem Eichenholz (`123,2 × 50,0 cm`, passgenau unter der `40,36°`-Dachschräge von `79,8 → 184,5 cm`, unten geschlossene Eichenholztüren mit Fachböden für Geschirr, oben abgeschrägte Eiche-Rahmenglastüren für Gläser, mit gebürsteten Messinggriffen)** sowie freistehender **Spüleninsel mit Unterbauspüle, schlanker Einhebel-Küchenarmatur (`Ø 20 mm`) aus gebürstetem Edelstahl (Online-3D-Modell) und Sitztheke** inklusive **2× Barhockern (`Webstoff Braun / Eisen`, Online-3D-Modell)**.
  - **Wohnzimmer (`plans_converted/furniture_living_room.yaml` + 6 Varianten in [`VORSCHLAEGE_WOHNZIMMER.md`](VORSCHLAEGE_WOHNZIMMER.md))**: Bindet modular **`plans_converted/couch_cosima.yaml`** (**Bolia `Cosima Eckmodul - Gross`**, Kombi aus linkem und rechtem Modul à `153 × 123 × 66 cm` = `306 × 123 × 66 cm`, bezogen mit **mattem Cord-Stoff in Petrol** `#144852`, `shininess = 0.0`) ein und ergänzt das raumhohe **Einbau-Bücherregal in Weiß stumpfmatt (`190 × 61 × 295 cm`, bis `2,30 m` offenes Bücherregal mit Kaminausklinkung, darüber grifflose Klappen `2,30–2,95 m` bündig bis zur `2,95 m`-Decke)**, einen **65-Zoll-Fernseher (`16:9 4K`, `145,4 × 88,8 cm`) stehend auf einem weiß stumpfmatten Sideboard (`152 × 40 × 54 cm`)** (6 Varianten in [`VORSCHLAEGE_WOHNZIMMER.md`](VORSCHLAEGE_WOHNZIMMER.md)) sowie den **IKEA `SKOGSTA` Esstisch (`235 × 100 × 74 cm`, Akazienholz-Bohlentextur [`plans/acacia_table.jpg`](plans/acacia_table.jpg) / schwarz) mit 6 Tonon-Esszimmerstühlen (Online-3D-Modell)** vor dem großen `6 × 4`-Atelierfenster.
  - **Beleuchtungsplanung (`plans_converted/lighting.yaml`)**: Vollständiger 1:1-Abgleich aller Leuchtenpositionen (`DG-A` bis `DG-J`, 65 aktive Leuchten in 9 Raumgruppen) und des Typenkatalogs aus `plans/260930_Beleuchtung_Haupt_DG.pdf` und `plans/260930_MWL_Haupt_Leuchtenübersicht.pdf` (Markus Widmann Licht) – **alle 28 Decken- und Gauben-Einbaustrahler sitzen komplett flächenbündig (`0,0 mm` Überstand) in koplanaren Deckenaussparungen**: u. a. **je 2 flächenbündig eingelassene gerichtete Strahler `System Dot 28` (`Be_Ge-DO_28_WA`, Abstand `13 cm`, leicht um `16°` Richtung der jeweiligen seitlichen Gaubeninnenwand geneigt) in allen 6 Dachgauben** + **2× `Dot 28 Wet` senkrecht in der Dusche** (insgesamt 14×), **alle 4 gerichteten Einbaustrahler `We_Du-PL`** in der breiten Wohnzimmer-Gaube (`50 cm` von den Gaubenwangen, ebenfalls **um `16°` Richtung der seitlichen Gaubeninnenwände geneigt**), **alle 10 gerichteten Downlights `De_Li-EN_RD`** + **über die gesamte `9,71 m` lange Flurseite durchlaufende, gezielt Richtung Nordwand (nicht Richtung Boden) strahlende Messing-Lichtvoute `Wi-VO_GI-ME` mit `6 cm` breitem poliertem Messingstreifen oben an der Nordwand** im Flur, **5× indirekt nach oben an die Decke gerichtete Wandleuchten `Vi-QU`** direkt über den Türen (Bad, WC, Schlafen), **48V-Stromschienen `St-ST6` + einzeln gerichtete Strahler `De_Li-SP_M26_LO`** (Kind 2, Arbeiten, Wohnen, 2× ausgerichtete Magnetstrahler am DB-703-H-Träger), **beidseitige LED-Streifen (`Pr-ML_DryWall + Tr-LL_FL8_PRE`) in den langen Laibungskanten (`119 cm`) aller 7 Dachflächenfenster (`DFF`)**, **eingelassener Unterseiten-LED-Streifen (`DG-E-K1`) im Eiche-Regalbrett über der Küchenzeile**, **Pendelleuchte `Ma-ZE`** über dem Esstisch, **2× schmale schwarze Insel-Pendelleuchten (`Ø 10,5 cm`, Online-3D-Modell)** über der Kücheninsel sowie **Bibliotheksleuchte `Ma-OS`** am Bücherregal – alle Spots, Tür-Uplights und die Flur-Lichtvoute mit physischen optischen Abschirmungen für echte gerichtete Lichtführung.
- **Ohne Schlafgalerien**: Die gestrichelten Schlafgalerien und Leitern in *Kind 1* und *Kind 2* sind gemäß Vorgabe ausgeklammert.

---

## Verzeichnisstruktur

```text
auto_gen/
├── plans/                                         # Quell-PDFs (Grundriss DG & Schnitte A-A, B-B, C-C)
├── plans_converted/
│   ├── clemensstr_73_grundriss_dg.yaml            # Haupt-Grundriss- & Dachschrägenmodell (bindet Teil-YAMLs via includes ein)
│   ├── kueche_familie_haupt.yaml                  # Modulare Küchen-YAML (Schüller SAA Salona, Arbeitsplatte Dekton REM)
│   ├── furniture_living_room.yaml                 # Modulare Wohnzimmer-YAML (bindet couch_cosima.yaml ein + Regal, Sideboard, TV, SKOGSTA)
│   ├── couch_cosima.yaml                          # Modulare Sofa-YAML (Bolia Cosima Eckmodul Gross links+rechts, Cord Petrol)
│   ├── lighting.yaml                              # Modulare Beleuchtungs-YAML (Markus Widmann Licht DG-A..DG-J & Typenkatalog)
│   ├── clemensstr_73_grundriss_dg.Home.xml        # Validiertes Sweet-Home-3D-XML-Zwischenformat
│   ├── clemensstr_73_grundriss_dg.sh3d            # Fertiges Sweet-Home-3D-Projektarchiv
│   ├── clemensstr_73_grundriss_dg.overlay.png     # Kontrollbild: YAML-Geometrie über Original-PDF
│   ├── clemensstr_73_grundriss_dg.sh3d_plan.png   # Kontrollbild: 2D-Ansicht direkt aus Sweet Home 3D
│   ├── clemensstr_73_grundriss_dg.sh3d_3d_top.png # Kontrollbild: 3D-Vogelperspektive (Cutaway mit Gauben)
│   ├── clemensstr_73_grundriss_dg.sh3d_3d_interior.png # Kontrollbild: 3D-Innenansicht Wohnen / Küche / Cosima / TV
│   ├── clemensstr_73_grundriss_dg.sh3d_3d_gauben.png   # Kontrollbild: 3D-Innenansicht Schleppgauben & Dachschräge
│   ├── clemensstr_73_grundriss_dg.sh3d_3d_roof.png     # Kontrollbild: 3D-Außenansicht Ziegeldach, Quergiebel & Gauben
│   └── renders_interior/                          # Alle Innenraum-Renderings (01_wohnen_gesamt .. 11_loggia_holzverkleidung)
├── RENDERINGS_INNENRAUM.md                        # Raumweise Bildübersicht aller Innenraum-Renderings
├── VIDEO_RUNDGANG.md                              # Anleitung zur On-Demand-Erzeugung des 9:16-Handy-Rundgang-Videos (MP4)
├── scripts/
│   ├── check_pdf_overlay.py                       # Flächen-/Umfangskontrolle & PDF-Overlay-Generator
│   ├── check_sh3d_native.py                       # Nativer Ladetest & 2D/3D-Renderer über SweetHome3D.jar (16/16 Kerne)
│   ├── Sh3dNativeCheck.java                       # Java-Hilfsklasse für HomeRecorder, PlanComponent & PhotoRenderer
│   ├── render_blender.py                          # Blender-4.3-Cycles-GPU-Pipeline (oneAPI + OIDN) für Fotos & Handy-Video
│   ├── blender_scene_worker.py                    # Headless Blender-Worker (PBR-Materialien, 72 phys. Lichter, Nishita-Sky)
│   ├── Sh3dBlenderExporter.java                   # Headless SH3D -> Wavefront OBJ/MTL + Texturen + Licht-JSON Exporter
│   ├── render_walkthrough_video.py                # Standalone-Skript / Keyframe-Pfad: 9:16-Handy-Rundgang-Video (MP4)
│   ├── Sh3dWalkthroughRenderer.java               # Fallback 16-Kern-Work-Stealing-Frame-Renderer (Sweet Home 3D Sunflow)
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

### 3. Nativer Sweet-Home-3D-Check & Fotorealistische Blender-4.3-Cycles-GPU-Pipeline
```powershell
# Schneller nativer Ladetest + 2D-Grundrissplan (~3 s):
uv run python scripts/check_sh3d_native.py plans_converted/clemensstr_73_grundriss_dg.sh3d --render-png

# Fotorealistische 3D-Übersichten (4×) + alle 15 Innenraum-Renderings (1200×826) via Blender 4.3 Cycles GPU (oneAPI + OIDN):
uv run python scripts/render_blender.py --photos

# Einzelne Innenraum-Ansichten gezielt mit Blender rendern (Schnelltest ~30 s/Bild):
uv run python scripts/render_blender.py --photos --no-overview --filter 01_wohnen,07_bad,10_wc

# On-Demand 9:16-Full-HD-Handy-Rundgang-Video (1080×1920 MP4, offene Türen, ohne minterpolate) via Blender GPU:
uv run python scripts/render_blender.py --video

# Alle 6 Wohnzimmer-Varianten bauen (ohne Rendering) bzw. parallel rendern:
uv run python scripts/render_living_proposals.py --build-only
uv run python scripts/render_living_proposals.py --workers 4
```
`check_sh3d_native.py` prüft das `.sh3d`-Archiv direkt mit der Sweet-Home-3D-Java-Bibliothek (`home.isRepaired() == false`) und erzeugt den 2D-Plan (`PlanComponent`). `render_blender.py` exportiert anschließend automatisch 100 % der nativen Sweet-Home-3D-CSG-Geometrie (schräge Gehrungswände mit Tür-/Fensterdurchbrüchen, Fischgrät- & Greige-Böden, Gauben, Decken und Möbel) über `Sh3dBlenderExporter.java` und rendert sie rauschfrei mit **Blender 4.3 Cycles GPU (`Intel Arc oneAPI` + `OpenImageDenoise`)**, echten PBR-Materialien (echte Spiegel, Riffelglas-Brechung, glimmender LED-Spiegelring, mattes RAL 9016, geöltes Parkett, Cord-Sheen) und 72 physikalischen `SPOT`-/Linear-`AREA`-Lichtquellen.

👉 **Vollständige Galerie aller 15 Innenraum-Renderings:** siehe **[`RENDERINGS_INNENRAUM.md`](RENDERINGS_INNENRAUM.md)**.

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

---

## Workflow bei Änderungen & Laufzeiten der Schritte

**Grundprinzip (Single Source of Truth):**  
Die `.sh3d`-Datei wird **niemals manuell** editiert (da manuelle Änderungen in Sweet Home 3D beim nächsten Generierungslauf überschrieben würden). Alle Anpassungen erfolgen deklarativ in den **YAML-Dateien** (`plans_converted/*.yaml`) bzw. bei neuen prozeduralen 3D-Bauteilen/Texturen in **Python** (`src/auto_gen/models_3d.py`, `textures.py`, `yaml_to_sh3d.py`). Sweet Home 3D dient zum Betrachten, Begehen und Prüfen des generierten Modells (bei geöffneter Datei in Sweet Home 3D nach Neugenerierung einfach Datei schließen und neu öffnen).

| Schritt | Befehl | Zweck | Gemessene Dauer |
|---:|---|---|---:|
| **1** | Editieren von `plans_converted/*.yaml` (oder `src/auto_gen/*.py`) | Koordinaten, Möbel, Leuchten, Höhen, Materialien oder 3D-Geometrie anpassen | – |
| **2** | `uv run python yaml_to_sh3d.py plans_converted/clemensstr_73_grundriss_dg.yaml` | Rekursives YAML-Merging, prozedurale 3D-OBJ- & Texturgenerierung, `Home.xml`-Schreiben, **DTD- & Semantik-Validierung**, `.sh3d`-Archivbau | **ca. 2,0 – 2,5 s** *(reiner `--check-only`: ~0,5 s)* |
| **3** | `uv run python scripts/check_pdf_overlay.py plans_converted/clemensstr_73_grundriss_dg.yaml` | *(Optional bei Grundriss-/Wandänderungen)* Flächenkontrolle & PDF-Overlay-Bild (`.overlay.png`) | **ca. 1,2 s** |
| **4a** | `uv run python scripts/check_sh3d_native.py ... --render-png` | *(Schnellcheck)* Nativer Sweet-Home-3D-Engine-Ladetest (`Repaired == false`) + 2D-Grundrissplan (`.sh3d_plan.png`) | **ca. 3 – 4 s** |
| **4b** | `uv run python scripts/render_blender.py --photos` | **Blender 4.3 Cycles GPU (`oneAPI` + `OIDN`)**: Automatischer SH3D->OBJ/JSON-Export (~3 s) + alle **4 Übersichts-3D-Ansichten & alle 15 HD-Innenraum-Fotos (`1200 × 826`, 96 Samples, Multi-Bounce-GI)** | **ca. 12 – 14 min** *(Einzelbild via `--filter`: ~30–40 s)* |
| **4c** | `uv run python scripts/check_sh3d_native.py ... --render-png --render-3d --render-interior-dir --workers 4` | *(Alternativer schneller CPU-Fallback via Sweet Home 3D Sunflow auf 4 JVM-Workern, `900 × 620`)* | **ca. 3 – 4 min** |
| **5** | `uv run python scripts/render_living_proposals.py --workers 4` | Alle **6 Wohnzimmer-Varianten** (`.sh3d` + je 2D-Ausschnitt & 2× 3D-Ansichten) parallel auf 4 JVM-Workern | **ca. 3 – 4 min** *(nur `--build-only`: ~5 s)* |
| **6** | `uv run python scripts/render_blender.py --video` | ***(Nur manuell auf Anfrage – siehe [`VIDEO_RUNDGANG.md`](VIDEO_RUNDGANG.md), nicht automatisch bei Skript-/YAML-Änderungen!)*** 9:16-Full-HD-Rundgang-Video (`1080 × 1920`, H.264 MP4, ohne optische Zwischenberechnung) über **Blender 4.3 Cycles GPU + OIDN** (`plans_converted/rundgang_wohnung_handy.mp4`) | **ca. 18 – 22 min** (`high`, 586 native GPU-Frames) |

