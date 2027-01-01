# NSS 1.4.13 – Qualifizierte Aussagen und robuste Entstehungsursachen

[English](release-1.4.13.en.md) · [Dokumentation](README.md)

NSS 1.4.13 verbessert die automatische Verarbeitung von Texten, deren Aussagen nur
für eine genauer beschriebene Teilmenge gelten. Außerdem werden ausdrückliche
Entstehungsursachen einheitlich und richtungsrichtig in den Graphen eingeordnet.

## Was sich für Benutzer ändert

Der normale Analysebefehl bleibt unverändert:

```powershell
.\scripts\analyze.ps1 file .\wissen-gebirge.txt `
  --analyzer ollama `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900 `
  --chunk-size 1600 `
  --auto-review `
  --review
```

Eine noch nicht manuell bearbeitete Prüfliste kann ohne erneute Extraktion mit den
neuen Regeln kontrolliert werden:

```powershell
.\scripts\analyze.ps1 review recheck <job-id> `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900
```

Der reale Kontrolllauf dieses Releases ergab:

```text
Re-Review <job-id>: 0 offen / 190 gesamt
  Erneute Extraktionen: 0
  Laufzeit Re-Review: 00:00:35.491 (35.491 Sekunden)
```

Die Job-ID ist nur ein lokales Beispiel. `recheck` erzeugt eine neue Prüfliste,
verändert aber weder die Ausgangsliste noch die Wissensdatenbank. Erst ein späterer,
ausdrücklicher `review commit` darf freigegebenes Wissen speichern.

## Einschränkungen bleiben Teil der Aussage

Aus diesem Beleg:

```text
In der Westwindzone haben die von Nord nach Süd verlaufenden, meeresnahen Gebirge
erhebliche Auswirkungen auf die Vegetation.
```

darf nicht die zu allgemeine Kante

```text
Gebirge --BEEINFLUSST--> Vegetation
```

entstehen. NSS erkennt nun ausgelassene restriktive Adjektive, Partizipien und
vorangestellte räumliche Geltungsbereiche. Kann das aktuelle binäre Claim-Format die
Einschränkung nicht erhalten, wird der Kandidat sicher abgelehnt.

Universelle Mengenwörter ändern dagegen nicht die Identität eines Knotens:

```text
Alle Gebirgstypen  →  Gebirgstypen
sämtliche Gebirgsformen  →  Gebirgsformen
```

Der ursprüngliche Modellwert bleibt als optionales Diagnosefeld in der Prüfliste
sichtbar.

## Entstehung wird als aktive Ursache gespeichert

Mehrere deutsche Satzformen ergeben dieselbe gerichtete Bedeutung:

```text
Deckengebirge entstehen durch starken seitlichen Schub.
→ starker seitlicher Schub --VERURSACHT--> Deckengebirge

Tektonisches Gebirge, das durch Tektonik entstanden ist.
→ Tektonik --VERURSACHT--> Tektonisches Gebirge

Durch reine Bruchtektonik entstehen folgende Formen: Blockgebirge.
→ reine Bruchtektonik --VERURSACHT--> Blockgebirge
```

Die Normalisierung wird nur ausgeführt, wenn beide Begriffe und das ausdrückliche
Entstehungsmuster im Originalbeleg gebunden sind. Ein `kann` in einem späteren Satz
schwächt die vorherige, eindeutig behauptete Ursache nicht.

## Bereiche und unklare Relationsvorschläge

`VERBREITET_IN` und `IST_VERBREITET_IN` werden auf die vorhandene kanonische
Relation `TRITT_AUF_IN` abgebildet. Ein zusammengesetzter Bereich wie
`Polarregionen bis in die Tropen` wird jedoch nicht als einzelner Ortsknoten gelernt.
Auch eine zweiteilige Angabe `von Alaska bis nach Feuerland` wird nicht als halbe
`REICHT_BIS_NACH`-Aussage gespeichert. Die zu unspezifische Relation `MACHT_ZU`
bleibt ebenfalls technisch gesperrt.

## Kürzere lokale Modellantworten

Die erste Ollama-Extraktion fordert pro Abschnitt höchstens 16 Kandidaten an und
weist das Modell ausdrücklich an, die Grenze nicht künstlich auszuschöpfen. Bei
1600 Zeichen sind es ungefähr 14 Kandidaten. Das senkt das Risiko abgeschnittener
JSON-Antworten; die automatische Teilung überlanger Antworten bleibt als zusätzliche
Sicherung erhalten.

## Ergebnis des Gebirge-Tests

Der Re-Review der vorhandenen Prüfliste entschied alle 190 Ergebnisse:

```text
10 automatisch bestätigt
180 automatisch abgelehnt
0 offen
```

Bestätigt wurden nur wörtlich und richtungsgenau belegte Aussagen. Pauschalisierte
Klima- oder Vegetationsaussagen, verlustbehaftete Bereichsangaben und ungeeignete
Relationsvorschläge blieben ausgeschlossen. Während des Tests wurde kein Wissen
gespeichert.

## Kompatibilität

- Programmversion: `1.4.13`
- Extraktionsprompt: `nss-ollama-de-v17`
- Prüfprompt: `nss-ollama-review-de-v23`
- SQLite-Schema: `1`
- Lern-, Review-, Antwort- und MCP-Protokolle: unverändert kompatibel
- bestehende PowerShell- und Linux-Starter: unverändert

Die vollständigen Regeln stehen in
[`architecture-1.4.md`](architecture-1.4.md), die Review-Felder in
[`api-1.0.md`](api-1.0.md) und die persistenten Tabellen in
[`database-schema.md`](database-schema.md).
