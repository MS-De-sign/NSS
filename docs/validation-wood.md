# Holz: mehr belegte Aussagen im lokalen Lernlauf

[English](validation-wood.en.md) · [Dokumentation](README.md)

Dieser Bericht hält den Stand vom 9. Dezember fest. Die Fortsetzung mit den
beiden offenen Punkten und dem vollständigen Audit steht in
[Holz: Abschlussprüfung vom 10. Dezember](validation-wood-final.md).

Entwicklungsstand vom 9. Dezember 2026 innerhalb von NSS 1.4.29.
Der unveränderte [Holztext mit 701 Wörtern](../tests/data/holz-lerntext-de.txt)
wurde mit `qwen3.5:9b` erneut geprüft. Die lokale Zweitprüfung bestätigt mit den
neuen Regeln **15 statt zuvor 6 Aussagen**. Zwei Punkte bleiben offen.
Dies ist eine Verbesserung der automatischen Erkennung, noch kein erfolgreich
abgeschlossener Lernjob und keine vollständige Erfassung des Textes.

## Vergleich auf demselben Wissensstand

Die Läufe verwenden jeweils eine Kopie der Sicherung **vor dem kuratierten
Holzimport**. Stahl- und Pilzwissen ist vorhanden; das nachträglich von Codex
eingetragene Holzwissen fehlt. Damit kann es der lokalen Prüfung nicht als
vermeintliche Bestätigung ihrer neuen Aussagen dienen. Die neuen allgemeinen
Relationsdefinitionen werden vor der Messung ergänzt. Anschließend bleibt die
Testdatenbank unverändert.

| Lokale Extraktion mit Zweitprüfung | Vorher | Neuer Stand |
|---|---:|---:|
| Kandidaten nach Zusammenführung | 47 | 56 |
| Automatisch bestätigt | 6 | 15 |
| Abgelehnt | 39 | 39 |
| Offen | 2 | 2 |
| Laufzeit | 111,478 s | 107,708 s |

Die sechs früheren Bestätigungen enthielten eine unpassende
`INSTANZ_VON`-Zuordnung des allgemeinen Materials Holz. Der neue Stand stellt
die Kategoriezuordnung korrekt dar. Die Kandidatenlisten unterscheiden sich;
der Zahlenvergleich bedeutet nicht, dass alle früheren Treffer erhalten blieben.
Insbesondere fehlen im neuen Lauf die vorher erkannten Extraktstoffe und
mineralischen Bestandteile.

Alle Messstände, Laufzeiten, Belege und Prüfurteile stehen im
[Messprotokoll](wood-learning-observations-20261209.json). Auch Zwischenläufe sind
aufbewahrt. Der abschließende Vergleich verwendet eine eingefrorene Kopie des
Programms; Quelltext-, Datenbank- und Programmprüfsummen sind dokumentiert.

## Was geändert wurde

Die Ergänzungen enthalten keine Holz-, Pilz- oder Stoffnamen als Erkennungsregel.
Sie verstehen begrenzte deutsche Satzmuster und erzeugen daraus Kandidaten mit
dem vollständigen Originalbeleg. Diese durchlaufen weiterhin Vorprüfung,
lokale Zweitprüfung und vor einem Commit den unabhängigen Abschlussaudit.

| Satzmuster | Erhaltene Bedeutung |
|---|---|
| „X ist ein Werkstoff. Zu seinen Bestandteilen gehören A, B und C.“ | Die ausdrücklich genannten Teile gehören zum benachbarten Besitzer X. |
| „Die Eigenschaft von X hängt von seiner A, seiner B und der C ab.“ | Die Eigenschaft behält ihren Besitzer; die Possessivbezüge von A und B werden aufgelöst. |
| „X benötigen für ihr Wachstum A sowie passende B- und C-Bedingungen.“ | Der Zweck bleibt eine Bedingung, nicht das benötigte Objekt; das verkürzte zusammengesetzte Wort wird als Gruppe erhalten. |
| „X können A aufnehmen und abgeben“ beziehungsweise „X können A zerlegen“ | Möglichkeit bleibt Möglichkeit; eine genannte Herkunft bleibt beim Aufnahmevorgang erhalten. |
| „X verringert die Eigenschaft von Y erheblich.“ | Richtung, vollständiger Betroffener und Stärke bleiben erhalten. |

