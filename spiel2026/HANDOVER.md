# Übergabe: SPIEL-Essen-2026-Merkliste

Stand: 14.10.2026, Mittwoch. Ziel des Projekts und aktueller Zustand in einem Dokument, damit die Arbeit in Claude Code oder in einem neuen Chat nahtlos weitergeht.

## Ziel

Eine interaktive Übersicht im Apple-Liquid-Glass-Design (als Claude-Artefakt) für die SPIEL Essen 2026 (22.–25.10., Messe Essen) mit:

- Karten für die gemerkten Spiele (Bild, Titel, Halle und Stand, Preis, Tags)
- echtem, nachgezeichnetem Hallenplan, in dem Stände live markiert werden
- Direktsprung von Karte zu Stand im Plan und zurück
- Möglichkeit, weitere Spiele per Namen hinzuzufügen

Veröffentlichtes Artefakt (privat, nur für den Besitzer): https://claude.ai/artifact/G3W7WLcJNezzMoeXN25TDL (aktuell Version 4)

## Die sieben Spiele

| # | Spiel | Verlag | Halle / Stand | Preis | Quelle der Angaben |
|---|-------|--------|---------------|-------|--------------------|
| 1 | Crossing Heroes | Cranio Creations | 3 / 3-T400 | 21,99 € (Cranio-Shop; in CSV leer) | CSV, Cranio-Shop |
| 2 | ATRAH (vom Nutzer „Arath“ genannt) | CMON | 6 / 6-F301 | 20,00 US-$ (UVP) | CSV, CMON-Seite |
| 3 | Collect! | CMON | 6 / 6-F301 (abgeleitet) | offen | Grundspiel fehlt in CSV; nur Erweiterung „Sharp & Shimmer“ (6,00 €) am CMON-Stand gelistet |
| 4 | For the Gods! | Mighty Boards | 3 / 3-M300 | 55,00 US-$ (UVP) | CSV |
| 5 | Braided Skies | Stonemaier Games | 3 / 3-R400 (laut Nutzer) | offen | In der CSV hat Stonemaier keinen Stand; 3-R400 gehört dort Inside Up Games |
| 6 | Axia: Slayer Combo | PIF Games | 3 / 3-P115 | 25,00 € | CSV |
| 7 | Greylune | Sorry We Are French | 6 / 6-K400 | 28,00 € | CSV, Herstellerseite |

Tags, Spielerzahl, Dauer, Alter stammen von Herstellerseiten, Shops und Vorschauartikeln (siehe `SEED` im Template).

## Datenquellen

- `SPIEL_Essen_2026.csv` (vom Nutzer hochgeladen, rund 1.350 Zeilen, BGG-Export): Name, Typ, Verfügbarkeit, Preise, Verlag, Standort, BGG-ID, Version, Release. Wird komplett in die Seite eingebettet und treibt die Namenssuche.
- Hallenpläne als PDF (vom Nutzer hochgeladen): `SPIEL26_Halle_1.pdf` bis `_8.pdf` und `SPIEL26_Galeria.pdf`. Offizielle Pläne der SPIEL, Stand 20.07.2026.
- Offizieller interaktiver Plan (nur verlinkt, nie abgerufen): https://maps.eyeled-services.de/maps/de/spiel26/map/0
- Hallenplan-Seite: https://spiel-essen.de/de/die-spiel/hallenplaene

## Was nicht ging (wichtig, nicht erneut versuchen)

- BoardGameGeek (Geekpreview-Seite) blockt automatisierte Abrufe. Die Sperre wurde bewusst nicht umgangen. Stand, Preis und BGG-ID kommen deshalb aus der CSV.
- SharePoint-Ordner mit den PDFs: Abruf durch robots.txt gesperrt. Der Nutzer hat die PDFs deshalb selbst angehängt.
- Titelbilder (Box Art): Die Seite lädt keine Bilder von fremden Servern (CSP des Artefakts), und aus dem Arbeitsbereich waren die Bild-Hosts gesperrt. Bild-URLs, die gefunden wurden, liegen nur als Referenz hier:
  - ATRAH: https://www.cmon.com/wp-content/uploads/2026/06/Packshot_890x600.png
  - Braided Skies: https://stonemaiergames.com/wp-content/uploads/2026/08/3d-smokingbones-806x1024.png
  - Greylune: https://medias.sorryweare.fr/wp-content/uploads/2026/04/MISE-EN-SITU-COUV-ECLATE-GREYLUNE_light.png
  - Crossing Heroes: https://craniocreations.it/cdn/shop/files/CrossingHeroes_SD_sx.png
  - For the Gods!: https://www.boardgamebliss.com/cdn/shop/files/pic9147311.png
  - Collect!: https://www.boardgamebliss.com/cdn/shop/files/pic9091458.png
  - Axia: kein Bild gefunden
  Wenn Claude Code lokal läuft, kann es die Bilder herunterladen, verkleinern (z. B. 520 px, JPEG) und als Data-URI in `SEED` (`img`) einbetten. Eingebettete Daten zählen zum 16-MB-Limit des Artefakts.
