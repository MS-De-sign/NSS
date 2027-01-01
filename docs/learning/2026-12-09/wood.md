# Holz: lokaler Test und geprüftes Lernen

[English](wood.en.md) · [Dokumentation](../../README.md)

Dieser Bericht beschreibt den ursprünglichen Vergleich und den kuratierten Import.
Die spätere [Verbesserung des lokalen Lernprozesses](../../validation-wood.md)
erreicht 15 statt 6 automatische Bestätigungen bei unveränderten Qualitätsgrenzen.

Am 9. Dezember 2026 wurde ein neuer, **701 Wörter langer Holztext** erstellt,
mit `qwen3.5:9b` lokal analysiert und anschließend von Codex gegen den Originaltext
geprüft. **37 geprüfte Aussagen wurden im echten NSS gespeichert:** 36 neue
Beziehungen und ein zusätzlicher Beleg für eine vorhandene Beziehung.

## Text und Quellen

Der [Originaltext](../../../tests/data/holz-lerntext-de.txt) behandelt Zusammensetzung,
Feuchtigkeit, Quellen und Schwinden, Wärmeleitung sowie holzabbauende Pilze.
Er ist eine eigene Zusammenfassung, keine wörtliche Kopie der folgenden Quellen.
Sein Inhalt wurde vor der Analyse eingefroren und danach nicht passend zur
Modellausgabe verändert.

Die fachlichen Themen wurden anhand dieser Veröffentlichungen abgeglichen:

- Aufbau und Bestandteile: [WSL – Holzchemie](https://totholz.wsl.ch/de/totholz/abbau-von-holz/holzchemie/).
- Feuchte und Maßänderungen: [BauNetz Wissen – Feuchtetechnische Eigenschaften von Holz](https://www.baunetzwissen.de/holz/fachwissen/werkstoff-holz/feuchtetechnische-eigenschaften-von-holz-8620963).
- Wärmeleitfähigkeit: [WECOBIS – Konstruktionsvollholz](https://www.wecobis.de/bauproduktgruppen/bauprodukte-aus-holz/vollholzprodukte/konstruktionsholz-pg.html).
- Fäulearten: [WSL – Holzfäulen](https://totholz.wsl.ch/de/totholz/abbau-von-holz/holzfaeulen/).
- Wachstumsbedingungen: [Umweltbundesamt – Holzzerstörende Pilze](https://www.umweltbundesamt.de/holzzerstoerende-pilze).
- Lebensraum und Abbau: [WSL – Leben im Totholz](https://www.wsl.ch/de/wald/biodiversitaet-naturschutz-urwald/leben-im-totholz/),
  [WSL – Vielfältiger Lebensraum](https://totholz.wsl.ch/de/totholz/vielfaeltiger-lebensraum/).

```text
SHA-256 des Originaltextes:
f762f69efa90c95c998af201ec8af7830945e711f4cb5b2e1d4db9e1ed14c29b
```

## Was die lokale KI allein erreicht hat

Die Analyse lief auf einer Kopie des echten Gedächtnisses, einschließlich des
zuvor gelernten Stahl- und Pilzwissens. Sie schrieb keine Aussagen in die
Datenbank. Einstellungen: `qwen3.5:9b`, Abschnittsgröße 1.600 Zeichen,
Zeitlimit 900 Sekunden je Anfrage, automatische Zweitprüfung, Schwelle `0.98`,
Gedächtnisabgleich aktiv. Extraktionsversion `v50`, Zweitprüfung `v70`.

| Ergebnis nach Zusammenführung | Anzahl |
|---|---:|
| Kandidaten | 47 |
| Automatisch bestätigt | 6 |
| Abgelehnt | 39 |
| Offen | 2 |
| Laufzeit | 111,478 Sekunden |

Der Gedächtnisabgleich meldete 4 neue Aussagen, 5 mit Nachbarwissen und 1 mit
exakter vorhandener Beziehung. Diese Zähler betreffen seine geprüften Kandidaten,
nicht alle Sätze oder später kuratierten Aussagen. Der Lauf enthielt vier
gezielte Nachläufe zu insgesamt neun Quellsätzen.

**Die sechs Bestätigungen sind kein bestandenes Abschlussaudit.** Es blieben
zwei Punkte offen; ein abschließendes automatisches Audit wurde nicht ausgeführt.
Beim Gegenlesen fiel außerdem die automatisch bestätigte Klassifikation
`Holz --INSTANZ_VON--> pflanzlicher Werkstoff` auf: Die Aussage über eine
allgemeine Materialkategorie wurde für den Import als `IST_ZUGEORDNET_ZU`
modelliert. Das Instanz-Prädikat wurde nicht übernommen.

Weitere beobachtete Schwächen sind unpassende Relationsnamen wie
`KANN_NIMMEN_AUF`, verlorene Besitzerbezüge und eine widersprüchliche
Ablehnungsbegründung zu `Holzzerstörende Pilze --BENOETIGT--> geeignetes Holz`.
Diese Befunde stehen in [wood-local-analysis.json](wood-local-analysis.json).
Die ursprüngliche lokale Prüfliste bleibt unverändert unter
`build/wood-learning-20261209/reviews/7781b8a4c925a02256ad.review.json` erhalten.

Dass vorhandene Begriffe wiedergefunden wurden, ist beobachtet. Eine höhere
Analysequalität durch Vorwissen ist damit noch nicht gemessen: Ein kontrollierter
Vergleich desselben Textes ohne dieses Vorwissen fehlt.

## Was tatsächlich gelernt wurde

Codex prüfte die ursprünglichen Absätze und erstellte einen separaten Lernplan.
Er enthält auch belegte Informationen, die die lokale KI ausgelassen oder
ungeeignet formuliert hatte. Die 37 Aussagen sind deshalb keine bloße Freigabe
der sechs automatischen Bestätigungen. Belege und Einzelbegründungen stehen in
[wood-reviewed.json](wood-reviewed.json).

Beispiele der gespeicherten Beziehungen:

```text
Holz --ENTHAELT--> Cellulose
Holz --KANN_AUFNEHMEN--> Wasser
Holz --KANN_ABGEBEN--> Wasser

Feuchtegleichgewicht von Holz --HAENGT_AB_VON--> Temperatur
  Bedingung: bei Kontakt mit Luft

Wasseraufnahme in die Zellwände des Holzes --FUEHRT_ZU--> Quellen von Holz
  Bedingung: unterhalb des Fasersättigungsbereichs

Holzabbauende Pilze --KANN_ZERLEGEN--> Bestandteile des Holzes
Holzabbauende Pilze --IST_ZUGEORDNET_ZU--> Pilze

Fortgeschrittene Braunfäule --VERRINGERT--> Festigkeit des betroffenen Holzes
  Stärke: strong (erheblich)
```

Die drei wiederverwendbaren Möglichkeitsformen `KANN_AUFNEHMEN`, `KANN_ABGEBEN`
und `KANN_ZERLEGEN` wurden gegen ihre vorhandenen Basisrelationen geprüft, auf
einer Datenbankkopie getestet und dann im lokalen Katalog ergänzt. Alle sind
gerichtet, positiv und nicht transitiv. Definitionen:
[wood-relations.json](wood-relations.json). Sie waren beim anfänglichen lokalen
Analysetest noch nicht verfügbar. Es wurden weder Programmcode noch
Prüfschwellen geändert; ihre Erkennung durch den automatischen Analyzer ist
mit diesem Import nicht bereits nachgewiesen.

Zurückgestellt wurden unter anderem der gemeinsame Mengenbezug bei
„vor allem Cellulose und Hemicellulosen“, mögliche Vorkommen der Braunfäule
und die mögliche Mitwirkung von Bakterien. Der Import ersetzt solche
Formulierungen nicht durch stärkere oder unpassende Aussagen.

## Bestand, Herkunft und Kontrolle

| Inhalt | Vorher | Danach | Zuwachs |
|---|---:|---:|---:|
| Begriffe | 1.316 | 1.346 | 30 |
| Beziehungen | 1.004 | 1.040 | 36 |
| Quellen | 16 | 17 | 1 |
| Informationsobjekte | 38 | 39 | 1 |
| Evidenzdatensätze | 1.016 | 1.053 | 37 |

Zehn Bestandsknoten wurden verwendet, darunter Holz **166**, Wasser **24**,
Wärme **424**, Temperatur **205**, Pilze **1346** und Totes Holz **1363**.
Holz behält seinen bisherigen technischen Knotentyp `fuel`; seine Bedeutung
als Material passt zu den neuen Aussagen. Es entstand kein zweiter Holz-Knoten.
Ähnliche, aber nicht gleichbedeutende Begriffe wie „Nahrungsquelle“ und
„Nährstoffquelle“ wurden nicht automatisch zusammengelegt.

Der neue Quelleintrag hat ID **18**, das Informationsobjekt ID **40** und den
stabilen Abschnitt `curated-wood-20261209-v1`. Die Herkunft ist der eigene
Lehrtext mit `source_reliability=0.6`; die Beurteilung der Quelltreue durch Codex
ist mit `extraction_confidence=0.99` dokumentiert. Das sind keine kalibrierten
Wahrheitswahrscheinlichkeiten.

Wie die bisherigen eigenen Texte verwendet Holz die Unabhängigkeitsgruppe
`nss-codex-authored-learning-texts`. Der vorhandene Zusammenhang
`Totes Holz --DIENT_ALS--> Lebensraum` erhielt eine zweite Evidenz, bleibt aber
bei **einer Unabhängigkeitsgruppe**. Der Core verstärkt auch Wiederholungen
innerhalb einer Gruppe mit abnehmendem Beitrag: Gewicht `0.361022 → 0.501010`,
Konfidenz `0.610136 → 0.667116`. Eine gemeinsame Gruppe unterbindet die
Verstärkung nicht vollständig; sie macht daraus keine zweite unabhängige Quelle.

Vor und nach dem Import wurden konsistente Sicherungen angelegt:

```text
build/wood-learning-20261209/before-learning.db
build/wood-learning-20261209/after-learning.db
```

Alle 37 gespeicherten Aussagen wurden gegen Lernplan, Endpunkte, Relation,
Einschränkungen, Evidenz und Quelle geprüft. Der Vergleich der Sicherungen
zeigt bei bestehenden Datensätzen ausschließlich die erwartete Änderung von
Gewicht und Konfidenz der wiederholt belegten Kante **1048**. Die drei
Relationsdefinitionen sind zusätzliche Datensätze. Die nachfolgenden Abrufe
aktualisieren regulär Zugriffsmetadaten und liegen außerhalb dieses Vergleichs.
Die vollständige Datenbankprüfung ergab `ok`, ohne Fremdschlüsselverletzungen.

Eine erneute Vorschau desselben Lernplans ergab:

```text
37 unverändert, 0 neue Begriffe, 0 neue Beziehungen, 0 neue Evidenzen
```

Die vollständige Zuordnung steht in [wood-stored-result.json](wood-stored-result.json),
die Abrufkontrolle in [wood-retrieval-check.json](wood-retrieval-check.json).

## Im eigenen Gedächtnis nachsehen

Für die hier verwendete Datenbank zuerst deren bisherigen Speicherort auswählen.
Das setzt den Pfad für die aktuelle PowerShell-Sitzung und verhindert einen
versehentlichen Abruf aus einer anderen NSS-Datenbank:

```powershell
$env:NSS_DB = Join-Path $env:USERPROFILE 'AppData\Local\NeuroFS\knowledge.db'
.\scripts\nss.ps1 recall 166 --depth 3 --limit 500 --min-score 0
```

Auszug, lesbar gekürzt, mit IDs dieser lokalen Datenbank:

```text
Wasser                 KANN_AUFNEHMEN       depth=1 score=0.220273
Cellulose              ENTHAELT             depth=1 score=0.220273
Holzabbauende Pilze     KANN_ZERLEGEN        depth=2 score=0.0412421
Pilze                  IST_ZUGEORDNET_ZU    depth=3 score=0.00772183
```

Der tatsächliche Pfad zum bisherigen Pilzknoten lautet:

```text
Holz <--TEIL_VON-- Bestandteile des Holzes
     <--KANN_ZERLEGEN-- Holzabbauende Pilze --IST_ZUGEORDNET_ZU--> Pilze
```

Dies ist eine gefundene Verbindung über belegte Kanten. Daraus wird keine
neue Identität oder automatische Behauptung über alle Pilze abgeleitet.
Recall gibt pro Zielknoten den besten Pfad zurück. Daher zeigt der Holzabruf
Wasser einmal, obwohl sowohl Aufnahme als auch Abgabe gespeichert sind.
Die Abgabe lässt sich einzeln mit Herkunft prüfen:

```powershell
.\scripts\nss.ps1 evidence explain 1081
```

Die überprüfte Ausgabe nennt den unterstützenden Beleg und seine Herkunft
(Dateipfad gekürzt, Zeile umgebrochen):

```text
1101  stance=support  confidence=0.99
      source=file:...\tests\data\holz-lerntext-de.txt
      ref=curated-wood-20261209-v1
```
