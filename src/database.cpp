#include "neurofs/database.hpp"

#include <sqlite3.h>

#include <algorithm>
#include <cctype>
#include <cmath>
#include <filesystem>
#include <functional>
#include <limits>
#include <map>
#include <stdexcept>
#include <string>
#include <unordered_map>
#include <unordered_set>
#include <utility>
#include <vector>

namespace neurofs {
namespace {

constexpr double kDepthDecay = 0.85;

class Statement {
public:
    Statement(sqlite3* db, const char* sql) : db_(db) {
        const int result = sqlite3_prepare_v2(db, sql, -1, &statement_, nullptr);
        if (result != SQLITE_OK) {
            throw std::runtime_error(sqlite3_errmsg(db));
        }
    }

    ~Statement() { sqlite3_finalize(statement_); }

    sqlite3_stmt* get() const { return statement_; }

    void bind(std::int64_t index, std::int64_t value) {
        check(sqlite3_bind_int64(statement_, static_cast<int>(index), value));
    }

    void bind(std::int64_t index, double value) {
        check(sqlite3_bind_double(statement_, static_cast<int>(index), value));
    }

    void bind(std::int64_t index, const std::string& value) {
        check(sqlite3_bind_text(statement_, static_cast<int>(index), value.c_str(),
                                static_cast<int>(value.size()), SQLITE_TRANSIENT));
    }

    bool step_row() {
        const int result = sqlite3_step(statement_);
        if (result == SQLITE_ROW) {
            return true;
        }
        if (result == SQLITE_DONE) {
            return false;
        }
        throw std::runtime_error(sqlite3_errmsg(db_));
    }

    void step_done() {
        if (sqlite3_step(statement_) != SQLITE_DONE) {
            throw std::runtime_error(sqlite3_errmsg(db_));
        }
    }

private:
    void check(int result) {
        if (result != SQLITE_OK) {
            throw std::runtime_error(sqlite3_errmsg(db_));
        }
    }

