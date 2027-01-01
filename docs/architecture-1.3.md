# NSS 1.3.1 – lokale automatische Vorprüfung

[English](architecture-1.3.en.md) · [Dokumentation](README.md)

NSS 1.3.1 verkürzt die manuelle Lernprüfung, ohne einem Sprachmodell direkten
Schreibzugriff auf die Wissensdatenbank zu geben. Der neue Modus `--auto-review`
verwendet zwei getrennte lokale Ollama-Durchläufe:

```text
Quelltext
   │
   ├─ 1. Extraktion: mögliche Wissenssätze bilden
   │
   ├─ deterministische NSS-Regeln: Beleg, Relation und Begriffe prüfen
   │   ├─ technisch gesperrt → automatisch abgelehnt
   │   └─ neue Relation      → manuelle Auswahl
   │
   ├─ 2. Prüfung: nur vorvalidierte Aussagen erneut kontrollieren
   │
   └─ Prüfliste
       ├─ sicher bestätigt  → bereits erlaubt
       ├─ sicher falsch     → bereits abgelehnt
       └─ unklar/geändert   → manuelle Auswahl
```

Die vorvalidierten Aussagen werden in Paketen von höchstens acht Kandidaten geprüft.
Die Modellantwort enthält nur Kandidaten-ID, Entscheidung, Beleg, Prüfsicherheit und
Begründung. Eine begrenzte Ausgabelänge verhindert endlose strukturierte Antworten.
Für die Extraktion stehen bis zu 3.072 Ausgabetokens zur Verfügung. Liefert Ollama
trotz Schema einmal kein vollständiges JSON, wiederholt NSS denselben lokalen Aufruf
automatisch genau einmal. War der Abbruchgrund bereits `length`, wird die Extraktion
nicht mit einer noch längeren Antwort wiederholt: NSS teilt ausschließlich diesen
Quellabschnitt an Satz- oder Absatzgrenzen und verarbeitet bis zu fünf Teilungsebenen.
Die kompakte Zweitprüfung reserviert 256 Tokens Grundbedarf und 256 Tokens je Aussage;
bei einem dortigen Längenabbruch steigt die einmalige Wiederholungsreserve bis
höchstens 4.096 Tokens.

Zusätzlich begrenzt NSS die maximal erlaubte Zahl der Claims anhand der tatsächlichen
Länge jedes Abschnitts beziehungsweise Unterabschnitts. Ein 200 Zeichen langer
Textteil darf das Modell daher nicht mehr mit Hunderten strukturierten Claims füllen.
Die technische Obergrenze liegt weiterhin bei 40 Claims pro Modellaufruf.

Die automatische Vorprüfung speichert noch kein Wissen. Sie trifft nur
vorläufige, nachvollziehbare Entscheidungen in der Review-Datei. Seit NSS 1.4.29
müssen Ollama-Reviews nach allen Entscheidungen zusätzlich `review audit`
bestehen. Erst danach schreibt der abschließende Review-Commit alle erlaubten
Aussagen gemeinsam in die Datenbank.

Vor einer automatischen Freigabe kontrolliert NSS außerdem lokal besonders
fehleranfällige Bedeutungsformen. Ortsrelationen brauchen einen ausdrücklichen
Ortsbeleg. `EMPFOHLEN_FUER` verlangt, dass der Subjektknoten selbst empfohlen wird;
eine empfehlende Organisation ist nicht das empfohlene Objekt. `DIENT_ZU` benötigt
einen klaren Zweck- oder Eignungsbeleg. Vage Verweise wie `diese Entwicklung`, noch
nicht aufgeteilte Listen und Begriffe mit eingebetteten Beispielen werden gesperrt.
Auch Taxonomierichtungen sind fest: `Buche ist eine Art von Laubbaum` ergibt
`Buche --UNTERART_VON--> Laubbaum`, niemals die umgekehrte Unterartrelation.

