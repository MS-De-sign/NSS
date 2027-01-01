#include "neurofs/database.hpp"
#include "cli_language.hpp"

#include <sqlite3.h>

#include <cmath>
#include <cstdlib>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <memory>
#include <stdexcept>
#include <string>
#include <vector>

#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#endif

namespace {

class ManifestStatement {
public:
    ManifestStatement(sqlite3* db, const char* sql) : db_(db) {
        if (sqlite3_prepare_v2(db, sql, -1, &statement_, nullptr) != SQLITE_OK) {
            throw std::runtime_error(sqlite3_errmsg(db));
        }
    }

    ~ManifestStatement() { sqlite3_finalize(statement_); }

    void bind_json(const std::string& value) {
        if (sqlite3_bind_text(statement_, 1, value.c_str(), static_cast<int>(value.size()),
                              SQLITE_TRANSIENT) != SQLITE_OK) {
            throw std::runtime_error(sqlite3_errmsg(db_));
        }
    }

    bool step() {
        const int result = sqlite3_step(statement_);
        if (result == SQLITE_ROW) {
            return true;
        }
        if (result == SQLITE_DONE) {
            return false;
        }
        throw std::runtime_error(sqlite3_errmsg(db_));
    }

    sqlite3_stmt* get() const { return statement_; }

private:
    sqlite3* db_;
    sqlite3_stmt* statement_ = nullptr;
};

std::string manifest_text(sqlite3_stmt* statement, int column) {
    const auto* value = sqlite3_column_text(statement, column);
    return value ? reinterpret_cast<const char*>(value) : std::string{};
}

void usage(std::ostream& output, const CliLanguage& text) {
    output << R"(NSS - Neural Storage System 1.4.29

)" << text("Language for all commands: --language german|english",
           "Sprache für alle Befehle: --language german|english")
           << "\n\n" << text("Usage:", "Aufruf:") << R"(
  nss [--db PATH] [--json] node create <type> <name>
  nss [--db PATH] [--json] node get-or-create <type> <name>
  nss [--db PATH] [--json] node find <type> <name>
  nss [--db PATH] [--json] node resolve <name> [--type TYPE]
  nss [--db PATH] [--json] node alias add <node-id> <alias> [--kind KIND]
  nss [--db PATH] [--json] node alias list <node-id>
  nss [--db PATH] [--json] node duplicate list
  nss [--db PATH] [--json] node merge <source-id> <target-id> [--allow-cross-type] [--commit]
  nss [--db PATH] [--json] node repair list
  nss [--db PATH] [--json] node repair <node-id> [--commit]
  nss [--db PATH] [--json] relation list
  nss [--db PATH] [--json] relation describe <name-or-alias>
  nss [--db PATH] [--json] relation add <name> --family FAMILY --base BASE
      --description TEXT [--modality VALUE] [--polarity VALUE]
      [--direction directed|symmetric] [--inverse NAME] [--transitive] --commit
  nss [--db PATH] link create <source-id> <target-id> <relation> [--weight N] [--confidence N]
  nss [--db PATH] source get-or-create <kind> <locator> [--name NAME] [--independence-key KEY] [--reliability N]
  nss [--db PATH] source reliability <source-id> <value>
  nss [--db PATH] item get-or-create <source-id> <external-ref> <content-hash>
  nss [--db PATH] evidence observe <item-id> <source-node-id> <target-node-id> <relation> <support|contradict> [--confidence N]
  nss [--db PATH] evidence list <edge-id>
  nss [--db PATH] evidence explain <edge-id>
  nss [--db PATH] learn batch <manifest.json> [--commit]
  nss [--db PATH] learn rollback <item-id> --source-id ID
      --expected-evidence N --expected-new-edges N --expected-new-nodes N
      [--remove-source] [--remove-relation NAME]... [--commit]
  nss [--db PATH] recall <node-id> [--depth N] [--limit N] [--min-score N] [--trace PATH]
  nss [--db PATH] activate <node-id> [--depth N] [--limit N]
          [--min-score N] [--budget N] [--family FAMILY]
          [--direction both|out|in] [--recency-half-life-days N] [--trace PATH]
  nss [--db PATH] database stats
  nss [--db PATH] database version
  nss [--db PATH] database check [--full]
  nss [--db PATH] database backup <path>
  nss [--db PATH] database restore <path> [--commit]
  nss [--db PATH] database optimize [--vacuum]

)" << text("Defaults:", "Standardwerte:") << R"(
  PATH         nss.db
  --weight     1.0
  --confidence 1.0
  recall:      depth=1, limit=)" << text("unlimited", "unbegrenzt") << R"(, min-score=0.0
  activate:    depth=2, limit=20, min-score=0.05, budget=256
)";
}

std::int64_t parse_id(const std::string& value, const char* label) {
    std::size_t consumed = 0;
    long long parsed = 0;
    try {
        parsed = std::stoll(value, &consumed);
    } catch (const std::exception&) {
        throw std::invalid_argument(std::string(label) + " must be a positive integer");
    }
    if (consumed != value.size() || parsed <= 0) {
        throw std::invalid_argument(std::string(label) + " must be a positive integer");
    }
    return static_cast<std::int64_t>(parsed);
}

double parse_number(const std::string& value, const char* label) {
    std::size_t consumed = 0;
    double parsed = 0.0;
    try {
        parsed = std::stod(value, &consumed);
    } catch (const std::exception&) {
        throw std::invalid_argument(std::string(label) + " must be a number");
    }
    if (consumed != value.size()) {
        throw std::invalid_argument(std::string(label) + " must be a number");
    }
    return parsed;
}

std::int64_t parse_nonnegative_integer(const std::string& value, const char* label) {
    std::size_t consumed = 0;
    long long parsed = 0;
    try {
        parsed = std::stoll(value, &consumed);
    } catch (const std::exception&) {
        throw std::invalid_argument(std::string(label) + " must be a non-negative integer");
    }
    if (consumed != value.size() || parsed < 0) {
        throw std::invalid_argument(std::string(label) + " must be a non-negative integer");
    }
    return static_cast<std::int64_t>(parsed);
}

#ifdef _WIN32
std::string utf8_argument(const wchar_t* value) {
    if (!value || *value == L'\0') {
        return {};
    }
    const int size = WideCharToMultiByte(CP_UTF8, WC_ERR_INVALID_CHARS, value, -1,
                                         nullptr, 0, nullptr, nullptr);
    if (size == 0) {
        throw std::runtime_error("cannot convert a command-line argument to UTF-8");
    }
    std::string result(static_cast<std::size_t>(size), '\0');
    if (WideCharToMultiByte(CP_UTF8, WC_ERR_INVALID_CHARS, value, -1,
                            result.data(), size, nullptr, nullptr) == 0) {
        throw std::runtime_error("cannot convert a command-line argument to UTF-8");
    }
    result.pop_back();
    return result;
}

std::vector<std::string> arguments(int argc, wchar_t* argv[]) {
    std::vector<std::string> result;
    result.reserve(static_cast<std::size_t>(argc));
    for (int index = 1; index < argc; ++index) {
        result.emplace_back(utf8_argument(argv[index]));
    }
    return result;
}
#else
std::vector<std::string> arguments(int argc, char* argv[]) {
    std::vector<std::string> result;
    result.reserve(static_cast<std::size_t>(argc));
    for (int index = 1; index < argc; ++index) {
        result.emplace_back(argv[index]);
    }
    return result;
}
#endif

neurofs::EvidenceStance parse_stance(const std::string& value) {
    if (value == "support") {
        return neurofs::EvidenceStance::Support;
    }
    if (value == "contradict") {
        return neurofs::EvidenceStance::Contradict;
    }
    throw std::invalid_argument("stance must be support or contradict");
}

