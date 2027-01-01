# NSS 1.1 – abgesicherte lokale Textanalyse mit Ollama

[English](architecture-1.1.en.md) · [Dokumentation](README.md)

NSS 1.1 verbindet die bestehende Ingestion-Schicht mit einem lokal laufenden
Ollama-Modell. Eine vollständige `.txt`-Datei wird automatisch in Abschnitte
zerlegt. Das Modell erzeugt jedoch ausschließlich Kandidaten; es erhält niemals die
Entscheidungshoheit über Identität, Quellenzuverlässigkeit, Relationskatalog oder
Datenbank-Commit.

## Offenes Weltmodell

Die Sicherheitsprüfung ist themenunabhängig. Neue Konzepte benötigen keine
Verbindung zu bereits vorhandenem Wissen:

```text
Feuer ──ERZEUGT──> Wärme

Baum ──BESTEHT_AUS──> Stamm
```

Beide Teilnetze dürfen unabhängig bestehen. Erst eine spätere belegte Quelle darf
eine Verbindung herstellen. Unbekannte **Konzepte** sind deshalb immer erlaubt.
Kontrolliert werden nur Aussagen und Beziehungstypen.

## Sicherheitsarchitektur

```text
Rohtext
   ↓
deterministische Abschnitte, standardmäßig höchstens 3500 Zeichen
   ↓
Ollama erzeugt atomare Claim-Kandidaten mit Originalzitat
   ↓
deterministische Qualitäts- und Kontextprüfung
   ├─ bekannte, belegte Relation → Vorschau
   ├─ neue kurze Relation → Relationsvorschlag
   └─ fehlerhaft oder Kontextverlust → abgelehnter Claim
   ↓
nur vollständig prüffreier Auftrag darf mit --commit schreiben
```

Sobald in irgendeinem noch nicht gespeicherten Abschnitt ein Relationsvorschlag
oder abgelehnter Claim vorkommt, schreibt NSS keinen Abschnitt des Auftrags. Bei
einem Commit-Versuch wird stattdessen eine Prüfliste gespeichert. Dadurch kann ein
späterer problematischer Abschnitt keine vorherigen Abschnitte unbemerkt übernehmen.

## Voraussetzungen

Ollama muss laufen und das Modell lokal vorhanden sein:

```powershell
ollama pull qwen3.5:9b
Invoke-RestMethod http://127.0.0.1:11434/api/tags
```

Voreinstellungen:

```text
URL:    http://127.0.0.1:11434
Modell: qwen3.5:9b
Zeit:   180 Sekunden je Abschnitt
```

## Datei analysieren

```powershell
.\scripts\analyze.ps1 file .\wissen.txt --analyzer ollama
```

Beispiel eines prüffreien Abschnitts:

```text
NSS-Ingestion preview: 3 Aussagen Vorschau
  0001: preview (3 Aussagen)
    Feuer --ERZEUGT--> Wärme
    Heizung --ERZEUGT--> Wärme
    Feuer --BENOETIGT--> Sauerstoff
```

Die Datenbank bleibt unverändert. Erst dieser Aufruf darf schreiben:

```powershell
.\scripts\analyze.ps1 file .\wissen.txt `
  --analyzer ollama `
  --source-locator "wissen/grundlagen-feuer" `
  --independence-key "herausgeber-a" `
  --source-reliability 0.85 `
  --commit
```

Linux verwendet dieselben Argumente:

```bash
sh scripts/analyze.sh file ./wissen.txt \
  --analyzer ollama \
  --source-reliability 0.85 \
  --commit
```

## Harte Qualitätsregeln

Jeder Ollama-Claim muss:

- genau einen atomaren Subjekt- und Objektbegriff besitzen,
- für beide Seiten den stabilen Typ `concept` verwenden,
- eine Relation von höchstens 40 Zeichen enthalten,
- ein unverändertes `evidence_quote` aus demselben Abschnitt liefern,
- Identität, Richtung und Modalität erhalten,
- theoretische oder historische Kontexte im Subjekt bewahren.

Automatisch abgelehnt werden unter anderem:

- URL-Codierung oder URLs in Node-Namen,
- Unterstrichketten, Zeilenumbrüche und überlange Namen,
- durch Komma getrennte Listen als einzelner Node,
- Relationsnamen mit Zahlen oder mehr als drei semantischen Wörtern,
- Zitate, die nicht exakt im Quellabschnitt vorkommen,
- taxonomische Relationen ohne ausdrückliche Art-, Typ-, Form- oder Instanzformulierung,
- historische oder angebliche Aussagen ohne Kontext,
- jede implizite Identitätsrelation.

Das verhindert beispielsweise:

```text
Welt --BESTEHT_AUS--> Feuer
```

wenn im Original lediglich steht, dass dies innerhalb einer alten Lehre geglaubt
wurde. Zulässig ist dagegen:

```text
Vier-Elemente-Lehre --ENTHAELT--> Feuer
```

sofern das exakte Zitat diese Aussage trägt und der Kontext im Subjekt erhalten ist.

## Neue Relationen

Eine unbekannte Relation wird niemals direkt als `custom` gelernt. Ein sauberer
Vorschlag bleibt mit seinem Zitat in der Vorschau:

```text
NSS-Ingestion review_required: 0 Aussagen Vorschau
  0001: review_required (0 Aussagen)
    RELATIONSVORSCHLAG: Biene --BESTAEUBT--> Blüte
