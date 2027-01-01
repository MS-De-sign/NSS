# Holz: fehlende Aussagen und vollständige Abschlussprüfung

[English](validation-wood-final.en.md) · [Dokumentation](README.md)

Historischer Stand vom 10. Dezember. Die [Fortsetzung vom 16. Dezember](validation-wood-audit-20261216.md)
enthält den aktuellen Audit und eine methodische Korrektur: Die unten beschriebenen
Gegenproben übermittelten Hinweise wie `good`/`bad` in ihren Kennungen. Sie waren
deshalb trotz ausgeblendeter Ergebnisfelder nicht vollständig blind.

Nachprüfung vom 10. Dezember 2026 innerhalb von NSS 1.4.29. Ausgangspunkt ist
der [vorherige Lauf mit 15 automatischen Bestätigungen und zwei offenen Punkten](validation-wood.md).
Der [Holztext mit 701 Wörtern](../tests/data/holz-lerntext-de.txt) bleibt unverändert.
Die Versuche verwenden weiterhin eine Datenbankkopie **vor dem kuratierten
Holzimport**. Bereits eingetragenes Holzwissen kann dadurch die Prüfung nicht
scheinbar bestätigen.

## Gemessenes Ergebnis

Die beiden ursprünglichen offenen Punkte sind automatisch erkannt und haben
auch den vollständigen Abschlussaudit bestanden. Der gesamte Lernjob ist jedoch
**noch nicht freigegeben**: Der Audit hat sieben andere Aussagen wieder geöffnet.

| Prüfstand | Automatisch bestätigt | Abgelehnt | Offen |
|---|---:|---:|---:|
| Vorher, 9. Dezember | 15 | 39 | 2 |
| Frische Analyse nach den Satzkorrekturen | 23 | 35 | 1 |
| Korrigierter Recheck aller vorhandenen Kandidaten | 23 | 34 | 2 |

Die frische Analyse dauerte **129,435 Sekunden**, der anschließende Recheck ohne
neue Extraktion **67,668 Sekunden**. Nach den zwei unten beschriebenen ausdrücklichen
Review-Entscheidungen standen 25 Aussagen für die Abschlussprüfung bereit.

Der vollständige Audit dauerte **25,558 Sekunden** und ergab:

```text
Geprüft: 25 Aussagen
Freigegeben: 18
Wieder geöffnet: 7
Neue Abdeckungskandidaten: 0
Status: review_required
```

Er prüfte auch sieben bislang nicht abgedeckte Quellsätze in zwei zusätzlichen
Modellaufrufen. Daraus entstanden keine neuen speicherbaren Kandidaten. Das
bedeutet nicht, dass der gesamte Text vollständig erfasst ist. Insbesondere
komplexere Stoffabbau-, Quantor- und Kontextaussagen bleiben außerhalb der
nachgewiesenen automatischen Abdeckung.

Alle Zwischenläufe, Urteile, Laufzeiten und Prüfsummen stehen im
[vollständigen Messprotokoll](wood-audit-observations-20261210.json). Der beim
Recheck gefundene Fehler und sein zwischenzeitliches Ergebnis mit 15 offenen
Einträgen sind dort ebenfalls erhalten. Es wurde kein günstiger Lauf aus
unveränderten Wiederholungen ausgewählt.

## Die ursprünglichen zwei offenen Punkte

Die Einlagerung erhält einen präzisen allgemeinen Relationstyp. Die Aussage zum
Holzvolumen behält das tatsächliche Ereignis und seinen Geltungsbereich:

```text
Lignin --WIRD_EINGELAGERT_IN--> pflanzliche Zellwände

Änderung des gebundenen Wassers --VERAENDERT--> Volumen des Holzes
  condition=unterhalb des Fasersättigungsbereichs
```

`WIRD_EINGELAGERT_IN` ist gerichtet, positiv, behauptet und nicht transitiv.
Python und C++ führen denselben Katalogeintrag. Es entsteht keine Identität und
keine automatisch abgeleitete Gegenrichtung. Beim zweiten Beispiel ist die
Änderung des Wassergehalts der beschriebene Vorgang; der Stoff allein wird nicht
an seine Stelle gesetzt.

## Zusätzlich wiedergewonnenes Wissen

Die neuen Regeln enthalten keine Freigabeliste für Holzwörter. Sie prüfen
begrenzte deutsche Satzmuster, explizite Subjekte, aufgezählte Bestandteile und
den Geltungsbereich benachbarter Sätze. Beispiele aus dem unveränderten Text:

```text
Holz --ENTHAELT--> Extraktstoffe
Holz --ENTHAELT--> mineralische Bestandteile
Holz --KANN_AUFNEHMEN--> Wasser
  condition=aus der Umgebung von Holz
Holz --KANN_ABGEBEN--> Wasser

Feuchtegleichgewicht von Holz --HAENGT_AB_VON--> relative Luftfeuchtigkeit
  condition=bei Kontakt mit Luft
Feuchtegleichgewicht von Holz --HAENGT_AB_VON--> Temperatur
  condition=bei Kontakt mit Luft

Bauteil --KANN_ABGEBEN--> Wärme
  condition=ohne selbst zu brennen
```

„Seiner Umgebung“ wird auf den ausdrücklich genannten Akteur Holz zurückgeführt.
Die beiden vollständigen Quellsätze bleiben erhalten. „Bei Kontakt mit Luft“
qualifiziert das Feuchtegleichgewicht, nicht rückwirkend die Wasseraufnahme und
-abgabe. Die letzte Aussage behauptet weder einen tatsächlichen Wärmetransport
noch, dass Bauteile grundsätzlich nicht brennen könnten.

Zweitprüfung und Abschlussaudit erhalten bei vollständig überprüfbaren Mustern
eine aus dem Originalbeleg rekonstruierte Darstellung der Satzbezüge. Sie enthält
keine früheren Urteile und kein zusätzliches Wissen. Das Modell muss sie selbst
am Beleg prüfen und darf weiterhin widersprechen. Die Tests erzwingen ausdrücklich,
dass ein ablehnendes Modellurteil durch diese Darstellung nicht überstimmt wird.

## Unveränderte Grenzen

Die allgemeine Konfidenzgrenze bleibt **0,98**. Der bereits vorhandene gesonderte
Weg ab **0,95** verlangt weiterhin ein widerspruchsfreies positives Modellurteil
und einen vollständigen überprüfbaren Quellenbeleg. Negation, vertauschte Rollen,
verlorene Bedingungen, falsche Besitzer oder eine als Tatsache dargestellte
Möglichkeit sperren die Freigabe. Unbekannte vorausgehende oder nachfolgende
Einschränkungen werden nicht abgeschnitten.

Die Temperatur ist im historischen Gedächtnis sowohl als `physical_quantity`
als auch als `concept` vorhanden. Die automatische Sperre bei dieser Mehrdeutigkeit
bleibt bestehen. Für die ausdrücklich physikalische Abhängigkeit wird im Review
der vorhandene Knoten **205, `physical_quantity`, Temperatur** gewählt. Das ist
eine dokumentierte Review-Entscheidung, keine automatische Bestätigung und kein
Zusammenführen der beiden Knoten.

Zusätzlich wurde die Wasseraufnahme ausdrücklich am vollständigen Originalbeleg
geprüft und unverändert für den Audit ausgewählt. Die lokale Zweitprüfung hatte
eine unvollständige beziehungsweise widersprüchliche Erklärung zum Besitzbezug
geliefert. Diese Erklärung bleibt im Protokoll erhalten. **Beide manuellen
Entscheidungen wurden vom abschließenden Modell nicht freigegeben** und stehen
deshalb wieder offen; es erfolgte keine Speicherung.

Aktuelle Prüfstände: Extraktion `nss-ollama-de-v54`, Zweitprüfung
`nss-ollama-review-de-v76`, Abschlussaudit `nss-quality-audit-de-v45`.
Alte Freigaben werden nicht als aktuelle Prüfung übernommen.

Auch der Recheck bewahrt jetzt den verifizierten Originaltext. Zuvor konnten
überlappende gespeicherte Ausschnitte neu zusammengesetzt werden. Das wiederholte
Sätze oder verlor Absatzgrenzen; dadurch erschienen gültige Rückverweise als
mehrdeutig und wurden unnötig wiedergewonnen. Die Korrektur nutzt für die
erneute regelbasierte Prüfung denselben Originaltext wie für die erste Prüfung.
Nur die Eingabe an das Modell wird bei großen Quellen auf vollständige passende
Originalabsätze begrenzt. Es entstehen keine neuen Nachbarschaften zwischen
getrennten Textstellen.

## Sieben weiterhin gesperrte Aussagen

