# NSS 1.4.28 – lesbare UTF-8-Ausgabe unter Windows

[English](release-1.4.28.en.md) · [Dokumentation](README.md)

NSS speichert Knotennamen bereits als UTF-8. Eine Windows-Konsole mit älterer
OEM-Codepage konnte diese korrekten Bytes dennoch falsch darstellen. Aus
`Wärmekapazität` wurde dann beispielsweise `W├ñrmekapazit├ñt`. Die Datenbank war
dabei nicht beschädigt; lediglich die Terminaldarstellung war falsch.

## Automatische Korrektur

Der Windows-Starter konfiguriert vor jedem Core-Aufruf die PowerShell- und
Konsolencodierung:

```powershell
.\scripts\nss.ps1 recall 24 --depth 3 --min-score 0.2
```

Eine vorherige Ausführung von `chcp 65001` ist nicht mehr nötig. Auch der direkte
Aufruf von `nss.exe` setzt seine Windows-Konsolencodepage auf UTF-8.

Beispielausgabe:

```text
1224  concept  höchste Dichte                    ->ERREICHT  score=0.278719  depth=1
1235  concept  hohe spezifische Wärmekapazität  ->BESITZT   score=0.278719  depth=1
1260  concept  Kühlmedium                        ->DIENT_ALS score=0.278719  depth=1
```

## Automatischer Test

Der Windows-End-to-End-Test legt in einer getrennten temporären Datenbank einen
Knoten `Wärmekapazität` an. Anschließend wird dieser über `scripts/nss.ps1`
gesucht und die zurückgegebenen Bytes werden strikt als UTF-8 gelesen. Damit
wird sowohl der Core als auch der tatsächliche Benutzer-Starter geprüft.

## Kompatibilität

- Programmversion: `1.4.28`
- Datenbankschema: weiterhin `1`
- keine Migration erforderlich
- unveränderte Lern-, Review-, MCP- und Antwortprotokolle
- keine Änderung an Association Scores oder gespeicherten Zugriffsdaten
