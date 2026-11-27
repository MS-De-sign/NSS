# Installation und erste Schritte mit NSS 1.4.28

Diese Anleitung baut NSS, legt ein kleines getrenntes Wissensnetz an, fragt es
ab und startet den Visualizer. Die Beispiele verwenden eine eigene Testdatenbank,
damit eine vorhandene `knowledge.db` nicht verändert wird.

## Voraussetzungen

- CMake 3.20 oder neuer
- C++17-kompatibler Compiler
- Python 3
- Git

Für die neue lokale Analyse freier Texte werden zusätzlich Ollama und ein lokal
installiertes Modell benötigt. Der Core und der einfache Regel-Analyzer funktionieren
weiterhin ohne Ollama.

SQLite wird aus `third_party/sqlite` mitgebaut und muss nicht separat installiert
werden. Für Core und Visualizer sind keine npm-Pakete erforderlich.

## Repository beziehen und bauen

```bash
git clone https://github.com/MS-De-sign/NSS.git
cd NSS
```

Windows PowerShell:

```powershell
.\scripts\build.ps1 -Tests
```

Linux:

```bash
sh scripts/build.sh --tests
```

Am Ende eines erfolgreichen Windows-Builds erscheint beispielsweise:

```text
All NSS tests passed.
NSS 1.4.28 release end-to-end test passed.
NSS core built: ...\build\Release\nss.exe
```

## Eine getrennte Beispieldatenbank verwenden

Windows:

```powershell
$env:NSS_DB = Join-Path $PWD 'build\erste-schritte.db'
```

Linux:

```bash
export NSS_DB="$PWD/build/erste-schritte.db"
```

Die Starter verwenden nun diesen Pfad statt der normalen Benutzerdatenbank.

Der Windows-Starter stellt PowerShell automatisch auf UTF-8. Anzeigenamen wie
`Wärme`, `höchste Dichte` oder `Kühlmedium` benötigen daher kein vorheriges
`chcp` und werden unverändert aus der Datenbank ausgegeben.

## Nodes und Beziehungen anlegen

```powershell
.\scripts\nss.ps1 node get-or-create concept Feuer
.\scripts\nss.ps1 node get-or-create concept "Wärme"
.\scripts\nss.ps1 node get-or-create concept Heizung
.\scripts\nss.ps1 link create 1 2 ERZEUGT --weight 1 --confidence 0.9
.\scripts\nss.ps1 link create 3 2 ERZEUGT --weight 0.8 --confidence 0.95
```

Beispielausgabe, gekürzt:

```text
node 1 [concept] Feuer
node 2 [concept] Wärme
node 3 [concept] Heizung
created edge 1: 1 -[ERZEUGT]-> 2 weight=1 confidence=0.9
created edge 2: 3 -[ERZEUGT]-> 2 weight=0.8 confidence=0.95
```

Ein erneuter Aufruf mit ` feuer ` oder `FEUER` liefert wieder Node 1. Der zuerst
gespeicherte Anzeigename `Feuer` bleibt erhalten.

## Wissen abrufen

Direkte und indirekte Nachbarn:

```powershell
.\scripts\nss.ps1 recall 1 --depth 2
```

Beispielausgabe:

```text
2  concept  Wärme    ->ERZEUGT  score=0.9     depth=1
3  concept  Heizung  <-ERZEUGT  score=0.5814  depth=2
```

Der zweite Score entsteht aus `0.9 × 0.8 × 0.95 × 0.85`. Der Pfad macht die
Assoziation sichtbar, speichert aber niemals `Feuer IST Heizung`.

Budgetierte Aktivierung:

```powershell
.\scripts\nss.ps1 activate 1 --depth 2 --budget 100 --limit 10
```

## Text analysieren und manuell zum Lernen freigeben

```powershell
.\scripts\analyze.ps1 text "Feuer erzeugt Licht. Feuer benötigt Sauerstoff."
```

Die erste Ausführung ist schreibgeschützt. Eine gekürzte Vorschau sieht so aus:

