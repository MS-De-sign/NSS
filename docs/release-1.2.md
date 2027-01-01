# NSS 1.2.0 – Manuelle Lernprüfung

[English](release-1.2.en.md) · [Dokumentation](README.md)

Version 1.2 führt einen beaufsichtigten Lernablauf ein. Analyzer-Kandidaten werden
zunächst in einer getrennten Prüfliste gesammelt. Ein Terminalmenü lässt jede
Aussage erlauben, bearbeiten, einer bekannten Relation zuordnen, ablehnen oder für
später offenlassen. Erst die abschließende Bestätigung schreibt freigegebenes Wissen.

## Schnelltest

Windows:

```powershell
.\scripts\build.ps1 -Tests
.\scripts\analyze.ps1 text "Feuer erzeugt Wärme. Heizung erzeugt Wärme." --review
.\scripts\analyze.ps1 review
```

Linux:

```bash
sh scripts/build.sh --tests
sh scripts/analyze.sh text "Feuer erzeugt Wärme. Heizung erzeugt Wärme." --review
sh scripts/analyze.sh review
```

Beispielausgabe im Menü:

```text
Entscheidung 1 von 2 · c0001-claim-0001
Feuer --ERZEUGT--> Wärme
[1] Erlauben  [2] Bearbeiten  [3] Ablehnen  [4] Später  [Q] Beenden
```

Nach zwei Entscheidungen:

```text
Alle Kandidaten wurden entschieden.
Jetzt atomar lernen? j/N: j
Zuverlässigkeit der Quelle (0 bis 1): 0.85
Gespeichert: 1 freigegebene Aussagen.
```

Das Beispiel nimmt an, dass eine Aussage erlaubt und eine abgelehnt wurde.

## Sicherheitsgrenzen

- `--review` schreibt vor der Abschlussbestätigung nicht in `knowledge.db`.
- Entscheidungen können gespeichert und später fortgesetzt werden.
- Unbestätigte Identitätsrelationen bleiben gesperrt.
- Eine neue Relation benötigt eine zusätzliche globale Bestätigung.
- Bis zu 500 erlaubte Claims werden als ein atomarer Batch gespeichert.
- Ein wiederholter Abschluss ist idempotent.
- Der vollständige Rohtext wird nicht in der Review-Datei gespeichert.

## Kompatibilität

Das SQLite-Schema bleibt bei Version `1`. Die stabilen Kennungen wie
`neurofs-learn/1`, Starter- und Umgebungsvariablen aus NeuroFS 1.0 bleiben erhalten.
Der direkte `--commit`-Pfad aus NSS 1.1 funktioniert weiterhin für bestehende
Automationen. Der neue empfohlene menschliche Lernweg ist:

```text
--review → review-Menü → atomarer Abschluss
```

Die Review-Datei verwendet separat die neue Kennung `nss-review/1`.

## Dokumentation

- [Manuelle Lernprüfung und Befehle](architecture-1.2.md)
- [Lokaler Ollama-Analyzer](architecture-1.1.md)
- [CLI-Referenz mit Beispielen](cli-1.0.md)
- [Datenbankschema](database-schema.md)
- [Versionsverlauf](version-history.md)