- Im Browser wurde die Seite nie getestet. Es gab nur einen Syntaxcheck des Skripts und einen Rastertest der extrahierten Plangeometrie.

## Technik im Überblick

Alles liegt als Dateien vor, das Artefakt ist eine handgebaute HTML-Seite mit Zusatzdateien.

Dateien:

- `template.html`: die Seite mit Platzhaltern `__DATA__` (CSV als JSON) und `__STANDS__` (Standkoordinaten). Enthält CSS (Liquid Glass, Light/Dark über Tokens), HTML und das komplette JavaScript.
- `patch.py`: ersetzt im Template den Kartenteil (Viewer, Reiter, Zoom, Marker), liest die CSV, baut `STANDS` aus `plans.json` und schreibt `spiel-essen-merkliste.html`.
- `patch2.py`: hat die einklappbaren Karten ins Template geschrieben. Das ist bereits in `template.html` enthalten und darf nicht erneut laufen.
- `extract.py`: wandelt die neun PDFs mit pdfplumber in `plans.json` um (SVG-Pfade, Texte, Standrechtecke).
- `plans/h1.svg` bis `h8.svg`, `hGaleria.svg`: die nachgezeichneten Hallen (zusammen ca. 5 MB, werden per `fetch` erst bei Bedarf geladen).
- `spiel-essen-merkliste.html`: das gebaute Ergebnis.

Build-Ablauf: `python3 extract.py` (nur bei neuen PDFs), danach `python3 patch.py`. Beim Veröffentlichen müssen die SVGs mit dem Parameter `files` (Pfad `plans/hX.svg`) mitgeschickt werden. Bei einem Update derselben Datei bleiben sie erhalten.

Hallenplan:

- Die PDFs sind Vektorzeichnungen mit Standcodes als Text (Format `3R400`). Das Label sitzt in der Ecke der Standfläche. `extract.py` nimmt pro Label das kleinste Rechteck, das es enthält.
- Stände ohne geschlossene Fläche (z. B. 3-P115) bekommen ersatzweise ein kleines Kästchen ums Label.
- `STANDS` ist ein Objekt `{ "3T400": [x0, y0, x1, y1], ... }` in PDF-Punkten (Ursprung oben links). Standcodes der Merkliste (`3-T400`) werden durch Entfernen des Bindestrichs nachgeschlagen.
- Viewer: SVG mit Schichten `plan`, `hl` (Hervorhebung), `mk` (nummerierte Marker). Zoom per Tasten, Pinch und Strg+Mausrad, Verschieben nur im Zoom. Marker haben konstante Bildschirmgröße (Radius wird aus der aktuellen viewBox berechnet).

Karten und Zustand:

- `SEED` (die sieben Spiele) plus `S.added` (per Suche hinzugefügt oder frei angelegt). Eingaben des Nutzers (Stand, Preis, Bild, „Gesehen“, hinzugefügte Spiele) liegen nur in `localStorage` (Schlüssel `spiel26-merkliste-v1`), also pro Browser.
- Karten starten eingeklappt (Zustand `openCards` nur im Speicher). Eingeklappt: Nummer, Name, Hersteller, Halle und Stand. Aufgeklappt: Bild (Platzhalter oder eigenes), Preis, Tags, Hinweise, BGG-Link, Bearbeiten.
- Titelbild-Platzhalter sind generierte SVG-Verläufe mit Initialen. Eigene Bilder lassen sich pro Karte hochladen.
- Namenssuche greift auf die eingebettete CSV zu (`DB`, Spalten: Name, Typ, Verlag, Stand, Währung, Preis, BGG-ID, Version, Release, Verfügbarkeit). Ohne Treffer kann ein Eintrag frei angelegt werden.

Artefakt-Randbedingungen: keine externen Bilder oder `fetch`-Aufrufe außer eigenen Dateien, Schrift nur über Systemstack (SF-Look), Seitengrenze 16 MB, ohne `<html>`/`<head>`-Tags (werden beim Veröffentlichen ergänzt).

## Offene Punkte und Ideen

1. Echte Box-Art in die Karten einbauen (siehe oben).
2. Standangaben prüfen: Braided Skies (3-R400), Collect! (6-F301 abgeleitet), Axia (Plan nur ungefähr markiert).
3. Fehlende Preise nachtragen (Collect!, Braided Skies) und Messepreise mit dem Hersteller abgleichen.
4. Seite auf dem Handy testen: Zoom/Verschieben, zwei Karten pro Reihe (eingeklappt), Dark Mode.
5. Hallenpläne vor der Messe neu ziehen, falls die SPIEL aktualisierte PDFs veröffentlicht (`extract.py` neu laufen lassen).
6. Optional: Rückschreiben der Merkliste in `db` oder `artifact`-Capability, damit Änderungen geräteübergreifend gespeichert bleiben (aktuell nur lokal im Browser).

## Hinweise zur Zusammenarbeit

- Sprache: Deutsch. Kurze Antworten, Handy-Nutzung.
- Der Nutzer wünscht kompakte Karten (zwei nebeneinander auf dem Handy) und eingeklappten Startzustand.
- Gesperrte Seiten nicht umgehen; stattdessen andere Quellen suchen oder den Nutzer um Dateien bitten.