```text
committed: false
claims: 2
Feuer --ERZEUGT--> Licht
Feuer --BENÖTIGT--> Sauerstoff
```

Für einen bewusst beaufsichtigten Import wird stattdessen ein fortsetzbarer
Prüfauftrag angelegt:

```powershell
.\scripts\analyze.ps1 text "Feuer erzeugt Licht. Feuer benötigt Sauerstoff." --review
.\scripts\analyze.ps1 review
```

Das Menü zeigt jede Aussage einzeln. `Erlauben` übernimmt sie in den späteren
Lernbatch, `Bearbeiten` korrigiert Felder, `Ablehnen` hält sie nur im Prüfprotokoll,
und `Später` lässt sie offen. Entscheidungen bleiben nach dem Beenden erhalten.
Erst die abschließende Frage `Jetzt atomar lernen?` kann die Wissensdatenbank ändern.

Ohne weitere Auswahl verwendet der Befehl den mitgelieferten Analyzer, der
absichtlich nur einfache Satzmuster versteht. Der direkte `--commit`-Weg bleibt für
kompatible Automationen erhalten, ist aber nicht der empfohlene menschliche Ablauf.

### Vollständige Texte mit Ollama analysieren

Nach der Installation von Ollama wird das empfohlene lokale Modell einmalig geladen:

```powershell
ollama pull qwen3.5:9b
```

Nun kann eine vollständige `.txt`-Datei automatisch in Abschnitte geteilt und
analysiert werden:

```powershell
.\scripts\analyze.ps1 file .\wissen.txt --analyzer ollama --review
```

Bei vielen Kandidaten kann die lokale automatische Vorprüfung die eindeutigen Fälle
vorab entscheiden:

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
Lokale Auto-Prüfung: 8 bestätigt, 2 abgelehnt, 2 offen
Gedächtnisabgleich: 4 neu, 3 bestätigt Vorwissen, 1 an Vorwissen angebunden
Laufzeit gesamt: 00:14:37.482 (877.482 Sekunden)
```

Nur die offenen Fälle müssen im folgenden Menü noch entschieden werden. Auch dieser
Aufruf speichert erst beim später bestätigten Review-Abschluss Wissen.

Wenn NSS-Prüfregeln aktualisiert wurden, muss die langsame Extraktion nicht erneut
laufen. Die Kennung steht am Ende der vorherigen Ausgabe hinter `Prüfliste`:

```powershell
.\scripts\analyze.ps1 review recheck <job-id> `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900
```

Dieser Befehl erzeugt eine neue Prüfliste, meldet `Erneute Extraktionen: 0` und
lässt die ursprüngliche Liste unverändert.

Viele gleichartige neue Relationen lassen sich vor der Einzelprüfung gesammelt
anzeigen und entscheiden:

```powershell
.\scripts\analyze.ps1 review groups <job-id>
.\scripts\analyze.ps1 review decide-group <job-id> KOOPERIERT_MIT `
  --action map --relation VERBUNDEN_MIT
```

Ohne Parameter bietet `review` den Gruppenmodus automatisch als Auswahl an.

Beispielausgabe:

```text
NSS-Ingestion review_required: 3 Kandidaten nicht gespeichert; Prüfung erforderlich
  0001: preview (3 Aussagen)
    Feuer --ERZEUGT--> Wärme
    Heizung --ERZEUGT--> Wärme
    Feuer --BENOETIGT--> Sauerstoff
  Prüfliste: ...\ingestion\<job-id>.review.json