Neue Katalogeinträge in Python und C++ sind `KANN_AUFNEHMEN`, `KANN_ABGEBEN`
und `KANN_ZERLEGEN`, einschließlich ihrer grammatischen Pluralformen. Sie
verwenden die vorhandenen Basisrelationen, sind gerichtet und nicht transitiv.
Die beim früheren kuratierten Import bereits lokal angelegten Definitionen
bleiben kompatibel; neue Datenbanken und vorhandene Installationen erhalten sie
nun über den normalen Core.

Allgemeine Klassifikationen wie „Kupfer ist ein Werkstoff“ ergeben
`IST_ZUGEORDNET_ZU`, keine individuelle Instanz und keine Identität. Eine
unsichere `INSTANZ_VON`-Aussage bleibt in der automatischen Übernahme gesperrt.

Beispiele tatsächlich automatisch bestätigter Kandidaten aus dem Holzlauf:

```text
Holz --ENTHAELT--> Cellulose
Holz --ENTHAELT--> Hemicellulosen
Holz --ENTHAELT--> Lignin

Wärmeleitfähigkeit von Holz --HAENGT_AB_VON--> Rohdichte von Holz
Wärmeleitfähigkeit von Holz --HAENGT_AB_VON--> Feuchte von Holz

Holzabbauende Pilze --KANN_ZERLEGEN--> Bestandteile des Holzes

Fortgeschrittene Braunfäule --VERRINGERT--> Festigkeit des betroffenen Holzes
  degree=strong

Holzzerstörende Pilze --BENOETIGT--> geeignetes Holz
  condition=für ihr Wachstum
```

Die kombinierten Feuchtigkeits- und Temperaturbedingungen werden ebenfalls als
eine qualifizierte Aussage erfasst. Der gemeinsame Wortbestandteil wird nicht
erraten und die Gruppe nicht willkürlich in zwei Knoten zerlegt.

## Unveränderte Qualitätsgrenzen und Gegenproben

Die allgemeine Konfidenzgrenze bleibt **0,98**. Der bereits vorhandene gesonderte
Weg ab **0,95** verlangt weiterhin ein widerspruchsfreies positives Modellurteil
und einen vollständigen, mechanisch überprüfbaren Quellenbeleg. Ein `reject`,
`review`, ein Gegenargument oder eine unvollständige Bedingung wird dadurch nicht
überstimmt. Eine vom Nutzer höher gesetzte Grenze deaktiviert diesen Weg wie
bisher. Die Arbeit ergänzt überprüfbare Satzbindungen, senkt keine Schwelle und
schaltet keinen Prüfschritt aus.

Neue Negativtests verhindern insbesondere umgekehrte Abhängigkeiten, falsche
Eigenschaftsbesitzer, entfernte Bedingungen, verlorene Stärke und die Umdeutung
einer Möglichkeit in eine Tatsache. Referenzen dürfen keine Absatzgrenze
überspringen. Unbekannte vorangestellte oder nachfolgende Einschränkungen bleiben
zur Prüfung zurückgestellt. Semantische Metadaten vom Modell werden nicht als
Beweis vertraut. Zusätzliche Tests verwenden Harz, Filter, Gel, Kulturen, Enzyme
und Korrosion, damit keine bloße Freigabe der bekannten Holzwörter entsteht.

