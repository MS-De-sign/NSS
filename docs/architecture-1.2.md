# NSS 1.2 – manuelle Lernprüfung

NSS 1.2 setzt zwischen Analyzer und Wissensdatenbank eine menschliche
Entscheidungsschicht. Ein lokales Sprachmodell darf weiterhin Kandidaten erzeugen,
entscheidet aber nicht selbst, welche davon gelernt werden. Das Terminalmenü macht
diesen Zwischenschritt ohne manuelles Bearbeiten von JSON-Dateien benutzbar.

## Ablauf

```text
Text → Analyzer → deterministische Prüfung → Review-Auftrag
                                               │
                   erlauben / bearbeiten / zuordnen / ablehnen
                                               │
                          abschließende Bestätigung + Reliability
                                               │
                                  atomarer Lernbatch → knowledge.db
```

Ein Review-Auftrag wird mit `--review` angelegt:

```powershell
.\scripts\analyze.ps1 file .\wissen.txt --analyzer ollama --review
```

Linux:

```bash
sh scripts/analyze.sh file ./wissen.txt --analyzer ollama --review
```

Dieser Schritt ändert die Wissensdatenbank nicht. NSS legt nur eine versionierte
Prüfdatei im Ingestion-Verzeichnis ab und gibt deren Pfad sowie die Job-ID aus. Eine
gekürzte Ausgabe sieht so aus:

```text
NSS-Ingestion review_required: 3 Aussagen nicht gespeichert; Prüfung erforderlich
  Prüfliste: .../ingestion/<job-id>.review.json
```

## Auswahlmenü

Ohne weitere Argumente zeigt `review` alle offenen Aufträge und lässt einen davon
auswählen:

```powershell
.\scripts\analyze.ps1 review
```

Ein bereits bekannter Auftrag kann direkt geöffnet werden:

```powershell
.\scripts\analyze.ps1 review interactive <job-id>
```

Für eine vorab validierte Aussage sieht das Menü beispielsweise so aus:

```text
Entscheidung 1 von 3 · c0001-claim-0001
Beleg: „Feuer erzeugt Wärme.“
Feuer --ERZEUGT--> Wärme
[1] Erlauben  [2] Bearbeiten  [3] Ablehnen  [4] Später  [Q] Beenden
```

- **Erlauben** übernimmt den Kandidaten unverändert in den späteren Lernbatch.
- **Bearbeiten** lässt Subjekt, Relation, Objekt, Typen, Stance und Confidence ändern.
- **Ablehnen** speichert nur Entscheidung und Grund im Review-Protokoll.
- **Später** lässt den Punkt offen und fährt mit dem nächsten fort.
- **Beenden** speichert bisherige Entscheidungen und verlässt den Auftrag.

Ein offener Auftrag kann beliebig oft fortgesetzt werden. Erst wenn jeder Kandidat
entschieden ist, bietet das Menü den atomaren Lernabschluss an.

## Unbekannte Relationen

Eine unbekannte Relationsbezeichnung wird nicht automatisch gelernt. Das Menü bietet:

```text
[1] Bestehender Relation zuordnen  [2] Neue Relation erlauben
[3] Bearbeiten  [4] Ablehnen  [5] Später  [Q] Beenden
```

Beim Zuordnen wird beispielsweise `MACHT_WARM` auf die bereits definierte Relation
`ERZEUGT` abgebildet. Eine neue Relation benötigt Name, Familie, Basisrelation,
kurze Beschreibung und eine separate Bestätigung. Diese Bestätigung ist global:
Sie erweitert sofort den Relationskatalog für spätere Importe. Der konkrete Claim
wird dadurch noch nicht in `knowledge.db` gelernt.

Neue Relationen sollten kurz, wiederverwendbar und gerichtet sein. Eine ganze
Textpassage wie `WURDE_VOR_MEHR_ALS_3000_JAHREN_ENTWICKELT` ist keine geeignete
Relation; ein allgemeines `ENTSTAND_IN` mit einem eigenen Zeitraum-Node ist besser.