    sqlite3* db_;
    sqlite3_stmt* statement_ = nullptr;
};

void execute(sqlite3* db, const char* sql) {
    char* message = nullptr;
    const int result = sqlite3_exec(db, sql, nullptr, nullptr, &message);
    if (result != SQLITE_OK) {
        const std::string error = message ? message : sqlite3_errmsg(db);
        sqlite3_free(message);
        throw std::runtime_error(error);
    }
}

std::int64_t scalar_int64(sqlite3* db, const char* sql) {
    Statement statement(db, sql);
    if (!statement.step_row()) {
        throw std::runtime_error("database statistic could not be read");
    }
    return sqlite3_column_int64(statement.get(), 0);
}

std::int64_t file_size_or_zero(const std::string& path) {
    if (path == ":memory:" || path.empty()) {
        return 0;
    }
    std::error_code error;
    const auto size = std::filesystem::file_size(path, error);
    if (error || size > static_cast<std::uintmax_t>(std::numeric_limits<std::int64_t>::max())) {
        return 0;
    }
    return static_cast<std::int64_t>(size);
}

std::string text_column(sqlite3_stmt* statement, int index) {
    const auto* text = sqlite3_column_text(statement, index);
    return text ? reinterpret_cast<const char*>(text) : std::string{};
}

Node read_node(sqlite3_stmt* statement, int offset) {
    return Node{sqlite3_column_int64(statement, offset), text_column(statement, offset + 1),
                text_column(statement, offset + 2), text_column(statement, offset + 3)};
}

Edge read_edge(sqlite3_stmt* statement, int offset) {
    return Edge{
        sqlite3_column_int64(statement, offset),
        sqlite3_column_int64(statement, offset + 1),
        sqlite3_column_int64(statement, offset + 2),
        text_column(statement, offset + 3),
        sqlite3_column_double(statement, offset + 4),
        sqlite3_column_double(statement, offset + 5),
        text_column(statement, offset + 6),
        text_column(statement, offset + 7),
        sqlite3_column_int64(statement, offset + 8),
        sqlite3_column_double(statement, offset + 9),
        sqlite3_column_double(statement, offset + 10),
    };
}

InformationSource read_information_source(sqlite3_stmt* statement, int offset) {
    return InformationSource{
        sqlite3_column_int64(statement, offset),
        text_column(statement, offset + 1),
        text_column(statement, offset + 2),
        text_column(statement, offset + 3),
        text_column(statement, offset + 4),
        sqlite3_column_double(statement, offset + 5),
        text_column(statement, offset + 6),
    };
}

InformationItem read_information_item(sqlite3_stmt* statement, int offset) {
    return InformationItem{
        sqlite3_column_int64(statement, offset),
        sqlite3_column_int64(statement, offset + 1),
        text_column(statement, offset + 2),
        text_column(statement, offset + 3),
        text_column(statement, offset + 4),
    };
}

Evidence read_evidence(sqlite3_stmt* statement, int offset) {
    return Evidence{
        sqlite3_column_int64(statement, offset),
        sqlite3_column_int64(statement, offset + 1),
        sqlite3_column_int64(statement, offset + 2),
        static_cast<EvidenceStance>(sqlite3_column_int(statement, offset + 3)),
        sqlite3_column_double(statement, offset + 4),
        text_column(statement, offset + 5),
    };
}

RelationDefinition read_relation_definition(sqlite3_stmt* statement, int offset) {
    return RelationDefinition{
        text_column(statement, offset),
        text_column(statement, offset + 1),
        text_column(statement, offset + 2),
        text_column(statement, offset + 3),
        text_column(statement, offset + 4),
        text_column(statement, offset + 5),
        text_column(statement, offset + 6),
        sqlite3_column_int(statement, offset + 7) != 0,
        text_column(statement, offset + 8),
    };
}

std::string trim_copy(const std::string& value) {
    auto first = value.begin();
    while (first != value.end() && std::isspace(static_cast<unsigned char>(*first))) {
        ++first;
    }
    auto last = value.end();
    while (last != first && std::isspace(static_cast<unsigned char>(*(last - 1)))) {
        --last;
    }
    return std::string(first, last);
}

std::string normalize_name(const std::string& value) {
    std::string normalized = trim_copy(value);
    std::transform(normalized.begin(), normalized.end(), normalized.begin(), [](unsigned char ch) {
        return static_cast<char>(std::tolower(ch));
    });
    return normalized;
}

std::string require_trimmed(const std::string& value, const char* field) {
    const std::string trimmed = trim_copy(value);
    if (trimmed.empty()) {
        throw std::invalid_argument(std::string(field) + " must not be empty");
    }
    return trimmed;
}

void replace_all(std::string& value, const std::string& from, const std::string& to) {
    std::size_t position = 0;
    while ((position = value.find(from, position)) != std::string::npos) {
        value.replace(position, from.size(), to);
        position += to.size();
    }
}

std::string relation_lookup_key(const std::string& relation) {
    std::string key = trim_copy(relation);
    replace_all(key, "Ä", "AE");
    replace_all(key, "Ö", "OE");
    replace_all(key, "Ü", "UE");
    replace_all(key, "ä", "AE");
    replace_all(key, "ö", "OE");
    replace_all(key, "ü", "UE");
    replace_all(key, "ß", "SS");

    std::string normalized;
    normalized.reserve(key.size());
    bool previous_separator = false;
    for (const unsigned char character : key) {
        const bool separator = std::isspace(character) || character == '-' || character == '_';
        if (separator) {
            if (!normalized.empty() && !previous_separator) {
                normalized.push_back('_');
            }
            previous_separator = true;
            continue;
        }
        normalized.push_back(static_cast<char>(std::toupper(character)));
        previous_separator = false;
    }
    if (!normalized.empty() && normalized.back() == '_') {
        normalized.pop_back();
    }
    return normalized;
}

const std::map<std::string, std::string>& relation_aliases() {
    static const std::map<std::string, std::string> aliases{
        {"IST_MIT_VERBUNDEN", "VERBUNDEN_MIT"},
        {"SIND_MIT_VERBUNDEN", "VERBUNDEN_MIT"},
        {"KANN_VERURSACHEN", "KANN_VERURSACHEN"},
        {"KOENNEN_VERURSACHEN", "KANN_VERURSACHEN"},
        {"KANN_FUEHREN_ZU", "KANN_FUEHREN_ZU"},
        {"KOENNEN_FUEHREN_ZU", "KANN_FUEHREN_ZU"},
        {"KANN_ERZEUGEN", "KANN_ERZEUGEN"},
        {"KOENNEN_ERZEUGEN", "KANN_ERZEUGEN"},
        {"KANN_VERHINDERN", "KANN_VERHINDERN"},
        {"KOENNEN_VERHINDERN", "KANN_VERHINDERN"},
        {"KANN_ERHOEHEN", "KANN_ERHOEHEN"},
        {"KOENNEN_ERHOEHEN", "KANN_ERHOEHEN"},
        {"KANN_VERRINGERN", "KANN_VERRINGERN"},
        {"KOENNEN_VERRINGERN", "KANN_VERRINGERN"},
        {"FUEHRT_ZU", "FUEHRT_ZU"},
        {"BENOETIGT", "BENOETIGT"},
        {"BENOETIGEN", "BENOETIGT"},
        {"BRAUCHT", "BENOETIGT"},
        {"BRAUCHEN", "BENOETIGT"},
        {"ENTHAELT", "ENTHAELT"},
        {"ENTHALTEN", "ENTHAELT"},
        {"HAENGT_AB_VON", "HAENGT_AB_VON"},
        {"HAENGEN_AB_VON", "HAENGT_AB_VON"},
        {"VERURSACHT", "VERURSACHT"},
        {"VERURSACHEN", "VERURSACHT"},
        {"ERZEUGT", "ERZEUGT"},
        {"ERZEUGEN", "ERZEUGT"},
        {"VERHINDERT", "VERHINDERT"},
        {"VERHINDERN", "VERHINDERT"},
        {"ERHOEHT", "ERHOEHT"},
        {"ERHOEHEN", "ERHOEHT"},
        {"VERRINGERT", "VERRINGERT"},
        {"VERRINGERN", "VERRINGERT"},
        {"BESTEHT_AUS", "BESTEHT_AUS"},
        {"GIBT_AB", "GIBT_AB"},
        {"SETZT_FREI", "SETZT_FREI"},
        {"VERBUNDEN_MIT", "VERBUNDEN_MIT"},
        {"ERMOEGLICHT", "ERMOEGLICHT"},
        {"BEDINGT", "BEDINGT"},
        {"TEIL_VON", "TEIL_VON"},
        {"HAT_UNTERART", "HAT_UNTERART"},
        {"UNTERART_VON", "UNTERART_VON"},
        {"INSTANZ_VON", "INSTANZ_VON"},
        {"NIMMT_AUF", "NIMMT_AUF"},
        {"WANDELT_UM_IN", "WANDELT_UM_IN"},
        {"DIENT_ZU", "DIENT_ZU"},
        {"WIRD_VERWENDET_FUER", "WIRD_VERWENDET_FUER"},
        {"SICHERER_ALS", "SICHERER_ALS"},
        {"STAERKER_ALS", "STAERKER_ALS"},
        {"AEHNELT", "AEHNELT"},
        {"BEFINDET_SICH_IN", "BEFINDET_SICH_IN"},
        {"NAHE_BEI", "NAHE_BEI"},
        {"FOLGT_AUF", "FOLGT_AUF"},
        {"WEIST_HIN_AUF", "WEIST_HIN_AUF"},
        {"WIRD_GELOESCHT_MIT", "WIRD_GELOESCHT_MIT"},
        {"DARF_NICHT_GELOESCHT_WERDEN_MIT", "DARF_NICHT_GELOESCHT_WERDEN_MIT"},
        {"EMPFOHLEN_FUER", "EMPFOHLEN_FUER"},
        {"IST_SICHTBARER_AUSDRUCK_VON", "IST_SICHTBARER_AUSDRUCK_VON"},
        {"WIRD_CHEMISCH_BESCHRIEBEN_ALS", "WIRD_CHEMISCH_BESCHRIEBEN_ALS"},
    };
    return aliases;
}

bool table_has_column(sqlite3* db, const std::string& table, const std::string& column) {
    Statement statement(db, ("PRAGMA table_info(" + table + ");").c_str());
    while (statement.step_row()) {
        if (text_column(statement.get(), 1) == column) {
            return true;
        }
    }
    return false;
}

Edge select_edge(sqlite3* db, EdgeId id) {
    Statement select(db, R"sql(
        SELECT id, source_node_id, target_node_id, relation, weight, confidence,
               created_at, last_access, access_count, base_weight, base_confidence
        FROM edges WHERE id = ?;
    )sql");
    select.bind(1, id);
    if (!select.step_row()) {
        throw std::runtime_error("edge could not be read");
    }
    return read_edge(select.get(), 0);
}

double bounded_logit(double probability) {
    constexpr double epsilon = 1e-6;
    const double bounded = std::max(epsilon, std::min(1.0 - epsilon, probability));
    return std::log(bounded / (1.0 - bounded));
}

double sigmoid(double value) {
    if (value >= 0.0) {
        const double inverse = std::exp(-value);
        return 1.0 / (1.0 + inverse);
    }
    const double exponential = std::exp(value);
    return exponential / (1.0 + exponential);
}

}  // namespace

std::string canonicalize_relation(const std::string& relation) {
    const std::string stored = require_trimmed(relation, "relation");
    const auto found = relation_aliases().find(relation_lookup_key(stored));
    return found == relation_aliases().end() ? stored : found->second;
}

Database::Database(const std::string& path) : path_(path) {
    const int result = sqlite3_open_v2(path.c_str(), &db_,
                                       SQLITE_OPEN_READWRITE | SQLITE_OPEN_CREATE, nullptr);
    if (result != SQLITE_OK) {
        const std::string error = db_ ? sqlite3_errmsg(db_) : "could not open database";
        sqlite3_close(db_);
        db_ = nullptr;
        throw std::runtime_error(error);
    }

    try {
        execute(db_, "PRAGMA foreign_keys = ON;");
        execute(db_, "PRAGMA busy_timeout = 5000;");
        execute(db_, "PRAGMA journal_mode = WAL;");
        execute(db_, "PRAGMA synchronous = NORMAL;");
        execute(db_, "PRAGMA temp_store = MEMORY;");
        initialize_schema();
    } catch (...) {
        sqlite3_close(db_);
        db_ = nullptr;
        throw;
    }
}

Database::~Database() { sqlite3_close(db_); }

void Database::initialize_schema() {
    execute(db_, R"sql(
        CREATE TABLE IF NOT EXISTS nodes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            type TEXT NOT NULL CHECK(length(trim(type)) > 0),
            name TEXT NOT NULL CHECK(length(trim(name)) > 0),
            normalized_name TEXT NOT NULL CHECK(length(normalized_name) > 0)
        );

        CREATE TABLE IF NOT EXISTS edges (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_node_id INTEGER NOT NULL REFERENCES nodes(id) ON DELETE CASCADE,
            target_node_id INTEGER NOT NULL REFERENCES nodes(id) ON DELETE CASCADE,
            relation TEXT NOT NULL CHECK(length(trim(relation)) > 0),
            weight REAL NOT NULL DEFAULT 1.0,
            confidence REAL NOT NULL DEFAULT 1.0 CHECK(confidence >= 0.0 AND confidence <= 1.0),
            created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
            last_access TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
            access_count INTEGER NOT NULL DEFAULT 0 CHECK(access_count >= 0),
            base_weight REAL NOT NULL DEFAULT 1.0,
            base_confidence REAL NOT NULL DEFAULT 1.0
                CHECK(base_confidence >= 0.0 AND base_confidence <= 1.0),
            CHECK(source_node_id <> target_node_id),
            UNIQUE(source_node_id, target_node_id, relation)
        );

        CREATE TABLE IF NOT EXISTS relation_definitions (
            name TEXT PRIMARY KEY CHECK(length(trim(name)) > 0),
            family TEXT NOT NULL CHECK(length(trim(family)) > 0),
            base_relation TEXT NOT NULL CHECK(length(trim(base_relation)) > 0),
            modality TEXT NOT NULL DEFAULT 'asserted'
                CHECK(modality IN ('asserted', 'possible', 'probable', 'necessary',
                                   'recommended', 'prohibited', 'permitted')),
            polarity TEXT NOT NULL DEFAULT 'positive'
                CHECK(polarity IN ('positive', 'negative')),
            directionality TEXT NOT NULL DEFAULT 'directed'
                CHECK(directionality IN ('directed', 'symmetric')),
            inverse_relation TEXT NOT NULL DEFAULT '',
            transitive INTEGER NOT NULL DEFAULT 0 CHECK(transitive IN (0, 1)),
            description TEXT NOT NULL DEFAULT ''
        );

        CREATE TABLE IF NOT EXISTS information_sources (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kind TEXT NOT NULL CHECK(length(trim(kind)) > 0),
            locator TEXT NOT NULL CHECK(length(trim(locator)) > 0),
            display_name TEXT NOT NULL DEFAULT '',
            independence_key TEXT NOT NULL CHECK(length(trim(independence_key)) > 0),
            reliability REAL NOT NULL DEFAULT 1.0
                CHECK(reliability >= 0.0 AND reliability <= 1.0),
            created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
            UNIQUE(kind, locator)
        );

        CREATE TABLE IF NOT EXISTS information_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_id INTEGER NOT NULL REFERENCES information_sources(id) ON DELETE CASCADE,
            external_ref TEXT NOT NULL CHECK(length(trim(external_ref)) > 0),
            content_hash TEXT NOT NULL CHECK(length(trim(content_hash)) > 0),
            observed_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
            UNIQUE(source_id, external_ref, content_hash)
        );