neurofs::LearnBatchRequest read_learn_manifest(const std::string& path) {
    constexpr std::streamoff max_manifest_bytes = 8 * 1024 * 1024;
    std::ifstream input(path, std::ios::binary | std::ios::ate);
    if (!input) {
        throw std::invalid_argument("learn manifest could not be opened: " + path);
    }
    const std::streamoff size = input.tellg();
    if (size < 0 || size > max_manifest_bytes) {
        throw std::invalid_argument("learn manifest must not exceed 8 MiB");
    }
    input.seekg(0);
    std::string json(static_cast<std::size_t>(size), '\0');
    if (size > 0 && !input.read(json.data(), size)) {
        throw std::runtime_error("learn manifest could not be read completely");
    }

    sqlite3* raw = nullptr;
    if (sqlite3_open(":memory:", &raw) != SQLITE_OK) {
        const std::string error = raw ? sqlite3_errmsg(raw) : "could not open JSON parser";
        sqlite3_close(raw);
        throw std::runtime_error(error);
    }
    std::unique_ptr<sqlite3, decltype(&sqlite3_close)> parser(raw, sqlite3_close);

    ManifestStatement validity(parser.get(), "SELECT json_valid(?1);");
    validity.bind_json(json);
    if (!validity.step() || sqlite3_column_int(validity.get(), 0) != 1) {
        throw std::invalid_argument("learn manifest is not valid JSON");
    }

    ManifestStatement header(parser.get(), R"sql(
        SELECT json_extract(?1, '$.protocol'),
               json_extract(?1, '$.source.kind'),
               json_extract(?1, '$.source.locator'),
               COALESCE(json_extract(?1, '$.source.name'), ''),
               COALESCE(json_extract(?1, '$.source.independence_key'), ''),
               COALESCE(json_extract(?1, '$.source.reliability'), 1.0),
               json_extract(?1, '$.item.external_ref'),
               json_extract(?1, '$.item.content_hash'),
               json_type(?1, '$.claims')
    )sql");
    header.bind_json(json);
    if (!header.step()) {
        throw std::invalid_argument("learn manifest has no root object");
    }
    const std::string protocol = manifest_text(header.get(), 0);
    if (protocol != "neurofs-learn/1" && protocol != "nss-learn/2") {
        throw std::invalid_argument("learn manifest protocol must be neurofs-learn/1 or nss-learn/2");
    }
    if (manifest_text(header.get(), 8) != "array") {
        throw std::invalid_argument("learn manifest claims must be an array");
    }

    neurofs::LearnBatchRequest request;
    request.source_kind = manifest_text(header.get(), 1);
    request.source_locator = manifest_text(header.get(), 2);
    request.source_name = manifest_text(header.get(), 3);
    request.independence_key = manifest_text(header.get(), 4);
    request.source_reliability = sqlite3_column_double(header.get(), 5);
    request.external_ref = manifest_text(header.get(), 6);
    request.content_hash = manifest_text(header.get(), 7);

    ManifestStatement claims(parser.get(), R"sql(
        SELECT COALESCE(json_extract(value, '$.subject_type'), 'concept'),
               json_extract(value, '$.subject_name'),
               json_extract(value, '$.relation'),
               COALESCE(json_extract(value, '$.object_type'), 'concept'),
               json_extract(value, '$.object_name'),
               COALESCE(json_extract(value, '$.stance'), 'support'),
               COALESCE(json_extract(value, '$.extraction_confidence'), 1.0),
               COALESCE(json_extract(value, '$.qualifiers'), '{}'),
               COALESCE(json_type(value, '$.qualifiers'), '')
        FROM json_each(json_extract(?1, '$.claims'))
        ORDER BY CAST(key AS INTEGER);
    )sql");
    claims.bind_json(json);
    while (claims.step()) {
        const std::string qualifier_type = manifest_text(claims.get(), 8);
        if ((!qualifier_type.empty() && protocol != "nss-learn/2") ||
            (!qualifier_type.empty() && qualifier_type != "object")) {
            throw std::invalid_argument("qualifiers require an object and protocol nss-learn/2");
        }
        request.claims.push_back(neurofs::LearnClaim{
            manifest_text(claims.get(), 0),
            manifest_text(claims.get(), 1),
            manifest_text(claims.get(), 2),
            manifest_text(claims.get(), 3),
            manifest_text(claims.get(), 4),
            parse_stance(manifest_text(claims.get(), 5)),
            sqlite3_column_double(claims.get(), 6),
            manifest_text(claims.get(), 7),
        });
    }
    return request;
}

const char* stance_name(neurofs::EvidenceStance stance) {
    return stance == neurofs::EvidenceStance::Support ? "support" : "contradict";
}

neurofs::ActivationDirection parse_activation_direction(const std::string& value) {
    if (value == "both") {
        return neurofs::ActivationDirection::Both;
    }
    if (value == "out") {
        return neurofs::ActivationDirection::Outgoing;
    }
    if (value == "in") {
        return neurofs::ActivationDirection::Incoming;
    }
    throw std::invalid_argument("direction must be both, out, or in");
}

const char* activation_direction_name(neurofs::ActivationDirection direction) {
    switch (direction) {
        case neurofs::ActivationDirection::Outgoing: return "out";
        case neurofs::ActivationDirection::Incoming: return "in";
        default: return "both";
    }
}

std::string json_string(const std::string& value) {
    const std::string utf8_value = neurofs::ensure_utf8(value);
    std::string escaped;
    escaped.reserve(utf8_value.size() + 2);
    escaped.push_back('"');
    for (const unsigned char ch : utf8_value) {
        switch (ch) {
            case '"': escaped += "\\\""; break;
            case '\\': escaped += "\\\\"; break;
            case '\b': escaped += "\\b"; break;
            case '\f': escaped += "\\f"; break;
            case '\n': escaped += "\\n"; break;
            case '\r': escaped += "\\r"; break;
            case '\t': escaped += "\\t"; break;
            default:
                if (ch < 0x20) {
                    const char hex[] = "0123456789abcdef";
                    escaped += "\\u00";
                    escaped.push_back(hex[(ch >> 4) & 0x0f]);
                    escaped.push_back(hex[ch & 0x0f]);
                } else {
                    escaped.push_back(static_cast<char>(ch));
                }
        }
    }
    escaped.push_back('"');
    return escaped;
}

class TraversalTraceWriter {
public:
    TraversalTraceWriter(const std::string& path,
                         const std::string& traversal,
                         neurofs::NodeId root_node_id)
        : stream_(path, std::ios::binary | std::ios::trunc) {
        if (!stream_) {
            throw std::runtime_error("cannot open traversal trace: " + path);
        }
        stream_ << "{\"sequence\":0,\"kind\":\"start\",\"traversal\":"
                << json_string(traversal) << ",\"root_node_id\":" << root_node_id
                << "}\n";
        stream_.flush();
    }

    void record(const neurofs::TraversalEvent& event) {
        ++evaluated_edges_;
        if (recorded_edges_ >= kMaxRecordedEdges) {
            return;
        }
        ++recorded_edges_;
        ++sequence_;
        stream_ << std::setprecision(12)
                << "{\"sequence\":" << sequence_
                << ",\"kind\":\"edge\",\"edge_id\":" << event.edge.id
                << ",\"from_node_id\":" << event.from_node_id
                << ",\"node_id\":" << event.node.id
                << ",\"node_type\":" << json_string(event.node.type)
                << ",\"node_name\":" << json_string(event.node.name)
                << ",\"source_node_id\":" << event.edge.source_node_id
                << ",\"target_node_id\":" << event.edge.target_node_id
                << ",\"relation\":" << json_string(event.edge.relation)
                  << ",\"qualifiers\":" << event.edge.qualifiers
                << ",\"weight\":" << event.edge.weight
                << ",\"confidence\":" << event.edge.confidence
                << ",\"score\":" << event.score
                << ",\"depth\":" << event.depth
                << ",\"accepted\":" << (event.accepted ? "true" : "false")
                << "}\n";
        stream_.flush();
    }

    void complete(std::size_t result_count, bool budget_exhausted = false) {
        ++sequence_;
        stream_ << "{\"sequence\":" << sequence_
                << ",\"kind\":\"complete\",\"evaluated_edges\":"
                << evaluated_edges_ << ",\"result_count\":" << result_count
                << ",\"budget_exhausted\":"
                << (budget_exhausted ? "true" : "false")
                << ",\"truncated\":"
                << (evaluated_edges_ > recorded_edges_ ? "true" : "false") << "}\n";
        stream_.flush();
    }

private:
    std::ofstream stream_;
    static constexpr std::size_t kMaxRecordedEdges = 5000;
    std::size_t sequence_ = 0;
    std::size_t evaluated_edges_ = 0;
    std::size_t recorded_edges_ = 0;
};

void print_node_json(const neurofs::Node& node) {
    std::cout << "{\"id\":" << node.id << ",\"type\":" << json_string(node.type)
              << ",\"name\":" << json_string(node.name)
              << ",\"normalized_name\":" << json_string(node.normalized_name) << "}\n";
}

void print_alias_json(const neurofs::NodeAlias& alias) {
    std::cout << "{\"id\":" << alias.id << ",\"node_id\":" << alias.node_id
              << ",\"alias\":" << json_string(alias.alias)
              << ",\"normalized_alias\":" << json_string(alias.normalized_alias)
              << ",\"kind\":" << json_string(alias.kind)
              << ",\"created_at\":" << json_string(alias.created_at) << '}';
}

void print_resolution_json(const neurofs::NodeResolution& resolution) {
    std::cout << "{\"node\":";
    std::cout << "{\"id\":" << resolution.node.id
              << ",\"type\":" << json_string(resolution.node.type)
              << ",\"name\":" << json_string(resolution.node.name)
              << ",\"normalized_name\":"
              << json_string(resolution.node.normalized_name) << '}';
    std::cout << ",\"match_kind\":" << json_string(resolution.match_kind)
              << ",\"matched_text\":" << json_string(resolution.matched_text)
              << ",\"alias_kind\":" << json_string(resolution.alias_kind) << '}';
}

