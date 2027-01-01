#include "neurofs/database.hpp"

#include <sqlite3.h>

#include <algorithm>
#include <cctype>
#include <chrono>
#include <cmath>
#include <filesystem>
#include <functional>
#include <initializer_list>
#include <limits>
#include <map>
#include <memory>
#include <queue>
#include <stdexcept>
#include <string>
#include <unordered_map>
#include <unordered_set>
#include <utility>
#include <vector>

namespace neurofs {
namespace {

constexpr double kDepthDecay = 0.85;

using SqliteHandle = std::unique_ptr<sqlite3, decltype(&sqlite3_close)>;

double modality_factor(const std::string& modality) {
    if (modality == "possible") {
        return 0.65;
    }
    if (modality == "probable") {
        return 0.9;
    }
    if (modality == "recommended") {
        return 0.85;
    }
    if (modality == "permitted") {
        return 0.8;
    }
    return 1.0;
}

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

std::string text_column(sqlite3_stmt* statement, int index);

int read_schema_version(sqlite3* db) {
    return static_cast<int>(scalar_int64(db, "PRAGMA user_version;"));
}

SqliteHandle open_database_file(const std::string& path, int flags) {
    sqlite3* raw = nullptr;
    const int result = sqlite3_open_v2(path.c_str(), &raw, flags, nullptr);
    if (result != SQLITE_OK) {
        const std::string error = raw ? sqlite3_errmsg(raw) : "could not open database";
        sqlite3_close(raw);
        throw std::runtime_error(error);
    }
    return SqliteHandle(raw, sqlite3_close);
}

void copy_database(sqlite3* source, sqlite3* destination) {
    sqlite3_backup* backup = sqlite3_backup_init(destination, "main", source, "main");
    if (!backup) {
        throw std::runtime_error(sqlite3_errmsg(destination));
    }

    int result = SQLITE_OK;
    int retries = 0;
    do {
        result = sqlite3_backup_step(backup, -1);
        if ((result == SQLITE_BUSY || result == SQLITE_LOCKED) && retries++ < 50) {
            sqlite3_sleep(10);
        }
    } while ((result == SQLITE_BUSY || result == SQLITE_LOCKED) && retries <= 50);

    const int finish_result = sqlite3_backup_finish(backup);
    if (result != SQLITE_DONE || finish_result != SQLITE_OK) {
        throw std::runtime_error(sqlite3_errmsg(destination));
    }
}

DatabaseCheckReport check_connection(sqlite3* db, bool full) {
    DatabaseCheckReport report{
        read_schema_version(db), kCurrentSchemaVersion, full, true, 0, {}};
    Statement integrity(db, full ? "PRAGMA integrity_check;" : "PRAGMA quick_check;");
    while (integrity.step_row()) {
        const std::string message = text_column(integrity.get(), 0);
        if (message != "ok") {
            report.messages.push_back(message);
        }
    }

    Statement foreign_keys(db, "PRAGMA foreign_key_check;");
    while (foreign_keys.step_row()) {
        ++report.foreign_key_violations;
        report.messages.push_back(
            "foreign key violation: table=" + text_column(foreign_keys.get(), 0) +
            " rowid=" + std::to_string(sqlite3_column_int64(foreign_keys.get(), 1)) +
            " parent=" + text_column(foreign_keys.get(), 2));
    }
    report.ok = report.messages.empty() && report.foreign_key_violations == 0;
    return report;
}

std::filesystem::path unique_sidecar_path(const std::filesystem::path& base,
                                          const std::string& label) {
    const auto stamp = std::chrono::duration_cast<std::chrono::milliseconds>(
                           std::chrono::system_clock::now().time_since_epoch())
                           .count();
    for (int attempt = 0; attempt < 1000; ++attempt) {
        std::filesystem::path candidate =
            base.string() + "." + label + "-" + std::to_string(stamp) + "-" +
            std::to_string(attempt) + ".db";
        if (!std::filesystem::exists(candidate)) {
            return candidate;
        }
    }
    throw std::runtime_error("could not allocate a unique database sidecar path");
}

void remove_database_files(const std::filesystem::path& path) {
    std::error_code ignored;
    std::filesystem::remove(path, ignored);
    std::filesystem::remove(path.string() + "-wal", ignored);
    std::filesystem::remove(path.string() + "-shm", ignored);
}

bool same_file_path(const std::filesystem::path& left, const std::filesystem::path& right) {
    std::error_code error;
    if (std::filesystem::exists(left, error) && !error &&
        std::filesystem::exists(right, error) && !error) {
        return std::filesystem::equivalent(left, right, error) && !error;
    }
    return std::filesystem::absolute(left).lexically_normal() ==
           std::filesystem::absolute(right).lexically_normal();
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
        text_column(statement, offset + 11),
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

NodeAlias read_node_alias(sqlite3_stmt* statement, int offset) {
    return NodeAlias{
        sqlite3_column_int64(statement, offset),
        sqlite3_column_int64(statement, offset + 1),
        text_column(statement, offset + 2),
        text_column(statement, offset + 3),
        text_column(statement, offset + 4),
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

std::size_t valid_utf8_sequence_length(const std::string& value, std::size_t offset) {
    const auto byte = [&](std::size_t index) {
        return static_cast<unsigned char>(value[index]);
    };
    const auto continuation = [&](std::size_t index) {
        return index < value.size() && (byte(index) & 0xc0) == 0x80;
    };
    const unsigned char first = byte(offset);
    if (first < 0x80) {
        return 1;
    }
    if (first >= 0xc2 && first <= 0xdf && continuation(offset + 1)) {
        return 2;
    }
    if (first == 0xe0 && offset + 2 < value.size() &&
        byte(offset + 1) >= 0xa0 && byte(offset + 1) <= 0xbf &&
        continuation(offset + 2)) {
        return 3;
    }
    if (((first >= 0xe1 && first <= 0xec) || (first >= 0xee && first <= 0xef)) &&
        continuation(offset + 1) && continuation(offset + 2)) {
        return 3;
    }
    if (first == 0xed && offset + 2 < value.size() &&
        byte(offset + 1) >= 0x80 && byte(offset + 1) <= 0x9f &&
        continuation(offset + 2)) {
        return 3;
    }
    if (first == 0xf0 && offset + 3 < value.size() &&
        byte(offset + 1) >= 0x90 && byte(offset + 1) <= 0xbf &&
        continuation(offset + 2) && continuation(offset + 3)) {
        return 4;
    }
    if (first >= 0xf1 && first <= 0xf3 && continuation(offset + 1) &&
        continuation(offset + 2) && continuation(offset + 3)) {
        return 4;
    }
    if (first == 0xf4 && offset + 3 < value.size() &&
        byte(offset + 1) >= 0x80 && byte(offset + 1) <= 0x8f &&
        continuation(offset + 2) && continuation(offset + 3)) {
        return 4;
    }
    return 0;
}

void append_utf8(std::string& output, std::uint32_t codepoint) {
    if (codepoint <= 0x7f) {
        output.push_back(static_cast<char>(codepoint));
    } else if (codepoint <= 0x7ff) {
        output.push_back(static_cast<char>(0xc0 | (codepoint >> 6)));
        output.push_back(static_cast<char>(0x80 | (codepoint & 0x3f)));
    } else if (codepoint <= 0xffff) {
        output.push_back(static_cast<char>(0xe0 | (codepoint >> 12)));
        output.push_back(static_cast<char>(0x80 | ((codepoint >> 6) & 0x3f)));
        output.push_back(static_cast<char>(0x80 | (codepoint & 0x3f)));
    } else {
        output.push_back(static_cast<char>(0xf0 | (codepoint >> 18)));
        output.push_back(static_cast<char>(0x80 | ((codepoint >> 12) & 0x3f)));
        output.push_back(static_cast<char>(0x80 | ((codepoint >> 6) & 0x3f)));
        output.push_back(static_cast<char>(0x80 | (codepoint & 0x3f)));
    }
}

std::uint32_t windows_1252_codepoint(unsigned char byte) {
    static constexpr std::uint32_t special[] = {
        0x20ac, 0x0081, 0x201a, 0x0192, 0x201e, 0x2026, 0x2020, 0x2021,
        0x02c6, 0x2030, 0x0160, 0x2039, 0x0152, 0x008d, 0x017d, 0x008f,
        0x0090, 0x2018, 0x2019, 0x201c, 0x201d, 0x2022, 0x2013, 0x2014,
        0x02dc, 0x2122, 0x0161, 0x203a, 0x0153, 0x009d, 0x017e, 0x0178,
    };
    if (byte >= 0x80 && byte <= 0x9f) {
        return special[byte - 0x80];
    }
    return byte;
}

std::string ensure_utf8_impl(const std::string& value) {
    std::string output;
    output.reserve(value.size() + 4);
    for (std::size_t offset = 0; offset < value.size();) {
        const std::size_t length = valid_utf8_sequence_length(value, offset);
        if (length != 0) {
            output.append(value, offset, length);
            offset += length;
            continue;
        }
        append_utf8(output, windows_1252_codepoint(
                                static_cast<unsigned char>(value[offset])));
        ++offset;
    }
    return output;
}

std::string normalize_resolution_key(const std::string& value) {
    std::string key = trim_copy(ensure_utf8_impl(value));
    replace_all(key, "Ä", "ä");
    replace_all(key, "Ö", "ö");
    replace_all(key, "Ü", "ü");
    replace_all(key, "ẞ", "ß");

    std::string normalized;
    normalized.reserve(key.size());
    bool previous_space = false;
    for (const unsigned char character : key) {
        if (std::isspace(character)) {
            if (!normalized.empty() && !previous_space) {
                normalized.push_back(' ');
            }
            previous_space = true;
            continue;
        }
        normalized.push_back(character < 0x80
                                 ? static_cast<char>(std::tolower(character))
                                 : static_cast<char>(character));
        previous_space = false;
    }
    if (!normalized.empty() && normalized.back() == ' ') {
        normalized.pop_back();
    }
    return normalized;
}

std::string repair_common_mojibake(const std::string& value) {
    std::string repaired = ensure_utf8_impl(value);
    replace_all(repaired, "Ã¤", "ä");
    replace_all(repaired, "Ã¶", "ö");
    replace_all(repaired, "Ã¼", "ü");
    replace_all(repaired, "Ã„", "Ä");
    replace_all(repaired, "Ã–", "Ö");
    replace_all(repaired, "Ãœ", "Ü");
    replace_all(repaired, "ÃŸ", "ß");
    replace_all(repaired, "Â°", "°");
    replace_all(repaired, "Â", "");
    return repaired;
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
        {"KANN_BEEINFLUSSEN", "KANN_BEEINFLUSSEN"},
        {"KOENNEN_BEEINFLUSSEN", "KANN_BEEINFLUSSEN"},
        {"BEEINFLUSST", "BEEINFLUSST"},
        {"BEEINFLUSSEN", "BEEINFLUSST"},
        {"IST_EINFLUSSFAKTOR_FUER", "BEEINFLUSST"},
        {"WIRD_BEEINFLUSST_VON", "WIRD_BEEINFLUSST_VON"},
        {"BEEINFLUSST_VON", "WIRD_BEEINFLUSST_VON"},
        {"ERSCHWERT", "ERSCHWERT"},
        {"ERSCHWEREN", "ERSCHWERT"},
        {"KANN_ERSCHWEREN", "KANN_ERSCHWEREN"},
        {"KOENNEN_ERSCHWEREN", "KANN_ERSCHWEREN"},
        {"SCHAEDIGEN", "SCHAEDIGT"},
        {"FOERDERN", "FOERDERT"},
        {"VERDRAENGEN", "VERDRAENGT"},
        {"DESTABILISIEREN", "DESTABILISIERT"},
        {"BESTIMMT", "BESTIMMT"},
        {"BESTIMMEN", "BESTIMMT"},
        {"WIRD_BESTIMMT_VON", "WIRD_BESTIMMT_VON"},
        {"PRAEGT", "PRAEGT"},
        {"PRAEGEN", "PRAEGT"},
        {"WIRD_GEPRAEGT_VON", "WIRD_GEPRAEGT_VON"},
        {"WIRD_VON_GEPRAEGT", "WIRD_GEPRAEGT_VON"},
        {"GEPRAEGT_DURCH", "WIRD_GEPRAEGT_VON"},
        {"GEPRAEGT_VON", "WIRD_GEPRAEGT_VON"},
        {"WIRD_DURCH_GEPRAEGT", "WIRD_GEPRAEGT_VON"},
        {"FUEHRT_ZU", "FUEHRT_ZU"},
        {"BENOETIGT", "BENOETIGT"},
        {"BENOETIGEN", "BENOETIGT"},
        {"BRAUCHT", "BENOETIGT"},
        {"BRAUCHEN", "BENOETIGT"},
        {"ENTHAELT", "ENTHAELT"},
        {"ENTHALTEN", "ENTHAELT"},
        {"BEINHALTET", "ENTHAELT"},
        {"BEINHALTEN", "ENTHAELT"},
        {"UMFASST", "ENTHAELT"},
        {"ENTHAELT_VON", "ENTHAELT"},
        {"HAENGT_AB_VON", "HAENGT_AB_VON"},
        {"HAENGEN_AB_VON", "HAENGT_AB_VON"},
        {"VERURSACHT", "VERURSACHT"},
        {"VERURSACHEN", "VERURSACHT"},
        {"LOEST_AUS", "VERURSACHT"},
        {"LOESEN_AUS", "VERURSACHT"},
        {"ERZEUGT", "ERZEUGT"},
        {"ERZEUGEN", "ERZEUGT"},
        {"VERHINDERT", "VERHINDERT"},
        {"VERHINDERN", "VERHINDERT"},
        {"ERHOEHT", "ERHOEHT"},
        {"ERHOEHEN", "ERHOEHT"},
        {"ERHOEHT_SICH_UM", "ERHOEHT_SICH_UM"},
        {"VERAENDERT", "VERAENDERT"},
        {"ERHOEHTE_SICH_UM", "ERHOEHT_SICH_UM"},
        {"VERRINGERT", "VERRINGERT"},
        {"VERRINGERN", "VERRINGERT"},
        {"VERMINDERT", "VERRINGERT"},
        {"VERMINDERN", "VERRINGERT"},
        {"BESTEHT_AUS", "BESTEHT_AUS"},
        {"GIBT_AB", "GIBT_AB"},
        {"SETZT_FREI", "SETZT_FREI"},
        {"FREISETZT", "SETZT_FREI"},
        {"FREISETZEN", "SETZT_FREI"},
        {"STRAHLT_AUS", "STRAHLT_AUS"},
        {"STRAHLT", "STRAHLT_AUS"},
        {"STRAHLEN_AUS", "STRAHLT_AUS"},
        {"STRAHLT_AB", "STRAHLT_AUS"},
        {"ABSTRAHLT", "STRAHLT_AUS"},
        {"EMITTIERT", "STRAHLT_AUS"},
        {"ABSORBIERT", "ABSORBIERT"},
        {"ABSORBIEREN", "ABSORBIERT"},
        {"ABSORBIERTE", "ABSORBIERT"},
        {"STREUT", "STREUT"},
        {"STREUEN", "STREUT"},
        {"STREUTE", "STREUT"},
        {"WIRD_GESTREUT_DURCH", "WIRD_GESTREUT_DURCH"},
        {"WIRD_GESTREUT_VON", "WIRD_GESTREUT_DURCH"},
        {"VERBUNDEN_MIT", "VERBUNDEN_MIT"},
        {"ERMOEGLICHT", "ERMOEGLICHT"},
        {"BEDINGT", "BEDINGT"},
        {"WIRD_BEDINGT_DURCH", "WIRD_BEDINGT_DURCH"},
        {"BEDINGT_DURCH", "WIRD_BEDINGT_DURCH"},
        {"ERFOLGT_DURCH", "WIRD_BEDINGT_DURCH"},
        {"TRAEGT_BEI_ZU", "TRAEGT_BEI_ZU"},
        {"WIRD_EINGELAGERT_IN", "WIRD_EINGELAGERT_IN"},
        {"WERDEN_EINGELAGERT_IN", "WIRD_EINGELAGERT_IN"},
        {"TEIL_VON", "TEIL_VON"},
        {"IST_TEIL_VON", "TEIL_VON"},
        {"HAT_UNTERART", "HAT_UNTERART"},
        {"UNTERART_VON", "UNTERART_VON"},
        {"INSTANZ_VON", "INSTANZ_VON"},
        {"KLASSIFIZIERT", "KLASSIFIZIERT"},
        {"KLASSIFIZIEREN", "KLASSIFIZIERT"},
        {"NIMMT_AUF", "NIMMT_AUF"},
        {"WANDELT_UM_IN", "WANDELT_UM_IN"},
        {"DIENT_ZU", "DIENT_ZU"},
        {"DIENT_ALS", "DIENT_ALS"},
        {"KANN_DIENEN_ALS", "KANN_DIENEN_ALS"},
        {"KOENNEN_DIENEN_ALS", "KANN_DIENEN_ALS"},
        {"KANN_VERWENDET_WERDEN_ALS", "KANN_DIENEN_ALS"},
        {"KANN_EINGESETZT_WERDEN_ALS", "KANN_DIENEN_ALS"},
        {"BESITZT", "BESITZT"},
        {"BESITZEN", "BESITZT"},
        {"ENTSPRICHT", "ENTSPRICHT"},
        {"ENTSPRECHEN", "ENTSPRICHT"},
        {"REGULIERT", "REGULIERT"},
        {"REGULIEREN", "REGULIERT"},
        {"FUNGIERT_ALS", "DIENT_ALS"},
        {"FUNKTIONIERT_ALS", "DIENT_ALS"},
        {"GEHOERT_ZU", "IST_ZUGEORDNET_ZU"},
        {"GEHOEREN_ZU", "IST_ZUGEORDNET_ZU"},
        {"BASIERT_AUF", "BASIERT_AUF"},
        {"GRUENDET_SICH_AUF", "BASIERT_AUF"},
        {"BERUHT_AUF", "BASIERT_AUF"},
        {"ERGIBT_SICH_DURCH", "WIRD_BEDINGT_DURCH"},
        {"HILFT_BEI", "TRAEGT_BEI_ZU"},
        {"SCHLIESST_SICH_AN", "GRENZT_AN"},
        {"LIEGT_AUSSERHALB_VON", "BEFINDET_SICH_AUSSERHALB_VON"},
        {"BEFINDET_SICH_AUSSERHALB", "BEFINDET_SICH_AUSSERHALB_VON"},
        {"LIEGT_IN", "BEFINDET_SICH_IN"},
        {"ERFUHRT_VEREHRUNG_IN", "WIRD_VEREHRT_IN"},
        {"BEZEUGT", "WEIST_HIN_AUF"},
        {"GIBT_HIN_AUF", "WEIST_HIN_AUF"},
        {"VERBREITET_IN", "TRITT_AUF_IN"},
        {"IST_VERBREITET_IN", "TRITT_AUF_IN"},
        {"WIRD_VERWENDET_FUER", "WIRD_VERWENDET_FUER"},
        {"WIRD_HERANGEZOGEN_FUER", "WIRD_VERWENDET_FUER"},
        {"WIRD_AUSGEWERTET_FUER", "WIRD_VERWENDET_FUER"},
        {"WIRD_EINGESETZT_FUER", "WIRD_VERWENDET_FUER"},
        {"WIRD_GENUTZT_FUER", "WIRD_VERWENDET_FUER"},
        {"VERWENDET", "VERWENDET"},
        {"VERWENDEN", "VERWENDET"},
        {"VERWENDETE", "VERWENDET"},
        {"VERWENDETEN", "VERWENDET"},
        {"NUTZT", "VERWENDET"},
        {"NUTZEN", "VERWENDET"},
        {"NUTZTE", "VERWENDET"},
        {"NUTZTEN", "VERWENDET"},
        {"ENTWICKELT", "ENTWICKELT"},
        {"ENTWICKELTE", "ENTWICKELT"},
        {"ENTWICKELTEN", "ENTWICKELT"},
        {"BERECHNETE", "BERECHNET"},
        {"BERECHNETEN", "BERECHNET"},
        {"BEZWEIFELTE", "BEZWEIFELT"},
        {"BEZWEIFELTEN", "BEZWEIFELT"},
        {"VOLLENDETE", "VOLLENDET"},
        {"VOLLENDETEN", "VOLLENDET"},
        {"VOLLENDET", "VOLLENDET"},
        {"ZERLEGT", "ZERLEGT"},
        {"ZERLEGEN", "ZERLEGT"},
        {"ZERLEGTE", "ZERLEGT"},
        {"KANN_ZERLEGEN", "KANN_ZERLEGEN"},
        {"KOENNEN_ZERLEGEN", "KANN_ZERLEGEN"},
        {"KANN_AUFNEHMEN", "KANN_AUFNEHMEN"},
        {"KOENNEN_AUFNEHMEN", "KANN_AUFNEHMEN"},
        {"KANN_ABGEBEN", "KANN_ABGEBEN"},
        {"KOENNEN_ABGEBEN", "KANN_ABGEBEN"},
        {"BETRAEGT", "BETRAEGT"},
        {"BETRAGT", "BETRAEGT"},
        {"BILDET_ZENTRUM_VON", "BILDET_ZENTRUM_VON"},
        {"BILDET_DAS_ZENTRUM_VON", "BILDET_ZENTRUM_VON"},
        {"LIEGT_OBERHALB_VON", "LIEGT_OBERHALB_VON"},
        {"ERREICHT", "ERREICHT"},
        {"ERREICHEN", "ERREICHT"},
        {"ERSTRECKT_SICH_IN", "ERSTRECKT_SICH_IN"},
        {"REICHT_HIN_IN", "ERSTRECKT_SICH_IN"},
        {"DRINGT_EIN_IN", "DRINGT_EIN_IN"},
        {"DRINGT_IN_EIN", "DRINGT_EIN_IN"},
        {"BEWEGT", "BEWEGT"},
        {"BEWEGEN", "BEWEGT"},
        {"DOMINIERT", "DOMINIERT"},
        {"DOMINIEREN", "DOMINIERT"},
        {"VEROEFFENTLICHEN", "VEROEFFENTLICHT"},
        {"WIRD_ENTWICKELT_VON", "WIRD_ENTWICKELT_VON"},
        {"WURDE_ENTWICKELT_VON", "WIRD_ENTWICKELT_VON"},
        {"ENTWICKELT_VON", "WIRD_ENTWICKELT_VON"},
        {"ENTWICKELT_UNTER_ANDEREM", "ENTWICKELT"},
        {"FUEHRT_AUS", "FUEHRT_AUS"},
        {"FUEHRT_DURCH", "FUEHRT_AUS"},
        {"FUEHREN_AUS", "FUEHRT_AUS"},
        {"FUEHRTE_AUS", "FUEHRT_AUS"},
        {"VERARBEITET", "VERARBEITET"},
        {"VERARBEITEN", "VERARBEITET"},
        {"VERARBEITETE", "VERARBEITET"},
        {"SPEICHERT", "SPEICHERT"},
        {"SPEICHERN", "SPEICHERT"},
        {"SPEICHERTE", "SPEICHERT"},
        {"STEUERT", "STEUERT"},
        {"STEUERN", "STEUERT"},
        {"STEUERTE", "STEUERT"},
        {"WIRD_GESTEUERT_VON", "WIRD_GESTEUERT_VON"},
        {"WIRD_GESTEUERT_DURCH", "WIRD_GESTEUERT_DURCH"},
        {"WIRD_GESTEUERT_MIT", "WIRD_GESTEUERT_DURCH"},
        {"KOMBINIERT", "KOMBINIERT"},
        {"KOMBINIEREN", "KOMBINIERT"},
        {"KOMBINIERTE", "KOMBINIERT"},
        {"STELLT_DAR", "STELLT_DAR"},
        {"STELLEN_DAR", "STELLT_DAR"},
        {"STELLTE_DAR", "STELLT_DAR"},
        {"STEHT_FUER", "STELLT_DAR"},
        {"STEHEN_FUER", "STELLT_DAR"},
        {"WIRD_BEZEICHNET_ALS", "WIRD_BEZEICHNET_ALS"},
        {"WIRD_BESCHRIEBEN_ALS", "WIRD_BEZEICHNET_ALS"},
        {"BEZEICHNET_ALS", "WIRD_BEZEICHNET_ALS"},
        {"WIRD_GENANNT", "WIRD_BEZEICHNET_ALS"},
        {"WIRD_EINFACH_GENANNT", "WIRD_BEZEICHNET_ALS"},
        {"MISST", "MISST"},
        {"MESSEN", "MISST"},
        {"WIRD_GEMESSEN_MIT", "WIRD_GEMESSEN_MIT"},
        {"ERFASST", "ERFASST"},
        {"ERFASSEN", "ERFASST"},
        {"UNTERSUCHT", "UNTERSUCHT"},
        {"UNTERSUCHEN", "UNTERSUCHT"},
        {"BESCHREIBT", "BESCHREIBT"},
        {"BESCHREIBEN", "BESCHREIBT"},
        {"IST_ZUGEORDNET_ZU", "IST_ZUGEORDNET_ZU"},
        {"KORRELIERT_MIT", "KORRELIERT_MIT"},
        {"TRITT_AUF_IN", "TRITT_AUF_IN"},
        {"ABLAUFT_IN", "TRITT_AUF_IN"},
        {"ABLAEUFT_IN", "TRITT_AUF_IN"},
        {"VERSTOESST_GEGEN", "VERSTOESST_GEGEN"},
        {"SICHERER_ALS", "SICHERER_ALS"},
        {"STAERKER_ALS", "STAERKER_ALS"},
        {"AEHNELT", "AEHNELT"},
        {"BEFINDET_SICH_IN", "BEFINDET_SICH_IN"},
        {"NAHE_BEI", "NAHE_BEI"},
        {"FOLGT_AUF", "FOLGT_AUF"},
        {"DAUERT", "DAUERT"},
        {"DAUERTE", "DAUERT"},
        {"DURTE_VON", "DAUERT"},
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

bool table_exists(sqlite3* db, const std::string& table) {
    Statement statement(db, R"sql(
        SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?;
    )sql");
    statement.bind(1, table);
    return statement.step_row();
}

bool has_current_schema(sqlite3* db) {
    for (const char* table : {"nodes", "node_aliases", "edges", "relation_definitions",
                              "information_sources", "information_items", "edge_evidence",
                              "schema_migrations"}) {
        if (!table_exists(db, table)) {
            return false;
        }
    }
    if (!table_has_column(db, "edges", "qualifiers")) {
        return false;
    }
    Statement migration(db, R"sql(
        SELECT 1 FROM schema_migrations WHERE version = ?;
    )sql");
    migration.bind(1, static_cast<std::int64_t>(kCurrentSchemaVersion));
    return migration.step_row();
}

Edge select_edge(sqlite3* db, EdgeId id) {
    Statement select(db, R"sql(
        SELECT id, source_node_id, target_node_id, relation, weight, confidence,
               created_at, last_access, access_count, base_weight, base_confidence, qualifiers
        FROM edges WHERE id = ?;
    )sql");
    select.bind(1, id);
    if (!select.step_row()) {
        throw std::runtime_error("edge could not be read");
    }
    return read_edge(select.get(), 0);
}

std::string normalized_qualifiers(sqlite3* db, const std::string& input,
                                  const std::string& relation) {
    if (input.size() > 2048) {
        throw std::invalid_argument("qualifiers exceed 2048 bytes");
    }
    Statement valid(db, "SELECT json_valid(?), CASE WHEN json_valid(?) THEN json_type(?) END;");
    valid.bind(1, input); valid.bind(2, input); valid.bind(3, input);
    if (!valid.step_row() || sqlite3_column_int(valid.get(), 0) != 1 ||
        text_column(valid.get(), 1) != "object") {
        throw std::invalid_argument("qualifiers must be a JSON object");
    }
    Statement fields(db, "SELECT key, type, value, json_quote(value) FROM json_each(?) ORDER BY key;");
    fields.bind(1, input);
    std::string result = "{";
    std::string previous;
    while (fields.step_row()) {
        const std::string key = text_column(fields.get(), 0);
        const std::string type = text_column(fields.get(), 1);
        if (key == previous) { throw std::invalid_argument("duplicate qualifier key"); }
        previous = key;
        if (key == "count") {
            if (type != "integer" || sqlite3_column_int64(fields.get(), 2) < 1 ||
                sqlite3_column_int64(fields.get(), 2) > 1000000000 ||
                (relation != "BESTEHT_AUS" && relation != "ENTHAELT")) {
                throw std::invalid_argument("count requires a positive integer up to 1000000000 and a composition relation");
            }
        } else if (key == "degree") {
            const auto value = text_column(fields.get(), 2);
            if (type != "text" || (value != "strong" && value != "weak" && value != "barely")) {
                throw std::invalid_argument("degree must be strong, weak or barely");
            }
        } else if (key == "proportion") {
            if (type != "text" || text_column(fields.get(), 2) != "predominantly" ||
                (relation != "BESTEHT_AUS" && relation != "ENTHAELT")) {
                throw std::invalid_argument("proportion predominantly requires a composition relation");
            }
        } else if (key == "effect_scope") {
            if (type != "text" || text_column(fields.get(), 2) != "direct" || relation != "VERAENDERT") {
                throw std::invalid_argument("effect_scope direct requires VERAENDERT");
            }
        } else if (key == "subject_quantifier" || key == "object_quantifier") {
            const auto value = text_column(fields.get(), 2);
            if (type != "text" || (value != "many" && value != "some" && value != "few")) {
                throw std::invalid_argument("subject/object quantifier must be many, some or few");
            }
        } else if (key == "frequency") {
            const auto value = text_column(fields.get(), 2);
            if (type != "text" || (value != "often" && value != "particularly_often" &&
                                  value != "rarely" && value != "sometimes")) {
                throw std::invalid_argument("frequency must be often, particularly_often, rarely or sometimes");
            }
        } else if (key == "condition") {
            const auto value = text_column(fields.get(), 2);
            if (type != "text" || value.empty() || value.size() > 1000 ||
                require_trimmed(value, "condition") != value ||
                value.find_first_of("\r\n\t") != std::string::npos) {
                throw std::invalid_argument("condition must be a non-empty trimmed single-line string up to 1000 bytes");
            }
        } else {
            throw std::invalid_argument("unknown qualifier: " + key);
        }
        if (result.size() > 1) { result += ','; }
        result += '"' + key + "\":" + text_column(fields.get(), 3);
    }
    return result + "}";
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

void ensure_application_relation_catalog(sqlite3* db) {
    execute(db, R"sql(
        INSERT OR IGNORE INTO relation_definitions
            (name, family, base_relation, modality, polarity, directionality,
             inverse_relation, transitive, description)
        VALUES
            ('WIRD_BEEINFLUSST_VON', 'influence', 'BEEINFLUSST', 'asserted', 'positive',
             'directed', 'BEEINFLUSST', 0,
             'Wird durch einen allgemeinen Einfluss beeinflusst'),
            ('WIRD_BEDINGT_DURCH', 'dependency', 'BEDINGT', 'asserted', 'positive',
             'directed', 'BEDINGT', 0, 'Wird durch eine Bedingung bestimmt'),
            ('STRAHLT_AUS', 'transfer', 'STRAHLT_AUS', 'asserted', 'positive',
             'directed', '', 0, 'Strahlt Energie, Licht oder andere Strahlung aus'),
            ('ABSORBIERT', 'transfer', 'ABSORBIERT', 'asserted', 'positive',
             'directed', '', 0, 'Absorbiert einen Stoff oder Strahlung'),
            ('STREUT', 'optical', 'STREUT', 'asserted', 'positive',
             'directed', 'WIRD_GESTREUT_DURCH', 0, 'Streut Licht oder andere Strahlung'),
            ('WIRD_GESTREUT_DURCH', 'optical', 'STREUT', 'asserted', 'positive',
             'directed', 'STREUT', 0, 'Wird durch ein Medium oder Objekt gestreut'),
            ('WIRD_EINGELAGERT_IN', 'transfer', 'WIRD_EINGELAGERT_IN', 'asserted', 'positive',
             'directed', '', 0, 'Wird in ein benanntes Material oder eine Struktur eingebracht'),
            ('TRAEGT_BEI_ZU', 'causal', 'TRAEGT_BEI_ZU', 'asserted', 'positive',
             'directed', '', 0, 'Leistet einen ausdruecklichen Beitrag zu einer Folge'),
            ('DIENT_ALS', 'function', 'DIENT_ALS', 'asserted', 'positive',
             'directed', '', 0, 'Rolle oder Verwendung als etwas'),
            ('KANN_DIENEN_ALS', 'function', 'DIENT_ALS', 'possible', 'positive',
             'directed', '', 0, 'Moegliche Rolle oder Verwendung, keine behauptete Nutzung'),
            ('BESITZT', 'descriptive', 'BESITZT', 'asserted', 'positive',
             'directed', '', 0, 'Besitzt ein ausdruecklich genanntes Merkmal oder Objekt'),
            ('ENTSPRICHT', 'measurement', 'ENTSPRICHT', 'asserted', 'positive',
             'symmetric', '', 0, 'Belegte Entsprechung von Groessen, keine Begriffsidentitaet'),
            ('REGULIERT', 'control', 'REGULIERT', 'asserted', 'positive',
             'directed', '', 0, 'Reguliert eine ausdruecklich genannte Groesse'),
            ('BASIERT_AUF', 'dependency', 'BASIERT_AUF', 'asserted', 'positive',
             'directed', '', 0, 'Beruht auf einer ausdruecklichen Grundlage'),
            ('VERWENDET', 'function', 'VERWENDET', 'asserted', 'positive',
             'directed', '', 0, 'Verwendet ein Werkzeug, Material oder Verfahren'),
            ('ENTWICKELT', 'creation', 'ENTWICKELT', 'asserted', 'positive',
             'directed', 'WIRD_ENTWICKELT_VON', 0,
             'Entwickelt ein technisches oder gedankliches Ergebnis'),
            ('WIRD_ENTWICKELT_VON', 'creation', 'ENTWICKELT', 'asserted', 'positive',
             'directed', 'ENTWICKELT', 0, 'Wird von einem Entwickler entwickelt'),
            ('FUEHRT_AUS', 'processing', 'FUEHRT_AUS', 'asserted', 'positive',
             'directed', '', 0, 'Fuehrt einen Befehl, Vorgang oder eine Operation aus'),
            ('VERARBEITET', 'processing', 'VERARBEITET', 'asserted', 'positive',
             'directed', '', 0, 'Verarbeitet Daten, Signale oder Material'),
            ('SPEICHERT', 'storage', 'SPEICHERT', 'asserted', 'positive',
             'directed', '', 0, 'Speichert Daten oder andere Informationen'),
            ('STEUERT', 'control', 'STEUERT', 'asserted', 'positive',
             'directed', 'WIRD_GESTEUERT_VON', 0, 'Steuert einen Vorgang oder ein System'),
            ('WIRD_GESTEUERT_VON', 'control', 'STEUERT', 'asserted', 'positive',
             'directed', 'STEUERT', 0, 'Wird durch einen Akteur oder ein System gesteuert'),
            ('WIRD_GESTEUERT_DURCH', 'control', 'WIRD_GESTEUERT_DURCH', 'asserted',
             'positive', 'directed', '', 0, 'Wird durch ein Mittel oder Verfahren gesteuert'),
            ('KOMBINIERT', 'structural', 'KOMBINIERT', 'asserted', 'positive',
             'directed', '', 0, 'Kombiniert mehrere ausdruecklich genannte Bestandteile'),
            ('STELLT_DAR', 'descriptive', 'STELLT_DAR', 'asserted', 'positive',
             'directed', '', 0, 'Stellt einen Inhalt oder Sachverhalt dar'),
            ('WIRD_BEZEICHNET_ALS', 'descriptive', 'WIRD_BEZEICHNET_ALS', 'asserted',
             'positive', 'directed', '', 0, 'Wird mit einer ausdruecklichen Bezeichnung benannt'),
            ('IST_ZUGEORDNET_ZU', 'classification', 'IST_ZUGEORDNET_ZU', 'asserted',
             'positive', 'directed', '', 0, 'Ist einer Kategorie oder einem Bereich zugeordnet'),
            ('KORRELIERT_MIT', 'association', 'KORRELIERT_MIT', 'asserted', 'positive',
             'symmetric', 'KORRELIERT_MIT', 0, 'Belegte Korrelation ohne Kausalitaet'),
            ('DAUERT', 'temporal', 'DAUERT', 'asserted', 'positive',
             'directed', '', 0, 'Ausdruecklich genannte Dauer'),
            ('SCHAEDIGT', 'influence', 'SCHAEDIGT', 'asserted', 'positive',
             'directed', '', 0, 'Schaedigt ein ausdruecklich genanntes Ziel'),
            ('KANN_SCHAEDIGEN', 'influence', 'SCHAEDIGT', 'possible', 'positive',
             'directed', '', 0, 'Kann ein ausdruecklich genanntes Ziel schaedigen'),
            ('FOERDERT', 'influence', 'FOERDERT', 'asserted', 'positive',
             'directed', '', 0, 'Foerdert einen Vorgang oder Zustand'),
            ('KANN_FOERDERN', 'influence', 'FOERDERT', 'possible', 'positive',
             'directed', '', 0, 'Kann einen Vorgang oder Zustand foerdern'),
            ('KANN_ERSCHWEREN', 'influence', 'ERSCHWERT', 'possible', 'positive',
             'directed', '', 0, 'Kann einen Vorgang erschweren ohne ihn zwingend zu verhindern'),
            ('LIEFERT', 'functional', 'LIEFERT', 'asserted', 'positive',
             'directed', '', 0, 'Liefert ein genanntes Ergebnis oder eine Information'),
            ('STABILISIERT', 'influence', 'STABILISIERT', 'asserted', 'positive',
             'directed', '', 0, 'Stabilisiert einen genannten Zustand oder Bestand'),
            ('KANN_STABILISIEREN', 'influence', 'STABILISIERT', 'possible', 'positive',
             'directed', '', 0, 'Kann einen genannten Zustand oder Bestand stabilisieren'),
            ('BEWERTET', 'functional', 'BEWERTET', 'asserted', 'positive',
             'directed', '', 0, 'Bewertet eine genannte Eigenschaft oder einen Gegenstand'),
            ('ERGAENZT', 'functional', 'ERGAENZT', 'asserted', 'positive',
             'directed', '', 0, 'Ergaenzt einen Gegenstand oder ein Verfahren ohne es zu ersetzen'),
            ('SCHUETZT', 'functional', 'SCHUETZT', 'asserted', 'positive',
             'directed', '', 0, 'Schuetzt das genannte Ziel ohne eine absolute Schutzgarantie'),
            ('VERDRAENGT', 'influence', 'VERDRAENGT', 'asserted', 'positive',
             'directed', '', 0, 'Verdraengt etwas aus einem Bestand oder Bereich'),
            ('KANN_VERDRAENGEN', 'influence', 'VERDRAENGT', 'possible', 'positive',
             'directed', '', 0, 'Kann etwas aus einem Bestand oder Bereich verdraengen'),
            ('DESTABILISIERT', 'influence', 'DESTABILISIERT', 'asserted', 'positive',
             'directed', '', 0, 'Destabilisiert einen Zustand oder Bestand'),
            ('KANN_DESTABILISIEREN', 'influence', 'DESTABILISIERT', 'possible', 'positive',
             'directed', '', 0, 'Kann einen Zustand oder Bestand destabilisieren'),
            ('BINDET', 'storage', 'BINDET', 'asserted', 'positive',
             'directed', '', 0, 'Bindet einen Stoff oder eine Ressource'),
            ('BEWAESSERT', 'transfer', 'BEWAESSERT', 'asserted', 'positive',
             'directed', '', 0, 'Versorgt ein Ziel mit Wasser'),
            ('GEKENNZEICHNET_DURCH', 'descriptive', 'GEKENNZEICHNET_DURCH',
             'asserted', 'positive', 'directed', '', 0,
             'Ist durch ein ausdruecklich genanntes Merkmal gekennzeichnet'),
            ('WIRD_ERSTELLT_MIT', 'creation', 'WIRD_ERSTELLT_MIT', 'asserted',
             'positive', 'directed', '', 0, 'Wird mit einem Mittel oder Verfahren erstellt'),
            ('VEROEFFENTLICHT', 'publication', 'VEROEFFENTLICHT', 'asserted',
             'positive', 'directed', '', 0, 'Veroeffentlicht Daten oder Informationen'),
            ('WIRD_UNTERGLIEDERT_NACH', 'classification', 'WIRD_UNTERGLIEDERT_NACH',
             'asserted', 'positive', 'directed', '', 0,
             'Wird nach einem ausdruecklich genannten Kriterium untergliedert'),
            ('BEFINDET_SICH_AUSSERHALB_VON', 'spatial',
             'BEFINDET_SICH_AUSSERHALB_VON', 'asserted', 'positive', 'directed', '', 0,
             'Befindet sich ausserhalb eines Bereichs'),
            ('GRENZT_AN', 'spatial', 'GRENZT_AN', 'asserted', 'positive',
             'symmetric', 'GRENZT_AN', 0, 'Grenzt raeumlich an etwas an'),
            ('HAT_VORRANG_VOR', 'normative', 'HAT_VORRANG_VOR', 'asserted',
             'positive', 'directed', '', 0, 'Hat ausdruecklich Vorrang vor etwas'),
            ('WIRD_VEREHRT_IN', 'cultural', 'WIRD_VEREHRT_IN', 'asserted',
             'positive', 'directed', '', 0, 'Wird in einem kulturellen Kontext verehrt'),
            ('BETRAEGT', 'measurement', 'BETRAEGT', 'asserted', 'positive',
             'directed', '', 0, 'Besitzt einen ausdruecklich genannten Wert'),
            ('ERHOEHT_SICH_UM', 'change', 'ERHOEHT_SICH_UM', 'asserted', 'positive',
             'directed', '', 0, 'Erhoeht sich um einen ausdruecklich genannten Betrag'),
            ('VERAENDERT', 'change', 'VERAENDERT', 'asserted', 'positive',
             'directed', '', 0, 'Veraendert eine benannte Eigenschaft; Umfang und Bedingungen bleiben Aussageeigenschaften'),
            ('BILDET_ZENTRUM_VON', 'spatial', 'BILDET_ZENTRUM_VON', 'asserted',
             'positive', 'directed', '', 0, 'Bildet das Zentrum eines Systems'),
            ('LIEGT_OBERHALB_VON', 'spatial', 'LIEGT_OBERHALB_VON', 'asserted',
             'positive', 'directed', '', 0, 'Liegt raeumlich oberhalb von etwas'),
            ('ERREICHT', 'spatial', 'ERREICHT', 'asserted', 'positive',
             'directed', '', 0, 'Erreicht ein ausdruecklich genanntes Ziel'),
            ('ERSTRECKT_SICH_IN', 'spatial', 'ERSTRECKT_SICH_IN', 'asserted',
             'positive', 'directed', '', 0, 'Erstreckt sich in einen Bereich hinein'),
            ('DRINGT_EIN_IN', 'spatial', 'DRINGT_EIN_IN', 'asserted', 'positive',
             'directed', '', 0, 'Dringt in einen Bereich oder eine Struktur ein'),
            ('BEWEGT', 'spatial', 'BEWEGT', 'asserted', 'positive',
             'directed', '', 0, 'Versetzt ein benanntes Objekt physisch in Bewegung; keine emotionale Wirkung'),
            ('ZERLEGT', 'transformation', 'ZERLEGT', 'asserted', 'positive',
             'directed', '', 0, 'Zerlegt etwas in getrennte Bestandteile'),
            ('KANN_ZERLEGEN', 'transformation', 'ZERLEGT', 'possible', 'positive',
             'directed', '', 0, 'Kann etwas in getrennte Bestandteile zerlegen'),
            ('KANN_AUFNEHMEN', 'transfer', 'NIMMT_AUF', 'possible', 'positive',
             'directed', '', 0, 'Kann einen Stoff oder Energie aufnehmen'),
            ('KANN_ABGEBEN', 'transfer', 'GIBT_AB', 'possible', 'positive',
             'directed', '', 0, 'Kann einen Stoff oder Energie abgeben'),
            ('VOLLENDET', 'creation', 'VOLLENDET', 'asserted', 'positive',
             'directed', '', 0, 'Vollendet ein Werk oder Ergebnis'),
            ('DOMINIERT', 'influence', 'DOMINIERT', 'asserted', 'positive',
             'directed', '', 0, 'Dominiert einen ausdruecklich genannten Zusammenhang');

        UPDATE relation_definitions
        SET inverse_relation = 'WIRD_BEEINFLUSST_VON'
        WHERE name = 'BEEINFLUSST' AND inverse_relation = '';

        UPDATE relation_definitions
        SET inverse_relation = 'WIRD_BEDINGT_DURCH'
        WHERE name = 'BEDINGT' AND inverse_relation = '';
    )sql");
}

}  // namespace

std::string ensure_utf8(const std::string& value) {
    return ensure_utf8_impl(value);
}

std::string canonicalize_relation(const std::string& relation) {
    const std::string stored = require_trimmed(relation, "relation");
    const auto found = relation_aliases().find(relation_lookup_key(stored));
    return found == relation_aliases().end() ? stored : found->second;
}

Node select_node(sqlite3* db, NodeId id) {
    Statement select(db, R"sql(
        SELECT id, type, name, normalized_name FROM nodes WHERE id = ?;
    )sql");
    select.bind(1, id);
    if (!select.step_row()) {
        throw std::invalid_argument("node does not exist");
    }
    return read_node(select.get(), 0);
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
        const int stored_schema_version = read_schema_version(db_);
        if (stored_schema_version > kCurrentSchemaVersion) {
            throw std::runtime_error(
                "database schema version " + std::to_string(stored_schema_version) +
                " is newer than this NSS core supports (" +
                std::to_string(kCurrentSchemaVersion) + ")");
        }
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
    const int stored_schema_version = read_schema_version(db_);
    if (stored_schema_version > kCurrentSchemaVersion) {
        throw std::runtime_error(
            "database schema version " + std::to_string(stored_schema_version) +
            " is newer than this NSS core supports (" +
                std::to_string(kCurrentSchemaVersion) + ")");
    }
    if (stored_schema_version == kCurrentSchemaVersion) {
        if (!has_current_schema(db_)) {
            throw std::runtime_error(
                "database declares the current schema version but required NSS tables "
                "or migration records are missing");
        }
        execute(db_, "BEGIN IMMEDIATE;");
        try {
            ensure_application_relation_catalog(db_);
            execute(db_, "COMMIT;");
        } catch (...) {
            sqlite3_exec(db_, "ROLLBACK;", nullptr, nullptr, nullptr);
            throw;
        }
        return;
    }

    // Rebuild edges without cascading deletes into evidence; check every FK
    // before committing and restore enforcement on both success and failure.
    execute(db_, "PRAGMA foreign_keys = OFF;");
    execute(db_, "BEGIN IMMEDIATE;");
    try {
        execute(db_, R"sql(
        CREATE TABLE IF NOT EXISTS nodes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            type TEXT NOT NULL CHECK(length(trim(type)) > 0),
            name TEXT NOT NULL CHECK(length(trim(name)) > 0),
            normalized_name TEXT NOT NULL CHECK(length(normalized_name) > 0),
            resolution_key TEXT NOT NULL DEFAULT ''
        );

        CREATE TABLE IF NOT EXISTS node_aliases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            node_id INTEGER NOT NULL REFERENCES nodes(id) ON DELETE CASCADE,
            alias TEXT NOT NULL CHECK(length(trim(alias)) > 0),
            normalized_alias TEXT NOT NULL CHECK(length(normalized_alias) > 0),
            kind TEXT NOT NULL CHECK(length(trim(kind)) > 0),
            created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
            UNIQUE(node_id, normalized_alias)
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

        CREATE TABLE IF NOT EXISTS schema_migrations (
            version INTEGER PRIMARY KEY CHECK(version > 0),
            application_version TEXT NOT NULL CHECK(length(trim(application_version)) > 0),
            applied_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
        );

        CREATE INDEX IF NOT EXISTS idx_edges_source_weight
            ON edges(source_node_id, weight DESC);
        CREATE INDEX IF NOT EXISTS idx_edges_target_weight
            ON edges(target_node_id, weight DESC);
        CREATE INDEX IF NOT EXISTS idx_node_aliases_normalized
            ON node_aliases(normalized_alias, node_id);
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
            ('BEEINFLUSST', 'influence', 'BEEINFLUSST', 'asserted', 'positive',
             'directed', 'WIRD_BEEINFLUSST_VON', 0, 'Allgemeiner belegter Einfluss ohne Identitaet'),
            ('WIRD_BEEINFLUSST_VON', 'influence', 'BEEINFLUSST', 'asserted', 'positive',
             'directed', 'BEEINFLUSST', 0, 'Wird durch einen allgemeinen Einfluss beeinflusst'),
            ('KANN_BEEINFLUSSEN', 'influence', 'BEEINFLUSST', 'possible', 'positive',
             'directed', '', 0, 'Moeglicher allgemeiner Einfluss'),
            ('ERSCHWERT', 'influence', 'ERSCHWERT', 'asserted', 'positive',
             'directed', '', 0, 'Macht einen Vorgang schwieriger ohne ihn zu verhindern'),
            ('BESTIMMT', 'influence', 'BESTIMMT', 'asserted', 'positive',
             'directed', 'WIRD_BESTIMMT_VON', 0, 'Bestimmt einen Verlauf oder Zustand'),
            ('WIRD_BESTIMMT_VON', 'influence', 'BESTIMMT', 'asserted', 'positive',
             'directed', 'BESTIMMT', 0, 'Wird durch einen Einfluss bestimmt'),
            ('PRAEGT', 'influence', 'PRAEGT', 'asserted', 'positive',
             'directed', 'WIRD_GEPRAEGT_VON', 0, 'Praegt einen Zustand oder Verlauf'),
            ('WIRD_GEPRAEGT_VON', 'influence', 'PRAEGT', 'asserted', 'positive',
             'directed', 'PRAEGT', 0, 'Wird durch einen Einfluss gepraegt'),
            ('BENOETIGT', 'dependency', 'BENOETIGT', 'necessary', 'positive',
             'directed', 'WIRD_BENOETIGT_VON', 0, 'Notwendige Voraussetzung'),
            ('HAENGT_AB_VON', 'dependency', 'HAENGT_AB_VON', 'asserted', 'positive',
             'directed', '', 0, 'Abhaengigkeit von einer Bedingung oder Groesse'),
            ('ERMOEGLICHT', 'dependency', 'ERMOEGLICHT', 'asserted', 'positive',
             'directed', '', 0, 'Ermoeglicht einen Vorgang'),
            ('BEDINGT', 'dependency', 'BEDINGT', 'asserted', 'positive',
             'directed', 'WIRD_BEDINGT_DURCH', 0, 'Ist Bedingung fuer einen Zusammenhang'),
            ('WIRD_BEDINGT_DURCH', 'dependency', 'BEDINGT', 'asserted', 'positive',
             'directed', 'BEDINGT', 0, 'Wird durch eine Bedingung bestimmt'),
            ('WIRD_EINGELAGERT_IN', 'transfer', 'WIRD_EINGELAGERT_IN', 'asserted', 'positive',
             'directed', '', 0, 'Wird in ein benanntes Material oder eine Struktur eingebracht'),
            ('TRAEGT_BEI_ZU', 'causal', 'TRAEGT_BEI_ZU', 'asserted', 'positive',
             'directed', '', 0, 'Leistet einen ausdruecklichen Beitrag zu einer Folge'),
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
            ('KLASSIFIZIERT', 'classification', 'KLASSIFIZIERT', 'asserted', 'positive',
             'directed', '', 0, 'Ordnet etwas nach ausdruecklichen Kriterien ein'),
            ('GIBT_AB', 'transfer', 'GIBT_AB', 'asserted', 'positive',
             'directed', 'NIMMT_AUF', 0, 'Abgabe eines Stoffes oder einer Energie'),
            ('NIMMT_AUF', 'transfer', 'NIMMT_AUF', 'asserted', 'positive',
             'directed', 'GIBT_AB', 0, 'Aufnahme eines Stoffes oder einer Energie'),
            ('SETZT_FREI', 'transfer', 'SETZT_FREI', 'asserted', 'positive',
             'directed', '', 0, 'Freisetzung eines Stoffes oder einer Energie'),
            ('STRAHLT_AUS', 'transfer', 'STRAHLT_AUS', 'asserted', 'positive',
             'directed', '', 0, 'Strahlt Energie, Licht oder andere Strahlung aus'),
            ('ABSORBIERT', 'transfer', 'ABSORBIERT', 'asserted', 'positive',
             'directed', '', 0, 'Absorbiert einen Stoff oder Strahlung'),
            ('STREUT', 'optical', 'STREUT', 'asserted', 'positive',
             'directed', 'WIRD_GESTREUT_DURCH', 0, 'Streut Licht oder andere Strahlung'),
            ('WIRD_GESTREUT_DURCH', 'optical', 'STREUT', 'asserted', 'positive',
             'directed', 'STREUT', 0, 'Wird durch ein Medium oder Objekt gestreut'),
            ('WANDELT_UM_IN', 'transformation', 'WANDELT_UM_IN', 'asserted', 'positive',
             'directed', '', 0, 'Umwandlung in ein Ergebnis'),
            ('DIENT_ZU', 'function', 'DIENT_ZU', 'asserted', 'positive',
             'directed', '', 0, 'Funktion oder Zweck'),
            ('DIENT_ALS', 'function', 'DIENT_ALS', 'asserted', 'positive',
             'directed', '', 0, 'Rolle oder Verwendung als etwas'),
            ('KANN_DIENEN_ALS', 'function', 'DIENT_ALS', 'possible', 'positive',
             'directed', '', 0, 'Moegliche Rolle oder Verwendung, keine behauptete Nutzung'),
            ('BESITZT', 'descriptive', 'BESITZT', 'asserted', 'positive',
             'directed', '', 0, 'Besitzt ein ausdruecklich genanntes Merkmal oder Objekt'),
            ('ENTSPRICHT', 'measurement', 'ENTSPRICHT', 'asserted', 'positive',
             'symmetric', '', 0, 'Belegte Entsprechung von Groessen, keine Begriffsidentitaet'),
            ('REGULIERT', 'control', 'REGULIERT', 'asserted', 'positive',
             'directed', '', 0, 'Reguliert eine ausdruecklich genannte Groesse'),
            ('BASIERT_AUF', 'dependency', 'BASIERT_AUF', 'asserted', 'positive',
             'directed', '', 0, 'Beruht auf einer ausdruecklichen Grundlage'),
            ('WIRD_VERWENDET_FUER', 'function', 'WIRD_VERWENDET_FUER', 'asserted',
             'positive', 'directed', '', 0, 'Verwendungszweck'),
            ('VERWENDET', 'function', 'VERWENDET', 'asserted', 'positive',
             'directed', '', 0, 'Verwendet ein Werkzeug, Material oder Verfahren'),
            ('ENTWICKELT', 'creation', 'ENTWICKELT', 'asserted', 'positive',
             'directed', 'WIRD_ENTWICKELT_VON', 0,
             'Entwickelt ein technisches oder gedankliches Ergebnis'),
            ('WIRD_ENTWICKELT_VON', 'creation', 'ENTWICKELT', 'asserted', 'positive',
             'directed', 'ENTWICKELT', 0, 'Wird von einem Entwickler entwickelt'),
            ('FUEHRT_AUS', 'processing', 'FUEHRT_AUS', 'asserted', 'positive',
             'directed', '', 0, 'Fuehrt einen Befehl, Vorgang oder eine Operation aus'),
            ('VERARBEITET', 'processing', 'VERARBEITET', 'asserted', 'positive',
             'directed', '', 0, 'Verarbeitet Daten, Signale oder Material'),
            ('SPEICHERT', 'storage', 'SPEICHERT', 'asserted', 'positive',
             'directed', '', 0, 'Speichert Daten oder andere Informationen'),
            ('STEUERT', 'control', 'STEUERT', 'asserted', 'positive',
             'directed', 'WIRD_GESTEUERT_VON', 0, 'Steuert einen Vorgang oder ein System'),
            ('WIRD_GESTEUERT_VON', 'control', 'STEUERT', 'asserted', 'positive',
             'directed', 'STEUERT', 0, 'Wird durch einen Akteur oder ein System gesteuert'),
            ('WIRD_GESTEUERT_DURCH', 'control', 'WIRD_GESTEUERT_DURCH', 'asserted',
             'positive', 'directed', '', 0, 'Wird durch ein Mittel oder Verfahren gesteuert'),
            ('KOMBINIERT', 'structural', 'KOMBINIERT', 'asserted', 'positive',
             'directed', '', 0, 'Kombiniert mehrere ausdruecklich genannte Bestandteile'),
            ('STELLT_DAR', 'descriptive', 'STELLT_DAR', 'asserted', 'positive',
             'directed', '', 0, 'Stellt einen Inhalt oder Sachverhalt dar'),
            ('WIRD_BEZEICHNET_ALS', 'descriptive', 'WIRD_BEZEICHNET_ALS', 'asserted',
             'positive', 'directed', '', 0, 'Wird mit einer ausdruecklichen Bezeichnung benannt'),
            ('MISST', 'measurement', 'MISST', 'asserted', 'positive',
             'directed', 'WIRD_GEMESSEN_MIT', 0, 'Messinstrument misst eine Groesse'),
            ('WIRD_GEMESSEN_MIT', 'measurement', 'MISST', 'asserted', 'positive',
             'directed', 'MISST', 0, 'Groesse wird mit einem Instrument gemessen'),
            ('ERFASST', 'measurement', 'ERFASST', 'asserted', 'positive',
             'directed', '', 0, 'Erfasst eine Beobachtung oder Messgroesse'),
            ('UNTERSUCHT', 'research', 'UNTERSUCHT', 'asserted', 'positive',
             'directed', '', 0, 'Untersucht einen Gegenstand fachlich'),
            ('BESCHREIBT', 'descriptive', 'BESCHREIBT', 'asserted', 'positive',
             'directed', '', 0, 'Beschreibt einen Gegenstand oder Zustand'),
            ('IST_ZUGEORDNET_ZU', 'classification', 'IST_ZUGEORDNET_ZU', 'asserted',
             'positive', 'directed', '', 0, 'Ist einer Kategorie oder einem Bereich zugeordnet'),
            ('KORRELIERT_MIT', 'association', 'KORRELIERT_MIT', 'asserted', 'positive',
             'symmetric', 'KORRELIERT_MIT', 0, 'Belegte Korrelation ohne Kausalitaet'),
            ('TRITT_AUF_IN', 'spatial', 'TRITT_AUF_IN', 'asserted', 'positive',
             'directed', '', 0, 'Tritt in einem Gebiet oder Kontext auf'),
            ('VERSTOESST_GEGEN', 'normative', 'VERSTOESST_GEGEN', 'asserted', 'positive',
             'directed', '', 0, 'Verletzt eine Regel oder Konvention'),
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
            ('DAUERT', 'temporal', 'DAUERT', 'asserted', 'positive',
             'directed', '', 0, 'Ausdruecklich genannte Dauer'),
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
             'Fachspezifische Beschreibung'),
            ('BETRAEGT', 'measurement', 'BETRAEGT', 'asserted', 'positive',
             'directed', '', 0, 'Besitzt einen ausdruecklich genannten Wert'),
            ('ERHOEHT_SICH_UM', 'change', 'ERHOEHT_SICH_UM', 'asserted', 'positive',
             'directed', '', 0, 'Erhoeht sich um einen ausdruecklich genannten Betrag'),
            ('VERAENDERT', 'change', 'VERAENDERT', 'asserted', 'positive',
             'directed', '', 0, 'Veraendert eine benannte Eigenschaft; Umfang und Bedingungen bleiben Aussageeigenschaften'),
            ('BILDET_ZENTRUM_VON', 'spatial', 'BILDET_ZENTRUM_VON', 'asserted',
             'positive', 'directed', '', 0, 'Bildet das Zentrum eines Systems'),
            ('LIEGT_OBERHALB_VON', 'spatial', 'LIEGT_OBERHALB_VON', 'asserted',
             'positive', 'directed', '', 0, 'Liegt raeumlich oberhalb von etwas'),
            ('ERREICHT', 'spatial', 'ERREICHT', 'asserted', 'positive',
             'directed', '', 0, 'Erreicht ein ausdruecklich genanntes Ziel'),
            ('ERSTRECKT_SICH_IN', 'spatial', 'ERSTRECKT_SICH_IN', 'asserted',
             'positive', 'directed', '', 0, 'Erstreckt sich in einen Bereich hinein'),
            ('DRINGT_EIN_IN', 'spatial', 'DRINGT_EIN_IN', 'asserted', 'positive',
             'directed', '', 0, 'Dringt in einen Bereich oder eine Struktur ein'),
            ('BEWEGT', 'spatial', 'BEWEGT', 'asserted', 'positive',
             'directed', '', 0, 'Versetzt ein benanntes Objekt physisch in Bewegung; keine emotionale Wirkung'),
            ('ZERLEGT', 'transformation', 'ZERLEGT', 'asserted', 'positive',
             'directed', '', 0, 'Zerlegt etwas in getrennte Bestandteile'),
            ('KANN_ZERLEGEN', 'transformation', 'ZERLEGT', 'possible', 'positive',
             'directed', '', 0, 'Kann etwas in getrennte Bestandteile zerlegen'),
            ('KANN_AUFNEHMEN', 'transfer', 'NIMMT_AUF', 'possible', 'positive',
             'directed', '', 0, 'Kann einen Stoff oder Energie aufnehmen'),
            ('KANN_ABGEBEN', 'transfer', 'GIBT_AB', 'possible', 'positive',
             'directed', '', 0, 'Kann einen Stoff oder Energie abgeben'),
            ('VOLLENDET', 'creation', 'VOLLENDET', 'asserted', 'positive',
             'directed', '', 0, 'Vollendet ein Werk oder Ergebnis'),
            ('DOMINIERT', 'influence', 'DOMINIERT', 'asserted', 'positive',
             'directed', '', 0, 'Dominiert einen ausdruecklich genannten Zusammenhang');
        )sql");

    if (!table_has_column(db_, "nodes", "normalized_name")) {
        execute(db_, "ALTER TABLE nodes ADD COLUMN normalized_name TEXT;");
    }
    if (!table_has_column(db_, "nodes", "resolution_key")) {
        execute(db_, "ALTER TABLE nodes ADD COLUMN resolution_key TEXT NOT NULL DEFAULT '';");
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

    std::vector<std::pair<NodeId, std::string>> resolution_keys;
    {
        Statement select(db_, R"sql(
            SELECT id, name, resolution_key FROM nodes;
        )sql");
        while (select.step_row()) {
            const std::string refreshed =
                normalize_resolution_key(text_column(select.get(), 1));
            if (refreshed != text_column(select.get(), 2)) {
                resolution_keys.emplace_back(
                    sqlite3_column_int64(select.get(), 0), refreshed);
            }
        }
    }
    for (const auto& entry : resolution_keys) {
        Statement update(db_, "UPDATE nodes SET resolution_key = ? WHERE id = ?;");
        update.bind(1, entry.second);
        update.bind(2, entry.first);
        update.step_done();
    }

    execute(db_, R"sql(
        CREATE INDEX IF NOT EXISTS idx_nodes_type_resolution_key
            ON nodes(type, resolution_key);
    )sql");

    try {
        execute(db_, R"sql(
            CREATE UNIQUE INDEX IF NOT EXISTS idx_nodes_type_normalized_name
                ON nodes(type, normalized_name);
        )sql");
    } catch (const std::runtime_error&) {
        throw std::runtime_error(
            "existing nodes contain duplicate type/name concepts after normalization");
    }

        ensure_application_relation_catalog(db_);
        if (!table_has_column(db_, "edges", "qualifiers")) {
            const auto edge_sequence = scalar_int64(db_,
                "SELECT COALESCE((SELECT seq FROM sqlite_sequence WHERE name='edges'), 0);");
            execute(db_, R"sql(
                CREATE TABLE edges_v2 (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    source_node_id INTEGER NOT NULL REFERENCES nodes(id) ON DELETE CASCADE,
                    target_node_id INTEGER NOT NULL REFERENCES nodes(id) ON DELETE CASCADE,
                    relation TEXT NOT NULL CHECK(length(trim(relation)) > 0),
                    weight REAL NOT NULL DEFAULT 1.0,
                    confidence REAL NOT NULL DEFAULT 1.0 CHECK(confidence >= 0 AND confidence <= 1),
                    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
                    last_access TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
                    access_count INTEGER NOT NULL DEFAULT 0 CHECK(access_count >= 0),
                    base_weight REAL NOT NULL DEFAULT 1.0,
                    base_confidence REAL NOT NULL DEFAULT 1.0 CHECK(base_confidence >= 0 AND base_confidence <= 1),
                    qualifiers TEXT NOT NULL DEFAULT '{}' CHECK(json_valid(qualifiers) AND json_type(qualifiers) = 'object'),
                    CHECK(source_node_id <> target_node_id),
                    UNIQUE(source_node_id, target_node_id, relation, qualifiers)
                );
                INSERT INTO edges_v2 SELECT id, source_node_id, target_node_id, relation,
                    weight, confidence, created_at, last_access, access_count, base_weight, base_confidence, '{}' FROM edges;
                DROP TABLE edges;
                ALTER TABLE edges_v2 RENAME TO edges;
                CREATE INDEX idx_edges_source_weight ON edges(source_node_id, weight DESC);
                CREATE INDEX idx_edges_target_weight ON edges(target_node_id, weight DESC);
            )sql");
            Statement sequence(db_, "UPDATE sqlite_sequence SET seq = max(seq, ?) WHERE name='edges';");
            sequence.bind(1, edge_sequence); sequence.step_done();
        }
        execute(db_, R"sql(
            INSERT OR IGNORE INTO schema_migrations(version, application_version)
            VALUES (1, '1.0');
            INSERT OR IGNORE INTO schema_migrations(version, application_version)
            VALUES (2, '1.4.29');
            PRAGMA user_version = 2;
        )sql");
        Statement foreign_keys(db_, "PRAGMA foreign_key_check;");
        if (foreign_keys.step_row()) { throw std::runtime_error("migration would leave broken foreign keys"); }
        execute(db_, "COMMIT;");
        execute(db_, "PRAGMA foreign_keys = ON;");
    } catch (...) {
        sqlite3_exec(db_, "ROLLBACK;", nullptr, nullptr, nullptr);
        sqlite3_exec(db_, "PRAGMA foreign_keys = ON;", nullptr, nullptr, nullptr);
        throw;
    }
}

Node Database::create_node(const std::string& type, const std::string& name) {
    const std::string stored_type = require_trimmed(type, "type");
    require_trimmed(name, "name");
    const std::string& display_name = name;
    const std::string normalized_name = normalize_name(display_name);
    const std::string resolution_key = normalize_resolution_key(display_name);

    Statement existing(db_, R"sql(
        SELECT id, type, name, normalized_name
        FROM nodes WHERE type = ? AND normalized_name = ?;
    )sql");
    existing.bind(1, stored_type);
    existing.bind(2, normalized_name);
    if (existing.step_row()) {
        throw std::invalid_argument("node already exists; use node get-or-create");
    }

    const auto resolved = resolve_nodes(display_name, stored_type);
    if (!resolved.empty()) {
        throw std::invalid_argument(
            "name resolves to an existing node or alias; use node resolve");
    }

    Statement insert(db_, R"sql(
        INSERT INTO nodes(type, name, normalized_name, resolution_key)
        VALUES (?, ?, ?, ?);
    )sql");
    insert.bind(1, stored_type);
    insert.bind(2, display_name);
    insert.bind(3, normalized_name);
    insert.bind(4, resolution_key);
    insert.step_done();
    return Node{sqlite3_last_insert_rowid(db_), stored_type, display_name, normalized_name};
}

Node Database::get_or_create_node(const std::string& type, const std::string& name) {
    const std::string stored_type = require_trimmed(type, "type");
    require_trimmed(name, "name");
    const std::string& display_name = name;
    const std::string normalized_name = normalize_name(display_name);
    const std::string resolution_key = normalize_resolution_key(display_name);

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

    const auto resolved = resolve_nodes(display_name, stored_type);
    if (resolved.size() == 1) {
        return resolved.front().node;
    }
    if (resolved.size() > 1) {
        throw std::invalid_argument(
            "name resolves ambiguously; use node resolve and choose a node explicitly");
    }

    Statement insert(db_, R"sql(
        INSERT INTO nodes(type, name, normalized_name, resolution_key) VALUES (?, ?, ?, ?)
        ON CONFLICT(type, normalized_name) DO NOTHING;
    )sql");
    insert.bind(1, stored_type);
    insert.bind(2, display_name);
    insert.bind(3, normalized_name);
    insert.bind(4, resolution_key);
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

NodeAlias Database::add_node_alias(NodeId node_id,
                                   const std::string& alias,
                                   const std::string& kind) {
    const Node node = select_node(db_, node_id);
    const std::string stored_alias = require_trimmed(alias, "alias");
    const std::string stored_kind = require_trimmed(kind, "alias kind");
    const std::string normalized_alias = normalize_resolution_key(stored_alias);
    if (normalized_alias == normalize_resolution_key(node.name)) {
        throw std::invalid_argument("alias already resolves through the canonical name");
    }

    Statement insert(db_, R"sql(
        INSERT INTO node_aliases(node_id, alias, normalized_alias, kind)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(node_id, normalized_alias) DO NOTHING;
    )sql");
    insert.bind(1, node_id);
    insert.bind(2, stored_alias);
    insert.bind(3, normalized_alias);
    insert.bind(4, stored_kind);
    insert.step_done();

    Statement select(db_, R"sql(
        SELECT id, node_id, alias, normalized_alias, kind, created_at
        FROM node_aliases WHERE node_id = ? AND normalized_alias = ?;
    )sql");
    select.bind(1, node_id);
    select.bind(2, normalized_alias);
    if (!select.step_row()) {
        throw std::runtime_error("node alias could not be read after insertion");
    }
    return read_node_alias(select.get(), 0);
}

std::vector<NodeAlias> Database::list_node_aliases(NodeId node_id) const {
    select_node(db_, node_id);
    Statement select(db_, R"sql(
        SELECT id, node_id, alias, normalized_alias, kind, created_at
        FROM node_aliases WHERE node_id = ? ORDER BY kind, normalized_alias, id;
    )sql");
    select.bind(1, node_id);
    std::vector<NodeAlias> aliases;
    while (select.step_row()) {
        aliases.push_back(read_node_alias(select.get(), 0));
    }
    return aliases;
}

std::vector<NodeResolution> Database::resolve_nodes(
    const std::string& name,
    const std::optional<std::string>& type) const {
    require_trimmed(name, "name");
    const std::string key = normalize_resolution_key(name);
    const std::optional<std::string> stored_type =
        type ? std::optional<std::string>(require_trimmed(*type, "type")) : std::nullopt;

    std::vector<NodeResolution> results;
    std::unordered_set<NodeId> seen;
    const auto append_canonical = [&](Statement& select) {
        while (select.step_row()) {
            Node node = read_node(select.get(), 0);
            if (seen.insert(node.id).second) {
                const bool exact = normalize_name(name) == node.normalized_name;
                results.push_back(NodeResolution{
                    std::move(node), exact ? "canonical" : "normalized", name, {}});
            }
        }
    };

    if (stored_type) {
        Statement select(db_, R"sql(
            SELECT id, type, name, normalized_name FROM nodes
            WHERE type = ? AND resolution_key = ? ORDER BY id;
        )sql");
        select.bind(1, *stored_type);
        select.bind(2, key);
        append_canonical(select);
    } else {
        Statement select(db_, R"sql(
            SELECT id, type, name, normalized_name FROM nodes
            WHERE resolution_key = ? ORDER BY type, id;
        )sql");
        select.bind(1, key);
        append_canonical(select);
    }

    const auto append_aliases = [&](Statement& select) {
        while (select.step_row()) {
            Node node = read_node(select.get(), 0);
            const std::string matched_alias = text_column(select.get(), 4);
            const std::string alias_kind = text_column(select.get(), 5);
            if (seen.insert(node.id).second) {
                results.push_back(NodeResolution{
                    std::move(node), "alias", matched_alias, alias_kind});
            }
        }
    };

    if (stored_type) {
        Statement select(db_, R"sql(
            SELECT node.id, node.type, node.name, node.normalized_name,
                   alias.alias, alias.kind
            FROM node_aliases alias
            JOIN nodes node ON node.id = alias.node_id
            WHERE node.type = ? AND alias.normalized_alias = ?
            ORDER BY node.id;
        )sql");
        select.bind(1, *stored_type);
        select.bind(2, key);
        append_aliases(select);
    } else {
        Statement select(db_, R"sql(
            SELECT node.id, node.type, node.name, node.normalized_name,
                   alias.alias, alias.kind
            FROM node_aliases alias
            JOIN nodes node ON node.id = alias.node_id
            WHERE alias.normalized_alias = ?
            ORDER BY node.type, node.id;
        )sql");
        select.bind(1, key);
        append_aliases(select);
    }
    return results;
}

NodeMergePlan Database::merge_nodes(NodeId source_node_id,
                                    NodeId target_node_id,
                                    bool commit,
                                    bool allow_cross_type) {
    if (source_node_id == target_node_id) {
        throw std::invalid_argument("source and target node must differ");
    }
    const Node source = select_node(db_, source_node_id);
    const Node target = select_node(db_, target_node_id);

    std::vector<Edge> incident;
    {
        Statement select(db_, R"sql(
            SELECT id, source_node_id, target_node_id, relation, weight, confidence,
                   created_at, last_access, access_count, base_weight, base_confidence, qualifiers
            FROM edges WHERE source_node_id = ? OR target_node_id = ? ORDER BY id;
        )sql");
        select.bind(1, source_node_id);
        select.bind(2, source_node_id);
        while (select.step_row()) {
            incident.push_back(read_edge(select.get(), 0));
        }
    }

    std::int64_t duplicate_edges = 0;
    std::int64_t self_links = 0;
    std::int64_t evidence_conflicts = 0;
    for (const Edge& edge : incident) {
        const NodeId new_source =
            edge.source_node_id == source_node_id ? target_node_id : edge.source_node_id;
        const NodeId new_target =
            edge.target_node_id == source_node_id ? target_node_id : edge.target_node_id;
        if (new_source == new_target) {
            ++self_links;
            continue;
        }
        Statement existing(db_, R"sql(
            SELECT id FROM edges
            WHERE source_node_id = ? AND target_node_id = ? AND relation = ? AND id <> ? AND qualifiers = ?;
        )sql");
        existing.bind(1, new_source);
        existing.bind(2, new_target);
        existing.bind(3, edge.relation);
        existing.bind(4, edge.id);
        existing.bind(5, edge.qualifiers);
        if (!existing.step_row()) {
            continue;
        }
        ++duplicate_edges;
        const EdgeId existing_id = sqlite3_column_int64(existing.get(), 0);
        Statement conflicts(db_, R"sql(
            SELECT COUNT(*)
            FROM edge_evidence old_evidence
            JOIN edge_evidence kept_evidence
              ON kept_evidence.information_item_id = old_evidence.information_item_id
            WHERE old_evidence.edge_id = ? AND kept_evidence.edge_id = ?
              AND (old_evidence.stance <> kept_evidence.stance OR
                   abs(old_evidence.extraction_confidence -
                       kept_evidence.extraction_confidence) > 0.000000000001);
        )sql");
        conflicts.bind(1, edge.id);
        conflicts.bind(2, existing_id);
        if (conflicts.step_row()) {
            evidence_conflicts += sqlite3_column_int64(conflicts.get(), 0);
        }
    }

    const bool cross_type = source.type != target.type;
    const bool exact_cross_type_name =
        normalize_resolution_key(source.name) == normalize_resolution_key(target.name);
    NodeMergePlan plan{source,
                       target,
                       static_cast<std::int64_t>(incident.size()),
                       duplicate_edges,
                       self_links,
                       evidence_conflicts,
                       cross_type,
                       allow_cross_type,
                       true,
                       false,
                       {}};
    if (cross_type && !allow_cross_type) {
        plan.can_commit = false;
        plan.reason =
            "node types differ; inspect the duplicate and pass --allow-cross-type explicitly";
    } else if (cross_type && !exact_cross_type_name) {
        plan.can_commit = false;
        plan.reason =
            "cross-type merge requires identical normalized canonical names";
    } else if (self_links != 0) {
        plan.can_commit = false;
        plan.reason = "merge would turn an explicit relation into a self-link";
    } else if (evidence_conflicts != 0) {
        plan.can_commit = false;
        plan.reason = "duplicate edges contain conflicting evidence from one item";
    }
    if (!commit) {
        return plan;
    }
    if (!plan.can_commit) {
        throw std::invalid_argument(plan.reason);
    }

    execute(db_, "BEGIN IMMEDIATE;");
    try {
        const std::string source_alias_key = normalize_resolution_key(source.name);
        if (source_alias_key != normalize_resolution_key(target.name)) {
            Statement alias(db_, R"sql(
                INSERT OR IGNORE INTO node_aliases(node_id, alias, normalized_alias, kind)
                VALUES (?, ?, ?, 'merged-name');
            )sql");
            alias.bind(1, target_node_id);
            alias.bind(2, source.name);
            alias.bind(3, source_alias_key);
            alias.step_done();
        }
        {
            Statement aliases(db_, R"sql(
                INSERT OR IGNORE INTO node_aliases(node_id, alias, normalized_alias, kind)
                SELECT ?, alias, normalized_alias, kind
                FROM node_aliases WHERE node_id = ?;
            )sql");
            aliases.bind(1, target_node_id);
            aliases.bind(2, source_node_id);
            aliases.step_done();
        }

        std::unordered_set<EdgeId> recompute;
        for (const Edge& edge : incident) {
            const NodeId new_source = edge.source_node_id == source_node_id
                                          ? target_node_id
                                          : edge.source_node_id;
            const NodeId new_target = edge.target_node_id == source_node_id
                                          ? target_node_id
                                          : edge.target_node_id;
            Statement existing(db_, R"sql(
                SELECT id FROM edges
                WHERE source_node_id = ? AND target_node_id = ? AND relation = ?
                  AND id <> ? AND qualifiers = ?;
            )sql");
            existing.bind(1, new_source);
            existing.bind(2, new_target);
            existing.bind(3, edge.relation);
            existing.bind(4, edge.id);
        existing.bind(5, edge.qualifiers);
            if (existing.step_row()) {
                const EdgeId kept_id = sqlite3_column_int64(existing.get(), 0);
                Statement combine(db_, R"sql(
                    UPDATE edges
                    SET base_weight = max(base_weight, ?),
                        base_confidence = max(base_confidence, ?),
                        access_count = access_count + ?,
                        last_access = max(last_access, ?)
                    WHERE id = ?;
                )sql");
                combine.bind(1, edge.base_weight);
                combine.bind(2, edge.base_confidence);
                combine.bind(3, edge.access_count);
                combine.bind(4, edge.last_access);
                combine.bind(5, kept_id);
                combine.step_done();

                Statement move_evidence(db_, R"sql(
                    INSERT OR IGNORE INTO edge_evidence(
                        edge_id, information_item_id, stance,
                        extraction_confidence, created_at)
                    SELECT ?, information_item_id, stance,
                           extraction_confidence, created_at
                    FROM edge_evidence WHERE edge_id = ?;
                )sql");
                move_evidence.bind(1, kept_id);
                move_evidence.bind(2, edge.id);
                move_evidence.step_done();

                Statement remove(db_, "DELETE FROM edges WHERE id = ?;");
                remove.bind(1, edge.id);
                remove.step_done();
                recompute.insert(kept_id);
            } else {
                Statement update(db_, R"sql(
                    UPDATE edges SET source_node_id = ?, target_node_id = ? WHERE id = ?;
                )sql");
                update.bind(1, new_source);
                update.bind(2, new_target);
                update.bind(3, edge.id);
                update.step_done();
            }
        }

        Statement remove_source(db_, "DELETE FROM nodes WHERE id = ?;");
        remove_source.bind(1, source_node_id);
        remove_source.step_done();
        for (const EdgeId edge_id : recompute) {
            recompute_edge(edge_id);
        }
        execute(db_, "COMMIT;");
    } catch (...) {
        try {
            execute(db_, "ROLLBACK;");
        } catch (...) {
        }
        throw;
    }
    plan.committed = true;
    return plan;
}

std::vector<NodeDuplicateGroup> Database::audit_node_duplicates() const {
    Statement select(db_, R"sql(
        SELECT resolution_key, id, type, name, normalized_name
        FROM nodes
        WHERE resolution_key IN (
            SELECT resolution_key
            FROM nodes
            GROUP BY resolution_key
            HAVING COUNT(DISTINCT type) > 1
        )
        ORDER BY resolution_key, type, id;
    )sql");

    std::vector<NodeDuplicateGroup> groups;
    while (select.step_row()) {
        const std::string resolution_key = text_column(select.get(), 0);
        if (groups.empty() || groups.back().resolution_key != resolution_key) {
            groups.push_back(NodeDuplicateGroup{resolution_key, {}});
        }
        groups.back().nodes.push_back(read_node(select.get(), 1));
    }
    return groups;
}

std::vector<NodeRepairPlan> Database::audit_node_repairs() {
    Statement select(db_, R"sql(
        SELECT id, type, name, normalized_name FROM nodes ORDER BY id;
    )sql");
    std::vector<NodeRepairPlan> plans;
    while (select.step_row()) {
        const Node node = read_node(select.get(), 0);
        if (repair_common_mojibake(node.name) != node.name) {
            plans.push_back(repair_node(node.id, false));
        }
    }
    return plans;
}

NodeRepairPlan Database::repair_node(NodeId node_id, bool commit) {
    const Node node = select_node(db_, node_id);
    const std::string proposed_name = repair_common_mojibake(node.name);
    if (proposed_name == node.name) {
        return NodeRepairPlan{
            node, proposed_name, "none", std::nullopt, false, false,
            "no supported encoding repair was detected"};
    }

    const auto resolutions = resolve_nodes(proposed_name, node.type);
    std::vector<Node> targets;
    for (const auto& resolution : resolutions) {
        if (resolution.node.id != node.id) {
            targets.push_back(resolution.node);
        }
    }
    if (targets.size() > 1) {
        return NodeRepairPlan{
            node, proposed_name, "merge", std::nullopt, false, false,
            "corrected name is ambiguous; resolve the target node explicitly"};
    }
    if (targets.size() == 1) {
        const Node& target = targets.front();
        NodeMergePlan merge = merge_nodes(node.id, target.id, false);
        NodeRepairPlan plan{node,
                            proposed_name,
                            "merge",
                            target,
                            merge.can_commit,
                            false,
                            merge.reason};
        if (commit) {
            merge_nodes(node.id, target.id, true);
            plan.committed = true;
        }
        return plan;
    }

    NodeRepairPlan plan{node, proposed_name, "rename", std::nullopt, true, false, {}};
    if (!commit) {
        return plan;
    }

    execute(db_, "BEGIN IMMEDIATE;");
    try {
        const std::string original_key = normalize_resolution_key(node.name);
        const std::string proposed_key = normalize_resolution_key(proposed_name);
        if (ensure_utf8_impl(node.name) == node.name && original_key != proposed_key) {
            Statement alias(db_, R"sql(
                INSERT OR IGNORE INTO node_aliases(node_id, alias, normalized_alias, kind)
                VALUES (?, ?, ?, 'encoding');
            )sql");
            alias.bind(1, node.id);
            alias.bind(2, node.name);
            alias.bind(3, original_key);
            alias.step_done();
        }

        Statement update(db_, R"sql(
            UPDATE nodes
            SET name = ?, normalized_name = ?, resolution_key = ?
            WHERE id = ?;
        )sql");
        update.bind(1, proposed_name);
        update.bind(2, normalize_name(proposed_name));
        update.bind(3, proposed_key);
        update.bind(4, node.id);
        update.step_done();
        execute(db_, "COMMIT;");
    } catch (...) {
        try {
            execute(db_, "ROLLBACK;");
        } catch (...) {
        }
        throw;
    }
    plan.committed = true;
    return plan;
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

RelationDefinition Database::add_relation_definition(const RelationDefinition& definition) {
    const std::string name = relation_lookup_key(require_trimmed(definition.name, "name"));
    if (name.size() > 40 ||
        std::count(name.begin(), name.end(), '_') > 2 ||
        std::any_of(name.begin(), name.end(), [](unsigned char value) {
            return std::isdigit(value) != 0;
        })) {
        throw std::invalid_argument(
            "relation name must contain at most three semantic words, 40 characters, and no digits");
    }
    if (find_relation_definition(name)) {
        throw std::invalid_argument("relation already exists in the catalog");
    }

    const std::string family = normalize_name(require_trimmed(definition.family, "family"));
    const std::string base_relation =
        relation_lookup_key(require_trimmed(definition.base_relation, "base-relation"));
    const std::string modality =
        normalize_name(require_trimmed(definition.modality, "modality"));
    const std::string polarity =
        normalize_name(require_trimmed(definition.polarity, "polarity"));
    const std::string directionality =
        normalize_name(require_trimmed(definition.directionality, "directionality"));
    const std::string inverse_relation = definition.inverse_relation.empty()
                                             ? std::string{}
                                             : relation_lookup_key(definition.inverse_relation);
    const std::string description = require_trimmed(definition.description, "description");
    if (description.size() < 12 || description.find_first_of(" \t") == std::string::npos) {
        throw std::invalid_argument(
            "relation description must contain at least 12 characters and two words");
    }
    if (polarity == "negative") {
        if (base_relation == name) {
            throw std::invalid_argument(
                "a negative relation requires an existing positive base relation");
        }
        const auto base_definition = find_relation_definition(base_relation);
        if (!base_definition || base_definition->polarity != "positive") {
            throw std::invalid_argument(
                "a negative relation must reference an existing positive base relation");
        }
    }

    Statement insert(db_, R"sql(
        INSERT INTO relation_definitions
            (name, family, base_relation, modality, polarity, directionality,
             inverse_relation, transitive, description)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
    )sql");
    insert.bind(1, name);
    insert.bind(2, family);
    insert.bind(3, base_relation);
    insert.bind(4, modality);
    insert.bind(5, polarity);
    insert.bind(6, directionality);
    insert.bind(7, inverse_relation);
    insert.bind(8, static_cast<std::int64_t>(definition.transitive ? 1 : 0));
    insert.bind(9, description);
    insert.step_done();
    return *find_relation_definition(name);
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
                                    double extraction_confidence,
                                    const std::string& qualifiers) {
    const std::string stored_relation = canonicalize_relation(relation);
    const std::string stored_qualifiers = normalized_qualifiers(db_, qualifiers, stored_relation);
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

    const bool owns_transaction = sqlite3_get_autocommit(db_) != 0;
    if (owns_transaction) {
        execute(db_, "BEGIN IMMEDIATE;");
    }
    try {
        EdgeId edge_id = 0;
        {
            Statement existing_edge(db_, R"sql(
                SELECT id FROM edges
                WHERE source_node_id = ? AND target_node_id = ? AND relation = ? AND qualifiers = ?;
            )sql");
            existing_edge.bind(1, source_node_id);
            existing_edge.bind(2, target_node_id);
            existing_edge.bind(3, stored_relation);
            existing_edge.bind(4, stored_qualifiers);
            if (existing_edge.step_row()) {
                edge_id = sqlite3_column_int64(existing_edge.get(), 0);
            }
        }
        if (edge_id == 0) {
            Statement insert_edge(db_, R"sql(
                INSERT INTO edges(
                    source_node_id, target_node_id, relation, weight, confidence,
                    base_weight, base_confidence, qualifiers
                ) VALUES (?, ?, ?, 0.0, 0.5, 0.0, 0.5, ?);
            )sql");
            insert_edge.bind(1, source_node_id);
            insert_edge.bind(2, target_node_id);
            insert_edge.bind(3, stored_relation);
            insert_edge.bind(4, stored_qualifiers);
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
            select.bind(1, static_cast<std::int64_t>(sqlite3_last_insert_rowid(db_)));
            if (!select.step_row()) {
                throw std::runtime_error("created evidence could not be read");
            }
            evidence = read_evidence(select.get(), 0);
        }

        const Edge edge = recompute_edge(edge_id);
        const EvidenceSummary summary = evidence_summary(edge_id);
        if (owns_transaction) {
            execute(db_, "COMMIT;");
        }
        return ObservationResult{edge, evidence, summary};
    } catch (...) {
        if (owns_transaction) {
            sqlite3_exec(db_, "ROLLBACK;", nullptr, nullptr, nullptr);
        }
        throw;
    }
}

LearnBatchReport Database::learn_batch(const LearnBatchRequest& request, bool commit) {
    if (request.claims.empty()) {
        throw std::invalid_argument("learn batch requires at least one claim");
    }
    if (request.claims.size() > 500) {
        throw std::invalid_argument("learn batch accepts at most 500 claims");
    }
    if (!std::isfinite(request.source_reliability) || request.source_reliability < 0.0 ||
        request.source_reliability > 1.0) {
        throw std::invalid_argument("source reliability must be between 0 and 1");
    }

    execute(db_, "BEGIN IMMEDIATE;");
    try {
        const std::int64_t nodes_before = scalar_int64(db_, "SELECT COUNT(*) FROM nodes;");
        const std::int64_t edges_before = scalar_int64(db_, "SELECT COUNT(*) FROM edges;");
        const std::int64_t evidence_before =
            scalar_int64(db_, "SELECT COUNT(*) FROM edge_evidence;");
        const std::int64_t sources_before =
            scalar_int64(db_, "SELECT COUNT(*) FROM information_sources;");
        const std::int64_t items_before =
            scalar_int64(db_, "SELECT COUNT(*) FROM information_items;");

        const InformationSource source = get_or_create_source(
            request.source_kind, request.source_locator, request.source_name,
            request.independence_key, request.source_reliability);
        const InformationItem item = get_or_create_information_item(
            source.id, request.external_ref, request.content_hash);

        std::vector<LearnClaimResult> results;
        results.reserve(request.claims.size());
        std::int64_t strengthened = 0;
        std::int64_t weakened = 0;
        std::int64_t unchanged = 0;

        const auto get_or_create_learning_node = [&](const std::string& type,
                                                     const std::string& name) {
            const std::string stored_type = require_trimmed(type, "type");
            if (stored_type != "concept") {
                return get_or_create_node(stored_type, name);
            }

            if (const auto existing = find_node(stored_type, name)) {
                return *existing;
            }

            const auto resolutions = resolve_nodes(name);
            std::vector<Node> canonical_nodes;
            std::unordered_set<NodeId> seen;
            for (const auto& resolution : resolutions) {
                if (resolution.match_kind != "alias" &&
                    seen.insert(resolution.node.id).second) {
                    canonical_nodes.push_back(resolution.node);
                }
            }
            if (canonical_nodes.size() == 1) {
                return canonical_nodes.front();
            }
            if (canonical_nodes.size() > 1) {
                throw std::invalid_argument(
                    "generic concept name resolves to multiple exact nodes across types; "
                    "choose a specific type or inspect node duplicate list");
            }
            return get_or_create_node(stored_type, name);
        };

        for (const LearnClaim& claim : request.claims) {
            const Node subject =
                get_or_create_learning_node(claim.subject_type, claim.subject_name);
            const Node object =
                get_or_create_learning_node(claim.object_type, claim.object_name);
            const std::string relation = canonicalize_relation(claim.relation);
            const std::string qualifiers = normalized_qualifiers(db_, claim.qualifiers, relation);

            std::optional<Edge> previous_edge;
            {
                Statement existing_edge(db_, R"sql(
                    SELECT id FROM edges
                    WHERE source_node_id = ? AND target_node_id = ? AND relation = ? AND qualifiers = ?;
                )sql");
                existing_edge.bind(1, subject.id);
                existing_edge.bind(2, object.id);
                existing_edge.bind(3, relation);
                existing_edge.bind(4, qualifiers);
                if (existing_edge.step_row()) {
                    previous_edge =
                        select_edge(db_, sqlite3_column_int64(existing_edge.get(), 0));
                }
            }

            bool evidence_existed = false;
            if (previous_edge) {
                Statement existing_evidence(db_, R"sql(
                    SELECT 1 FROM edge_evidence
                    WHERE edge_id = ? AND information_item_id = ?;
                )sql");
                existing_evidence.bind(1, previous_edge->id);
                existing_evidence.bind(2, item.id);
                evidence_existed = existing_evidence.step_row();
            }

            const ObservationResult observation = observe(
                item.id, subject.id, object.id, relation, claim.stance,
                claim.extraction_confidence, qualifiers);
            std::string change = "new";
            const double previous_weight = previous_edge ? previous_edge->weight : 0.0;
            const double previous_confidence = previous_edge ? previous_edge->confidence : 0.0;
            if (previous_edge) {
                if (evidence_existed ||
                    std::abs(observation.edge.confidence - previous_edge->confidence) <= 1e-12) {
                    change = "unchanged";
                    ++unchanged;
                } else if (observation.edge.confidence > previous_edge->confidence) {
                    change = "strengthened";
                    ++strengthened;
                } else {
                    change = "weakened";
                    ++weakened;
                }
            }
            results.push_back(LearnClaimResult{subject, object, observation, change,
                                               previous_weight, previous_confidence});
        }

        const std::int64_t nodes_after = scalar_int64(db_, "SELECT COUNT(*) FROM nodes;");
        const std::int64_t edges_after = scalar_int64(db_, "SELECT COUNT(*) FROM edges;");
        const std::int64_t evidence_after =
            scalar_int64(db_, "SELECT COUNT(*) FROM edge_evidence;");
        const std::int64_t sources_after =
            scalar_int64(db_, "SELECT COUNT(*) FROM information_sources;");
        const std::int64_t items_after =
            scalar_int64(db_, "SELECT COUNT(*) FROM information_items;");

        LearnBatchReport report{
            source,
            item,
            commit,
            sources_after > sources_before,
            items_after > items_before,
            nodes_after - nodes_before,
            edges_after - edges_before,
            evidence_after - evidence_before,
            strengthened,
            weakened,
            unchanged,
            std::move(results),
        };
        execute(db_, commit ? "COMMIT;" : "ROLLBACK;");
        return report;
    } catch (...) {
        sqlite3_exec(db_, "ROLLBACK;", nullptr, nullptr, nullptr);
        throw;
    }
}

LearnRollbackReport Database::rollback_learning_item(
    InformationItemId information_item_id,
    SourceId expected_source_id,
    std::int64_t expected_evidence,
    std::int64_t expected_new_edges,
    std::int64_t expected_new_nodes,
    bool remove_source_if_unused,
    const std::vector<std::string>& removable_relations,
    bool commit) {
    if (expected_source_id <= 0 || expected_evidence < 0 || expected_new_edges < 0 ||
        expected_new_nodes < 0) {
        throw std::invalid_argument("rollback expectations must be non-negative");
    }

    execute(db_, "BEGIN IMMEDIATE;");
    try {
        SourceId source_id = 0;
        {
            Statement item(db_, "SELECT source_id FROM information_items WHERE id = ?;");
            item.bind(1, information_item_id);
            if (!item.step_row()) {
                throw std::invalid_argument("information item does not exist");
            }
            source_id = sqlite3_column_int64(item.get(), 0);
        }
        if (source_id != expected_source_id) {
            throw std::invalid_argument("information item belongs to a different source");
        }

        struct AffectedEdge {
            EdgeId id;
            NodeId source_node_id;
            NodeId target_node_id;
            bool created_by_learning;
        };
        std::vector<AffectedEdge> affected_edges;
        std::unordered_set<NodeId> candidate_nodes;
        std::int64_t evidence_count = 0;
        std::int64_t inferred_new_edges = 0;
        {
            Statement select(db_, R"sql(
                SELECT e.id, e.source_node_id, e.target_node_id,
                       e.base_weight, e.base_confidence, COUNT(all_evidence.id)
                FROM edges e
                JOIN edge_evidence selected
                  ON selected.edge_id = e.id AND selected.information_item_id = ?
                LEFT JOIN edge_evidence all_evidence ON all_evidence.edge_id = e.id
                GROUP BY e.id, e.source_node_id, e.target_node_id,
                         e.base_weight, e.base_confidence, e.qualifiers
                ORDER BY e.id;
            )sql");
            select.bind(1, information_item_id);
            while (select.step_row()) {
                const auto total_evidence = sqlite3_column_int64(select.get(), 5);
                const bool created_by_learning =
                    total_evidence == 1 &&
                    std::abs(sqlite3_column_double(select.get(), 3)) <= 1e-12 &&
                    std::abs(sqlite3_column_double(select.get(), 4) - 0.5) <= 1e-12;
                const AffectedEdge edge{
                    sqlite3_column_int64(select.get(), 0),
                    sqlite3_column_int64(select.get(), 1),
                    sqlite3_column_int64(select.get(), 2),
                    created_by_learning,
                };
                affected_edges.push_back(edge);
                ++evidence_count;
                if (created_by_learning) {
                    ++inferred_new_edges;
                    candidate_nodes.insert(edge.source_node_id);
                    candidate_nodes.insert(edge.target_node_id);
                }
            }
        }
        if (evidence_count != expected_evidence) {
            throw std::invalid_argument(
                "rollback stopped: evidence count no longer matches the learning report");
        }
        if (inferred_new_edges != expected_new_edges) {
            throw std::invalid_argument(
                "rollback stopped: new-edge count no longer matches the learning report");
        }

        {
            Statement remove_item(db_, "DELETE FROM information_items WHERE id = ?;");
            remove_item.bind(1, information_item_id);
            remove_item.step_done();
            if (sqlite3_changes(db_) != 1) {
                throw std::runtime_error("learning item could not be removed");
            }
        }

        std::int64_t removed_edges = 0;
        std::int64_t recomputed_edges = 0;
        for (const auto& edge : affected_edges) {
            if (edge.created_by_learning) {
                Statement remove_edge(db_, "DELETE FROM edges WHERE id = ?;");
                remove_edge.bind(1, edge.id);
                remove_edge.step_done();
                removed_edges += sqlite3_changes(db_);
            } else {
                recompute_edge(edge.id);
                ++recomputed_edges;
            }
        }

        std::int64_t removed_nodes = 0;
        for (const NodeId node_id : candidate_nodes) {
            Statement remove_node(db_, R"sql(
                DELETE FROM nodes
                WHERE id = ?
                  AND NOT EXISTS (
                      SELECT 1 FROM edges
                      WHERE source_node_id = ? OR target_node_id = ?
                  )
                  AND NOT EXISTS (
                      SELECT 1 FROM node_aliases WHERE node_id = ?
                  );
            )sql");
            remove_node.bind(1, node_id);
            remove_node.bind(2, node_id);
            remove_node.bind(3, node_id);
            remove_node.bind(4, node_id);
            remove_node.step_done();
            removed_nodes += sqlite3_changes(db_);
        }
        if (removed_nodes != expected_new_nodes) {
            throw std::invalid_argument(
                "rollback stopped: removable-node count no longer matches the learning report");
        }

        bool source_removed = false;
        if (remove_source_if_unused) {
            Statement remove_source(db_, R"sql(
                DELETE FROM information_sources
                WHERE id = ?
                  AND NOT EXISTS (
                      SELECT 1 FROM information_items WHERE source_id = ?
                  );
            )sql");
            remove_source.bind(1, source_id);
            remove_source.bind(2, source_id);
            remove_source.step_done();
            source_removed = sqlite3_changes(db_) == 1;
            if (!source_removed) {
                throw std::invalid_argument(
                    "rollback stopped: source is still used by another information item");
            }
        }

        std::vector<std::string> relations_removed;
        std::vector<std::string> relations_retained;
        std::unordered_set<std::string> seen_relations;
        for (const std::string& relation_value : removable_relations) {
            const std::string relation = canonicalize_relation(relation_value);
            if (!seen_relations.insert(relation).second) {
                continue;
            }
            const bool built_in = std::any_of(
                relation_aliases().begin(), relation_aliases().end(),
                [&](const auto& alias) { return alias.second == relation; });
            if (built_in) {
                relations_retained.push_back(relation);
                continue;
            }
            bool removable = false;
            {
                Statement definition(db_, R"sql(
                    SELECT 1
                    FROM relation_definitions definition
                    WHERE definition.name = ?
                      AND NOT EXISTS (
                          SELECT 1 FROM edges WHERE relation = definition.name
                      )
                      AND NOT EXISTS (
                          SELECT 1 FROM relation_definitions other
                          WHERE other.name <> definition.name
                            AND (other.base_relation = definition.name OR
                                 other.inverse_relation = definition.name)
                      );
                )sql");
                definition.bind(1, relation);
                removable = definition.step_row();
            }
            if (removable) {
                Statement remove_relation(
                    db_, "DELETE FROM relation_definitions WHERE name = ?;");
                remove_relation.bind(1, relation);
                remove_relation.step_done();
                relations_removed.push_back(relation);
            } else {
                relations_retained.push_back(relation);
            }
        }

        LearnRollbackReport report{
            information_item_id,
            source_id,
            true,
            commit,
            evidence_count,
            removed_edges,
            recomputed_edges,
            removed_nodes,
            source_removed,
            std::move(relations_removed),
            std::move(relations_retained),
            commit ? "learning item rolled back atomically"
                   : "rollback validated; no changes written",
        };
        execute(db_, commit ? "COMMIT;" : "ROLLBACK;");
        return report;
    } catch (...) {
        sqlite3_exec(db_, "ROLLBACK;", nullptr, nullptr, nullptr);
        throw;
    }
}

std::vector<RecallResult> Database::recall(NodeId node_id,
                                           int max_depth,
                                           std::size_t limit,
                                           double min_score,
                                           const TraversalObserver& observer) {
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
                           e.base_weight, e.base_confidence, e.qualifiers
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

                    const auto found = best.find(neighbor.node.id);
                    const bool improves_best =
                        found == best.end() || score > found->second.score;
                    const bool accepted = score >= min_score && improves_best;
                    if (observer) {
                        observer(TraversalEvent{neighbor.edge, current, neighbor.node,
                                                score, next_depth, accepted});
                    }

                    path_nodes.insert(neighbor.node.id);
                    path_edges.push_back(neighbor.edge);

                    if (improves_best) {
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

ActivationReport Database::activate(NodeId node_id, const ActivationOptions& options) {
    if (options.max_depth < 1) {
        throw std::invalid_argument("depth must be at least 1");
    }
    if (options.activation_budget < 1) {
        throw std::invalid_argument("activation budget must be at least 1");
    }
    if (!std::isfinite(options.min_score) || options.min_score < 0.0) {
        throw std::invalid_argument("minimum score must be a finite non-negative number");
    }
    if (!std::isfinite(options.recency_half_life_days) ||
        options.recency_half_life_days < 0.0) {
        throw std::invalid_argument(
            "recency half-life must be a finite non-negative number");
    }
    if (!node_exists(node_id)) {
        throw std::invalid_argument("node does not exist");
    }

    struct RelationProfile {
        std::string family = "custom";
        std::string modality = "asserted";
        std::string directionality = "directed";
    };
    std::unordered_map<std::string, RelationProfile> relation_profiles;
    for (const RelationDefinition& definition : list_relation_definitions()) {
        relation_profiles.emplace(
            definition.name,
            RelationProfile{definition.family, definition.modality,
                            definition.directionality});
    }
    const std::string requested_family = options.relation_family.empty()
                                             ? std::string{}
                                             : normalize_name(options.relation_family);

    struct State {
        Node node;
        double score;
        int depth;
        std::vector<NodeId> path_nodes;
        std::vector<ActivationStep> path;
    };
    struct StrongestFirst {
        bool operator()(const State& left, const State& right) const {
            if (left.score != right.score) {
                return left.score < right.score;
            }
            if (left.depth != right.depth) {
                return left.depth > right.depth;
            }
            return left.node.id > right.node.id;
        }
    };

    execute(db_, "BEGIN IMMEDIATE;");
    try {
        const Node root = select_node(db_, node_id);
        std::priority_queue<State, std::vector<State>, StrongestFirst> frontier;
        frontier.push(State{root, 1.0, 0, {node_id}, {}});
        std::unordered_map<NodeId, ActivationResult> best;
        std::size_t evaluated_edges = 0;
        bool stopped_for_budget = false;

        while (!frontier.empty() && evaluated_edges < options.activation_budget) {
            State state = frontier.top();
            frontier.pop();
            if (state.depth >= options.max_depth) {
                continue;
            }

            Statement adjacent(db_, R"sql(
                SELECT n.id, n.type, n.name, n.normalized_name,
                       e.id, e.source_node_id, e.target_node_id, e.relation,
                       e.weight, e.confidence, e.created_at, e.last_access,
                       e.access_count, e.base_weight, e.base_confidence, e.qualifiers,
                       max(0.0, julianday('now') - COALESCE(
                           (SELECT MAX(julianday(item.observed_at))
                              FROM edge_evidence ev
                              JOIN information_items item
                                ON item.id = ev.information_item_id
                             WHERE ev.edge_id = e.id),
                           julianday(e.created_at))) AS age_days
                  FROM edges e
                  JOIN nodes n ON n.id = CASE
                      WHEN e.source_node_id = ? THEN e.target_node_id
                      ELSE e.source_node_id
                  END
                 WHERE e.source_node_id = ? OR e.target_node_id = ?
                 ORDER BY (max(0.0, e.weight) * e.confidence) DESC, e.id ASC;
            )sql");
            adjacent.bind(1, state.node.id);
            adjacent.bind(2, state.node.id);
            adjacent.bind(3, state.node.id);

            struct NeighborCandidate {
                Node node;
                Edge edge;
                bool outgoing;
                RelationProfile profile;
                double modality;
                double age_days;
                double freshness;
                double edge_factor;
            };
            std::vector<NeighborCandidate> neighbors;
            while (adjacent.step_row()) {
                Node neighbor = read_node(adjacent.get(), 0);
                Edge edge = read_edge(adjacent.get(), 4);
                const bool outgoing = edge.source_node_id == state.node.id;
                const auto profile_found = relation_profiles.find(edge.relation);
                const RelationProfile profile =
                    profile_found == relation_profiles.end()
                        ? RelationProfile{}
                        : profile_found->second;
                const bool symmetric = profile.directionality == "symmetric";
                if (!symmetric &&
                    ((options.direction == ActivationDirection::Outgoing && !outgoing) ||
                     (options.direction == ActivationDirection::Incoming && outgoing))) {
                    continue;
                }
                if (!requested_family.empty() && profile.family != requested_family) {
                    continue;
                }
                if (std::find(state.path_nodes.begin(), state.path_nodes.end(), neighbor.id) !=
                    state.path_nodes.end()) {
                    continue;
                }
                const double age_days = sqlite3_column_double(adjacent.get(), 16);
                const double freshness = options.recency_half_life_days == 0.0
                                             ? 1.0
                                             : std::exp(-std::log(2.0) * age_days /
                                                        options.recency_half_life_days);
                const double modal = modality_factor(profile.modality);
                const double edge_factor =
                    std::max(0.0, edge.weight) * edge.confidence * modal * freshness;
                neighbors.push_back(NeighborCandidate{
                    std::move(neighbor), std::move(edge), outgoing, profile, modal,
                    age_days, freshness, edge_factor});
            }
            std::sort(neighbors.begin(), neighbors.end(),
                      [](const NeighborCandidate& left, const NeighborCandidate& right) {
                          if (left.edge_factor != right.edge_factor) {
                              return left.edge_factor > right.edge_factor;
                          }
                          return left.edge.id < right.edge.id;
                      });

            for (const NeighborCandidate& neighbor : neighbors) {
                if (evaluated_edges >= options.activation_budget) {
                    stopped_for_budget = true;
                    break;
                }
                ++evaluated_edges;

                const int next_depth = state.depth + 1;
                const double decay = next_depth == 1 ? 1.0 : kDepthDecay;
                const double score = state.score * neighbor.edge_factor * decay;
                const auto found = best.find(neighbor.node.id);
                const bool accepted = score >= options.min_score &&
                    (found == best.end() || score > found->second.activation_score);
                if (options.observer) {
                    options.observer(TraversalEvent{neighbor.edge, state.node.id,
                                                    neighbor.node, score, next_depth,
                                                    accepted});
                }
                if (score < options.min_score) {
                    continue;
                }

                ActivationStep step{neighbor.edge, neighbor.outgoing,
                                    neighbor.profile.family, neighbor.profile.modality,
                                    neighbor.modality, neighbor.age_days,
                                    neighbor.freshness, neighbor.edge_factor};
                std::vector<ActivationStep> path = state.path;
                path.push_back(step);
                if (accepted) {
                    best.insert_or_assign(
                        neighbor.node.id,
                        ActivationResult{neighbor.node, score, next_depth, path});
                }
                if (next_depth < options.max_depth) {
                    std::vector<NodeId> path_nodes = state.path_nodes;
                    path_nodes.push_back(neighbor.node.id);
                    frontier.push(
                        State{neighbor.node, score, next_depth, std::move(path_nodes),
                              std::move(path)});
                }
            }
            if (stopped_for_budget) {
                break;
            }
        }

        std::vector<ActivationResult> results;
        results.reserve(best.size());
        for (auto& entry : best) {
            results.push_back(std::move(entry.second));
        }
        std::sort(results.begin(), results.end(), [](const ActivationResult& left,
                                                     const ActivationResult& right) {
            if (left.activation_score != right.activation_score) {
                return left.activation_score > right.activation_score;
            }
            if (left.depth != right.depth) {
                return left.depth < right.depth;
            }
            return left.node.id < right.node.id;
        });
        if (options.limit != 0 && results.size() > options.limit) {
            results.resize(options.limit);
        }

        if (options.update_access_metadata) {
            std::unordered_set<EdgeId> accessed_edges;
            for (const ActivationResult& result : results) {
                for (const ActivationStep& step : result.path) {
                    accessed_edges.insert(step.edge.id);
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
            for (ActivationResult& result : results) {
                for (ActivationStep& step : result.path) {
                    step.edge = select_edge(db_, step.edge.id);
                }
            }
        }

        const bool budget_exhausted =
            evaluated_edges >= options.activation_budget &&
            (stopped_for_budget || !frontier.empty());
        ActivationReport report{node_id, options.activation_budget, evaluated_edges,
                                budget_exhausted, std::move(results)};
        execute(db_, "COMMIT;");
        return report;
    } catch (...) {
        sqlite3_exec(db_, "ROLLBACK;", nullptr, nullptr, nullptr);
        throw;
    }
}

int Database::schema_version() const { return read_schema_version(db_); }

DatabaseCheckReport Database::check_integrity(bool full) const {
    return check_connection(db_, full);
}

DatabaseBackupReport Database::backup(const std::string& destination_path) const {
    if (destination_path.empty()) {
        throw std::invalid_argument("backup path must not be empty");
    }
    const std::filesystem::path destination(destination_path);
    if (path_ != ":memory:" && same_file_path(path_, destination)) {
        throw std::invalid_argument("backup path must differ from the active database");
    }
    if (std::filesystem::exists(destination)) {
        throw std::invalid_argument("backup path already exists; choose a new file");
    }

    std::error_code filesystem_error;
    if (!destination.parent_path().empty()) {
        std::filesystem::create_directories(destination.parent_path(), filesystem_error);
        if (filesystem_error) {
            throw std::runtime_error("could not create backup directory: " +
                                     filesystem_error.message());
        }
    }

    const std::filesystem::path temporary = unique_sidecar_path(destination, "tmp");
    try {
        auto destination_db = open_database_file(
            temporary.string(), SQLITE_OPEN_READWRITE | SQLITE_OPEN_CREATE);
        execute(destination_db.get(), "PRAGMA busy_timeout = 5000;");
        copy_database(db_, destination_db.get());
        const auto integrity = check_connection(destination_db.get(), true);
        if (!integrity.ok || integrity.schema_version != kCurrentSchemaVersion) {
            throw std::runtime_error("created backup did not pass validation");
        }
        destination_db.reset();
        std::filesystem::rename(temporary, destination);
    } catch (...) {
        std::filesystem::remove(temporary, filesystem_error);
        throw;
    }

    return DatabaseBackupReport{
        destination.string(), schema_version(), file_size_or_zero(destination.string())};
}

DatabaseRestoreReport Database::restore(const std::string& source_path, bool commit) {
    if (source_path.empty()) {
        throw std::invalid_argument("restore source path must not be empty");
    }
    if (path_ == ":memory:") {
        throw std::invalid_argument("restore requires a file-backed active database");
    }

    const std::filesystem::path source_file(source_path);
    if (!std::filesystem::exists(source_file)) {
        throw std::invalid_argument("restore source does not exist");
    }
    if (same_file_path(path_, source_file)) {
        throw std::invalid_argument("restore source must differ from the active database");
    }

    auto source_db = open_database_file(source_file.string(), SQLITE_OPEN_READONLY);
    execute(source_db.get(), "PRAGMA busy_timeout = 5000;");
    const int source_schema_version = read_schema_version(source_db.get());
    if (source_schema_version > kCurrentSchemaVersion) {
        return DatabaseRestoreReport{
            source_file.string(), {}, source_schema_version, schema_version(), false, false,
            "backup schema is newer than this NSS core supports"};
    }
    const bool has_legacy_core =
        table_exists(source_db.get(), "nodes") && table_exists(source_db.get(), "edges");
    const bool has_versioned_core =
        source_schema_version < kCurrentSchemaVersion || has_current_schema(source_db.get());
    if (!has_legacy_core || !has_versioned_core) {
        return DatabaseRestoreReport{
            source_file.string(), {}, source_schema_version, schema_version(), false, false,
            "source is a valid SQLite file but not a supported NSS database"};
    }
    const auto source_integrity = check_connection(source_db.get(), true);
    if (!source_integrity.ok) {
        return DatabaseRestoreReport{
            source_file.string(), {}, source_schema_version, schema_version(), false, false,
            "backup failed integrity or foreign-key validation"};
    }

    if (source_schema_version < kCurrentSchemaVersion) {
        const std::filesystem::path migration_preview = unique_sidecar_path(
            std::filesystem::temp_directory_path() / "neurofs-restore-preview", "tmp");
        try {
            {
                auto preview_db = open_database_file(
                    migration_preview.string(), SQLITE_OPEN_READWRITE | SQLITE_OPEN_CREATE);
                copy_database(source_db.get(), preview_db.get());
            }
            {
                Database preview(migration_preview.string());
                if (!preview.check_integrity(true).ok) {
                    throw std::runtime_error("migrated preview failed validation");
                }
            }
            remove_database_files(migration_preview);
        } catch (const std::exception& migration_error) {
            remove_database_files(migration_preview);
            return DatabaseRestoreReport{
                source_file.string(), {}, source_schema_version, schema_version(), false, false,
                "legacy backup cannot be migrated safely: " +
                    std::string(migration_error.what())};
        }
    }

    const std::string preview_reason =
        source_schema_version == kCurrentSchemaVersion
            ? "backup passed full integrity and foreign-key validation"
            : "legacy backup passed validation and will be migrated during restore";
    if (!commit) {
        return DatabaseRestoreReport{source_file.string(), {}, source_schema_version,
                                     schema_version(), true, false, preview_reason};
    }

    const std::filesystem::path safety_path =
        unique_sidecar_path(std::filesystem::path(path_), "pre-restore");
    backup(safety_path.string());

    try {
        copy_database(source_db.get(), db_);
        initialize_schema();
        const auto restored_integrity = check_integrity(true);
        if (!restored_integrity.ok) {
            throw std::runtime_error("restored database failed validation");
        }
    } catch (const std::exception& restore_error) {
        try {
            auto safety_db = open_database_file(safety_path.string(), SQLITE_OPEN_READONLY);
            copy_database(safety_db.get(), db_);
            initialize_schema();
        } catch (const std::exception& recovery_error) {
            throw std::runtime_error(
                "restore failed and automatic recovery also failed; safety backup remains at " +
                safety_path.string() + ": " + recovery_error.what());
        }
        throw std::runtime_error(
            "restore failed; the original database was recovered and the safety backup remains at " +
            safety_path.string() + ": " + restore_error.what());
    }

    return DatabaseRestoreReport{source_file.string(), safety_path.string(),
                                 source_schema_version, schema_version(), true, true,
                                 preview_reason};
}

DatabaseStats Database::database_stats() const {
    const std::int64_t page_size = scalar_int64(db_, "PRAGMA page_size;");
    const std::int64_t page_count = scalar_int64(db_, "PRAGMA page_count;");
    const std::int64_t free_page_count = scalar_int64(db_, "PRAGMA freelist_count;");
    return DatabaseStats{
        schema_version(),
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
