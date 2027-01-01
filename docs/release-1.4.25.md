# NSS 1.4.25 – qualifizierte Kurzformen und Ereignissubjekte

[English](release-1.4.25.en.md) · [Dokumentation](README.md)

NSS 1.4.25 folgt aus dem Sonnenlauf mit 1.4.24. Der Lauf bestätigte die neuen
Rollenregeln, zeigte aber drei weitere Grenzen: Eine anaphorische Kurzform verlor
ihre fachliche Qualifikation, ein besessener Begriff übernahm die Wirkung seines
übergeordneten Ereignisses und ein korrekter Streuungsmechanismus enthielt noch
seinen Ortszusatz.

## Qualifizierte Anaphern

```text
Der Ionisationsgrad von Wasserstoff fällt ab.
Er ist hauptsächlich von der Temperatur abhängig.
```

NSS speichert nicht mehr den zu allgemeinen Knoten `Ionisationsgrad`, sondern:

```text
Ionisationsgrad von Wasserstoff --HAENGT_AB_VON--> Temperatur
```

Die Reparatur ist auf eine ausdrücklich belegte qualifizierte Phrase und einen
eindeutigen Pronomenbezug innerhalb des Belegausschnitts begrenzt.

## Benennungen nach Klammerdefinitionen

Wenn eine Quelle zuerst `dunkle Linien (Absorptionslinien)` einführt und später
`sie werden Fraunhoferlinien bezeichnet` schreibt, wird die generische Kurzform
`Linien` auf den ausdrücklich definierten Begriff zurückgeführt:

```text
Absorptionslinien --WIRD_BEZEICHNET_ALS--> Fraunhoferlinien
```

Ohne eindeutige Definition findet keine automatische Ersetzung statt.

## Ereignis und besessener Begriff

```text
Die Entwicklung des Teleskops führte zu einer systematischen Erforschung.
```

Der grammatische Satzgegenstand ist `Entwicklung des Teleskops`. Der darin
enthaltene Begriff `Teleskop` darf die Kausalrelation nicht übernehmen. Der
technisch gesperrte Satz wird einmal gezielt erneut extrahiert, damit das lokale
Modell den vollständigen Ereignisknoten liefern kann.

## Wiederverwendbarer Streuungsmechanismus

Aus dem Modellkandidaten

```text
Rayleigh-Streuung in der Erdatmosphäre
```

wird bei `WIRD_GESTREUT_DURCH` der atomare Mechanismus `Rayleigh-Streuung`.
Der Ortszusatz bleibt im Beleg erhalten, wird aber nicht Teil des
Mechanismusknotens.

## Widersprüchliche lokale Modellurteile

Zwei eng erkennbare Widersprüche lösen nun eine gezielte Einzelwiederholung aus:

- Das Modell nennt die Erdatmosphäre selbst als Absorber, lehnt die aktive
  `ABSORBIERT`-Richtung aber gleichzeitig als angeblich umgekehrt ab.
- Das Modell schreibt, die Quelle sage ausdrücklich `X resembles Y`, lehnt aber
  gleichzeitig `X --AEHNELT--> Y` ab.

Die deterministischen Regeln ersetzen die lokale Zweitprüfung nicht. Sie erkennen
nur, dass Entscheidung und Begründung beziehungsweise bereits geprüfte Satzrollen
nicht zusammenpassen.

## Eng begrenzte Freigabe ab 0.95

Nach vollständiger Quellen-, Rollen-, Richtungs-, Modalitäts- und Knotenprüfung
dürfen nun auch eindeutige Aussagen dieser Formen ab `0.95` angenommen werden:

```text
Bild --AEHNELT--> Aufspaltung
Leben auf der Erde --HAENGT_AB_VON--> Sonne
```

## Kompatibilität

- Programmversion: `1.4.25`
- Extraktionsprompt: `nss-ollama-de-v29`
- Prüfprompt: `nss-ollama-review-de-v37`
- SQLite-Schema: unverändert Version `1`
- öffentliche Analyzer-, Lern-, Review- und MCP-Protokolle: unverändert

Bereits erzeugte Reviews werden nicht verändert. Ein Vergleich desselben Textes
mit 1.4.25 benötigt erneut `--force`.