| Aussage | Ergebnis des Abschlussmodells |
|---|---|
| Cellulose gehört zur Kategorie Kohlenhydrate | Positives Urteil mit 0,95; kein vollständiger passender Satznachweis für den vorhandenen gesonderten Freigabeweg. |
| Holz kann Wasser abgeben | Positives Urteil mit 0,92; unter der erforderlichen Grenze. |
| Holz enthält Cellulose | Positives Urteil mit 0,94; unter der erforderlichen Grenze. |
| Holz enthält Hemicellulosen | Positives Urteil mit 0,94; unter der erforderlichen Grenze. |
| Holz enthält Lignin | Positives Urteil mit 0,94; unter der erforderlichen Grenze. |
| Feuchtegleichgewicht von Holz hängt bei Kontakt mit Luft von Temperatur ab | Modell meldet eine fehlende Bedingung, obwohl `condition=bei Kontakt mit Luft` vorhanden ist; bleibt zur Klärung gesperrt. |
| Holz kann Wasser aus seiner Umgebung aufnehmen | Modell missversteht den aufgelösten Besitzbezug und lehnt ab; bleibt gesperrt. |

Die letzten beiden Begründungen passen nicht zu den gespeicherten Feldern und
dem Originalsatz. Trotzdem werden sie nicht per Regel in ein positives Urteil
umgewandelt. Es gab keinen erneuten identischen Audit bis zu einem zufälligen
Bestehen und keine Verringerung der Konfidenzgrenze. Ein Commit dieses Jobs wird
weiterhin durch den regulären Abschlussprüfungsstatus verhindert.

## Nachvollziehen und weiterprüfen

Die [zehn belegten Kontrollaussagen und zehn verfälschten Gegenstücke](../tests/data/wood-audit-probes-v3.json)
wurden vor den Modellaufrufen festgelegt. Erwartete Urteile und Begründungen
wurden nicht an die KI gegeben. Auch schon regelbasiert gesperrte Gegenstücke
wurden zur getrennten Messung des Modellverhaltens vorgelegt.

| Anordnung der Kontrollfälle | Belegte Aussagen freigegeben | Falsche Varianten freigegeben |
|---|---:|---:|
| Pakete mit acht Kandidaten | 10 / 10 | 0 / 10 |
| Gleiche Anordnung wiederholt | 10 / 10 | 0 / 10 |
| Umgekehrte Reihenfolge | 10 / 10 | 0 / 10 |
| Fest gemischt, Pakete mit vier | 7 / 10 | 0 / 10 |
| Einzelne Kandidaten | 10 / 10 | 0 / 10 |

In der gemischten Anordnung und bei Einzelaufrufen gab das Modell zunächst drei
beziehungsweise fünf falschen Varianten ein positives Urteil. Die weiteren
Prüfungen verhinderten ihre Freigabe. Drei belegte Fälle schwanken mit der
Anordnung: Wasseraufnahme und die beiden Abhängigkeiten des Feuchtegleichgewichts.
Die zehn Negativfälle in fünf Anordnungen sind keine fünfzig unabhängigen Fälle
und kein Beweis allgemeiner Fehlerfreiheit. Der vollständige Audit des Lernjobs
bleibt maßgeblich; die günstigeren Kontrollmessungen ersetzen seine sieben
offenen Befunde nicht.

Der Windows-Build mit der vollständigen eingebundenen Testsuite besteht.
Nach den abschließenden Änderungen an den Python-Prüfungen wurden alle
**151 Tests zu Aussagebedingungen** und die vollständigen Ingestion-Regressionen
erneut erfolgreich ausgeführt. Die **11 Tests der Auswertungslogik** bestehen
ebenfalls. Andere Testthemen prüfen unter anderem Harz, Membranen und Gel,
einschließlich falscher Rollen, entfernter Bedingungen und Absatzgrenzen.

Neue Befehle sind nicht erforderlich. Ein eigener frischer Test beginnt wie bisher:

```powershell
.\scripts\analyze.ps1 file .\tests\data\holz-lerntext-de.txt `
  --analyzer ollama --ollama-model qwen3.5:9b `
  --ollama-timeout 900 --chunk-size 1600 `
  --auto-review --review --force
```

Beispielausgabe aus der gemessenen frischen Analyse:

```text
Endstand der Prüfliste nach Zusammenführung: 23 bestätigt, 35 abgelehnt, 1 offen
```

Die anschließende Nachprüfung änderte dieses Ergebnis; maßgeblich für eine
Speicherung ist immer der aktuelle vollständige Audit. Auf dem echten Gedächtnis
mit bereits kuratiertem Holzwissen können Kandidaten und Gedächtnisabgleich
anders ausfallen. Die Prüflisten-IDs im Messprotokoll gehören zur isolierten
Testumgebung und sind nicht automatisch im normalen Ingestion-Verzeichnis vorhanden.

Die Entwicklungsarbeit schreibt kein neues Wissen in die echte Datenbank.
Die Wissensdatensätze der Testkopien werden zusätzlich zur Dateiprüfsumme
tabellenweise mit dem Ausgangsbestand verglichen, einschließlich Zugriffsmetadaten.