```

Ein Commit-Versuch endet mit Exitcode `2`, verändert SQLite nicht und legt eine
Prüfliste an:

```text
%LOCALAPPDATA%\NSS\ingestion\<job-id>.review.json
```

Die Prüfliste enthält Kandidaten, Ablehnungsgründe und die minimalen Belegzitate,
aber nicht das vollständige Dokument.

Nach fachlicher Prüfung wird ein neuer Relationstyp ausdrücklich aufgenommen:

```powershell
.\scripts\nss.ps1 relation add BESTAEUBT `
  --family biological `
  --base BESTAEUBT `
  --inverse WIRD_BESTAEUBT_VON `
  --description "Überträgt Pollen auf eine Blüte" `
  --commit
```

```json
{
  "committed": true,
  "relation": {
    "name": "BESTAEUBT",
    "family": "biological",
    "directionality": "directed"
  }
}
```

Der Core lehnt Dubletten, Zahlen, überlange Namen und Satzfragmente auch bei einer
manuellen Freigabe ab. Nach der einmaligen Aufnahme erscheint die Relation beim
nächsten Ollama-Lauf im erlaubten Laufzeitkatalog.

## Kontextschutz

Der Analyzer kennzeichnet Formulierungen wie:

```text
laut, galt, sollte, nahm man an, angeblich,
Theorie, Lehre, Philosophie, Astrologie, Esoterik
```

mit `context_name`. Der aktuelle Tripel muss diesen Kontext bereits im Subjekt
bewahren. Ist das nicht möglich, wird der Claim zur Prüfung zurückgestellt. NSS
bevorzugt damit fehlendes Wissen gegenüber einer falschen universellen Aussage.

## Konfiguration und Kompatibilität

| Argument | Neue Umgebungsvariable | Alte kompatible Variable | Standard |
|---|---|---|---|
| `--ollama-url` | `NSS_OLLAMA_URL` | `NEUROFS_OLLAMA_URL` | `http://127.0.0.1:11434` |
| `--ollama-model` | `NSS_OLLAMA_MODEL` | `NEUROFS_OLLAMA_MODEL` | `qwen3.5:9b` |
| `--ollama-timeout` | `NSS_OLLAMA_TIMEOUT` | `NEUROFS_OLLAMA_TIMEOUT` | `180` |
| `--chunk-size` | – | – | `3500` |
| `--source-reliability` | – | – | bei Ollama-Commit Pflicht |

Die neue Variable gewinnt, wenn beide gesetzt sind. Ein Beispiel:

```powershell
$env:NSS_OLLAMA_MODEL = 'qwen3.5:9b'
$env:NSS_OLLAMA_TIMEOUT = '240'
.\scripts\analyze.ps1 file .\wissen.txt --analyzer ollama
```

Die Quellenzuverlässigkeit wird absichtlich nicht vom Modell geliefert. Ein
schreibender Ollama-Lauf muss sie als menschliche oder organisatorische Bewertung
explizit angeben, zum Beispiel `--source-reliability 0.85`.

Die stabilen Drahtprotokolle tragen aus Kompatibilitätsgründen weiterhin ihre
1.0-Kennung, beispielsweise `neurofs-analyzer/1` und `neurofs-learn/1`.

## Datenschutz

Bei der Standardadresse bleibt der Text auf dem lokalen Rechner. Eine abweichende
`--ollama-url` überträgt jeden Abschnitt an die dort konfigurierte Gegenstelle.
Ohne `--commit` entstehen weder Datenbankeinträge noch Status- oder Prüfdateien.

## Grenzen von 1.1

- Eingabedateien sind `.txt`; andere Formate benötigen einen Textadapter.
- NSS entscheidet nicht automatisch, ob eine Quelle wahr oder unabhängig ist.
- Eine KI-Confidence ist kein Wahrheitswert.
- Kontextreiche Aussagen, die nicht sicher als Tripel darstellbar sind, warten auf
  Prüfung statt automatisch gespeichert zu werden.
- Die Freigabe einer wirklich neuen Relationsbedeutung bleibt zunächst eine
  menschliche Entscheidung; danach wird sie automatisch wiederverwendet.

Der generische Analyzer- und Lernvertrag steht in [`api-1.0.md`](api-1.0.md).