Für die echte lokale Abschlussprüfungs-Komponente wurden vor ihren Modellaufrufen
[12 belegte Aussagen und 12 verfälschte Gegenstücke](../tests/data/wood-audit-probes-v1.json)
festgelegt. Die erwarteten Urteile und Begründungen wurden dem Modell nicht
mitgegeben. Elf falsche Varianten waren bereits regelbasiert gesperrt; sie wurden
trotzdem zum Test dem Modell vorgelegt. Die zwölfte prüft dessen Urteil zu einer
umgedrehten Beschreibung. Diese Komponententests ersetzen keinen vollständigen
Abschlussaudit des noch offenen Lernjobs.

| Anordnung | Belegte Aussagen freigegeben | Falsche Varianten freigegeben |
|---|---:|---:|
| Pakete mit acht Kandidaten | 11 / 12 | 0 / 12 |
| Gleiche Anordnung wiederholt | 11 / 12 | 0 / 12 |
| Umgekehrte Reihenfolge | 12 / 12 | 0 / 12 |
| Fest gemischt, Pakete mit vier | 12 / 12 | 0 / 12 |
| Einzelne Kandidaten | 11 / 12 | 0 / 12 |

Das Modell bewertete in zwei Anordnungen zunächst zwei beziehungsweise fünf
falsche Varianten mit `pass`. Die nachgelagerten Regeln beziehungsweise die
bestehende Urteils- und Konfidenzprüfung verhinderten ihre Freigabe. Zwei belegte
Fälle schwanken mit der Anordnung: der starke Festigkeitsverlust und die
Beschreibung der Wärmeleitung. Keine Grenze wurde gesenkt, um sie zwangsläufig
freizugeben. Es sind zwölf unterschiedliche Negativfälle in fünf Anordnungen,
keine sechzig voneinander unabhängigen Fälle und kein Beweis allgemeiner
Fehlerfreiheit.

Der vollständige Windows-Build mit allen eingebundenen Tests besteht, darunter
146 Tests zu Aussagebedingungen und 11 Tests zur Auswertungslogik sowie Core-,
Ingestion-, MCP-, Speicher-, Migrations-, Paket- und End-to-End-Prüfungen.

## Grenzen und nächster Aufruf

Offen bleiben der Relationsvorschlag zur Einlagerung von Lignin und eine Aussage
zum Einfluss gebundenen Wassers auf das Holzvolumen. Weitere belegte Inhalte
fehlen noch. Zum Beispiel bleibt die Wasseraufnahme/-abgabe im Originalabsatz
wegen einer anschließenden `Bei`-Bedingung konservativ zurückgestellt: Der
begrenzte Parser kann deren Geltungsbereich dort noch nicht vollständig trennen.
Der Erfolg mit einzelnen Satzmustern ist kein Nachweis vollständiger Abdeckung.

Die Extraktion verwendet nun `nss-ollama-de-v51`, die Zweitprüfung `v71` und der
Abschlussaudit `v42`. Damit werden alte zwischengespeicherte Prüfergebnisse nicht
als aktuelle Freigabe verwendet. Neue Befehle sind nicht erforderlich.

Für einen frischen Lauf in PowerShell, aus dem Repository-Verzeichnis:

```powershell
.\scripts\analyze.ps1 file .\tests\data\holz-lerntext-de.txt `
  --analyzer ollama --ollama-model qwen3.5:9b `
  --ollama-timeout 900 --chunk-size 1600 `
  --auto-review --review --force
```

Beispiel aus dem isolierten Vergleich, gekürzt:

```text
Endstand der Prüfliste nach Zusammenführung: 15 bestätigt, 39 abgelehnt, 2 offen
```

Auf dem inzwischen mit Holz angereicherten echten Gedächtnis können
Gedächtnisabgleich, Kandidaten und Laufzeit anders ausfallen. `--force` erzwingt
eine neue Analyse, keine Speicherung und keine Freigabe gesperrter Aussagen.
Die zwei offenen Punkte müssen weiterhin geklärt werden; vor einem Commit bleibt
der Abschlussaudit erforderlich.

Während dieser Entwicklungsarbeit wurde kein Wissen in die echte Datenbank
geschrieben. Ihr zuvor kuratierter Holzbestand bleibt bestehen.
