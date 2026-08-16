#include "neurofs/database.hpp"

#include <sqlite3.h>

#include <cmath>
#include <stdexcept>
#include <string>

namespace neurofs {
namespace {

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

void require_non_empty(const std::string& value, const char* field) {
    if (value.empty()) {
        throw std::invalid_argument(std::string(field) + " must not be empty");
    }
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
            name TEXT NOT NULL CHECK(length(trim(name)) > 0)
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
}

Node Database::create_node(const std::string& type, const std::string& name) {
    require_non_empty(type, "type");
    require_non_empty(name, "name");

    Statement statement(db_, "INSERT INTO nodes(type, name) VALUES (?, ?);");
    statement.bind(1, type);
    statement.bind(2, name);
    statement.step_done();
    return Node{sqlite3_last_insert_rowid(db_), type, name};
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
    require_non_empty(relation, "relation");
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
    insert.bind(3, relation);
    insert.bind(4, weight);
    insert.bind(5, confidence);
    insert.step_done();

    const EdgeId id = sqlite3_last_insert_rowid(db_);
    Statement select(db_, R"sql(
        SELECT id, source_node_id, target_node_id, relation, weight, confidence,
               created_at, last_access, access_count
        FROM edges WHERE id = ?;
    )sql");
    select.bind(1, id);
    if (!select.step_row()) {
        throw std::runtime_error("created edge could not be read");
    }
    return read_edge(select.get(), 0);
}

std::vector<RecallResult> Database::recall(NodeId node_id) {
    if (!node_exists(node_id)) {
        throw std::invalid_argument("node does not exist");
    }

    execute(db_, "BEGIN IMMEDIATE;");
    try {
        Statement update(db_, R"sql(
            UPDATE edges
            SET last_access = strftime('%Y-%m-%dT%H:%M:%fZ', 'now'),
                access_count = access_count + 1
            WHERE source_node_id = ? OR target_node_id = ?;
        )sql");
        update.bind(1, node_id);
        update.bind(2, node_id);
        update.step_done();

        Statement select(db_, R"sql(
            SELECT n.id, n.type, n.name,
                   e.id, e.source_node_id, e.target_node_id, e.relation,
                   e.weight, e.confidence, e.created_at, e.last_access, e.access_count
            FROM edges e
            JOIN nodes n ON n.id = CASE
                WHEN e.source_node_id = ? THEN e.target_node_id
                ELSE e.source_node_id
            END
            WHERE e.source_node_id = ? OR e.target_node_id = ?
            ORDER BY e.weight DESC, e.confidence DESC, n.id ASC;
        )sql");
        select.bind(1, node_id);
        select.bind(2, node_id);
        select.bind(3, node_id);

        std::vector<RecallResult> results;
        while (select.step_row()) {
            results.push_back(RecallResult{
                Node{sqlite3_column_int64(select.get(), 0),
                     text_column(select.get(), 1), text_column(select.get(), 2)},
                read_edge(select.get(), 3),
            });
        }
        execute(db_, "COMMIT;");
        return results;
    } catch (...) {
        sqlite3_exec(db_, "ROLLBACK;", nullptr, nullptr, nullptr);
        throw;
    }
}

}  // namespace neurofs

