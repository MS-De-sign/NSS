# NSS 1.2.1 bis 1.4.29 – manuelle Lernprüfung

[English](architecture-1.2.en.md) · [Dokumentation](README.md)

NSS 1.2.1 setzt zwischen Analyzer und Wissensdatenbank eine menschliche
Entscheidungsschicht. Ein lokales Sprachmodell darf weiterhin Kandidaten erzeugen,
entscheidet aber nicht selbst, welche davon gelernt werden. Das Terminalmenü macht
diesen Zwischenschritt ohne manuelles Bearbeiten von JSON-Dateien benutzbar.

## Ablauf

```text
Text → Analyzer → deterministische Prüfung → Review-Auftrag
                                               │
                   erlauben / bearbeiten / zuordnen / ablehnen
                                               │
                      unabhängiger Abschluss-Audit (bei Ollama)
                                               │
                           Reliability + atomare Bestätigung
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
NSS-Ingestion review_required: 3 Kandidaten nicht gespeichert; Prüfung erforderlich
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
Relationsbedeutung: POSITIV; GERICHTET; Modalität=asserted; Basis=ERZEUGT
Prüffrage: Sagt der Beleg genau das angezeigte Tripel?
[1] Ja, belegt – vorläufig übernehmen
[2] Unklar/Fachwissen nötig – nicht lernen
[3] Bearbeiten  [4] Falsch oder verdreht – ablehnen
[5] Später  [Q] Beenden
```

- **Ja, belegt** übernimmt den Kandidaten unverändert in den späteren Lernbatch.
- **Unklar/Fachwissen nötig** lernt den Kandidaten vorsorglich nicht.
- **Bearbeiten** lässt Subjekt, Relation, Objekt, Typen, Stance und Confidence ändern.
- **Falsch oder verdreht** speichert nur Entscheidung und Grund im Review-Protokoll.
- **Später** lässt den Punkt offen und fährt mit dem nächsten fort.
- **Beenden** speichert bisherige Entscheidungen und verlässt den Auftrag.

Seit 1.4.3 ist der Prüfmaßstab ausdrücklich quellengebunden. Der Benutzer muss nicht
beurteilen, ob die Aussage allgemein wahr ist. Er prüft nur, ob der sichtbare
Quellausschnitt das gerichtete Tripel wirklich ausdrückt. NSS speichert eine
Freigabe als Unterstützung durch diese Quelle. Erst Quellenzuverlässigkeit und
weitere unabhängige Bestätigung oder Widersprüche verändern die Stärke. Wenn die
Quelltreue nicht ohne Fachwissen erkennbar ist, darf nicht geraten werden.

Ein offener Auftrag kann beliebig oft fortgesetzt werden. Bei einem Ollama-Auftrag
ist nach der letzten Entscheidung zunächst die unabhängige Abschlussprüfung nötig.
Erst ein erfolgreicher aktueller Audit gibt den atomaren Lernabschluss frei.

NSS zeigt neben dem exakten Beleg einen begrenzten umgebenden Quellenausschnitt.
Bei unbekannten oder gesperrten Relationsnamen erscheinen außerdem ähnlich
geschriebene vorhandene Relationen. Seit 1.4.3 sind sie ausdrücklich als rein
lexikalische Treffer gekennzeichnet, besitzen keinen Standardwert und ersetzen
keine semantische Entscheidung.

Große Aufträge können nach Kategorie bearbeitet werden:

```powershell
.\scripts\analyze.ps1 review interactive <job-id> --category claim
.\scripts\analyze.ps1 review interactive <job-id> --category relation_proposal
.\scripts\analyze.ps1 review interactive <job-id> --category rejected_claim
```

Die Kategorien heißen `claim`, `relation_proposal` und `rejected_claim`.

## Unbekannte Relationen

Eine unbekannte Relationsbezeichnung wird nicht automatisch gelernt. Das Menü bietet:

```text
[1] Bestehender Relation zuordnen  [2] Neue Relation erlauben
[3] Bearbeiten  [4] Ablehnen  [5] Später  [Q] Beenden
```

Beim Zuordnen wird beispielsweise `MACHT_WARM` auf die bereits definierte Relation
`ERZEUGT` abgebildet. Eine neue Relation benötigt Name, Familie, Basisrelation,
klare Beschreibung, Polarität, Modalität, Richtung und eine separate Bestätigung.
`positive` bedeutet, dass eine Beziehung ausgesagt wird; `negative` verneint eine
vorhandene positive Basisrelation. `directed` gilt nur vom Subjekt zum Objekt,
`symmetric` in beide Richtungen. Diese Bestätigung ist global:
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

