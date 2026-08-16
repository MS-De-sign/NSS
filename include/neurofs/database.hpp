#pragma once

#include <cstdint>
#include <string>
#include <vector>

struct sqlite3;

namespace neurofs {

using NodeId = std::int64_t;
using EdgeId = std::int64_t;

struct Node {
    NodeId id;
    std::string type;
    std::string name;
    std::string normalized_name;
};

struct Edge {
    EdgeId id;
    NodeId source_node_id;
    NodeId target_node_id;
    std::string relation;
    double weight;
    double confidence;
    std::string created_at;
    std::string last_access;
    std::int64_t access_count;
};

struct RecallResult {
    Node node;
    Edge edge;
    double association_score;
    int depth;
    std::vector<Edge> path;
};

class Database {
public:
    explicit Database(const std::string& path);
    ~Database();

    Database(const Database&) = delete;
    Database& operator=(const Database&) = delete;
    Database(Database&&) = delete;
    Database& operator=(Database&&) = delete;

    Node create_node(const std::string& type, const std::string& name);
    Node get_or_create_node(const std::string& type, const std::string& name);
    Edge create_link(NodeId source_node_id,
                     NodeId target_node_id,
                     const std::string& relation,
                     double weight = 1.0,
                     double confidence = 1.0);
    std::vector<RecallResult> recall(NodeId node_id, int depth = 1);

private:
    sqlite3* db_ = nullptr;

    void initialize_schema();
    bool node_exists(NodeId node_id) const;
};

}  // namespace neurofs