Modalität wird ebenfalls deterministisch bewahrt. Belege mit `kann`, `können`,
`konnte`, `konnten`, `könnte`, `würde`, `wenn`, `falls`, `möglich`,
`möglicherweise`, `potenziell`, `unter Umständen` oder `ist in der Lage`
dürfen keine sichere Variante von `VERURSACHT`, `FUEHRT_ZU`, `ERZEUGT`,
`VERHINDERT`, `ERHOEHT`, `VERRINGERT` oder `BEEINFLUSST` freigeben. Existiert eine
passende `KANN_*`-Relation, normalisiert NSS den Kandidaten vor der Zweitprüfung auf
diese Relation. Aus `Hochwasser --FUEHRT_ZU--> Überschwemmungen` mit dem Beleg
`führen können` wird so `KANN_FUEHREN_ZU`.

Die Belegprüfung hält außerdem nahe Bedeutungen auseinander. `geprägt` belegt
`PRAEGT` beziehungsweise `WIRD_GEPRAEGT_VON`, aber nicht `BESTIMMT` oder
`WIRD_BESTIMMT_VON`. `dient als` beschreibt eine Rolle und wird als `DIENT_ALS`
gespeichert; `DIENT_ZU` bleibt einem Zweck oder einer Eignung vorbehalten. Liefert
das Modell dafür trotzdem `DIENT_ZU`, normalisiert NSS den Kandidaten vor der
Zweitprüfung auf die katalogisierte Rollenrelation.

Der Belegabgleich verlangt weiterhin dieselbe Wortfolge wie die Quelle, ist aber
nicht mehr von Groß-/Kleinschreibung, Leerraum oder typografischer Interpunktion
abhängig. Nach erfolgreicher Ausrichtung ersetzt NSS das Modellzitat durch den
exakten vollständigen Originalsatz. Eine Paraphrase oder eine geänderte Wortfolge
bleibt gesperrt. Begriffe werden gegen diesen Originalsatz einschließlich
konservativer deutscher Flexionsformen verankert.

Eindeutige Substantivlisten werden vor der Prüfung in atomare Kandidaten zerlegt.
`Atmosphäre besteht aus Stickstoff und Sauerstoff` erzeugt deshalb zwei getrennte
Aussagen. Koordinierte Adjektive wie `physikalische und chemische Abläufe`, Namen wie
`Nord- und Ostseeküste`, Alternativen und verschachtelte Klammerlisten werden nicht
blind getrennt. Sie bleiben bei fehlender Eindeutigkeit gesperrt.

Widerspricht die Entscheidung des lokalen Prüfmodells ihrer eigenen Begründung,
trifft NSS keine automatische Entscheidung. Ein `reject` mit der Begründung
`source explicitly states ... match exactly` oder ein `accept`, dessen Begründung
die Aussage als unbelegt bezeichnet, wird zur manuellen Prüfung herabgestuft.

Unbekannte Relationsnamen durchlaufen vor dem manuellen Review eine lokale
Formprüfung. Eindeutige Varianten wie `HANGT_AB_VON`, `BEBEFINDET_SICH_IN`,
`BEEINFLUSSEN_KOENNEN` und `ENTHAELT_UNTER_ANDEREM` werden auf vorhandene
Katalogrelationen normalisiert. Katalognahe Schreibfehler, widersprüchliche Formen
wie `HAT_UNTERART_VON` sowie Plural-/Infinitivprädikate wie `ZEIGEN_VON` werden
gesperrt. Eine wirklich neue, korrekt geformte Relation bleibt weiterhin offen und
muss ausdrücklich genehmigt werden.

Häufige, klar abgrenzbare Bedeutungen besitzen nun feste Katalogeinträge:
`DIENT_ALS`, `DAUERT`, `KORRELIERT_MIT`, `BASIERT_AUF`, `IST_ZUGEORDNET_ZU`,
`WIRD_BEEINFLUSST_VON`, `WIRD_BEDINGT_DURCH` und `TRAEGT_BEI_ZU`. Dadurch entstehen
keine frei formulierten Varianten für dieselbe Bedeutung. Korrelation bleibt dabei
ausdrücklich von Kausalität getrennt.

Für die Duplikaterkennung eines einzelnen Importauftrags berücksichtigt NSS wenige
konservative Flexionsvarianten. Dadurch kann beispielsweise dieselbe Aussage mit
`Makroklima` und `Makroklimate` nur einmal freigegeben werden. Diese Prüfung gilt nur
für identische Relation, Objekt und Haltung innerhalb des Imports. Sie behauptet
keine Identität, legt keine Identitätskante an und verschmilzt keine vorhandenen
Datenbankknoten.