Nachdem alle Kandidaten erlaubt oder abgelehnt wurden, prüft ein Ollama-Auftrag
zunächst alle freigegebenen Aussagen nochmals:

```powershell
.\scripts\analyze.ps1 review audit <job-id> `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900
```

Feste Regeln kontrollieren Bedingungen, Einschränkungen, Vergleiche, Satzrollen,
Stoff-/Molekülgrenzen und Knotennamen. Danach bewertet ein unabhängiger lokaler
Modellaufruf nur die Kandidaten, die diese Regeln bestanden haben. Vorwissen ist
auch hier kein Beleg.

Beispiel mit zwei auffälligen Aussagen:

```text
Abschlussprüfung <job-id>: 18 unauffällig, 2 wieder geöffnet
  Durch feste Qualitätsregeln erkannt: 1
  Durch lokale Modellprüfung erkannt: 1
```

Nur diese beiden Aussagen werden wieder geöffnet. Nach Bearbeitung oder Ablehnung
muss der Audit erneut laufen. Eine Änderung an einer Entscheidung macht eine frühere
Audit-Freigabe automatisch ungültig.

Zusätzlich sucht der Audit nach beziehungsreichen Quellsätzen, zu denen noch kein
Kandidat existiert. Nur diese Lücken werden erneut extrahiert. Ein technisch gültiger
neuer Kandidat wird mit `coverage_gap` offen ergänzt und benötigt dieselbe bewusste
Entscheidung wie jeder andere Review-Punkt. Der Abdeckungsnachlauf lernt nichts
automatisch.

Wenn der Audit bestanden ist, fragt NSS beim Abschluss:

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

Technisch gesperrte Kandidaten können nach einer sichtbaren Bestätigung gemeinsam
abgelehnt werden. Nichtinteraktiv lautet derselbe Schritt:

```powershell
.\scripts\analyze.ps1 review reject-blocked <job-id>
```

Ein überholter Auftrag wird kontrolliert verworfen, ohne seine Audit-Daten zu löschen:

```powershell
.\scripts\analyze.ps1 review discard <job-id> --reason "Quelle wird neu importiert"
```

Der Status lautet anschließend `discarded`; `review list --all` zeigt ihn weiterhin.

## Zusätzliche Analyzer-Schutzschicht in 1.2.1

Lange Abschnitte mit Zeilenlisten werden nicht mehr an einer beliebigen Zeichenzahl
zerschnitten. NSS gruppiert vollständige Zeilen bis zur Chunk-Grenze und verwendet
standardmäßig 2400 statt 3500 Zeichen. Dadurch bleiben Listenhierarchie und exakte
Belegstellen häufiger erhalten.

Vorvalidierte Ollama-Claims müssen außerdem folgende Bedingungen erfüllen:

- Subjekt und Objekt sind im exakten Beleg sprachlich verankert.
- Positive Kausalität darf keiner ausdrücklichen Negation widersprechen.
- `VERHINDERT` benötigt ein wirkliches Verhinderungs- oder Unmöglichkeitssignal.
- `BESCHREIBT`, `BEEINFLUSST`, `ERZEUGT`, `ERSCHWERT`, `KLASSIFIZIERT`, `MISST`,
  `ERFASST`, `UNTERSUCHT` und `VERSTOESST_GEGEN` benötigen passende Wörter im Beleg.
- Bildunterschriften, Navigationszeilen und bloße Listenfragmente sollen nicht als
  eigenständige Fakten behandelt werden.

Diese Regeln dürfen einen guten Claim vorsichtshalber zur manuellen Bearbeitung
verschieben. Sie dürfen niemals einen technisch gesperrten Claim automatisch lernen.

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
strukturierte Kandidaten, kurze Belegzitate, auf 600 Zeichen begrenzte
Kontextausschnitte und Entscheidungen, aber nicht den vollständigen analysierten
Rohtext. Sie besitzt die Kennung `nss-review/1` und wird
bei jeder Entscheidung atomar ersetzt.

## Verhältnis zum direkten Commit

NSS 1.2.1 hält den 1.1-Aufruf mit `--commit` für bestehende Automationen kompatibel.
Dieser Weg speichert nur einen vollständig sicheren Batch; unbekannte Relationen
oder abgelehnte Claims blockieren weiterhin alles. Er besitzt jedoch keine
Einzelauswahl. Wer mit NSS schrittweise Wissen aufbauen und jede Aussage selbst
kontrollieren möchte, verwendet `--review` und anschließend `review`.