void print_merge_json(const neurofs::NodeMergePlan& plan) {
    std::cout << "{\"source_id\":" << plan.source.id
              << ",\"target_id\":" << plan.target.id
              << ",\"incident_edges\":" << plan.incident_edges
              << ",\"duplicate_edges\":" << plan.duplicate_edges
              << ",\"self_links\":" << plan.self_links
              << ",\"evidence_conflicts\":" << plan.evidence_conflicts
              << ",\"cross_type\":" << (plan.cross_type ? "true" : "false")
              << ",\"cross_type_allowed\":"
              << (plan.cross_type_allowed ? "true" : "false")
              << ",\"can_commit\":" << (plan.can_commit ? "true" : "false")
              << ",\"committed\":" << (plan.committed ? "true" : "false")
              << ",\"reason\":" << json_string(plan.reason) << '}';
}

void print_duplicate_group_json(const neurofs::NodeDuplicateGroup& group) {
    std::cout << "{\"resolution_key\":" << json_string(group.resolution_key)
              << ",\"nodes\":[";
    for (std::size_t index = 0; index < group.nodes.size(); ++index) {
        if (index != 0) {
            std::cout << ',';
        }
        const auto& node = group.nodes[index];
        std::cout << "{\"id\":" << node.id << ",\"type\":" << json_string(node.type)
                  << ",\"name\":" << json_string(node.name)
                  << ",\"normalized_name\":" << json_string(node.normalized_name)
                  << '}';
    }
    std::cout << "]}";
}

void print_repair_json(const neurofs::NodeRepairPlan& plan) {
    const bool legacy_bytes = neurofs::ensure_utf8(plan.node.name) != plan.node.name;
    std::cout << "{\"node_id\":" << plan.node.id
              << ",\"current_name\":" << json_string(plan.node.name)
              << ",\"proposed_name\":" << json_string(plan.proposed_name)
              << ",\"encoding_issue\":"
              << json_string(legacy_bytes ? "legacy-windows-1252" : "utf8-mojibake")
              << ",\"action\":" << json_string(plan.action)
              << ",\"merge_target_id\":";
    if (plan.merge_target) {
        std::cout << plan.merge_target->id;
    } else {
        std::cout << "null";
    }
    std::cout << ",\"can_commit\":" << (plan.can_commit ? "true" : "false")
              << ",\"committed\":" << (plan.committed ? "true" : "false")
              << ",\"reason\":" << json_string(plan.reason) << '}';
}

void print_source_json(const neurofs::InformationSource& source) {
    std::cout << "{\"id\":" << source.id << ",\"kind\":" << json_string(source.kind)
              << ",\"locator\":" << json_string(source.locator)
              << ",\"display_name\":" << json_string(source.display_name)
              << ",\"independence_key\":" << json_string(source.independence_key)
              << ",\"reliability\":" << source.reliability
              << ",\"created_at\":" << json_string(source.created_at) << "}\n";
}

void print_item_json(const neurofs::InformationItem& item) {
    std::cout << "{\"id\":" << item.id << ",\"source_id\":" << item.source_id
              << ",\"external_ref\":" << json_string(item.external_ref)
              << ",\"content_hash\":" << json_string(item.content_hash)
              << ",\"observed_at\":" << json_string(item.observed_at) << "}\n";
}

void print_relation_json(const neurofs::RelationDefinition& relation) {
    std::cout << "{\"name\":" << json_string(relation.name)
              << ",\"family\":" << json_string(relation.family)
              << ",\"base_relation\":" << json_string(relation.base_relation)
              << ",\"modality\":" << json_string(relation.modality)
              << ",\"polarity\":" << json_string(relation.polarity)
              << ",\"directionality\":" << json_string(relation.directionality)
              << ",\"inverse_relation\":" << json_string(relation.inverse_relation)
              << ",\"transitive\":" << (relation.transitive ? "true" : "false")
              << ",\"description\":" << json_string(relation.description) << '}';
}

void print_stats_json(const neurofs::DatabaseStats& stats) {
    std::cout << "{\"schema_version\":" << stats.schema_version
              << ",\"nodes\":" << stats.node_count << ",\"edges\":" << stats.edge_count
              << ",\"sources\":" << stats.source_count
              << ",\"information_items\":" << stats.information_item_count
              << ",\"evidence\":" << stats.evidence_count
              << ",\"page_size\":" << stats.page_size
              << ",\"page_count\":" << stats.page_count
              << ",\"free_pages\":" << stats.free_page_count
              << ",\"allocated_bytes\":" << stats.allocated_bytes
              << ",\"reclaimable_bytes\":" << stats.reclaimable_bytes
              << ",\"file_bytes\":" << stats.file_bytes
              << ",\"wal_bytes\":" << stats.wal_bytes
              << ",\"total_bytes\":" << (stats.file_bytes + stats.wal_bytes) << "}\n";
}

void print_check_json(const neurofs::DatabaseCheckReport& report) {
    std::cout << "{\"ok\":" << (report.ok ? "true" : "false")
              << ",\"mode\":" << json_string(report.full ? "full" : "quick")
              << ",\"schema_version\":" << report.schema_version
              << ",\"supported_schema_version\":" << report.supported_schema_version
              << ",\"foreign_key_violations\":" << report.foreign_key_violations
              << ",\"messages\":[";
    for (std::size_t index = 0; index < report.messages.size(); ++index) {
        if (index != 0) {
            std::cout << ',';
        }
        std::cout << json_string(report.messages[index]);
    }
    std::cout << "]}\n";
}

void print_backup_json(const neurofs::DatabaseBackupReport& report) {
    std::cout << "{\"path\":" << json_string(report.path)
              << ",\"schema_version\":" << report.schema_version
              << ",\"file_bytes\":" << report.file_bytes << "}\n";
}

void print_restore_json(const neurofs::DatabaseRestoreReport& report) {
    std::cout << "{\"source_path\":" << json_string(report.source_path)
              << ",\"safety_backup_path\":";
    if (report.safety_backup_path.empty()) {
        std::cout << "null";
    } else {
        std::cout << json_string(report.safety_backup_path);
    }
    std::cout << ",\"source_schema_version\":" << report.source_schema_version
              << ",\"target_schema_version\":" << report.target_schema_version
              << ",\"can_commit\":" << (report.can_commit ? "true" : "false")
              << ",\"committed\":" << (report.committed ? "true" : "false")
              << ",\"reason\":" << json_string(report.reason) << "}\n";
}

void print_learn_report_json(const neurofs::LearnBatchReport& report) {
    std::cout << "{\"protocol\":\"neurofs-learn-report/1\""
              << ",\"committed\":" << (report.committed ? "true" : "false")
              << ",\"source\":{\"id\":" << report.source.id
              << ",\"kind\":" << json_string(report.source.kind)
              << ",\"locator\":" << json_string(report.source.locator)
              << ",\"display_name\":" << json_string(report.source.display_name)
              << ",\"independence_key\":" << json_string(report.source.independence_key)
              << ",\"reliability\":" << report.source.reliability << '}'
              << ",\"item\":{\"id\":" << report.item.id
              << ",\"source_id\":" << report.item.source_id
              << ",\"external_ref\":" << json_string(report.item.external_ref)
              << ",\"content_hash\":" << json_string(report.item.content_hash) << '}'
              << ",\"changes\":{\"source_created\":"
              << (report.source_created ? "true" : "false")
              << ",\"item_created\":" << (report.item_created ? "true" : "false")
              << ",\"new_nodes\":" << report.new_nodes
              << ",\"new_edges\":" << report.new_edges
              << ",\"new_evidence\":" << report.new_evidence
              << ",\"strengthened\":" << report.strengthened
              << ",\"weakened\":" << report.weakened
              << ",\"unchanged\":" << report.unchanged << '}'
              << ",\"claim_count\":" << report.claims.size() << ",\"claims\":[";
    for (std::size_t index = 0; index < report.claims.size(); ++index) {
        if (index != 0) {
            std::cout << ',';
        }
        const auto& result = report.claims[index];
        std::cout << "{\"subject\":";
        print_node_json(result.subject);
        std::cout << ",\"object\":";
        print_node_json(result.object);
        std::cout << ",\"relation\":" << json_string(result.observation.edge.relation)
                  << ",\"qualifiers\":" << result.observation.edge.qualifiers
                  << ",\"stance\":"
                  << json_string(stance_name(result.observation.evidence.stance))
                  << ",\"change\":" << json_string(result.change)
                  << ",\"previous_weight\":" << result.previous_weight
                  << ",\"previous_confidence\":" << result.previous_confidence
                  << ",\"weight\":" << result.observation.edge.weight
                  << ",\"confidence\":" << result.observation.edge.confidence
                  << ",\"edge_id\":" << result.observation.edge.id
                  << ",\"evidence_id\":" << result.observation.evidence.id
                  << ",\"support_count\":"
                  << result.observation.summary.support_count
                  << ",\"contradiction_count\":"
                  << result.observation.summary.contradiction_count
                  << ",\"observation\":{\"evidence_id\":"
                  << result.observation.evidence.id
                  << ",\"edge_id\":" << result.observation.edge.id
                  << ",\"stance\":"
                  << json_string(stance_name(result.observation.evidence.stance))
                  << ",\"weight\":" << result.observation.edge.weight
                  << ",\"confidence\":" << result.observation.edge.confidence
                  << ",\"support_count\":"
                  << result.observation.summary.support_count
                  << ",\"contradiction_count\":"
                  << result.observation.summary.contradiction_count
                  << ",\"independence_groups\":"
                  << result.observation.summary.independence_groups << "}}";
    }
    std::cout << "],\"identity_merged\":false}\n";
}

