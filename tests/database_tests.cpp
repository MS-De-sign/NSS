#include "neurofs/database.hpp"

#include <cmath>
#include <cstdio>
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

void test_create_node() {
    neurofs::Database db(":memory:");
    const auto first = db.create_node("person", "Ada");
    const auto second = db.create_node("concept", "Computing");

    check(first.id > 0, "node ID is positive");
    check(second.id != first.id, "node IDs are unique");
    check(first.type == "person" && first.name == "Ada", "node fields are retained");
    check_throws<std::invalid_argument>([&] { db.create_node("", "Unnamed"); },
                                        "empty node type is rejected");
}

void test_create_link() {
    neurofs::Database db(":memory:");
    const auto source = db.create_node("person", "Ada");
    const auto target = db.create_node("concept", "Computing");
    const auto edge = db.create_link(source.id, target.id, "pioneered", 2.5, 0.9);

    check(edge.source_node_id == source.id && edge.target_node_id == target.id,
          "edge endpoints are retained");
    check(edge.relation == "pioneered", "edge relation is retained");
    check(std::abs(edge.weight - 2.5) < 1e-9, "edge weight is retained");
    check(std::abs(edge.confidence - 0.9) < 1e-9, "edge confidence is retained");
    check(!edge.created_at.empty() && !edge.last_access.empty(), "edge timestamps are populated");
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

void test_recall_order_and_access_metadata() {
    neurofs::Database db(":memory:");
    const auto center = db.create_node("topic", "C++");
    const auto low = db.create_node("topic", "RAII");
    const auto high = db.create_node("library", "SQLite");
    const auto incoming = db.create_node("person", "Bjarne");

    db.create_link(center.id, low.id, "uses", 0.4, 1.0);
    db.create_link(center.id, high.id, "stores-in", 2.0, 0.8);
    db.create_link(incoming.id, center.id, "created", 1.2, 0.95);

    auto results = db.recall(center.id);
    check(results.size() == 3, "recall returns all incident edges in both directions");
    check(results[0].node.id == high.id && results[1].node.id == incoming.id &&
              results[2].node.id == low.id,
          "recall sorts connected nodes by descending edge weight");
    check(results[0].edge.access_count == 1 && results[1].edge.access_count == 1 &&
              results[2].edge.access_count == 1,
          "recall increments access counts");

    results = db.recall(center.id);
    check(results[0].edge.access_count == 2, "repeated recall increments access count again");

    const auto isolated = db.create_node("topic", "Isolated");
    check(db.recall(isolated.id).empty(), "isolated node recalls an empty list");
    check_throws<std::invalid_argument>([&] { db.recall(123456); },
                                        "recall rejects a missing node");
}

}  // namespace

int main() {
    test_create_node();
    test_create_link();
    test_recall_order_and_access_metadata();

    if (failures == 0) {
        std::cout << "All NeuroFS tests passed.\n";
        return 0;
    }
    std::cerr << failures << " test(s) failed.\n";
    return 1;
}

