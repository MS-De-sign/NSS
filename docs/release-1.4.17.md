# NSS 1.4.17 – Kanonische Begriffe und Strahlungsbeziehungen

[English](release-1.4.17.en.md) · [Dokumentation](README.md)

NSS 1.4.17 verbessert den Übergang zwischen einem neuen Text und dem bereits
vorhandenen Wissensnetz. Ein Begriff soll nur einmal existieren und anschließend
über viele belegte Beziehungen erreichbar sein. Gleichzeitig darf vorhandenes
Wissen niemals als Beleg für eine neue Aussage missverstanden werden.

## Was sich ändert

Vor der ersten Ollama-Extraktion sucht NSS read-only nach gespeicherten Konzepten
und Aliasen, deren vollständige Wortfolge im aktuellen Quellabschnitt vorkommt.
Höchstens 24 kanonische Anzeigenamen werden als Schreibhinweise mitgegeben.

```text
vorhandenes Gedächtnis: Feuer, Wärme, Licht, Sonne
neuer Quelltext:        Die Sonne erzeugt Wärme und Licht.
Hinweise an Ollama:     Sonne; Wärme; Licht
```

Ein später bestätigter Kandidat verwendet dadurch den vorhandenen Knoten `Wärme`,
statt einen abweichend geschriebenen Doppelgänger anzulegen. Die Hinweise besitzen
aber keine Beweiskraft:

```text
Sonne und Wärme sind vorhanden
≠
Sonne erzeugt Wärme ist durch die neue Quelle belegt
```

Nur der Quelltext darf die Kante begründen.

## Schutz zusammengesetzter Begriffe

Der Abgleich verwendet vollständige Wortfolgen. Teilwörter reichen nicht:

```text
Wärme                → Treffer für den vorhandenen Knoten Wärme
Wärmeleitfähigkeit   → eigenständiger Begriff, kein Treffer für Wärme
Sonnenwärme          → eigenständiger Begriff, kein Treffer für Wärme
```

Dadurch wird die Wiederverwendung genauer, ohne verschiedene Bedeutungen
zusammenzulegen.

## Neue allgemeine Relationen

Der eingebaute Katalog enthält nun:

```text
Sonne              --STRAHLT_AUS----------> Licht
Material           --ABSORBIERT------------> Strahlung
Luftmoleküle       --STREUT----------------> kurzwelliges Licht
kurzwelliges Licht --WIRD_GESTREUT_DURCH--> Luftmoleküle
```

`STREUT` und `WIRD_GESTREUT_DURCH` gehören zur Familie `optical` und sind
gerichtete Gegenrichtungen. Sie werden nicht mit `STEUERT` oder
`WIRD_GESTEUERT_DURCH` vermischt.

Die eingebauten Definitionen lassen sich direkt anzeigen:

```powershell
.\scripts\nss.ps1 relation list
```

Relevanter Ausschnitt der Ausgabe:

```text
STREUT                 optical   base=STREUT       modality=asserted  polarity=positive  directed
WIRD_GESTREUT_DURCH    optical   base=STREUT       modality=asserted  polarity=positive  directed
ABSORBIERT             transfer  base=ABSORBIERT   modality=asserted  polarity=positive  directed
STRAHLT_AUS            transfer  base=STRAHLT_AUS  modality=asserted  polarity=positive  directed
```

Zusätzliche Oberflächenformen werden kanonisiert:

```text
abstrahlt / emittiert  → STRAHLT_AUS
freisetzt              → SETZT_FREI
erfolgt durch          → WIRD_BEDINGT_DURCH
liegt in               → BEFINDET_SICH_IN
beruht auf             → BASIERT_AUF
```

## A/B-Test ohne Gedächtnishinweise

Der bestehende Schalter deaktiviert jetzt beide read-only Stufen:

```powershell
.\scripts\analyze.ps1 file .\wissen-sonne.txt `
  --analyzer ollama `
  --ollama-model qwen3.5:9b `
  --auto-review `
  --review `
  --no-memory-context `
  --force
```

Ohne den Schalter werden Begriffshinweise vor der Extraktion und der bisherige
Kantenvergleich während der Zweitprüfung verwendet.

## Kompatibilität

- Programmversion: `1.4.17`
- Extraktionsprompt: `nss-ollama-de-v21`
- Prüfprompt: `nss-ollama-review-de-v29`
- SQLite-Schemaversion: unverändert `1`
- Analyzer-, Lern-, Review- und MCP-Protokolle: unverändert
- vorhandene Kanten werden nicht nachträglich umbenannt
