# NeuroFS 0.7: semantischer Relationskatalog

[English](architecture-0.7.en.md) · [Dokumentation](README.md)

Version 0.7 trennt grammatische Form von fachlicher Bedeutung. Ein Analyzer darf
natürliche Formulierungen erkennen, speichert aber stabile Relationsnamen.

```text
„Defekte Kabel können Brände verursachen.“
                    |
                    v
        KÖNNEN_VERURSACHEN        sprachliche Form
                    |
                    v
         KANN_VERURSACHEN         kanonische Relation
                    |
          +---------+---------+
          |                   |
     family=causal      modality=possible
          |                   |
          +---- base=VERURSACHT
```

`KANN_VERURSACHEN` bleibt von `VERURSACHT` getrennt. Die Datenbank behauptet daher
nicht, dass ein mögliches Ergebnis zwingend eintritt. Singular, Plural, Leerzeichen,
Bindestriche sowie deutsche Umlaut-/ASCII-Schreibweisen erzeugen dagegen keine
getrennten Kanten.

## Bedeutungsachsen

Der Katalog beschreibt jede eingebaute Relation über:

- Familie: Ursache, Abhängigkeit, Struktur, Klassifikation, Transfer, Vergleich,
  Raum, Zeit, Sicherheit oder allgemeine Assoziation.
- Basisrelation: gemeinsamer Bedeutungskern verschiedener Modalitäten.
- Modalität: behauptet, möglich, wahrscheinlich, notwendig, empfohlen, verboten
  oder erlaubt.
- Polarität: positive oder negative Aussage.
- Richtung: gerichtet oder symmetrisch.
- Gegenrelation: fachliche Leserichtung in der Gegenrichtung, sofern bekannt.
- Transitivität: fachliche Eigenschaft bestimmter Relationen wie `TEIL_VON`.

Der Katalog ist offen: unbekannte Relationsnamen bleiben aus Gründen der
Rückwärtskompatibilität zulässig. Analyzer sollten nach Möglichkeit die
kanonischen Namen verwenden.

## Keine automatische Schlussfolgerung

Inverse und transitive Angaben sind Metadaten, keine Erlaubnis zur Erzeugung neuer
Fakten. Aus

```text
A --UNTERART_VON--> B
B --UNTERART_VON--> C
```

kann eine Abfrage später einen erklärbaren Pfad aktivieren. 0.7 persistiert daraus
aber nicht automatisch `A --UNTERART_VON--> C`. Dasselbe gilt für symmetrische und
inverse Beziehungen. So bleiben Herkunft und tatsächliche Aussage der Quelle
erhalten.

## Schnittstellen

Der Core normalisiert bekannte Aliasse bei `link create` und `evidence observe`.
Der Ingestion- und MCP-Pfad normalisiert bereits in der Vorschau beziehungsweise
vor dem Speichern.

```powershell
.\scripts\neurofs.ps1 relation list
.\scripts\neurofs.ps1 relation describe KÖNNEN_VERURSACHEN
```

Die JSON-Ausgabe eignet sich als kontrolliertes Vokabular für einen späteren
KI-Analyzer. Ein Modell extrahiert dann Konzepte und wählt eine Relation aus diesem
Katalog; NeuroFS bleibt für Deduplizierung, Evidenz, Widerspruch und Recall
verantwortlich.

## Grenzen von 0.7

- Der eingebaute Referenz-Analyzer bleibt bewusst klein.
- Bedingungen und Mengenangaben werden noch nicht als eigene Hyperkanten modelliert.
- Der Katalog führt keine Identitätsverschmelzung aus.
- Bestehende benutzerdefinierte Relationsnamen werden nicht automatisch migriert.
- Transitive, inverse und symmetrische Metadaten erzeugen keine neuen Edges.

## Praxisbeispiel: sprachliche Variante kanonisieren

```powershell
.\scripts\neurofs.ps1 relation describe KÖNNEN_VERURSACHEN
```

Beispielausgabe, gekürzt:

```text
KANN_VERURSACHEN family=causal base=VERURSACHT modality=possible
polarity=positive direction=directed transitive=no
```

Beim folgenden Anlegen wird deshalb der kanonische Name gespeichert:

```powershell
.\scripts\neurofs.ps1 link create 10 11 "können verursachen" --confidence 0.8
```

```text
edge ...: 10 --KANN_VERURSACHEN--> 11
```

Aus der möglichen Aussage entsteht weder `VERURSACHT` noch eine weitere Kante.