        CREATE TABLE IF NOT EXISTS edge_evidence (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            edge_id INTEGER NOT NULL REFERENCES edges(id) ON DELETE CASCADE,
            information_item_id INTEGER NOT NULL
                REFERENCES information_items(id) ON DELETE CASCADE,
            stance INTEGER NOT NULL CHECK(stance IN (-1, 1)),
            extraction_confidence REAL NOT NULL
                CHECK(extraction_confidence >= 0.0 AND extraction_confidence <= 1.0),
            created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
            UNIQUE(edge_id, information_item_id)
        );

        CREATE INDEX IF NOT EXISTS idx_edges_source_weight
            ON edges(source_node_id, weight DESC);
        CREATE INDEX IF NOT EXISTS idx_edges_target_weight
            ON edges(target_node_id, weight DESC);
        CREATE INDEX IF NOT EXISTS idx_relation_definitions_family
            ON relation_definitions(family, base_relation);
        CREATE INDEX IF NOT EXISTS idx_information_items_source
            ON information_items(source_id);
        CREATE INDEX IF NOT EXISTS idx_edge_evidence_edge
            ON edge_evidence(edge_id);
        CREATE INDEX IF NOT EXISTS idx_edge_evidence_item_edge
            ON edge_evidence(information_item_id, edge_id);

