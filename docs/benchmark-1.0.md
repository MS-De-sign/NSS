# NSS 1.0 – reproduzierbare Größen- und Leistungsmessung

[English](benchmark-1.0.en.md) · [Dokumentation](README.md)

Das fünfte 1.0-Arbeitspaket liefert ein lokales Benchmark-Werkzeug, das niemals
automatisch die normale NSS-Datenbank verwendet. `--database` ist Pflicht und
eine vorhandene Datei wird abgelehnt. Dadurch müssen Messdaten bewusst in einer
neuen, getrennten Datenbank angelegt werden.

## Zwei verschiedene Messarten

`create` erzeugt einen großen deterministischen Graphen direkt innerhalb einer
SQLite-Transaktion. Das eignet sich für Speichergröße, Indizes, Recall und
Activation. Die Aufbauzeit ist ausdrücklich keine Messung des produktiven
Lernprotokolls.

```powershell
python .\tools\nss_benchmark.py create `
  --database .\build\benchmark-100k-1m.db `
  --nodes 100000 --edges 1000000 --runs 20
```

`learn` sendet dagegen echte `neurofs-learn/1`-Batches mit Quelle,
Informationseintrag, Nodes, Edge und Evidenz durch den C++-Core:

```powershell
python .\tools\nss_benchmark.py learn `
  --database .\build\benchmark-learn-10k.db `
  --claims 10000 --batch-size 500 --runs 10
```

Unter Linux sind dieselben Befehle mit `python3` und beispielsweise
`--neurofs ./build/neurofs` verwendbar. `measure` wiederholt Recall und Activation
auf einer bereits vorhandenen Benchmarkdatei:

```powershell
python .\tools\nss_benchmark.py measure `
  --database .\build\benchmark-100k-1m.db --runs 20
```

`--json` liefert `neurofs-benchmark-report/1`. Der Bericht enthält Parameter,
SQLite-Größe, Median, 95. Perzentil, Minimum und Maximum, Ergebnisanzahl,
Activation-Budget sowie `EXPLAIN QUERY PLAN` für beide Nachbarschaftsrichtungen.
Wie normale Abrufe aktualisieren die Messläufe Zugriffsmetadaten der gewählten Pfade;
indirekte Pfade werden nicht als Wissen gespeichert.

## Lokaler Ausgangswert vom 18. August 2026

Release-Build auf dem Windows-Entwicklungsrechner, Tiefe 2, Limit 20 und
Activation-Budget 256:

| Messung | Ergebnis |
|---|---:|
| Synthetische Nodes | 100.000 |
| Synthetische Edges | 1.000.000 |
| Datenbankgröße | 205.934.592 Byte (ca. 196,4 MiB) |
| Direkter Fixture-Aufbau | 5,19 s |
| Recall, 20 warme Läufe | Median 15,45 ms; p95 16,02 ms |
| Activation, 20 warme Läufe | Median 16,03 ms; p95 16,94 ms |
| Geprüfte Edges | 256/256, Budget erwartungsgemäß ausgeschöpft |
| SQLite-Plan Quelle | `idx_edges_source_weight` |
| SQLite-Plan Ziel | `idx_edges_target_weight` |

Zusätzlich wurde der echte Lernpfad mit 10.000 Claims in 20 Batches zu je 500
gemessen:

| Lernmessung | Ergebnis |
|---|---:|
| Claims | 10.000 |
| Erzeugte Nodes / Edges / Evidenzen | 20.000 / 10.000 / 10.000 |
| Quellen / Informationseinträge | 1 / 20 |
| Datenbankgröße | 6.234.112 Byte (ca. 5,95 MiB) |
| Lernzeit | 1,35 s |
| Durchsatz | ca. 7.389 Claims/s |

Diese Zahlen sind eine Entwicklungsbasis, kein allgemeines Leistungsversprechen.
Dateisystemcache, CPU, SSD, Virenscanner, Compiler und Graphform beeinflussen die
Ergebnisse. Der synthetische Millionengraph besitzt gleichmäßig verteilte Kanten;
ein realer Wissensgraph kann deutlich stärker konzentrierte Knoten haben.

## Was der Test beweist – und was nicht

- Die vorgesehenen Indizes werden für ein- und ausgehende Nachbarn benutzt.
- Das Activation-Budget begrenzt die untersuchten Kanten auch bei einer Million
  Edges.
- Derselbe Datengenerator ermöglicht spätere Vergleiche ohne wechselnde Inhalte.
- Der echte Batchpfad lässt sich getrennt von der reinen Graphgröße messen.
- Die Messung vergleicht NSS noch nicht mit Vektor-, Dokument- oder anderen
  Graphdatenbanken; solche Vergleiche benötigen dieselbe fachliche Nutzlast und
  dieselben Korrektheitsanforderungen.
- Sie bewertet keine Antwortqualität. Dafür dienen die Evidenz- und End-to-End-Tests.

## Praxisbeispiel: kleiner schneller Kontrolllauf

Für eine Funktionskontrolle muss nicht sofort ein Millionengraph erzeugt werden:

```powershell
python .\tools\nss_benchmark.py create `
  --database .\build\benchmark-klein.db `
  --nodes 1000 --edges 5000 --runs 3 --json
```

Beispielausgabe, stark gekürzt:

```json
{
  "protocol":"neurofs-benchmark-report/1",
  "fixture":{"nodes":1000,"edges":5000},
  "recall":{"runs":3,"median_ms":1.2},
  "activation":{"runs":3,"budget":256,"median_ms":1.4}
}
```

Die konkrete Zeit ist kein Sollwert. Wichtig ist, dass Nodes und Edges der Vorgabe
entsprechen, beide Nachbarschaftsindizes im Bericht auftauchen und Activation nie
mehr Kanten als das gewählte Budget prüft. Für einen erneuten Lauf muss ein neuer
Datenbankpfad gewählt oder die bewusst erzeugte Benchmarkdatei vorher außerhalb des
Werkzeugs entfernt werden.