## Identitätsschutz

Manuelle Prüfung bedeutet nicht, dass alle technischen Grenzen aufgehoben werden.
Eine Identitätsrelation wie `IST`, `IST_EIN` oder `GLEICH` benötigt weiterhin ein
ausdrückliches Identitätssignal im stabilen Lernvertrag. Das Review-Menü erzeugt
dieses Signal absichtlich nicht. Eine Bearbeitung zu

```text
Heizung --IST--> Feuer
```

wird daher abgewiesen. Gemeinsame Verbindungen bleiben normale Beziehungen:

```text
Feuer   --ERZEUGT--> Wärme
Heizung --ERZEUGT--> Wärme
```

Das erlaubt eine Assoziation über `Wärme`, ohne beide Begriffe gleichzusetzen.

## Atomarer Abschluss

Nachdem alle Kandidaten erlaubt oder abgelehnt wurden, fragt NSS:

```text
Alle Kandidaten wurden entschieden.
Jetzt atomar lernen? j/N:
Zuverlässigkeit der Quelle (0 bis 1):
```

Höchstens 500 freigegebene Claims werden in einem einzigen stabilen Lernbatch
gespeichert. Ist ein Claim beim abschließenden Vorabtest ungültig, wird nichts
geschrieben. Bei Erfolg werden Quelle, Informationsobjekt, Nodes, Edges und Evidenz
gemeinsam transaktional angelegt. Abgelehnte Kandidaten erscheinen nur im
Review-Protokoll und niemals als Wissen.

Ein Auftrag mit ausschließlich abgelehnten Kandidaten kann ebenfalls abgeschlossen
werden; dabei wird `knowledge.db` nicht verändert. Ein wiederholter Commit eines
bereits abgeschlossenen Auftrags liefert dasselbe Ergebnis und lernt nicht doppelt.

## Nichtinteraktive Steuerung

Die Menüschritte stehen für Skripte auch einzeln bereit:

```powershell
.\scripts\analyze.ps1 review list --json
.\scripts\analyze.ps1 review show <job-id> --json
.\scripts\analyze.ps1 review decide <job-id> <item-id> --action accept --json
.\scripts\analyze.ps1 review decide <job-id> <item-id> `
  --action map --relation ERZEUGT --json
.\scripts\analyze.ps1 review decide <job-id> <item-id> `
  --action reject --reason "fachlich nicht belegt" --json
.\scripts\analyze.ps1 review commit <job-id> `
  --source-reliability 0.85 --json
```

Die Item-ID ist stabil und wird von `review show` geliefert. Die Aktionen heißen
`accept`, `map`, `edit`, `approve-new`, `reject` und `skip`. `skip` entfernt eine
frühere Entscheidung wieder und macht das Item erneut offen.

## Speicherorte und Datenschutz

Review-Dateien liegen getrennt von der Wissensdatenbank:

```text
Windows: %LOCALAPPDATA%\NSS\ingestion\<job-id>.review.json
Linux:   ${XDG_DATA_HOME:-$HOME/.local/share}/nss/ingestion/<job-id>.review.json
```

`NSS_INGEST_HOME` kann den Pfad überschreiben. Alte
`NEUROFS_INGEST_HOME`-Konfigurationen bleiben kompatibel. Die Review-Datei enthält
strukturierte Kandidaten, kurze Belegzitate und Entscheidungen, aber nicht den
vollständigen analysierten Rohtext. Sie besitzt die Kennung `nss-review/1` und wird
bei jeder Entscheidung atomar ersetzt.

## Verhältnis zum direkten Commit

NSS 1.2 hält den 1.1-Aufruf mit `--commit` für bestehende Automationen kompatibel.
Dieser Weg speichert nur einen vollständig sicheren Batch; unbekannte Relationen
oder abgelehnte Claims blockieren weiterhin alles. Er besitzt jedoch keine
Einzelauswahl. Wer mit NSS schrittweise Wissen aufbauen und jede Aussage selbst
kontrollieren möchte, verwendet `--review` und anschließend `review`.