        INSERT OR IGNORE INTO relation_definitions
            (name, family, base_relation, modality, polarity, directionality,
             inverse_relation, transitive, description)
        VALUES
            ('VERBUNDEN_MIT', 'association', 'VERBUNDEN_MIT', 'asserted', 'positive',
             'symmetric', 'VERBUNDEN_MIT', 0, 'Allgemeine symmetrische Verbindung'),
            ('VERURSACHT', 'causal', 'VERURSACHT', 'asserted', 'positive',
             'directed', 'WIRD_VERURSACHT_DURCH', 0, 'Direkte Ursache'),
            ('KANN_VERURSACHEN', 'causal', 'VERURSACHT', 'possible', 'positive',
             'directed', 'KANN_VERURSACHT_WERDEN_DURCH', 0, 'Moegliche Ursache'),
            ('FUEHRT_ZU', 'causal', 'FUEHRT_ZU', 'asserted', 'positive',
             'directed', '', 0, 'Fuehrt zu einer Folge'),
            ('KANN_FUEHREN_ZU', 'causal', 'FUEHRT_ZU', 'possible', 'positive',
             'directed', '', 0, 'Kann zu einer Folge fuehren'),
            ('ERZEUGT', 'causal', 'ERZEUGT', 'asserted', 'positive',
             'directed', 'WIRD_ERZEUGT_VON', 0, 'Erzeugt ein Ergebnis'),
            ('KANN_ERZEUGEN', 'causal', 'ERZEUGT', 'possible', 'positive',
             'directed', '', 0, 'Kann ein Ergebnis erzeugen'),
            ('VERHINDERT', 'causal', 'VERHINDERT', 'asserted', 'positive',
             'directed', '', 0, 'Verhindert ein Ergebnis'),
            ('KANN_VERHINDERN', 'causal', 'VERHINDERT', 'possible', 'positive',
             'directed', '', 0, 'Kann ein Ergebnis verhindern'),
            ('ERHOEHT', 'influence', 'ERHOEHT', 'asserted', 'positive',
             'directed', '', 0, 'Erhoeht einen Wert oder ein Risiko'),
            ('KANN_ERHOEHEN', 'influence', 'ERHOEHT', 'possible', 'positive',
             'directed', '', 0, 'Kann einen Wert oder ein Risiko erhoehen'),
            ('VERRINGERT', 'influence', 'VERRINGERT', 'asserted', 'positive',
             'directed', '', 0, 'Verringert einen Wert oder ein Risiko'),
            ('KANN_VERRINGERN', 'influence', 'VERRINGERT', 'possible', 'positive',
             'directed', '', 0, 'Kann einen Wert oder ein Risiko verringern'),
            ('BENOETIGT', 'dependency', 'BENOETIGT', 'necessary', 'positive',
             'directed', 'WIRD_BENOETIGT_VON', 0, 'Notwendige Voraussetzung'),
            ('HAENGT_AB_VON', 'dependency', 'HAENGT_AB_VON', 'asserted', 'positive',
             'directed', '', 0, 'Abhaengigkeit von einer Bedingung oder Groesse'),
            ('ERMOEGLICHT', 'dependency', 'ERMOEGLICHT', 'asserted', 'positive',
             'directed', '', 0, 'Ermoeglicht einen Vorgang'),
            ('BEDINGT', 'dependency', 'BEDINGT', 'asserted', 'positive',
             'directed', '', 0, 'Ist Bedingung fuer einen Zusammenhang'),
            ('BESTEHT_AUS', 'structural', 'BESTEHT_AUS', 'asserted', 'positive',
             'directed', 'TEIL_VON', 0, 'Zusammensetzung'),
            ('ENTHAELT', 'structural', 'ENTHAELT', 'asserted', 'positive',
             'directed', 'TEIL_VON', 0, 'Enthaelt einen Bestandteil'),
            ('TEIL_VON', 'structural', 'TEIL_VON', 'asserted', 'positive',
             'directed', 'ENTHAELT', 0, 'Teil-Ganzes-Beziehung'),
            ('HAT_UNTERART', 'classification', 'HAT_UNTERART', 'asserted', 'positive',
             'directed', 'UNTERART_VON', 0, 'Besitzt eine Unterart'),
            ('UNTERART_VON', 'classification', 'UNTERART_VON', 'asserted', 'positive',
             'directed', 'HAT_UNTERART', 1, 'Taxonomische Unterordnung'),
            ('INSTANZ_VON', 'classification', 'INSTANZ_VON', 'asserted', 'positive',
             'directed', '', 0, 'Konkrete Instanz einer Klasse'),
            ('GIBT_AB', 'transfer', 'GIBT_AB', 'asserted', 'positive',
             'directed', 'NIMMT_AUF', 0, 'Abgabe eines Stoffes oder einer Energie'),
            ('NIMMT_AUF', 'transfer', 'NIMMT_AUF', 'asserted', 'positive',
             'directed', 'GIBT_AB', 0, 'Aufnahme eines Stoffes oder einer Energie'),
            ('SETZT_FREI', 'transfer', 'SETZT_FREI', 'asserted', 'positive',
             'directed', '', 0, 'Freisetzung eines Stoffes oder einer Energie'),
            ('WANDELT_UM_IN', 'transformation', 'WANDELT_UM_IN', 'asserted', 'positive',
             'directed', '', 0, 'Umwandlung in ein Ergebnis'),
            ('DIENT_ZU', 'function', 'DIENT_ZU', 'asserted', 'positive',
             'directed', '', 0, 'Funktion oder Zweck'),
            ('WIRD_VERWENDET_FUER', 'function', 'WIRD_VERWENDET_FUER', 'asserted',
             'positive', 'directed', '', 0, 'Verwendungszweck'),
            ('SICHERER_ALS', 'comparison', 'SICHERER_ALS', 'asserted', 'positive',
             'directed', '', 0, 'Vergleich der Sicherheit'),
            ('STAERKER_ALS', 'comparison', 'STAERKER_ALS', 'asserted', 'positive',
             'directed', '', 0, 'Vergleich der Staerke'),
            ('AEHNELT', 'comparison', 'AEHNELT', 'asserted', 'positive',
             'symmetric', 'AEHNELT', 0, 'Aehnlichkeit ohne Identitaet'),
            ('BEFINDET_SICH_IN', 'spatial', 'BEFINDET_SICH_IN', 'asserted', 'positive',
             'directed', 'ENTHAELT', 0, 'Raeumliche Lage'),
            ('NAHE_BEI', 'spatial', 'NAHE_BEI', 'asserted', 'positive',
             'symmetric', 'NAHE_BEI', 0, 'Raeumliche Naehe'),
            ('FOLGT_AUF', 'temporal', 'FOLGT_AUF', 'asserted', 'positive',
             'directed', 'GEHT_VORAUS', 0, 'Zeitliche Folge'),
            ('WEIST_HIN_AUF', 'evidential', 'WEIST_HIN_AUF', 'possible', 'positive',
             'directed', '', 0, 'Indikator ohne Identitaetsbehauptung'),
            ('WIRD_GELOESCHT_MIT', 'safety', 'WIRD_GELOESCHT_MIT', 'asserted', 'positive',
             'directed', '', 0, 'Geeignetes Loeschmittel'),
            ('DARF_NICHT_GELOESCHT_WERDEN_MIT', 'safety', 'WIRD_GELOESCHT_MIT',
             'prohibited', 'positive', 'directed', '', 0, 'Verbotenes Loeschmittel'),
            ('EMPFOHLEN_FUER', 'normative', 'EMPFOHLEN_FUER', 'recommended', 'positive',
             'directed', '', 0, 'Empfehlung fuer einen Zweck'),
            ('IST_SICHTBARER_AUSDRUCK_VON', 'descriptive',
             'IST_SICHTBARER_AUSDRUCK_VON', 'asserted', 'positive', 'directed', '', 0,
             'Sichtbarer Ausdruck eines Vorgangs'),
            ('WIRD_CHEMISCH_BESCHRIEBEN_ALS', 'classification',
             'WIRD_CHEMISCH_BESCHRIEBEN_ALS', 'asserted', 'positive', 'directed', '', 0,
             'Fachspezifische Beschreibung');
    )sql");

    if (!table_has_column(db_, "nodes", "normalized_name")) {
        execute(db_, "ALTER TABLE nodes ADD COLUMN normalized_name TEXT;");
    }
    if (!table_has_column(db_, "edges", "base_weight")) {
        execute(db_, "ALTER TABLE edges ADD COLUMN base_weight REAL;");
        execute(db_, "UPDATE edges SET base_weight = weight WHERE base_weight IS NULL;");
    }
    if (!table_has_column(db_, "edges", "base_confidence")) {
        execute(db_, "ALTER TABLE edges ADD COLUMN base_confidence REAL;");
        execute(db_,
                "UPDATE edges SET base_confidence = confidence "
                "WHERE base_confidence IS NULL;");
    }

    std::vector<std::pair<NodeId, std::string>> names;
    {
        Statement select(db_, R"sql(
            SELECT id, name FROM nodes
            WHERE normalized_name IS NULL OR length(normalized_name) = 0;
        )sql");
        while (select.step_row()) {
            names.emplace_back(sqlite3_column_int64(select.get(), 0),
                               normalize_name(text_column(select.get(), 1)));
        }
    }
    for (const auto& entry : names) {
        Statement update(db_, "UPDATE nodes SET normalized_name = ? WHERE id = ?;");
        update.bind(1, entry.second);
        update.bind(2, entry.first);
        update.step_done();
    }

    try {
        execute(db_, R"sql(
            CREATE UNIQUE INDEX IF NOT EXISTS idx_nodes_type_normalized_name
                ON nodes(type, normalized_name);
        )sql");
    } catch (const std::runtime_error&) {
        throw std::runtime_error(
            "existing nodes contain duplicate type/name concepts after normalization");
    }
}

