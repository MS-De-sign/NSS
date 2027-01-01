# NSS 1.3.0 – lokale automatische Vorprüfung

[English](release-1.3.en.md) · [Dokumentation](README.md)

Version 1.3 reduziert den Aufwand beim Lernen großer Textmengen. Ein optionaler
zweiter Ollama-Durchlauf prüft alle extrahierten Wissenssätze noch einmal direkt am
Originaltext. Eindeutige Fälle werden in der Prüfliste vorentschieden; nur
Zweifelsfälle erscheinen im manuellen Menü.

## Neu

- `--auto-review` für eine konservative lokale Zweitprüfung;
- optionales separates Modell über `--ollama-review-model`;
- strenger Grenzwert über `--auto-review-threshold`, Standard `0.98`;
- erneute deterministische Prüfung korrigierter Belege;
- Schutz vor automatischen Bedeutungsänderungen, Widersprüchen und Kontextverlust;
- automatische Ablehnung exakter Duplikate innerhalb eines Imports;
- getrennte Zähler für automatisch bestätigt, automatisch abgelehnt und offen;
- vollständige Einbindung in die fortsetzbare Review-Datei.

## Schnelltest

```powershell
.\scripts\analyze.ps1 file .\wissen.txt `
  --analyzer ollama `
  --ollama-model qwen3.5:27b `
  --ollama-timeout 600 `
  --auto-review `
  --review
```

Beispielausgabe, gekürzt:

```text
0001: preview (12 Kandidaten, 8 auto-bestätigt, 2 auto-abgelehnt, 2 offen)
Lokale Auto-Prüfung: 8 bestätigt, 2 abgelehnt, 2 offen
```

Danach:

```powershell
.\scripts\analyze.ps1 review
```

Nur offene Punkte werden manuell entschieden. Die Datenbank ändert sich erst nach
der abschließenden Bestätigung des atomaren Lernvorgangs.

## Kompatibilität

- Das SQLite-Schema bleibt Version `1`.
- Bestehende NSS-1.2-Review-Dateien bleiben lesbar.
- Der bisherige manuelle `--review`-Ablauf bleibt Standard.
- `--auto-review` ist nur zusammen mit `--analyzer ollama --review` zulässig.
- Die stabilen `neurofs-*/1`-Protokollkennungen bleiben unverändert.

Die vollständigen Regeln und Grenzen beschreibt
[architecture-1.3.md](architecture-1.3.md).
