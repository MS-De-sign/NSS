#pragma once

#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

// Translate presentation only. Identifiers, names, catalog entries and JSON
// stay in their original form, including when a name equals a UI label.
struct CliLanguage {
    bool german = false;
    bool english = false;

    void parse(std::vector<std::string>& args) {
        bool selected = false;
        for (auto it = args.begin(); it != args.end();) {
            if (*it != "--language" && it->compare(0, 11, "--language=") != 0) {
                ++it;
                continue;
            }
            auto first = it;
            std::string value;
            if (*it == "--language") {
                if (++it != args.end()) value = *it++;
            } else {
                value = it->substr(11);
                ++it;
            }
            if (selected || (value != "german" && value != "english")) {
                throw std::invalid_argument("specify --language once: german | english");
            }
            german = value == "german";
            english = value == "english";
            selected = true;
            it = args.erase(first, it);
        }
    }

    const char* operator()(const char* en, const char* de) const {
        return german ? de : en;
    }

    // Match both fields so that a user-supplied definition is never replaced.
    std::string description(const std::string& name, const std::string& stored) const {
        if (!english) return stored;
        struct Gloss { const char* key; const char* original; const char* translation; };
        static constexpr Gloss glossary[] = {
            {"KORRELIERT_MIT", "Belegte Korrelation ohne Kausalitaet", "Documented correlation without a causal claim"},
            {"VERBUNDEN_MIT", "Allgemeine symmetrische Verbindung", "General symmetric connection"},
            {"ERZEUGT", "Erzeugt ein Ergebnis", "Produces a result"},
            {"KANN_ERZEUGEN", "Kann ein Ergebnis erzeugen", "Can produce a result"},
            {"FUEHRT_ZU", "Fuehrt zu einer Folge", "Leads to an outcome"},
            {"KANN_FUEHREN_ZU", "Kann zu einer Folge fuehren", "Can lead to an outcome"},
            {"TRAEGT_BEI_ZU", "Leistet einen ausdruecklichen Beitrag zu einer Folge", "Contributes explicitly to an outcome"},
            {"VERHINDERT", "Verhindert ein Ergebnis", "Prevents an outcome"},
            {"KANN_VERHINDERN", "Kann ein Ergebnis verhindern", "Can prevent an outcome"},
            {"VERURSACHT", "Direkte Ursache", "Direct cause"},
            {"KANN_VERURSACHEN", "Moegliche Ursache", "Possible cause"},
            {"ERHOEHT_SICH_UM", "Erhoeht sich um einen ausdruecklich genannten Betrag", "Increases by a specified amount"},
            {"VERAENDERT", "Veraendert eine benannte Eigenschaft; Umfang und Bedingungen bleiben Aussageeigenschaften", "Changes a named property. The claim retains the scope and conditions."},
            {"HAT_UNTERART", "Besitzt eine Unterart", "Has a subtype"},
            {"INSTANZ_VON", "Konkrete Instanz einer Klasse", "Specific instance of a class"},
            {"IST_ZUGEORDNET_ZU", "Ist einer Kategorie oder einem Bereich zugeordnet", "Belongs to a category or domain"},
            {"KLASSIFIZIERT", "Ordnet etwas nach ausdruecklichen Kriterien ein", "Classifies something by explicit criteria"},
            {"UNTERART_VON", "Taxonomische Unterordnung", "Taxonomic subtype"},
            {"WIRD_CHEMISCH_BESCHRIEBEN_ALS", "Fachspezifische Beschreibung", "Description in a specific discipline"},
            {"WIRD_UNTERGLIEDERT_NACH", "Wird nach einem ausdruecklich genannten Kriterium untergliedert", "Is subdivided by a stated criterion"},
            {"AEHNELT", "Aehnlichkeit ohne Identitaet", "Similarity without a claim of identity"},
            {"SICHERER_ALS", "Vergleich der Sicherheit", "Safety comparison"},
            {"STAERKER_ALS", "Vergleich der Staerke", "Strength comparison"},
            {"REGULIERT", "Reguliert eine ausdruecklich genannte Groesse", "Regulates a named quantity"},
            {"STEUERT", "Steuert einen Vorgang oder ein System", "Controls a process or system"},
            {"WIRD_GESTEUERT_VON", "Wird durch einen Akteur oder ein System gesteuert", "Is controlled by an actor or a system"},
            {"WIRD_GESTEUERT_DURCH", "Wird durch ein Mittel oder Verfahren gesteuert", "Is controlled through a means or method"},
            {"ENTWICKELT", "Entwickelt ein technisches oder gedankliches Ergebnis", "Develops a technical or conceptual result"},
            {"WIRD_ENTWICKELT_VON", "Wird von einem Entwickler entwickelt", "Is developed by a named developer"},
            {"VOLLENDET", "Vollendet ein Werk oder Ergebnis", "Completes a work or result"},
            {"WIRD_ERSTELLT_MIT", "Wird mit einem Mittel oder Verfahren erstellt", "Is created using a tool or method"},
            {"WIRD_VEREHRT_IN", "Wird in einem kulturellen Kontext verehrt", "Is revered in a cultural context"},
            {"BASIERT_AUF", "Beruht auf einer ausdruecklichen Grundlage", "Rests on an explicit basis"},
            {"BEDINGT", "Ist Bedingung fuer einen Zusammenhang", "Is a condition for a relationship"},
            {"WIRD_BEDINGT_DURCH", "Wird durch eine Bedingung bestimmt", "Is determined by a condition"},
            {"BENOETIGT", "Notwendige Voraussetzung", "Necessary prerequisite"},
            {"ERMOEGLICHT", "Ermoeglicht einen Vorgang", "Enables a process"},
            {"HAENGT_AB_VON", "Abhaengigkeit von einer Bedingung oder Groesse", "Depends on a condition or quantity"},
            {"BESCHREIBT", "Beschreibt einen Gegenstand oder Zustand", "Describes an object or state"},
            {"BESITZT", "Besitzt ein ausdruecklich genanntes Merkmal oder Objekt", "Has a specified feature or object"},
            {"GEKENNZEICHNET_DURCH", "Ist durch ein ausdruecklich genanntes Merkmal gekennzeichnet", "Is characterized by a stated feature"},
            {"IST_SICHTBARER_AUSDRUCK_VON", "Sichtbarer Ausdruck eines Vorgangs", "Visible manifestation of a process"},
            {"STELLT_DAR", "Stellt einen Inhalt oder Sachverhalt dar", "Represents a subject or state of affairs"},
            {"WIRD_BEZEICHNET_ALS", "Wird mit einer ausdruecklichen Bezeichnung benannt", "Has an explicitly stated name"},
            {"WEIST_HIN_AUF", "Indikator ohne Identitaetsbehauptung", "Indicates something without implying identity"},
            {"DIENT_ALS", "Rolle oder Verwendung als etwas", "Serves a role or use"},
            {"KANN_DIENEN_ALS", "Moegliche Rolle oder Verwendung, keine behauptete Nutzung", "Possible role or use without asserting actual use"},
            {"DIENT_ZU", "Funktion oder Zweck", "Function or purpose"},
            {"VERWENDET", "Verwendet ein Werkzeug, Material oder Verfahren", "Uses a tool, material or method"},
            {"WIRD_VERWENDET_FUER", "Verwendungszweck", "Purpose of use"},
            {"BEWERTET", "Bewertet eine genannte Eigenschaft oder einen Gegenstand", "Evaluates a specified property or object"},
            {"ERGAENZT", "Ergaenzt einen Gegenstand oder ein Verfahren ohne es zu ersetzen", "Complements an object or method without replacing it"},
            {"LIEFERT", "Liefert ein genanntes Ergebnis oder eine Information", "Supplies a stated result or information"},
            {"SCHUETZT", "Schuetzt das genannte Ziel ohne eine absolute Schutzgarantie", "Protects the named target without guaranteeing complete protection"},
            {"BEEINFLUSST", "Allgemeiner belegter Einfluss ohne Identitaet", "Documented influence without implying identity"},
            {"WIRD_BEEINFLUSST_VON", "Wird durch einen allgemeinen Einfluss beeinflusst", "Is influenced by a stated factor"},
            {"KANN_BEEINFLUSSEN", "Moeglicher allgemeiner Einfluss", "Possible influence"},
            {"BESTIMMT", "Bestimmt einen Verlauf oder Zustand", "Determines a course or state"},
            {"WIRD_BESTIMMT_VON", "Wird durch einen Einfluss bestimmt", "Is determined by an influence"},
            {"DESTABILISIERT", "Destabilisiert einen Zustand oder Bestand", "Destabilizes a state or population"},
            {"KANN_DESTABILISIEREN", "Kann einen Zustand oder Bestand destabilisieren", "Can destabilize a state or population"},
            {"DOMINIERT", "Dominiert einen ausdruecklich genannten Zusammenhang", "Dominates a stated context"},
            {"ERHOEHT", "Erhoeht einen Wert oder ein Risiko", "Increases a value or risk"},
            {"KANN_ERHOEHEN", "Kann einen Wert oder ein Risiko erhoehen", "Can increase a value or risk"},
            {"ERSCHWERT", "Macht einen Vorgang schwieriger ohne ihn zu verhindern", "Makes a process more difficult without preventing it"},
            {"KANN_ERSCHWEREN", "Kann einen Vorgang erschweren ohne ihn zwingend zu verhindern", "Can make a process harder without necessarily preventing it"},
            {"FOERDERT", "Foerdert einen Vorgang oder Zustand", "Promotes a process or state"},
            {"KANN_FOERDERN", "Kann einen Vorgang oder Zustand foerdern", "Can promote a process or state"},
            {"PRAEGT", "Praegt einen Zustand oder Verlauf", "Shapes a state or course"},
            {"WIRD_GEPRAEGT_VON", "Wird durch einen Einfluss gepraegt", "Is shaped by an influence"},
            {"SCHAEDIGT", "Schaedigt ein ausdruecklich genanntes Ziel", "Harms a specified target"},
            {"KANN_SCHAEDIGEN", "Kann ein ausdruecklich genanntes Ziel schaedigen", "Can harm a specified target"},
            {"STABILISIERT", "Stabilisiert einen genannten Zustand oder Bestand", "Stabilizes a state or population"},
            {"KANN_STABILISIEREN", "Kann einen genannten Zustand oder Bestand stabilisieren", "Can stabilize a state or population"},
            {"VERDRAENGT", "Verdraengt etwas aus einem Bestand oder Bereich", "Displaces something from a population or area"},
            {"KANN_VERDRAENGEN", "Kann etwas aus einem Bestand oder Bereich verdraengen", "Can displace something from a population or area"},
            {"VERRINGERT", "Verringert einen Wert oder ein Risiko", "Decreases a value or risk"},
            {"KANN_VERRINGERN", "Kann einen Wert oder ein Risiko verringern", "Can decrease a value or risk"},
            {"BETRAEGT", "Besitzt einen ausdruecklich genannten Wert", "Has an explicitly stated value"},
            {"ENTSPRICHT", "Belegte Entsprechung von Groessen, keine Begriffsidentitaet", "Documented equivalence of quantities without equating concepts"},
            {"ERFASST", "Erfasst eine Beobachtung oder Messgroesse", "Records an observation or measured quantity"},
            {"MISST", "Messinstrument misst eine Groesse", "An instrument measures a quantity"},
            {"WIRD_GEMESSEN_MIT", "Groesse wird mit einem Instrument gemessen", "A quantity is measured using an instrument"},
            {"EMPFOHLEN_FUER", "Empfehlung fuer einen Zweck", "Recommendation for a purpose"},
            {"HAT_VORRANG_VOR", "Hat ausdruecklich Vorrang vor etwas", "Takes explicit precedence over something"},
            {"VERSTOESST_GEGEN", "Verletzt eine Regel oder Konvention", "Violates a rule or convention"},
            {"STREUT", "Streut Licht oder andere Strahlung", "Scatters light or other radiation"},
            {"WIRD_GESTREUT_DURCH", "Wird durch ein Medium oder Objekt gestreut", "Is scattered by a medium or object"},
            {"FUEHRT_AUS", "Fuehrt einen Befehl, Vorgang oder eine Operation aus", "Executes a command, process or operation"},
            {"VERARBEITET", "Verarbeitet Daten, Signale oder Material", "Processes data, signals or material"},
            {"VEROEFFENTLICHT", "Veroeffentlicht Daten oder Informationen", "Publishes data or information"},
            {"UNTERSUCHT", "Untersucht einen Gegenstand fachlich", "Conducts a technical investigation of a subject"},
            {"WIRD_GELOESCHT_MIT", "Geeignetes Loeschmittel", "Suitable extinguishing agent"},
            {"DARF_NICHT_GELOESCHT_WERDEN_MIT", "Verbotenes Loeschmittel", "Prohibited extinguishing agent"},
            {"BEFINDET_SICH_AUSSERHALB_VON", "Befindet sich ausserhalb eines Bereichs", "Is located outside an area"},
            {"BEFINDET_SICH_IN", "Raeumliche Lage", "Spatial location"},
            {"BEWEGT", "Versetzt ein benanntes Objekt physisch in Bewegung; keine emotionale Wirkung", "Physically moves a named object"},
            {"BILDET_ZENTRUM_VON", "Bildet das Zentrum eines Systems", "Forms the center of a system"},
            {"DRINGT_EIN_IN", "Dringt in einen Bereich oder eine Struktur ein", "Enters an area or structure"},
            {"ERREICHT", "Erreicht ein ausdruecklich genanntes Ziel", "Reaches a stated target"},
            {"ERSTRECKT_SICH_IN", "Erstreckt sich in einen Bereich hinein", "Extends into an area"},
            {"GRENZT_AN", "Grenzt raeumlich an etwas an", "Borders an adjacent area"},
            {"LIEGT_OBERHALB_VON", "Liegt raeumlich oberhalb von etwas", "Is located above something"},
            {"NAHE_BEI", "Raeumliche Naehe", "Spatial proximity"},
            {"TRITT_AUF_IN", "Tritt in einem Gebiet oder Kontext auf", "Occurs in an area or context"},
            {"BINDET", "Bindet einen Stoff oder eine Ressource", "Binds a substance or resource"},
            {"SPEICHERT", "Speichert Daten oder andere Informationen", "Stores data or other information"},
            {"BESTEHT_AUS", "Zusammensetzung", "Composition"},
            {"ENTHAELT", "Enthaelt einen Bestandteil", "Contains a component"},
            {"KOMBINIERT", "Kombiniert mehrere ausdruecklich genannte Bestandteile", "Combines several specified components"},
            {"TEIL_VON", "Teil-Ganzes-Beziehung", "Part of a whole"},
            {"DAUERT", "Ausdruecklich genannte Dauer", "Explicitly stated duration"},
            {"FOLGT_AUF", "Zeitliche Folge", "Temporal sequence"},
            {"ABSORBIERT", "Absorbiert einen Stoff oder Strahlung", "Absorbs a substance or radiation"},
            {"BEWAESSERT", "Versorgt ein Ziel mit Wasser", "Supplies water to a target"},
            {"GIBT_AB", "Abgabe eines Stoffes oder einer Energie", "Gives off a substance or energy"},
            {"KANN_ABGEBEN", "Kann einen Stoff oder Energie abgeben", "Can give off a substance or energy"},
            {"NIMMT_AUF", "Aufnahme eines Stoffes oder einer Energie", "Takes in a substance or energy"},
            {"KANN_AUFNEHMEN", "Kann einen Stoff oder Energie aufnehmen", "Can take in a substance or energy"},
            {"SETZT_FREI", "Freisetzung eines Stoffes oder einer Energie", "Releases a substance or energy"},
            {"STRAHLT_AUS", "Strahlt Energie, Licht oder andere Strahlung aus", "Emits energy, light or other radiation"},
            {"WIRD_EINGELAGERT_IN", "Wird in ein benanntes Material oder eine Struktur eingebracht", "Is embedded in a named material or structure"},
            {"WANDELT_UM_IN", "Umwandlung in ein Ergebnis", "Converts something into a result"},
            {"ZERLEGT", "Zerlegt etwas in getrennte Bestandteile", "Breaks something into separate components"},
            {"KANN_ZERLEGEN", "Kann etwas in getrennte Bestandteile zerlegen", "Can break something into separate components"}
        };
        for (const auto& entry : glossary) {
            if (name == entry.key && stored == entry.original) return entry.translation;
        }
        return stored;
    }