Node Database::create_node(const std::string& type, const std::string& name) {
    const std::string stored_type = require_trimmed(type, "type");
    require_trimmed(name, "name");
    const std::string& display_name = name;
    const std::string normalized_name = normalize_name(display_name);

    Statement existing(db_, R"sql(
        SELECT id, type, name, normalized_name
        FROM nodes WHERE type = ? AND normalized_name = ?;
    )sql");
    existing.bind(1, stored_type);
    existing.bind(2, normalized_name);
    if (existing.step_row()) {
        throw std::invalid_argument("node already exists; use node get-or-create");
    }

    Statement insert(db_,
                     "INSERT INTO nodes(type, name, normalized_name) VALUES (?, ?, ?);");
    insert.bind(1, stored_type);
    insert.bind(2, display_name);
    insert.bind(3, normalized_name);
    insert.step_done();
    return Node{sqlite3_last_insert_rowid(db_), stored_type, display_name, normalized_name};
}

Node Database::get_or_create_node(const std::string& type, const std::string& name) {
    const std::string stored_type = require_trimmed(type, "type");
    require_trimmed(name, "name");
    const std::string& display_name = name;
    const std::string normalized_name = normalize_name(display_name);

    {
        Statement existing(db_, R"sql(
            SELECT id, type, name, normalized_name
            FROM nodes WHERE type = ? AND normalized_name = ?;
        )sql");
        existing.bind(1, stored_type);
        existing.bind(2, normalized_name);
        if (existing.step_row()) {
            return read_node(existing.get(), 0);
        }
    }

    Statement insert(db_, R"sql(
        INSERT INTO nodes(type, name, normalized_name) VALUES (?, ?, ?)
        ON CONFLICT(type, normalized_name) DO NOTHING;
    )sql");
    insert.bind(1, stored_type);
    insert.bind(2, display_name);
    insert.bind(3, normalized_name);
    insert.step_done();

    Statement select(db_, R"sql(
        SELECT id, type, name, normalized_name
        FROM nodes WHERE type = ? AND normalized_name = ?;
    )sql");
    select.bind(1, stored_type);
    select.bind(2, normalized_name);
    if (!select.step_row()) {
        throw std::runtime_error("node could not be read after get-or-create");
    }
    return read_node(select.get(), 0);
}

std::optional<Node> Database::find_node(const std::string& type,
                                        const std::string& name) const {
    const std::string stored_type = require_trimmed(type, "type");
    require_trimmed(name, "name");
    const std::string normalized_name = normalize_name(name);

    Statement select(db_, R"sql(
        SELECT id, type, name, normalized_name
        FROM nodes WHERE type = ? AND normalized_name = ?;
    )sql");
    select.bind(1, stored_type);
    select.bind(2, normalized_name);
    if (!select.step_row()) {
        return std::nullopt;
    }
    return read_node(select.get(), 0);
}

bool Database::node_exists(NodeId node_id) const {
    Statement statement(db_, "SELECT 1 FROM nodes WHERE id = ?;");
    statement.bind(1, node_id);
    return statement.step_row();
}

Edge Database::create_link(NodeId source_node_id,
                           NodeId target_node_id,
                           const std::string& relation,
                           double weight,
                           double confidence) {
    const std::string stored_relation = canonicalize_relation(relation);
    if (source_node_id == target_node_id) {
        throw std::invalid_argument("a node cannot be linked to itself");
    }
    if (!std::isfinite(weight)) {
        throw std::invalid_argument("weight must be finite");
    }
    if (!std::isfinite(confidence) || confidence < 0.0 || confidence > 1.0) {
        throw std::invalid_argument("confidence must be between 0 and 1");
    }
    if (!node_exists(source_node_id) || !node_exists(target_node_id)) {
        throw std::invalid_argument("source and target nodes must exist");
    }

    Statement insert(db_, R"sql(
        INSERT INTO edges(source_node_id, target_node_id, relation, weight, confidence,
                          base_weight, base_confidence)
        VALUES (?, ?, ?, ?, ?, ?, ?);
    )sql");
    insert.bind(1, source_node_id);
    insert.bind(2, target_node_id);
    insert.bind(3, stored_relation);
    insert.bind(4, weight);
    insert.bind(5, confidence);
    insert.bind(6, weight);
    insert.bind(7, confidence);
    insert.step_done();
    return select_edge(db_, sqlite3_last_insert_rowid(db_));
}

