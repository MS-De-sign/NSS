#include "neurofs/database.hpp"

#include <sqlite3.h>

#include <algorithm>
#include <cctype>
#include <cmath>
#include <functional>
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
               created_at, last_access, access_count
        FROM edges WHERE id = ?;
    )sql");
    select.bind(1, id);
    if (!select.step_row()) {
        throw std::runtime_error("edge could not be read");
    }
    return read_edge(select.get(), 0);
}

}  // namespace

Database::Database(const std::string& path) {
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
            CHECK(source_node_id <> target_node_id),
            UNIQUE(source_node_id, target_node_id, relation)
        );

        CREATE INDEX IF NOT EXISTS idx_edges_source_weight
            ON edges(source_node_id, weight DESC);
        CREATE INDEX IF NOT EXISTS idx_edges_target_weight
            ON edges(target_node_id, weight DESC);
    )sql");

    if (!table_has_column(db_, "nodes", "normalized_name")) {
        execute(db_, "ALTER TABLE nodes ADD COLUMN normalized_name TEXT;");
    }

    std::vector<std::pair<NodeId, std::string>> names;
    {
        Statement select(db_, "SELECT id, name FROM nodes;");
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
    const std::string stored_relation = require_trimmed(relation, "relation");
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
        INSERT INTO edges(source_node_id, target_node_id, relation, weight, confidence)
        VALUES (?, ?, ?, ?, ?);
    )sql");
    insert.bind(1, source_node_id);
    insert.bind(2, target_node_id);
    insert.bind(3, stored_relation);
    insert.bind(4, weight);
    insert.bind(5, confidence);
    insert.step_done();
    return select_edge(db_, sqlite3_last_insert_rowid(db_));
}

std::vector<RecallResult> Database::recall(NodeId node_id, int max_depth) {
    if (max_depth < 1) {
        throw std::invalid_argument("depth must be at least 1");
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
                           e.weight, e.confidence, e.created_at, e.last_access, e.access_count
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

        std::unordered_set<EdgeId> accessed_edges;
        for (const auto& entry : best) {
            for (const auto& edge : entry.second.path) {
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

        std::vector<RecallResult> results;
        results.reserve(best.size());
        for (auto& entry : best) {
            Candidate& candidate = entry.second;
            for (Edge& edge : candidate.path) {
                edge = select_edge(db_, edge.id);
            }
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

        execute(db_, "COMMIT;");
        return results;
    } catch (...) {
        sqlite3_exec(db_, "ROLLBACK;", nullptr, nullptr, nullptr);
        throw;
    }
}

}  // namespace neurofs
