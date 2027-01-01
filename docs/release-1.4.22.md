# NSS 1.4.22 – Zusammenhängende Begriffe und stabile Listenprüfung

[English](release-1.4.22.en.md) · [Dokumentation](README.md)

NSS 1.4.22 härtet den automatischen Lernpfad anhand des Sonnen-Referenzlaufs ab.
Die Version verhindert zwei Arten künstlicher Knotennamen und repariert zugleich
die automatische Freigabe eindeutig belegter Aufzählungen.

## Ein Begriff muss aus einer Quellphrase stammen

Ein lokales Modell darf Wörter nicht aus getrennten Teilen eines Satzes zu einem
neuen Begriff zusammensetzen. Aus diesem Beleg:

```text
der kurzwellige (violette und blaue) Anteil der sichtbaren Sonnenstrahlung
```

wird deshalb nicht automatisch der allgemeinere Knoten `kurzwellige Strahlung`
gebildet. Ein mehrteiliger Knotenname muss als zusammenhängende Phrase vorkommen;
gewöhnliche deutsche Flexionsformen dürfen dabei weiterhin normalisiert werden.

Ausdrückliche Benennungen bleiben möglich. Die Quellphrase
`nach Milanković benannte Zyklen` darf beispielsweise als wiederverwendbarer
Knoten `Milanković-Zyklen` gespeichert werden.

## Grammatisch eigenständige Knotennamen

NSS erkennt nun auch beschädigte Folgen mehrerer Adjektive. Der aus einer
flektierten Quellphrase falsch zusammengesetzte Name

```text
feine dunklen Streifen
```

wird gesperrt. Eine korrekte, eigenständig verwendbare Form wäre
`feine dunkle Streifen`. Die technische Prüfung erzeugt diese Korrektur nicht
selbst, sondern verlangt weiterhin einen eindeutig belegten Kandidaten.

## Sichere Aufzählungen nach der Zweitprüfung

Explizite Strukturangaben wie

```text
SDO beinhaltet die Instrumente EVE, HMI und AIA.
```

bilden eine gemeinsame Aufzählungsgruppe. Wenn die lokale Zweitprüfung den
Belegausschnitt erweitert, bleibt für die Freigabeschwelle die ursprüngliche
Gruppenidentität erhalten. Damit können eindeutige, mit mindestens `0.95`
bestätigte Listeneinträge weiterhin automatisch angenommen werden, ohne die
allgemeine Annahmeschwelle zu senken.

## Kompatibilität

- Programmversion: `1.4.22`
- Extraktionsprompt: `nss-ollama-de-v26`
- Prüfprompt: `nss-ollama-review-de-v34`
- SQLite-Schema: unverändert Version `1`
- öffentliche Analyzer-, Lern-, Review- und MCP-Protokolle: unverändert

Bereits erzeugte Prüflisten werden nicht nachträglich verändert. Für einen neuen
Vergleich desselben Textes ist `--force` erforderlich; NSS erzeugt dabei eine neue
Job-ID und bewahrt den älteren Review.
