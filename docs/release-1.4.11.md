# NSS 1.4.11 – Beleggebundene Relationen und feste Wirkungsrollen

[English](release-1.4.11.en.md) · [Dokumentation](README.md)

NSS 1.4.11 härtet den lokalen Lernprozess anhand des erneuten großen Waldlaufs ab.
Die Version verhindert insbesondere, dass eine bereits bekannte Relation allein
wegen ihres Namens oder eines früheren Wissensgebiets auf einen unpassenden Satz
übertragen wird.

## Was sich geändert hat

### Der Relationskatalog ist kein Beleg

Ollama erhält weiterhin bekannte Relationsnamen als zulässiges Vokabular. Jeder
verwendete Name muss aber im aktuellen Beleg sprachlich gestützt sein.

```text
Wälder dominieren dort, wo Bäume gegenüber Gräsern konkurrenzstärker sind.

Wälder --DARF_NICHT_GELOESCHT_WERDEN_MIT--> Bäume
Ergebnis: technisch gesperrt, weil kein Löschprädikat vorkommt
```

Das gilt auch für genehmigte Custom-Relationen. Ein früherer menschlicher Beschluss
genehmigt ihre Bedeutung, nicht ihre Anwendung auf jeden späteren Text.

### Ursache und Folge bleiben gerichtet

NSS erkennt nun mehrere deutsche Oberflächenformen von `führt zu`, ohne Ursache und
Folge zu vertauschen:

```text
Bodenverdichtung führt zu Schäden.
Bodenverdichtung kann zu Schäden führen.
Hochwasser, die zu Überschwemmungen führen können.
Zu Schäden können Bodenverdichtungen führen.
```

Der Waldsatz

```text
Zu ökologischen Problemen bei intensiver Waldbewirtschaftung können
Bodenverdichtungen durch Forstmaschinen führen.
```

stützt damit die Aussage

```text
Bodenverdichtungen durch Forstmaschinen
  --KANN_FUEHREN_ZU--> ökologische Probleme
```

Er stützt nicht `Intensivierung --KANN_FUEHREN_ZU--> Bodenverdichtungen`.

### „Geprägt“ wird an das richtige Bezugswort gebunden

Bei aktiven, passiven und attributiven Formulierungen prüft NSS das Bezugswort:

```text
das durch Entwaldung geprägte Erscheinungsbild der Länder

Erscheinungsbild der Länder --WIRD_GEPRAEGT_VON--> Entwaldung   zulässig
Länder --WIRD_GEPRAEGT_VON--> Entwaldung                         gesperrt
Buschlandschaften --WIRD_GEPRAEGT_VON--> Entwaldung              gesperrt
```

Die Varianten `GEPRAEGT_DURCH`, `GEPRAEGT_VON` und
`WIRD_DURCH_GEPRAEGT` werden auf `WIRD_GEPRAEGT_VON` abgebildet. Die Varianten
`VERMINDERT` und `VERMINDERN` werden zu `VERRINGERT`.

### Eigennamen und Stellvertreter

Ein koordinierter Organisationsname bleibt vollständig erhalten:

```text
Eidgenössische Forschungsanstalt für Wald, Schnee und Landschaft
```

Weder `Schnee` noch `Landschaft` wird daraus als eigenes handelndes Subjekt
abgespalten. Alleinstehende kontextabhängige Wörter wie `Ausdruck`, `Form`,
`Definition`, `Entwicklung` oder `Vorgang` werden ebenfalls nicht als automatische
Wissensknoten übernommen. Zusammengesetzte Namen wie `Definition von Wald` bleiben
zulässig.

### Strukturelle Prädikate bleiben in ihrer Klausel

Ein späteres `zählt zu` darf kein früheres `gespeichert in` fälschlich als
`ENTHAELT` freigeben:

```text
Kohlenstoff ist in tropischen Wäldern gespeichert,
zu denen auch Mangrovenwälder zählen.

tropische Wälder --ENTHAELT--> Kohlenstoff
Ergebnis: als nicht direkt durch das Strukturprädikat belegt gesperrt
```

## Ergebnis am Waldlauf

Die 1019 Kandidaten aus dem vollständigen 1.4.10-Waldlauf wurden ohne Ollama-Aufruf
und ohne Schreibzugriff auf Review oder Datenbank erneut durch die deterministischen
1.4.11-Regeln geschickt. Durch atomare Aufteilungen entstanden 1027 Einzelresultate;
eine Dublette wurde zusammengeführt.

```text
32 automatisch regelprüfbare Claims
1 Claim ohne automatische Freigabe
43 offene Relationsvorschläge
950 technisch gesperrte Kandidaten
```

Im ursprünglichen Lauf waren 109 Relationsvorschläge offen. Die falsche
Löschrelation, die vertauschte Ursache-Wirkungs-Aussage, die beiden falschen
Entwaldungs-Subjekte und die abgetrennten Teile des Forschungsanstaltsnamens sind
unter 1.4.11 weder freigegebene Claims noch offene Vorschläge.

## Vorhandenen Waldjob erneut prüfen

Eine erneute Extraktion des gesamten Textes ist nicht nötig. Nach dem Build kann die
vorhandene Prüfliste mit dem neuen Prüfprompt verarbeitet werden:

```powershell
.\scripts\analyze.ps1 review recheck <job-id> `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900
```

Beispiel für den Beginn der Ausgabe:

```text
Re-Review 1/6: vorhandene Kandidaten prüfen
Re-Review 1/6: Gedächtnisabgleich (...)
Re-Review 1/6: lokale Zweitprüfung ...
```

Der Befehl legt eine neue abgeleitete Prüfliste an. Er verändert den ursprünglichen
Job und die Wissensdatenbank nicht. Erst ein späteres ausdrückliches
`review commit` speichert bestätigte Aussagen.

## Kompatibilität

- Programmversion: `1.4.11`
- Extraktionsprompt: `nss-ollama-de-v15`
- lokaler Prüfprompt: `nss-ollama-review-de-v19`
- SQLite-Schemaversion: unverändert `1`
- Lern-, Review-, Analyzer- und MCP-Protokolle: unverändert