std::vector<RelationDefinition> Database::list_relation_definitions() const {
    Statement select(db_, R"sql(
        SELECT name, family, base_relation, modality, polarity, directionality,
               inverse_relation, transitive, description
        FROM relation_definitions
        ORDER BY family ASC, base_relation ASC, modality ASC, name ASC;
    )sql");
    std::vector<RelationDefinition> definitions;
    while (select.step_row()) {
        definitions.push_back(read_relation_definition(select.get(), 0));
    }
    return definitions;
}

std::optional<RelationDefinition> Database::find_relation_definition(
    const std::string& relation) const {
    const std::string canonical = canonicalize_relation(relation);
    Statement select(db_, R"sql(
        SELECT name, family, base_relation, modality, polarity, directionality,
               inverse_relation, transitive, description
        FROM relation_definitions WHERE name = ?;
    )sql");
    select.bind(1, canonical);
    if (!select.step_row()) {
        return std::nullopt;
    }
    return read_relation_definition(select.get(), 0);
}

InformationSource Database::get_or_create_source(const std::string& kind,
                                                  const std::string& locator,
                                                  const std::string& display_name,
                                                  const std::string& independence_key,
                                                  double reliability) {
    if (!std::isfinite(reliability) || reliability < 0.0 || reliability > 1.0) {
        throw std::invalid_argument("reliability must be between 0 and 1");
    }
    const std::string stored_kind = normalize_name(require_trimmed(kind, "kind"));
    const std::string stored_locator = require_trimmed(locator, "locator");
    const std::string stored_key = independence_key.empty()
                                       ? stored_kind + ":" + stored_locator
                                       : require_trimmed(independence_key, "independence-key");

    {
        Statement existing(db_, R"sql(
            SELECT id, kind, locator, display_name, independence_key, reliability, created_at
            FROM information_sources WHERE kind = ? AND locator = ?;
        )sql");
        existing.bind(1, stored_kind);
        existing.bind(2, stored_locator);
        if (existing.step_row()) {
            return read_information_source(existing.get(), 0);
        }
    }

    Statement insert(db_, R"sql(
        INSERT INTO information_sources(
            kind, locator, display_name, independence_key, reliability
        ) VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(kind, locator) DO NOTHING;
    )sql");
    insert.bind(1, stored_kind);
    insert.bind(2, stored_locator);
    insert.bind(3, display_name);
    insert.bind(4, stored_key);
    insert.bind(5, reliability);
    insert.step_done();

    Statement select(db_, R"sql(
        SELECT id, kind, locator, display_name, independence_key, reliability, created_at
        FROM information_sources WHERE kind = ? AND locator = ?;
    )sql");
    select.bind(1, stored_kind);
    select.bind(2, stored_locator);
    if (!select.step_row()) {
        throw std::runtime_error("information source could not be read after get-or-create");
    }
    return read_information_source(select.get(), 0);
}

InformationSource Database::set_source_reliability(SourceId source_id, double reliability) {
    if (!std::isfinite(reliability) || reliability < 0.0 || reliability > 1.0) {
        throw std::invalid_argument("reliability must be between 0 and 1");
    }

    execute(db_, "BEGIN IMMEDIATE;");
    try {
        Statement update(db_, "UPDATE information_sources SET reliability = ? WHERE id = ?;");
        update.bind(1, reliability);
        update.bind(2, source_id);
        update.step_done();
        if (sqlite3_changes(db_) == 0) {
            throw std::invalid_argument("information source does not exist");
        }

        std::vector<EdgeId> affected_edges;
        {
            Statement select_edges(db_, R"sql(
                SELECT DISTINCT ev.edge_id
                FROM edge_evidence ev
                JOIN information_items item ON item.id = ev.information_item_id
                WHERE item.source_id = ?;
            )sql");
            select_edges.bind(1, source_id);
            while (select_edges.step_row()) {
                affected_edges.push_back(sqlite3_column_int64(select_edges.get(), 0));
            }
        }
        for (const EdgeId edge_id : affected_edges) {
            recompute_edge(edge_id);
        }

        Statement select(db_, R"sql(
            SELECT id, kind, locator, display_name, independence_key, reliability, created_at
            FROM information_sources WHERE id = ?;
        )sql");
        select.bind(1, source_id);
        if (!select.step_row()) {
            throw std::runtime_error("updated information source could not be read");
        }
        const InformationSource source = read_information_source(select.get(), 0);
        execute(db_, "COMMIT;");
        return source;
    } catch (...) {
        sqlite3_exec(db_, "ROLLBACK;", nullptr, nullptr, nullptr);
        throw;
    }
}

InformationItem Database::get_or_create_information_item(
    SourceId source_id,
    const std::string& external_ref,
    const std::string& content_hash) {
    const std::string stored_ref = require_trimmed(external_ref, "external-ref");
    const std::string stored_hash = require_trimmed(content_hash, "content-hash");

    {
        Statement source(db_, "SELECT 1 FROM information_sources WHERE id = ?;");
        source.bind(1, source_id);
        if (!source.step_row()) {
            throw std::invalid_argument("information source does not exist");
        }
    }
    {
        Statement existing(db_, R"sql(
            SELECT id, source_id, external_ref, content_hash, observed_at
            FROM information_items
            WHERE source_id = ? AND external_ref = ? AND content_hash = ?;
        )sql");
        existing.bind(1, source_id);
        existing.bind(2, stored_ref);
        existing.bind(3, stored_hash);
        if (existing.step_row()) {
            return read_information_item(existing.get(), 0);
        }
    }

    Statement insert(db_, R"sql(
        INSERT INTO information_items(source_id, external_ref, content_hash)
        VALUES (?, ?, ?)
        ON CONFLICT(source_id, external_ref, content_hash) DO NOTHING;
    )sql");
    insert.bind(1, source_id);
    insert.bind(2, stored_ref);
    insert.bind(3, stored_hash);
    insert.step_done();

    Statement select(db_, R"sql(
        SELECT id, source_id, external_ref, content_hash, observed_at
        FROM information_items
        WHERE source_id = ? AND external_ref = ? AND content_hash = ?;
    )sql");
    select.bind(1, source_id);
    select.bind(2, stored_ref);
    select.bind(3, stored_hash);
    if (!select.step_row()) {
        throw std::runtime_error("information item could not be read after get-or-create");
    }
    return read_information_item(select.get(), 0);
}