void print_learn_rollback_json(const neurofs::LearnRollbackReport& report) {
    std::cout << "{\"protocol\":\"nss-learn-rollback-report/1\""
              << ",\"information_item_id\":" << report.information_item_id
              << ",\"source_id\":" << report.source_id
              << ",\"can_commit\":" << (report.can_commit ? "true" : "false")
              << ",\"committed\":" << (report.committed ? "true" : "false")
              << ",\"evidence_removed\":" << report.evidence_removed
              << ",\"edges_removed\":" << report.edges_removed
              << ",\"edges_recomputed\":" << report.edges_recomputed
              << ",\"nodes_removed\":" << report.nodes_removed
              << ",\"source_removed\":"
              << (report.source_removed ? "true" : "false")
              << ",\"relations_removed\":[";
    for (std::size_t index = 0; index < report.relations_removed.size(); ++index) {
        if (index != 0) {
            std::cout << ',';
        }
        std::cout << json_string(report.relations_removed[index]);
    }
    std::cout << "],\"relations_retained\":[";
    for (std::size_t index = 0; index < report.relations_retained.size(); ++index) {
        if (index != 0) {
            std::cout << ',';
        }
        std::cout << json_string(report.relations_retained[index]);
    }
    std::cout << "],\"reason\":" << json_string(report.reason) << "}\n";
}

}  // namespace

