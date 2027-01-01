# Vom ersten Start zum gespeicherten Wissen

[NSS 1.4.29](../README.md#deutsch) · [English](getting-started.en.md) · [Befehle und Optionen](manual.md)

Am Ende kannst du erklären, woher NSS eine Antwort hat. Wähle nach der Einrichtung einen der drei Wege. Jeder lässt sich mit einer eigenen leeren Datenbank ausprobieren.

- [A · Zwei Sätze mit Ollama lernen](#a) führt durch Vorschau, Prüfung, Speichern und Abruf.
- [B · Das Netz aus der Startseite öffnen](#b) lädt 57 Knoten und 73 Verbindungen ohne Modell.
- [C · Verbindungen von Hand setzen](#c) zeigt, wie ein indirekter Treffer entsteht.

**Sprache wählen** · Ergänze bei Bedarf `--language german` oder `--language english`. Das gilt auch für Lernlauf, Prüfmenü und 3D-Ansicht. [Beispiele und Voreinstellungen](manual.md#language)

## 1. Installieren

**Fertiges Paket** · Entpacke die zur Plattform passende ZIP- oder tar.gz-Datei vollständig. Wechsle in das Verzeichnis mit `VERSION`, `build` und `scripts`. Der Core ist enthalten. Für Analyse, Antworten, MCP und 3D-Ansicht brauchst du Python 3 (empfohlen ab 3.11) im Suchpfad. Gehe zu Schritt 2. Nur Weg A braucht zusätzlich Ollama.

**Quellcode** · Entpacke das Quellarchiv oder klone das Repository mit einem berechtigten Konto. In einer Kopie aus einem Archiv entfällt der Git-Schritt.

~~~sh
git clone https://github.com/MS-De-sign/NSS.git
cd NSS
~~~

Nutze alle Befehle im Projektverzeichnis. SQLite ist im Quellcode enthalten. Die Beispiele benötigen keine zusätzlichen Python-Pakete.

**Windows 11 mit PowerShell** · Installiere [Python](https://www.python.org/downloads/windows/) mit `python` im PATH, [CMake](https://cmake.org/download/) ab 3.20 und [Visual Studio Build Tools](https://visualstudio.microsoft.com/visual-cpp-build-tools/) mit „Desktopentwicklung mit C++“. Öffne danach ein neues Terminal. Ohne CMake unterstützt das Skript alternativ einen vorhandenen Zig-Compiler.

~~~powershell
python --version
.\scripts\build.ps1 -Tests
.\scripts\nss.ps1 --help
~~~

**Linux** · Beispiel für Debian oder Ubuntu mit C++17-Compiler und CMake ab 3.20.

~~~sh
sudo apt install git build-essential cmake python3
sh scripts/build.sh --tests
sh scripts/nss.sh --help
~~~

~~~text
NSS - Neural Storage System 1.4.29
~~~

`--help` zeigt anschließend alle Core-Befehle. Bei einem fehlgeschlagenen Build zuerst die erste Compiler- oder Testfehlermeldung klären.

## 2. Eine getrennte Datenbank anlegen

Lege für A, B oder C jeweils einen neuen Namen fest. Wähle einen noch freien Ordner. Ein vorhandener Ordner würde frühere Daten weiterverwenden. Führe diesen Block für jeden Versuch im selben Terminal wie die folgenden Befehle aus.

**PowerShell**

~~~powershell
$work = Join-Path $PWD 'build\lesson-a'
New-Item -ItemType Directory -Path $work -ErrorAction Stop | Out-Null
$env:NSS_DB = Join-Path $work 'knowledge.db'
$env:NSS_INGEST_HOME = Join-Path $work 'ingestion'
$env:NSS_ACTIVITY_DIR = Join-Path $work 'activity'
.\scripts\nss.ps1 database stats
~~~

**Linux**

~~~sh
work="$PWD/build/lesson-a"
mkdir -p "$PWD/build"
mkdir "$work"
export NSS_DB="$work/knowledge.db"
export NSS_INGEST_HOME="$work/ingestion"
export NSS_ACTIVITY_DIR="$work/activity"
sh scripts/nss.sh database stats
~~~

~~~text
schema=2 nodes=0 edges=0 sources=0 items=0 evidence=0
~~~

Bei „bereits vorhanden“ einen neuen Namen wählen und Schritt 2 wiederholen. `database stats` öffnet die Datei und legt das Schema automatisch an. Die zweite Ausgabezeile zeigt die Größe. `NSS_DB` enthält den Dateinamen, die zwei anderen Variablen trennen Prüflisten und Aktivitätsspuren vom normalen Betrieb. Nur `NSS_DB` zu setzen trennt die Prüflisten nicht. Das Testverzeichnis unter `build` kann beim Aufräumen verloren gehen. Nutze für dauerhaftes Wissen einen gesicherten Ordner außerhalb des Projekts.

<a id="a"></a>

## A · Einen vollständigen Text mit Ollama lernen

### A1. Modell bereitstellen

Installiere Ollama für [Windows](https://ollama.com/download/windows) oder [Linux](https://docs.ollama.com/linux). In beiden Terminals gelten dieselben Ollama-Befehle.

~~~sh
ollama pull qwen3.5:9b
ollama list
~~~

`ollama list` sollte [qwen3.5:9b](https://ollama.com/library/qwen3.5:9b) anzeigen. Falls der Dienst noch nicht läuft, starte `ollama serve` in einem zweiten Terminal. Das Modell ist ein getestetes Beispiel. Laufzeit und Qualität hängen von Modell und Rechner ab.

### A2. Kandidaten extrahieren und gegenlesen lassen

Die [Beispieldatei](examples/learn.txt) enthält „Feuer erzeugt Wärme. Feuer erzeugt Licht.“ Später kannst du den Pfad durch eine eigene UTF-8-Textdatei ersetzen. Bewahre die Originaldatei unter demselben Pfad unverändert bis zur Abschlussprüfung auf.

~~~powershell
.\scripts\analyze.ps1 file .\docs\examples\learn.txt --analyzer ollama --ollama-model qwen3.5:9b --ollama-timeout 900 --chunk-size 1600 --auto-review --review
~~~

~~~sh
sh scripts/analyze.sh file docs/examples/learn.txt --analyzer ollama --ollama-model qwen3.5:9b --ollama-timeout 900 --chunk-size 1600 --auto-review --review
~~~

NSS zerlegt lange Texte in Abschnitte. Pro Anfrage darf das lokale Modell hier bis zu 900 Sekunden antworten. Technische Prüfungen, vorhandenes Wissen und eine zweite Modellprüfung helfen beim Sortieren. Vorwissen kann passende Knoten liefern. Der Beleg muss im Text stehen. Der folgende Ausschnitt stammt aus dem Testlauf. Die Zahlen können abweichen.

~~~text
NSS-Ingestion review_required: 2 Kandidaten nicht gespeichert; Prüfung erforderlich
  Endstand der Prüfliste nach Zusammenführung: 2 bestätigt, 0 abgelehnt, 0 offen
  Gedächtnisabgleich: 2 neu
~~~

`0 offen` heißt, dass alle Kandidaten eine Entscheidung haben. Die Aussagen stehen weiterhin nur auf der Prüfliste. Die Job-ID ist der Teil vor `.review.json` in der Ausgabe. Mit `review list` findest du sie wieder.

### A3. Entscheidungen ansehen

Ersetze in der Zuweisung den Beispielwert durch deine eigene Job-ID. Nutze in den folgenden Blöcken jeweils nur die Befehle für deine Plattform.

~~~powershell
.\scripts\analyze.ps1 review list
$job = 'fb1fdc07d8c7fe3e4a99'
.\scripts\analyze.ps1 review show $job
~~~

~~~sh
sh scripts/analyze.sh review list
job=fb1fdc07d8c7fe3e4a99
sh scripts/analyze.sh review show "$job"
~~~

~~~text
Review fb1fdc07d8c7fe3e4a99: 0 offen / 2 gesamt
  c0001-auto-accepted-0001  accept  Feuer --ERZEUGT--> Wärme
  c0001-auto-accepted-0002  accept  Feuer --ERZEUGT--> Licht
~~~

Offene oder zweifelhafte Punkte? Nutze `.\scripts\analyze.ps1 review interactive $job` bzw. `sh scripts/analyze.sh review interactive "$job"`. Vergleiche Subjekt, Richtung, Verneinung und Einschränkungen mit dem Satz. Aus „kann erzeugen“ darf kein sicheres „erzeugt“ werden. Bei fehlendem Beleg ablehnen, bei Unklarheit offen lassen. Im Menü kannst du auch speichern. Für diesen Ablauf beendest du es nach der Prüfung ohne Speicherung.

### A4. Abschlussprüfung ausführen

Sobald nichts mehr offen ist, prüfe die akzeptierten Aussagen gegen den Originaltext.

~~~powershell
.\scripts\analyze.ps1 review audit $job --ollama-model qwen3.5:9b --ollama-timeout 900
(.\scripts\analyze.ps1 review show $job --json | ConvertFrom-Json).review | Select-Object pending_count, quality_audit_status, quality_audit_current
~~~

~~~sh
sh scripts/analyze.sh review audit "$job" --ollama-model qwen3.5:9b --ollama-timeout 900
sh scripts/analyze.sh review show "$job" --json
~~~

~~~text
Abschlussprüfung fb1fdc07d8c7fe3e4a99: 2 unauffällig, 0 wieder geöffnet
  Abschlussprüfung bestanden; atomarer Commit ist freigegeben.
~~~

**Nur weitergehen**, wenn du mit den Aussagen einverstanden bist und `pending_count = 0`, `quality_audit_status = passed` und `quality_audit_current = true` gelten. Wurde etwas wieder geöffnet, kehre zu A3 zurück. Eine Änderung macht die alte Freigabe ungültig. Auch eine bestandene Prüfung garantiert keine sachliche Wahrheit.

### A5. In die Datenbank schreiben

`0.85` ist die für dieses Beispiel gewählte Quellenzuverlässigkeit. Bewerte bei echten Texten Herkunft und Qualität der Quelle separat. NSS übernimmt die freigegebenen Aussagen gemeinsam in einer Transaktion.

~~~powershell
.\scripts\analyze.ps1 review commit $job --source-reliability 0.85
.\scripts\nss.ps1 database stats
.\scripts\ask.ps1 "Was erzeugt Feuer?"
~~~

~~~sh
sh scripts/analyze.sh review commit "$job" --source-reliability 0.85
sh scripts/nss.sh database stats
sh scripts/ask.sh "Was erzeugt Feuer?"
~~~

~~~text
Gespeichert: 2 freigegebene Aussagen.
schema=2 nodes=3 edges=2 sources=1 items=1 evidence=2
NSS kennt zu „Feuer“ 2 direkte gespeicherte Beziehungen und 0 indirekte Assoziationen.
Direkte Aussagen:
- Feuer erzeugt Wärme. (Confidence 0.639, Score 0.279)
- Feuer erzeugt Licht. (Confidence 0.639, Score 0.279)
~~~

NSS hat einen gemeinsamen Knoten für Feuer und zwei Ergebnisse gespeichert. `ask` formuliert die Antwort aus dem Graphen. `evidence explain 1` erklärt die Bewertung der ersten Kante in dieser frischen Datenbank. Die Zahl ist eine Kanten-ID. Mehr zu diesen Werten in der [Befehlsreferenz](manual.md).

### A6. Sicherung und Rücknahme testen

Die folgenden Befehle erstellen eine Sicherung und zeigen zwei **Vorschauen**. Keine setzt Daten zurück.

~~~powershell
.\scripts\nss.ps1 database backup "$work\before.db"
.\scripts\nss.ps1 database restore "$work\before.db"
.\scripts\analyze.ps1 review rollback $job
~~~

~~~sh
sh scripts/nss.sh database backup "$work/before.db"
sh scripts/nss.sh database restore "$work/before.db"
sh scripts/analyze.sh review rollback "$job"
~~~

Der Testlauf meldete 2 Belege, 2 neue Kanten und 3 neue Knoten für die Rücknahme. Prüfe jede Vorschau. `review rollback JOB --commit` nimmt den gespeicherten Auftrag zurück, soweit sicher möglich. `database restore PFAD --commit` ersetzt die gesamte aktive Datenbank mit der Sicherung. Sichere Originaltexte und Prüflisten bei Bedarf separat.

<a id="b"></a>

## B · Das Beispielnetz aus der Startseite

Wiederhole Schritt 2 mit `lesson-b`. Der [Lernplan](examples/network.json) ist ein didaktisches Modell zum Ausprobieren. Seine Aussagen sind vereinfacht und stammen aus einer einzigen Beispielquelle. Der Inhaltshash ist SHA-256 über die UTF-8-Darstellung von `claims` mit sortierten Objektschlüsseln, ohne zusätzliche Leerzeichen und mit unveränderten Umlauten.

~~~powershell
.\scripts\nss.ps1 learn batch .\docs\examples\network.json
.\scripts\nss.ps1 learn batch .\docs\examples\network.json --commit
.\scripts\nss.ps1 node resolve Wärme
.\scripts\start-visualizer.ps1
~~~

~~~sh
sh scripts/nss.sh learn batch docs/examples/network.json
sh scripts/nss.sh learn batch docs/examples/network.json --commit
sh scripts/nss.sh node resolve Wärme
sh scripts/start-visualizer.sh
~~~

~~~text
learn batch preview: claims=73 new_nodes=57 new_edges=73 new_evidence=73 strengthened=0 weakened=0 unchanged=0
~~~

Die erste Zeile gehört zur Vorschau. Nach dem Import öffnet der Starter die lokale Adresse, üblicherweise `http://127.0.0.1:8765/`. Klicke auf Wärme, drehe die Ansicht durch Ziehen und zoome mit dem Mausrad. Blende links alle Bereiche aus und wähle gezielt einzelne aus.

![Wärme im Beispielnetz](assets/nss-visualizer.png)

**Live testen** · Lass den Server laufen. Öffne im Projektverzeichnis ein zweites Terminal und setze dort die drei Variablen aus Schritt 2 auf dieselben Pfade für `lesson-b`. Überspringe das Erstellen des Ordners. Wähle im Browser „Live“ und führe `.\scripts\ask.ps1 Wärme` bzw. `sh scripts/ask.sh Wärme` aus. „Letzte Anfrage“ spielt die Spur erneut ab. Ein einfacher `recall` ohne Spur reicht dafür nicht. Beenden mit Strg+C im Serverterminal.

<a id="c"></a>

## C · Drei Knoten und zwei Verbindungen

Wiederhole Schritt 2 mit `lesson-c`. Kontrolliere die ausgegebenen IDs vor dem Anlegen der Kanten. In einer leeren Datenbank heißen die drei Knoten 1, 2 und 3.

~~~powershell
.\scripts\nss.ps1 node get-or-create concept Feuer
.\scripts\nss.ps1 node get-or-create concept Wärme
.\scripts\nss.ps1 node get-or-create concept Heizung
.\scripts\nss.ps1 node get-or-create concept "  WÄRME  "
.\scripts\nss.ps1 link create 1 2 ERZEUGT --weight 0.8 --confidence 1
.\scripts\nss.ps1 link create 3 2 LIEFERT --weight 0.7 --confidence 1
.\scripts\nss.ps1 recall 1 --depth 2
.\scripts\nss.ps1 activate 1 --depth 2 --direction out
~~~

~~~sh
sh scripts/nss.sh node get-or-create concept Feuer
sh scripts/nss.sh node get-or-create concept Wärme
sh scripts/nss.sh node get-or-create concept Heizung
sh scripts/nss.sh node get-or-create concept "  WÄRME  "
sh scripts/nss.sh link create 1 2 ERZEUGT --weight 0.8 --confidence 1
sh scripts/nss.sh link create 3 2 LIEFERT --weight 0.7 --confidence 1
sh scripts/nss.sh recall 1 --depth 2
sh scripts/nss.sh activate 1 --depth 2 --direction out
~~~

~~~text
node 2 [concept] Wärme
2  concept  Wärme    ->ERZEUGT  …  score=0.8    depth=1
3  concept  Heizung  <-LIEFERT  …  score=0.476  depth=2
~~~

Auszüge aus dem vierten Aufruf und `recall`. Der vierte Aufruf verwendet Knoten 2 erneut. Der zweite Treffer folgt der eingehenden Kante zurück zur Heizung. Sein Wert ist `0.8 × 1 × 0.7 × 1 × 0.85 = 0.476`. `activate --direction out` folgt nur ausgehenden gerichteten Kanten und erreicht in diesem Beispiel allein Wärme. Ein handgesetzter Link hat noch keine Quellenbelege.

## Wenn etwas anders aussieht

| Beobachtung | Ursache und nächster Schritt |
|---|---|
| Keine Treffer | `database stats` und `node resolve` prüfen. Haben beide Terminals dasselbe `NSS_DB`? |
| Ein Umlaut sieht falsch aus | Erst die UTF-8-Ausgabe mit dem NSS-Starter prüfen. Vor einer tatsächlichen Reparatur `node repair list` und eine Sicherung verwenden. |
| Ollama antwortet nicht | `ollama list`, Server und Modellnamen prüfen. Bei Zeitüberschreitung kleinere Abschnitte versuchen. Die Laufzeit gilt pro Anfrage. |
| Prüfliste sofort wieder da | NSS kann gleiche Aufträge wiederverwenden. `recheck` prüft vorhandene Kandidaten. `--review --force` startet bei bestehender Prüfliste einen separaten Versuch. |
| Keine Freigabe trotz null offener Punkte | Akzeptierte Aussagen, unveränderte Quelle und aktuelle Abschlussprüfung kontrollieren. Keine Aussagen allein für die Freigabe bestätigen. |
| Live bleibt leer | Prüfe `NSS_ACTIVITY_DIR`, die aktive Datenbank und den tatsächlich ausgegebenen Port. Löse eine neue `ask`-Anfrage aus. |

Weitere Details findest du im [Handbuch](manual.md) und im [Dokumentationsverzeichnis](README.md).
