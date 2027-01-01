# NSS 1.4.29 – unabhängige Abschlussprüfung vor dem Lernen

[English](release-1.4.29.en.md) · [Dokumentation](README.md)

NSS 1.4.29 ergänzt den Ollama-Lernablauf um eine letzte, eigenständige
Qualitätsprüfung. Ein vollständig entschiedener Ollama-Review kann nicht mehr direkt
in `knowledge.db` geschrieben werden. Zuerst muss die Abschlussprüfung erfolgreich
durchlaufen.

Auch `--analyzer ollama --commit` erzeugt bei gefundenen Aussagen zunächst eine
Prüfliste. Der Aufruf meldet `review_required` (Exitcode 2) und speichert noch keine
Aussagen. So kann auch dieser Einstieg die Abschlussprüfung nicht überspringen.

Der aktuelle Stand unterscheidet allgemeine Modellfreigaben von vollständig
nachgewiesenen wörtlichen Belegen. Die folgenden Entwicklungsstände beschreiben
auch frühere Prüfergebnisse; maßgeblich ist der Abschnitt
[Konfidenz und Mengenbezug](#konfidenz-und-mengenbezug).

## Neuer Ablauf

Der [eigenständige Stahltest mit 5.000 Wörtern](validation-steel-5000.md)
ergänzt die bisherigen kurzen Kontrolltexte. Ergebnis nach Regelkorrekturen,
Einzelfallprüfung und bestandenem Abschlussaudit zunächst 21, danach 38 und mit
verbesserter Rückverweisauflösung **50 bestätigte Aussagen**. Gegenüber 38 sind
14 neu erschlossen und 36 erneut freigegeben; zwei frühere Aussagen bleiben wegen
Audit-Konfidenz 0,94 zurückgestellt. Die Nachprüfung enthält 387 Ablehnungen
beziehungsweise begründete Zurückstellungen und keinen offenen Punkt.
Die Qualitätsgrenzen wurden nicht gesenkt.
Speicherung, erneuter identischer Lernaufruf und Mehrschritt-Abruf wurden in einer
isolierten Datenbank getestet. Das ist kein Nachweis vollständiger automatischer
Texterfassung; der Bericht benennt die verbliebenen Abdeckungs- und Kontextlücken.

Der aktuelle Abschlussaudit verwendet `nss-quality-audit-de-v49`. Ergänzt sind
vollständige Satznachweise, begrenzte Nachprüfungen missverstandener Listen sowie
ein Cache für identische Abdeckungsextraktionen. Der Cache ersetzt keine
Qualitätsprüfung. `KANN_ERSCHWEREN` hält die Möglichkeit getrennt von `ERSCHWERT`.

Die anschließende [Holz-Nachprüfung](validation-wood.md) ergänzt quellengebundene
Bestandteillisten, Eigenschaftsbesitzer, Anforderungen mit Zweck und mögliche
Stoffvorgänge. Allgemeine Kategorien werden nicht mehr als individuelle
Instanzen interpretiert. Die lokale Zweitprüfung bestätigt im Vergleich 15 statt
6 Aussagen; damals blieben zwei offen. Die [Fortsetzung mit Abschlussprüfung](validation-wood-final.md)
ergänzt die Einlagerung, Änderungen unter einer Bedingung, fehlende Bestandteile
und Wasserbeziehungen. Der Recheck bewahrt den verifizierten Originaltext samt
Absatzgrenzen; rekonstruierte Satzbezüge helfen beiden lokalen Prüfstufen beim
Lesen. Extraktion v54 und Zweitprüfung v76 verwenden unveränderte Qualitätsgrenzen.
Der letzte Recheck bestätigt 23 Aussagen automatisch. Nach zwei ausdrücklichen
Review-Entscheidungen prüft der vollständige Audit 25 Aussagen: 18 bestehen,
sieben bleiben wegen Modellkonfidenz oder widersprüchlicher Quelleninterpretation
offen. Der Lernjob ist damit noch nicht zum Commit freigegeben.

Die [Nachprüfung vom 16. Dezember](validation-wood-audit-20261216.md) löst diese
sieben Ausgangsfälle in einem vollständigen neuen Lauf. Insgesamt bestehen
20 von 25 Aussagen; fünf andere werden wieder geöffnet, sodass die Speicherung
weiterhin gesperrt bleibt. Neutrale Kennungen verhindern Hinweise auf frühere
oder erwartete Urteile. Lesbare Kandidatenfelder, eine kürzere Prüfanweisung und
ein begrenzter Kategorienachweis verändern weder Belege noch Konfidenzgrenzen.
Die vorherigen Kontrollmessungen waren wegen aussagekräftiger Kennungen nicht
vollständig blind; die neue Messung weist diese Einschränkung ausdrücklich aus.

Die Nachbesserung nach der Stabilitätsmessung erkennt vollständige Rückverweise
innerhalb eng begrenzt prüfbarer längerer Belege. Zusätzlich verwenden
automatische Vorprüfung und Abschlussaudit dieselbe Kontrolle fehlender
Prozessbedingungen. Der Review-Stand ist `nss-ollama-review-de-v70`;
alte Audit-Freigaben werden nicht wiederverwendet.
[Beispiele und Grenzen](qualified-claims.md#rückverweise-innerhalb-längerer-belege).

Die Wiedergewinnung vollständiger Quellaussagen verbessert nun auch Fälle, bei
denen die KI bereits einen ungeeigneten Vorschlag geliefert hatte. Ein vollständiger
Recheck nutzt hierfür die per Prüfsumme verifizierte Originaldatei; `--pending-only`
bewahrt seinen bisherigen Umfang. Neue Relationsregeln, explizite Prozessbedingungen
und eng begrenzte Besitzerauflösungen werden weiterhin durch Zweitprüfung und Audit
kontrolliert. Der Audit verlangt jetzt ausdrücklich die Prüfung deutscher
Originalbegriffe ohne sinnverändernde Übersetzung. Die Konfidenzgrenzen bleiben gleich.
[Beispiele und Grenzen](qualified-claims.md#belegtes-wissen-trotz-falschem-modellvorschlag-wiedergewinnen).

Begrenzte Rückverweisketten erhalten nun benannte Vorgänge, Eigenschaftsbesitzer
und Prozessbedingungen über mehrere Sätze. Vollständige Originalabsätze und eine
mechanische Darstellung der Bezüge unterstützen die Zweitprüfung und den Audit.
Beide verwenden dieselben Relationsbeschreibungen. Neue Gegenproben sichern
Themenwechsel, Absatzgrenzen, Modalität, Besitzer und weiterhin bindende
Modellablehnungen ab. [Beispiele](qualified-claims.md#rückverweise-über-mehrere-sätze).

Nach der normalen interaktiven Entscheidung wird geprüft:

```powershell
.\scripts\analyze.ps1 review audit <job-id> `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900
```

Beispielausgabe:

```text
Abschlussprüfung <job-id>: 18 unauffällig, 2 wieder geöffnet
  Durch feste Qualitätsregeln erkannt: 1
  Durch lokale Modellprüfung erkannt: 1
  Auffällige Aussagen sind wieder offen und müssen bearbeitet oder abgelehnt werden.
  Laufzeit Abschlussprüfung: 00:00:41.237 (41.237 Sekunden)
```

Nur die beiden auffälligen Aussagen sind danach wieder offen. Bereits abgelehnte
Kandidaten und die 18 unauffälligen Freigaben werden nicht verändert. Nach der
Korrektur oder Ablehnung wird derselbe Audit-Befehl erneut ausgeführt.

Im interaktiven Review zeigt NSS bei einem wieder geöffneten Kandidaten den Grund,
stabile Prüfcodes und konservative Reparaturhinweise an. Beispielsweise wird bei
`lost_condition` darauf hingewiesen, die Bedingung ausdrücklich im qualifizierten
Begriff oder in einer passenden Relation zu erhalten. NSS führt diese semantische
Korrektur nicht selbstständig aus.

Sind keine Probleme mehr vorhanden, erscheint:

```text
Abschlussprüfung <job-id>: 20 unauffällig, 0 wieder geöffnet
  Abschlussprüfung bestanden; atomarer Commit ist freigegeben.
```

Danach kann der Auftrag gespeichert werden:

```powershell
.\scripts\analyze.ps1 review commit <job-id> --source-reliability 0.85
```

## Was geprüft wird

Die festen Regeln greifen bereits vor der automatischen Bestätigung. Ein lokales
Modell kann dadurch einen bekannten Bedeutungsverlust nicht als „auto-bestätigt“
freigeben. Reparierbare Aussagen bleiben offen. Vor dem letzten Modellaufruf prüft
NSS dieselben Regeln erneut, auch für manuell bearbeitete Aussagen. Sie erkennen
unter anderem:

- verlorene Bedingungen wie `bei 4 °C`,
- verlorene Einschränkungen wie `überwiegend`, `nahezu` oder `rund`,
- unvollständige Vergleiche,
- eine Verwechslung von Stoff und Molekül,
- eine Verwechslung von Teil und Ganzem oder Zustand und Ort,
- falsch zugeordnete Satzrollen und Zweckangaben,
- Besitzer in koordinierten Genitivlisten, die fälschlich selbst zum Subjekt werden,
- verlorene Anzahlen, Näherungen und Eigenschaftsbesitzer,
- Zahlenbereiche ohne Messgröße, etwa `Werte über 7` ohne Angabe der Skala,
- ungeeignete, flektierte oder quantifizierte Knotennamen,
- eine wertende Aussage, die fälschlich als Klassifikation gespeichert würde.

Nur Kandidaten ohne solchen eindeutigen Regelbefund werden anschließend vom lokalen
Ollama-Modell unabhängig gegen ihren exakten Beleg geprüft. Der größere
`source_context` darf ausschließlich eine ausdrückliche Referenz im Beleg auflösen;
Einschränkungen oder Tatsachen aus Nachbarsätzen dürfen nicht in die Aussage einfließen.
Vorwissen aus der NSS-Datenbank ist dabei ausdrücklich kein Beleg.

Häufige Modellformulierungen werden außerdem enger kanonisiert: `GIBT_HIN_AUF`
wird zu `WEIST_HIN_AUF`, und ein passives „wird als … verwendet“ wird als
`DIENT_ALS` statt als aktive Verwendung gespeichert.
Dabei muss das Subjekt tatsächlich der verwendete Gegenstand sein:

```text
Quelle: Wasser wird als Kühlmittel verwendet.
Ergebnis: Wasser --DIENT_ALS--> Kühlmittel

Quelle: Ingenieure haben Wasser als Kühlmittel verwendet.
Kein automatisches Ergebnis: Ingenieure --DIENT_ALS--> Kühlmittel

Quelle: Wasser wird als Kühlmedium oder Bestandteil von Produkten eingesetzt.
Ergebnis: Wasser --DIENT_ALS--> Bestandteil von Produkten

Quelle: Wasser ist Bestandteil von Produkten.
Keine automatische Umdeutung: Wasser --DIENT_ALS--> Bestandteil von Produkten
```

Ausdrückliche Verwendungen bleiben damit auch in Aufzählungen zulässig. Eine reine
Aussage über die Zusammensetzung wird dadurch nicht zur Verwendung. Bei Zahlen muss
die Messgröße im Begriff erhalten bleiben, zum Beispiel `pH-Werte über 7`; NSS
ergänzt eine fehlende Skala nicht auf Verdacht.

## Schutz vor veralteten Freigaben

Die Abschlussprüfung ist an ihre Regelversion und einen Hash aller semantischen
Review-Entscheidungen samt tatsächlich verwendetem Beleg gebunden. Wird danach eine
Aussage oder ihr Beleg verändert, ist die frühere Freigabe automatisch ungültig.
Auch eine veraltete Audit-Version gibt keinen Commit frei.

Ein unvollständiger oder fehlerhafter Ollama-Aufruf verändert keine Entscheidungen.
Der Auftrag bleibt ungespeichert und kann später erneut geprüft werden.

## Belegte Angaben ergänzen

Vor der lokalen Zweitprüfung ergänzt NSS eng begrenzte, eindeutig im selben Satz
genannte Angaben. Beispiel:

```text
Quelle: Der Widerstand beträgt bei 20 °C etwa 12 Ohm.
Vorher: Widerstand --BETRAEGT--> 12 Ohm
Danach: Widerstand bei 20 °C --BETRAEGT--> etwa 12 Ohm

Quelle: Der Sensor erreicht bei 25 °C seine höchste Genauigkeit.
Danach: Sensor --ERREICHT--> höchste Genauigkeit bei 25 °C

Quelle: Der Antrieb erhöht die Drehzahl des Motors.
Vorher: Antrieb --ERHOEHT--> Drehzahl
Danach: Antrieb --ERHOEHT--> Drehzahl des Motors
```

Die Einschränkung bleibt im Mess- oder Eigenschaftsbegriff erhalten. Das Ausgangskonzept
`Sensor` wird nicht in mehrere temperaturabhängige Sensoren aufgeteilt. Der Review
zeigt jede Ergänzung mit Vorher/Nachher an; im JSON steht sie in `source_repairs`.
Diese Angaben sind ein Änderungsprotokoll, keine Freigabe. Die normalen Beleg-,
Relations- und Modellprüfungen sowie der Abschluss-Audit bleiben erforderlich.

NSS erfindet keine Einheiten, rechnet keine Werte um und ergänzt keine unklare
Messskala aus Vorwissen. Mehrdeutige Zuordnungen, Verneinungen und Modalformulierungen
werden von diesen Reparaturregeln nicht umgeschrieben. In einer eng begrenzten
Koordination wie `den Druck beziehungsweise die Energie des Wassers` kann der
gemeinsame Genitivbezug an beide einfachen Eigenschaftsnomen gebunden werden.
Bereits ausdrücklich unterschiedliche Besitzer werden nicht vereinheitlicht.

Für `Werte über 7` kann die einzige ausdrücklich genannte Skala des unmittelbar
vorherigen Satzes ergänzt werden, etwa `pH-Werte über 7`. Beide zusammenhängenden
Sätze werden Teil des Belegs. Ohne diesen Quellsatz, bei mehreren Skalen oder über
Absatzgrenzen hinweg bleibt die Werteangabe offen. Die Regel funktioniert auch mit
anderen ausdrücklich benannten `…-Wert`-Skalen; sie kennt keine chemischen Grenzwerte.

Eine ausdrücklich gebundene passive Verwendung (`Kunststoff wird als Dämmstoff
eingesetzt`) kann bei positiver Modellentscheidung ab `0.95` die bereits bestehende
enge Freigabeschwelle nutzen. Das gilt nur nach allen übrigen Prüfungen. Die allgemeine
Schwelle bleibt `0.98`; aktive, verneinte oder nur mögliche Verwendungen erhalten
diese Ausnahme für eine behauptete Nutzung nicht. Ausdrücklich mögliche Nutzungen
werden separat als `KANN_DIENEN_ALS` behandelt (siehe unten). Modellwerte sind keine
gemessenen Fehlerwahrscheinlichkeiten.

## Mögliche Verwendung, Eigenschaften und Mengenentsprechungen

Vier allgemeine Relationen ergänzen den Katalog:

| Relation | Bedeutung | Beispiel |
| --- | --- | --- |
| `KANN_DIENEN_ALS` | Mögliche Rolle, Basis `DIENT_ALS`, Modalität `possible` | Aktivkohle → Filter |
| `BESITZT` | Ausdrücklich genannte Eigenschaft | Stahl → hohe Festigkeit |
| `REGULIERT` | Ausdrückliche Regelwirkung | Thermostat → Raumtemperatur |
| `ENTSPRICHT` | Entsprechung, symmetrisch und nicht transitiv | Eine Stunde → 60 Minuten |

`ENTSPRICHT` erzeugt keine Identität und verschmilzt keine Knoten. Die automatische
Prüfung verlangt hier konkrete Mengen und Einheiten im selben Beleg; sie berechnet
keine Umrechnung. Die übrigen drei Relationen sind gerichtet. Bestehende
benutzerdefinierte Definitionen werden beim Ergänzen des Katalogs nicht ersetzt.
Widersprechende Relationsmetadaten verhindern eine automatische Bestätigung.

```text
Quelle: Aktivkohle kann als Filter eingesetzt werden.
Kandidat: Aktivkohle --KANN_DIENEN_ALS--> Filter
Modalität: possible

Quelle: Wasser besitzt außerdem eine hohe Oberflächenspannung.
Vorher: Wasser --BESITZT--> Oberflächenspannung
Danach: Wasser --BESITZT--> hohe Oberflächenspannung

Quelle: Eine Förderhöhe von ungefähr 10 Metern entspricht grob einem Druck von einem Bar.
Vorher: Förderhöhe --ENTSPRICHT--> einem Druck von einem Bar
Danach: Förderhöhe von ungefähr 10 Metern --ENTSPRICHT--> grob einem Druck von einem Bar
```

Fehlt eine einfache mögliche Verwendung vollständig in der ersten Modellantwort,
erkennt ein enges Muster Formulierungen wie „X kann als Y eingesetzt werden“ direkt
im Quelltext. Der ergänzte Kandidat trägt `extraction_method: literal_modal_usage`
und durchläuft anschließend dieselben Regeln, die lokale Zweitprüfung und den Audit.
Verneinte, bedingte oder anders gebundene Sätze werden von diesem Muster nicht
automatisch umgeschrieben. „Das Material kann als Filter eingesetzt werden“ erscheint
nun als Kandidat, bleibt wegen des unklaren Materials aber offen.

Die neuen wörtlich gebundenen Muster nutzen die vorhandene `0.95`-Schwelle nur nach
positiver Modellentscheidung und sämtlichen weiteren Prüfungen. Weder eine hohe
Modellzahl noch das Änderungsprotokoll ersetzt den Quellbeleg. Eine abweichende
Modellentscheidung bleibt bestehen. Meldet das Modell bei „X entsteht durch Y“ eine
vertauschte Kausalrichtung, wird einmal mit `Y --VERURSACHT--> X` nachgeprüft; eine
fortbestehende Ablehnung wird nicht automatisch überstimmt.

## Vorhandene Kandidaten erneut prüfen

Solange ein Auftrag noch keine manuellen Entscheidungen enthält, kann er nach der
Aktualisierung ohne vollständige Textextraktion erneut geprüft werden:

```powershell
.\scripts\analyze.ps1 review recheck <job-id> `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900
```

Beispielausgabe (Zahlen und neue ID hängen vom Auftrag ab):

```text
Re-Review <neue-job-id>: 8 offen / 35 gesamt
  Erneute Extraktionen: 0
  Vorhandene Prüfliste wiederverwendet: nein
```

Der Originalauftrag bleibt erhalten. Die neue Kennung des Prüfprompts sorgt dafür,
dass ein Recheck aus einer älteren Prüfversion nicht als aktuelles Ergebnis
wiederverwendet wird. Wiederholt man denselben Recheck unverändert, wird dessen
Ergebnis weiterhin wiederverwendet.

Sollen nur offene Kandidaten nachbearbeitet werden:

```powershell
.\scripts\analyze.ps1 review recheck <job-id> --pending-only `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900
```

Beispielausgabe (keine zugesagte Ausbeute):

```text
Re-Review <neue-job-id>: 3 offen / 20 gesamt
  Erneute Extraktionen: 0
  Vorhandene Entscheidungen beibehalten: 12
  Aus dem Originalbeleg ergänzt: 2 Kandidaten
  Prüfliste: .../<neue-job-id>.review.json
```

Dieser Modus erlaubt auch bereits manuell bearbeitete Aufträge. Vorhandene
Entscheidungen bleiben unverändert; nur offene Kandidaten gehen erneut ans Modell.
Der Originalauftrag bleibt erhalten. Ändert sich die Auswahl der offenen Kandidaten,
wird ein früherer Recheck nicht wiederverwendet. Eine alte Audit-Freigabe wird nicht
übernommen: Vor dem Lernen wird die gesamte bestätigte Auswahl erneut auditiert.
`--pending-only` ist ausschließlich für `review recheck` gültig.

## Abschließende Abdeckungsprüfung

Die Zusammenfassung erkennt Quellsätze, die nach festen Signalwörtern eine Beziehung
enthalten könnten, aber in keinem bisherigen Kandidaten vorkommen. Nur diese Sätze
werden noch einmal gezielt an das lokale Extraktionsmodell übergeben.

Besteht ein neu extrahierter Kandidat die normalen deterministischen Belegregeln und
ist er nicht bereits im Auftrag vorhanden, ergänzt NSS ihn als offenen Review-Punkt
mit dem Prüfcode `coverage_gap`. Er wird niemals automatisch angenommen. Liefert der
Nachlauf keinen sicheren Kandidaten, bleibt lediglich ein sichtbarer Hinweis zurück
und NSS erfindet keinen Ersatz.

Nach der Entscheidung über neue Abdeckungskandidaten muss der Abschluss-Audit erneut
laufen. Erst wenn auch diese Aussagen geprüft sind, ist der atomare Commit möglich.

## Prüfung der gezielten Nachbearbeitung

Lokaler Test am 29.11.2026 mit `qwen3.5:9b`, auf separaten Prüflisten:

| Wasser-Prüfliste | Vorher | Nachher |
| --- | ---: | ---: |
| Vorläufig bestätigt | 14 | 24 |
| Abgelehnt | 118 | 118 |
| Offen | 21 | 11 |

Der Aufruf mit `--pending-only` dauerte 95,236 Sekunden, erhielt alle 132 bestehenden
Entscheidungen unverändert und benötigte keine neue Extraktion. Fünf Kandidaten
wurden aus dem Beleg ergänzt; fünf ausdrücklich genannte Verwendungen zusätzlich
bestätigt. Die noch offenen Aussagen wurden nicht freigegeben oder gespeichert.

Ein erster technischer Kontrolltext mit sieben Sätzen lieferte vier bestätigte
positive Aussagen und zwei abgelehnte Kandidaten. Die vier Aussagen bestanden auch
die unabhängige Abschlussprüfung. Eine nur mögliche Verwendung wurde nicht erfasst;
der Test belegt daher keine vollständige Textabdeckung. Auch dieses Testwissen wurde
nicht gespeichert. Ingestion- und Release-End-to-End-Tests sind erfolgreich.

### Nachbearbeitung der elf offenen Aussagen am 29.11.2026

Nach Ergänzung der beschriebenen Regeln wurde dieselbe Test-Prüfliste gezielt
weiterbearbeitet:

| Wasser-Prüfliste | Vorher | Nachher |
| --- | ---: | ---: |
| Vorläufig bestätigt | 24 | 30 |
| Abgelehnt | 118 | 118 |
| Offen | 11 | 5 |

Alle 142 bereits getroffenen Entscheidungen blieben unverändert. Die sechs weiteren
Bestätigungen betreffen die Liter-Entsprechung, spezifische Wärmekapazität,
Temperaturregulation, Ursache der Oberflächenspannung, die hohe Oberflächenspannung
und die mit Näherungen erhaltene Förderhöhen-Entsprechung. Sie bestanden auch den
unabhängigen Audit in einer isolierten Testliste mit ihren wörtlichen Quellausschnitten.
Dies war keine Freigabe des gesamten Wasser-Auftrags: Dessen damals fünf offene Punkte
und anschließend der vollständige Audit blieben erforderlich.

Offen blieben die beiden unzureichend modellierten Atomanzahlen, die nicht näher
benannte Zusammensetzung, Werte ohne benannte Messskala und der unvollständige Bezug
von „Druck“. Vorwissen wurde nicht verwendet, um diese Lücken zu erraten.

Beim erneuten technischen Kontrolllauf wurden sieben Kandidaten erfasst: vier
bestätigt, zwei abgelehnt, einer offen. Die mögliche Verwendung des unbenannten
Materials ist jetzt sichtbar. Ein zusätzlicher Kontrolltext mit konkret benannter
Aktivkohle und einem Thermostat bestätigte beide positiven Aussagen; die verneinte
Verwendung von Keramik blieb zur Entscheidung offen. Die beiden positiven Aussagen
wurden separat auditiert: Die Thermostat-Aussage bestand, die mögliche Verwendung
wurde trotz bestätigender Begründung wegen `0.95` Modellkonfidenz unterhalb der
Audit-Schwelle `0.98` wieder geöffnet (`low_audit_confidence`). Die Erkennung der
möglichen Verwendung ist damit belegt, eine zuverlässige automatische Freigabe
durch alle Stufen noch nicht. Die Audit-Schwelle wurde nicht abgesenkt.

### Fortsetzung am 30.11.2026: fünf offene Aussagen und mögliche Verwendung

Der gezielte Recheck benötigte 23,752 Sekunden, keine neue Extraktion und erhielt
alle 148 bisherigen Entscheidungen unverändert:

| Wasser-Prüfliste | Vorher | Nachher |
| --- | ---: | ---: |
| Vorläufig bestätigt | 30 | 32 |
| Abgelehnt | 118 | 118 |
| Offen | 5 | 3 |

Hinzu kamen `pH-Werte über 7 --WIRD_BEZEICHNET_ALS--> alkalisch beziehungsweise
basisch` und `Pumpen --ERHOEHT--> Druck des Wassers`. Beide bestanden anschließend
einen separaten Audit mit vollständigen wörtlichen Belegen und gezielter Nachprüfung.
Die Atomanzahlen und die unbestimmte Zusammensetzung bleiben offen. Bei den
Atomangaben müsste insbesondere Molekülbezug und Anzahl getrennt vom wiederverwendbaren
Stoffknoten darstellbar sein. Bei der Zusammensetzung fehlen der eindeutige Besitzer,
die Stärke der Abhängigkeit und die vollständige Einschränkung der Gesteinsschichten.
Diese Angaben wurden weder erraten noch durch Wissen aus der Datenbank ersetzt.

Die mögliche Filterverwendung bestand im abschließenden Kontrolltest ebenfalls den
Audit: Die erste positive Bewertung lag bei `0.95`, die einmalige unabhängige
Nachprüfung bei `1.0`. Der Thermostat-Kontrollsatz bestand ohne Nachprüfung. Das
Modell muss dabei die Belegtreue einer Möglichkeit beurteilen, nicht ob die Nutzung
tatsächlich stattfindet. Verschiedene Testformulierungen zeigten weiterhin, dass
Modellkonfidenzen schwanken; das Ergebnis ist keine allgemeine Zuverlässigkeitsgarantie.

Die neue Nachprüfung gilt nur bei `pass` ohne Fehlercodes, Konfidenz ab `0.95`
unterhalb der Audit-Schwelle und erneut nachgewiesener wörtlicher Bindung. Sie ist
auf mögliche Rollen und die beschriebenen Skalen-/Besitzerergänzungen begrenzt.
Das zweite Urteil muss die unveränderte Schwelle (standardmäßig `0.98`) erreichen;
eine Ablehnung, ein konkreter Fehlerhinweis oder ein weiter niedriger Wert bleibt
offen. Es gibt keine Wiederholungsschleife. Beide Antworten werden unter
`quality_audit.literal_recheck` gespeichert. Ein `pass` mit Fehlercodes wird
ebenfalls nicht mehr als Freigabe behandelt.

Die Ingestion-Regressionstests prüfen auch mehrdeutige Skalen, getrennte Besitzer,
Verneinungen, Bedingungen, gefälschte Reparaturmetadaten, negative Zweiturteile und
beschädigte Audit-Antworten. Der Release-End-to-End-Test ist ebenfalls erfolgreich.
Alle Live-Läufe verwendeten getrennte Test-Prüflisten; die ursprünglichen Aufträge
und die Wissensdatenbank wurden nicht verändert. Der gesamte Wasser-Auftrag benötigt
weiterhin die Entscheidung über seine drei offenen Punkte und danach einen eigenen
vollständigen Audit. Die Einzeltests ersetzen diesen nicht.

Der vollständige Neubau und alle Tests waren erfolgreich. Nach der letzten
Anpassung wurden die Ingestion-Regressionstests nochmals erfolgreich ausgeführt.
Die Live-Tests verwendeten `qwen3.5:9b` und separate Prüflisten. Es wurde kein
Testwissen in die Wissensdatenbank geschrieben. Einzelne Testläufe belegen weiterhin
weder vollständige Textabdeckung noch allgemeine Fehlerfreiheit.

## Kompatibilität

- SQLite-Schema 2 ergänzt Aussageeigenschaften; vorhandene Daten werden transaktional migriert.
- Vorhandene fachliche Aussagen und Knotennamen werden beim Upgrade nicht verändert.
- Manuelle Reviews ohne Ollama können weiterhin wie bisher abgeschlossen werden.
- `neurofs-learn/1` bleibt gültig; qualifizierte Pläne benötigen `nss-learn/2`.
- Ältere Core-Versionen können Schema 2 nicht öffnen.
- Programmversion: `1.4.29`.
- Extraktionsprompt: `nss-ollama-de-v41`; Prüfprompt: `nss-ollama-review-de-v56`.
- Abschlussprüfung: `nss-quality-audit-de-v20`.

## Strukturierte Aussageeigenschaften

Die Fortsetzung bildet Molekül, Atomanzahl und eingeschränkte Zusammensetzungen
über `edges.qualifiers` ab. Mengen, Stärke und Bedingungen bleiben in Review,
Gedächtnisabgleich, Lernplan, Merge, Abruf, Antwort und Visualizer erhalten.
[Beispiele und Grenzen](qualified-claims.md) erläutern auch die begrenzte
Auflösung unmittelbar benachbarter Quellsätze.

### Prüfstand der Aussageeigenschaften (30. November 2026)

- Vollständiger Windows-Neubau und gesamte Testsuite erfolgreich, einschließlich
  16 neuer Tests für Mengen, Bedingungen, Quellenauflösung, Review-Weitergabe,
  Gedächtnisabgleich, Knoten-Merge, Schema-Migration, Rollback und Restore.
- Ein separater präziser Kontrolltext lieferte mit `qwen3.5:9b` drei bestätigte
  qualifizierte Aussagen. Ein weiterer Kandidat wurde als Duplikat abgelehnt.
  Extraktion und Zweitprüfung dauerten 11,950 Sekunden.
- Die unabhängige Abschlussprüfung des Kontrolltexts bestätigte alle drei Aussagen
  ohne Wiederöffnung (3,803 Sekunden). Die anschließende Core-Vorschau zeigte
  `committed=false`, drei neue Kanten und erhaltene Aussageeigenschaften.
- Beim ursprünglichen Wassertext wurde die Zusammensetzungs-Aussage bestätigt.
  Die zwei Molekülaussagen wurden vom Modell wegen des ursprünglichen Subjekts
  „Wasser“ abgelehnt. Diese Ablehnung wurde nicht automatisch überschrieben.
- Der zusätzliche Gesamtaudit der Wasser-Prüfliste (Auditprompt v9) prüfte 33
  Freigaben: 22 unauffällig, elf wieder geöffnet. Acht dieser elf Fälle lagen mit
  Modellkonfidenz 0,95 unter der unveränderten Grenze 0,98; drei erhielten semantische
  Einwände. Die Abdeckungsprüfung ergänzte zwei weitere offene Kandidaten.
  Diese separate Prüfliste hatte damit 13 offene Punkte. Die folgende Fortsetzung
  beschreibt deren Bearbeitung und den neuen Gesamtaudit mit Auditprompt v11.

Die echten Review-Dateien und die Wissensdatenbank wurden nicht verändert. Die
vorhandene Wissensdatenbank wurde lesend weiterhin als Schema 1 geprüft. Alle
Versuche verwendeten separate Prüflisten oder Testdatenbanken. Ein erfolgreicher
Kontrolltext beweist keine allgemeine Fehlerfreiheit der lokalen KI.

### Fortsetzung: wieder geöffnete Aussagen und Abdeckungslücken

Die Prüfung unterscheidet nun die Bedeutung einer Katalogrelation von ihrem
wörtlichen Namen: `DIENT_ALS` beschreibt eine Verwendung als Rolle, keine Identität.
„Y entsteht durch X“ begründet die Richtung `X --VERURSACHT--> Y`. Eine bloße
Ähnlichkeit, ein anderer Besitzer oder eine weggelassene Bedingung genügt weiterhin
nicht. Die Audit-Konfidenz bewertet die Textdeckung, nicht die Quellenzuverlässigkeit
oder die wissenschaftliche Gewissheit eines Näherungswerts.

Weitere begrenzte Quellenreparaturen erhalten folgende Angaben:

```text
Bodenfeuchte --BEEINFLUSST--> Keimung
  qualifiers: {"degree":"strong"}
  Beleg: Die Bodenfeuchte hat einen großen Einfluss auf die Keimung.

Reibung --VERURSACHT--> hohe Temperatur
  qualifiers: {"condition":"In Lagern"}
  Beleg: In Lagern entsteht durch die Reibung eine hohe Temperatur.

Industrie --BENOETIGT--> enorme Wassermengen
  Beleg: Auch in der Industrie werden enorme Wassermengen benötigt.
```

Ein ausdrücklich als Faustwert eingeführter möglicher Zusammenhang behält
`KANN_ERZEUGEN`, seine Näherungen und `qualifiers.condition="Als Faustwert"`.
Ein alter `ERZEUGT`-Kandidat aus der begrenzten „In … entsteht durch …“-Satzform
wird nachvollziehbar auf `VERURSACHT` abgebildet; die Geltungsangabe bleibt erhalten.
Jede Änderung wird in `source_repairs` mit dem unveränderten Originalbeleg vermerkt.
Unbestimmte Extraktionen wie `Wasser --BESITZT--> Eigenschaften` werden nicht
freigegeben: Der Kandidat benennt keine konkrete Eigenschaft.

Die bereits vorhandene einmalige Audit-Nachprüfung gilt zusätzlich für vollständig
gebundene Werte mit Einheiten/Näherungen, strukturierte Aussageeigenschaften,
ausdrückliche Rollen und eindeutige Entstehungsursachen. Sie wird nur bei einem
positiven Urteil ohne Fehlercodes und einer Konfidenz ab 0,95 unterhalb der
Freigabeschwelle ausgelöst. Feste Quellenprüfungen müssen ebenfalls bestehen.
Negative Urteile oder Fehlercodes lösen diesen Nachlauf nicht aus. Es gibt keine
Wiederholung bis zum Erfolg und keine automatische Anhebung der Konfidenz:
Auch der zweite Befund muss die unveränderte Audit-Schwelle 0,98 erfüllen.

Wenn eine Modellantwort ausdrücklich ihre frühere Fehlentscheidung zurücknimmt,
wird dieser eng erkannte Rückblick nicht mehr als aktuelle Warnung gewertet.
Eine bloße Rücknahme ohne vollständige aktuelle Begründung reicht nicht. Aktuelle
Einwände und gemischte Aussagen bleiben gesperrt; der vollständige Modelltext
bleibt im Review erhalten.

### Ergebnis der Fortsetzung (30. November 2026)

Auf einer separaten Kopie wurden nur die 13 offenen Punkte erneut geprüft:
zwölf bestätigt, die unbestimmte Eigenschaftsaussage abgelehnt. Die 142 zuvor
entschiedenen Einträge blieben unverändert. Die beiden gezielten Recheck-Läufe
dauerten 30,023 und 6,484 Sekunden. Damit waren zunächst 34 Aussagen bestätigt
und 121 abgelehnt.

Der anschließende vollständige Audit dauerte 79,273 Sekunden und ergab:

| Ergebnis | Anzahl | Bedeutung |
| --- | ---: | --- |
| Freigaben ohne weiteren Einwand | 27 | Bestehen feste Regeln und lokale Abschlussprüfung |
| Wieder geöffnet | 7 | Positive Modellbegründung, aber nur 0,95 statt der erforderlichen 0,98 |
| Neuer Prüfpunkt | 1 | Masse des gespeicherten Wassers; Mengen- und Kontextbezug muss geprüft werden |
| Bereits abgelehnt | 121 | Bleiben abgelehnt |

Vier der sieben Wiederöffnungen betreffen ausdrücklich genannte Verwendungsrollen.
Auch ihre einmalige Nachprüfung blieb bei 0,95. Weitere Fälle betreffen
Körpertemperatur, Oberflächenspannung und deren Ursache. Es wurden weder Werte
angehoben noch weitere Wiederholungen bis zu einer Freigabe gestartet.

Die Test-Prüfliste `4ff71a6f0a2116c5b871` liegt unter
`build/audit-followup-20261130/`. Ihr Endstand ist **27 bestätigt, 121 abgelehnt,
8 offen**; sie ist **nicht commitfähig**. Die ursprüngliche Prüfliste blieb unverändert. Die neuen Reparaturen lösen konkrete
Bedeutungsverluste; der Gesamtlauf zeigt weiterhin eine Grenze der lokalen
Konfidenzbewertung und einen offenen Quellenbezug.

Alle 22 gezielten Tests für Aussageeigenschaften sowie die Ingestion-,
Release-End-to-End- und Pakettests bestehen. Gegenbeispiele prüfen unter anderem
falsche Einheiten, verlorene Bedingungen, vertauschte Richtungen, Verneinungen,
abweichende Stärke und widersprüchliche Modellbegründungen. Die Wissensdatenbank
blieb unverändert; es wurden keine Aussagen gelernt.

### Konfidenz und Mengenbezug

Die Fortsetzung der acht offenen Punkte trennt nun die Modellbewertung vom
Freigabegrund. Der Modellwert bleibt unverändert gespeichert. Die allgemeine
Audit-Schwelle ist weiterhin `0.98`. Für eine kleine Menge vollständig erkannter
Satzformen gilt ein separater Freigabeweg: ein positives, widerspruchsfreies Urteil
ab `0.95`, keine Fehlercodes und ein vollständig erneut berechneter Belegnachweis.
Das ist eine ausdrückliche Erweiterung der Freigaberegel gegenüber dem vorigen
Stand, keine Umrechnung von `0.95` in `0.98` und keine gemessene Fehlerwahrscheinlichkeit.

Der Nachweis umfasst passive Rollenlisten, konkrete Eigenschaften, unmittelbar
benachbarte Eigenschaftsursachen und vollständig geprüfte strukturierte Angaben.
Abweichende Relationseigenschaften, Richtung, Mengen, Bedingungen oder Verneinungen
sperren die Freigabe. Ein Modellwert unter `0.95`, `review`, `reject` oder ein
konkreter Einwand genügt nicht. Auch ein Wert von `1.0` überschreibt keine
widersprüchliche Begründung. Eine explizite Audit-Schwelle über `0.98` deaktiviert
diese Ausnahme. [Befehle und JSON-Protokoll](cli-1.0.md#unabhängige-abschlussprüfung-vor-dem-speichern).

Zusätzlich wurden drei Bedeutungsfragen geklärt:

- `Wasser --REGULIERT--> Körpertemperatur` behält `condition="im Körper"`.
- Der Rückbezug auf „hohe Oberflächenspannung“ behält die vollständige Eigenschaft.
- Die Zehn-Tonnen-Angabe über „das gespeicherte Wasser“ wird als unvollständiger
  Kandidat abgelehnt. Die Tankkapazität belegt keinen tatsächlichen Füllstand;
  die Masse ist keine allgemeine Eigenschaft einer unbestimmten Wassermenge.

Die einmalige Prüfung einer widersprüchlichen Modellentscheidung bekommt jetzt
Quelle und Kandidat ohne die vorherige fehlerhafte Antwort. Diese Antwort bleibt
unter `auto_review.previous_review` nachvollziehbar. Im Wasserfall blieb die
Kausalitätsbewertung trotzdem widersprüchlich. Die gesonderte Prüfung des Originalbelegs durch Codex zählt als manuelle Bewertung.
Das wird nicht als vollautomatischer Erfolg gezählt und umgeht den Audit nicht.

Der erneute Gesamtaudit mit `qwen3.5:9b` dauerte **58,277 Sekunden**:

```text
Abschlussprüfung 4d8c4dd909544b7458c6: 33 unauffällig, 1 wieder geöffnet
  Durch vollständige Belegprüfung freigegeben: 7 (positives Modellurteil ab 0.95; Modellwert unverändert)
  Durch lokale Modellprüfung erkannt: 1
  Abdeckungshinweise ohne sicheren neuen Kandidaten: 6
```

Der Endstand ist **33 bestätigt, 122 abgelehnt, 1 offen**. Der offene Punkt ist
die Ursache der hohen Oberflächenspannung: inhaltlich positive Modellbegründung,
aber `0.90`. Die neue Regel gibt diesen Wert nicht frei. Die separate Prüfliste
unter `build/confidence-followup-20261130/` ist daher **nicht commitfähig**.
Die sechs Abdeckungshinweise erzeugten keinen weiteren zulässigen Kandidaten;
dies ist kein Nachweis vollständiger Wissensextraktion.

Alle 30 gezielten Tests, die vollständigen Ingestion-Tests sowie Release-End-to-End-
und Pakettest bestehen. Die neuen
Gegenbeispiele verwenden auch andere Stoffe und Themen und prüfen unter anderem
falsche Rollen, Modalität, Bedingungen, Richtung, Mengenbezug, widersprüchliche
Begründungen und eine ausdrücklich strengere Schwelle.

Nächster Test: ein neuer, bisher nicht verwendeter Text von etwa 300–600 Wörtern
aus einem anderen Thema. Zunächst ausschließlich Analyse und Review. Er sollte
einige konkrete Beziehungen sowie mindestens eine Mengenangabe oder Einschränkung
enthalten. Prüfkriterien sind korrekte Belegbindung, nachvollziehbare Freigabegründe
und Erhalt von Einschränkungen; die Zahl offener Punkte allein ist kein Qualitätsmaß.
Der Wassertext bleibt ein Regressionstest mit dokumentierter Modellgrenze.
Original-Prüflisten und Wissensdatenbank wurden nicht verändert.

### Übertragbarkeitstest mit neuem Sandtext

Der nächste bisher nicht verwendete Text hatte 679 Wörter und wurde unverändert
in fünf Abschnitten mit `qwen3.5:9b`, `--chunk-size 1600 --auto-review --review`
analysiert. Der Gedächtnisabgleich verwendete eine Kopie der bestehenden Datenbank.
Die Produktregeln wurden für diesen Test nicht angepasst.

Erster Lauf, 127,279 Sekunden:

```text
Endstand der Prüfliste nach Zusammenführung: 5 bestätigt, 44 abgelehnt, 4 offen
Gedächtnisabgleich: 4 neu, 2 an Vorwissen angebunden, 3 unklar
```

Offen blieben drei Vorschläge `Wind/Wellen/Gletscher --BEWEGT--> Material` und
die Eigenschaft der recht gleichmäßigen Körnung vieler Wüstensande. Die fünf
automatischen Bestätigungen sind vorläufige Review-Ergebnisse, keine abschließend
geprüften Freigaben.

Eine zusätzliche getrennte Diagnose dieser fünf Bestätigungen beanstandete zwei
Kompositionsaussagen über Wüsten (`BESTEHT_AUS` zu Felsflächen beziehungsweise Geröll).
Die Quelle spricht von mehreren Landschaftsformen und von „vielen“ Landschaften;
die vorgeschlagenen Kanten behalten diesen Umfang nicht. Das Modell begründete
seine Beanstandung teilweise mit angeblicher Ausschließlichkeit von `BESTEHT_AUS`.
Diese Begründung ist selbst zu grob: Die Relation bedeutet nicht automatisch
„besteht ausschließlich aus“. Maßgeblich bleiben Umfang und Satzrollen der Quelle.
Die drei übrigen Diagnoseurteile waren positiv mit `0.95`, ohne Freigabe durch
die eng begrenzte Belegregel. Es wurde kein vollständiger Gesamtaudit durchgeführt,
weil der ursprüngliche Review noch offene Punkte hat.

Neun separat gegen den Originaltext geprüfte Stellen zeigen sowohl funktionierende
Sperren als auch Wissensverlust:

| Quelleninhalt | Beobachtung |
| --- | --- |
| Größenbereich 0,063 bis 2 Millimeter | Intervall extrahiert, aber blockiert; Bereich und Fachkontext müssen zusammen erhalten bleiben |
| Mögliches Sprengen beim Gefrieren | Nur das Eindringen von Wasser in Spalten wurde behalten |
| Sand besteht besonders häufig aus Quarz | Unqualifizierte Aussage korrekt gesperrt; die eingeschränkte Aussage fehlt |
| Sand kann Feldspat oder Glimmer enthalten | Unbedingtes `ENTHAELT` gesperrt; die mögliche Zusammensetzung fehlt |
| Eisenverbindungen können Körner färben | Kein entsprechender Kandidat |
| Pflanzen bremsen Wind | Unpassend gebundener Relationsvorschlag gesperrt |
| Sand wird für Beton, Mörtel und Straßen verwendet | Belegbare Verwendung blockiert, weil der Bezug „Er“ zu „Sand“ über die Satzgrenze fehlt |
| Nicht jeder Wüstensand ist grundsätzlich unbrauchbar | Keine pauschale Unbrauchbarkeit gelernt; die differenzierte Eignung ebenfalls nicht erfasst |
| Entnahme über der natürlichen Nachlieferung | Unvollständige mögliche Folgen gesperrt; Vergleichsbedingung nicht abgebildet |

Zusätzlich verliert die vorläufig bestätigte Kausalaussage zur Verwitterung das
Wort „viele“ aus „Viele Sandkörner …“. Die automatische Diagnose hat diese Auslassung
nicht beanstandet. Eine niedrige Zahl offener Punkte genügt daher nicht als
Qualitätsnachweis; ebenso bedeutet eine technische Ablehnung nicht, dass der
Originaltext eine falsche Aussage enthält.

Entscheidung für den nächsten Entwicklungsschritt: zunächst beim Sandtext bleiben.
Priorität haben der Geltungsumfang von Mengen-/Häufigkeitswörtern und korrekte
Satzrollen, danach eindeutige Nachbarsatzbezüge und Größenbereiche. Die Schutzregeln
sollen eingeschränkte Aussagen möglichst vollständig abbilden statt nur verwerfen.

Prüfliste und Diagnose liegen getrennt unter `build/sand-validation-20261130/`
(`76fe6292111d09a4ca9f.review.json` im Unterordner `reviews`, außerdem
`accepted-diagnostic.json`, `source-checks.json` und `evaluation.json`).
Die Originaldatenbank blieb bytegleich. Auch auf der Testkopie wurden keine
Knoten, Kanten oder Belege hinzugefügt. Es wurde nichts gelernt.

### Sandtext: Umfang, Satzrollen und Verwendungsbezüge

Die anschließende Härtung ergänzt drei Aussageeigenschaften: `frequency`,
`subject_quantifier` und `object_quantifier`. Dadurch werden „viele“ und „besonders
häufig“ weder gestrichen noch zu zusätzlichen Begriffsknoten. Der Bezug folgt der
Richtung der gespeicherten Kante:

```text
Verwitterung von Gestein --VERURSACHT--> Sandkörner
  qualifiers: {"object_quantifier":"many"}
Sand --BESTEHT_AUS--> Quarz
  qualifiers: {"frequency":"particularly_often"}
Wüstensande --BESITZT--> recht gleichmäßige Körnung
  qualifiers: {"subject_quantifier":"many"}
```

Der ausdrücklich genannte Größenbereich behält `0,063`, `2`, `Millimetern` und
`condition="In der Geologie"`. Es erfolgen keine Umrechnung, Rundung oder Annahme
über eingeschlossene Grenzen. Der Bereich bleibt zunächst ein Begriff mit
wörtlichem Zahlenbereich, kein numerisch abfragbares Intervall.

Begrenzte Nachbarsatzmuster verbinden einen ausdrücklich genannten Rohstoff,
Werkstoff oder Baustoff mit „Er/Es wird … für … verwendet“. Der Originalbeleg
einschließlich Bezugssatz bleibt sichtbar. Mehrdeutige Bezüge, Absatzwechsel,
Negationen und abweichende Modalität erfüllen diese Regel nicht. Die Regeln
verwenden keine Liste bestimmter Stoffe; Gegenbeispiele enthalten andere Themen.

Die beiden unzulässigen Wüsten-Kompositionsaussagen werden jetzt deterministisch
abgelehnt. Ziele aus einem anderen Prädikat oder einer fremden, ausdrücklich
zugeordneten Zusammensetzung dürfen nicht übernommen werden. Eine explizite
Komponentenliste nach einem Doppelpunkt bleibt dagegen zulässig.

Erneute Prüfung der unveränderten 53 Kandidaten mit Prüfprompt v53, ohne neue
Extraktion und ohne Lernen, in **41,723 Sekunden**:

```text
Re-Review 94d7397b681b322c8405: 3 offen / 53 gesamt
  Erneute Extraktionen: 0
  Aus dem Originalbeleg ergänzt: 9 Kandidaten
Endstand: 9 bestätigt, 41 abgelehnt, 3 offen
```

Die drei offenen Kandidaten bleiben `Wind/Wellen/Gletscher --BEWEGT--> Material`.
Weder eine neue Relation noch der unbestimmte Gegenstand wurden automatisch
freigegeben. Die neun Bestätigungen sind weiterhin vorläufig.

Eine getrennte Diagnose der neun Bestätigungen mit Auditprompt v14 ergibt
**acht bestandene Einzelprüfungen**. Bei `Wasser --DRINGT_EIN_IN--> Spalten`
urteilt das Modell positiv mit `0.95`; ohne passenden vollständigen Belegnachweis
reicht das nicht für die allgemeine Schwelle `0.98`. Dieser Punkt bleibt für die
Abschlussprüfung ungeklärt. Die Prüfliste wurde durch die Diagnose nicht verändert.
Ein Gesamtaudit und ein Lern-Commit wurden nicht durchgeführt.

Die vorherige Diagnose mit v13 hatte die Verwendung für Straßen fälschlich als
Rollenfehler abgelehnt. Die Relationsbeschreibung stellt jetzt ausdrücklich klar,
dass `WIRD_VERWENDET_FUER` auch genannte Produkte und Infrastruktur als Zweck
zulässt; ein Materialfunktionsbegriff ist nicht erforderlich. Der Beleg muss die
konkrete Verwendung weiterhin ausdrücklich nennen. Es wurde kein Modellwert erhöht.

37 gezielte Qualifier-Tests, die Ingestion-Tests, der vollständige Windows-Neubau
mit Tests sowie Release- und Pakettest bestehen. Nach der letzten Verschärfung
der Satzrollenprüfung wurden die 37 gezielten Tests, Ingestion-, Release- und
Pakettest erneut erfolgreich ausgeführt. SQLite bleibt Schema 2; es ist keine
weitere physische Schemaänderung notwendig. Qualifizierte Aussagen behalten ihre
eigenen Kanten und Belege beim Speichern, Zusammenführen und Anzeigen.

Die Artefakte liegen unter `build/sand-hardening-20261130/`:
`94d7397b681b322c8405.review.json`, `accepted-diagnostic-final.json` und
`deterministic-check.json`. Die Originaldatenbank und ihre Datensatzzahlen bleiben
unverändert. Die Verbesserungen sind noch kein Nachweis vollständiger Extraktion:
die übrigen Abdeckungslücken des ersten Sandtests bestehen weiterhin. Nächster
Schritt bleibt der Sandtext mit den offenen Bewegungsbeziehungen und dem
verbleibenden Konfidenzfall, bevor ein weiterer Text die Testreihe erweitert.

### Bewegungsrelation und Abschlussprüfung des Sandtexts

`BEWEGT` ergänzt den Katalog als gerichtete, positive und nicht transitive
physische Bewegung. `bewegen` ist eine grammatische Variante derselben Relation.
Der bewegende Gegenstand steht am Anfang, der bewegte Gegenstand am Ende:

```text
Quelle: Der Motor bewegt den Wagen.
Motor --BEWEGT--> Wagen
```

Eine Liste wie „Wind, Wellen und Gletscher bewegen Sand“ bindet die drei
Ausgangsknoten an dasselbe ausdrücklich benannte Ziel. Die tatsächliche Quelle
sagt jedoch „Material“. Die drei Kandidaten werden daher technisch abgelehnt,
ohne „Material“ durch Sand oder Gesteinsbruchstücke zu ersetzen. Das ist keine
Behauptung, der Quellsatz sei falsch: Er liefert für diesen Lernpfad keinen
hinreichend bestimmten Gegenstand. Richtung, Negation, Modalität, Bedingungen,
Selbstbewegung und fremde Prädikate dürfen dabei nicht verloren gehen.

Ein unabhängiger lokaler Kontrolltest mit `qwen3.5:9b` fand eine weitere Grenze:
Das Modell akzeptierte neben Motor/Wagen und Kurbel/Platte auch „Musik bewegt
Menschen“ mit `1.0`, obwohl der Katalog physische Bewegung verlangt. Deshalb
bleibt `BEWEGT` im endgültigen Prüfprompt v55 **von unbeaufsichtigter Freigabe
ausgeschlossen**. Benannte Kandidaten bleiben zur menschlichen Semantikprüfung
offen; unbestimmte Ziele werden bereits vorher gesperrt. Es gibt keine Ausnahme
für ein hohes Modellurteil. Der erneute Kontrolllauf bestätigt diese Sperre bei
allen drei Kandidaten. Das ist eine dokumentierte Grenze, keine vollständige
automatische Lösung der Mehrdeutigkeit.

Für `DRINGT_EIN_IN` gibt es dagegen einen eng begrenzten vollständigen
Satznachweis. Beispiel:

```text
Wasser dringt in Spalten ein und kann beim Gefrieren das Gestein sprengen.
Wasser --DRINGT_EIN_IN--> Spalten
```

Die erste Teilaussage ist ausdrücklich behauptet. Die zweite Handlung hat ihre
eigene Möglichkeit und Bedingung; sie wird durch diesen Nachweis nicht als sichere
Folge gespeichert. Ein Beleg mit Verneinung, fehlender Einschränkung, falscher
Richtung oder einem anderen Satzanschluss erhält diesen Nachweis nicht. Der
unveränderte vollständige Beleg bleibt gespeichert. Ein positives und konsistentes
Audit-Urteil ab `0.95` kann zusammen mit diesem Nachweis genügen; negative Urteile,
Fehlercodes, niedrigere Modellwerte und eine strengere Benutzerschwelle bleiben
bindend. Die allgemeine Schwelle ist weiterhin `0.98`.

Die isolierte Sand-Prüfliste `9df9e2f7ef2f1b161ebc` entstand mit Review v54 und
Audit v15, noch vor der zusätzlichen v55-Sperre für benannte Bewegungsziele.
Diese spätere Sperre betrifft keinen ihrer neun bestätigten Kandidaten; die drei
unbestimmten Bewegungsziele waren schon technisch abgelehnt. Der Re-Review dauerte
**41,348 Sekunden** und lieferte 9 Bestätigungen, 44 Ablehnungen und 0 offene
Punkte, ohne neue Extraktion. Anschließend wurde erstmals der vollständige
Abschlussaudit dieser Sand-Prüfliste ausgeführt, in **18,096 Sekunden**:

```text
Abschlussprüfung 9df9e2f7ef2f1b161ebc: 7 unauffällig, 2 wieder geöffnet
  Durch lokale Modellprüfung erkannt: 2
  Offene Audit-Punkte müssen bearbeitet oder abgelehnt werden.
Endstand: 7 bestätigt, 44 abgelehnt, 2 offen
```

Die Eindring-Aussage bestand mit Modellkonfidenz `1.0`; die zusätzliche
`0.95`-Belegroute wurde in diesem Live-Lauf nicht benötigt. Zwei andere Aussagen
wurden wegen fehlerhafter Beschreibungen der Kandidaten durch das Modell geöffnet:

- `Verwitterung von Gestein --VERURSACHT--> Sandkörner`, mit
  `object_quantifier=many`: Der Audit behauptet eine vertauschte Richtung, obwohl
  der Kandidat die vom Modell selbst beschriebene richtige Richtung besitzt.
- `Wüstensande --BESITZT--> recht gleichmäßige Körnung`, mit
  `subject_quantifier=many`: Der Audit behauptet, die Mengenangabe stehe im
  Knotennamen. Tatsächlich steht sie bereits getrennt in `qualifiers`.

Diese negativen Modellurteile wurden nicht überstimmt oder durch Wiederholen bis
zur Freigabe ersetzt. Die Prüfliste ist **nicht commitfähig**. Die nächsten
Prüfpunkte sind die zuverlässige Interpretation der Kandidatenstruktur und die
Konsistenz solcher Audit-Begründungen. Dafür bleibt zunächst derselbe Sandtext
aktiv. Null offene Punkte vor dem Audit sind kein Qualitätsnachweis; auch die
fehlenden Abdeckungshinweise dieses Audits beweisen keine vollständige Extraktion.

Der vollständige Windows-Neubau einschließlich C++-, MCP-, Ingestion-, Abruf-,
Migrations-, Visualizer-, Release- und Pakettests besteht. Nach der letzten
Bewegungssperre bestehen erneut alle 42 gezielten Tests und die Ingestion-Tests.
Gegenbeispiele umfassen andere Stoffe, technische Bewegung, falsche Richtung,
Möglichkeit, Bedingungen und ausdrücklich positive Modellfehlurteile.

Artefakte: `build/sand-motion-20261130/9df9e2f7ef2f1b161ebc.review.json`,
`motion-smoke.json` (Befund vor der Sperre), `motion-smoke-v55.json` (Kontrolle
danach) und `integrity-check.json`. Die echten Wissensdaten bleiben unverändert;
weder Original noch Testkopie haben neue Knoten, Kanten oder Belege erhalten.

### Audit-Konsistenz bei Richtung und Mengenangaben

Am 1. Dezember 2026 wurden die beiden wieder geöffneten Sand-Aussagen gezielt
bearbeitet. Der Fehler lag in der Modellinterpretation der Kandidatenfelder:
Die Richtung war bereits korrekt, und `subject_quantifier=many` erreichte den
Auditor als getrennte Aussageeigenschaft. Die Begründungen beschrieben diese
Felder dennoch anders als tatsächlich übergeben.

Der endgültige Audit v20 ergänzt genau eine unabhängige Nachprüfung bei einem
eng erkannten Strukturwiderspruch. Voraussetzung sind eine unveränderte Aussage,
ein vollständiger wörtlicher Satznachweis einschließlich aller Eigenschaften,
passende Einwände und alle normalen Schutzprüfungen. Unterstützt sind:

- Einwand einer vertauschten Richtung bei nachgewiesener gerichteter Aussage.
- Einwand einer Mengenangabe im Knotennamen, obwohl sie getrennt gespeichert ist.
- Einwand einer fehlenden Menge, obwohl genau das genannte Mengenfeld samt
  Quellenbeleg vorhanden ist. Eine fehlende oder falsche Menge erfüllt die Regel nicht.

Andere Einwände, etwa fehlende Bedingungen, schließen diesen Weg aus. Ebenso
bleiben falsche Endpunkte, verlorene Eigenschaftswörter, abweichende Modalität,
widersprechende Relationsmetadaten und nicht belegte Ausschnitte gesperrt.

Die Einzelprüfung erhält eine kompakte Darstellung und den vollständigen Beleg:

```json
{
  "source_node_name": "Wüstensande",
  "edge": {"relation": "BESITZT", "qualifiers": {"subject_quantifier": "many"}},
  "target_node_name": "recht gleichmäßige Körnung"
}
```

Diese Ansicht wird mechanisch aus den vorhandenen Feldern gebildet. Sie enthält
keine neue Aussage. Die frühere Modellantwort, Reparaturgeschichte und größere
Nachbarsatzausschnitte werden nicht mitgesendet. Die Prüfanweisung unterscheidet
Graphrollen von grammatischen Rollen und eine eigenständige Teilaussage von
anderen Prädikaten desselben Satzes. Eine kurze vollständige Begründung ist nötig;
auch deutsche widersprüchliche Begründungen verhindern eine positive Freigabe.

Eine erneute Ablehnung, Unsicherheit, fehlerhafte Ausgabe oder ein Verbindungsfehler
bleiben offen. Nach diesem Versuch gibt es im selben Audit keine angehängte
weitere semantische Nachprüfung. Ein positives zweites Urteil muss die bisherigen
Freigaberegeln erfüllen. Die allgemeine Schwelle `0.98`, der eng begrenzte
vollständige Belegnachweis ab `0.95` und höhere Benutzerschwellen bleiben erhalten.
Beide Modellwerte werden unverändert protokolliert.

Entwicklungstests mit den gespeicherten Fehlurteilen zeigten zunächst weitere
Missverständnisse und eine unvollständige Modellbegründung. Diese Zwischenstände
bleiben als Diagnoseartefakte erhalten. Die kompakte Darstellung mit vollständiger
Kurzbegründung löste beide Originalfälle im isolierten Kontrolllauf auf. Der
anschließende Gesamtaudit zeigte weitere Meldungsvarianten derselben übersehenen
Mengenangabe; deshalb prüft die endgültige Erkennung auch den Widerspruch zwischen
behaupteter fehlender Menge und vorhandenem, vollständig belegtem Mengenfeld.
Das ist eine Änderung der Prüfregel zwischen Entwicklungsläufen. Innerhalb eines
Produkt-Audits bleibt es bei höchstens einem semantischen Zusatzversuch je Aussage.

Die offenen Punkte wurden mit `review recheck --pending-only` geprüft; die übrigen
Entscheidungen blieben jeweils erhalten. Es gab keine neue Textextraktion. Der
abschließende Re-Review dauerte **2,670 Sekunden**, der vollständige Audit
**15,184 Sekunden**:

```text
Abschlussprüfung 342dd154559b9e77172c: 9 unauffällig, 0 wieder geöffnet
  Durch vollständige Belegprüfung freigegeben: 3 (positives Modellurteil ab 0.95; Modellwert unverändert)
  Kandidatenstruktur unabhängig nachgeprüft: 1 (höchstens einmal je Aussage)
  Abschlussprüfung bestanden; atomarer Commit ist freigegeben.
Endstand: 9 bestätigt, 44 abgelehnt, 0 offen
```

Im tatsächlichen Gesamtlauf beanstandete das Modell die Wüstensand-Mengenangabe
zunächst mit Konfidenz `1.0`. Die unabhängige Einzelprüfung bewertete die vollständige
Aussage positiv mit `0.95`; zusammen mit dem vollständigen Belegnachweis erfüllte
sie die bestehenden Regeln. Der ursprüngliche Einwand und das zweite Urteil stehen
unter `quality_audit.structure_recheck`. Die Ursache-Wirkungs-Aussage bestand
bereits im ersten Audit-Schritt.

Die Prüfliste ist gegen Audit v20 freigegeben. **Es wurde kein Lern-Commit ausgeführt.**
Die echte Wissensdatenbank und die Testkopie haben weiterhin 1202 Knoten, 919 Kanten
und 931 Belege. Die echte Datei blieb bytegleich; auch die ursprüngliche Prüfliste
wurde nicht verändert.

Alle 49 gezielten Tests und die vollständigen Ingestion-Tests bestehen. Die
Kontrollen umfassen echte Richtungsfehler, fehlende oder falsch zugeordnete Mengen,
fehlende Bedingungen, andere Themen, erneute Ablehnungen, API-Fehler, unvollständige
Antworten, höhere Schwellen und das Verbot verketteter Nachprüfungen. Release- und
Pakettest wurden ebenfalls erfolgreich ausgeführt. Der C++-Core blieb in diesem
Schritt unverändert.

Die Artefakte liegen unter `build/sand-audit-consistency-20261201/`:
`342dd154559b9e77172c.review.json`, die `recorded-objection-replay*.json`-Diagnosen,
Zwischen-Prüflisten und `integrity-check.json`. Diese Prüflisten gehören zum
isolierten Testverzeichnis, nicht zum normalen Ingestion-Verzeichnis.

Die beiden konkreten Audit-Probleme sind damit im regulären Ablauf gelöst. Jetzt
ist ein neuer, kurzer Text aus einem anderen Thema sinnvoll. Die neun Freigaben
beweisen weder vollständige Extraktion des Sandtexts noch allgemeine Zuverlässigkeit
des lokalen Modells. Die Bewegungsrelation bleibt aus dem zuvor dokumentierten
Grund zur menschlichen Semantikprüfung offen.

### Übertragungstest mit einem neuen Eistext

Am 3. Dezember 2026 wurde ein neuer Text mit 672 Wörtern auf einer separaten
Datenbankkopie getestet. Der Programmstand blieb unverändert: Extraktion v41,
Review v56, Audit v20; lokales Modell `qwen3.5:9b`, Abschnittsgröße 1600 Zeichen.
Der Test enthält keine Anpassung der Regeln an den Eistext und keinen Lern-Commit.

Der Aufruf entspricht dem normalen Lernablauf, mit einem eigenen Testverzeichnis
für Datenbank, Prüflisten und Aktivitätsdateien:

```powershell
.\scripts\analyze.ps1 file <Eistext-Datei> --analyzer ollama --ollama-model qwen3.5:9b --ollama-timeout 900 --chunk-size 1600 --auto-review --review
```

```text
Abschnitte: 5
Endstand der Prüfliste: 6 bestätigt, 27 abgelehnt, 4 offen
Doppelte Kandidaten zusammengeführt: 8
Abdeckungsprüfung: 2 Quellsätze in 1 gezielten Nachlauf
Gedächtnisabgleich: 8 neu, 3 an Vorwissen angebunden
Laufzeit gesamt: 00:01:37.449 (97.449 Sekunden)
```

Die Zähler beschreiben Kandidaten und Modellentscheidungen, keine gemessene
Vollständigkeit oder fachliche Wahrheitsquote. Insbesondere sind abgelehnte
Kandidaten nicht mit falschen Aussagen im Originaltext gleichzusetzen.

Nachvollziehbar erfasst wurden beispielsweise die Entstehung von Meereis durch
Gefrieren von Meerwasser, der Einfluss der Eisflächen auf das Klima und der
Beitrag schmelzenden Landeises zum Meeresspiegelanstieg. Die bekannten Knoten
`Wasser` (24), `Meereis` (822) und `Klima` (732) wurden beim Abgleich erkannt;
der Wasser-Kandidat wurde anschließend wegen der falschen Unterart-Relation abgelehnt.

Die vier offenen Kandidaten zeigen unterschiedliche Darstellungsprobleme:

| Kandidat | Fehlende oder ungeklärte Information |
| --- | --- |
| Süßwasser — BESITZT → Dichte | Das Maximum und die Bedingung „bei ungefähr vier Grad Celsius“ fehlen. |
| Viele kleine Luftblasen — STREUT → Licht | Mengenangabe steht im Knotennamen; die Bindung an koordinierte Subjekte muss erhalten bleiben. |
| Eisberge — BESTEHT_AUS → Süßwassereis | „überwiegend“ wurde nicht als Einschränkung dargestellt. |
| Bereits schwimmendes Meereis — VERAENDERT_KAUM → Meeresspiegel | Neuer Relationsvorschlag; „beim Schmelzen“ und „kaum unmittelbar“ sind noch nicht sauber abgebildet. |

Der vollständige Audit ist mit offenen Kandidaten nicht zulässig. Deshalb wurde
nur die bereits bestätigte Teilmenge separat und ohne Änderung der Prüfliste
diagnostiziert. Das Modell bewertete alle sechs Belege positiv mit jeweils `0.95`.
Keine Aussage erfüllte in diesem Lauf die bestehende allgemeine Audit-Schwelle
`0.98` oder den engeren vollständigen Belegnachweis. **Die Teilmengen-Diagnose ist
kein bestandener Gesamtaudit und keine Lernfreigabe.** Sie dauerte 7,418 Sekunden.

Die manuelle Gegenprüfung zeigt zudem Gründe, nicht einfach die Schwelle zu senken:
Bei „Schnee streut Licht“ wurde das im Beleg genannte Subjekt „seine vielen
Kristallflächen“ auf das Ganze erweitert. Bei dunklem Meerwasser ging die
vergleichende Aussage „mehr Strahlungsenergie“ verloren. Für „Risse“ ist außerdem
der Geltungsbereich von „viele kleine Luftblasen und Risse“ zu klären. Die positiven
Modellurteile lösen diese Fragen nicht auf.

Auch wichtige Informationen fehlen in der bestätigten Teilmenge: Eis als feste
Form von Wasser, der Gefrierpunkt unter normalem Luftdruck, die ungefähre
Volumenzunahme um neun Prozent und die Wärmeaufnahme beim Schmelzen. Das hat
mehrere Ursachen: falsche Kandidaten, fehlende strukturierte Bedingungen und
zu enge Prüfregeln. Beispielsweise wird „dunkler Boden“ fälschlich als abgetrennter
Teil einer Aufzählung behandelt, obwohl die Wortgruppe ein eigenes Hauptwort hat.
„Schmelzendes Eis nimmt Wärme auf“ wird wegen der Umformulierung des Belegs
„Beim Schmelzen nimmt Eis Wärme ... auf“ abgewiesen. Das sind konkrete
Ansatzpunkte für allgemeine Verbesserungen, keine Gründe für eine pauschale Freigabe.

Ein zusätzliches Problem betrifft das bereits gespeicherte Gedächtnis:
Bei zwei Licht-Kandidaten scheitert der Abgleich an einem älteren Relationsnamen
mit ungültigen UTF-8-Bytes. Eine schreibgeschützte Untersuchung der Testkopie fand
104 betroffene Kanten mit 58 unterschiedlichen Relationsnamen; die geprüften
Knotennamen sind gültiges UTF-8. Die Ausgabe `8 neu` enthält auch Kandidaten ohne
erfolgreichen Abgleich und darf deshalb nicht als acht nachgewiesen neue Aussagen
gelesen werden. Die Daten wurden nur untersucht, nicht repariert oder umkodiert.

Die nächsten Arbeiten sollten zuerst den Gedächtnisabgleich und seine Meldung bei
Lesefehlern absichern. Danach folgen allgemein formulierte Regeln für
Eigenschaftsträger, Bedingungen, Vergleiche und Mengen in Aufzählungen. Der Eistext
bleibt als unveränderter Vergleichsfall erhalten; ein neuer Text ist dafür noch
nicht nötig.

Artefakte: `build/ice-validation-20261203/`, insbesondere
`reviews/fba6eced1d0db715e1b5.review.json`, `accepted-subset-diagnostic.json`,
`encoding-findings.json`, `baseline.json` und `integrity-check.json`.
Quelltext-SHA256: `f1b5661196e129ed80c2e2cd1983ff4066e06c2256afe67379997663b1868ac4`.
Die echte Wissensdatenbank blieb bytegleich. Original und Testkopie haben weiterhin
1202 Knoten, 919 Kanten und 931 Belege; auch die ursprüngliche Prüfliste blieb
durch die Zusatzdiagnose unverändert.
Der Programmcode blieb unverändert.

### Reparatur des Gedächtnisabgleichs bei älteren Umlautdaten

Der anschließende Arbeitsschritt am 3. Dezember 2026 behebt den Lesefehler aus dem
Eistest. Relationsnamen werden beim Abgleich gezielt als Bytes gelesen. Gültiges
UTF-8 bleibt unverändert; für einzelne ältere Windows-Bytes von `ÄÖÜäöüß` gibt es
eine begrenzte Kompatibilität. Betroffene Kanten stehen in `encoding_warnings`
und werden in der Fortschrittsanzeige gemeldet. Unbekannte beschädigte Bytes
werden nicht ersetzt und Kanten nicht still ausgelassen. Ihre Abfrage bleibt
ausdrücklich `unavailable`.

Der gesamte Abgleich bleibt schreibgeschützt. Die Kompatibilität verändert weder
die Kantenidentität noch die Relationsbedeutung und erzeugt keine Aliasse oder
zusätzlichen Belege. Ein exakter Vergleich wird dadurch nicht auf ähnlich
geschriebene Relationsnamen ausgeweitet. Es handelt sich um eine Reparatur des
Lesewegs, nicht um eine Umschreibung der historischen Datenbank.

Das Gedächtnisformat ist jetzt `nss-memory-context/2`, der Zweitprüfprompt v57.
`unavailable` und `disabled` sind getrennte Zustände. Ein Modell kann einen
fehlgeschlagenen Abgleich nicht mehr mit einer angeblichen Neuheit oder
Bestätigung überschreiben. Auch die Zähler und interaktive Anzeige alter Reviews
erkennen den gespeicherten Ausfall. Die Prüfung gegen den Quelltext und die
bisherigen Freigabeschwellen bleiben unverändert. Die neuen Versionskennungen
verhindern die Wiederverwendung des alten Abgleichs als aktuelles Prüfergebnis.

Kontrolle an allen elf zuvor abgeglichenen Eis-Kandidaten auf einer Datenbankkopie:

```text
Lesefehler vorher: 2
Lesefehler nachher: 0
Alle 104 betroffenen alten Relationswerte erfolgreich gelesen
Risse / Licht: an Vorwissen angebunden, vorhandener Knoten Licht = 4
Viele kleine Luftblasen / Licht: an Vorwissen angebunden, vorhandener Knoten Licht = 4
```

Ein regulärer Re-Review derselben gespeicherten Kandidaten mit `qwen3.5:9b`
bestätigt den funktionierenden Abgleich, ohne neue Extraktion:

```text
Re-Review 3/5: Gedächtnisabgleich (0 exakt, 3 mit Nachbarwissen)
Re-Review 3/5: Alte Umlautkodierung bei 1 Bestandskanten nur beim Lesen berücksichtigt
Re-Review 822cfab60f592a19ab3a: 3 offen / 37 gesamt
Erneute Extraktionen: 0
Endstand: 4 bestätigt, 30 abgelehnt, 3 offen
Gedächtnisabgleich: 6 neu, 5 an Vorwissen angebunden, 0 nicht verfügbar
Laufzeit Re-Review: 00:00:40.908 (40.908 Sekunden)
```

Die Änderung der inhaltlichen Modellurteile ist kein Nachweis höherer
Extraktionsqualität. Besonders die Ablehnung einzeln genannter Luftblasen bzw.
Risse aufgrund ihrer Aufzählung bleibt fachlich zu untersuchen. Offen bleiben
die Dichtebedingung, die überwiegende Zusammensetzung und die eingeschränkte
Meeresspiegelwirkung. Auch der verlorene Vergleich bei dunklem Meerwasser ist
noch nicht behoben. Es wurde deshalb kein Gesamtaudit oder Lern-Commit ausgeführt.

56 gezielte Tests und die vollständigen Ingestion-Tests bestehen. Die neuen
Regressionstests prüfen gültiges UTF-8, gemischte Kodierung, die begrenzten
Windows-Zeichen, unbekannte Beschädigungen, gesperrte/fehlende/unvollständige
Datenbanken, unveränderte gespeicherte Bytes, Modellfehlklassifikationen sowie
Zähler und Anzeige alter Prüflisten. Der C++-Core blieb unverändert.

Artefakte: `build/ice-memory-20261203/memory-comparison.json`,
`reviews/822cfab60f592a19ab3a.review.json` und `integrity-check.json`.
Die echte Wissensdatenbank, der ursprüngliche Eistext und die Ausgangsprüfliste
bleiben unverändert.

### Bedingungen, Anteile und Wirkungsumfang im Eistext

Der nächste Arbeitsschritt am 3. Dezember 2026 bildet die drei offenen
Einschränkungen strukturiert ab. Beispielhafte Darstellung der Aussagen:

```text
Süßwasser --BESITZT--> größte Dichte
  condition: bereits vor dem Gefrieren; bei ungefähr vier Grad Celsius
Eisberge --BESTEHT_AUS--> Süßwassereis
  proportion: predominantly
Bereits schwimmendes Meereis --VERAENDERT--> Meeresspiegel
  condition: beim Schmelzen; degree: barely; effect_scope: direct
```

Ein überwiegender Anteil ist keine Häufigkeit und keine erfundene Prozentzahl.
„Kaum unmittelbar“ bedeutet weder „gar nicht“ noch eine Aussage über sämtliche
mittelbaren Wirkungen. Die neue Relation `VERAENDERT` ist gerichtet und nicht
transitiv. `VERAENDERT_KAUM` wird nur mit passendem Quellbeleg zerlegt, nicht als
allgemeiner Alias eingeführt. Schema 2 und `nss-learn/2` bleiben unverändert;
der Core und die Darstellung im Visualizer wurden entsprechend erweitert.

Die begrenzte Quellenprüfung erhält außerdem Mengenbezüge bei Streuung:
„Viele kleine Luftblasen“ wird zu `kleine Luftblasen` mit
`subject_quantifier=many`. Der Bezug derselben Menge auf die anschließend
genannten Risse bleibt uneindeutig. Aus streuenden Kristallflächen wird keine
unbedingte Aussage über ihren gesamten Besitzer. Aufnahmen von „mehr
Strahlungsenergie“ bleiben ohne korrekt abgebildeten Vergleich gesperrt.

Ein erster frischer Test nach diesen Änderungen ließ die maximale Dichte noch
aus. Deshalb ergänzt NSS nun übersehene, vollständig belegbare qualifizierte
Aussagen anhand enger Satzmuster als `literal_qualified_source`. Die falsche
Modellausgabe bleibt separat erhalten. Die Ergänzung benötigt die gewöhnliche
Zweitprüfung und den Abschlussaudit; Freigabeschwellen wurden nicht gesenkt.
Es gibt keinen zusätzlichen Extraktionsaufruf. Die Muster werden auch mit
Materialeigenschaften, Bauteilen, Salz und Partikeln geprüft und erlauben keine
allgemeine Auflösung beliebiger Pronomen oder Genitivformen.

Ein Speichern-und-Abrufen-Test deckte außerdem unterschiedliche Namensschlüssel
zwischen Python und Core auf. Der Gedächtnisabgleich verwendet jetzt dieselbe
ASCII-/Umlautnormalisierung wie der Core. `SÜẞWASSER` findet `Süßwasser`, während
`Maße` und `Masse` sowie Vollbreiten- und ASCII-Zeichen getrennt bleiben. Es
werden keine Datenbanknamen umgeschrieben oder Aliasse angelegt.

Messwerte mit `qwen3.5:9b`, fünf Abschnitten und einer isolierten Datenbankkopie:

| Prüfung | Bestätigt | Abgelehnt | Offen | Laufzeit |
|---|---:|---:|---:|---:|
| Vorhandene 37 Kandidaten erneut prüfen, ohne Extraktion | 7 | 30 | 0 | 27,862 s |
| Vollständiger Abschlussaudit dieser sieben Aussagen | 7 bestanden | 0 zurückgestellt | 0 | 13,259 s |
| Erster frischer Lauf vor Ergänzung übersehener Aussagen | 5 | 33 | 0 | 69,001 s |
| Abschließender frischer Lauf mit Ergänzung | 6 | 32 | 1 | 78,503 s |

Der abschließende frische Lauf enthält alle drei oben gezeigten Aussagen.
Sein neuer offener Kandidat lautet `Salzwasser --VERAENDERT--> Gefrierpunkt`.
Die Quelle nennt hingegen gelöste Stoffe als mögliche Ursache einer Veränderung
und beschreibt danach die niedrigere Gefriertemperatur von Salzwasser. Das
Modellurteil benennt den falschen Verursacher, bricht aber in seiner Erklärung
ab. NSS hält den Kandidaten deshalb zur Prüfung offen. Für diese neue Prüfliste
wurde kein Gesamtaudit durchgeführt. Der bestandene Audit der älteren Liste
gilt ausschließlich für deren sieben Aussagen.

Die Ergebnisse belegen keine vollständige Textabdeckung. Insbesondere blieb
beim Audit der älteren Liste ein Abdeckungshinweis zu „Eis entsteht nicht nur
durch das Gefrieren einer Wasserfläche“ ohne sicher ergänzbare Aussage. Noch
nicht abbildbare Vergleiche werden weiterhin gesperrt.

Aktuelle Kennungen: Extraktion `nss-ollama-de-v43`, Zweitprüfung
`nss-ollama-review-de-v59`, Audit `nss-quality-audit-de-v21`. Der erste Re-Review
und der erste frische Lauf verwendeten noch v42/v58; der abschließende frische
Lauf verwendet v43/v59. Das Gedächtnisformat bleibt `nss-memory-context/2`.

68 gezielte Tests bestehen. Die vollständige Build-/Testsuite einschließlich
Core, Ingestion, MCP, Antworten, Aktivierung, Datenbankverwaltung, Lern-Batches,
Benchmarks, Release-Ende-zu-Ende, Paketierung, Migration und Visualizer besteht
ebenfalls. Nach einer letzten Eingrenzung der Satzmuster wurden alle 68 gezielten
Tests erneut erfolgreich ausgeführt. Die Tests prüfen auch Qualifier-Identität,
Rollback bei ungültigen Kombinationen, Recall, Antwortanzeige und exakte
Gedächtnistreffer nach dem Speichern in temporären Datenbanken.

Artefakte unter `build/ice-qualifiers-20261203/`:

- `reviews/349bf41266ac360c2a7f.review.json`: erneute Prüfung mit bestandenem Audit;
- `reviews/96386de919c1cb070c42.review.json`: erster frischer Lauf;
- `reviews/d78a60efb8e93b32af65.review.json`: abschließender frischer Lauf;
- `integrity-check.json`: unveränderte Originaldatenbank, Testkopie, Quelle und
  Ausgangsprüfliste; jeweils 1202 Knoten, 919 Kanten und 931 Belege in den Datenbanken.

Diese Prüflisten liegen im isolierten Testverzeichnis, nicht im normalen
Ingestion-Ordner. Es wurde nichts in das echte Gedächtnis übernommen.

### Falscher Verursacher beim Gefrierpunkt

Die Fortsetzung am 3. Dezember 2026 schließt den offenen Kandidaten
`Salzwasser --VERAENDERT--> Gefrierpunkt`. Im Beleg gehört „verändern“ zu
„gelöste Stoffe“; Salzwasser besitzt im Folgesatz das Verb „gefriert“.
Eine begrenzte Prüfung aktiver Veränderungssätze erkennt diese falsche
Zuordnung jetzt vor einem weiteren KI-Aufruf. Sie wirkt zusätzlich bei der
automatischen Freigabe und im Abschlussaudit. Auch beim richtigen Verursacher
darf ein ausdrückliches „kann/können“ nicht zur sicheren Tatsache werden.

Die Prüfung hängt nicht von Wörtern wie Salzwasser oder Gefrierpunkt ab.
Tests mit Druck, Bauteilen, Temperatur, Leitfähigkeit und Frequenz prüfen
dieselbe Grenze. Komplexe oder nicht erkannte Satzformen werden nicht neu
freigegeben; die bisherigen Prüfungen bleiben zuständig. Es gibt keine
automatische Ersetzung des Verursachers und keine erratene Auflösung von
„diesen Wert“. Core, Datenbankschema und Relationskatalog bleiben unverändert.

In einer isolierten Kopie wurde nur der offene Punkt erneut geprüft:

```text
Re-Review c31558185da921732f31: 0 offen / 39 gesamt
Erneute Extraktionen: 0
Vorhandene Entscheidungen beibehalten: 38
Laufzeit Re-Review: 00:00:00.045 (0.045 Sekunden)
```

Zwischenstand danach: 6 bestätigt, 33 abgelehnt, 0 offen. Die Ablehnung trägt
`model=nss-deterministic` und den Grund, dass das Subjekt nicht zum ausdrücklich
genannten Veränderungsverb gehört. Die sechs bestätigten Aussagen wurden
anschließend regulär mit `qwen3.5:9b` auditiert:

```text
Abschlussprüfung: 4 unauffällig, 2 wieder geöffnet
Abdeckungshinweise ohne sicheren neuen Kandidaten: 1
Laufzeit Abschlussprüfung: 00:00:19.239 (19.239 Sekunden)
```

Die zwei wieder geöffneten Aussagen sind
`Gefrieren von Meerwasser --VERURSACHT--> Meereis` und
`Eisflächen der Erde --BEEINFLUSST--> Klima`. Das Modell beschreibt beide als
explizit belegt, vergibt jedoch nur 0,95 statt der erforderlichen 0,98.
Sie bleiben mit `low_audit_confidence` offen. Der Endstand lautet deshalb
**4 bestätigt, 33 abgelehnt, 2 offen**; es besteht keine Lernfreigabe für die
gesamte Prüfliste. Die Schwelle wurde nicht gesenkt und der Audit nicht allein
in der Hoffnung auf andere Modellwerte wiederholt. Der bekannte Abdeckungshinweis
zur nicht ausschließlichen Entstehung aus einer Wasserfläche bleibt ebenfalls
ohne sicher ergänzbaren Kandidaten.

72 gezielte Tests und die vollständigen Ingestion-Tests bestehen. Ein zunächst
eingeschränkt ausgeführter Wiederherstellungstest wurde mit den benötigten
lokalen Rechten erfolgreich wiederholt. Der erste Audit-Versuch konnte den
lokalen Ollama-Port wegen fehlender Socket-Rechte nicht erreichen; er änderte
keine Review-Entscheidungen. Der oben ausgewertete Audit lief anschließend mit
lokalem Zugriff erfolgreich bis zur fachlichen Entscheidung durch.

Extraktion v44, Zweitprüfung v60 und Audit v22 verhindern, dass alte Ergebnisse
als aktuelle Prüfung wiederverwendet werden. Es gibt keine neuen CLI-Schalter.
Artefakte liegen unter `build/ice-actor-20261203/`, insbesondere
`reviews/c31558185da921732f31.review.json` und `integrity-check.json`.
Originalquelle, Ausgangsprüfliste und echte Wissensdatenbank bleiben unverändert.
Nichts gelernt.

### Vollständiger Belegnachweis für Entstehung und Einfluss

Die beiden verbleibenden Konfidenzfälle wurden am 3. Dezember 2026 geprüft.
Beide bestanden bereits alle normalen Quellen- und Bedeutungsprüfungen. Ihr
positives Modellurteil lag jedoch bei 0,95, während für diese Satzformen noch
kein vollständiger Belegnachweis im besonderen Audit-Freigabeweg existierte.

Der bestehende Weg erhält zwei begrenzte, fachgebietsunabhängige Satzmuster:

```text
Quelle: Meereis entsteht hingegen durch das Gefrieren von Meerwasser.
Gefrieren von Meerwasser --VERURSACHT--> Meereis
Regel: explicit_formation_clause

Quelle: Die Eisflächen der Erde beeinflussen das Klima.
Eisflächen der Erde --BEEINFLUSST--> Klima
Regel: explicit_influence_clause
```

Die gesamte Aussage muss passen, einschließlich der vollständigen Ereignis-
und Besitzerangaben. `Meerwasser` allein ersetzt nicht `Gefrieren von Meerwasser`;
`Erde` ersetzt nicht `Eisflächen der Erde`. Die Tests prüfen unter anderem
Reibung, Korrosion, Druck und die Drehzahl eines Motors. Verneinungen, Modalität,
Bedingungen, Mengenangaben, vertauschte Rollen, entfernte Besitzer sowie
zusätzliche Sätze erhalten diesen Nachweis nicht. Nachbarkontext ersetzt keinen
fehlenden Beleg. Ablehnende oder widersprüchliche Modellurteile bleiben bindend.

Der allgemeine Grenzwert bleibt 0,98. Der bereits vorhandene besondere Weg
verlangt mindestens 0,95, ein positives widerspruchsfreies Modellurteil und den
vollständigen Belegnachweis samt allen normalen Prüfungen. Eine höhere
Nutzereinstellung schaltet ihn weiterhin ab. Modellwerte werden weder erhöht
noch als gemessene Trefferwahrscheinlichkeit dargestellt. Die Prüfliste
protokolliert `acceptance_basis=literal_witness`, Regel, Originalzitat und
unverändertes Modellurteil. Dafür entstehen keine zusätzlichen Modellaufrufe.

Die beiden offenen Kandidaten wurden in einer isolierten Kopie regulär mit
`review recheck --pending-only` erneut geprüft. Die 37 übrigen Entscheidungen
blieben erhalten. Danach wurden alle sechs angenommenen Aussagen einmal mit
`qwen3.5:9b` auditiert:

```text
Re-Review b5aea8eb37726ee060d9: 0 offen / 39 gesamt
Erneute Extraktionen: 0
Laufzeit Re-Review: 00:00:12.235 (12.235 Sekunden)

Abschlussprüfung b5aea8eb37726ee060d9: 6 unauffällig, 0 wieder geöffnet
Durch vollständige Belegprüfung freigegeben: 6
Abdeckungshinweise ohne sicheren neuen Kandidaten: 1
Laufzeit Abschlussprüfung: 00:00:12.664 (12.664 Sekunden)
```

Endstand: **6 bestätigt, 33 abgelehnt, 0 offen; Abschlussprüfung bestanden**.
Alle sechs Modellwerte bleiben bei 0,95. Die beiden neuen Satznachweise und die
vier bestehenden Nachweise für strukturierte Angaben sind jeweils protokolliert.
Die falsche Zuordnung von Salzwasser zum Gefrierpunkt bleibt automatisch abgelehnt.
Der unveränderte Abdeckungshinweis zu „Eis entsteht nicht nur durch das Gefrieren
einer Wasserfläche“ ergab weiterhin keine sicher ergänzbare Aussage. Der
bestandene Audit bestätigt deshalb die geprüften Aussagen, keine vollständige
Erfassung des gesamten Textes.

76 gezielte Tests und die vollständigen Ingestion-Tests bestehen. Ein Test des
gesamten Audit-Ablaufs prüft die gespeicherten Belegregeln, unveränderte Modellwerte,
ausbleibende Wiederholungsaufrufe sowie die fortgesetzte Sperre falscher Verursacher.
Core, Schema, Relationskatalog und normale Extraktion bleiben unverändert.
Die Audit-Kennung ist jetzt `nss-quality-audit-de-v23`; Extraktion v44 und
Zweitprüfung v60 bleiben bestehen.

Artefakte: `build/ice-audit-20261203/reviews/b5aea8eb37726ee060d9.review.json`
und `build/ice-audit-20261203/integrity-check.json`. Diese Prüfliste liegt nur
im Testverzeichnis. Echte Datenbank, Testdatenbank, Quelltext und Ausgangsprüfliste
sind unverändert; die Datenbanken enthalten weiterhin 1202 Knoten, 919 Kanten
und 931 Belege. Der Test speicherte kein Wissen.

### Neuer Themenbereich: Angeln

Am 3. Dezember 2026 wurde ein unveränderter Testtext zum Angeln mit 705 Wörtern und 5051 Zeichen geprüft. Der Lauf
verwendete `qwen3.5:9b`, Abschnittsgröße 1600, Auto-Review und eine frisch nur
lesend erstellte Kopie des vorhandenen Gedächtnisses. Programmcode, Grenzwerte
und Promptversionen wurden für diesen Vergleich nicht geändert.

```text
Abschnitte: 4
Endstand der Prüfliste: 9 bestätigt, 36 abgelehnt, 3 offen
Abdeckungsprüfung: 5 Quellsätze in 3 gezielten Nachläufen
Gedächtnisabgleich: 11 neu, 1 an Vorwissen angebunden
Laufzeit gesamt: 00:01:42.232 (102.232 Sekunden)
```

Der neue Themenbereich zeigt zwei Bedeutungsverluste, die bereits automatisch
bestätigte Kandidaten betreffen:

| Originalbeleg | Erzeugte Aussagen | Problem |
|---|---|---|
| Kunstköder bestehen aus Gummi, Metall **oder** Kunststoff. | Drei einzelne `BESTEHT_AUS`-Kanten ohne Einschränkung | Materialalternativen wurden in drei uneingeschränkte Zusammensetzungen zerlegt. |
| Fische sind wechselwarme Tiere. **Ihre Aktivität** wird unter anderem von Wassertemperatur und Sauerstoff beeinflusst. | `Fische --WIRD_BEEINFLUSST_VON--> Wassertemperatur` | Die beeinflusste Eigenschaft wurde durch ihren Besitzer ersetzt. |

Vier der neun automatisch bestätigten Aussagen benötigen daher eine Korrektur
vor dem Lernen. Der erste Modellprüfer begründete den Wechsel von Aktivität zu
Fischen mit einer vermeintlichen NSS-Modellierungskonvention; dafür gibt es
keine Freigaberegel. Seine Begründung endete zudem unvollständig. Der offene
Sauerstoff-Kandidat enthält denselben Eigenschaftsverlust.

Eine reguläre Abschlussprüfung ist bei drei offenen Punkten gesperrt. Zur
Diagnose wurden ausschließlich die neun bestätigten Kandidaten separat mit dem
aktuellen Audit-Prompt gegen ihre Belege geprüft, ohne Wiederholungswege und
ohne Review-Entscheidungen zu verändern. Das dauerte 11,405 Sekunden. Das Modell
bewertete alle neun positiv; acht erfüllten die erste automatische Audit-Schwelle.
Insbesondere alle vier oben beanstandeten Aussagen erhielten 1,0, und die
bisherigen festen Audit-Regeln fanden dort keinen Einwand. Ein höherer Grenzwert
behebt diese Bedeutungsverluste somit nicht. Diese Diagnose ist **kein bestandener
Gesamtaudit und keine Lernfreigabe**.

Die drei offenen Punkte sind:

- `Fische --WIRD_BEEINFLUSST_VON--> Sauerstoff`: zusätzlich zur falschen
  Eigenschaftszuordnung sind zwei vorhandene Sauerstoff-Knoten auflösbar,
  `8 [substance]` und `809 [concept]`. Die Mehrdeutigkeit wurde korrekt gesperrt;
  es wurde nichts zusammengeführt.
- `Viele Arten --SUCHT_AUF--> kühlere Bereiche`: neuer Relationsvorschlag,
  unselbstständiger Subjektname und zu erhaltende Bedingung „bei Hitze“.
- `Hechte --SPEZIALISIERT_AUF--> schnelle Beutezüge`: neuer Relationsvorschlag,
  der unbestätigt bleibt.

Andere falsche Kandidaten wurden zuverlässig abgefangen, etwa
`Angler --BEEINFLUSST--> Wetter` aus einem Satz über das Einschätzen des Wetters
oder `Biss --KANN_ERZEUGEN--> Verletzung` ohne Verletzung im Beleg. Die 36
Ablehnungen sind dennoch keine 36 falschen Quellaussagen: Unter ihnen sind
verwertbare Inhalte mit ungeeigneten Relationsnamen oder Knotennamen, etwa die
Einordnung des Angelns als Form des Fischfangs und Aussagen zur Ausrüstung.

Nächste Priorität ist die allgemeine Absicherung von Alternativen in
Zusammensetzungen sowie der Trennung zwischen beeinflusster Eigenschaft und
Besitzer. Dafür bleibt zunächst derselbe Angeltext als Regressionstest bestehen;
die Fehler dürfen nicht durch pauschale Lockerung der Regeln verdeckt werden.

Artefakte unter `build/fishing-validation-20261203/`: `source.txt`, `analysis.log`,
`reviews/053db63a71173ecf78bd.review.json`, `diagnostic-audit.json`,
`source-checks.json`, `assessment.json` und `integrity-check.json`.
Die Quellprüfung verwendet nur den gelieferten Text, keine externe fachliche
oder rechtliche Bestätigung seiner Inhalte. Echte Datenbank, Testkopie und
Quelldatei bleiben unverändert. Nichts gelernt.

## Fortsetzung: Materialalternativen und beeinflusste Eigenschaften

Die beiden im Angeltext gefundenen Bedeutungsverluste sind nun in Vorprüfung,
automatischer Freigabe und Audit abgesichert. Aus „Gummi, Metall oder Kunststoff“
werden keine drei uneingeschränkten Bestandteile. Diese gültige Quellinformation
bleibt als Alternative noch unmodelliert; die Sperre bedeutet nicht, dass der
Originalsatz falsch ist. „Und“-Listen und Alternativen in unabhängigen Sätzen
werden nicht pauschal gesperrt.

Bei einem eindeutig belegten Bezug kann NSS „Ihre Aktivität“ zu „Aktivität der
Fische“ ergänzen. Der vollständige Zwei-Satz-Beleg und die Änderung bleiben
protokolliert. Aktive und passive Kandidaten sind prüfbar:

```text
Wassertemperatur --BEEINFLUSST--> Aktivität der Fische
Aktivität der Fische --WIRD_BEEINFLUSST_VON--> Wassertemperatur
```

Dies erzeugt weder eine Identität mit Fischen noch automatisch beide Kanten.
Der Nachweis gilt nur für die dokumentierte, eindeutige Satzform; Absatzwechsel,
mehrdeutige Besitzer, Verneinung und alternative Einflussfaktoren werden nicht
erraten. Ein positives Modellurteil und die vorhandenen Prüfungen bleiben nötig.
Alte Freigaben mit verlorenem Eigenschaftsbezug werden im Audit unabhängig von
einem hohen Modellwert gesperrt. Details und weitere Beispiele stehen unter
[qualifizierte Aussagen](qualified-claims.md#materialalternativen-und-beeinflusste-eigenschaften).

Alle Modellläufe verwendeten `qwen3.5:9b` und eine isolierte Kopie des Gedächtnisses:

| Lauf | Bestätigt | Abgelehnt | Offen | Zeit |
|---|---:|---:|---:|---:|
| Bestehende 48 Kandidaten erneut geprüft, Zwischenstand v45/v61 | 6 | 39 | 3 | 45,886 s |
| Frische Extraktion mit Zwischenstand v45/v61 | 5 | 42 | 4 | 133,544 s |
| Diese 51 Kandidaten mit finalem Prüfprompt v62 erneut geprüft | 8 | 40 | 3 | 27,521 s |

Die frische Extraktion formulierte den Einfluss aktiv. Dadurch fiel auf, dass
zunächst nur die passive Form den vollständigen Belegnachweis erhielt. Die
Ergänzung für beide Richtungen wird durch den letzten Lauf bestätigt; er führte
keine erneute Extraktion aus. Die aktuelle Kombination lautet Extraktion
`nss-ollama-de-v46`, Review `nss-ollama-review-de-v62`, Audit
`nss-quality-audit-de-v25`. Die frische Extraktion selbst lief noch mit v45.

Die finale Prüfliste heißt `0f7878cd449b17a626cc`. Offen bleiben:

- `Sauerstoff --BEEINFLUSST--> Aktivität der Fische`: vollständiger Bezug,
  aber weiterhin zwei vorhandene Sauerstoff-Knoten (`8 [substance]`,
  `809 [concept]`). Keine automatische Auswahl oder Zusammenführung.
- `Köder --LIEGT_NAHE_BEI--> Boden`: neuer Relationsvorschlag; zudem sind
  „beim Grundangeln“ und „am oder nahe dem Boden“ vollständig zu berücksichtigen.
- `Naturnahe Gewässer --LEISTET_DIENSTE_FUER--> Umwelt`: neuer Relationsvorschlag.

Die acht Bestätigungen sind noch keine Lernfreigabe. Unter ihnen stehen zwei
verkürzte Aussagen zum Fliegenfischen: Die Quellangaben „leichte künstliche
Fliegen“ und „spezielle Schnur“ sind in den Zielknoten nicht vollständig erhalten.
Das ist ein weiterer Prüfpunkt für die nächste Fortsetzung. Ein Gesamtaudit
wurde wegen der offenen Punkte nicht ausgeführt. Der nächste Kontrolllauf verwendet denselben Text.

Validierung: **85 gezielte Tests bestanden**, vollständige Ingestion-Tests
bestanden. Die neuen Tests enthalten andere Sachgebiete, gültige Gegenbeispiele,
falsche Richtungen, mehrdeutige Bezüge, Bestandsknotenauflösung sowie Audit- und
Speichergrenzen. Die zusätzliche abschließende Richtungsprüfung wurde außerdem
gegen die finale Prüfliste ohne weiteren Modellaufruf kontrolliert. Der Core
und das Schema wurden für diese Fortsetzung nicht geändert.

Artefakte unter `build/fishing-scope-20261203/`: `baseline.json`, `recheck.log`,
`fresh-analysis.log`, `final-recheck.log`, die separaten `reviews/`, Testprotokolle
und `integrity-check.json`. Die Originaldatenbank, Quelltexte und vorherigen
Prüflisten bleiben unverändert; nichts gelernt.

## Fortsetzung: Drei offene Angel-Punkte und vollständige Ausrüstungsangaben

Die zwei verkürzten Verwendungsobjekte werden aus der eindeutigen Wortgruppe im
Originalsatz ergänzt: `leichte künstliche Fliegen` und `spezielle Schnur`.
Beleg und Ergänzung bleiben nachvollziehbar. Dieselbe Regel ist mit anderen
Sachgebieten getestet, etwa einem Labor mit sterilen Instrumenten. Sie rät
keine Auswahl bei „feine Filter und grobe Filter“, bewahrt die bestehenden
Grammatikprüfungen und vereinigt beschriebene Gegenstände nicht mit ihren
allgemeinen Oberbegriffen. Der besondere vollständige Audit-Nachweis heißt
`complete_used_object`; es werden keine Modellwerte erhöht oder Grenzwerte gesenkt.

Die drei zuvor offenen Punkte sind in der isolierten Test-Prüfliste bearbeitet:

| Kandidat | Entscheidung und Grenze |
|---|---|
| Köder liegt nahe dem Boden | Automatisch gesperrt: „am **oder** nahe dem“ beschreibt eine Alternative, zusätzlich gilt „beim Grundangeln“. Eine einzelne Ortskante bewahrt das nicht, auch nicht allein mit einer Tätigkeitsbedingung. |
| Sauerstoff beeinflusst die Aktivität der Fische | Ausdrückliche Einzelfallauswahl von `8 [substance]` über den vorhandenen Review-Edit-Pfad. Keine neue automatische Typregel und kein Merge mit `809 [concept]`. |
| Naturnahe Gewässer leisten Dienste für die Umwelt | Für diese Lernrunde begründet ausgelassen: Keine konkrete Leistung benannt; `DIENT_ZU Umwelt` würde Empfänger und Zweck vertauschen. Dies widerlegt den Originalsatz nicht. |

Mit `qwen3.5:9b` wurden die 51 gespeicherten Kandidaten erneut geprüft;
es gab keine neue Extraktion. Promptstände: Extraktion `nss-ollama-de-v47`,
Review `nss-ollama-review-de-v63`, Abschlussprüfung `nss-quality-audit-de-v26`.

```text
Re-Review: 8 bestätigt, 41 abgelehnt, 2 offen
Laufzeit Re-Review: 00:00:37.529
Nach den zwei dokumentierten Einzelfallentscheidungen: 9 bestätigt, 42 abgelehnt, 0 offen

Reguläre Abschlussprüfung: 7 unauffällig, 2 wieder geöffnet
Laufzeit Abschlussprüfung: 00:00:29.634
Abdeckungshinweise ohne sicheren neuen Kandidaten: 5
Endstand: 7 bestätigt, 42 abgelehnt, 2 offen
```

Beide ergänzten Ausrüstungsangaben sowie die Sauerstoff-Aussage bestanden die
reguläre Abschlussprüfung jeweils mit Modellwert `1.0`. Die beiden erneut
geöffneten Aussagen sind andere Kandidaten:

- `Rolle --NIMMT_AUF--> Schnur`: Das Modell beanstandet die eigenständige
  Bedeutung des Knotennamens „Rolle“. Die Formulierung ist im Beleg vorhanden;
  ob eine präzisere Benennung nötig ist, bleibt zu prüfen. Aus dem Modellurteil
  folgt keine automatische Umbenennung.
- `Wissen über Tiere --VERBUNDEN_MIT--> Verantwortung für die Natur`: Die
  Modellbegründung bestätigt den Wortlaut, das Urteil bleibt jedoch `review`
  mit `0.95`. Es wurde nicht als bestandene Prüfung umgedeutet.

Die fünf Abdeckungshinweise betreffen Geschichte, Lebensgewohnheiten,
Fangbeurteilung, vermeidbares Leiden und die Prüfung aktueller Bestimmungen.
Es entstand daraus kein sicherer zusätzlicher Kandidat. Ein abgeschlossener
Audit für den gesamten Text liegt weiterhin nicht vor. Als Nächstes bleiben
die beiden wieder geöffneten Aussagen desselben Angeltexts zu klären.

**91 gezielte Tests und die vollständigen Ingestion-Tests bestanden.** Nach der
abschließenden Absicherung artikelabhängiger Beugungen wurden die aktuellen
bestätigten Kandidaten nochmals deterministisch geprüft. Core und Schema wurden
in dieser Fortsetzung nicht geändert.

Artefakte unter `build/fishing-details-20261203/`: `baseline.json`, `recheck.log`,
`before-decisions.json`, `manual-decisions.json`, `audit.log`, die Prüfliste
`reviews/60455ec6390f747cd821.review.json`, Testprotokolle und
`integrity-check.json`. Entscheidungen wurden nur in dieser Test-Prüfliste
gespeichert. Echte Datenbank, Testdatenbank, Quelltext und frühere Prüflisten
bleiben unverändert. Nichts gelernt.

## Fortsetzung am 8. Dezember 2026: Rückaufnahme und enge Assoziation

Für die beiden erneut geöffneten Angel-Aussagen sind zwei weitere vollständige
Belegnachweise hinzugekommen. Ein Satz wie „Die Rolle gibt Schnur frei und nimmt
sie wieder auf“ bindet die Aufnahme an dasselbe ausdrücklich genannte Objekt.
Der Originalbegriff bleibt erhalten; NSS erfindet keine Umbenennung oder einen
Alias. Eine eng erkannte Verwechslung des Speichertyps `concept` mit einer
fachlichen Klassifizierung darf genau einmal unabhängig nachgeprüft werden.
Erstes und zweites Urteil bleiben in `structure_recheck` erhalten. Ein negatives
zweites Urteil führt weiterhin zu einer offenen Aussage.

„Eng miteinander verbunden“ erhält bei bestehenden Kandidaten
`qualifiers: {"degree":"strong"}`. Damit bleiben auch beide ursprünglichen
Assoziationskandidaten aus dem Dreiersatz vollständig. Die Quellwiedergewinnung
erzeugt daraus keine vollständige Vernetzung der Begriffliste. Die Beziehung
bleibt eine allgemeine Assoziation; sie behauptet keine Identität, Kausalität
oder direkte physische Verbindung. Der Stärkehinweis ändert weder Modellwert
noch Lerngewicht. Details stehen unter
[Rückaufnahme und enge Verbindungen](qualified-claims.md#eindeutige-rückaufnahme-und-ausdrücklich-enge-verbindungen).

Die neue isolierte Testkopie wurde ausschließlich lesend aus der unveränderten
Originaldatenbank erstellt. Für den vollständigen Re-Review wurde der gesicherte
Stand vor den bisherigen Einzelfallentscheidungen verwendet. Danach wurden
ausschließlich die dokumentierte Sauerstoff-Typwahl und die begründete Ablehnung
der unbestimmten Umweltdienste wieder angewendet. Frühere Prüflisten blieben
unverändert. Modell: `qwen3.5:9b`; Promptstände v48/v64/v27.

```text
Re-Review: 8 bestätigt, 41 abgelehnt, 2 offen
Erneute Extraktionen im Re-Review: 0
Laufzeit Re-Review: 00:00:37.795
Nach Übernahme der bisherigen Einzelfallentscheidungen: 9 bestätigt, 42 abgelehnt, 0 offen

Abschlussprüfung: 7 unauffällig, 2 wieder geöffnet
Einmalige Struktur-Nachprüfungen: 1
Freigaben durch vollständigen Beleg plus positives Modellurteil: 1
Laufzeit Abschlussprüfung: 00:00:33.218
Abdeckungshinweise ohne sicheren neuen Kandidaten: 5
Endstand: 7 bestätigt, 42 abgelehnt, 2 offen
```

Die zuvor offene Verbindung `Wissen über Tiere --VERBUNDEN_MIT--> Verantwortung
für die Natur` besteht jetzt mit vollständig erhaltenem Stärkehinweis. Das
positive Modellurteil bleibt unverändert bei `0.95`; der vorhandene besondere
Freigabeweg verlangt zusätzlich den vollständigen Beleg und alle übrigen Regeln.
Eine ausdrücklich höhere Schwelle würde diesen Weg weiterhin sperren.

Die verbleibenden Punkte zeigen Grenzen des lokalen Abschlussprüfers:

- **Rolle nimmt Schnur auf:** Nach dem ursprünglichen Einwand gegen den
  Speichertyp verlangt das zweite Urteil eine zusätzliche zeitliche Einschränkung.
  Es verneint die Aufnahme und bestätigt zugleich die spätere Wiederaufnahme.
  Die Aussage wurde nicht gegen dieses negative Urteil freigegeben; es gab
  keine weitere Wiederholung für denselben Kandidaten.
- **Freizeit ist eng mit Wissen über Tiere verbunden:** Diese andere Paarung
  aus demselben Dreiersatz wird nun abgelehnt. Das Modell beanstandet die
  Aufteilung und den Stärkehinweis, während es die Paarung von Wissen und
  Verantwortung mit demselben Hinweis bestätigt. Die Ablehnung bleibt sichtbar;
  sie wurde nicht an das andere Urteil angepasst.

Das ist weiterhin **kein bestandener Gesamtaudit**. Ein neuer Themenwechsel ist
für die nächste Prüfung nicht nötig: Rückaufnahme und uneinheitliche Bewertung
der beiden extrahierten Assoziationen bleiben die konkreten Prüfpunkte.

**97 gezielte Tests und die vollständigen Ingestion-Tests bestanden.** Getestet
sind unter anderem Gegenbeispiele aus anderen Sachgebieten, falsche Satzbezüge,
verlorene Stärke, bloßes gemeinsames Vorkommen, Negation, Bedingungen, geänderte
Relationssemantik, die begrenzte Nachprüfung und das Erhalten eines negativen
zweiten Urteils. Core und Datenbankschema wurden nicht geändert.

Artefakte unter `build/fishing-final-20261208/`: `baseline.json`, `prior-audit-review.json`,
`before-decisions.json`, `manual-decisions.json`, `recheck.log`, `audit.log`,
`reviews/3ea70571f711da047b3f.review.json`, Testprotokolle und `integrity-check.json`.
Originaldatenbank, Testdatenbank, Quelltext und frühere Prüflisten bleiben
unverändert. Nichts gelernt.

## Fortsetzung am 8. Dezember 2026: Die beiden Audit-Einwände zu Rolle und Freizeit

Die reguläre Abschlussprüfung bestätigt jetzt beide angefragten Aussagen:

```text
Rolle --NIMMT_AUF--> Schnur
Freizeit --VERBUNDEN_MIT--> Wissen über Tiere
  qualifiers: {"degree":"strong"}
```

Der Prüfauftrag erklärt die Katalogbedeutung dieser Relationen. Interne
Speichertypen, Extraktionswerte und frühere Urteile werden nicht mehr als Teil
der zu prüfenden Quellenbehauptung an das Modell übergeben. NSS behält sie
intern. Bei eng erkannten Missverständnissen zu getrennten Tätigkeiten oder
einer ausdrücklichen gegenseitigen Verbindung kann eine einzige unabhängige
Nachprüfung die Originaltext-Bestandteile zusätzlich anzeigen. Die Darstellung
enthält keine gewünschte Antwort und erzeugt keine neuen Beziehungen.

Im Zwischenstand v29 bestätigte das Modell die Freizeit-Aussage bereits,
hängte aber den Platzhalter `ISSUE_001` an. NSS hielt sie deshalb offen. Das
Ausgabeformat v30 erlaubt `pass` nur mit leerer Fehlerliste. Ein echter Einwand
verlangt weiterhin `review` oder `reject`; widersprüchliche Antworten werden
auch dann gesperrt, wenn ein Backend das Ausgabeformat missachtet. Alte
Fehlercodes wurden nicht gelöscht und Modellwerte nicht erhöht.

Verglichen wurden dieselben neun zuvor bestätigten Aussagen in einer isolierten
Test-Prüfliste. Die bisherigen Einzelfallentscheidungen, alle Kandidaten und
ihre Belege blieben gleich. Modell: `qwen3.5:9b`; Promptstände v48/v64/v30.

```text
Vor der Abschlussprüfung: 9 bestätigt, 42 abgelehnt, 0 offen
Abschlussprüfung: 7 unauffällig, 2 wieder geöffnet
Einmalige Struktur-Nachprüfungen in diesem Lauf: 0
Freigaben durch vollständigen Beleg plus positives Modellurteil: 7
Abdeckungshinweise ohne sicheren neuen Kandidaten: 5
Laufzeit Abschlussprüfung: 00:00:32.257
Endstand: 7 bestätigt, 42 abgelehnt, 2 offen
```

Beide angefragten Aussagen bestehen mit positivem Modellurteil `0.95` und
vollständigem Belegnachweis. Auch die Paarung von Wissen und Verantwortung
bleibt bestätigt. Die jetzigen offenen Punkte betreffen **andere Aussagen**:
`Angeln --BENOETIGT--> Geduld` und `Angeln --BENOETIGT--> Aufmerksamkeit`.
Das Modell bestätigt beide mit `0.95`; ohne passenden vollständigen
Belegnachweis greift dort die allgemeine Schwelle `0.98`. Sie bleiben offen.
Der Gesamtaudit ist deshalb noch nicht bestanden. Die fünf schon bekannten
Abdeckungshinweise sind ebenfalls nicht durch diese Änderung erledigt.

**104 gezielte Tests und die vollständigen Ingestion-Tests bestanden.** Die
Prüfungen decken falsche Satzbezüge, andere Themen, Bedingungen, Modell-Vetos,
strengere Schwellen, erhaltene Erst-/Zweiturteile und widersprüchliche
Fehlerlisten ab. Die sieben bestätigten Aussagen bestehen zusätzlich alle
festen Prüfregeln. Originaldatenbank und Testdatenbank haben unveränderte
Prüfsummen; die Originaldatenbank enthält weiterhin 1.202 Knoten, 919 Kanten
und 931 Belege. Core und Datenbankschema wurden in dieser Fortsetzung nicht
geändert. Der Test speicherte kein Wissen.

Artefakte unter `build/fishing-audit-20261208/`: `baseline.json`,
`before-audit.json`, `review-v28.json`, `review-v29.json`, die jeweiligen
Audit-Protokolle, die aktuelle Prüfliste
`reviews/3ea70571f711da047b3f.review.json`, Testprotokolle und
`integrity-check.json`. Die früheren Prüflisten bleiben unverändert.

## Fortsetzung am 8. Dezember 2026: Geduld und Aufmerksamkeit

Die beiden letzten Konfidenzfälle haben denselben vollständigen Originalbeleg:

```text
Angeln erfordert Geduld und Aufmerksamkeit.
  Angeln --BENOETIGT--> Geduld
  Angeln --BENOETIGT--> Aufmerksamkeit
```

Der Audit-Nachweis `explicit_requirement_clause` prüft jetzt solche einfachen
Voraussetzungen. Er bindet einen vollständigen Gegenstand an ein oder zwei mit
„und“ verbundene Hauptwörter. Er gilt auch außerhalb des Angeltexts, etwa für
„Der Betrieb benötigt Strom und Wasser“. Ein Besitzerbezug wie `Kühlung des
Motors` bleibt erhalten. Alternativen, Mengen, Beschreibungen, Bedingungen,
Verneinungen, unklare Rückverweise und weitere Teilsätze erfüllen dieses enge
Muster nicht. Vorhandene Kandidaten werden geprüft; es entstehen dadurch keine
neuen Extraktionen. [Regeln und Beispiele](qualified-claims.md#weitere-quellenformen).

Der vorhandene besondere Freigabeweg bleibt unverändert: positives Modellurteil
ab `0.95`, vollständiger Belegnachweis und alle normalen Prüfungen. Die allgemeine
Schwelle bleibt `0.98`; eine strengere Nutzereinstellung sperrt die besondere
Freigabe weiterhin. Ablehnungen oder Fehlercodes werden nicht überstimmt und
Modellwerte nicht erhöht. Audit-Stand v31 macht ältere Audit-Freigaben ungültig;
Extraktionsprompt v48 und Zweitprüfprompt v64 bleiben unverändert.

Mit `qwen3.5:9b` wurden dieselben neun Aussagen in einer isolierten Testkopie
erneut regulär geprüft. Die zuvor dokumentierte Sauerstoff-Typwahl und die
Ablehnung der unbestimmten Umweltdienste blieben erhalten. Es gab keinen neuen
Extraktionslauf und keine neue manuelle Freigabe.

```text
Abschlussprüfung: 9 unauffällig, 0 wieder geöffnet
Freigaben durch vollständigen Beleg plus positives Modellurteil: 9
Semantische Nachprüfungen: 0
Abdeckungshinweise ohne sicheren neuen Kandidaten: 5
Laufzeit Abschlussprüfung: 00:00:35.562
Endstand: 9 bestätigt, 42 abgelehnt, 0 offen
Abschlussprüfung bestanden; atomarer Commit ist freigegeben.
```

Geduld und Aufmerksamkeit bestehen jeweils mit unverändertem Modellwert `0.95`
und dem neuen protokollierten Belegnachweis. Auch alle sieben zuvor bestätigten
Aussagen bestehen. Die Freigabe betrifft diese Test-Prüfliste; es wurde nichts
in die Wissensdatenbank übernommen. Die fünf bekannten Abdeckungshinweise bleiben
bestehen. Der bestandene Audit bedeutet daher keine vollständige Extraktion
aller Inhalte des Angeltexts. Für weitere Robustheitstests ist nun ein Text aus
einem anderen Themenbereich sinnvoll.

**107 gezielte Tests und die vollständigen Ingestion-Tests bestanden.** Der neue
Positivtest schlug vor der Korrektur fehl und besteht danach. Getestet wurden
zusätzlich andere Themen, beide Aufzählungsglieder, vollständige Besitzerbezüge,
Alternativen, Einschränkungen, falsche Richtung, fremde Relationssemantik,
Modell-Vetos, strengere Schwellen und die reguläre Audit-Protokollierung ohne
weitere Modell-Nachfragen.

Die Prüfsummen von Originaldatenbank, Testdatenbank, Quelle und früheren
Prüflisten sind unverändert. Die Originaldatenbank enthält weiterhin 1.202
Knoten, 919 Kanten und 931 Belege. Core und Datenbankschema wurden nicht geändert.
Nichts gelernt.

Artefakte unter `build/fishing-requirements-20261208/`: `baseline.json`,
`before-audit.json`, `previous-audit.json`, `audit.log`, `ingest-tests.log`,
`reviews/3ea70571f711da047b3f.review.json` und `integrity-check.json` mit
Testergebnis, Belegnachweisen und Integritätsvergleich.
