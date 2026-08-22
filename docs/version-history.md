# Versionsverlauf von NSS – Neural Storage System

Diese Datei hält die Entwicklungsschritte fest. Die GitHub-Startseite zeigt nur den
aktuellen Stand, damit neue Leser nicht zuerst durch historische Details navigieren
müssen.

## 1.2.0 – Manuelle Lernprüfung vor dem Speichern

- neues Terminalmenü für die Prüfung jedes Analyzer-Kandidaten,
- Entscheidungen `Erlauben`, `Bearbeiten`, `Zuordnen`, `Ablehnen` und `Später`,
- fortsetzbare, versionierte Prüflisten außerhalb der Wissensdatenbank,
- zusätzliche globale Bestätigung vor dem Freigeben eines neuen Relationstyps,
- Identitätsschutz bleibt auch bei manueller Bearbeitung aktiv,
- atomarer Abschluss für höchstens 500 freigegebene Claims,
- nichtinteraktive JSON-Befehle für Skripte und Integrationen,
- unverändertes SQLite-Schema und kompatible 1.0-Protokolle.

Beispiel:

```powershell
.\scripts\analyze.ps1 file .\wissen.txt --analyzer ollama --review
.\scripts\analyze.ps1 review
```

```text
[1] Erlauben  [2] Bearbeiten  [3] Ablehnen  [4] Später  [Q] Beenden
```

## 1.1.0 – NSS-Rebranding und gehärteter lokaler Ollama-Analyzer

- öffentlicher Name **NSS – Neural Storage System** mit kompatiblen NeuroFS-Aliassen,
- direkte Anbindung an eine lokale Ollama-HTTP-API,
- automatische Abschnittsanalyse vollständiger `.txt`-Dateien,
- exakte Belegzitate, atomare Prüfsperre und Kontextschutz,
- kontrollierte Freigabe neuer Relationstypen,
- verpflichtende Quellenzuverlässigkeit bei schreibenden Ollama-Läufen,
- wählbares Modell, Serveradresse und Zeitlimit,
- zusätzlicher Schutz vor unbeabsichtigten Identitätsbehauptungen,
- Vorschau bleibt Standard; nur `--commit` schreibt Evidenz.

Beispiel:

```powershell
.\scripts\analyze.ps1 file .\wissen.txt --analyzer ollama
```

```text
NSS-Ingestion preview: 3 Aussagen Vorschau
```

## 1.0.0 – Stable Core

- explizite Schema-Version und transaktionale Migration,
- Datenbankprüfung, Online-Backup und abgesichertes Restore,
- atomarer Lernvertrag mit Vorschau und höchstens 500 Claims je Batch,
- versionierte Analyzer-, Lern-, Antwort- und Kontextprotokolle,
- getrennte Anzeige von Unterstützung und Widerspruch,
- reproduzierbare Größen-, Lern- und Abrufbenchmarks,
- fester End-to-End-Release-Test,
- geprüfte Windows- und Linux-Laufzeitpakete.

Beispiel:

```powershell
.\scripts\nss.ps1 database version
.\scripts\nss.ps1 database check --full
```

```text
schema_version=1 supported_schema_version=1
database check passed: mode=full schema=1 foreign_key_violations=0
```

## 0.9.2 – Live Activity Visualization

Der 3D-Visualizer erhielt die Modi **Letzte Anfrage** und **Live**. Laufzeitspuren
von `recall`, `activate`, `answer` und `context` bleiben getrennt vom Fachwissen.

## 0.9.1 – Visualizer Controls

Hinzu kamen `Alle zeigen`, `Alle ausblenden`, gezielte Bereichsauswahl, Zoom bis
25× und Zoom auf den Punkt unter dem Mauszeiger.

## 0.9 – Associative Activation

Einführung der budgetierten Aktivierung mit Relation, Richtung, Modalität,
Confidence, Evidenz, Tiefe und optionaler Aktualität als sichtbaren Faktoren.

## 0.8.1 – Encoding Repair

Erkennung und kontrollierte Reparatur älterer Windows-1252-Daten ohne automatische
Veränderung der Node-Identität.

## 0.8 – Concept Resolution and Hygiene

Unicode-fähige Namensauflösung, kuratierte Aliasse, Hygiene-Audits und sichere
Node-Merges mit Vorschau.

## 0.7 – Relations and 3D Visualizer

Semantischer Relationskatalog mit kanonischen Relationstypen und der erste
interaktive 3D-Visualizer.

## 0.6 – Answer Layer

Nachvollziehbare Antworten aus vorhandenen Nodes. Direkte Aussagen und indirekte
Assoziationen werden getrennt.

## 0.5 – Text Ingestion

Konservative Textanalyse mit Vorschau. Nur ein ausdrückliches `--commit` übernimmt
Claims samt Herkunft als Evidenz.

## 0.4 – Local MCP Bridge

Lokale MCP-Schnittstelle sowie Funktionen zur Überwachung und Wartung der
SQLite-Datenbank.

## 0.3 – Evidence-Based Learning

Quellen, Informationsobjekte und unterstützende beziehungsweise widersprechende
Evidenz wurden Teil des Datenmodells.

## 0.2 – Multi-Hop Recall

Namensnormalisierung, `get-or-create` und Recall über mehrere zyklusfreie Pfade mit
Best-Score-Auswahl.

## 0.1 – Core

Erster C++17-/SQLite-Core mit Nodes, gerichteten gewichteten Edges, CLI und Tests.