#ifdef _WIN32
int wmain(int argc, wchar_t* argv[]) {
#else
int main(int argc, char* argv[]) {
#endif
    bool json_output = false;
    CliLanguage text;
    try {
#ifdef _WIN32
        // Node names and relations are stored and emitted as UTF-8. Make a
        // direct nss.exe invocation render them correctly in Windows consoles,
        // even when the surrounding shell started with an OEM code page.
        SetConsoleCP(CP_UTF8);
        SetConsoleOutputCP(CP_UTF8);
#endif
        auto args = arguments(argc, argv);
        // Keep errors machine-readable even if the display option itself is invalid.
        for (const auto& arg : args) {
            if (arg == "--json") json_output = true;
        }
        text.parse(args);
        json_output = false;
        std::string database_path = "nss.db";
        while (!args.empty()) {
            if (args[0] == "--json") {
                json_output = true;
                args.erase(args.begin());
            } else if (args[0] == "--db") {
                if (args.size() < 2) {
                    throw std::invalid_argument("missing value for --db");
                }
                database_path = args[1];
                args.erase(args.begin(), args.begin() + 2);
            } else {
                break;
            }
        }
        if (args.empty() || args[0] == "--help" || args[0] == "-h") {
            usage(std::cout, text);
            return args.empty() ? EXIT_FAILURE : EXIT_SUCCESS;
        }

        neurofs::Database database(database_path);

        if (args.size() == 2 && args[0] == "relation" && args[1] == "list") {
            const auto relations = database.list_relation_definitions();
            if (json_output) {
                std::cout << '[';
                for (std::size_t index = 0; index < relations.size(); ++index) {
                    if (index != 0) {
                        std::cout << ',';
                    }
                    print_relation_json(relations[index]);
                }
                std::cout << "]\n";
            } else {
                for (const auto& relation : relations) {
                    std::cout << relation.name << '\t' << relation.family << '\t'
                              << text("base=", "Basis=") << relation.base_relation << '\t'
                              << text("modality=", "Modalität=") << relation.modality << '\t'
                              << text("polarity=", "Polarität=") << relation.polarity << '\t'
                              << relation.directionality << '\n';
                }
            }
            return EXIT_SUCCESS;
        }

        if (args.size() == 3 && args[0] == "relation" && args[1] == "describe") {
            const auto relation = database.find_relation_definition(args[2]);
            if (!relation) {
                throw std::invalid_argument("relation is not in the catalog");
            }
            if (json_output) {
                print_relation_json(*relation);
                std::cout << '\n';
            } else {
                std::cout << relation->name << text(" family=", " Familie=") << relation->family
                          << text(" base=", " Basis=") << relation->base_relation
                          << text(" modality=", " Modalität=") << relation->modality
                          << text(" polarity=", " Polarität=") << relation->polarity
                          << text(" direction=", " Richtung=") << relation->directionality
                          << text(" inverse=", " Umkehrrelation=") << relation->inverse_relation
                          << text(" transitive=", " transitiv=") << (relation->transitive ? text("yes", "ja") : text("no", "nein"))
                          << text(" description=", " Beschreibung=") << text.description(relation->name, relation->description)
                          << '\n';
            }
            return EXIT_SUCCESS;
        }

        if (args.size() >= 4 && args[0] == "relation" && args[1] == "add") {
            neurofs::RelationDefinition definition{args[2], "", "", "asserted",
                                                   "positive", "directed", "", false, ""};
            bool commit = false;
            for (std::size_t index = 3; index < args.size();) {
                const std::string& option = args[index];
                if (option == "--commit") {
                    commit = true;
                    ++index;
                    continue;
                }
                if (option == "--transitive") {
                    definition.transitive = true;
                    ++index;
                    continue;
                }
                if (index + 1 >= args.size()) {
                    throw std::invalid_argument("missing value for " + option);
                }
                const std::string& value = args[index + 1];
                if (option == "--family") {
                    definition.family = value;
                } else if (option == "--base") {
                    definition.base_relation = value;
                } else if (option == "--description") {
                    definition.description = value;
                } else if (option == "--modality") {
                    definition.modality = value;
                } else if (option == "--polarity") {
                    definition.polarity = value;
                } else if (option == "--direction") {
                    definition.directionality = value;
                } else if (option == "--inverse") {
                    definition.inverse_relation = value;
                } else {
                    throw std::invalid_argument("unknown option: " + option);
                }
                index += 2;
            }
            if (!commit) {
                throw std::invalid_argument(
                    "adding a new relation requires explicit --commit after review");
            }
            const auto relation = database.add_relation_definition(definition);
            if (json_output) {
                std::cout << "{\"committed\":true,\"relation\":";
                print_relation_json(relation);
                std::cout << "}\n";
            } else {
                std::cout << text("added relation ", "Relation angelegt ") << relation.name << text(" family=", " Familie=")
                          << relation.family << text(" base=", " Basis=") << relation.base_relation << '\n';
            }
            return EXIT_SUCCESS;
        }

        if (args.size() == 4 && args[0] == "node" && args[1] == "create") {
            const auto node = database.create_node(args[2], args[3]);
            if (json_output) {
                print_node_json(node);
            } else {
                std::cout << text("created node ", "Knoten angelegt ") << node.id << " [" << node.type << "] "
                          << node.name << '\n';
            }
            return EXIT_SUCCESS;
        }

        if (args.size() == 4 && args[0] == "node" && args[1] == "get-or-create") {
            const auto node = database.get_or_create_node(args[2], args[3]);
            if (json_output) {
                print_node_json(node);
            } else {
                std::cout << text("node ", "Knoten ") << node.id << " [" << node.type << "] " << node.name
                          << '\n';
            }
            return EXIT_SUCCESS;
        }

        if (args.size() == 4 && args[0] == "node" && args[1] == "find") {
            const auto node = database.find_node(args[2], args[3]);
            if (!node) {
                throw std::invalid_argument("node does not exist");
            }
            if (json_output) {
                print_node_json(*node);
            } else {
                std::cout << text("node ", "Knoten ") << node->id << " [" << node->type << "] " << node->name
                          << '\n';
            }
            return EXIT_SUCCESS;
        }

        if ((args.size() == 3 || args.size() == 5) && args[0] == "node" &&
            args[1] == "resolve") {
            std::optional<std::string> type;
            if (args.size() == 5) {
                if (args[3] != "--type") {
                    throw std::invalid_argument("unknown option: " + args[3]);
                }
                type = args[4];
            }
            const auto resolutions = database.resolve_nodes(args[2], type);
            if (json_output) {
                std::cout << '[';
                for (std::size_t index = 0; index < resolutions.size(); ++index) {
                    if (index != 0) {
                        std::cout << ',';
                    }
                    print_resolution_json(resolutions[index]);
                }
                std::cout << "]\n";
            } else if (resolutions.empty()) {
                std::cout << text("no matching node\n", "Kein passender Knoten\n");
            } else {
                for (const auto& resolution : resolutions) {
                    std::cout << text("node ", "Knoten ") << resolution.node.id << " ["
                              << resolution.node.type << "] " << resolution.node.name
                              << text(" via=", " über=") << text.detail(resolution.match_kind);
                    if (!resolution.alias_kind.empty()) {
                        std::cout << text(" alias_kind=", " Aliasart=") << resolution.alias_kind;
                    }
                    std::cout << '\n';
                }
            }
            return EXIT_SUCCESS;
        }

        if ((args.size() == 5 || args.size() == 7) && args[0] == "node" &&
            args[1] == "alias" && args[2] == "add") {
            std::string kind = "synonym";
            if (args.size() == 7) {
                if (args[5] != "--kind") {
                    throw std::invalid_argument("unknown option: " + args[5]);
                }
                kind = args[6];
            }
            const auto alias =
                database.add_node_alias(parse_id(args[3], "node-id"), args[4], kind);
            if (json_output) {
                print_alias_json(alias);
                std::cout << '\n';
            } else {
                std::cout << text("alias ", "Alias ") << alias.id << text(" node=", " Knoten=") << alias.node_id
                          << text(" kind=", " Art=") << alias.kind << text(" name=", " Name=") << alias.alias << '\n';
            }
            return EXIT_SUCCESS;
        }

        if (args.size() == 4 && args[0] == "node" && args[1] == "alias" &&
            args[2] == "list") {
            const auto aliases =
                database.list_node_aliases(parse_id(args[3], "node-id"));
            if (json_output) {
                std::cout << '[';
                for (std::size_t index = 0; index < aliases.size(); ++index) {
                    if (index != 0) {
                        std::cout << ',';
                    }
                    print_alias_json(aliases[index]);
                }
                std::cout << "]\n";
            } else {
                for (const auto& alias : aliases) {
                    std::cout << alias.id << '\t' << alias.kind << '\t' << alias.alias
                              << '\n';
                }
            }
            return EXIT_SUCCESS;
        }

        if (args.size() == 3 && args[0] == "node" && args[1] == "duplicate" &&
            args[2] == "list") {
            const auto groups = database.audit_node_duplicates();
            if (json_output) {
                std::cout << '[';
                for (std::size_t index = 0; index < groups.size(); ++index) {
                    if (index != 0) {
                        std::cout << ',';
                    }
                    print_duplicate_group_json(groups[index]);
                }
                std::cout << "]\n";
            } else if (groups.empty()) {
                std::cout << text("no cross-type duplicate names\n", "Keine typübergreifenden Namensdubletten\n");
            } else {
                for (const auto& group : groups) {
                    std::cout << group.resolution_key;
                    for (const auto& node : group.nodes) {
                        std::cout << '\t' << node.id << '[' << node.type << "] "
                                  << node.name;
                    }
                    std::cout << '\n';
                }
            }
            return EXIT_SUCCESS;
        }

        if (args.size() >= 4 && args.size() <= 6 && args[0] == "node" &&
            args[1] == "merge") {
            bool commit = false;
            bool allow_cross_type = false;
            for (std::size_t index = 4; index < args.size(); ++index) {
                if (args[index] == "--commit") {
                    if (commit) {
                        throw std::invalid_argument("duplicate option: --commit");
                    }
                    commit = true;
                } else if (args[index] == "--allow-cross-type") {
                    if (allow_cross_type) {
                        throw std::invalid_argument(
                            "duplicate option: --allow-cross-type");
                    }
                    allow_cross_type = true;
                } else {
                    throw std::invalid_argument("unknown option: " + args[index]);
                }
            }
            const auto plan = database.merge_nodes(parse_id(args[2], "source-id"),
                                                   parse_id(args[3], "target-id"),
                                                   commit,
                                                   allow_cross_type);
            if (json_output) {
                print_merge_json(plan);
                std::cout << '\n';
            } else {
                std::cout << (plan.committed ? text("merged", "Zusammengeführt") : text("merge preview", "Vorschau der Zusammenführung"))
                          << text(" source=", " Quelle=") << plan.source.id << text(" target=", " Ziel=") << plan.target.id
                          << text(" edges=", " Kanten=") << plan.incident_edges
                          << text(" duplicates=", " Dubletten=") << plan.duplicate_edges
                          << text(" cross_type=", " typübergreifend=") << (plan.cross_type ? text("yes", "ja") : text("no", "nein"))
                          << text(" cross_type_allowed=", " Typwechsel_erlaubt=")
                          << (plan.cross_type_allowed ? text("yes", "ja") : text("no", "nein"))
                          << text(" can_commit=", " Übernahme_möglich=") << (plan.can_commit ? text("yes", "ja") : text("no", "nein"));
                if (!plan.reason.empty()) {
                    std::cout << text(" reason=", " Grund=") << text.detail(plan.reason);
                }
                std::cout << '\n';
            }
            return EXIT_SUCCESS;
        }

        if (args.size() == 3 && args[0] == "node" && args[1] == "repair" &&
            args[2] == "list") {
            const auto plans = database.audit_node_repairs();
            if (json_output) {
                std::cout << '[';
                for (std::size_t index = 0; index < plans.size(); ++index) {
                    if (index != 0) {
                        std::cout << ',';
                    }
                    print_repair_json(plans[index]);
                }
                std::cout << "]\n";
            } else {
                for (const auto& plan : plans) {
                    std::cout << plan.node.id << '\t' << plan.node.name << " -> "
                              << plan.proposed_name << '\t' << plan.action << '\n';
                }
            }
            return EXIT_SUCCESS;
        }

        if ((args.size() == 3 || args.size() == 4) && args[0] == "node" &&
            args[1] == "repair") {
            const bool commit = args.size() == 4 && args[3] == "--commit";
            if (args.size() == 4 && !commit) {
                throw std::invalid_argument("unknown option: " + args[3]);
            }
            const auto plan =
                database.repair_node(parse_id(args[2], "node-id"), commit);
            if (json_output) {
                print_repair_json(plan);
                std::cout << '\n';
            } else {
                std::cout << (plan.committed ? text("repaired", "Repariert") : text("repair preview", "Reparaturvorschau"))
                          << text(" node=", " Knoten=") << plan.node.id << " " << plan.node.name << " -> "
                          << plan.proposed_name << text(" action=", " Aktion=") << plan.action
                          << text(" can_commit=", " Übernahme_möglich=") << (plan.can_commit ? text("yes", "ja") : text("no", "nein"));
                if (!plan.reason.empty()) {
                    std::cout << text(" reason=", " Grund=") << text.detail(plan.reason);
                }
                std::cout << '\n';
            }
            return EXIT_SUCCESS;
        }

        if (args.size() >= 5 && args[0] == "link" && args[1] == "create") {
            const auto source = parse_id(args[2], "source-id");
            const auto target = parse_id(args[3], "target-id");
            const std::string relation = args[4];
            double weight = 1.0;
            double confidence = 1.0;

            for (std::size_t index = 5; index < args.size();) {
                if (index + 1 >= args.size()) {
                    throw std::invalid_argument("missing value for " + args[index]);
                }
                if (args[index] == "--weight") {
                    weight = parse_number(args[index + 1], "weight");
                } else if (args[index] == "--confidence") {
                    confidence = parse_number(args[index + 1], "confidence");
                } else {
                    throw std::invalid_argument("unknown option: " + args[index]);
                }
                index += 2;
            }

            const auto edge = database.create_link(source, target, relation, weight, confidence);
            if (json_output) {
                std::cout << "{\"id\":" << edge.id
                          << ",\"source_node_id\":" << edge.source_node_id
                          << ",\"target_node_id\":" << edge.target_node_id
                          << ",\"relation\":" << json_string(edge.relation)
                  << ",\"qualifiers\":" << edge.qualifiers
                          << ",\"weight\":" << edge.weight
                          << ",\"confidence\":" << edge.confidence << "}\n";
            } else {
                std::cout << text("created edge ", "Kante angelegt ") << edge.id << ": " << edge.source_node_id << " -["
                          << edge.relation << "]-> " << edge.target_node_id << text(" weight=", " Gewicht=")
                          << edge.weight << text(" confidence=", " Konfidenz=") << edge.confidence << '\n';
            }
            return EXIT_SUCCESS;
        }

        if (args.size() >= 4 && args[0] == "source" && args[1] == "get-or-create") {
            std::string display_name;
            std::string independence_key;
            double reliability = 1.0;
            for (std::size_t index = 4; index < args.size();) {
                if (index + 1 >= args.size()) {
                    throw std::invalid_argument("missing value for " + args[index]);
                }
                if (args[index] == "--name") {
                    display_name = args[index + 1];
                } else if (args[index] == "--independence-key") {
                    independence_key = args[index + 1];
                } else if (args[index] == "--reliability") {
                    reliability = parse_number(args[index + 1], "reliability");
                } else {
                    throw std::invalid_argument("unknown option: " + args[index]);
                }
                index += 2;
            }
            const auto source = database.get_or_create_source(
                args[2], args[3], display_name, independence_key, reliability);
            if (json_output) {
                print_source_json(source);
            } else {
                std::cout << text("source ", "Quelle ") << source.id << ' ' << source.kind << ' '
                          << source.locator << text(" reliability=", " Zuverlässigkeit=") << source.reliability
                          << text(" independence_key=", " Ursprungsschlüssel=") << source.independence_key << '\n';
            }
            return EXIT_SUCCESS;
        }

        if (args.size() == 4 && args[0] == "source" && args[1] == "reliability") {
            const auto source_id = parse_id(args[2], "source-id");
            const double reliability = parse_number(args[3], "reliability");
            const auto source = database.set_source_reliability(source_id, reliability);
            if (json_output) {
                print_source_json(source);
            } else {
                std::cout << text("source ", "Quelle ") << source.id << text(" reliability=", " Zuverlässigkeit=") << source.reliability
                          << '\n';
            }
            return EXIT_SUCCESS;
        }

        if (args.size() == 5 && args[0] == "item" && args[1] == "get-or-create") {
            const auto source_id = parse_id(args[2], "source-id");
            const auto item =
                database.get_or_create_information_item(source_id, args[3], args[4]);
            if (json_output) {
                print_item_json(item);
            } else {
                std::cout << text("item ", "Eintrag ") << item.id << text(" source=", " Quelle=") << item.source_id
                          << text(" ref=", " Referenz=") << item.external_ref << text(" hash=", " Hash=") << item.content_hash
                          << '\n';
            }
            return EXIT_SUCCESS;
        }

        if ((args.size() == 7 || args.size() == 9) && args[0] == "evidence" &&
            args[1] == "observe") {
            const auto item_id = parse_id(args[2], "item-id");
            const auto source_node_id = parse_id(args[3], "source-node-id");
            const auto target_node_id = parse_id(args[4], "target-node-id");
            const auto stance = parse_stance(args[6]);
            double confidence = 1.0;
            if (args.size() == 9) {
                if (args[7] != "--confidence") {
                    throw std::invalid_argument("unknown option: " + args[7]);
                }
                confidence = parse_number(args[8], "confidence");
            }
            const auto observation = database.observe(
                item_id, source_node_id, target_node_id, args[5], stance, confidence);
            if (json_output) {
                std::cout << "{\"evidence_id\":" << observation.evidence.id
                          << ",\"edge_id\":" << observation.edge.id
                          << ",\"stance\":"
                          << json_string(stance_name(observation.evidence.stance))
                          << ",\"weight\":" << observation.edge.weight
                          << ",\"confidence\":" << observation.edge.confidence
                          << ",\"support_count\":" << observation.summary.support_count
                          << ",\"contradiction_count\":"
                          << observation.summary.contradiction_count
                          << ",\"independence_groups\":"
                          << observation.summary.independence_groups << "}\n";
            } else {
                std::cout << text("evidence ", "Belege ") << observation.evidence.id
                          << text(" edge=", " Kante=") << observation.edge.id
                          << text(" stance=", " Belegwirkung=") << stance_name(observation.evidence.stance)
                          << text(" weight=", " Gewicht=") << observation.edge.weight
                          << text(" confidence=", " Konfidenz=") << observation.edge.confidence
                          << text(" support=", " Bestätigungen=") << observation.summary.support_count
                          << text(" contradict=", " Widersprüche=") << observation.summary.contradiction_count << '\n';
            }
            return EXIT_SUCCESS;
        }

        if (args.size() == 3 && args[0] == "evidence" && args[1] == "list") {
            const auto edge_id = parse_id(args[2], "edge-id");
            const auto evidence = database.list_evidence(edge_id);
            if (json_output) {
                std::cout << '[';
                for (std::size_t index = 0; index < evidence.size(); ++index) {
                    const auto& item = evidence[index];
                    if (index != 0) {
                        std::cout << ',';
                    }
                    std::cout << "{\"id\":" << item.id << ",\"edge_id\":" << item.edge_id
                              << ",\"information_item_id\":" << item.information_item_id
                              << ",\"stance\":" << json_string(stance_name(item.stance))
                              << ",\"extraction_confidence\":"
                              << item.extraction_confidence << ",\"created_at\":"
                              << json_string(item.created_at) << '}';
                }
                std::cout << "]\n";
            } else {
                for (const auto& item : evidence) {
                    std::cout << item.id << '\t' << text("item=", "Eintrag=") << item.information_item_id
                              << '\t' << text("stance=", "Belegwirkung=") << stance_name(item.stance)
                              << '\t' << text("confidence=", "Konfidenz=") << item.extraction_confidence << '\n';
                }
            }
            return EXIT_SUCCESS;
        }

        if (args.size() == 3 && args[0] == "evidence" && args[1] == "explain") {
            const auto edge_id = parse_id(args[2], "edge-id");
            const auto details = database.list_evidence_details(edge_id);
            if (json_output) {
                std::cout << '[';
                for (std::size_t index = 0; index < details.size(); ++index) {
                    const auto& detail = details[index];
                    if (index != 0) {
                        std::cout << ',';
                    }
                    std::cout << "{\"evidence_id\":" << detail.evidence.id
                              << ",\"edge_id\":" << detail.evidence.edge_id
                              << ",\"stance\":"
                              << json_string(stance_name(detail.evidence.stance))
                              << ",\"extraction_confidence\":"
                              << detail.evidence.extraction_confidence
                              << ",\"information_item_id\":" << detail.item.id
                              << ",\"external_ref\":" << json_string(detail.item.external_ref)
                              << ",\"content_hash\":" << json_string(detail.item.content_hash)
                              << ",\"source_id\":" << detail.source.id
                              << ",\"source_kind\":" << json_string(detail.source.kind)
                              << ",\"source_locator\":" << json_string(detail.source.locator)
                              << ",\"source_name\":"
                              << json_string(detail.source.display_name)
                              << ",\"independence_key\":"
                              << json_string(detail.source.independence_key)
                              << ",\"source_reliability\":" << detail.source.reliability
                              << '}';
                }
                std::cout << "]\n";
            } else {
                for (const auto& detail : details) {
                    std::cout << detail.evidence.id << '\t'
                              << text("stance=", "Belegwirkung=") << stance_name(detail.evidence.stance) << '\t'
                              << text("confidence=", "Konfidenz=") << detail.evidence.extraction_confidence << '\t'
                              << text("source=", "Quelle=") << detail.source.kind << ':' << detail.source.locator
                              << '\t' << text("ref=", "Referenz=") << detail.item.external_ref << '\n';
                }
            }
            return EXIT_SUCCESS;
        }

        if ((args.size() == 3 || args.size() == 4) && args[0] == "learn" &&
            args[1] == "batch") {
            const bool commit = args.size() == 4 && args[3] == "--commit";
            if (args.size() == 4 && !commit) {
                throw std::invalid_argument("unknown option: " + args[3]);
            }
            const auto request = read_learn_manifest(args[2]);
            const auto report = database.learn_batch(request, commit);
            if (json_output) {
                print_learn_report_json(report);
            } else {
                std::cout << (report.committed ? text("learn batch committed", "Lernplan gespeichert") : text("learn batch preview", "Lernplan-Vorschau"))
                          << text(": claims=", ": Aussagen=") << report.claims.size()
                          << text(" new_nodes=", " neue_Knoten=") << report.new_nodes
                          << text(" new_edges=", " neue_Kanten=") << report.new_edges
                          << text(" new_evidence=", " neue_Belege=") << report.new_evidence
                          << text(" strengthened=", " verstärkt=") << report.strengthened
                          << text(" weakened=", " abgeschwächt=") << report.weakened
                          << text(" unchanged=", " unverändert=") << report.unchanged << '\n';
                if (!report.committed) {
                    std::cout << text("no changes written; repeat with --commit to learn\n", "Nichts gespeichert. Zum Lernen mit --commit wiederholen.\n");
                }
                for (const auto& result : report.claims) {
                    std::cout << result.subject.name << ' ' << result.observation.edge.relation
                              << ' ' << result.object.name << text(" qualifiers=", " Einschränkungen=") << result.observation.edge.qualifiers << " -> " << text.detail(result.change)
                              << text(" confidence=", " Konfidenz=") << result.observation.edge.confidence << '\n';
                }
            }
            return EXIT_SUCCESS;
        }

        if (args.size() >= 3 && args[0] == "learn" && args[1] == "rollback") {
            const auto item_id = parse_id(args[2], "item-id");
            neurofs::SourceId source_id = 0;
            std::int64_t expected_evidence = -1;
            std::int64_t expected_new_edges = -1;
            std::int64_t expected_new_nodes = -1;
            bool remove_source = false;
            bool commit = false;
            std::vector<std::string> removable_relations;
            for (std::size_t index = 3; index < args.size();) {
                const std::string& option = args[index];
                if (option == "--commit") {
                    commit = true;
                    ++index;
                    continue;
                }
                if (option == "--remove-source") {
                    remove_source = true;
                    ++index;
                    continue;
                }
                if (index + 1 >= args.size()) {
                    throw std::invalid_argument("missing value for " + option);
                }
                const std::string& value = args[index + 1];
                if (option == "--source-id") {
                    source_id = parse_id(value, "source-id");
                } else if (option == "--expected-evidence") {
                    expected_evidence =
                        parse_nonnegative_integer(value, "expected-evidence");
                } else if (option == "--expected-new-edges") {
                    expected_new_edges =
                        parse_nonnegative_integer(value, "expected-new-edges");
                } else if (option == "--expected-new-nodes") {
                    expected_new_nodes =
                        parse_nonnegative_integer(value, "expected-new-nodes");
                } else if (option == "--remove-relation") {
                    removable_relations.push_back(value);
                } else {
                    throw std::invalid_argument("unknown option: " + option);
                }
                index += 2;
            }
            if (source_id <= 0 || expected_evidence < 0 || expected_new_edges < 0 ||
                expected_new_nodes < 0) {
                throw std::invalid_argument(
                    "learn rollback requires --source-id, --expected-evidence, "
                    "--expected-new-edges, and --expected-new-nodes");
            }
            const auto report = database.rollback_learning_item(
                item_id, source_id, expected_evidence, expected_new_edges,
                expected_new_nodes, remove_source, removable_relations, commit);
            if (json_output) {
                print_learn_rollback_json(report);
            } else {
                std::cout << (report.committed ? text("learning rollback committed", "Lernvorgang zurückgenommen")
                                               : text("learning rollback preview", "Vorschau der Rücknahme"))
                          << text(": evidence=", ": Belege=") << report.evidence_removed
                          << text(" edges_removed=", " entfernte_Kanten=") << report.edges_removed
                          << text(" edges_recomputed=", " neu_berechnete_Kanten=") << report.edges_recomputed
                          << text(" nodes_removed=", " entfernte_Knoten=") << report.nodes_removed
                          << text(" source_removed=", " Quelle_entfernt=") << (report.source_removed ? text("yes", "ja") : text("no", "nein"))
                          << '\n';
                if (!report.committed) {
                    std::cout << text("no changes written; repeat with --commit to roll back\n", "Nichts geändert. Zur Rücknahme mit --commit wiederholen.\n");
                }
            }
            return EXIT_SUCCESS;
        }

        if (args.size() >= 2 && args[0] == "recall") {
            const auto node_id = parse_id(args[1], "node-id");
            int depth = 1;
            std::size_t limit = 0;
            double min_score = 0.0;
            std::string trace_path;
            for (std::size_t index = 2; index < args.size();) {
                if (index + 1 >= args.size()) {
                    throw std::invalid_argument("missing value for " + args[index]);
                }
                if (args[index] == "--depth") {
                    const auto parsed_depth = parse_id(args[index + 1], "depth");
                    if (parsed_depth >
                        static_cast<std::int64_t>(std::numeric_limits<int>::max())) {
                        throw std::invalid_argument("depth is too large");
                    }
                    depth = static_cast<int>(parsed_depth);
                } else if (args[index] == "--limit") {
                    limit = static_cast<std::size_t>(parse_id(args[index + 1], "limit"));
                } else if (args[index] == "--min-score") {
                    min_score = parse_number(args[index + 1], "min-score");
                    if (!std::isfinite(min_score) || min_score < 0.0) {
                        throw std::invalid_argument(
                            "min-score must be a finite non-negative number");
                    }
                } else if (args[index] == "--trace") {
                    trace_path = args[index + 1];
                } else {
                    throw std::invalid_argument("unknown option: " + args[index]);
                }
                index += 2;
            }
            std::unique_ptr<TraversalTraceWriter> trace;
            neurofs::TraversalObserver observer;
            if (!trace_path.empty()) {
                trace = std::make_unique<TraversalTraceWriter>(trace_path, "recall", node_id);
                observer = [&trace](const neurofs::TraversalEvent& event) {
                    trace->record(event);
                };
            }
            const auto results = database.recall(node_id, depth, limit, min_score, observer);
            if (trace) {
                trace->complete(results.size());
            }
            std::cout << std::setprecision(6);
            if (json_output) {
                std::cout << '[';
                for (std::size_t index = 0; index < results.size(); ++index) {
                    const auto& result = results[index];
                    const bool outgoing = result.edge.target_node_id == result.node.id;
                    if (index != 0) {
                        std::cout << ',';
                    }
                    std::cout << "{\"node_id\":" << result.node.id
                              << ",\"type\":" << json_string(result.node.type)
                              << ",\"name\":" << json_string(result.node.name)
                              << ",\"edge_id\":" << result.edge.id
                              << ",\"relation\":" << json_string(result.edge.relation)
                  << ",\"qualifiers\":" << result.edge.qualifiers
                              << ",\"direction\":" << json_string(outgoing ? "out" : "in")
                              << ",\"weight\":" << result.edge.weight
                              << ",\"confidence\":" << result.edge.confidence
                              << ",\"access_count\":" << result.edge.access_count
                              << ",\"score\":" << result.association_score
                              << ",\"depth\":" << result.depth << ",\"path_edge_ids\":[";
                    for (std::size_t path_index = 0; path_index < result.path.size();
                         ++path_index) {
                        if (path_index != 0) {
                            std::cout << ',';
                        }
                        std::cout << result.path[path_index].id;
                    }
                    std::cout << "]}";
                }
                std::cout << "]\n";
            } else {
                for (const auto& result : results) {
                    const bool outgoing = result.edge.target_node_id == result.node.id;
                    std::cout << result.node.id << '\t' << result.node.type << '\t'
                              << result.node.name << '\t' << (outgoing ? "->" : "<-")
                              << result.edge.relation << '\t' << text("weight=", "Gewicht=") << result.edge.weight
                              << '\t' << text("confidence=", "Konfidenz=") << result.edge.confidence << '\t'
                              << text("access_count=", "Zugriffe=") << result.edge.access_count << '\t'
                              << text("score=", "Wert=") << result.association_score << '\t'
                              << text("depth=", "Tiefe=") << result.depth << text(" qualifiers=", " Einschränkungen=") << result.edge.qualifiers << '\n';
                }
            }
            return EXIT_SUCCESS;
        }

        if (args.size() >= 2 && args[0] == "activate") {
            const auto node_id = parse_id(args[1], "node-id");
            neurofs::ActivationOptions options;
            std::string trace_path;
            for (std::size_t index = 2; index < args.size();) {
                if (index + 1 >= args.size()) {
                    throw std::invalid_argument("missing value for " + args[index]);
                }
                const std::string& option = args[index];
                const std::string& value = args[index + 1];
                if (option == "--depth") {
                    const auto parsed_depth = parse_id(value, "depth");
                    if (parsed_depth >
                        static_cast<std::int64_t>(std::numeric_limits<int>::max())) {
                        throw std::invalid_argument("depth is too large");
                    }
                    options.max_depth = static_cast<int>(parsed_depth);
                } else if (option == "--limit") {
                    options.limit = static_cast<std::size_t>(parse_id(value, "limit"));
                } else if (option == "--min-score") {
                    options.min_score = parse_number(value, "min-score");
                } else if (option == "--budget") {
                    options.activation_budget =
                        static_cast<std::size_t>(parse_id(value, "budget"));
                } else if (option == "--family") {
                    options.relation_family = value;
                } else if (option == "--direction") {
                    options.direction = parse_activation_direction(value);
                } else if (option == "--recency-half-life-days") {
                    options.recency_half_life_days =
                        parse_number(value, "recency-half-life-days");
                } else if (option == "--trace") {
                    trace_path = value;
                } else {
                    throw std::invalid_argument("unknown option: " + option);
                }
                index += 2;
            }

            std::unique_ptr<TraversalTraceWriter> trace;
            if (!trace_path.empty()) {
                trace = std::make_unique<TraversalTraceWriter>(trace_path, "activate", node_id);
                options.observer = [&trace](const neurofs::TraversalEvent& event) {
                    trace->record(event);
                };
            }
            const auto report = database.activate(node_id, options);
            if (trace) {
                trace->complete(report.results.size(), report.budget_exhausted);
            }
            std::cout << std::setprecision(6);
            if (json_output) {
                std::cout << "{\"root_node_id\":" << report.root_node_id
                          << ",\"activation_budget\":" << report.activation_budget
                          << ",\"evaluated_edges\":" << report.evaluated_edges
                          << ",\"budget_exhausted\":"
                          << (report.budget_exhausted ? "true" : "false")
                          << ",\"relation_family\":"
                          << json_string(options.relation_family)
                          << ",\"direction\":"
                          << json_string(activation_direction_name(options.direction))
                          << ",\"recency_half_life_days\":"
                          << options.recency_half_life_days << ",\"results\":[";
                for (std::size_t index = 0; index < report.results.size(); ++index) {
                    const auto& result = report.results[index];
                    const auto& terminal = result.path.back();
                    if (index != 0) {
                        std::cout << ',';
                    }
                    std::cout << "{\"node_id\":" << result.node.id
                              << ",\"type\":" << json_string(result.node.type)
                              << ",\"name\":" << json_string(result.node.name)
                              << ",\"edge_id\":" << terminal.edge.id
                              << ",\"relation\":" << json_string(terminal.edge.relation)
                  << ",\"qualifiers\":" << terminal.edge.qualifiers
                              << ",\"direction\":"
                              << json_string(terminal.outgoing ? "out" : "in")
                              << ",\"weight\":" << terminal.edge.weight
                              << ",\"confidence\":" << terminal.edge.confidence
                              << ",\"relation_family\":"
                              << json_string(terminal.relation_family)
                              << ",\"modality\":" << json_string(terminal.modality)
                              << ",\"score\":" << result.activation_score
                              << ",\"depth\":" << result.depth
                              << ",\"path_edge_ids\":[";
                    for (std::size_t path_index = 0; path_index < result.path.size();
                         ++path_index) {
                        if (path_index != 0) {
                            std::cout << ',';
                        }
                        std::cout << result.path[path_index].edge.id;
                    }
                    std::cout << "],\"path\":[";
                    for (std::size_t path_index = 0; path_index < result.path.size();
                         ++path_index) {
                        const auto& step = result.path[path_index];
                        if (path_index != 0) {
                            std::cout << ',';
                        }
                        std::cout << "{\"edge_id\":" << step.edge.id
                                  << ",\"source_node_id\":" << step.edge.source_node_id
                                  << ",\"target_node_id\":" << step.edge.target_node_id
                                  << ",\"relation\":" << json_string(step.edge.relation)
                  << ",\"qualifiers\":" << step.edge.qualifiers
                                  << ",\"direction\":"
                                  << json_string(step.outgoing ? "out" : "in")
                                  << ",\"weight\":" << step.edge.weight
                                  << ",\"confidence\":" << step.edge.confidence
                                  << ",\"relation_family\":"
                                  << json_string(step.relation_family)
                                  << ",\"modality\":" << json_string(step.modality)
                                  << ",\"modality_factor\":" << step.modality_factor
                                  << ",\"age_days\":" << step.age_days
                                  << ",\"recency_factor\":" << step.recency_factor
                                  << ",\"edge_factor\":" << step.edge_factor
                                  << ",\"access_count\":" << step.edge.access_count
                                  << '}';
                    }
                    std::cout << "]}";
                }
                std::cout << "]}\n";
            } else {
                std::cout << text("activation root=", "Aktivierung Startknoten=") << report.root_node_id
                          << text(" evaluated=", " geprüft=") << report.evaluated_edges << '/'
                          << report.activation_budget
                          << text(" budget_exhausted=", " Budget_ausgeschöpft=")
                          << (report.budget_exhausted ? text("yes", "ja") : text("no", "nein")) << '\n';
                for (const auto& result : report.results) {
                    const auto& terminal = result.path.back();
                    std::cout << result.node.id << '\t' << result.node.type << '\t'
                              << result.node.name << '\t'
                              << (terminal.outgoing ? "->" : "<-")
                              << terminal.edge.relation << '\t'
                              << text("family=", "Familie=") << terminal.relation_family << '\t'
                              << text("modality=", "Modalität=") << terminal.modality << '\t'
                              << text("score=", "Wert=") << result.activation_score << '\t'
                              << text("depth=", "Tiefe=") << result.depth << text(" qualifiers=", " Einschränkungen=") << terminal.edge.qualifiers << '\n';
                }
            }
            return EXIT_SUCCESS;
        }

        if (args.size() == 2 && args[0] == "database" && args[1] == "stats") {
            const auto stats = database.database_stats();
            if (json_output) {
                print_stats_json(stats);
            } else {
                std::cout << text("schema=", "Schema=") << stats.schema_version
                          << text(" nodes=", " Knoten=") << stats.node_count << text(" edges=", " Kanten=") << stats.edge_count
                          << text(" sources=", " Quellen=") << stats.source_count
                          << text(" items=", " Einträge=") << stats.information_item_count
                          << text(" evidence=", " Belege=") << stats.evidence_count << '\n'
                          << text("database_bytes=", "Datenbank_Bytes=") << stats.file_bytes
                          << text(" wal_bytes=", " WAL_Bytes=") << stats.wal_bytes
                          << text(" reclaimable_bytes=", " freigebbare_Bytes=") << stats.reclaimable_bytes << '\n';
            }
            return EXIT_SUCCESS;
        }

        if (args.size() == 2 && args[0] == "database" && args[1] == "version") {
            if (json_output) {
                std::cout << "{\"schema_version\":" << database.schema_version()
                          << ",\"supported_schema_version\":"
                          << neurofs::kCurrentSchemaVersion << "}\n";
            } else {
                std::cout << text("schema_version=", "Schemaversion=") << database.schema_version()
                          << text(" supported_schema_version=", " unterstützte_Schemaversion=")
                          << neurofs::kCurrentSchemaVersion << '\n';
            }
            return EXIT_SUCCESS;
        }

        if ((args.size() == 2 || args.size() == 3) && args[0] == "database" &&
            args[1] == "check") {
            const bool full = args.size() == 3 && args[2] == "--full";
            if (args.size() == 3 && !full) {
                throw std::invalid_argument("unknown option: " + args[2]);
            }
            const auto report = database.check_integrity(full);
            if (json_output) {
                print_check_json(report);
            } else {
                std::cout << text("database check ", "Datenbankprüfung ") << (report.ok ? text("passed", "bestanden") : text("failed", "fehlgeschlagen"))
                          << text(": mode=", ": Modus=") << (report.full ? text("full", "vollständig") : text("quick", "schnell"))
                          << text(" schema=", " Schema=") << report.schema_version
                          << text(" foreign_key_violations=", " Fremdschlüsselverletzungen=")
                          << report.foreign_key_violations << '\n';
                for (const auto& message : report.messages) {
                    std::cout << "- " << text.detail(message) << '\n';
                }
            }
            return report.ok ? EXIT_SUCCESS : EXIT_FAILURE;
        }

        if (args.size() == 3 && args[0] == "database" && args[1] == "backup") {
            const auto report = database.backup(args[2]);
            if (json_output) {
                print_backup_json(report);
            } else {
                std::cout << text("database backup created: ", "Sicherung erstellt: ") << report.path
                          << text(" schema=", " Schema=") << report.schema_version
                          << text(" bytes=", " Bytes=") << report.file_bytes << '\n';
            }
            return EXIT_SUCCESS;
        }

        if ((args.size() == 3 || args.size() == 4) && args[0] == "database" &&
            args[1] == "restore") {
            const bool commit = args.size() == 4 && args[3] == "--commit";
            if (args.size() == 4 && !commit) {
                throw std::invalid_argument("unknown option: " + args[3]);
            }
            const auto report = database.restore(args[2], commit);
            if (json_output) {
                print_restore_json(report);
            } else if (report.committed) {
                std::cout << text("database restored from ", "Datenbank wiederhergestellt aus ") << report.source_path
                          << text(" schema=", " Schema=") << report.target_schema_version << '\n'
                          << text("safety backup retained at ", "Sicherheitskopie unter ") << report.safety_backup_path << '\n';
            } else {
                std::cout << text("restore preview: source=", "Wiederherstellungsvorschau: Quelle=") << report.source_path
                          << text(" source_schema=", " Quellschema=") << report.source_schema_version
                          << text(" can_commit=", " Übernahme_möglich=") << (report.can_commit ? text("yes", "ja") : text("no", "nein")) << '\n'
                          << text.detail(report.reason) << '\n';
                if (report.can_commit) {
                    std::cout << text("no changes written; repeat with --commit to restore\n", "Nichts geändert. Zur Wiederherstellung mit --commit wiederholen.\n");
                }
            }
            return report.can_commit ? EXIT_SUCCESS : EXIT_FAILURE;
        }

        if ((args.size() == 2 || args.size() == 3) && args[0] == "database" &&
            args[1] == "optimize") {
            const bool vacuum = args.size() == 3 && args[2] == "--vacuum";
            if (args.size() == 3 && !vacuum) {
                throw std::invalid_argument("unknown option: " + args[2]);
            }
            const auto stats = database.optimize(vacuum);
            if (json_output) {
                print_stats_json(stats);
            } else {
                std::cout << text("database optimized", "Datenbank optimiert") << (vacuum ? text(" and compacted", " und komprimiert") : "")
                          << text(": database_bytes=", ": Datenbank_Bytes=") << stats.file_bytes
                          << text(" reclaimable_bytes=", " freigebbare_Bytes=") << stats.reclaimable_bytes << '\n';
            }
            return EXIT_SUCCESS;
        }

        throw std::invalid_argument("invalid command; use --help for usage");
    } catch (const std::exception& error) {
        if (json_output) {
            std::cerr << "{\"error\":" << json_string(error.what()) << "}\n";
        } else {
            std::cerr << text("error: ", "Fehler: ") << text.detail(error.what()) << '\n';
        }
        return EXIT_FAILURE;
    }
}