```

Auch diese Ausführung verändert die Wissensdatenbank nicht. Anschließend wird der
Auftrag im Auswahlmenü geprüft:

```powershell
.\scripts\analyze.ps1 review
```

Beispielausgabe, gekürzt:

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

Der Review verlangt kein allgemeines Fachurteil. Prüfe nur, ob der zitierte Satz das
Tripel ausdrücklich stützt. Bei Unsicherheit wird der Kandidat nicht gelernt. Eine
Freigabe bleibt Evidenz der angegebenen Quelle und wird nicht zu einer absoluten
Wahrheit erklärt.

Die Quellenzuverlässigkeit stammt vom Benutzer beziehungsweise vom Importprozess,
nicht vom Sprachmodell. Sie wird beim abschließenden Lernen abgefragt. Eine
unbekannte Relation erhält zusätzliche Auswahlmöglichkeiten: vorhandener Relation
zuordnen, neue globale Relation erlauben, bearbeiten, ablehnen oder zurückstellen.

Für die Quellenzuverlässigkeit dient folgende Skala als praktische Orientierung:

| Wert | Typische Einordnung |
|---:|---|
| `1.00` | direkt geprüfte Primärquelle oder offizielle Messdaten |
| `0.90–0.95` | sehr zuverlässige wissenschaftliche oder offizielle Fachquelle |
| `0.80–0.89` | seriöse Sekundärquelle oder redigierte Enzyklopädie |
| `0.60–0.79` | plausible Quelle mit begrenzter redaktioneller Prüfung |
| `0.30–0.59` | unklare, meinungsbasierte oder schwach belegte Quelle |
| `0.00–0.29` | unzuverlässige Quelle oder reine Testdaten |

Eine Wikipedia- oder vergleichbare Enzyklopädie-Seite kann beispielsweise mit
`0.85` angesetzt werden. Die Skala bewertet die Herkunft als Ganzes, nicht die
Sicherheit einer einzelnen extrahierten Aussage. Im Terminal muss ein Dezimalpunkt
verwendet werden: `0.85`, nicht `0,85`.

Ollama läuft standardmäßig lokal unter `http://127.0.0.1:11434`. Eine gemeinsame
Verbindung zu `Wärme` erzeugt niemals eine Identität zwischen `Feuer` und `Heizung`.
Alle Optionen und Sicherheitsgrenzen stehen in
[`architecture-1.1.md`](architecture-1.1.md).

## Eine Antwort aus der Datenbank erzeugen

```powershell
.\scripts\ask.ps1 "Was ist Feuer?" --depth 2 --limit 10
```

Beispielausgabe, abhängig vom gespeicherten Wissen:

```text
Direkte Aussagen:
- Feuer ERZEUGT Wärme. Confidence: 0.900.
- Feuer ERZEUGT Licht. Confidence: ...
Indirekte Assoziationen:
- Feuer → Wärme ← Heizung. Dies ist kein direkter Fakt.
```

## Visualizer starten

Windows:

```powershell
.\scripts\start-visualizer.ps1 -Database $env:NSS_DB
```

Linux:

```bash
sh scripts/start-visualizer.sh
```

Die Oberfläche ist anschließend standardmäßig unter
`http://127.0.0.1:8765` erreichbar. Ist dieser Port durch eine andere Anwendung
belegt, wählt der Starter automatisch den nächsten freien Port und zeigt die
tatsächlich verwendete Adresse im Terminal an. Eine bereits laufende passende
Visualizer-Instanz wird wiederverwendet. Der Modus **Letzte Anfrage** zeigt die Pfade
der letzten Abfrage über MCP oder `ask.ps1`/`ask.sh`; **Live** zeigt längere
Traversierungen während der Ausführung.

## MCP starten

```powershell
.\scripts\start-mcp.ps1
```

beziehungsweise:

```bash
sh scripts/start-mcp.sh
```

MCP verwendet STDIO. Es wird deshalb gewöhnlich von einem MCP-fähigen Client
gestartet und zeigt nicht selbst eine Chat-Oberfläche.

## Nächste Schritte

- [Alle CLI-Befehle und Beispielausgaben](cli-1.0.md)
- [Lokale Ollama-Textanalyse](architecture-1.1.md)
- [Manuelle Lernprüfung](architecture-1.2.md)
- [Lokale automatische Vorprüfung](architecture-1.3.md)
- [Text-Ingestion und externe Analyzer](architecture-0.5.md)
- [MCP- und Lernprotokolle](api-1.0.md)
- [Datenbank prüfen, sichern und wiederherstellen](architecture-1.0.md)
