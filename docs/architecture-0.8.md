# NeuroFS 0.8: Konzeptauflösung und Datenhygiene

[English](architecture-0.8.en.md) · [Dokumentation](README.md)

Version 0.8 trennt drei Vorgänge, die nicht verwechselt werden dürfen:

1. **Normalisierung** findet ungefährliche Schreibvarianten desselben Namens.
2. **Aliasauflösung** folgt einer ausdrücklich gespeicherten Zuordnung.
3. **Zusammenführung** verändert Node-Identitäten und benötigt immer einen
   vorher sichtbaren Plan sowie `--commit`.

Gemeinsame Nachbarn, ähnliche Namen oder ein Recall-Pfad lösen niemals automatisch
eine Alias- oder Merge-Operation aus.

## Korrektur in 0.8.1

Frühe Windows-Importe konnten einzelne Namen als Windows-1252-Bytes in SQLite
ablegen, obwohl die Spalte als `TEXT` verwendet wird. Dadurch sahen beispielsweise
zwei Nodes beide wie `Wärme` aus, besaßen intern aber unterschiedliche Bytefolgen:

```text
57 E4 72 6D 65       Windows-1252
57 C3 A4 72 6D 65    UTF-8
```

0.8.1 validiert UTF-8-Sequenzen und konvertiert nur ungültige Einzelbytes anhand der
Windows-1252-Tabelle. Bereits korrektes UTF-8 bleibt bytegenau erhalten. Beim Öffnen
werden alle Auflösungsschlüssel deterministisch neu berechnet, sodass solche
Dubletten im Audit sichtbar werden. JSON-Ausgaben konvertieren Altnamen für die
Anzeige, verändern aber den gespeicherten Node erst nach einem ausdrücklichen
`node repair ... --commit`. Das Feld `encoding_issue` unterscheidet dabei
`legacy-windows-1252` von bereits gültigem, aber doppelt dekodiertem
`utf8-mojibake`.

## Auflösung

`resolution_key` ergänzt den historischen Identitätsschlüssel. Er trimmt den Namen,
vereinheitlicht innere Leerzeichen, behandelt ASCII ohne Groß-/Kleinschreibung und
berücksichtigt deutsche Unicode-Varianten wie `Ä`/`ä`, `Ö`/`ö`, `Ü`/`ü` und
`ẞ`/`ß`. Er führt kein Stemming und keine phonetische Ähnlichkeitssuche aus.

```powershell
.\scripts\neurofs.ps1 node resolve "WÄRME"
.\scripts\neurofs.ps1 node resolve "Bank" --type concept
```

Die Ausgabe enthält keinen, einen oder mehrere Kandidaten. Mehrere Kandidaten sind
ein reguläres Ergebnis und keine Aufforderung zum automatischen Verschmelzen.

## Aliasse

Singular, Plural, Abkürzungen, Synonyme und historische Schreibweisen können
kontrolliert einem bestehenden Node zugeordnet werden:

```powershell
.\scripts\neurofs.ps1 node alias add 3 "Wärmen" --kind inflection
.\scripts\neurofs.ps1 node alias add 3 "Hitzeenergie" --kind synonym
.\scripts\neurofs.ps1 node alias list 3
```

Ein Alias legt keine Edge an. Er verändert weder Gewicht noch Confidence und gilt
nicht als Quellenbeleg. Wenn ein Alias auf mehrere Nodes desselben Typs verweist,
bricht `get-or-create` mit einer Mehrdeutigkeitsmeldung ab.

MCP stellt dieselben sicheren Grundoperationen über `neurofs_resolve`,
`neurofs_alias_add` und `neurofs_hygiene_audit` bereit. Reparaturen und
Zusammenführungen bleiben absichtlich CLI-Operationen mit sichtbarer Vorschau.

## Kodierungsreparatur

0.8.1 erkennt sowohl ungültige einzelne Windows-1252-Bytes als auch eine kleine,
deterministische Liste häufiger UTF-8/Windows-1252-Fehlinterpretationen,
beispielsweise `WÃ¤rme` → `Wärme`. Die globale Prüfung ist
schreibgeschützt:

```powershell
.\scripts\neurofs.ps1 node repair list
.\scripts\neurofs.ps1 node repair 424
```

Erst die folgende Form schreibt:

```powershell
.\scripts\neurofs.ps1 node repair 424 --commit
```

Existiert noch kein korrigierter Node, wird derselbe Node umbenannt und die alte
Schreibweise als `encoding`-Alias erhalten. Existiert der korrigierte Node bereits,
plant die Reparatur eine kontrollierte Zusammenführung.

## Kontrollierte Zusammenführung

Eine manuell bestätigte Identitätsentscheidung kann unabhängig von der
Kodierungsreparatur geplant werden:

```powershell
.\scripts\neurofs.ps1 node merge 424 3
.\scripts\neurofs.ps1 node merge 424 3 --commit
```

Der erste Aufruf zeigt betroffene Kanten, Dubletten, Selbstkanten und
Evidenzkonflikte. Ein Commit ist nur zulässig, wenn:

- beide Nodes denselben Typ haben oder ein typübergreifender Merge mit
  `--allow-cross-type` ausdrücklich freigegeben wurde,
- ein typübergreifender Merge exakt denselben normalisierten kanonischen Namen
  besitzt,
- keine vorhandene Relation zwischen ihnen zu einer verbotenen Selbstkante würde,
- doppelte Kanten keine unvereinbare Evidenz desselben Informationsobjekts tragen.

Beim Commit werden ausgehende und eingehende Kanten auf den Ziel-Node umgebogen.
Gleiche Kanten werden konsolidiert; ihre unabhängigen Evidenzdatensätze bleiben
erhalten. Der alte Anzeigename und vorhandene Aliasse wechseln zum Ziel-Node. Erst
danach wird der Quell-Node innerhalb derselben Transaktion gelöscht.

NSS 1.4.27 ergänzt dafür zunächst eine schreibgeschützte Bestandsaufnahme:

```powershell
.\scripts\nss.ps1 node duplicate list
```

Eine typübergreifende Zusammenführung benötigt zwei getrennte ausdrückliche
Entscheidungen:

```powershell
.\scripts\nss.ps1 node merge 604 1 --allow-cross-type
.\scripts\nss.ps1 node merge 604 1 --allow-cross-type --commit
```

Die erste Zeile ist weiterhin nur eine Vorschau. Der Ziel-Node `1` und dessen Typ
bleiben beim Commit erhalten. NSS führt die Treffer der Dublettenliste niemals
selbständig zusammen.

## Grenzen

- Allgemeine Unicode-Normalisierung nach NFC/NFKC ist ohne zusätzliche Bibliothek
  noch nicht enthalten.
- Deutsche Flexion wird nicht automatisch geraten. Ein falscher Plural-Alias wäre
  eine falsche Identitätsaussage und muss deshalb kuratiert werden.
- Semantische Ähnlichkeit und automatische Synonymerkennung sind nicht Bestandteil
  von 0.8.
- Zeitabhängige Identitäten und kontextabhängige Aliasräume folgen erst nach 1.0.

## Praxisbeispiel: Schreibweise wiederfinden, Identität nicht erraten

```powershell
.\scripts\neurofs.ps1 node get-or-create concept "Wärme"
.\scripts\neurofs.ps1 node get-or-create concept "  WÄRME  "
```

Beide Befehle liefern denselben Node und behalten `Wärme` als Anzeigenamen. Ein
Synonym wird dagegen nur nach einer ausdrücklichen Zuordnung aufgelöst:

```powershell
.\scripts\neurofs.ps1 node alias add 2 Hitzeenergie --kind synonym
.\scripts\neurofs.ps1 node resolve Hitzeenergie --type concept
```

```text
status=resolved  id=2  type=concept  name=Wärme  matched_by=alias
```

`Heizung` und `Feuer` werden auch dann nicht zusammengeführt, wenn beide mit Wärme
verbunden sind. Nur `node merge QUELLE ZIEL --commit` beziehungsweise bei
verschiedenen Typen zusätzlich `--allow-cross-type` darf eine zuvor geprüfte,
manuell bestätigte Identitätsentscheidung ausführen.
