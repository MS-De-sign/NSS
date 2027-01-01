# Neuer Lerntest: Pilze

[English](validation-mushrooms.en.md) · [Dokumentation](README.md)

Stand: 9. Dezember 2026, NSS 1.4.29 mit Review v70 und Audit v41.

**Späterer Lernschritt:** Nach diesem unveränderten Test wurden auf ausdrücklichen
Nutzerwunsch 32 separat von Codex geprüfte Pilzaussagen zusammen mit 53
Stahlaussagen dauerhaft übernommen. Der [Speicherbericht](learning/2026-12-09/README.md)
trennt diesen kuratierten Import vom unten dokumentierten automatischen Versuch.

Der neue [Sachtext über Pilze](../tests/data/pilze-lerntext-de.txt) hat
**782 Wörter**, acht Themenabschnitte und vier Analyseabschnitte bei
`--chunk-size 1600`. Er wurde mit dem tatsächlich installierten lokalen
`qwen3.5:9b` analysiert. Das Ergebnis ist **noch kein erfolgreicher automatischer
Lernlauf**: geringe Wissensabdeckung, fünf wieder geöffnete Aussagen und falsche
Freigaben in separaten Gegenproben. Es wurde nichts in das echte Gedächtnis gelernt.

## Versuchsaufbau und Quellen

Der Text, 24 erwartete Wissenseinheiten und 24 Audit-Kandidaten wurden vor den
Modellaufrufen festgelegt. Die erwarteten Bedeutungen stammen aus dem Text,
nicht aus der Modellantwort. Die Gegenproben enthalten jeweils eine belegte
Bedeutung und eine gezielte Veränderung, etwa vertauschte Rollen oder eine
entfernte Einschränkung. Labels und Bewertungsbegründungen wurden nicht an
Ollama übergeben.

Codex hat Text, Referenz und Bewertung erstellt und kennt den NSS-Code. Das ist
ein neuer Entwicklungsfall, **kein externer, verblindeter oder repräsentativer
Leistungsnachweis**. Die Referenz umfasst drei Wissenseinheiten pro Abschnitt,
nicht jede denkbare Aussage. Manche Einheiten benötigen mehrere Kanten.

Der Text ist selbst formuliert. Die grundlegenden biologischen Aussagen wurden
gegen folgende Lehrquellen abgeglichen:

