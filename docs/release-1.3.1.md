# NSS 1.3.1 – schnellere und begrenzte Auto-Prüfung

[English](release-1.3.1.en.md) · [Dokumentation](README.md)

Version 1.3.1 korrigiert lange Ollama-Laufzeiten der in 1.3 eingeführten
automatischen Vorprüfung. Das Modell muss nicht mehr alle technisch gesperrten oder
unbekannten Kandidaten als vollständige Wissenssätze wiederholen.

## Änderungen

- Nur deterministisch vorvalidierte Aussagen erreichen den zweiten Ollama-Durchlauf.
- Technisch gesperrte Kandidaten werden automatisch abgelehnt und bleiben im
  Prüfprotokoll nachvollziehbar.
- Unbekannte Relationen bleiben ohne Modellumweg zur manuellen Zuordnung offen.
- Die Prüfantwort enthält nur fünf kompakte Felder statt des gesamten Wissenssatzes.
- Höchstens acht Aussagen werden gemeinsam geprüft.
- Extraktion und Zweitprüfung besitzen begrenzte Ausgabelängen.
- Die Extraktionsreserve wurde auf 3.072 Tokens erhöht.
- Eine unvollständige strukturierte Modellantwort wird einmal automatisch wiederholt.
- Bei einer zu langen Extraktion wird nur der betroffene Abschnitt automatisch geteilt.
- Bei einer zu langen Zweitprüfung steigt die Wiederholungsreserve bis 4.096 Tokens.
- Die Zweitprüfung reserviert 256 Tokens Grundbedarf plus 256 Tokens je Aussage.
- Die maximal erlaubte Claim-Zahl wird aus der Länge des Textabschnitts berechnet.
- Fertige Hauptabschnitte werden für einen späteren Neustart zwischengespeichert.
- Kritische Relationsrichtungen werden zusätzlich deterministisch geprüft. Eine
  Empfehlung durch eine Organisation wird beispielsweise nicht mehr als Empfehlung
  der Organisation selbst freigegeben.
- Ortsrelationen benötigen einen ausdrücklichen Ortsbeleg; eine Achse mit einem
  Neigungswinkel zu einer Ebene befindet sich dadurch nicht in dieser Ebene.
- Explizite Unterartformulierungen werden gerichtet geprüft: `X ist eine Art von Y`
  darf nur als `X --UNTERART_VON--> Y` weiterlaufen.
- Mögliche oder bedingte Aussagen können nicht mehr als sichere Kausalitäts- oder
  Einflusskante automatisch freigegeben werden.
- Modalformen einschließlich `können`, `konnten`, `möglich` und `unter Umständen`
  werden erkannt und sichere Relationsvarianten vor der Zweitprüfung in `KANN_*`
  überführt.
- Modellzitate werden anhand identischer normalisierter Wortfolgen ausgerichtet und
  anschließend als exakter Originalsatz weiterverarbeitet.
- Eindeutige Substantivlisten werden konservativ in atomare Kandidaten zerlegt;
  koordinierte Modifikatoren und verschachtelte Listen bleiben geschützt.
- Widerspricht eine Modellentscheidung ihrer eigenen Begründung, bleibt der Fall
  manuell statt automatisch angenommen oder abgelehnt zu werden.
- Kausalität, räumliche Nähe und chemische Beschreibung verlangen nun einen jeweils
  ausdrücklichen lexikalischen Beleg.
- `geprägt`/`bestimmt` und `dient als`/`dient zu` bleiben semantisch getrennt.
- `DIENT_ALS`, `DAUERT`, `KORRELIERT_MIT`, `BASIERT_AUF`, `IST_ZUGEORDNET_ZU`,
  `WIRD_BEEINFLUSST_VON`, `WIRD_BEDINGT_DURCH` und `TRAEGT_BEI_ZU` sind kontrollierte
  Katalogrelationen; Korrelation wird nicht als Ursache behandelt.
- Sichere Schreib- und Wortstellungsvarianten vorhandener Relationen werden
  normalisiert; katalognahe Tippfehler, Richtungshybride und nichtkanonische
  Plural-/Infinitivformen werden technisch gesperrt.
- Vage Kontextverweise, ungeteilte Listen, Alternativen und eingebettete Beispiele
  können nicht automatisch freigegeben werden.
- Einfache Singular-/Pluralvarianten unterdrücken doppelte Aussagen innerhalb eines
  Imports. Sie erzeugen keine Identitätskante und führen keine Datenbankknoten zusammen.
- Der Terminalbetrieb zeigt Abschnitt, Extraktionsergebnis und Prüfpaket an.
- Das Ergebnis enthält `runtime_seconds` und `runtime_display`; im Terminal steht
  die Gesamtlaufzeit als letzte Zeile des Analyse- oder Local-Review-Laufs.
- Das SQLite-Schema und die stabilen Protokolle bleiben unverändert.

## Gemessener Fehlerfall

Auf dem ersten realen Abschnitt der 59.237 Zeichen großen Datei `wissen.txt` ergab
die Diagnose mit `qwen3:14b`:

```text
vorher: 11 Kandidaten erneut durch Ollama prüfen, rund 122 Sekunden
1.3.1:  1 Kandidat erneut durch Ollama prüfen, rund 73 Sekunden insgesamt
```

Zehn bereits technisch gesperrte Kandidaten wurden dabei ohne zweiten Modellaufruf
nachvollziehbar abgelehnt; eine unbekannte Relation blieb manuell. Die Messung ist
hardware- und textabhängig, belegt aber, dass der beobachtete Engpass im alten
Prüfvertrag und nicht in der GPU-Ausführung lag.

## Aufruf

```powershell
.\scripts\analyze.ps1 file .\wissen.txt `
  --analyzer ollama `
  --ollama-model qwen3:14b `
  --ollama-timeout 900 `
  --chunk-size 1600 `
  --auto-review `
  --review
```

Auch mit der Korrektur ist ein knapp 60.000 Zeichen langer Text lokal kein kurzer
Vorgang. Der Fortschritt ist nun sichtbar, und einzelne strukturierte Antworten sind
begrenzt. Die Datenbank wird weiterhin erst beim bestätigten Review-Abschluss
geändert.