EvidenceSummary Database::evidence_summary(EdgeId edge_id) const {
    select_edge(db_, edge_id);

    EvidenceSummary summary{0, 0, 0, 0.0, 0.0, 0.0};
    std::unordered_set<std::string> independence_groups;
    Statement grouped(db_, R"sql(
        SELECT ev.stance, source.independence_key,
               SUM(source.reliability * ev.extraction_confidence), COUNT(*)
        FROM edge_evidence ev
        JOIN information_items item ON item.id = ev.information_item_id
        JOIN information_sources source ON source.id = item.source_id
        WHERE ev.edge_id = ?
        GROUP BY source.independence_key, ev.stance;
    )sql");
    grouped.bind(1, edge_id);
    while (grouped.step_row()) {
        const int stance = sqlite3_column_int(grouped.get(), 0);
        independence_groups.insert(text_column(grouped.get(), 1));
        const double contribution =
            1.0 - std::exp(-sqlite3_column_double(grouped.get(), 2));
        const std::int64_t count = sqlite3_column_int64(grouped.get(), 3);
        if (stance == static_cast<int>(EvidenceStance::Support)) {
            summary.support_strength += contribution;
            summary.support_count += count;
        } else {
            summary.contradiction_strength += contribution;
            summary.contradiction_count += count;
        }
    }
    summary.independence_groups = static_cast<std::int64_t>(independence_groups.size());
    summary.learned_association =
        1.0 - std::exp(-(summary.support_strength + summary.contradiction_strength));
    return summary;
}

std::vector<Evidence> Database::list_evidence(EdgeId edge_id) const {
    select_edge(db_, edge_id);
    Statement select(db_, R"sql(
        SELECT id, edge_id, information_item_id, stance, extraction_confidence, created_at
        FROM edge_evidence WHERE edge_id = ? ORDER BY id ASC;
    )sql");
    select.bind(1, edge_id);
    std::vector<Evidence> evidence;
    while (select.step_row()) {
        evidence.push_back(read_evidence(select.get(), 0));
    }
    return evidence;
}

std::vector<EvidenceDetail> Database::list_evidence_details(EdgeId edge_id) const {
    select_edge(db_, edge_id);
    Statement select(db_, R"sql(
        SELECT ev.id, ev.edge_id, ev.information_item_id, ev.stance,
               ev.extraction_confidence, ev.created_at,
               item.id, item.source_id, item.external_ref, item.content_hash,
               item.observed_at,
               source.id, source.kind, source.locator, source.display_name,
               source.independence_key, source.reliability, source.created_at
        FROM edge_evidence ev
        JOIN information_items item ON item.id = ev.information_item_id
        JOIN information_sources source ON source.id = item.source_id
        WHERE ev.edge_id = ?
        ORDER BY ev.id ASC;
    )sql");
    select.bind(1, edge_id);
    std::vector<EvidenceDetail> details;
    while (select.step_row()) {
        details.push_back(EvidenceDetail{read_evidence(select.get(), 0),
                                         read_information_item(select.get(), 6),
                                         read_information_source(select.get(), 11)});
    }
    return details;
}

Edge Database::recompute_edge(EdgeId edge_id) {
    const Edge edge = select_edge(db_, edge_id);
    const EvidenceSummary summary = evidence_summary(edge_id);
    const double weight = edge.base_weight + summary.learned_association;
    const double confidence = sigmoid(bounded_logit(edge.base_confidence) +
                                      summary.support_strength -
                                      summary.contradiction_strength);

    Statement update(db_, "UPDATE edges SET weight = ?, confidence = ? WHERE id = ?;");
    update.bind(1, weight);
    update.bind(2, confidence);
    update.bind(3, edge_id);
    update.step_done();
    return select_edge(db_, edge_id);
}

ObservationResult Database::observe(InformationItemId information_item_id,
                                    NodeId source_node_id,
                                    NodeId target_node_id,
                                    const std::string& relation,
                                    EvidenceStance stance,
                                    double extraction_confidence) {
    const std::string stored_relation = canonicalize_relation(relation);
    if (stance != EvidenceStance::Support && stance != EvidenceStance::Contradict) {
        throw std::invalid_argument("stance must be support or contradict");
    }
    if (!std::isfinite(extraction_confidence) || extraction_confidence < 0.0 ||
        extraction_confidence > 1.0) {
        throw std::invalid_argument("extraction confidence must be between 0 and 1");
    }
    if (source_node_id == target_node_id) {
        throw std::invalid_argument("evidence cannot turn a node into itself");
    }
    if (!node_exists(source_node_id) || !node_exists(target_node_id)) {
        throw std::invalid_argument("source and target nodes must exist");
    }
    {
        Statement item(db_, "SELECT 1 FROM information_items WHERE id = ?;");
        item.bind(1, information_item_id);
        if (!item.step_row()) {
            throw std::invalid_argument("information item does not exist");
        }
    }

    execute(db_, "BEGIN IMMEDIATE;");
    try {
        EdgeId edge_id = 0;
        {
            Statement existing_edge(db_, R"sql(
                SELECT id FROM edges
                WHERE source_node_id = ? AND target_node_id = ? AND relation = ?;
            )sql");
            existing_edge.bind(1, source_node_id);
            existing_edge.bind(2, target_node_id);
            existing_edge.bind(3, stored_relation);
            if (existing_edge.step_row()) {
                edge_id = sqlite3_column_int64(existing_edge.get(), 0);
            }
        }
        if (edge_id == 0) {
            Statement insert_edge(db_, R"sql(
                INSERT INTO edges(
                    source_node_id, target_node_id, relation, weight, confidence,
                    base_weight, base_confidence
                ) VALUES (?, ?, ?, 0.0, 0.5, 0.0, 0.5);
            )sql");
            insert_edge.bind(1, source_node_id);
            insert_edge.bind(2, target_node_id);
            insert_edge.bind(3, stored_relation);
            insert_edge.step_done();
            edge_id = sqlite3_last_insert_rowid(db_);
        }

        Evidence evidence{};
        bool already_observed = false;
        {
            Statement existing(db_, R"sql(
                SELECT id, edge_id, information_item_id, stance,
                       extraction_confidence, created_at
                FROM edge_evidence
                WHERE edge_id = ? AND information_item_id = ?;
            )sql");
            existing.bind(1, edge_id);
            existing.bind(2, information_item_id);
            if (existing.step_row()) {
                evidence = read_evidence(existing.get(), 0);
                already_observed = true;
            }
        }
        if (already_observed) {
            if (evidence.stance != stance ||
                std::abs(evidence.extraction_confidence - extraction_confidence) > 1e-12) {
                throw std::invalid_argument(
                    "information item already supplied different evidence for this relation");
            }
        } else {
            Statement insert(db_, R"sql(
                INSERT INTO edge_evidence(
                    edge_id, information_item_id, stance, extraction_confidence
                ) VALUES (?, ?, ?, ?);
            )sql");
            insert.bind(1, edge_id);
            insert.bind(2, information_item_id);
            insert.bind(3, static_cast<std::int64_t>(stance));
            insert.bind(4, extraction_confidence);
            insert.step_done();
            Statement select(db_, R"sql(
                SELECT id, edge_id, information_item_id, stance,
                       extraction_confidence, created_at
                FROM edge_evidence WHERE id = ?;
            )sql");
            select.bind(1, sqlite3_last_insert_rowid(db_));
            if (!select.step_row()) {
                throw std::runtime_error("created evidence could not be read");
            }
            evidence = read_evidence(select.get(), 0);
        }

        const Edge edge = recompute_edge(edge_id);
        const EvidenceSummary summary = evidence_summary(edge_id);
        execute(db_, "COMMIT;");
        return ObservationResult{edge, evidence, summary};
    } catch (...) {
        sqlite3_exec(db_, "ROLLBACK;", nullptr, nullptr, nullptr);
        throw;
    }
}