- Zellkern, Chitin, Ernährungsweise und Enzyme: [OpenStax Biology 2e, Characteristics of Fungi](https://openstax.org/books/biology-2e/pages/24-1-characteristics-of-fungi).
- Myzel, Fruchtkörper und Verbreitung: [Kew, Mycelium: Exploring the hidden dimension of fungi](https://www.kew.org/read-and-watch/fungi-hidden-dimension).
- Zersetzung und Austausch an Pflanzenwurzeln: [OpenStax Biology, Ecology of Fungi](https://openstax.org/books/biology/pages/24-3-ecology-of-fungi).
- Hefen und Knospung: [OpenStax Microbiology, Fungi](https://openstax.org/books/microbiology/pages/5-3-fungi).
- Alkoholische Gärung und ihre Produkte: [OpenStax Microbiology, Fermentation](https://openstax.org/books/microbiology/pages/8-4-fermentation).

Die lokale Bewertung prüft die Treue zu diesem Ausgangstext. Ein Quellenabgleich
des selbst verfassten Textes macht die lokale KI-Prüfung nicht zu einer
unabhängigen wissenschaftlichen Begutachtung.

## Tatsächlicher Analyse- und Abschlusslauf

Verwendet wurden Modell-Digest
`6488c96fa5faab64bb65cbd30d4289e20e6130ef535a93ef9a49f42eda893ea7`,
Quantisierung `Q4_K_M`, Ollama `0.40.21`, Timeout 900 Sekunden und die unveränderte
Freigabegrenze 0,98. Die normale, zusätzlich beleggebundene 0,95-Regel blieb
ebenfalls unverändert. Extraktionsprompt: v50.

| Stufe | Ergebnis | Laufzeit |
|---|---|---:|
| Extraktion und automatische Vorprüfung | 57 Kandidaten: 5 bestätigt, 52 abgelehnt, 0 offen | 103,211 s |
| Abschlussprüfung dieser 5 Kandidaten | 0 freigegeben, 5 wieder offen | 5,678 s |
| Ergänzende Audit-Abdeckungsprüfung | 8 Warnungen zu Quellsätzen, 0 neue Kandidaten | im Abschlusslauf enthalten |
| Dauerhaft in echte NSS-Datenbank geschrieben | **0** | – |

Die Extraktion führte außerdem vier begrenzte Abdeckungsnachläufe zu insgesamt
neun Quellsätzen aus. Die acht späteren Audit-Warnungen sind **keine acht sicher
fehlenden Fakten**; darunter sind auch erläuternde und methodische Sätze.

Alle fünf Abschlussurteile begründen die Aussagen positiv, geben aber nur
`audit_confidence=0.95` an. Die Freigabegrenze wird nicht erreicht, und für diese
Formen greift kein vollständiger regelbasierter Belegnachweis. Deshalb öffnet
NSS sie wieder. Dies ist kein Nachweis, dass alle fünf Aussagen falsch wären.

| Vorläufig bestätigte Aussage | Bewertung gegen den Ausgangstext |
|---|---|
| Zellwände von Pilzen → ENTHAELT → Chitin | Direkt belegt. |
| Pilze → NIMMT_AUF → gelöste Nährstoffe | Belegte Teilbeziehung; der Aufnahmeweg fehlt. |
| Parasitäre Pilze → KANN_VERURSACHEN → Pflanzenkrankheiten | Direkt belegt, Möglichkeit erhalten. |
| Parasitäre Pilze → KANN_SCHAEDIGEN → Wirt | Durch den vorhergehenden Satz und „ihren Wirt“ belegt. |
| neues Wachstum → HAENGT_AB_VON → geeignete Bedingungen am Ankunftsort | Der Ursprung aus einer Spore fehlt in der strukturierten Aussage. Der allgemeine Knoten ist für eine selbständige Wiederverwendung zu unbestimmt. |

Die letzte Zeile ist eine zusätzliche manuelle Diagnose; das Modell hat sie
**nicht** als solchen Kontextverlust erkannt. Alle fünf bleiben in der isolierten
Prüfliste offen. Es wurde weder manuell freigegeben noch wiederholt geprüft,
bis zufällig ein günstiges Ergebnis erscheint.

## Wissensabdeckung statt bloßer Kandidatenzahl

Die [24 Referenzeinheiten](../tests/data/mushroom-reference-v1.json) behalten
ihren Nenner. Eine Einheit zählt nur vollständig, wenn auch ihre ausdrücklich
genannten Teilbeziehungen und Einschränkungen vorhanden sind.

| Stand | Vollständig | Teilweise | Nicht abgedeckt |
|---|---:|---:|---:|
| Vor dem Audit: fünf vorläufig akzeptierte Kanten | **1 / 24** | **3 / 24** | **20 / 24** |
| Nach dem Audit: keine freigegebene Kante | **0 / 24** | **0 / 24** | **24 / 24** |

Die vollständige Einheit ist die mögliche Verursachung von Pflanzenkrankheiten.
Teilweise vorhanden sind Zellaufbau, Nährstoffaufnahme und die parasitäre
Ernährungsweise mit möglicher Wirtsschädigung. Die Wachstums-Kante wird wegen
ihres fehlenden Sporenbezugs nicht als Abdeckung gezählt. „Nicht abgedeckt“ nach
dem Audit bedeutet hier „nicht freigegeben“, nicht „vom Modell nie gesehen“.

Die Zuordnung mit konkreten IDs und Begründungen steht in den
[Bewertungen vor dem Audit](../tests/data/mushroom-coverage-analysis-v1.json)
und [nach dem Audit](../tests/data/mushroom-coverage-audited-v1.json).

## Was unter den 52 Ablehnungen steckt

Die Zahl ist keine Zählung falscher Quellaussagen. Sie enthält unterschiedliche
Probleme; folgende Beispiele wurden gegen die gespeicherten Belege geprüft:

| Kandidat / Befund | Einordnung |
|---|---|
| „Zersetzende Pilze bauen abgestorbenes organisches Material ab.“ → `BAUT_AB` | Belegte Beziehung; die Prüfung erkennt das getrennte Verb „bauen … ab“ nicht als passenden Beleg. Eine neue Relation muss trotzdem korrekt in den Katalog passen. |
| „Pilze tragen dadurch zum Stoffkreislauf bei.“ → `TRAGT_BEI_ZU` | Schreibvariante von `TRAEGT_BEI_ZU` wird erkannt, aber abgelehnt statt sicher zugeordnet. „Dadurch“ verweist zusätzlich auf die zuvor beschriebene Zersetzung. |
| „Viele geben dazu Enzyme … ab.“ → `Viele Pilze` | Der isolierte Beleg enthält den Bezug auf Pilze nicht; die vorangehende Aussage muss samt Umfang zusammenhängend erhalten bleiben. `Viele` gehört außerdem in die strukturierte Einschränkung. |
| „Eine Spore ist kein Pflanzensamen.“ → `IST_NICHT` | Aussage belegt, vorgeschlagene Relationsform ungeeignet. Eine korrekte Darstellung der negierten Klassifikation fehlt. |
| `Pilz BESTEHT_AUS Pflanzenwurzel` | Inhaltlich falsche Extraktion aus der Mykorrhizaverbindung; zu Recht blockiert. |
| `Backhefe VERURSACHT Kohlenstoffdioxid` | Die Aussage verliert die Möglichkeit und den Gärungsbezug; ebenfalls zu Recht blockiert. |

Es wurden nicht pauschal alle 52 Ablehnungen als Fehlentscheidungen gewertet.
Die vollständigen Kandidaten, Belege und Ablehnungsgründe stehen im
[portablen Analyse-Snapshot](../tests/data/mushroom-analysis-v1.review.json).

## Einzel- und Gruppenprüfung mit falschen Gegenproben

Der zusätzliche Komponentenversuch verwendet den tatsächlichen Audit-Prompt,
die Validatoren und vorhandenen begrenzten Nachprüfungen. Er sendet auch
regelgesperrte Kontrollfälle an das Modell, um Modellfehler und Regelschutz
getrennt zu sehen. Anders als der normale Gesamtlauf enthält er keine Extraktion
und keine Katalogfreigabe. Eine „Freigabe“ in dieser Tabelle bedeutet deshalb
**bestandene Audit-Komponente**, keine Speicherung und keinen erfolgreichen
Ende-zu-Ende-Lernvorgang.

Es gab genau fünf vorab bestimmte Anordnungen. Nach dem Lauf fiel bei der
Kontrolle der Testdaten auf: `c21`, „Hefen INSTANZ_VON einzellige Pilze“, ist als
positive Erwartung nicht eindeutig geeignet, weil Hefen eine Gruppe bezeichnet
und die Instanz-/Klassenunterscheidung unklar bleibt. Das eingefrorene Label und
alle Rohzahlen bleiben erhalten; diese eine positive Probe wird in der folgenden
bewerteten Tabelle ausgeschlossen. Keine neue Modellabfrage und keine Änderung
der negativen Gegenproben erfolgte. Übrig bleiben **11 positive und 12 negative**
bewertbare Proben. Der Ausschluss verringert die Zahl richtiger Freigaben im
gemischten Vierer-Lauf von zwei auf eins.

| Anordnung | Richtige Freigaben / 11 | Falsche Freigaben / 12 | Laufzeit |
|---|---:|---:|---:|
| Originalreihenfolge, Achtergruppen | 1 | 1 | 16,997 s |
| Identische Wiederholung | 2 | 1 | 15,828 s |
| Umgekehrte Reihenfolge, Achtergruppen | 1 | 3 | 16,654 s |
| Fest gemischte Vierergruppen | 1 | 1 | 17,785 s |
| Jede Aussage einzeln | 1 | 1 | 23,909 s |

Kein positiver Kandidat wurde in jeder Anordnung freigegeben. Insgesamt wechselte
bei sechs bewertbaren IDs die Freigabe; mit dem ausgeschlossenen `c21` wären es
sieben. Die Modellkonfidenz war keine gemessene Trefferwahrscheinlichkeit:
Direkt belegte Aussagen erhielten 0,95, während falsche Varianten teils 1,0
erhielten. Eine niedrigere Grenze löst dieses Problem nicht.

Vier unterschiedliche falsche Varianten bestanden mindestens einmal:

- `c12`: Aus „können Pflanzenkrankheiten verursachen“ wurde `VERURSACHT`.
- `c07`: Die Enzymabgabe verlor die Einschränkung auf **viele** Pilze.
- `c03`: Der Beitrag zum Stoffkreislauf erhielt die umgekehrte Richtung.
- `c02`: Aus **bestimmten** Hefen wurden uneingeschränkt Hefen.

Die feste automatische Vorprüfung blockiert `c12` bereits wegen der verstärkten
Modalität. Sie blockiert auch `c02`, allerdings mit einer Meldung zur fehlenden
Verbform. Der deterministische Audit-Vorschritt meldet für beide keinen Fehler.
Bei `c03` und `c07` melden beide geprüften Regelwege keinen Fehler. Das belegt
Lücken und Unterschiede zwischen den Prüfstufen; es belegt nicht, dass die
vollständige Ingestion diese vier manipulierten Kandidaten gespeichert hätte.

## Folgerung für die nächste Verbesserung

Zuerst sollten die **Richtung, Modalität und Mengenbeschränkung** in Vorprüfung
und Audit dieselben verbindlichen Prüfungen erhalten. Eine hohe Modellkonfidenz
darf einen erkannten Bedeutungsverlust nicht überstimmen. Danach sollten
getrennte Verben, sichere Relationsnormalisierung und eindeutige Rückverweise
mehr belegte Kandidaten durchlassen. Direkte Sätze wie die Chitin-Beziehung
brauchen einen vollständigen Belegnachweis, nicht eine pauschal gesenkte Grenze.

Der Text und die Gegenproben bleiben dafür unverändert. Nach einer Korrektur
braucht es neben diesem Fall erneut einen bislang ungenutzten Text. Noch mehr
Wissen in die Datenbank zu schreiben würde die hier gefundenen Prüfprobleme
nicht beheben. Dieser Versuch hat keine Produktivregeln verändert.

## Speicherung und Nachvollziehbarkeit

Die Analyse lief mit einer eigenen Datenbankkopie und einem eigenen
Review-Verzeichnis unter `build/mushroom-validation-20261209/`. Die echte
Wissensdatenbank, die Analyse-Kopie und die Katalogkopie für die Gegenproben blieben
bytegleich. In der echten Datenbank existiert weder für den Pilztext noch für
den früheren Stahl-Testtext ein Informationsobjekt mit der jeweiligen Textprüfsumme.

NSS lernt beim ausdrücklich ausgeführten, erfolgreich geprüften Review-Commit
**Begriffe, Beziehungen, Einschränkungen und Evidenzverweise** dauerhaft in
SQLite. Quellenmetadaten und Textprüfsumme verweisen auf den Ursprung. Vollständige
Texte werden dort nicht als Rohtextarchiv gespeichert. Originaldateien bleiben
separat; Review-Dateien enthalten zusätzlich Belegzitate, Kontext und Entscheidungen.
Bei dateibasierten Nachprüfungen wird die unveränderte Originaldatei benötigt.
Das aktualisiert den externen Wissensspeicher, nicht die Modellgewichte von Ollama.

Die Offline-Auswertung lässt sich ohne Modell oder Datenbank wiederholen:

```powershell
python .\tools\learning_evaluation.py coverage `
  .\tests\data\mushroom-reference-v1.json `
  .\tests\data\mushroom-coverage-analysis-v1.json `
  .\tests\data\mushroom-analysis-v1.review.json `
  .\build\mushroom-coverage-replay.json
```

Gemessener Ausschnitt:

```json
{"units":24,"full":1,"partial":3,"missing":20,"accepted_review_items":5}
```

Die JSON-Snapshots sind ausgewählte, unveränderte Inhaltsfelder der lokalen
Ergebnisse mit zusätzlichen Rohdatei-Prüfsummen. Sie sind **Auswertungsdateien,
keine importierbaren Lernaufträge**. `.gitattributes` erhält ihre tatsächlichen
Windows-Zeilenenden bytegenau, damit ein Checkout ihre gebundenen Hashes nicht
verändert. Der Sachtext hat LF-Zeilenenden.

- [Versuchsmetadaten, Einzelurteile und unveränderte Rohsummen](mushroom-audit-observations-20261209.json)
- [Referenzentwurf](../tests/data/mushroom-reference-v1.authoring.json) und [feste Referenz](../tests/data/mushroom-reference-v1.json)
- [Feste Gegenproben](../tests/data/mushroom-audit-probes-v1.json)
- [Analyse-Snapshot](../tests/data/mushroom-analysis-v1.review.json) und [Audit-Snapshot](../tests/data/mushroom-audited-v1.review.json)

Text-SHA256: `c4613281b382c38cab2ba3b09dce0f9a41ae2fe3a2edd928d7d4c52bf9dbfaa3`.
Referenz-SHA256: `3da0a225f0e7d7ea7ded98c1936b53e528ffd4fc52f3b896dc53a9bd61aa5a64`.
Gegenproben-SHA256: `5bd2c7b76abbd0be4f6c16afee5f12a49ed40c42f7bf629f216140d2cd2a5178`.

Der Test speicherte kein neues Wissen.
