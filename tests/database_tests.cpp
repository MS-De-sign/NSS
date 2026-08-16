#include "neurofs/database.hpp"

#include <cmath>
#include <functional>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

namespace {

int failures = 0;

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

void test_recall_validation() {
    neurofs::Database db(":memory:");
    const auto isolated = db.create_node("topic", "Isolated");
    check(db.recall(isolated.id, 3).empty(), "isolated node recalls an empty list");
    check_throws<std::invalid_argument>([&] { db.recall(123456); },
                                        "recall rejects a missing node");
    check_throws<std::invalid_argument>([&] { db.recall(isolated.id, 0); },
                                        "recall rejects depth below one");
}

}  // namespace

int main() {
    test_node_normalization_and_deduplication();
    test_create_link();
    test_multi_hop_scores_and_sorting();
    test_cycle_avoidance_and_best_path();
    test_recall_validation();

    if (failures == 0) {
        std::cout << "All NeuroFS tests passed.\n";
        return 0;
    }
    std::cerr << failures << " test(s) failed.\n";
    return 1;
}
