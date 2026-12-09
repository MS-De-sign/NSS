#include "neurofs/database.hpp"

#include <sqlite3.h>

#include <algorithm>
#include <chrono>
#include <cmath>
#include <filesystem>
#include <functional>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

namespace {

int failures = 0;

std::filesystem::path unique_test_directory(const std::string& label) {
    const auto stamp = std::chrono::duration_cast<std::chrono::microseconds>(
                           std::chrono::steady_clock::now().time_since_epoch())
                           .count();
    const auto path = std::filesystem::temp_directory_path() /
                      ("neurofs-" + label + "-" + std::to_string(stamp));
    std::filesystem::create_directories(path);
    return path;
}

void check(bool condition, const std::string& message) {
    if (!condition) {
        ++failures;
        std::cerr << "FAIL: " << message << '\n';
    }
}

void check_close(double actual, double expected, const std::string& message) {
    check(std::abs(actual - expected) < 1e-9, message);
}

template <typename Exception>
void check_throws(const std::function<void()>& function, const std::string& message) {
    try {
        function();
        check(false, message);
    } catch (const Exception&) {
    } catch (...) {
        check(false, message + " (wrong exception type)");
    }
}

const neurofs::RecallResult* find_result(const std::vector<neurofs::RecallResult>& results,
                                        neurofs::NodeId node_id) {
    for (const auto& result : results) {
        if (result.node.id == node_id) {
            return &result;
        }
    }
    return nullptr;
}

void test_node_normalization_and_deduplication() {
    neurofs::Database db(":memory:");
    const auto first = db.get_or_create_node("concept", "  Feuer  ");
    const auto same = db.get_or_create_node("concept", "fEuEr");
    const auto other_type = db.get_or_create_node("word", "feuer");

    check(first.id == same.id, "trimmed, case-insensitive names resolve to one node");
    check(first.name == "  Feuer  " && same.name == "  Feuer  ",
          "the first display spelling is retained");
    check(first.normalized_name == "feuer", "normalized name is exposed");
    check(other_type.id != first.id, "node type remains part of concept identity");
    check_throws<std::invalid_argument>(
        [&] { db.create_node("concept", " FEUER "); },
        "node create cannot bypass normalized deduplication");
    check_throws<std::invalid_argument>(
        [&] { db.get_or_create_node("concept", "   "); },
        "whitespace-only names are rejected");
    const auto found = db.find_node("concept", " FEUER ");
    check(found && found->id == first.id, "find resolves normalized names without creating");
    check(!db.find_node("concept", "missing"), "find reports an unknown node");
}

void test_create_link() {
    neurofs::Database db(":memory:");
    const auto source = db.create_node("person", "Ada");
    const auto target = db.create_node("concept", "Computing");
    const auto edge = db.create_link(source.id, target.id, "pioneered", 2.5, 0.9);

    check(edge.source_node_id == source.id && edge.target_node_id == target.id,
          "edge endpoints are retained");
    check(edge.relation == "pioneered", "edge relation is retained");
    check_close(edge.weight, 2.5, "edge weight is retained");
    check_close(edge.confidence, 0.9, "edge confidence is retained");
    check(!edge.created_at.empty() && !edge.last_access.empty(),
          "edge timestamps are populated");
    check(edge.access_count == 0, "new edge access count starts at zero");

    check_throws<std::invalid_argument>(
        [&] { db.create_link(source.id, 9999, "missing"); },
        "link to missing node is rejected");
    check_throws<std::invalid_argument>(
        [&] { db.create_link(source.id, target.id, "invalid", 1.0, 1.1); },
        "confidence above one is rejected");
    check_throws<std::invalid_argument>(
        [&] { db.create_link(source.id, source.id, "self"); },
        "self-link is rejected");
}

void test_multi_hop_scores_and_sorting() {
    neurofs::Database db(":memory:");
    const auto root = db.create_node("concept", "Root");
    const auto direct = db.create_node("concept", "Direct");
    const auto second = db.create_node("concept", "Second");
    const auto medium = db.create_node("concept", "Medium");
    const auto third = db.create_node("concept", "Third");

    db.create_link(root.id, direct.id, "direct", 0.8, 0.5);
    db.create_link(direct.id, second.id, "second", 0.5, 0.8);
    db.create_link(root.id, medium.id, "medium", 0.3, 1.0);
    db.create_link(second.id, third.id, "third", 0.5, 1.0);

    const auto depth_one = db.recall(root.id);
    check(depth_one.size() == 2, "default recall remains depth one");
    check(depth_one[0].node.id == direct.id && depth_one[1].node.id == medium.id,
          "depth-one results sort by association score");

    const auto results = db.recall(root.id, 3);
    check(results.size() == 4, "multi-hop recall returns indirect nodes");
    check(results[0].node.id == direct.id && results[1].node.id == medium.id &&
              results[2].node.id == second.id && results[3].node.id == third.id,
          "all results are sorted by descending association score");

    const auto* direct_result = find_result(results, direct.id);
    const auto* second_result = find_result(results, second.id);
    const auto* third_result = find_result(results, third.id);
    check(direct_result && second_result && third_result, "expected score results exist");
    if (direct_result && second_result && third_result) {
        check_close(direct_result->association_score, 0.8 * 0.5,
                    "direct score has no depth decay");
        check_close(second_result->association_score, 0.8 * 0.5 * 0.5 * 0.8 * 0.85,
                    "depth-two score applies one decay");
        check_close(third_result->association_score,
                    0.8 * 0.5 * 0.5 * 0.8 * 0.5 * 0.85 * 0.85,
                    "depth-three score applies two decays");
        check(second_result->depth == 2 && second_result->path.size() == 2,
              "recall exposes path depth and edges");
    }
}

void test_cycle_avoidance_and_best_path() {
    neurofs::Database db(":memory:");
    const auto root = db.create_node("concept", "Root");
    const auto middle = db.create_node("concept", "Middle");
    const auto target = db.create_node("concept", "Target");

    const auto root_middle = db.create_link(root.id, middle.id, "via", 0.9, 1.0);
    const auto middle_target = db.create_link(middle.id, target.id, "strong", 0.9, 1.0);
    const auto direct_target = db.create_link(root.id, target.id, "weak", 0.2, 1.0);

    auto results = db.recall(root.id, 8);
    check(results.size() == 2, "a cyclic graph returns each target only once");
    const auto* target_result = find_result(results, target.id);
    check(target_result != nullptr, "target is recalled");
    if (target_result) {
        check_close(target_result->association_score, 0.9 * 0.9 * 0.85,
                    "best path replaces a weaker direct path");
        check(target_result->depth == 2 && target_result->path[0].id == root_middle.id &&
                  target_result->path[1].id == middle_target.id,
              "best path is retained");
    }

    results = db.recall(root.id, 8);
    const auto* middle_result = find_result(results, middle.id);
    target_result = find_result(results, target.id);
    check(middle_result && target_result, "cycle recall remains stable");
    if (middle_result && target_result) {
        check(middle_result->edge.access_count == 2 &&
                  target_result->path[0].access_count == 2 &&
                  target_result->path[1].access_count == 2,
              "edges on selected best paths are incremented once per recall");
        check(target_result->path.back().id != direct_target.id,
              "weaker traversed edge is not selected");
    }

    const auto from_target = db.recall(target.id);
    const auto* root_result = find_result(from_target, root.id);
    check(root_result && root_result->edge.id == direct_target.id &&
              root_result->edge.access_count == 1,
          "traversed edges outside selected best paths do not receive access metadata");
}

void test_generic_sources_and_information_items() {
    neurofs::Database db(":memory:");
    const auto source = db.get_or_create_source(
        " Website ", "https://example.test/data", "Example", "publisher:example", 0.8);
    const auto same = db.get_or_create_source(
        "website", "https://example.test/data", "Ignored", "other-key", 0.2);
    check(source.id == same.id, "source get-or-create is stable");
    check(source.kind == "website" && same.display_name == "Example",
          "source kind is normalized and first metadata is retained");
    check_close(source.reliability, 0.8, "source reliability is retained");

    const auto item =
        db.get_or_create_information_item(source.id, "article-1", "sha256:abc");
    const auto duplicate =
        db.get_or_create_information_item(source.id, "article-1", "sha256:abc");
    const auto revision =
        db.get_or_create_information_item(source.id, "article-1", "sha256:def");
    check(item.id == duplicate.id, "identical information items are deduplicated");
    check(revision.id != item.id, "a changed content hash creates a new revision");
    check_throws<std::invalid_argument>(
        [&] { db.get_or_create_information_item(9999, "missing", "hash"); },
        "information item requires an existing source");
}

void test_evidence_learning_and_identity_invariant() {
    neurofs::Database db(":memory:");
    const auto fire = db.create_node("concept", "Feuer");
    const auto warmth = db.create_node("concept", "Wärme");
    const auto heater = db.create_node("concept", "Heizung");

    const auto source_a = db.get_or_create_source(
        "document", "doc-a", "Document A", "publisher:a", 1.0);
    const auto source_b = db.get_or_create_source(
        "conversation", "conversation-b", "Conversation B", "speaker:b", 1.0);
    const auto item_a1 =
        db.get_or_create_information_item(source_a.id, "page-1", "hash-a1");
    const auto item_a2 =
        db.get_or_create_information_item(source_a.id, "page-2", "hash-a2");
    const auto item_b1 =
        db.get_or_create_information_item(source_b.id, "message-1", "hash-b1");

    const auto first = db.observe(item_a1.id, fire.id, warmth.id, "ERZEUGT",
                                  neurofs::EvidenceStance::Support, 1.0);
    const auto duplicate = db.observe(item_a1.id, fire.id, warmth.id, "ERZEUGT",
                                      neurofs::EvidenceStance::Support, 1.0);
    check(first.evidence.id == duplicate.evidence.id,
          "replaying one information item is idempotent");
    check(duplicate.summary.support_count == 1,
          "duplicate evidence does not increase support count");

    const auto repeated = db.observe(item_a2.id, fire.id, warmth.id, "ERZEUGT",
                                     neurofs::EvidenceStance::Support, 1.0);
    check(repeated.edge.weight > first.edge.weight &&
              repeated.edge.confidence > first.edge.confidence,
          "repeated supporting information strengthens association and belief");

    const auto contradicted = db.observe(item_b1.id, fire.id, warmth.id, "ERZEUGT",
                                         neurofs::EvidenceStance::Contradict, 1.0);
    check(contradicted.edge.weight > repeated.edge.weight,
          "contradiction still strengthens conceptual association");
    check(contradicted.edge.confidence < repeated.edge.confidence,
          "contradiction lowers belief confidence");
    check(contradicted.summary.support_count == 2 &&
              contradicted.summary.contradiction_count == 1,
          "support and contradiction remain separately auditable");
    check(db.list_evidence(contradicted.edge.id).size() == 3,
          "all independent evidence records remain available");

    const auto identity_claim = db.observe(
        item_a1.id, heater.id, fire.id, "IST", neurofs::EvidenceStance::Support, 0.9);
    check(identity_claim.edge.source_node_id == heater.id &&
              identity_claim.edge.target_node_id == fire.id,
          "an identity-like claim remains a relation between distinct nodes");
    check(db.get_or_create_node("concept", "Heizung").id == heater.id &&
              db.get_or_create_node("concept", "Feuer").id == fire.id &&
              heater.id != fire.id,
          "learning never merges associated concept identities");
}

void test_independence_groups_and_source_reliability() {
    neurofs::Database db(":memory:");
    const auto subject = db.create_node("concept", "Subject");
    const auto object = db.create_node("concept", "Object");
    const auto original =
        db.get_or_create_source("document", "original", "", "shared-origin", 1.0);
    const auto copy =
        db.get_or_create_source("website", "copy", "", "shared-origin", 1.0);
    const auto independent =
        db.get_or_create_source("sensor", "sensor-1", "", "sensor-1", 1.0);
    const auto original_item =
        db.get_or_create_information_item(original.id, "1", "hash-1");
    const auto copy_item = db.get_or_create_information_item(copy.id, "1", "hash-2");
    const auto independent_item =
        db.get_or_create_information_item(independent.id, "1", "hash-3");

    const auto first = db.observe(original_item.id, subject.id, object.id, "RELATED",
                                  neurofs::EvidenceStance::Support, 1.0);
    const auto copied = db.observe(copy_item.id, subject.id, object.id, "RELATED",
                                   neurofs::EvidenceStance::Support, 1.0);
    const auto independent_result = db.observe(
        independent_item.id, subject.id, object.id, "RELATED",
        neurofs::EvidenceStance::Support, 1.0);

    const double copied_gain = copied.edge.confidence - first.edge.confidence;
    const double independent_gain =
        independent_result.edge.confidence - copied.edge.confidence;
    check(independent_gain > copied_gain,
          "an independent source contributes more than another copy group member");
    check(copied.summary.independence_groups == 1 &&
              independent_result.summary.independence_groups == 2,
          "independence groups are counted explicitly");

    const auto disabled = db.set_source_reliability(independent.id, 0.0);
    check_close(disabled.reliability, 0.0, "source reliability can be revised");
    const auto revised = db.evidence_summary(independent_result.edge.id);
    check(revised.support_strength < independent_result.summary.support_strength,
          "reliability changes recompute existing evidence strength");
}

void test_recall_validation() {
    neurofs::Database db(":memory:");
    const auto isolated = db.create_node("topic", "Isolated");
    check(db.recall(isolated.id, 3).empty(), "isolated node recalls an empty list");
    check_throws<std::invalid_argument>([&] { db.recall(123456); },
                                        "recall rejects a missing node");
    check_throws<std::invalid_argument>([&] { db.recall(isolated.id, 0); },
                                        "recall rejects depth below one");
    check_throws<std::invalid_argument>([&] { db.recall(isolated.id, 1, 0, -0.1); },
                                        "recall rejects a negative minimum score");
    neurofs::ActivationOptions options;
    options.activation_budget = 0;
    check_throws<std::invalid_argument>([&] { db.activate(isolated.id, options); },
                                        "activation rejects an empty budget");
    options.activation_budget = 1;
    options.recency_half_life_days = -1.0;
    check_throws<std::invalid_argument>([&] { db.activate(isolated.id, options); },
                                        "activation rejects a negative recency half-life");
}

void test_alias_resolution_and_unicode_casefolding() {
    neurofs::Database db(":memory:");
    const auto warmth = db.create_node("concept", "Wärme");
    const auto unicode_match = db.resolve_nodes("WÄRME", std::string("concept"));
    check(unicode_match.size() == 1 && unicode_match[0].node.id == warmth.id,
          "resolution handles German Unicode case variants");
    check(unicode_match[0].match_kind == "normalized",
          "Unicode resolution is distinguished from the legacy identity key");

    const auto inflection = db.add_node_alias(warmth.id, "Wärmen", "inflection");
    check(inflection.kind == "inflection", "alias kind is retained");
    const auto same = db.get_or_create_node("concept", "wärmen");
    check(same.id == warmth.id,
          "get-or-create reuses one unambiguous explicitly curated alias");

    const auto temperature = db.create_node("concept", "Temperatur");
    db.add_node_alias(temperature.id, "Wärmen", "domain-synonym");
    const auto ambiguous = db.resolve_nodes("WÄRMEN", std::string("concept"));
    check(ambiguous.size() == 2,
          "one alias may expose a real ambiguity instead of merging identities");
    check_throws<std::invalid_argument>(
        [&] { db.get_or_create_node("concept", "Wärmen"); },
        "get-or-create rejects ambiguous aliases");

    const auto aliases = db.list_node_aliases(warmth.id);
    check(aliases.size() == 1 && aliases[0].alias == "Wärmen",
          "aliases can be inspected independently of canonical nodes");
    check(db.resolve_nodes("wärmen", std::string("other")).empty(),
          "type filters keep resolution scopes separate");
}

void test_encoding_repair_preview_and_commit() {
    neurofs::Database db(":memory:");
    const auto broken = db.create_node("concept", "WÃ¤rme");
    const auto audit = db.audit_node_repairs();
    check(audit.size() == 1 && audit[0].node.id == broken.id &&
              audit[0].proposed_name == "Wärme" && audit[0].action == "rename",
          "audit previews a supported mojibake repair without writing");
    check(db.find_node("concept", "WÃ¤rme").has_value(),
          "preview leaves the original node untouched");

    const auto repaired = db.repair_node(broken.id, true);
    check(repaired.committed && repaired.action == "rename",
          "encoding repair requires an explicit commit");
    const auto canonical = db.find_node("concept", "Wärme");
    check(canonical && canonical->id == broken.id,
          "repair preserves node identity when no canonical target exists");
    const auto legacy = db.resolve_nodes("WÃ¤rme", std::string("concept"));
    check(legacy.size() == 1 && legacy[0].node.id == broken.id &&
              legacy[0].match_kind == "alias",
          "the broken spelling remains resolvable as an encoding alias");
}

void test_legacy_windows_1252_resolution_and_repair() {
    neurofs::Database db(":memory:");
    std::string legacy_name = "W";
    legacy_name.push_back(static_cast<char>(0xe4));
    legacy_name += "rme";
    const auto legacy = db.create_node("concept", legacy_name);

    check(neurofs::ensure_utf8(legacy_name) == "Wärme",
          "raw Windows-1252 bytes are converted to valid UTF-8 for output");
    const auto initial = db.resolve_nodes("WÄRME", std::string("concept"));
    check(initial.size() == 1 && initial[0].node.id == legacy.id,
          "Unicode lookup resolves a node created from legacy CP1252 bytes");

    const auto audit = db.audit_node_repairs();
    const auto found = std::find_if(
        audit.begin(), audit.end(),
        [&](const neurofs::NodeRepairPlan& plan) { return plan.node.id == legacy.id; });
    check(found != audit.end() && found->proposed_name == "Wärme" &&
              found->action == "rename" && !found->merge_target,
          "hygiene audit proposes converting a raw CP1252 name to UTF-8");

    const auto repaired = db.repair_node(legacy.id, true);
    check(repaired.committed, "explicit commit repairs the legacy encoding duplicate");
    const auto resolved = db.resolve_nodes("WÄRME", std::string("concept"));
    check(resolved.size() == 1 && resolved[0].node.id == legacy.id,
          "repair leaves one canonical UTF-8 concept");
    check(db.list_node_aliases(legacy.id).empty(),
          "invalid legacy bytes are not retained as a broken alias");
}

void test_controlled_merge_preserves_edges_and_evidence() {
    neurofs::Database db(":memory:");
    const auto fire = db.create_node("concept", "Feuer");
    const auto warmth = db.create_node("concept", "Wärme");
    const auto broken = db.create_node("concept", "WÃ¤rme");
    const auto first_source =
        db.get_or_create_source("document", "a", "", "a", 1.0);
    const auto second_source =
        db.get_or_create_source("document", "b", "", "b", 1.0);
    const auto first_item =
        db.get_or_create_information_item(first_source.id, "1", "hash-a");
    const auto second_item =
        db.get_or_create_information_item(second_source.id, "1", "hash-b");
    const auto kept = db.observe(first_item.id, fire.id, warmth.id, "ERZEUGT",
                                 neurofs::EvidenceStance::Support, 0.9);
    db.observe(second_item.id, fire.id, broken.id, "ERZEUGT",
               neurofs::EvidenceStance::Support, 0.8);

    const auto preview = db.repair_node(broken.id, false);
    check(preview.action == "merge" && preview.merge_target &&
              preview.merge_target->id == warmth.id && preview.can_commit,
          "repair previews a merge when the corrected canonical node exists");
    check(db.database_stats().node_count == 3,
          "merge preview does not mutate the graph");

    const auto applied = db.repair_node(broken.id, true);
    check(applied.committed, "explicit repair commit performs the controlled merge");
    const auto stats = db.database_stats();
    check(stats.node_count == 2 && stats.edge_count == 1 && stats.evidence_count == 2,
          "merge consolidates duplicate edges while preserving independent evidence");
    check(db.list_evidence(kept.edge.id).size() == 2,
          "both provenance records remain attached to the consolidated edge");
    const auto legacy = db.resolve_nodes("WÃ¤rme", std::string("concept"));
    check(legacy.size() == 1 && legacy[0].node.id == warmth.id,
          "merged display spelling becomes an explicit alias of the target");

    const auto linked = db.create_node("concept", "Linked");
    db.create_link(warmth.id, linked.id, "VERBUNDEN_MIT");
    const auto blocked = db.merge_nodes(linked.id, warmth.id, false);
    check(!blocked.can_commit && blocked.self_links == 1,
          "merge refuses to erase an explicit relation as a self-link");

    const auto other_type = db.create_node("word", "Hitze");
    const auto type_conflict = db.merge_nodes(other_type.id, warmth.id, false);
    check(!type_conflict.can_commit,
          "merge refuses nodes of different types without an explicit type decision");
}

void test_cross_type_duplicate_audit_and_explicit_merge() {
    neurofs::Database db(":memory:");
    const auto concept = db.create_node("concept", "Feuer");
    const auto process = db.create_node("Prozess", "feuer");
    const auto unrelated = db.create_node("word", "Brand");

    const auto duplicates = db.audit_node_duplicates();
    check(duplicates.size() == 1 && duplicates[0].nodes.size() == 2 &&
              duplicates[0].resolution_key == "feuer",
          "duplicate audit reports exact names that exist under multiple types");

    const auto blocked = db.merge_nodes(process.id, concept.id, false);
    check(blocked.cross_type && !blocked.cross_type_allowed && !blocked.can_commit,
          "cross-type merge stays blocked without explicit opt-in");

    const auto preview = db.merge_nodes(process.id, concept.id, false, true);
    check(preview.cross_type && preview.cross_type_allowed && preview.can_commit &&
              !preview.committed,
          "exact cross-type duplicate can be previewed with explicit opt-in");
    check(db.database_stats().node_count == 3,
          "cross-type merge preview leaves all nodes untouched");

    const auto mismatch = db.merge_nodes(unrelated.id, concept.id, false, true);
    check(!mismatch.can_commit,
          "cross-type opt-in never merges different canonical names");

    const auto committed = db.merge_nodes(process.id, concept.id, true, true);
    check(committed.committed && db.database_stats().node_count == 2,
          "explicit cross-type commit removes only the reviewed source node");
    const auto retained = db.find_node("concept", "Feuer");
    check(retained && retained->id == concept.id,
          "cross-type merge keeps the selected target identity and type");
    check(db.audit_node_duplicates().empty(),
          "duplicate audit is clean after the explicit merge");
}

void test_bounded_recall_and_database_operations() {
    neurofs::Database db(":memory:");
    const auto root = db.create_node("concept", "Root");
    const auto strong = db.create_node("concept", "Strong");
    const auto weak = db.create_node("concept", "Weak");
    db.create_link(root.id, strong.id, "RELATED", 0.9, 1.0);
    db.create_link(root.id, weak.id, "RELATED", 0.1, 1.0);

    const auto limited = db.recall(root.id, 1, 1);
    check(limited.size() == 1 && limited[0].node.id == strong.id,
          "recall limit keeps only the strongest result");
    const auto filtered = db.recall(root.id, 1, 0, 0.5);
    check(filtered.size() == 1 && filtered[0].node.id == strong.id,
          "minimum score filters weak results");

    const auto stats = db.database_stats();
    check(stats.node_count == 3 && stats.edge_count == 2,
          "database statistics count graph records");
    check(stats.page_size > 0 && stats.page_count > 0 && stats.allocated_bytes > 0,
          "database statistics expose storage allocation");
    const auto optimized = db.optimize(false);
    check(optimized.node_count == stats.node_count && optimized.edge_count == stats.edge_count,
          "non-destructive optimization retains knowledge");
}

void test_schema_integrity_backup_and_restore() {
    const auto directory = unique_test_directory("database-admin");
    const auto database_path = directory / "knowledge.db";
    const auto backup_path = directory / "knowledge-backup.db";
    std::string safety_backup_path;

    {
        neurofs::Database db(database_path.string());
        check(db.schema_version() == neurofs::kCurrentSchemaVersion,
              "new databases record the current schema version");
        const auto quick = db.check_integrity(false);
        const auto full = db.check_integrity(true);
        check(quick.ok && !quick.full && full.ok && full.full,
              "quick and full integrity checks pass for a healthy database");

        db.create_node("concept", "Feuer");
        const auto backup = db.backup(backup_path.string());
        check(backup.schema_version == neurofs::kCurrentSchemaVersion &&
                  backup.file_bytes > 0 && std::filesystem::exists(backup_path),
              "online backup creates a validated schema-versioned snapshot");
        check_throws<std::invalid_argument>(
            [&] { db.backup(backup_path.string()); },
            "backup refuses to overwrite an existing file");

        db.create_node("concept", "Nur im aktuellen Stand");
        const auto preview = db.restore(backup_path.string(), false);
        check(preview.can_commit && !preview.committed &&
                  preview.source_schema_version == neurofs::kCurrentSchemaVersion,
              "restore previews a valid backup without writing");
        check(db.database_stats().node_count == 2,
              "restore preview leaves the active database unchanged");

        const auto restored = db.restore(backup_path.string(), true);
        safety_backup_path = restored.safety_backup_path;
        check(restored.can_commit && restored.committed &&
                  restored.target_schema_version == neurofs::kCurrentSchemaVersion,
              "committed restore replaces the database with the validated snapshot");
        check(db.database_stats().node_count == 1 &&
                  std::filesystem::exists(safety_backup_path),
              "restore retains an automatic pre-restore safety backup");
    }

    {
        neurofs::Database safety(safety_backup_path);
        check(safety.database_stats().node_count == 2,
              "pre-restore safety backup can recover the replaced state");
    }

    const auto future_path = directory / "future.db";
    sqlite3* future = nullptr;
    check(sqlite3_open(future_path.string().c_str(), &future) == SQLITE_OK,
          "future-schema fixture opens");
    if (future) {
        sqlite3_exec(future, "PRAGMA user_version = 3;", nullptr, nullptr, nullptr);
        sqlite3_close(future);
    }
    check_throws<std::runtime_error>(
        [&] { neurofs::Database unsupported(future_path.string()); },
        "a newer unknown schema is rejected before migration");

    std::error_code cleanup_error;
    std::filesystem::remove_all(directory, cleanup_error);
}

void test_budgeted_semantic_activation() {
    neurofs::Database db(":memory:");
    const auto root = db.create_node("concept", "Root");
    const auto asserted = db.create_node("concept", "Asserted");
    const auto possible = db.create_node("concept", "Possible");
    const auto structural = db.create_node("concept", "Structural");
    db.create_link(root.id, asserted.id, "VERURSACHT", 0.8, 1.0);
    db.create_link(root.id, possible.id, "KANN_VERURSACHEN", 1.0, 1.0);
    db.create_link(root.id, structural.id, "ENTHAELT", 1.0, 1.0);

    neurofs::ActivationOptions options;
    options.max_depth = 1;
    options.limit = 10;
    options.min_score = 0.0;
    options.activation_budget = 10;
    options.relation_family = "causal";
    options.direction = neurofs::ActivationDirection::Outgoing;
    const auto report = db.activate(root.id, options);

    check(report.results.size() == 2,
          "family-focused activation excludes unrelated relation families");
    check(report.results[0].node.id == asserted.id,
          "asserted causal relation ranks first");
    check_close(report.results[0].activation_score, 0.8,
                "asserted causal relation keeps its full modality activation");
    check(report.results[1].node.id == possible.id,
          "possible causal relation ranks after the asserted relation");
    check_close(report.results[1].activation_score, 0.65,
                "possible causal relation receives the documented modality factor");
    check(report.results[1].path[0].modality == "possible",
          "activation exposes the relation modality");
    check_close(report.results[1].path[0].modality_factor, 0.65,
                "activation exposes the modality score component");

    options.activation_budget = 1;
    const auto one_edge = db.activate(root.id, options);
    check(one_edge.results.size() == 1 && one_edge.results[0].node.id == asserted.id,
          "budget ordering uses the complete modality-adjusted edge factor");

    options.activation_budget = 10;
    options.direction = neurofs::ActivationDirection::Incoming;
    const auto incoming = db.activate(asserted.id, options);
    check(incoming.results.size() == 1 && incoming.results[0].node.id == root.id,
          "incoming activation follows a directed relation toward its cause");
}

void test_activation_budget_and_non_persistence() {
    neurofs::Database db(":memory:");
    const auto root = db.create_node("concept", "Root");
    const auto strongest = db.create_node("concept", "Strongest");
    const auto medium = db.create_node("concept", "Medium");
    const auto weakest = db.create_node("concept", "Weakest");
    db.create_link(root.id, strongest.id, "VERBUNDEN_MIT", 0.9, 1.0);
    db.create_link(root.id, medium.id, "VERBUNDEN_MIT", 0.8, 1.0);
    db.create_link(root.id, weakest.id, "VERBUNDEN_MIT", 0.7, 1.0);
    const auto before = db.database_stats();

    neurofs::ActivationOptions options;
    options.max_depth = 2;
    options.limit = 10;
    options.min_score = 0.0;
    options.activation_budget = 2;
    const auto report = db.activate(root.id, options);
    const auto after = db.database_stats();

    check(report.evaluated_edges == 2 && report.budget_exhausted,
          "activation stops after the configured edge-evaluation budget");
    check(report.results.size() == 2 && report.results[0].node.id == strongest.id &&
              report.results[1].node.id == medium.id,
          "budgeted activation evaluates strongest candidate edges first");
    check(after.node_count == before.node_count && after.edge_count == before.edge_count &&
              after.evidence_count == before.evidence_count,
          "activation never persists an indirect association as knowledge");
}

void test_activation_uses_evidence_confidence_and_best_path() {
    neurofs::Database db(":memory:");
    const auto root = db.create_node("concept", "Root");
    const auto supported = db.create_node("concept", "Supported");
    const auto contradicted = db.create_node("concept", "Contradicted");
    const auto target = db.create_node("concept", "Target");
    const auto source = db.get_or_create_source(
        "document", "source-a", "Source A", "independent-a", 1.0);
    const auto support_item =
        db.get_or_create_information_item(source.id, "support", "sha256:support");
    const auto contradict_item =
        db.get_or_create_information_item(source.id, "contradict", "sha256:contradict");
    const auto supported_observation = db.observe(
        support_item.id, root.id, supported.id, "ERZEUGT",
        neurofs::EvidenceStance::Support, 1.0);
    const auto contradicted_observation = db.observe(
        contradict_item.id, root.id, contradicted.id, "ERZEUGT",
        neurofs::EvidenceStance::Contradict, 1.0);
    db.create_link(supported.id, target.id, "VERBUNDEN_MIT", 0.9, 1.0);
    db.create_link(contradicted.id, target.id, "VERBUNDEN_MIT", 0.9, 1.0);

    neurofs::ActivationOptions options;
    options.max_depth = 2;
    options.limit = 10;
    options.min_score = 0.0;
    options.activation_budget = 20;
    const auto report = db.activate(root.id, options);
    const auto supported_result = std::find_if(
        report.results.begin(), report.results.end(),
        [&](const neurofs::ActivationResult& result) {
            return result.node.id == supported.id;
        });
    const auto contradicted_result = std::find_if(
        report.results.begin(), report.results.end(),
        [&](const neurofs::ActivationResult& result) {
            return result.node.id == contradicted.id;
        });
    const auto target_result = std::find_if(
        report.results.begin(), report.results.end(),
        [&](const neurofs::ActivationResult& result) { return result.node.id == target.id; });

    check(supported_observation.edge.confidence > contradicted_observation.edge.confidence &&
              supported_result != report.results.end() &&
              contradicted_result != report.results.end() &&
              supported_result->activation_score > contradicted_result->activation_score,
          "support, contradiction, source reliability, and extraction confidence affect activation");
    check(target_result != report.results.end() && target_result->path.size() == 2 &&
              target_result->path[0].edge.target_node_id == supported.id,
          "the same target is returned once through its strongest evidence-aware path");
}

void test_traversal_observers_report_evaluated_edges() {
    neurofs::Database db(":memory:");
    const auto root = db.create_node("concept", "Feuer");
    const auto heat = db.create_node("concept", "Wärme");
    const auto heater = db.create_node("concept", "Heizung");
    const auto root_heat = db.create_link(root.id, heat.id, "ERZEUGT", 1.0, 0.9);
    db.create_link(heat.id, heater.id, "VERBUNDEN_MIT", 0.8, 0.75);

    std::vector<neurofs::TraversalEvent> recall_events;
    db.recall(root.id, 2, 20, 0.0,
              [&](const neurofs::TraversalEvent& event) {
                  recall_events.push_back(event);
              });
    check(!recall_events.empty(), "recall observer receives traversal events");
    check(recall_events.front().edge.id == root_heat.id &&
              recall_events.front().from_node_id == root.id &&
              recall_events.front().node.id == heat.id &&
              recall_events.front().accepted,
          "recall observer exposes direction, target, and best-path decision");

    std::vector<neurofs::TraversalEvent> activation_events;
    neurofs::ActivationOptions options;
    options.max_depth = 2;
    options.limit = 20;
    options.min_score = 0.0;
    options.activation_budget = 20;
    options.update_access_metadata = false;
    options.observer = [&](const neurofs::TraversalEvent& event) {
        activation_events.push_back(event);
    };
    const auto report = db.activate(root.id, options);
    check(activation_events.size() == report.evaluated_edges,
          "activation observer reports every budgeted edge evaluation");
    check(!activation_events.empty() && activation_events.front().depth == 1 &&
              activation_events.front().score > 0.0,
          "activation observer exposes depth and score");
}

void test_evidence_details_include_provenance() {
    neurofs::Database db(":memory:");
    const auto subject = db.create_node("concept", "Feuer");
    const auto object = db.create_node("concept", "Wärme");
    const auto source = db.get_or_create_source(
        "document", "report.pdf", "Report", "publisher", 0.75);
    const auto item = db.get_or_create_information_item(source.id, "page-2", "sha256:x");
    const auto observation = db.observe(item.id, subject.id, object.id, "ERZEUGT",
                                        neurofs::EvidenceStance::Support, 0.8);

    const auto details = db.list_evidence_details(observation.edge.id);
    check(details.size() == 1, "evidence explanation returns one detailed record");
    if (!details.empty()) {
        check(details[0].source.locator == "report.pdf" &&
                  details[0].item.external_ref == "page-2",
              "evidence explanation retains source and item provenance");
    }
}

void test_atomic_learn_batch_and_change_report() {
    neurofs::Database db(":memory:");
    neurofs::LearnBatchRequest request;
    request.source_kind = "document";
    request.source_locator = "example:fire";
    request.source_name = "Fire facts";
    request.independence_key = "publisher-a";
    request.source_reliability = 0.9;
    request.external_ref = "paragraph-1";
    request.content_hash = "sha256:fire-1";
    request.claims = {
        {"concept", "Feuer", "ERZEUGT", "concept", "Wärme",
         neurofs::EvidenceStance::Support, 0.9},
        {"concept", "Feuer", "ERZEUGT", "concept", "Licht",
         neurofs::EvidenceStance::Support, 0.8},
    };

    const auto preview = db.learn_batch(request);
    check(!preview.committed, "learn batch previews by default");
    check(preview.source_created && preview.item_created && preview.new_nodes == 3 &&
              preview.new_edges == 2 && preview.new_evidence == 2,
          "learn preview reports all proposed records");
    const auto preview_stats = db.database_stats();
    check(preview_stats.node_count == 0 && preview_stats.edge_count == 0 &&
              preview_stats.source_count == 0 &&
              preview_stats.information_item_count == 0 &&
              preview_stats.evidence_count == 0,
          "learn preview rolls back every proposed record");

    const auto committed = db.learn_batch(request, true);
    check(committed.committed && committed.new_nodes == 3 && committed.new_edges == 2 &&
              committed.new_evidence == 2,
          "learn commit stores the complete batch");
    const auto committed_stats = db.database_stats();
    check(committed_stats.node_count == 3 && committed_stats.edge_count == 2 &&
              committed_stats.source_count == 1 &&
              committed_stats.information_item_count == 1 &&
              committed_stats.evidence_count == 2,
          "learn commit stores source, item, nodes, edges, and evidence together");

    const auto repeated = db.learn_batch(request, true);
    check(repeated.new_nodes == 0 && repeated.new_edges == 0 &&
              repeated.new_evidence == 0 && repeated.unchanged == 2,
          "an identical learn batch is idempotent");
    const auto repeated_stats = db.database_stats();
    check(repeated_stats.node_count == committed_stats.node_count &&
              repeated_stats.edge_count == committed_stats.edge_count &&
              repeated_stats.evidence_count == committed_stats.evidence_count,
          "an idempotent retry does not grow the graph");

    neurofs::LearnBatchRequest support = request;
    support.source_locator = "example:independent-support";
    support.source_name = "Independent support";
    support.independence_key = "publisher-b";
    support.external_ref = "paragraph-7";
    support.content_hash = "sha256:support-2";
    support.claims.resize(1);
    const auto strengthened = db.learn_batch(support, true);
    check(strengthened.strengthened == 1 && strengthened.weakened == 0,
          "independent supporting evidence is reported as strengthened");

    neurofs::LearnBatchRequest contradiction = support;
    contradiction.source_locator = "example:contradiction";
    contradiction.source_name = "Independent contradiction";
    contradiction.independence_key = "publisher-c";
    contradiction.external_ref = "paragraph-2";
    contradiction.content_hash = "sha256:contradiction-1";
    contradiction.claims[0].stance = neurofs::EvidenceStance::Contradict;
    contradiction.claims[0].extraction_confidence = 1.0;
    const auto weakened = db.learn_batch(contradiction, true);
    check(weakened.weakened == 1 && weakened.strengthened == 0,
          "independent contradicting evidence is reported as weakened");
}

void test_learning_reuses_unique_typed_nodes_and_rejects_ambiguity() {
    neurofs::Database db(":memory:");
    const auto water = db.create_node("substance", "Wasser");

    neurofs::LearnBatchRequest request;
    request.source_kind = "document";
    request.source_locator = "example:typed-memory";
    request.external_ref = "paragraph-1";
    request.content_hash = "sha256:typed-memory";
    request.claims = {
        {"concept", "Wasser", "ERMOEGLICHT", "concept", "Leben",
         neurofs::EvidenceStance::Support, 0.9},
    };

    const auto learned = db.learn_batch(request, true);
    check(learned.new_nodes == 1 && learned.claims.size() == 1 &&
              learned.claims[0].subject.id == water.id &&
              learned.claims[0].subject.type == "substance",
          "generic learning reuses one exact existing specifically typed node");
    check(!db.find_node("concept", "Wasser"),
          "generic learning does not create a duplicate concept node");

    const auto oxygen_substance = db.create_node("substance", "Sauerstoff");
    const auto oxygen_element = db.create_node("element", "Sauerstoff");
    (void)oxygen_substance;
    (void)oxygen_element;
    neurofs::LearnBatchRequest ambiguous = request;
    ambiguous.source_locator = "example:ambiguous-memory";
    ambiguous.external_ref = "paragraph-2";
    ambiguous.content_hash = "sha256:ambiguous-memory";
    ambiguous.claims = {
        {"concept", "Sauerstoff", "ERMOEGLICHT", "concept", "Atmung",
         neurofs::EvidenceStance::Support, 0.9},
    };
    const auto before = db.database_stats();
    check_throws<std::invalid_argument>(
        [&] { db.learn_batch(ambiguous, true); },
        "generic learning rejects multiple exact cross-type node candidates");
    const auto after = db.database_stats();
    check(after.node_count == before.node_count && after.edge_count == before.edge_count &&
              after.source_count == before.source_count &&
              after.information_item_count == before.information_item_count,
          "ambiguous generic learning rolls back its entire batch");
}

void test_learn_batch_failure_rolls_back_everything() {
    neurofs::Database db(":memory:");
    neurofs::LearnBatchRequest request;
    request.source_kind = "document";
    request.source_locator = "example:invalid-batch";
    request.external_ref = "item-1";
    request.content_hash = "sha256:invalid";
    request.claims = {
        {"concept", "A", "ERZEUGT", "concept", "B",
         neurofs::EvidenceStance::Support, 1.0},
        {"concept", "A", "ERZEUGT", "concept", "A",
         neurofs::EvidenceStance::Support, 1.0},
    };

    check_throws<std::invalid_argument>(
        [&] { db.learn_batch(request, true); },
        "one invalid claim rejects the complete learn batch");
    const auto stats = db.database_stats();
    check(stats.node_count == 0 && stats.edge_count == 0 && stats.source_count == 0 &&
              stats.information_item_count == 0 && stats.evidence_count == 0,
          "a failed learn batch leaves no partial source, nodes, edges, or evidence");
}

void test_atomic_learning_rollback() {
    neurofs::Database db(":memory:");
    neurofs::LearnBatchRequest baseline;
    baseline.source_kind = "document";
    baseline.source_locator = "example:baseline";
    baseline.source_reliability = 0.9;
    baseline.external_ref = "paragraph-1";
    baseline.content_hash = "sha256:baseline";
    baseline.claims = {
        {"concept", "A", "ERZEUGT", "concept", "B",
         neurofs::EvidenceStance::Support, 0.9},
    };
    const auto stored_baseline = db.learn_batch(baseline, true);

    db.add_relation_definition(neurofs::RelationDefinition{
        "BESTAEUBT", "biological", "BESTAEUBT", "asserted", "positive",
        "directed", "", false, "Uebertraegt Pollen auf Blueten"});

    neurofs::LearnBatchRequest imported = baseline;
    imported.source_locator = "example:review-import";
    imported.external_ref = "review-job";
    imported.content_hash = "sha256:review-import";
    imported.claims = {
        {"concept", "A", "ERZEUGT", "concept", "B",
         neurofs::EvidenceStance::Support, 0.8},
        {"concept", "A", "BESTAEUBT", "concept", "C",
         neurofs::EvidenceStance::Support, 0.95},
    };
    const auto stored_import = db.learn_batch(imported, true);
    check(stored_import.new_nodes == 1 && stored_import.new_edges == 1 &&
              stored_import.new_evidence == 2 && stored_import.strengthened == 1,
          "rollback fixture contains one new and one strengthened association");

    const auto before = db.database_stats();
    check_throws<std::invalid_argument>(
        [&] {
            db.rollback_learning_item(
                stored_import.item.id, stored_import.source.id, 2, 2, 1, true,
                {"BESTAEUBT", "ERZEUGT"}, false);
        },
        "rollback refuses a learning report whose expected edge count does not match");
    const auto after_failed_validation = db.database_stats();
    check(after_failed_validation.node_count == before.node_count &&
              after_failed_validation.edge_count == before.edge_count &&
              after_failed_validation.evidence_count == before.evidence_count,
          "failed rollback validation leaves the graph unchanged");

    const auto preview = db.rollback_learning_item(
        stored_import.item.id, stored_import.source.id, 2, 1, 1, true,
        {"BESTAEUBT", "ERZEUGT"}, false);
    check(!preview.committed && preview.can_commit && preview.evidence_removed == 2 &&
              preview.edges_removed == 1 && preview.edges_recomputed == 1 &&
              preview.nodes_removed == 1 && preview.source_removed &&
              preview.relations_removed.size() == 1 &&
              preview.relations_retained == std::vector<std::string>{"ERZEUGT"},
          "learning rollback preview reports the exact reversible change set");
    const auto after_preview = db.database_stats();
    check(after_preview.node_count == before.node_count &&
              after_preview.edge_count == before.edge_count &&
              after_preview.evidence_count == before.evidence_count &&
              db.find_relation_definition("BESTAEUBT").has_value(),
          "learning rollback preview writes nothing");

    const auto committed = db.rollback_learning_item(
        stored_import.item.id, stored_import.source.id, 2, 1, 1, true,
        {"BESTAEUBT", "ERZEUGT"}, true);
    check(committed.committed && committed.source_removed &&
              committed.relations_removed == std::vector<std::string>{"BESTAEUBT"},
          "learning rollback removes its source and unused reviewed relation");
    const auto after = db.database_stats();
    check(after.node_count == 2 && after.edge_count == 1 && after.source_count == 1 &&
              after.information_item_count == 1 && after.evidence_count == 1,
          "learning rollback restores the pre-import graph counts");
    check(!db.find_node("concept", "C") && !db.find_relation_definition("BESTAEUBT"),
          "learning rollback removes only its newly orphaned node and relation");
    const auto summary = db.evidence_summary(stored_baseline.claims[0].observation.edge.id);
    check(summary.support_count == 1,
          "learning rollback recomputes an association from its remaining evidence");
}

void test_relation_semantics_and_alias_normalization() {
    neurofs::Database db(":memory:");
    const auto cause = db.create_node("hazard", "Defektes Kabel");
    const auto effect = db.create_node("event", "Brand");

    const auto asserted = db.create_link(cause.id, effect.id, "VERURSACHT");
    const auto possible = db.create_link(cause.id, effect.id, "KÖNNEN_VERURSACHEN");
    check(asserted.relation == "VERURSACHT",
          "asserted causation keeps its canonical relation");
    check(possible.relation == "KANN_VERURSACHEN",
          "plural modal causation is canonicalized without losing modality");
    const auto influenced = db.create_link(cause.id, effect.id, "BEEINFLUSST_VON");
    check(influenced.relation == "WIRD_BEEINFLUSST_VON",
          "short passive influence alias resolves to the directed canonical relation");
    const auto developed = db.create_link(cause.id, effect.id, "ENTWICKELTE");
    check(developed.relation == "ENTWICKELT",
          "past-tense development resolves to the stable canonical relation");
    const auto used = db.create_link(cause.id, effect.id, "NUTZT");
    check(used.relation == "VERWENDET",
          "usage wording resolves to the stable canonical relation");
    const auto represents = db.create_link(cause.id, effect.id, "STEHT_FUER");
    check(represents.relation == "STELLT_DAR",
          "stands-for wording resolves to the stable descriptive relation");
    const auto indicates = db.create_link(cause.id, effect.id, "GIBT_HIN_AUF");
    check(indicates.relation == "WEIST_HIN_AUF",
          "common gives-hints wording resolves to the stable evidential relation");
    const auto shaped = db.create_link(cause.id, effect.id, "GEPRAEGT_DURCH");
    check(shaped.relation == "WIRD_GEPRAEGT_VON",
          "shaping wording resolves to the directed passive relation");
    const auto reduced = db.create_link(cause.id, effect.id, "VERMINDERN");
    check(reduced.relation == "VERRINGERT",
          "infinitive reduction wording resolves to the stable relation");
    const auto based = db.create_link(cause.id, effect.id, "BERUHT_AUF");
    check(based.relation == "BASIERT_AUF",
          "surface wording for a basis resolves to the stable relation");
    const auto adjacent = db.create_link(cause.id, effect.id, "SCHLIESST_SICH_AN");
    check(adjacent.relation == "GRENZT_AN",
          "surface wording for adjacency resolves to the stable spatial relation");
    const auto outside = db.create_link(cause.id, effect.id, "LIEGT_AUSSERHALB_VON");
    check(outside.relation == "BEFINDET_SICH_AUSSERHALB_VON",
          "outside-location wording resolves to the stable spatial relation");
    const auto distributed = db.create_link(cause.id, effect.id, "VERBREITET_IN");
    check(distributed.relation == "TRITT_AUF_IN",
          "distribution wording resolves to the stable occurrence relation");
    const auto radiated = db.create_link(cause.id, effect.id, "ABSTRAHLT");
    check(radiated.relation == "STRAHLT_AUS",
          "radiation wording resolves to the stable transfer relation");
    const auto scattered = db.create_link(cause.id, effect.id, "WIRD_GESTREUT_VON");
    check(scattered.relation == "WIRD_GESTREUT_DURCH",
          "optical scattering remains distinct from control wording");
    const auto contains = db.create_link(cause.id, effect.id, "BEINHALTET");
    check(contains.relation == "ENTHAELT",
          "beinhaltet resolves to the stable structural relation");
    const auto penetrates = db.create_link(cause.id, effect.id, "DRINGT_IN_EIN");
    check(penetrates.relation == "DRINGT_EIN_IN",
          "separable penetration wording resolves to the stable spatial relation");
    const auto extends = db.create_link(cause.id, effect.id, "REICHT_HIN_IN");
    check(extends.relation == "ERSTRECKT_SICH_IN",
          "spatial extent wording resolves to the stable relation");
    const auto triggered_effect = db.create_node("event", "Panik");
    const auto triggers = db.create_link(cause.id, triggered_effect.id, "LOEST_AUS");
    check(triggers.relation == "VERURSACHT",
          "literal triggering resolves to the stable causal relation");
    check(asserted.id != possible.id,
          "asserted and possible causation remain separate edges");
    check_throws<std::runtime_error>(
        [&] { db.create_link(cause.id, effect.id, "koennen verursachen"); },
        "another grammatical alias cannot create a duplicate possible edge");

    const auto definition = db.find_relation_definition("können verursachen");
    check(definition.has_value(), "relation aliases resolve in the catalog");
    if (definition) {
        check(definition->name == "KANN_VERURSACHEN" &&
                  definition->family == "causal" &&
                  definition->base_relation == "VERURSACHT" &&
                  definition->modality == "possible",
              "relation catalog retains family, base relation, and modality");
    }
    const auto subtype = db.find_relation_definition("UNTERART_VON");
    const auto motion = db.find_relation_definition("bewegen");
    check(motion && motion->name == "BEWEGT" && motion->family == "spatial" &&
              motion->modality == "asserted" && motion->polarity == "positive" &&
              motion->directionality == "directed" && !motion->transitive &&
              motion->inverse_relation.empty(),
          "movement is directed physical action, not equivalence or transitive transport");
    const auto possible_role = db.find_relation_definition("kann eingesetzt werden als");
    check(possible_role && possible_role->name == "KANN_DIENEN_ALS" &&
              possible_role->base_relation == "DIENT_ALS" && possible_role->modality == "possible",
          "possible uses retain their modality independently of asserted roles");
    const auto asserted_role_edge = db.create_link(cause.id, effect.id, "DIENT_ALS");
    const auto possible_role_edge = db.create_link(cause.id, effect.id, "KANN_DIENEN_ALS");
    check(asserted_role_edge.id != possible_role_edge.id,
          "asserted and possible roles are separate edges");
    const auto correspondence = db.find_relation_definition("entsprechen");
    check(correspondence && correspondence->family == "measurement" &&
              correspondence->directionality == "symmetric" && !correspondence->transitive,
          "quantity correspondence is non-transitive and does not assert identity");
    check(db.find_relation_definition("BESITZT").has_value() &&
              db.find_relation_definition("REGULIERT").has_value(),
          "literal possession and regulation have reusable catalog definitions");
    check(subtype && subtype->transitive && subtype->inverse_relation == "HAT_UNTERART",
          "relation catalog exposes transitivity and inverse metadata");
    const auto damage = db.find_relation_definition("KANN_SCHAEDIGEN");
    check(damage && damage->family == "influence" &&
              damage->base_relation == "SCHAEDIGT" &&
              damage->modality == "possible",
          "the extended reusable relation catalog retains possible influence semantics");
    const auto boundary = db.find_relation_definition("GRENZT_AN");
    check(boundary && boundary->directionality == "symmetric" &&
              boundary->inverse_relation == "GRENZT_AN",
          "spatial adjacency is represented as a symmetric relation");
    const auto scattering = db.find_relation_definition("WIRD_GESTREUT_DURCH");
    check(scattering && scattering->family == "optical" &&
              scattering->inverse_relation == "STREUT",
          "optical scattering has a dedicated directed catalog relation");
    check(!db.find_relation_definition("CUSTOM_RELATION"),
          "unknown custom relations remain valid but are not invented in the catalog");

    const neurofs::RelationDefinition proposed{
        "BESTAEUBT", "biological", "BESTAEUBT", "asserted", "positive",
        "directed", "WIRD_BESTAEUBT_VON", false, "Uebertraegt Pollen auf eine Bluete"};
    const auto added = db.add_relation_definition(proposed);
    check(added.name == "BESTAEUBT" && added.family == "biological" &&
              added.inverse_relation == "WIRD_BESTAEUBT_VON",
          "an explicitly reviewed relation can extend the runtime catalog");
    check_throws<std::invalid_argument>(
        [&] { db.add_relation_definition(proposed); },
        "the relation catalog rejects duplicate approvals");
    auto invalid = proposed;
    invalid.name = "WURDE_ENTWICKELT_VOR_3000_JAHREN";
    check_throws<std::invalid_argument>(
        [&] { db.add_relation_definition(invalid); },
        "relation approval rejects sentence fragments and concrete values");
    invalid = proposed;
    invalid.name = "TESTET";
    invalid.base_relation = "TESTET";
    invalid.description = "T";
    check_throws<std::invalid_argument>(
        [&] { db.add_relation_definition(invalid); },
        "relation approval rejects meaningless short descriptions");
    invalid.description = "Verneint einen unbekannten Zusammenhang";
    invalid.polarity = "negative";
    check_throws<std::invalid_argument>(
        [&] { db.add_relation_definition(invalid); },
        "negative relation approval requires a separate positive base relation");
    const auto negative = db.add_relation_definition(neurofs::RelationDefinition{
        "BEEINFLUSST_NICHT", "influence", "BEEINFLUSST", "asserted", "negative",
        "directed", "", false, "Verneint einen allgemeinen Einfluss"});
    check(negative.polarity == "negative" && negative.base_relation == "BEEINFLUSST",
          "negative custom relation retains its explicit positive base relation");
}

void test_builtin_relation_catalog_refresh_on_current_schema() {
    const auto directory = unique_test_directory("relation-catalog-refresh");
    const auto database_path = directory / "knowledge.db";
    {
        neurofs::Database db(database_path.string());
        check(db.find_relation_definition("WIRD_ENTWICKELT_VON").has_value(),
              "new databases contain the current built-in relation catalog");
    }

    sqlite3* raw = nullptr;
    check(sqlite3_open(database_path.string().c_str(), &raw) == SQLITE_OK,
          "current-schema database opens for catalog refresh fixture");
    if (raw) {
        sqlite3_exec(raw,
                     "DELETE FROM relation_definitions "
                     "WHERE name IN ('WIRD_ENTWICKELT_VON', 'WIRD_GESTREUT_DURCH', "
                     "'BETRAEGT', 'ERHOEHT_SICH_UM', 'KANN_DIENEN_ALS', 'ENTSPRICHT', 'REGULIERT', 'BEWEGT');"
                     "UPDATE relation_definitions SET modality = 'possible' WHERE name = 'BESITZT';"
                     "UPDATE relation_definitions SET inverse_relation = '' "
                     "WHERE name = 'BEEINFLUSST';",
                     nullptr, nullptr, nullptr);
        sqlite3_close(raw);
    }

    {
        neurofs::Database reopened(database_path.string());
        const auto passive = reopened.find_relation_definition("WURDE_ENTWICKELT_VON");
        const auto influence = reopened.find_relation_definition("BEEINFLUSST");
        const auto scattering = reopened.find_relation_definition("WIRD_GESTREUT_VON");
        const auto value = reopened.find_relation_definition("BETRAEGT");
        const auto change = reopened.find_relation_definition("ERHOEHT_SICH_UM");
        check(reopened.find_relation_definition("KANN_DIENEN_ALS").has_value() &&
                  reopened.find_relation_definition("ENTSPRICHT").has_value() &&
                  reopened.find_relation_definition("REGULIERT").has_value() &&
                  reopened.find_relation_definition("BEWEGT").has_value(),
              "current-schema databases receive the bounded learning relations");
        const auto customized = reopened.find_relation_definition("BESITZT");
        check(customized && customized->modality == "possible",
              "catalog refresh must not overwrite a pre-existing custom definition");
        check(passive && passive->name == "WIRD_ENTWICKELT_VON" &&
                  passive->inverse_relation == "ENTWICKELT",
              "opening an existing current-schema database restores new built-in relations");
        check(influence && influence->inverse_relation == "WIRD_BEEINFLUSST_VON",
              "opening an existing database refreshes missing built-in inverse metadata");
        check(scattering && scattering->name == "WIRD_GESTREUT_DURCH" &&
                  scattering->family == "optical",
              "opening an existing database restores optical relations");
        check(value && value->family == "measurement" && change &&
                  change->family == "change",
              "opening an existing database restores 1.4.26 value and change relations");
    }

    std::error_code cleanup_error;
    std::filesystem::remove_all(directory, cleanup_error);
}

}  // namespace

