#pragma once

#include <cstddef>
#include <cstdint>
#include <functional>
#include <optional>
#include <string>
#include <vector>

struct sqlite3;

namespace neurofs {

inline constexpr int kCurrentSchemaVersion = 2;

using NodeId = std::int64_t;
using EdgeId = std::int64_t;
using SourceId = std::int64_t;
using InformationItemId = std::int64_t;
using EvidenceId = std::int64_t;
using NodeAliasId = std::int64_t;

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
    double base_weight;
    double base_confidence;
    std::string qualifiers = "{}";
};

struct NodeAlias {
    NodeAliasId id;
    NodeId node_id;
    std::string alias;
    std::string normalized_alias;
    std::string kind;
    std::string created_at;
};

struct NodeResolution {
    Node node;
    std::string match_kind;
    std::string matched_text;
    std::string alias_kind;
};

struct NodeMergePlan {
    Node source;
    Node target;
    std::int64_t incident_edges;
    std::int64_t duplicate_edges;
    std::int64_t self_links;
    std::int64_t evidence_conflicts;
    bool cross_type;
    bool cross_type_allowed;
    bool can_commit;
    bool committed;
    std::string reason;
};

struct NodeDuplicateGroup {
    std::string resolution_key;
    std::vector<Node> nodes;
};

struct NodeRepairPlan {
    Node node;
    std::string proposed_name;
    std::string action;
    std::optional<Node> merge_target;
    bool can_commit;
    bool committed;
    std::string reason;
};

struct RelationDefinition {
    std::string name;
    std::string family;
    std::string base_relation;
    std::string modality;
    std::string polarity;
    std::string directionality;
    std::string inverse_relation;
    bool transitive;
    std::string description;
};

struct InformationSource {
    SourceId id;
    std::string kind;
    std::string locator;
    std::string display_name;
    std::string independence_key;
    double reliability;
    std::string created_at;
};

struct InformationItem {
    InformationItemId id;
    SourceId source_id;
    std::string external_ref;
    std::string content_hash;
    std::string observed_at;
};

enum class EvidenceStance : int {
    Contradict = -1,
    Support = 1,
};

struct Evidence {
    EvidenceId id;
    EdgeId edge_id;
    InformationItemId information_item_id;
    EvidenceStance stance;
    double extraction_confidence;
    std::string created_at;
};

struct EvidenceSummary {
    std::int64_t support_count;
    std::int64_t contradiction_count;
    std::int64_t independence_groups;
    double learned_association;
    double support_strength;
    double contradiction_strength;
};

struct ObservationResult {
    Edge edge;
    Evidence evidence;
    EvidenceSummary summary;
};

struct LearnClaim {
    std::string subject_type = "concept";
    std::string subject_name;
    std::string relation;
    std::string object_type = "concept";
    std::string object_name;
    EvidenceStance stance = EvidenceStance::Support;
    double extraction_confidence = 1.0;
    std::string qualifiers = "{}";
};

struct LearnBatchRequest {
    std::string source_kind;
    std::string source_locator;
    std::string source_name;
    std::string independence_key;
    double source_reliability = 1.0;
    std::string external_ref;
    std::string content_hash;
    std::vector<LearnClaim> claims;
};

struct LearnClaimResult {
    Node subject;
    Node object;
    ObservationResult observation;
    std::string change;
    double previous_weight;
    double previous_confidence;
};

struct LearnBatchReport {
    InformationSource source;
    InformationItem item;
    bool committed;
    bool source_created;
    bool item_created;
    std::int64_t new_nodes;
    std::int64_t new_edges;
    std::int64_t new_evidence;
    std::int64_t strengthened;
    std::int64_t weakened;
    std::int64_t unchanged;
    std::vector<LearnClaimResult> claims;
};

struct LearnRollbackReport {
    InformationItemId information_item_id;
    SourceId source_id;
    bool can_commit;
    bool committed;
    std::int64_t evidence_removed;
    std::int64_t edges_removed;
    std::int64_t edges_recomputed;
    std::int64_t nodes_removed;
    bool source_removed;
    std::vector<std::string> relations_removed;
    std::vector<std::string> relations_retained;
    std::string reason;
};

struct EvidenceDetail {
    Evidence evidence;
    InformationItem item;
    InformationSource source;
};

struct DatabaseStats {
    int schema_version;
    std::int64_t node_count;
    std::int64_t edge_count;
    std::int64_t source_count;
    std::int64_t information_item_count;
    std::int64_t evidence_count;
    std::int64_t page_size;
    std::int64_t page_count;
    std::int64_t free_page_count;
    std::int64_t allocated_bytes;
    std::int64_t reclaimable_bytes;
    std::int64_t file_bytes;
    std::int64_t wal_bytes;
};

struct DatabaseCheckReport {
    int schema_version;
    int supported_schema_version;
    bool full;
    bool ok;
    std::int64_t foreign_key_violations;
    std::vector<std::string> messages;
};

struct DatabaseBackupReport {
    std::string path;
    int schema_version;
    std::int64_t file_bytes;
};