std::vector<RecallResult> Database::recall(NodeId node_id,
                                           int max_depth,
                                           std::size_t limit,
                                           double min_score) {
    if (max_depth < 1) {
        throw std::invalid_argument("depth must be at least 1");
    }
    if (!std::isfinite(min_score) || min_score < 0.0) {
        throw std::invalid_argument("minimum score must be a finite non-negative number");
    }
    if (!node_exists(node_id)) {
        throw std::invalid_argument("node does not exist");
    }

    struct Candidate {
        Node node;
        double score;
        std::vector<Edge> path;
    };

    execute(db_, "BEGIN IMMEDIATE;");
    try {
        std::unordered_map<NodeId, Candidate> best;
        std::unordered_set<NodeId> path_nodes{node_id};
        std::vector<Edge> path_edges;

        std::function<void(NodeId, int, double)> visit =
            [&](NodeId current, int current_depth, double current_score) {
                if (current_depth == max_depth) {
                    return;
                }

                Statement adjacent(db_, R"sql(
                    SELECT n.id, n.type, n.name, n.normalized_name,
                           e.id, e.source_node_id, e.target_node_id, e.relation,
                           e.weight, e.confidence, e.created_at, e.last_access, e.access_count,
                           e.base_weight, e.base_confidence
                    FROM edges e
                    JOIN nodes n ON n.id = CASE
                        WHEN e.source_node_id = ? THEN e.target_node_id
                        ELSE e.source_node_id
                    END
                    WHERE e.source_node_id = ? OR e.target_node_id = ?;
                )sql");
                adjacent.bind(1, current);
                adjacent.bind(2, current);
                adjacent.bind(3, current);

                struct Neighbor {
                    Node node;
                    Edge edge;
                };
                std::vector<Neighbor> neighbors;
                while (adjacent.step_row()) {
                    neighbors.push_back(
                        Neighbor{read_node(adjacent.get(), 0), read_edge(adjacent.get(), 4)});
                }

                for (const auto& neighbor : neighbors) {
                    if (path_nodes.count(neighbor.node.id) != 0) {
                        continue;
                    }
                    const int next_depth = current_depth + 1;
                    const double decay = next_depth == 1 ? 1.0 : kDepthDecay;
                    const double score = current_score * neighbor.edge.weight *
                                         neighbor.edge.confidence * decay;

                    path_nodes.insert(neighbor.node.id);
                    path_edges.push_back(neighbor.edge);

                    const auto found = best.find(neighbor.node.id);
                    if (found == best.end() || score > found->second.score) {
                        best.insert_or_assign(
                            neighbor.node.id, Candidate{neighbor.node, score, path_edges});
                    }

                    visit(neighbor.node.id, next_depth, score);
                    path_edges.pop_back();
                    path_nodes.erase(neighbor.node.id);
                }
            };

        visit(node_id, 0, 1.0);

        std::vector<RecallResult> results;
        results.reserve(best.size());
        for (auto& entry : best) {
            Candidate& candidate = entry.second;
            results.push_back(RecallResult{candidate.node, candidate.path.back(),
                                           candidate.score,
                                           static_cast<int>(candidate.path.size()),
                                           std::move(candidate.path)});
        }
        std::sort(results.begin(), results.end(), [](const RecallResult& left,
                                                     const RecallResult& right) {
            if (left.association_score != right.association_score) {
                return left.association_score > right.association_score;
            }
            if (left.depth != right.depth) {
                return left.depth < right.depth;
            }
            return left.node.id < right.node.id;
        });

        results.erase(std::remove_if(results.begin(), results.end(),
                                     [min_score](const RecallResult& result) {
                                         return result.association_score < min_score;
                                     }),
                      results.end());
        if (limit != 0 && results.size() > limit) {
            results.resize(limit);
        }

        std::unordered_set<EdgeId> accessed_edges;
        for (const auto& result : results) {
            for (const auto& edge : result.path) {
                accessed_edges.insert(edge.id);
            }
        }
        for (const EdgeId edge_id : accessed_edges) {
            Statement update(db_, R"sql(
                UPDATE edges
                SET last_access = strftime('%Y-%m-%dT%H:%M:%fZ', 'now'),
                    access_count = access_count + 1
                WHERE id = ?;
            )sql");
            update.bind(1, edge_id);
            update.step_done();
        }
        for (auto& result : results) {
            for (Edge& edge : result.path) {
                edge = select_edge(db_, edge.id);
            }
            result.edge = result.path.back();
        }

        execute(db_, "COMMIT;");
        return results;
    } catch (...) {
        sqlite3_exec(db_, "ROLLBACK;", nullptr, nullptr, nullptr);
        throw;
    }
}

DatabaseStats Database::database_stats() const {
    const std::int64_t page_size = scalar_int64(db_, "PRAGMA page_size;");
    const std::int64_t page_count = scalar_int64(db_, "PRAGMA page_count;");
    const std::int64_t free_page_count = scalar_int64(db_, "PRAGMA freelist_count;");
    return DatabaseStats{
        scalar_int64(db_, "SELECT COUNT(*) FROM nodes;"),
        scalar_int64(db_, "SELECT COUNT(*) FROM edges;"),
        scalar_int64(db_, "SELECT COUNT(*) FROM information_sources;"),
        scalar_int64(db_, "SELECT COUNT(*) FROM information_items;"),
        scalar_int64(db_, "SELECT COUNT(*) FROM edge_evidence;"),
        page_size,
        page_count,
        free_page_count,
        page_size * page_count,
        page_size * free_page_count,
        file_size_or_zero(path_),
        file_size_or_zero(path_ + "-wal"),
    };
}

DatabaseStats Database::optimize(bool vacuum) {
    execute(db_, "PRAGMA optimize;");
    if (vacuum) {
        execute(db_, "PRAGMA wal_checkpoint(TRUNCATE);");
        execute(db_, "VACUUM;");
        execute(db_, "PRAGMA wal_checkpoint(TRUNCATE);");
    }
    return database_stats();
}

}  // namespace neurofs
