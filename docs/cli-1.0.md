# NSS 1.4.29 – CLI-Befehle mit Beispielen

[English](cli-1.0.en.md) · [Dokumentation](README.md)

[Befehlsreferenz](manual.md) · [English reference](manual.en.md) · [Vom leeren Ordner bis zum ersten Abruf](getting-started.md)

Dieses Dokument erklärt die öffentlichen Befehle des C++-Cores und die mitgelieferten
Starter. Ausgaben sind repräsentativ und teilweise gekürzt. IDs, Scores, Zeitstempel
und Dateigrößen hängen von der Datenbank ab.

**Ausgabesprache** · `.\scripts\nss.ps1 database stats --language german` zeigt unter anderem `Knoten` und `Kanten`. `sh scripts/nss.sh database stats --language english` zeigt `nodes` und `edges`. [Sprachwahl für alle Starter](manual.md#language)

## Aufruf, Datenbank und JSON

Windows verwendet gewöhnlich:

```powershell
.\scripts\nss.ps1 <Befehl>
```

Der Starter setzt die Windows-Konsole automatisch auf UTF-8. Deutsche Umlaute
in Knotennamen werden deshalb ohne zusätzliche PowerShell-Einstellung korrekt
angezeigt. Das gilt ebenso für einen direkten Aufruf des Windows-Cores.

Linux verwendet:

```bash
sh scripts/nss.sh <Befehl>
```

Ein eigener Datenbankpfad kann über `NSS_DB` gesetzt werden. Wer den Core direkt
aufruft, kann zusätzlich `--db PATH` angeben. `--json` liefert maschinenlesbare
Ausgaben:

```powershell
.\scripts\nss.ps1 --json database version
```

```json
{"schema_version":2,"supported_schema_version":2}
```

## Nodes

### Node bewusst neu anlegen

```powershell
.\scripts\nss.ps1 node create concept Feuer
```

```text
node 1 [concept] Feuer
```

`create` lehnt eine bereits vorhandene Kombination aus Typ und normalisiertem Namen
ab. Für normale Imports ist `get-or-create` geeigneter.

### Vorhandenen Node wiederverwenden

```powershell
.\scripts\nss.ps1 node get-or-create concept " Feuer "
.\scripts\nss.ps1 node get-or-create concept FEUER
```

Beide Aufrufe liefern beispielsweise:

```text
node 1 [concept] Feuer
```

Trimmen und Groß-/Kleinschreibung erzeugen keine Dublette. Der zuerst gespeicherte
Anzeigename bleibt erhalten.

### Exakten Typ und Namen suchen

```powershell
.\scripts\nss.ps1 node find concept feuer
```

```text
node 1 [concept] Feuer
```

### Typübergreifend auflösen

```powershell
.\scripts\nss.ps1 node resolve "WÄRME"
.\scripts\nss.ps1 node resolve Bank --type concept
```

Beispiel für einen eindeutigen Treffer:

```text
node 2 [concept] Wärme via=canonical
```

Mehrere Kandidaten werden als Mehrdeutigkeit zurückgegeben und niemals automatisch
verschmolzen.

## Aliasse, Reparatur, Dubletten und Merge

```powershell
.\scripts\nss.ps1 node alias add 2 Hitzeenergie --kind synonym
.\scripts\nss.ps1 node alias list 2
```

```text
1  synonym  Hitzeenergie
```

Ein Alias ist eine kuratierte Suchhilfe und keine Wissenskante.

Kodierungsprobleme zunächst nur anzeigen:

```powershell
.\scripts\nss.ps1 node repair list
.\scripts\nss.ps1 node repair 42
```

Erst diese Form schreibt:

```powershell
.\scripts\nss.ps1 node repair 42 --commit
```

Vorhandene exakt gleichnamige Nodes unterschiedlicher Typen lassen sich
schreibgeschützt auflisten:

```powershell
.\scripts\nss.ps1 node duplicate list
```

Beispielausgabe:

```text
feuer  1[concept] Feuer  604[Prozess] Feuer
wasser  8[substance] Wasser  811[concept] Wasser
```

Die Ausgabe ist ein Prüfhinweis, keine automatische Merge-Empfehlung. Verschiedene
Typen können fachlich verschiedene Bedeutungen ausdrücken.

Eine Zusammenführung besitzt zwingend Vorschau und Commit. Bei identischem Typ
genügen die bisherigen Befehle:

```powershell
.\scripts\nss.ps1 node merge 42 2
.\scripts\nss.ps1 node merge 42 2 --commit
```

Die Vorschau nennt betroffene Edges, mögliche Dubletten, Selbstkanten und
Evidenzkonflikte. Ein unsicherer Merge wird abgelehnt.

Sind die Typen verschieden, muss schon die Vorschau ausdrücklich freigegeben
werden:

```powershell
.\scripts\nss.ps1 node merge 604 1 --allow-cross-type
```

```text
merge preview source=604 target=1 edges=3 duplicates=1 cross_type=yes cross_type_allowed=yes can_commit=yes
```

Erst nach fachlicher Prüfung schreibt dieser Befehl:

```powershell
.\scripts\nss.ps1 node merge 604 1 --allow-cross-type --commit
```

`source` wird entfernt, `target` einschließlich seines Typs bleibt erhalten. Der
Core erlaubt dies nur bei exakt gleichem kanonischem Auflösungsschlüssel. Eine
entstehende Selbstkante oder widersprüchliche Evidenz sperrt den Commit weiterhin.
`--allow-cross-type` allein verändert nichts.

## Relationskatalog

```powershell
.\scripts\nss.ps1 relation list
.\scripts\nss.ps1 relation describe KÖNNEN_VERURSACHEN
```

Beispielausgabe, gekürzt:

```text
KANN_VERURSACHEN family=causal base=VERURSACHT modality=possible
polarity=positive direction=directed transitive=no
```

Die grammatische Variante wird kanonisiert. `KANN_VERURSACHEN` bleibt trotzdem eine
andere Aussage als das sichere `VERURSACHT`.

### Einen geprüften Relationstyp freigeben

Eine vom Analyzer vorgeschlagene, wirklich neue Bedeutung wird erst nach fachlicher
Prüfung aufgenommen:

```powershell
.\scripts\nss.ps1 relation add BESTAEUBT `
  --family biological `
  --base BESTAEUBT `
  --inverse WIRD_BESTAEUBT_VON `
  --description "Überträgt Pollen auf eine Blüte" `
  --commit
```

```text
added relation BESTAEUBT family=biological base=BESTAEUBT
```

Ohne `--commit` wird nichts angelegt. Der Core lehnt unter anderem Dubletten,
Ziffern, mehr als drei Wörter, Namen über 40 Zeichen sowie Beschreibungen unter
zwölf Zeichen oder zwei Wörtern ab. Die fachliche Bedeutung von Familie,
Basisrelation, Polarität, Richtung und Gegenrelation muss ausdrücklich festgelegt
werden. Eine negative Relation benötigt mit `--base` eine bereits vorhandene
positive Basisrelation.

## Kanten manuell anlegen

```powershell
.\scripts\nss.ps1 link create 1 2 ERZEUGT --weight 1 --confidence 0.9
```

```text
created edge 1: 1 -[ERZEUGT]-> 2 weight=1 confidence=0.9
```

Die Richtung ist Teil der Aussage. Mehrere verschiedene Relationen zwischen
demselben Knotenpaar sind erlaubt; eine identische Edge wird nicht doppelt angelegt.

## Quellen und Informationsobjekte

Eine Quelle beschreibt die allgemeine Herkunft:

```powershell
.\scripts\nss.ps1 source get-or-create document wissen/feuer.txt `
  --name "Feuertext" --independence-key herausgeber-a --reliability 0.9
```

```text
source 1 document wissen/feuer.txt reliability=0.9 independence_key=herausgeber-a
```

Eine konkrete Quellenversion erhält einen Hash:

```powershell
.\scripts\nss.ps1 item get-or-create 1 abschnitt-1 sha256:abc123
```

```text
item 1 source=1 ref=abschnitt-1 hash=sha256:abc123
```

Die Zuverlässigkeit einer Quelle kann kontrolliert geändert werden:

```powershell
.\scripts\nss.ps1 source reliability 1 0.8
```

Betroffene Edge-Werte werden anschließend aus allen Evidenzen neu berechnet.

## Evidenz hinzufügen und erklären

Unterstützung:

```powershell
.\scripts\nss.ps1 evidence observe 1 1 2 ERZEUGT support --confidence 0.95
```

Widerspruch aus einem anderen Informationsobjekt:

```powershell
.\scripts\nss.ps1 evidence observe 2 1 2 ERZEUGT contradict --confidence 0.7
```

Anschließend lassen sich die Belege einer Edge anzeigen:

```powershell
.\scripts\nss.ps1 evidence list 1
.\scripts\nss.ps1 evidence explain 1
```

Beispielausgabe, gekürzt:

```text
edge 1: Feuer --ERZEUGT--> Wärme
support=1 contradict=1 confidence=0.84
source=document:wissen/feuer.txt stance=support extraction_confidence=0.95
source=document:wissen/gegenbeispiel.txt stance=contradict extraction_confidence=0.70
```

Widerspruch löscht die Aussage oder die ursprüngliche Quelle nicht.

## Atomare Lern-Batches

Ein Manifest bündelt Quelle, Quellenversion und Claims:

```json
{
  "protocol": "neurofs-learn/1",
  "source": {
    "kind": "document",
    "locator": "wissen/feuer.txt",
    "independence_key": "herausgeber-a",
    "reliability": 0.9
  },
  "item": {
    "external_ref": "abschnitt-1",
    "content_hash": "sha256:abc123"
  },
  "claims": [
    {
      "subject_name": "Feuer",
      "relation": "ERZEUGT",
      "object_name": "Wärme",
      "stance": "support",
      "extraction_confidence": 0.95
    }
  ]
}
```

Vorschau:

```powershell
.\scripts\nss.ps1 --json learn batch .\learn.json
```

```json
{
  "protocol":"neurofs-learn-report/1",
  "committed":false,
  "changes":{"new_nodes":2,"new_edges":1,"new_evidence":1},
  "claim_count":1
}
```

Bestätigtes Speichern:

```powershell
.\scripts\nss.ps1 --json learn batch .\learn.json --commit
```

Im Erfolgsbericht ist `committed` nun `true`. Ist nur ein Claim ungültig, wird der
gesamte Batch zurückgerollt.

Seit 1.4.27 behandelt der Lernpfad den Standardtyp `concept` als generische
Anfrage: Existiert genau ein exakt gleichnamiger Node mit einem spezielleren Typ,
wird dieser wiederverwendet. Ein vorhandenes `Wasser [substance]` wird daher nicht
zusätzlich als `Wasser [concept]` angelegt. Existieren dagegen mehrere passende
Typen, errät NSS keine Identität; Vorschau und Commit brechen atomar mit einem
Hinweis auf `node duplicate list` ab. Der manuelle Befehl `node get-or-create`
bleibt typgenau und damit rückwärtskompatibel.

Der technische Core-Rückbau verwendet die unveränderten Zähler eines früheren
Lernberichts. Im Alltag ist der weiter unten beschriebene Befehl
`review rollback` sicherer, weil er diese Werte selbst übernimmt und vor dem Commit
automatisch sichert:

```powershell
.\scripts\nss.ps1 --json learn rollback 32 `
  --source-id 10 `
  --expected-evidence 71 `
  --expected-new-edges 63 `
  --expected-new-nodes 66 `
  --remove-source
```

Gekürzte Beispielausgabe:

```json
{
  "protocol":"nss-learn-rollback-report/1",
  "committed":false,
  "evidence_removed":71,
  "edges_removed":63,
  "edges_recomputed":8,
  "nodes_removed":66
}
```

Ohne `--commit` bleibt dies eine Vorschau. `--remove-relation NAME` kann mehrfach
angegeben werden und entfernt nur eine danach unbenutzte, ausdrücklich zum Rückbau
gemeldete Relationsdefinition.

## Recall

```powershell
.\scripts\nss.ps1 recall 1 --depth 3 --limit 20 --min-score 0.05
```

```text
2  concept  Wärme    score=0.900000  depth=1
3  concept  Heizung  score=0.581400  depth=2
```

Der Pfadscore ist das Produkt aus `weight × confidence` aller Kanten. Ab der zweiten
Tiefe kommt je zusätzlichem Schritt der Faktor `0.85` hinzu. Zyklen sind nicht
zulässig; pro Zielknoten bleibt nur der beste Pfad.

Eine Laufzeitspur kann explizit geschrieben werden:

```powershell
.\scripts\nss.ps1 recall 1 --depth 2 --trace .\build\recall.jsonl
```

## Budgetierte Aktivierung

```powershell
.\scripts\nss.ps1 activate 1 --depth 3 --limit 20 --min-score 0.05 `
  --budget 256 --family causal --direction both
```

```text
activation root=1 evaluated=18/256 budget_exhausted=no
2  concept  Wärme  ->ERZEUGT  family=causal modality=asserted score=...
```

`--direction out` folgt nur ausgehenden, `in` nur eingehenden und `both` beiden
Richtungen. `--recency-half-life-days 30` kann zeitkritische Abfragen gewichten,
ohne gespeicherte Werte zu verändern.

## Datenbankstatus und Wartung

```powershell
.\scripts\nss.ps1 database stats
```

```text
nodes=3 edges=2 sources=1 items=1 evidence=2
database_bytes=... wal_bytes=... reclaimable_bytes=...
```

Schnelle oder vollständige Integritätsprüfung:

```powershell
.\scripts\nss.ps1 database check
.\scripts\nss.ps1 database check --full
```

```text
database check passed: mode=full schema=1 foreign_key_violations=0
```

Online-Backup:

```powershell
.\scripts\nss.ps1 database backup .\backup\wissen.db
```

Restore zunächst nur prüfen und anschließend bewusst bestätigen:

```powershell
.\scripts\nss.ps1 database restore .\backup\wissen.db
.\scripts\nss.ps1 database restore .\backup\wissen.db --commit
```

Vor dem Commit legt NSS automatisch eine geprüfte Pre-Restore-Sicherung an.

Planerstatistiken aktualisieren und optional freie Seiten zurückgeben:

```powershell
.\scripts\nss.ps1 database optimize
.\scripts\nss.ps1 database optimize --vacuum
```

`--vacuum` benötigt exklusiven Zugriff und vorübergehend zusätzlichen Speicher.

## Textanalyse, Antwort, MCP und Visualizer

Text nur prüfen:

```powershell
.\scripts\analyze.ps1 file .\wissen.txt
```

Nach Prüfung übernehmen:

```powershell
.\scripts\analyze.ps1 file .\wissen.txt --commit
```

Freie Texte durch das lokal laufende Ollama-Modell analysieren und alle Kandidaten
für eine manuelle Entscheidung vormerken:

```powershell
.\scripts\analyze.ps1 file .\wissen.txt `
  --analyzer ollama `
  --ollama-model qwen3.5:9b `
  --review
```

Beispielausgabe, gekürzt:

```text
NSS-Ingestion review_required: 3 Kandidaten nicht gespeichert; Prüfung erforderlich
  Prüfliste: ...\ingestion\<job-id>.review.json
```

Eindeutige Kandidaten mit einem zweiten lokalen Ollama-Durchlauf vorentscheiden:

```powershell
.\scripts\analyze.ps1 file .\wissen.txt `
  --analyzer ollama `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900 `
  --chunk-size 1600 `
  --auto-review `
  --review
```

Beispielausgabe, gekürzt:

```text
Abschnitt 1/49: Gedächtnisabgleich (3 exakt, 5 mit Nachbarwissen)
0001: preview (12 Kandidaten, 8 auto-bestätigt, 2 auto-abgelehnt, 2 offen)
Endstand der Prüfliste nach Zusammenführung: 8 bestätigt, 2 abgelehnt, 2 offen
Gedächtnisabgleich: 4 neu, 3 bestätigt Vorwissen, 1 an Vorwissen angebunden
Laufzeit gesamt: 00:14:37.482 (877.482 Sekunden)
```

Seit 1.4.29 unterscheidet der Gedächtnisabgleich echte Suchergebnisse von einem
Lesefehler oder einem ausdrücklich ausgeschalteten Vergleich. Zusätzliche
Beispielausgaben:

```text
Abschnitt 3/5: Alte Umlautkodierung bei 1 Bestandskanten nur beim Lesen berücksichtigt
Abschnitt 4/5: Gedächtnisabgleich (0 exakt, 1 mit Nachbarwissen, 2 nicht verfügbar)
Gedächtnisabgleich: 4 neu, 1 an Vorwissen angebunden, 2 Abgleich nicht verfügbar
```

Der Umlauthinweis bedeutet, dass ein älterer Relationsname lesbar gemacht wurde,
ohne die Datenbank umzuschreiben. `Abgleich nicht verfügbar` bedeutet dagegen:
Der Gedächtnisbezug ist unbekannt, beispielsweise wegen einer fehlenden oder
beschädigten Datenbank. Solche Kandidaten zählen nicht als `neu`. Ihre Aussage
wird weiterhin gegen den Originaltext geprüft. Mit `--no-memory-context` lautet
der getrennte Zähler `Abgleich deaktiviert`. Beide Fälle ersetzen weder die
Quellprüfung noch den abschließenden Audit und erlauben keine Aliaszuordnung.

Die Änderung gilt beim nächsten Analyse- oder Re-Review-Aufruf. Alte Prüflisten
bleiben erhalten; ihre Zusammenfassung und interaktive Anzeige korrigieren den
früher irreführenden Status anhand des gespeicherten `available=false`.

Die Abschnittszeilen zeigen den Zwischenstand des jeweiligen Modellaufrufs. Die
abschließende Zeile zeigt dagegen ausschließlich die tatsächlich gespeicherte,
zusammengeführte Prüfliste. Daher können sich die Summen nach dem Entfernen von
Dubletten und dem Zurückstufen unbekannter Relationen unterscheiden.

Nur die offenen Kandidaten erscheinen anschließend im interaktiven Menü. Die
automatischen Entscheidungen sind in der Prüfliste sichtbar, ändern aber noch nicht
die Wissensdatenbank.

Bei einer vollständig aus dem Quelltext ergänzten Aussage zeigt der interaktive
Review beispielsweise:

```text
Süßwasser --BESITZT--> größte Dichte
Vollständig belegte Aussage samt Einschränkungen aus dem Quelltext ergänzt; reguläre Prüfungen gelten weiterhin.
```

Die Temperaturbedingung steht zusätzlich unter `Aussageeigenschaften`. Diese
Kennzeichnung beschreibt nur die Herkunft des Kandidaten und ist keine Freigabe.
Die normale Zweitprüfung und der Abschlussaudit bleiben erforderlich. Dafür ist
kein neuer Schalter nötig; Beispiele stehen unter
[Aussageeigenschaften](qualified-claims.md#anteil-wirkungsbezug-und-temperaturbedingungen).

Seit 1.4.4 ist eine Zustimmung des lokalen Modells allein nicht ausreichend. NSS
prüft vor einer automatischen Annahme zusätzlich Relationswort, Satzrolle,
Subjekt, Objekt, Negation und den vollständigen Belegausschnitt. Eine bestehende
Custom-Relation bleibt selbst bei hoher Modellsicherheit offen, weil nur ein Mensch
ihre fachliche Bedeutung festgelegt hat. Häufige Formvarianten werden vorher
kanonisiert:

```text
ENTWICKELTE / ENTWICKELTEN    → ENTWICKELT
NUTZT / VERWENDETE           → VERWENDET
FUEHRT_DURCH                 → FUEHRT_AUS
WIRD_BESCHRIEBEN_ALS         → WIRD_BEZEICHNET_ALS
```

Passivformen werden nicht richtungsblind gekürzt: `X wurde von Y entwickelt`
wird als `Y --ENTWICKELT--> X` oder als die ausdrücklich inverse Relation
`X --WIRD_ENTWICKELT_VON--> Y` modelliert.

Seit 1.4.6 wird auch die Benennungsrichtung technisch geprüft. Der Begriff hinter
`als` ist das Objekt der gerichteten Relation:

```text
Diese Systeme werden als Supercomputer bezeichnet.

Systeme --WIRD_BEZEICHNET_ALS--> Supercomputer       richtig
Supercomputer --WIRD_BEZEICHNET_ALS--> Systeme       automatisch gesperrt
```

Seit 1.4.7 unterscheidet NSS außerdem zwischen der Rolle eines Gegenstands und
dem Zweck seiner Verwendung:

```text
Gras wird als Tierfutter verwendet.
Gras --DIENT_ALS--> Tierfutter

Grassilage wird bei der Produktion von Biogas eingesetzt.
Grassilage --WIRD_VERWENDET_FUER--> Produktion von Biogas
```

Ein Modalwort gilt nur für das Prädikat, zu dem es gehört. Deshalb bleibt die
Verwendung in diesem Satz sicher belegt:

```text
Gras wird zur Dachabdeckung verwendet, die auch als Dachbegrünung erfolgen kann.
Gras --WIRD_VERWENDET_FUER--> Dachabdeckung
```

Die Möglichkeit in `Gras kann als Tierfutter verwendet werden` wird dagegen nicht
automatisch als unbedingte Aussage gelernt. Zugehörigkeitsvorschläge wie
`GEHOERT_ZU` werden auf die bestehende Relation `IST_ZUGEORDNET_ZU` abgebildet.
Nicht eindeutig gerichtete Einordnungen bleiben im manuellen Review.

Seit 1.4.8 können wörtliche Zugehörigkeits- und Klassenformulierungen genauer
eingeordnet werden:

```text
Gräser gehören zur Gruppe der Pflanzen.
Gräser --IST_ZUGEORDNET_ZU--> Gruppe der Pflanzen

Alle Getreide sind Süßgräser.
Getreide --UNTERART_VON--> Süßgräser

Sauergräser werden oft einfach Gräser genannt.
Sauergräser --WIRD_BEZEICHNET_ALS--> Gräser
```

Bei `IST_ZUGEORDNET_ZU` muss das Subjekt exakt auf der Subjektseite und das Objekt
auf der Zielseite von `gehört zu` stehen. Ein bloß ähnlicher Singular oder ein
Begriff aus dem folgenden Satzteil reicht nicht. Rollen in Kopulasätzen werden
ebenfalls erkannt:

```text
Gras ist Lebensgrundlage vieler Tiere.
Gras --DIENT_ALS--> Lebensgrundlage vieler Tiere
```

`Heu kann als Tiereinstreu genutzt werden` bleibt eine Möglichkeit. Weil der
aktuelle Katalog dafür keine eigene Possible-Relation besitzt, wird der behauptete
Kandidat technisch abgelehnt und nicht dem Benutzer als scheinbar sicherer Fakt
vorgelegt.

Seit 1.4.9 schützt NSS zusätzlich vor Kandidaten, deren Begriffe nur durch die Nähe
im Text verbunden wirken. Eine Liste nach einem Doppelpunkt erbt nicht automatisch
die Benennung ihres Einleitungssatzes:

```text
Als Sauergräser bezeichnet man Pflanzenarten aus zwei Familien:
Riedgräser ...

Riedgräser --WIRD_BEZEICHNET_ALS--> Sauergräser    gesperrt
```

Ein reflexives `Erosionsverhalten änderte sich` besitzt kein gerichtetes Objekt.
NSS verwirft deshalb einen Vorschlag wie `Erosionsverhalten
--AENDERT_SICH_STARK--> Gräser`. Rein grammatische Artikel werden dagegen aus
Knotennamen entfernt, und eine wörtliche Aussage hat Vorrang vor einer zweiten,
aus demselben Beleg rekonstruierten Umschreibung.

Seit 1.4.10 prüft NSS zusätzlich, ob Satzrollen und Einschränkungen beim Umwandeln
in ein Tripel erhalten bleiben:

```text
Lateritboden speichert kaum Nährstoffe.
Lateritboden --SPEICHERT--> Nährstoffe                 gesperrt

Leistungen der Forstwirtschaft ermöglichen Waldwege.
Forstwirtschaft --ERMOEGLICHT--> Waldwege              gesperrt

Schwere Maschinen verursachen Bodenverdichtungen und können Wurzeln schädigen.
schwere Maschinen --VERURSACHT--> Bodenverdichtungen   zulässig
```

`kaum` kann im aktuellen Relationsschema nicht verlustfrei dargestellt werden.
Darum wird die scheinbar plausible, aber zu starke Aussage nicht automatisch
gelernt. Der zweite Beispielsatz besitzt als grammatisches Subjekt die vollständige
Phrase `Leistungen der Forstwirtschaft`; der darin enthaltene Besitzer wird nicht
zum Verursacher gemacht. Beim dritten Satz gehört `können` nur zum zweiten Prädikat.

Häufige eindeutige Sprachvarianten werden ohne neue Relationsgruppe eingeordnet:

```text
Waldform heißt Miombo.                  → WIRD_BEZEICHNET_ALS
Bäume wachsen in Wäldern.               → TRITT_AUF_IN
Vegetation wird von Nadelholz dominiert.→ WIRD_GEPRAEGT_VON
Wind übt Einfluss auf Wald aus.         → BEEINFLUSST
```

Bei einem eindeutigen Pronomenbezug speichert die Prüfliste beide nötigen Sätze als
einen zusammenhängenden Beleg:

```text
Der Apple II war ein früher Heimcomputer. Er speicherte Programme auf Disketten.

Apple II --SPEICHERT--> Programme
```

Kann der vorherige Satz den Bezug nicht eindeutig verankern, bleibt der Kandidat
gesperrt oder wird manuell vorgelegt.

NSS 1.4 sendet dabei nur vorvalidierte Aussagen in Paketen von höchstens acht an
die Zweitprüfung. Zuvor liest es je Kandidat einen begrenzten Ausschnitt des bereits
gelernten Netzes: exakte Knoten- oder Alias-Treffer, die gleiche gerichtete Kante und
höchstens acht starke Nachbarkanten. Die erste Extraktion bleibt davon unabhängig.
Technisch gesperrte Kandidaten werden protokolliert automatisch abgelehnt. Neue
Relationen werden ebenfalls auf Quelltreue geprüft. Diese Modellbewertung ist jedoch
nur ein Hinweis: Jeder technisch gültige Vorschlag bleibt zur ausdrücklichen
Relationsentscheidung offen und wird weder automatisch angenommen noch verworfen.
Nach einem Abbruch kann derselbe Befehl erneut gestartet werden, solange noch keine
vollständige Prüfliste existiert; vollständig analysierte Abschnitte werden aus dem
lokalen Zwischenstand übernommen.

### Vorhandene Prüfliste wiederverwenden oder neu analysieren

Existiert bereits eine vollständige Prüfliste für exakt dieselbe Quelle, denselben
Inhalt und dieselbe Analyzer-Version, kehrt derselbe Befehl sofort zurück. Ollama
wird nicht erneut aufgerufen:

```text
NSS-Ingestion review_reused: 117 Kandidaten nicht gespeichert; Prüfung erforderlich
  Prüfliste: ...\<job-id>.review.json
  Bestehende Prüfliste erneut geladen (keine neue Ollama-Analyse)
```

Ein absichtlich neuer Modelllauf benötigt `--force`:

```powershell
.\scripts\analyze.ps1 file .\wissen-gebirge.txt `
  --analyzer ollama --ollama-model qwen3.5:9b `
  --ollama-timeout 900 --chunk-size 1600 `
  --auto-review --review --force
```

Die neue Prüfliste erhält eine eigene Kennung mit Suffix `-r2`, bei weiteren
Versuchen `-r3` usw. Die vorherige Datei und alle dort bereits getroffenen
Entscheidungen bleiben unverändert.

### Abdeckungsprüfung für vollständig übersehene Sätze

Nach der ersten Extraktion prüft NSS, ob vollständige Quellsätze mit einem starken
Relationssignal überhaupt durch einen Kandidaten vertreten sind. Nur vollständig
unbedeckte Sätze gehen einmal in einen gezielten Nachlauf. Ein Signal erzeugt selbst
kein Wissen; der Kandidat muss danach alle normalen Prüfungen bestehen.

```text
Abschnitt 9/12: Abdeckungsprüfung für 1 übersehene Quellaussage
...
Abdeckungsprüfung: 1 Quellsatz in 1 gezielten Nachlauf
```

Im JSON-Bericht heißen die Zähler `coverage_sentence_count` und
`coverage_retry_count`.

Ein Widerspruch zum Gedächtnis, ein möglicher Alias oder ein unklarer Vergleich wird
nicht automatisch freigegeben. Zum diagnostischen Vergleich lässt sich nur der
Gedächtnisschritt abschalten:

```powershell
.\scripts\analyze.ps1 file .\wissen.txt `
  --analyzer ollama --auto-review --review --no-memory-context
```

Beispiel für den abschließenden Gedächtniszähler:

```text
Gedächtnisabgleich: 8 Abgleich deaktiviert
```

Eine bereits vorhandene Prüfliste lässt sich mit den aktuellen Regeln erneut
bewerten, ohne die erste Textextraktion zu wiederholen:

```powershell
.\scripts\analyze.ps1 review recheck <job-id> `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900
```

```text
Re-Review <neue-job-id>: <offen> offen / <gesamt> gesamt
  Erneute Extraktionen: 0
  Prüfliste: ...\ingestion\<neue-job-id>.review.json
  Laufzeit Re-Review: 00:04:12.345 (252.345 Sekunden)
```

Ein realer NSS-1.4.15-Kontrolllauf über eine vorhandene Gebirge-Prüfliste sah so
aus:

```text
Re-Review <job-id>: 0 offen / 128 gesamt
  Erneute Extraktionen: 0
  Laufzeit Re-Review: 00:00:39.591 (39.591 Sekunden)
```

Davon wurden 14 Aussagen automatisch bestätigt und 114 automatisch abgelehnt.
Die Kennung ist nur ein lokales Beispiel; auf einem anderen Rechner entsteht eine
andere Job-ID.

Der Re-Review verändert weder die ursprüngliche Prüfliste noch `knowledge.db`.
Bei einer Datei lädt NSS 1.4.5 zusätzlich die Originaldatei erneut und vergleicht
ihren SHA-256-Hash. Fehlt die Datei oder wurde ihr Inhalt verändert, stoppt der
Re-Review mit einer Fehlermeldung. Eine neue Analyse ist dann erforderlich.
Verkürzte Altbelege mit `...` werden nur bei genau einem eindeutigen Originalsatz
repariert; mehrdeutige Belege bleiben gesperrt.
Bleibt eine Modellantwort auch nach drei Versuchen unvollständig, wird der betroffene
Kandidat als manuell offen markiert. Der Lauf arbeitet anschließend weiter und meldet
die Anzahl solcher Rückfälle in seiner Zusammenfassung.
Widerspricht die Entscheidung der lokalen KI ihrer eigenen Begründung oder endet
die Begründung erkennbar mitten im Satz, prüft NSS 1.4.15 genau diesen Kandidaten
einmal separat erneut. Bleibt auch diese Antwort
widersprüchlich, wird nichts automatisch angenommen und der Kandidat bleibt offen.
Auch ein formal gültiges JSON-Ergebnis wird erneut angefordert, wenn Ollama als
Abbruchgrund ein erreichtes Tokenlimit meldet.
Paraphrasiert oder verkürzt die lokale Zweitprüfung lediglich den bereits exakt
validierten Beleg, ersetzt NSS den Originalbeleg nicht. Die Diagnose kann dies mit
`reviewer_evidence_quote_ignored: true` kennzeichnen; die deterministische
Belegprüfung wird dadurch nicht umgangen.
Ohne `--pending-only` werden Aufträge mit manuellen Entscheidungen nicht neu
bewertet. Ein identischer zweiter Aufruf übernimmt die vorhandene abgeleitete
Prüfliste, statt Ollama erneut aufzurufen. Die Ausgabe kennzeichnet dies mit
`Bestehende Prüfliste erneut geladen`; die angezeigte Laufzeit betrifft dann
nur das Laden dieser Liste.

Ab 1.4.29 kann NSS ausschließlich die offenen Kandidaten nachbearbeiten:

```powershell
.\scripts\analyze.ps1 review recheck <job-id> --pending-only `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900
```

Beispielausgabe:

```text
Re-Review <neue-job-id>: 3 offen / 20 gesamt
  Erneute Extraktionen: 0
  Vorhandene Entscheidungen beibehalten: 12
  Aus dem Originalbeleg ergänzt: 2 Kandidaten
  Prüfliste: .../<neue-job-id>.review.json
```

Alle bestehenden Entscheidungen bleiben in der neuen Prüfliste erhalten, auch
manuelle. Nur offene Kandidaten gehen erneut ans Modell. Ändern sich die offenen
Punkte, entsteht ein neues Ergebnis statt einer Wiederverwendung. Der ursprüngliche
Auftrag und die Datenbank bleiben unverändert. Vor dem Lernen ist weiterhin ein
erfolgreicher Abschluss-Audit aller bestätigten Aussagen erforderlich.

NSS ergänzt nur eng begrenzte, direkt belegte Angaben. Aus „Der Widerstand beträgt
bei 20 °C etwa 12 Ohm“ wird beispielsweise `Widerstand bei 20 °C --BETRAEGT--> etwa
12 Ohm`. Der Review zeigt jede Änderung mit Vorher/Nachher; JSON enthält
`source_repairs` und in der Zusammenfassung `source_repaired_count`. Fehlende
Messskalen, mehrdeutige Bezüge oder neue Relationsbedeutungen werden nicht erraten.
Weitere Beispiele stehen in [Release 1.4.29](release-1.4.29.md).

Weitere mögliche Ergänzungen aus einem eindeutigen Beleg:

```text
Vorher: Werte über 7 --WIRD_BEZEICHNET_ALS--> alkalisch beziehungsweise basisch
Danach: pH-Werte über 7 --WIRD_BEZEICHNET_ALS--> alkalisch beziehungsweise basisch

Vorher: Pumpen --ERHOEHT--> Druck
Danach: Pumpen --ERHOEHT--> Druck des Wassers
```

Im ersten Beispiel muss der unmittelbar vorherige Quellsatz die einzige Messskala
ausdrücklich nennen. Im zweiten muss der Satz den gemeinsamen Genitivbezug der
koordinierten Eigenschaften enthalten. Der Review zeigt die vollständigen Belege.

Für mögliche Verwendungen ist kein zusätzlicher Schalter nötig. Bei einem Text mit
„Aktivkohle kann als Filter eingesetzt werden“ kann die Prüfliste beispielsweise
zeigen:

```text
Aktivkohle --KANN_DIENEN_ALS--> Filter
```

Die Modalität bleibt `possible`. NSS behauptet damit keine bereits erfolgte Nutzung.
Fehlt diese einfache Formulierung in der KI-Ausgabe, kann NSS sie wörtlich ergänzen
und normal zweitprüfen. „Das Material kann als Filter eingesetzt werden“ bleibt ohne
eindeutig benannten Stoff offen. Ein Recheck arbeitet nur vorhandene Kandidaten nach;
um einen zuvor vollständig übersehenen Satz zu finden, ist eine neue Analyse des
Textes erforderlich. Die neue Extraktionsversion erhält dafür eine eigene Auftrags-ID.

Die letzte Ausgabezeile zeigt die mit einer monotonen Laufzeituhr gemessene Dauer
des aktuellen Programmaufrufs. Bei `--json` stehen derselbe Wert als
`runtime_seconds` und die formatierte Anzeige als `runtime_display` im Ergebnis.
Ein nach einem Abbruch fortgesetzter Aufruf misst nur seine eigene Laufzeit, nicht
die Summe früherer Versuche.

### Unabhängige Abschlussprüfung vor dem Speichern

Die Abschlussprüfung unterscheidet zwei Freigabewege:

- Allgemeine Modellprüfung: positives, widerspruchsfreies Urteil ohne Fehlercodes
  ab der eingestellten Schwelle, standardmäßig `0.98`.
- Vollständige Belegprüfung: positives Modellurteil ab `0.95` **und** ein erneut
  aus dem Originalbeleg berechneter, vollständiger Satzmuster-Nachweis. Dies gilt
  nur für eng erkannte passive Rollenlisten, benannte Eigenschaften, unmittelbar
  aufgelöste Eigenschaftsursachen, vollständige Entstehungs- und Einflusssätze
  sowie vollständig geprüfte strukturierte Angaben.
  Alle übrigen Quellen- und Bedeutungsprüfungen bleiben erforderlich.

Beispielausgabe des zweiten Wegs:

```text
Abschlussprüfung <job-id>: 34 unauffällig, 0 wieder geöffnet
  Durch vollständige Belegprüfung freigegeben: 5 (positives Modellurteil ab 0.95; Modellwert unverändert)
```

Der Modellwert ist keine gemessene Trefferwahrscheinlichkeit und wird nicht auf
`0.98` hochgesetzt. Die JSON-Prüfliste enthält `quality_audit.acceptance_basis`
(`model_threshold` oder `literal_witness`), das unveränderte `model_decision` sowie
bei der Belegprüfung Regel und Zitat unter `literal_witness`.
`literal_acceptance_count` zählt diese Freigaben. Widersprüchliche Begründungen,
`review`, `reject`, Fehlercodes oder Werte unter `0.95` sperren diesen Weg.

Beispiele für die zusätzlichen vollständigen Satznachweise:

```text
Quelle: Wärme entsteht durch Reibung.
Reibung --VERURSACHT--> Wärme
literal_witness.rule: explicit_formation_clause

Quelle: Die Drehzahl des Motors beeinflusst die Leistung der Pumpe.
Drehzahl des Motors --BEEINFLUSST--> Leistung der Pumpe
literal_witness.rule: explicit_influence_clause

Quelle: Sensoren sind Bauteile. Ihre Empfindlichkeit wird von Temperatur beeinflusst.
Temperatur --BEEINFLUSST--> Empfindlichkeit der Sensoren
literal_witness.rule: adjacent_owned_property

Quelle: Das Labor verwendet sterile Instrumente.
Labor --VERWENDET--> sterile Instrumente
literal_witness.rule: complete_used_object

Quelle: Der Speicher gibt Wasser frei und nimmt es wieder auf.
Speicher --NIMMT_AUF--> Wasser
literal_witness.rule: explicit_return_uptake
```

Die vollständigen Begriffe müssen genau passen. Aus dem zweiten Satz folgt keine
Freigabe für `Motor --BEEINFLUSST--> Pumpe`. Zusätzliche Bedingungen, Modalität,
Verneinungen und weitere Teilsätze erfüllen diese engen Muster nicht.

Im dritten Beispiel bleibt die Eigenschaft mitsamt ihrem Besitzer erhalten;
auch `Empfindlichkeit der Sensoren --WIRD_BEEINFLUSST_VON--> Temperatur` ist
prüfbar. Der vollständige Originalausschnitt muss eindeutig sein. Einzelheiten
und Grenzen stehen unter [beeinflusste Eigenschaften](qualified-claims.md#materialalternativen-und-beeinflusste-eigenschaften).

Im vierten Beispiel bleibt `sterile` erhalten. Ein gekürzter Kandidat mit
`Instrumente` wird nur bei eindeutigem Originalbeleg ergänzt. Mehrdeutige
Wortgruppen bleiben gesperrt; siehe [Beschreibungen verwendeter Gegenstände](qualified-claims.md#beschreibungen-verwendeter-gegenstände-und-ortsalternativen).

Beim letzten Beispiel bedeutet der Knotentyp `concept` keine fachliche
Klassifizierung. Ein eng belegter Einwand allein zu diesem Speichertyp darf
einmal unabhängig nachgeprüft werden; der Verlauf steht unter
`quality_audit.structure_recheck` mit dem Grund `storage_type_label_misread`.
Ein weiterhin negatives Urteil bleibt offen. Beispiele und Grenzen stehen
unter [Rückaufnahme und enge Verbindungen](qualified-claims.md#eindeutige-rückaufnahme-und-ausdrücklich-enge-verbindungen).

Ab Audit-Prompt v28 erhält das Modell hierfür die Aussage und den Originalbeleg,
ohne Speichertypen oder frühere Extraktionswerte. Diese Angaben bleiben in der
Prüfliste und bei NSS intern erhalten. Die bereinigte Darstellung ist keine
Freigabe: Ein negatives Modellurteil oder ein nicht erfüllter Grenzwert sperrt
den Kandidaten weiterhin.

Für eng erkannte Missverständnisse zu mehreren Handlungen oder ausdrücklich
verbundenen Begriffen enthält `quality_audit.structure_recheck` zusätzlich
`source_structure` mit Teilen des unveränderten Originalbelegs. Es bleibt bei
höchstens einer unabhängigen Nachprüfung pro Kandidat. Eine Modellantwort
`pass` mit gleichzeitig gemeldeten Fehlercodes bleibt offen; ab Audit-Prompt v30
schließt bereits das angeforderte Ausgabeformat diese Kombination aus.
Echte Einwände müssen weiterhin als `review` oder `reject` gemeldet werden.

Ab Audit-Stand v31 gibt es außerdem den vollständigen Belegnachweis
`explicit_requirement_clause` für einfache Voraussetzungen:

```text
Quelle: Der Betrieb benötigt Strom und Wasser.
Geprüfte Kandidaten:
  Betrieb --BENOETIGT--> Strom
  Betrieb --BENOETIGT--> Wasser
```

Bei positivem, widerspruchsfreiem Modellurteil ab `0.95` und bestandenem
vollständigem Belegnachweis kann die Abschlussprüfung diese vorhandenen
Kandidaten bestätigen. Sie erhöht keinen Modellwert. „Strom oder Wasser“,
Mengen, Bedingungen und unklare Bezüge erhalten diesen engen Nachweis nicht.
Die allgemeine Schwelle bleibt `0.98`; die Regel steht bei bestandener Prüfung
unter `quality_audit.literal_witness.rule`. Ein neuer Befehl ist nicht nötig.

Eine ausdrücklich höhere Audit-Schwelle schaltet die besondere Freigabe aus:

```powershell
.\scripts\analyze.ps1 review audit <job-id> --auto-review-threshold 0.99
```

Dann bleibt auch ein wörtlich belegtes positives Urteil mit `0.95` offen.

Bei eng belegten möglichen Verwendungen und ergänzten Skalen- oder Besitzerbezügen
kann zusätzlich diese Zeile erscheinen:

```text
Abschlussprüfung: wörtlicher Beleg <kandidaten-id> einmal gezielt nachgeprüft
```

Das bedeutet eine zusätzliche Lesung nach einem positiven, aber zu niedrig bewerteten
Audit-Ergebnis ohne Freigabe durch die vollständige Belegprüfung. Für diesen
Nachlauf gilt weiterhin die allgemeine Schwelle, standardmäßig `0.98`. Auch danach
unsichere oder beanstandete Aussagen werden wieder geöffnet. Im JSON stehen beide
Antworten unter `quality_audit.literal_recheck` am Kandidaten; die Audit-Zusammenfassung
enthält `literal_recheck_count`. Hierfür ist kein neuer CLI-Schalter erforderlich.

Ein vollständig entschiedener Ollama-Review benötigt seit NSS 1.4.29 einen letzten
Audit. Er läuft nach den manuellen Entscheidungen und vor dem atomaren Commit:

Der Audit kann einen eng erkannten Widerspruch zwischen Begründung und
Kandidatenfeldern einmal unabhängig nachprüfen. Dafür ist kein zusätzlicher
Schalter nötig. Beispiel einer zusätzlichen Ausgabezeile:

```text
  Kandidatenstruktur unabhängig nachgeprüft: 2 (höchstens einmal je Aussage)
```

Gemeint sind etwa eine angeblich vertauschte Richtung oder eine angeblich im
Knotennamen stehende Mengenangabe, obwohl der vollständige Beleg und die Felder
übereinstimmen. Andere Fehler schließen diesen Weg aus. Das neue Urteil muss
wieder die Freigaberegeln erfüllen. Beide Antworten stehen unter
`quality_audit.structure_recheck`; Fehler und erneute Ablehnungen bleiben offen.
Der Zähler beschreibt Nachprüfungen, nicht die Anzahl dadurch freigegebener Aussagen.

Ein direkter Analyseaufruf mit `--analyzer ollama --commit` legt bei gefundenen
Aussagen ebenfalls zuerst eine Prüfliste an (`review_required`, Exitcode 2). Der
eigentliche Lernabschluss erfolgt nach der Freigabe mit `review commit`.

```powershell
.\scripts\analyze.ps1 review audit <job-id> `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900
```

```text
Abschlussprüfung <job-id>: 18 unauffällig, 2 wieder geöffnet
  Durch feste Qualitätsregeln erkannt: 1
  Durch lokale Modellprüfung erkannt: 1
  Aus Abdeckungslücken neu zur Prüfung ergänzt: 2
  Auffällige Aussagen sind wieder offen und müssen bearbeitet oder abgelehnt werden.
  Laufzeit Abschlussprüfung: 00:00:41.237 (41.237 Sekunden)
```

Die festen Regeln suchen unter anderem nach verlorenen Bedingungen, Mengen und
Einschränkungen, unvollständigen Vergleichen, falschen Satzrollen,
Teil-/Ganzes-, Zustands-/Orts- und Stoff-/Molekül-Verwechslungen sowie ungeeigneten
Knotennamen. Der anschließende lokale Modelllauf prüft nur noch die übrigen
Kandidaten. `evidence_quote` ist dabei der Beleg; der größere `source_context` darf
nur eine ausdrückliche Referenz im Beleg auflösen und keine Aussage aus einem
Nachbarsatz hinzufügen.

Diese Regeln werden schon vor einer automatischen Bestätigung angewendet. Ein
bekannter Bedeutungsverlust bleibt dadurch offen, auch wenn die lokale KI die
Aussage sicher nennt. Der Audit wiederholt die Prüfung nach manuellen Änderungen.
Seine Freigabe gilt nur für die aktuelle Prüfversion und den tatsächlich geprüften
Beleg.

Nur auffällige Aussagen werden wieder geöffnet. Unauffällige und bereits abgelehnte
Entscheidungen bleiben bestehen. Nach jeder Bearbeitung oder neuen Entscheidung muss
der Audit erneut ausgeführt werden. Andernfalls verweigert `review commit` den
Schreibzugriff als veraltet.

Beim erneuten Öffnen zeigt das interaktive Menü den Audit-Grund, maschinenlesbare
Prüfcodes und einen vorsichtigen Reparaturhinweis. Die Hinweise erklären zum Beispiel,
dass eine Messbedingung erhalten oder ein Satzfragment in eine eigenständige Grundform
gebracht werden muss. Sie ändern keinen Kandidaten automatisch.

Erfolgreicher Abschluss:

```text
Abschlussprüfung <job-id>: 20 unauffällig, 0 wieder geöffnet
  Abschlussprüfung bestanden; atomarer Commit ist freigegeben.
```

Danach wird atomar gespeichert:

```powershell
.\scripts\analyze.ps1 review commit <job-id> --source-reliability 0.85
```

Quellsätze ohne bisherigen Kandidaten werden gezielt erneut extrahiert. Besteht eine
neu gefundene Aussage die normalen technischen Belegregeln und ist sie noch nicht im
Auftrag enthalten, erscheint sie mit `coverage_gap` als offener Review-Punkt. Sie
wird nicht automatisch freigegeben. Nach ihrer Bearbeitung oder Ablehnung muss der
Audit erneut ausgeführt werden.

Offene Aufträge werden aufgelistet und im Menü fortgesetzt:

```powershell
.\scripts\analyze.ps1 review list
.\scripts\analyze.ps1 review
```

```text
NSS 1.4.29 – quellengebundene Lernkontrolle

[1] C:\wissen\feuer.txt · 3 offen / 3 gesamt
Auftrag auswählen oder Q:
```

Vor der ersten Entscheidung erklärt NSS den Prüfmaßstab: Der Benutzer muss nicht
wissen, ob eine Aussage allgemein wahr ist. Er prüft nur, ob der sichtbare
Quellausschnitt genau das angezeigte Tripel trägt. Die Aussage wird anschließend
als Evidenz dieser Quelle gespeichert. Ihre allgemeine Stärke ergibt sich erst aus
Quellenzuverlässigkeit sowie bestätigender oder widersprechender unabhängiger
Evidenz.

Im Auftrag stehen je nach Kandidat diese Möglichkeiten zur Verfügung:

```text
Prüffrage: Sagt der Beleg genau das angezeigte Tripel?
[1] Ja, belegt – vorläufig übernehmen
[2] Unklar/Fachwissen nötig – nicht lernen
[3] Bearbeiten  [4] Falsch oder verdreht – ablehnen
[5] Später  [Q] Beenden
```

Unbekannte Relationen können einer vorhandenen Relation zugeordnet werden. Eine
wirklich neue Relation benötigt eine eigene globale Bestätigung. Das Erlauben der
Relation ändert sofort den Relationskatalog, lernt aber noch nicht den dazugehörigen
Claim. Alle übrigen Entscheidungen liegen nur in der Prüfliste. Sobald alle Punkte
entschieden sind, verlangt ein Ollama-Auftrag zunächst die Abschlussprüfung. Erst
danach fragt NSS nach Quellenzuverlässigkeit und dem atomaren Lernabschluss.

Die Quellenzuverlässigkeit wird als Dezimalzahl mit Punkt eingegeben. Sie bewertet
die Herkunft insgesamt und ist nicht mit der Extraktionssicherheit eines einzelnen
Claims gleichzusetzen:

```text
1.00       geprüfte Primärquelle oder offizielle Messdaten
0.90–0.95  sehr zuverlässige wissenschaftliche/offizielle Fachquelle
0.80–0.89  seriöse Sekundärquelle oder redigierte Enzyklopädie
0.60–0.79  plausible, aber nur begrenzt redaktionell geprüfte Quelle
0.30–0.59  unklare, meinungsbasierte oder schwach belegte Quelle
0.00–0.29  unzuverlässige Quelle oder Testdaten
```

Für eine Wikipedia- oder vergleichbare Enzyklopädie-Seite ist `0.85` eine
sinnvolle Ausgangseinstufung.

### Relationsvorschläge gruppiert entscheiden

NSS fasst offene Vorschläge mit demselben Relationsnamen zusammen:

```powershell
.\scripts\analyze.ps1 review groups <job-id>
```

Beispielausgabe:

```text
Offene Relationsgruppen: 2 (7 Kandidaten)
  KOOPERIERT_MIT  Anzahl=5  Nur ähnlich geschrieben: KORRELIERT_MIT, VERBUNDEN_MIT
  SPEICHERT       Anzahl=2
```

Diese Liste ist ausschließlich nach Schreibähnlichkeit sortiert. Sie behauptet
keine gleiche Bedeutung. Das interaktive Menü setzt deshalb keinen Eintrag mehr als
Standardwert. Nach einer manuellen Eingabe zeigt NSS die vollständige Semantik der
Zielrelation und verlangt eine zweite Bestätigung. `KOOPERIERT_MIT` darf
beispielsweise nicht allein wegen ähnlicher Buchstaben auf `KORRELIERT_MIT`
abgebildet werden.

Alle Kandidaten einer Gruppe lassen sich gemeinsam einer bestehenden Relation
zuordnen:

```powershell
.\scripts\analyze.ps1 review decide-group <job-id> KOOPERIERT_MIT `
  --action map `
  --relation VERBUNDEN_MIT
```

```text
Review <job-id>: 78 offen / 748 gesamt
Relationsgruppe KOOPERIERT_MIT → VERBUNDEN_MIT: 5 Kandidaten entschieden.
```

Eine ganze Gruppe kann ebenso mit `--action reject --reason "..."` abgelehnt
werden. `--action approve-new` benötigt wie die Einzelentscheidung `--relation`,
`--family`, `--base` und `--description`. NSS validiert zuerst jeden betroffenen
Claim; schlägt einer davon fehl, bleibt die gesamte Gruppe unverändert.

Das interaktive Menü bietet diese Gruppenprüfung automatisch vor den einzelnen
Kandidaten an und zeigt bis zu drei Beispiele pro Relationsname. Eine inhaltlich
uneinheitliche Gruppe kann mit „einzeln/später prüfen“ übersprungen werden.

Für Skripte sind dieselben Schritte nichtinteraktiv und als JSON verfügbar:

```powershell
.\scripts\analyze.ps1 review show <job-id> --json
.\scripts\analyze.ps1 review groups <job-id> --json
.\scripts\analyze.ps1 review decide-group <job-id> KOOPERIERT_MIT `
  --action reject --reason "Relation ist nicht belegt" --json
.\scripts\analyze.ps1 review decide <job-id> c0001-claim-0001 `
  --action accept --json
.\scripts\analyze.ps1 review decide <job-id> c0001-relation-0001 `
  --action map --relation VERURSACHT --json
.\scripts\analyze.ps1 review decide <job-id> c0001-rejected-0001 `
  --action reject --reason "nicht ausreichend belegt" --json
.\scripts\analyze.ps1 review commit <job-id> `
  --source-reliability 0.85 --json
```

`edit` akzeptiert gezielte Änderungen über `--subject-name`, `--relation`,
`--object-name`, `--stance` und `--confidence`. `approve-new` benötigt zusätzlich
`--family`, `--base` und `--description`. Optional sind `--modality`, `--polarity`,
`--relation-direction`, `--inverse` und `--transitive`. `review list --all` zeigt auch
abgeschlossene Aufträge. Ein wiederholtes `review commit` ist idempotent.

Bei Custom-Relationen bedeutet `positive` nicht „gut“, sondern: Die Relation wird
ausgesagt. `negative` verneint eine vorhandene positive Basisrelation:

```text
Heizung --BEEINFLUSST--> Raumtemperatur
Polarität: positive, Basis: BEEINFLUSST

Heizung --BEEINFLUSST_NICHT--> Außentemperatur
Polarität: negative, Basis: BEEINFLUSST
```

Eine negative neue Relation muss mit `--base` auf eine vorhandene positive
Relation zeigen. Die Beschreibung muss mindestens zwölf Zeichen und zwei Wörter
enthalten. `directed` bedeutet nur Subjekt → Objekt; `symmetric` bedeutet, dass die
Beziehung in beide Richtungen gilt.

Nichtinteraktives Beispiel für eine negative Custom-Relation:

```powershell
.\scripts\analyze.ps1 review decide-group <job-id> BEEINFLUSST_NICHT `
  --action approve-new `
  --relation BEEINFLUSST_NICHT `
  --family influence `
  --base BEEINFLUSST `
  --description "Verneint einen allgemeinen Einfluss" `
  --polarity negative `
  --relation-direction directed
```

Beispielausgabe:

```text
Relationsgruppe BEEINFLUSST_NICHT → BEEINFLUSST_NICHT: 1 Kandidat entschieden.
```

### Einen abgeschlossenen Review zurückrollen

Zuerst wird ausschließlich geprüft, ob der damalige Lernbericht noch exakt zur
Datenbank passt:

```powershell
.\scripts\analyze.ps1 review rollback <job-id>
```

Beispielausgabe:

```text
Rückroll-Vorschau: 71 Belege, 63 neue Kanten, 66 neue Knoten;
8 vorhandene Kanten neu berechnet.
Keine Änderung gespeichert. Zum Ausführen denselben Befehl mit --commit wiederholen.
```

Erst der zweite Aufruf ändert die Datenbank:

```powershell
.\scripts\analyze.ps1 review rollback <job-id> --commit
```

Beispielausgabe:

```text
Zurückgerollt: 71 Belege, 63 neue Kanten, 66 neue Knoten;
8 vorhandene Kanten neu berechnet.
Sicherheitskopie: ...\ingestion\backups\knowledge-before-review-rollback-....db
```

Vor dem Commit legt NSS automatisch eine SQLite-Sicherheitskopie an. Der Core
vergleicht Quellen-ID, Informationsobjekt, Belegzahl sowie die Zahl damals neuer
Kanten und Knoten. Weicht nur ein Wert ab – etwa weil inzwischen weitere Evidenz an
einer neuen Kante hängt –, stoppt der gesamte Vorgang ohne Teiländerung. Ein
erfolgreicher Auftrag erhält den Status `rolled_back`; ein wiederholter Aufruf ist
idempotent.

Technisch bereits gesperrte Kandidaten lassen sich gesammelt ablehnen. Die
Einzelentscheidungen bleiben dabei erhalten und können mit `skip` wieder geöffnet
werden:

```powershell
.\scripts\analyze.ps1 review reject-blocked <job-id>
```

Review-Aufträge werden beim Verwerfen nicht gelöscht, sondern nachvollziehbar als
`discarded` markiert:

```powershell
.\scripts\analyze.ps1 review discard <job-id> --reason "Quelle wird neu importiert"
```

Anzeige und interaktives Menü können auf eine Kategorie begrenzt werden:

```powershell
.\scripts\analyze.ps1 review show <job-id> --category claim
.\scripts\analyze.ps1 review interactive <job-id> --category relation_proposal
```

Verfügbare Ollama-Optionen:

```text
--ollama-url URL          Standard: http://127.0.0.1:11434
--ollama-model NAME       Standard: qwen3.5:9b
--ollama-review-model NAME optionales Modell für den zweiten Prüfdurchlauf
--ollama-timeout SEKUNDEN Standard: 180 je Abschnitt
--auto-review             eindeutige Fälle lokal vorentscheiden; benötigt --review
--auto-review-threshold N Mindest-Prüfsicherheit; Standard: 0.98
--no-memory-context       Begriffshinweise und Gedächtnisabgleich für A/B-Test abschalten
--chunk-size ZEICHEN      Standard: 2400; Listen bleiben zeilenweise intakt
--source-reliability 0..1 Pflicht bei Ollama plus --commit
--review                  alle Kandidaten zur manuellen Prüfung vormerken
--commit                  vollständig validierten Batch direkt speichern
```

Bei unbekannten Relationen oder abgelehnten Claims lautet der Status
`review_required`. Der vollständige Auftrag bleibt atomar schreibgeschützt. Ein
Commit-Versuch endet mit Exitcode `2` und schreibt eine kompakte `.review.json`-Datei
in das NSS-Ingestion-Verzeichnis.

Der direkte Aufruf mit `--commit` bleibt für bestehende Automationen kompatibel.
Sobald eine Prüfung nötig wird, blockiert er weiterhin den gesamten Batch. Für
menschlich beaufsichtigtes Lernen ist `--review` der empfohlene Weg.

Die entsprechenden Umgebungsvariablen heißen `NSS_OLLAMA_URL`,
`NSS_OLLAMA_MODEL`, `NSS_OLLAMA_REVIEW_MODEL`, `NSS_OLLAMA_TIMEOUT` und
`NSS_AUTO_REVIEW_THRESHOLD`. Einrichtung, Datenschutz,
Identitätsschutz und Fehlerbilder beschreibt
[`architecture-1.1.md`](architecture-1.1.md). Der vollständige Prüfablauf steht in
[`architecture-1.2.md`](architecture-1.2.md).
Die automatische Vorprüfung ist in
[`architecture-1.3.md`](architecture-1.3.md) vollständig beschrieben.
Der nachgelagerte Vergleich mit vorhandenem Wissen ist in
[`architecture-1.4.md`](architecture-1.4.md) beschrieben.
Die wiederverwendbare Prüfung aus NSS 1.4.1 ist im
[`release-1.4.1.md`](release-1.4.1.md) zusammengefasst.
Die gruppierte Restprüfung aus NSS 1.4.2 beschreibt
[`release-1.4.2.md`](release-1.4.2.md).
Die quellengebundene Lernkontrolle und das sichere Zurückrollen aus NSS 1.4.3
beschreibt [`release-1.4.3.md`](release-1.4.3.md).
Die stabileren Relationsnamen, Antezedenzbelege und die zusätzliche
Auto-Annahmesperre aus NSS 1.4.4 beschreibt
[`release-1.4.4.md`](release-1.4.4.md).
Die zusätzliche Originalquellen-Prüfung ist in
[`release-1.4.5.md`](release-1.4.5.md) beschrieben.
Die zusätzliche Benennungsrichtung aus NSS 1.4.6 steht in
[`release-1.4.6.md`](release-1.4.6.md).
Die breitere Sprachabdeckung aus NSS 1.4.7 steht in
[`release-1.4.7.md`](release-1.4.7.md).
Die gerichtete Zugehörigkeits- und Rollenprüfung aus NSS 1.4.8 steht in
[`release-1.4.8.md`](release-1.4.8.md).
Die zusätzlichen Schutzregeln für Listen, reflexive Prädikate, Artikelnamen und
semantische Dubletten aus NSS 1.4.9 stehen in
[`release-1.4.9.md`](release-1.4.9.md).
Die engere Satzrollen-, Einschränkungs- und Relationsprüfung aus NSS 1.4.10 steht
in [`release-1.4.10.md`](release-1.4.10.md).
Die Abschirmung bekannter Relationen, Wirkungsrichtung und koordinierter Eigennamen
aus NSS 1.4.12 steht in [`release-1.4.12.md`](release-1.4.12.md).
Die erhaltenen Einschränkungen, aktiven Entstehungsursachen und Bereichssperren aus
NSS 1.4.13 stehen in [`release-1.4.13.md`](release-1.4.13.md).
Die vollständige Einschränkungs-, Genitivobjekt- und Belegprüfung aus NSS 1.4.14
steht in [`release-1.4.14.md`](release-1.4.14.md).
Die vervollständigten Entstehungslisten, der Abschnittskontext und die robuste
Ollama-Wiederholung aus NSS 1.4.15 stehen in
[`release-1.4.15.md`](release-1.4.15.md).
Die sichere Wiederverwendung, getrennte `--force`-Versuche und Abdeckungsprüfung
aus NSS 1.4.16 stehen in [`release-1.4.16.md`](release-1.4.16.md).
Die frühzeitige Wiederverwendung kanonischer Begriffe sowie die getrennten
Strahlungs- und Streurelationen aus NSS 1.4.17 sowie ihre verschärfte
Richtungsprüfung aus 1.4.18 stehen in [`release-1.4.18.md`](release-1.4.18.md).
Relativsatz-Passiv, genaue Einflussrollen, Eintrittsverben und die zusätzlichen
Relationsabbildungen aus 1.4.19 stehen in
[`release-1.4.19.md`](release-1.4.19.md).
Die rollenbasierte Nachextraktion aus 1.4.20 ist in
[`release-1.4.20.md`](release-1.4.20.md) beschrieben.
Die Begrenzung der Rollen-Nachläufe und die Bereinigung gemeinsamer Listenpräfixe
aus 1.4.21 stehen in [`release-1.4.21.md`](release-1.4.21.md).
Die zusammenhängenden Quellphrasen, zusätzliche Knotengrammatik und stabile
Listenfreigabe aus 1.4.22 stehen in
[`release-1.4.22.md`](release-1.4.22.md).
Klammerphrasen, Relationsabbildungen und die zusätzlichen sicheren Freigaben aus
1.4.26 stehen in [`release-1.4.26.md`](release-1.4.26.md).

Antwort aus vorhandenem Wissen:

```powershell
.\scripts\ask.ps1 "Was ist Feuer?" --depth 2 --limit 12
```

MCP-Server beziehungsweise Visualizer starten:

```powershell
.\scripts\start-mcp.ps1
.\scripts\start-visualizer.ps1
```

Der Visualizer ist normalerweise unter `http://127.0.0.1:8765` erreichbar. Bei
einem Portkonflikt verwendet er automatisch den nächsten freien Port; die genaue
Adresse steht in der Terminalausgabe. Eine bereits laufende passende Instanz wird
wiederverwendet. MCP
kommuniziert über STDIO und wird gewöhnlich durch den verbundenen Client gestartet.

## Hilfe anzeigen

```powershell
.\build\Release\nss.exe --help
python .\tools\nss_ingest.py text --help
python .\tools\nss_answer.py --help
python .\tools\nss_benchmark.py --help
```

Für Architektur und Sicherheitsgrenzen siehe [architecture-1.0.md](architecture-1.0.md),
für Protokollfelder [api-1.0.md](api-1.0.md).

## Anzahl, Umfang und Bedingungen bearbeiten

`review decide --action edit --qualifiers` nimmt ein JSON-Objekt mit `count`,
`degree`, `condition`, `frequency`, `subject_quantifier` und/oder
`object_quantifier` an. Beispiel für eine belegte Aussage über viele Wüstensande:

```powershell
.\scripts\analyze.ps1 review decide <job-id> <item-id> --action edit `
  --subject-name Wüstensande --relation BESITZT `
  --object-name 'recht gleichmäßige Körnung' --qualifiers '{"subject_quantifier":"many"}'
```

Die bearbeitete Aussage lautet dann:

```text
Wüstensande --BESITZT--> recht gleichmäßige Körnung
Aussageeigenschaften: Umfang Subjekt: viele
```

Es wird kein Knoten „Viele Wüstensande“ benötigt. Die Bearbeitung ersetzt die
Quellenprüfung und den abschließenden Audit nicht. Alle Werte, weitere Aufrufe und
Migrationshinweise stehen unter [Aussageeigenschaften](qualified-claims.md).