    std::string detail(const std::string& value) const {
        if (!german) return value;
        static const std::pair<std::string, std::string> messages[] = {
            {"strengthened", "verstärkt"},
            {"weakened", "abgeschwächt"},
            {"unchanged", "unverändert"},
            {"new", "neu"},
            {"canonical", "Hauptname"},
            {"node does not exist", "Knoten nicht gefunden"},
            {"node already exists; use node get-or-create", "Knoten bereits vorhanden. Verwende node get-or-create."},
            {"unknown option: ", "Unbekannte Option: "},
            {"duplicate option: ", "Doppelte Option: "},
            {"missing value for ", "Fehlender Wert für "},
            {"cannot open traversal trace: ", "Abrufspur kann nicht geöffnet werden: "},
            {"learn manifest could not be opened: ", "Lernplan kann nicht geöffnet werden: "},
            {"invalid command; use --help for usage", "Ungültiger Befehl. Mit --help die Hilfe anzeigen."},
            {"node types differ; inspect the duplicate and pass --allow-cross-type explicitly", "Unterschiedliche Typen. Dublette prüfen und --allow-cross-type ausdrücklich angeben."},
            {"cross-type merge requires identical normalized canonical names", "Typübergreifendes Zusammenführen erfordert gleiche normalisierte Hauptnamen."},
            {"merge would turn an explicit relation into a self-link", "Die Zusammenführung würde eine Selbstverbindung erzeugen."},
            {"duplicate edges contain conflicting evidence from one item", "Doppelte Kanten enthalten widersprüchliche Belege aus einem Eintrag."},
            {"source and target node must differ", "Quell- und Zielknoten müssen verschieden sein."},
            {"alias already resolves through the canonical name", "Der Alias stimmt mit dem Hauptnamen überein."},
            {"a node cannot be linked to itself", "Ein Knoten kann nicht mit sich selbst verbunden werden."},
            {"source and target nodes must exist", "Quell- und Zielknoten müssen vorhanden sein."},
            {"relation already exists in the catalog", "Die Relation steht bereits im Katalog."},
            {"relation is not in the catalog", "Die Relation steht nicht im Katalog."},
            {"adding a new relation requires explicit --commit after review", "Zum Anlegen der Relation nach der Prüfung --commit angeben."},
            {"relation description must contain at least 12 characters and two words", "Die Beschreibung benötigt mindestens zwölf Zeichen und zwei Wörter."},
            {"a negative relation requires an existing positive base relation", "Eine negative Relation benötigt eine vorhandene positive Basisrelation."},
            {"a negative relation must reference an existing positive base relation", "Die negative Relation muss auf eine vorhandene positive Basisrelation verweisen."},
            {"weight must be finite", "Das Gewicht muss endlich sein."},
            {"confidence must be between 0 and 1", "Die Konfidenz muss zwischen 0 und 1 liegen."},
            {"extraction confidence must be between 0 and 1", "Die Extraktionssicherheit muss zwischen 0 und 1 liegen."},
            {"reliability must be between 0 and 1", "Die Zuverlässigkeit muss zwischen 0 und 1 liegen."},
            {"source reliability must be between 0 and 1", "Die Quellenzuverlässigkeit muss zwischen 0 und 1 liegen."},
            {"information source does not exist", "Informationsquelle nicht gefunden."},
            {"information item does not exist", "Informationseintrag nicht gefunden."},
            {"stance must be support or contradict", "Die Belegwirkung muss support oder contradict sein."},
            {"evidence cannot turn a node into itself", "Ein Beleg darf keine Selbstverbindung erzeugen."},
            {"depth must be at least 1", "Die Tiefe muss mindestens 1 sein."},
            {"depth is too large", "Die Tiefe ist zu groß."},
            {"activation budget must be at least 1", "Das Aktivierungsbudget muss mindestens 1 sein."},
            {"minimum score must be a finite non-negative number", "Der Mindestwert muss endlich und nicht negativ sein."},
            {"recency half-life must be a finite non-negative number", "Die Halbwertszeit muss endlich und nicht negativ sein."},
            {"direction must be both, out, or in", "Die Richtung muss both, out oder in sein."},
            {"backup path must not be empty", "Der Sicherungspfad darf nicht leer sein."},
            {"backup path must differ from the active database", "Die Sicherung benötigt eine andere Datei als die aktive Datenbank."},
            {"backup path already exists; choose a new file", "Sicherungsdatei bereits vorhanden. Eine neue Datei wählen."},
            {"restore source path must not be empty", "Der Pfad zur Sicherung darf nicht leer sein."},
            {"restore requires a file-backed active database", "Die aktive Datenbank muss eine Datei sein."},
            {"restore source does not exist", "Die angegebene Sicherung existiert nicht."},
            {"restore source must differ from the active database", "Sicherung und aktive Datenbank müssen verschiedene Dateien sein."},
            {"backup passed full integrity and foreign-key validation", "Die Sicherung hat die Integritäts- und Fremdschlüsselprüfung bestanden."},
            {"legacy backup passed validation and will be migrated during restore", "Die ältere Sicherung ist gültig und wird beim Wiederherstellen migriert."},
            {"learn manifest must not exceed 8 MiB", "Der Lernplan darf höchstens 8 MiB groß sein."},
            {"learn manifest could not be read completely", "Der Lernplan konnte nicht vollständig gelesen werden."},
            {"learn manifest is not valid JSON", "Der Lernplan ist kein gültiges JSON."},
            {"learn manifest has no root object", "Im Lernplan fehlt das Hauptobjekt."},
            {"learn manifest protocol must be neurofs-learn/1 or nss-learn/2", "Gültige Protokolle sind neurofs-learn/1 und nss-learn/2."},
            {"learn manifest claims must be an array", "claims muss im Lernplan eine Liste sein."},
            {"qualifiers require an object and protocol nss-learn/2", "qualifiers benötigt ein Objekt und das Protokoll nss-learn/2."},
            {"learn batch requires at least one claim", "Der Lernplan erfordert mindestens eine Aussage."},
            {"learn batch accepts at most 500 claims", "Der Lernplan darf höchstens 500 Aussagen enthalten."},
            {"rollback expectations must be non-negative", "Die erwarteten Zähler dürfen nicht negativ sein."},
            {"information item belongs to a different source", "Der Eintrag gehört zu einer anderen Quelle."},
            {" must be a positive integer", " muss eine positive Ganzzahl sein."},
            {" must be a non-negative integer", " muss eine nicht negative Ganzzahl sein."},
            {" must be a number", " muss eine Zahl sein."},
            {" must not be empty", " darf nicht leer sein."},
        };
        for (const auto& [source, translated] : messages) {
            if (source == value) return translated;
            if (source.back() == ' ' && value.compare(0, source.size(), source) == 0) {
                return translated + value.substr(source.size());
            }
            if (source.front() == ' ' && value.size() >= source.size() &&
                value.compare(value.size() - source.size(), source.size(), source) == 0) {
                return value.substr(0, value.size() - source.size()) + translated;
            }
        }
        return value;
    }
};