## Empfohlener Aufruf

Ein Modell für Extraktion und Prüfung:

```powershell
.\scripts\analyze.ps1 file .\wissen.txt `
  --analyzer ollama `
  --ollama-model qwen3:14b `
  --ollama-timeout 900 `
  --chunk-size 1600 `
  --auto-review `
  --review
```

Unter Linux ist derselbe Ablauf verfügbar:

```bash
sh scripts/analyze.sh file ./wissen.txt \
  --analyzer ollama \
  --ollama-model qwen3:14b \
  --ollama-timeout 900 \
  --chunk-size 1600 \
  --auto-review \
  --review
```

Beispielausgabe, gekürzt:

```text
NSS-Ingestion review_required: 12 Kandidaten nicht gespeichert; Prüfung erforderlich
  0001: preview (12 Kandidaten, 8 auto-bestätigt, 2 auto-abgelehnt, 2 offen)
  Lokale Auto-Prüfung: 8 bestätigt, 2 abgelehnt, 2 offen
  Prüfliste: ...\ingestion\<job-id>.review.json
  Laufzeit gesamt: 00:14:37.482 (877.482 Sekunden)
```

Die Laufzeit wird mit einer monotonen Uhr über den aktuellen Analyseprozess
gemessen. JSON-Ausgaben enthalten `runtime_seconds` als Dezimalzahl und
`runtime_display` im Format `HH:MM:SS.mmm`. Bei einem fortgesetzten Auftrag bezieht
sich die Zeit nur auf den aktuellen Aufruf; übernommene Zwischenstände werden nicht
rückwirkend zur Laufzeit addiert.

Das anschließende Menü zeigt nur die zwei noch offenen Fälle:

```powershell
.\scripts\analyze.ps1 review
```

```text
Entscheidung 1 von 2 · c0001-claim-0002
Beleg: „...“
Feuer --ERZEUGT--> Wärme
Prüffrage: Sagt der Beleg genau das angezeigte Tripel?
[1] Ja, belegt – vorläufig übernehmen
[2] Unklar/Fachwissen nötig – nicht lernen
[3] Bearbeiten  [4] Falsch oder verdreht – ablehnen
[5] Später  [Q] Beenden
```

Die Zahlen im Beispiel sind keine Qualitätsgarantie und hängen von Text und Modell
ab.

## Getrenntes Prüfmodell

Optional kann ein anderes lokal installiertes Modell die zweite Prüfung übernehmen:

```powershell
.\scripts\analyze.ps1 file .\wissen.txt `
  --analyzer ollama `
  --ollama-model qwen3.5:9b `
  --ollama-review-model qwen3:14b `
  --ollama-timeout 900 `
  --chunk-size 1600 `
  --auto-review `
  --review