struct DatabaseRestoreReport {
    std::string source_path;
    std::string safety_backup_path;
    int source_schema_version;
    int target_schema_version;
    bool can_commit;
    bool committed;
    std::string reason;
};

struct RecallResult {
    Node node;
    Edge edge;
    double association_score;
    int depth;
    std::vector<Edge> path;
};

struct TraversalEvent {
    Edge edge;
    NodeId from_node_id;
    Node node;
    double score;
    int depth;
    bool accepted;
};

using TraversalObserver = std::function<void(const TraversalEvent&)>;

enum class ActivationDirection {
    Both,
    Outgoing,
    Incoming,
};

struct ActivationOptions {
    int max_depth = 2;
    std::size_t limit = 20;
    double min_score = 0.05;
    std::size_t activation_budget = 256;
    std::string relation_family;
    ActivationDirection direction = ActivationDirection::Both;
    double recency_half_life_days = 0.0;
    bool update_access_metadata = true;
    TraversalObserver observer;
};

struct ActivationStep {
    Edge edge;
    bool outgoing;
    std::string relation_family;
    std::string modality;
    double modality_factor;
    double age_days;
    double recency_factor;
    double edge_factor;
};

struct ActivationResult {
    Node node;
    double activation_score;
    int depth;
    std::vector<ActivationStep> path;
};

struct ActivationReport {
    NodeId root_node_id;
    std::size_t activation_budget;
    std::size_t evaluated_edges;
    bool budget_exhausted;
    std::vector<ActivationResult> results;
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
    std::optional<Node> find_node(const std::string& type, const std::string& name) const;
    NodeAlias add_node_alias(NodeId node_id,
                             const std::string& alias,
                             const std::string& kind = "synonym");
    std::vector<NodeAlias> list_node_aliases(NodeId node_id) const;
    std::vector<NodeResolution> resolve_nodes(
        const std::string& name,
        const std::optional<std::string>& type = std::nullopt) const;
    NodeMergePlan merge_nodes(NodeId source_node_id,
                              NodeId target_node_id,
                              bool commit = false,
                              bool allow_cross_type = false);
    std::vector<NodeDuplicateGroup> audit_node_duplicates() const;
    std::vector<NodeRepairPlan> audit_node_repairs();
    NodeRepairPlan repair_node(NodeId node_id, bool commit = false);
    Edge create_link(NodeId source_node_id,
                     NodeId target_node_id,
                     const std::string& relation,
                     double weight = 1.0,
                     double confidence = 1.0);
    std::vector<RelationDefinition> list_relation_definitions() const;
    std::optional<RelationDefinition> find_relation_definition(
        const std::string& relation) const;
    RelationDefinition add_relation_definition(const RelationDefinition& definition);
    InformationSource get_or_create_source(const std::string& kind,
                                            const std::string& locator,
                                            const std::string& display_name = {},
                                            const std::string& independence_key = {},
                                            double reliability = 1.0);
    InformationSource set_source_reliability(SourceId source_id, double reliability);
    InformationItem get_or_create_information_item(SourceId source_id,
                                                     const std::string& external_ref,
                                                     const std::string& content_hash);
    ObservationResult observe(InformationItemId information_item_id,
                              NodeId source_node_id,
                              NodeId target_node_id,
                              const std::string& relation,
                              EvidenceStance stance,
                              double extraction_confidence = 1.0,
                              const std::string& qualifiers = "{}");
    LearnBatchReport learn_batch(const LearnBatchRequest& request, bool commit = false);
    LearnRollbackReport rollback_learning_item(
        InformationItemId information_item_id,
        SourceId expected_source_id,
        std::int64_t expected_evidence,
        std::int64_t expected_new_edges,
        std::int64_t expected_new_nodes,
        bool remove_source_if_unused,
        const std::vector<std::string>& removable_relations = {},
        bool commit = false);
    EvidenceSummary evidence_summary(EdgeId edge_id) const;
    std::vector<Evidence> list_evidence(EdgeId edge_id) const;
    std::vector<EvidenceDetail> list_evidence_details(EdgeId edge_id) const;
    std::vector<RecallResult> recall(NodeId node_id,
                                     int depth = 1,
                                     std::size_t limit = 0,
                                     double min_score = 0.0,
                                     const TraversalObserver& observer = {});
    ActivationReport activate(NodeId node_id,
                              const ActivationOptions& options = ActivationOptions{});
    int schema_version() const;
    DatabaseCheckReport check_integrity(bool full = false) const;
    DatabaseBackupReport backup(const std::string& destination_path) const;
    DatabaseRestoreReport restore(const std::string& source_path, bool commit = false);
    DatabaseStats database_stats() const;
    DatabaseStats optimize(bool vacuum = false);

private:
    sqlite3* db_ = nullptr;
    std::string path_;

    void initialize_schema();
    bool node_exists(NodeId node_id) const;
    Edge recompute_edge(EdgeId edge_id);
};

std::string canonicalize_relation(const std::string& relation);
std::string ensure_utf8(const std::string& value);

}  // namespace neurofs