int main() {
    test_node_normalization_and_deduplication();
    test_alias_resolution_and_unicode_casefolding();
    test_encoding_repair_preview_and_commit();
    test_legacy_windows_1252_resolution_and_repair();
    test_controlled_merge_preserves_edges_and_evidence();
    test_cross_type_duplicate_audit_and_explicit_merge();
    test_create_link();
    test_multi_hop_scores_and_sorting();
    test_cycle_avoidance_and_best_path();
    test_generic_sources_and_information_items();
    test_evidence_learning_and_identity_invariant();
    test_independence_groups_and_source_reliability();
    test_recall_validation();
    test_bounded_recall_and_database_operations();
    test_schema_integrity_backup_and_restore();
    test_budgeted_semantic_activation();
    test_activation_budget_and_non_persistence();
    test_activation_uses_evidence_confidence_and_best_path();
    test_traversal_observers_report_evaluated_edges();
    test_evidence_details_include_provenance();
    test_atomic_learn_batch_and_change_report();
    test_learning_reuses_unique_typed_nodes_and_rejects_ambiguity();
    test_learn_batch_failure_rolls_back_everything();
    test_atomic_learning_rollback();
    test_relation_semantics_and_alias_normalization();
    test_builtin_relation_catalog_refresh_on_current_schema();

    if (failures == 0) {
        std::cout << "All NSS tests passed.\n";
        return 0;
    }
    std::cerr << failures << " test(s) failed.\n";
    return 1;
}