```

Damit kann das kleinere Modell schnell Kandidaten erzeugen, während das stärkere
Modell nur kontrolliert. Ohne `--ollama-review-model` verwendet NSS für beide
Durchläufe das mit `--ollama-model` gewählte Modell. Zwei Durchläufe brauchen mehr
Rechenzeit als eine einfache Analyse, reduzieren aber üblicherweise die Zahl der
manuellen Entscheidungen.

## Bedingungen für eine automatische Freigabe

Ein Kandidat wird nur automatisch erlaubt, wenn alle folgenden Bedingungen erfüllt
sind:

- der zweite Durchlauf entscheidet `accept`;
- seine Prüfsicherheit erreicht standardmäßig mindestens `0.98`;
- Subjekt, Relation, Objekt und Aussagehaltung bleiben semantisch unverändert;
- das Belegzitat besitzt dieselbe normalisierte Wortfolge im Quellabschnitt und wird
  anschließend durch den exakten Originalsatz ersetzt;
- die deterministischen NSS-Regeln akzeptieren Begriffe, Richtung, Relation,
  Modalität und Beleganker erneut;
- die Aussage ist positiv belegt, ohne Widerspruch und ohne zusätzlichen Kontext;
- derselbe Wissenssatz wurde im aktuellen Import noch nicht automatisch erlaubt.

Das Prüfmodell darf ein zu kurzes Zitat auf den vollständigen Originalsatz
erweitern. Es darf für eine automatische Freigabe aber nicht aus `kann verursachen`
ein `verursacht` machen oder einen Begriff austauschen.

Folgende Fälle bleiben immer manuell:

- semantische Korrekturen;
- unbekannte oder neu vorgeschlagene Relationen;
- widersprechende Aussagen;
- historische, theoretische, zugeschriebene oder anderweitig begrenzte Aussagen;
- Entscheidungen unterhalb des Sicherheitsgrenzwerts.
- in sich widersprüchliche Entscheidungen und Begründungen des Prüfmodells.

Die letzte Zeile bedeutet in 1.3.1: technisch ungültige Kandidaten werden
automatisch abgelehnt und bleiben im Prüfprotokoll sichtbar. Sie erscheinen nicht
mehr als offene Entscheidung. Eine unbekannte, aber formal zulässige Relation bleibt
dagegen offen, weil nur ein Mensch sie dem Katalog zuordnen oder neu freigeben darf.

Eine eindeutig falsche Aussage darf die zweite Prüfung automatisch ablehnen. Das
verhindert falsches Wissen, kann im Zweifel aber auch eine brauchbare Aussage
verwerfen. Die Ablehnung bleibt deshalb in der Prüfliste sichtbar und auditierbar.

## Grenzwert und Umgebungsvariablen

Der Standardgrenzwert ist bewusst streng:

```powershell
--auto-review-threshold 0.98
```

Ein höherer Wert lässt mehr Fälle offen. Ein niedrigerer Wert reduziert die Arbeit,
erhöht aber das Risiko einer falschen automatischen Freigabe. Für einen
Wissensspeicher ist `0.98` der empfohlene Ausgangspunkt; Änderungen sollten zuerst
mit repräsentativen Testtexten gemessen werden.

Die Optionen können dauerhaft gesetzt werden:

```text
NSS_OLLAMA_MODEL
NSS_OLLAMA_REVIEW_MODEL
NSS_OLLAMA_TIMEOUT
NSS_AUTO_REVIEW_THRESHOLD
```

## Sicherheitsgrenze

Die zweite Modellantwort ist keine unabhängige Wahrheit und eine angegebene
Prüfsicherheit ist nicht automatisch statistisch kalibriert. NSS kombiniert sie
deshalb mit unveränderlichen Regeln und hält den Datenbank-Commit getrennt. Für
hochwertige Quellen, neue Fachgebiete und neue Relationstypen bleibt eine
stichprobenartige menschliche Qualitätskontrolle sinnvoll.

Der bisherige Aufruf ohne `--auto-review` bleibt unverändert und legt weiterhin
jeden Kandidaten zur manuellen Entscheidung vor.

Während eines nicht als JSON ausgegebenen Laufs zeigt NSS den aktuellen Schritt:

```text
Abschnitt 1/24: Wissenskandidaten extrahieren
Abschnitt 1/24: 1 vorvalidiert, 0 neue Relationen, 2 technisch gesperrt
Abschnitt 1/24: lokale Zweitprüfung 1/1 (1 Aussage)
```

Bei einem zu dichten Abschnitt erscheint beispielsweise:

```text
Abschnitt 7/24: strukturierte Antwort zu lang; teile in 3 Unterabschnitte
Abschnitt 7/24: Unterabschnitt 1/3 extrahieren
```

## Fortsetzen nach einem Abbruch

Bei `--review` schreibt NSS nach jedem vollständig analysierten Hauptabschnitt einen
lokalen Zwischenstand. Scheitert beispielsweise Abschnitt 17, bleiben die Ergebnisse
der Abschnitte 1 bis 16 erhalten. Derselbe unveränderte Befehl übernimmt sie beim
nächsten Start:

```text
Abschnitt 1/24: aus Zwischenstand übernommen
...
Abschnitt 11/24: aus Zwischenstand übernommen
Abschnitt 12/24: Wissenskandidaten extrahieren
```

Der Zwischenstand ist an Inhaltshash, Analyzer, Modell, Grenzwert und Abschnittszahl
gebunden. Eine veränderte Datei oder Konfiguration erhält deshalb einen anderen
Auftrag. Nach erfolgreicher Erstellung der eigentlichen Prüfliste wird die temporäre
Fortsetzungsdatei automatisch entfernt. `--force` ignoriert einen vorhandenen
Zwischenstand und analysiert alles neu.
