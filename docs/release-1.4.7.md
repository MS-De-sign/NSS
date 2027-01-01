# NSS 1.4.7 – Breitere Sprachabdeckung ohne Sicherheitsverlust

[English](release-1.4.7.en.md) · [Dokumentation](README.md)

NSS 1.4.7 härtet den lokalen Lernprozess an einem kurzen Text über Gras ab. Das
Ziel ist nicht, diesen einen Themenbereich speziell zu behandeln. Die neuen Regeln
beschreiben allgemeine deutsche Satzmuster und gelten ebenso für andere Inhalte.

## Was sich verbessert

### Rolle und Zweck bleiben getrennt

Formulierungen mit `als` beschreiben häufig eine Rolle, Formulierungen mit `für`,
`zur`, `zum` oder `bei der Produktion` dagegen einen Zweck:

```text
Gras wird als Tierfutter verwendet.
Gras --DIENT_ALS--> Tierfutter

Grassilage wird bei der Produktion von Biogas eingesetzt.
Grassilage --WIRD_VERWENDET_FUER--> Produktion von Biogas
```

Auch beide Aussagen aus demselben Satz bleiben möglich:

```text
Grassilage wird als Substrat bei der Produktion von Biogas eingesetzt.

Grassilage --DIENT_ALS---------------> Substrat
Grassilage --WIRD_VERWENDET_FUER-----> Produktion von Biogas
```

### Modalität gilt für das zugehörige Prädikat

Ein späteres `kann` macht nicht mehr automatisch jede frühere Aussage desselben
Satzes unsicher:

```text
Gras wird zur Dachabdeckung verwendet, die auch als Dachbegrünung erfolgen kann.

Gras --WIRD_VERWENDET_FUER--> Dachabdeckung
```

Steht das Modalwort unmittelbar bei der Verwendung, bleibt die Aussage dagegen
korrekt als Möglichkeit geschützt:

```text
Gras kann als Tierfutter verwendet werden.
```

Dieser Satz darf nicht unbeaufsichtigt als unbedingter Fakt verstärkt werden.

### Weitere deutsche Satzformen

- `trat ... auf` beziehungsweise `traten ... auf` wird als getrennte Form von
  `TRITT_AUF_IN` erkannt,
- `gehört zu`, `gehören zu` und die vorgeschlagenen Relationsnamen `GEHOERT_ZU`
  beziehungsweise `GEHOEREN_ZU` werden auf `IST_ZUGEORDNET_ZU` abgebildet,
- `wird genannt` und `wird einfach genannt` werden auf
  `WIRD_BEZEICHNET_ALS` abgebildet,
- eine zusätzliche Rollenprüfung blockiert ein Subjekt, das nur in einem späteren
  Nebensatz vorkommt.

## Ergebnis am Gras-Regressionsfall

Der bestehende Prüflauf enthielt 51 zusammengeführte Kandidaten. Mit den Regeln von
1.4.6 war der Endstand:

```text
1 automatisch bestätigt
42 automatisch abgelehnt
8 offen
```

Eine rein deterministische erneute Abschirmung derselben Kandidaten mit 1.4.7
ergibt:

```text
16 bekannte Claims
5 Relationsvorschläge
30 abgelehnte Kandidaten
```

Vier der bekannten Claims verwenden `IST_ZUGEORDNET_ZU`. Sie bleiben bewusst
manuell, da Zugehörigkeitsformulierungen je nach Kontext unterschiedliche Arten
von Einordnung ausdrücken können. Die Auswertung war kein neuer Ollama-Lauf und hat
die Wissensdatenbank nicht verändert.

## Erneut testen

Für den echten Vergleich muss derselbe kurze Text vollständig neu extrahiert
werden, weil 1.4.7 auch den Extraktionsprompt ändert:

```powershell
.\scripts\analyze.ps1 file .\wissen-gras.txt `
  --analyzer ollama `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900 `
  --chunk-size 1600 `
  --auto-review `
  --review `
  --force
```

Ohne einen anschließenden Review-Commit bleibt `knowledge.db` unverändert.

## Kompatibilität

- Programmversion: `1.4.7`
- Extraktionsprompt: `nss-ollama-de-v11`
- Prüfprompt: `nss-ollama-review-de-v15`
- SQLite-Schema: unverändert Version 1
- öffentliche Lern-, Review-, Analyzer- und MCP-Protokolle: unverändert
