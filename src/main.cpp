#include "neurofs/database.hpp"

#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string>
#include <vector>

namespace {

void usage(std::ostream& output) {
    output << R"(NeuroFS 0.2

Usage:
  neurofs [--db PATH] node create <type> <name>
  neurofs [--db PATH] node get-or-create <type> <name>
  neurofs [--db PATH] link create <source-id> <target-id> <relation> [--weight N] [--confidence N]
  neurofs [--db PATH] recall <node-id> [--depth N]

Defaults:
  PATH         neurofs.db
  --weight     1.0
  --confidence 1.0
  --depth      1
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

std::vector<std::string> arguments(int argc, char* argv[]) {
    std::vector<std::string> result;
    result.reserve(static_cast<std::size_t>(argc));
    for (int index = 1; index < argc; ++index) {
        result.emplace_back(argv[index]);
    }
    return result;
}

}  // namespace

int main(int argc, char* argv[]) {
    try {
        auto args = arguments(argc, argv);
        if (args.empty() || args[0] == "--help" || args[0] == "-h") {
            usage(std::cout);
            return args.empty() ? EXIT_FAILURE : EXIT_SUCCESS;
        }

        std::string database_path = "neurofs.db";
        if (args.size() >= 2 && args[0] == "--db") {
            database_path = args[1];
            args.erase(args.begin(), args.begin() + 2);
        }
        if (args.empty()) {
            throw std::invalid_argument("missing command");
        }

        neurofs::Database database(database_path);

        if (args.size() == 4 && args[0] == "node" && args[1] == "create") {
            const auto node = database.create_node(args[2], args[3]);
            std::cout << "created node " << node.id << " [" << node.type << "] " << node.name
                      << '\n';
            return EXIT_SUCCESS;
        }

        if (args.size() == 4 && args[0] == "node" && args[1] == "get-or-create") {
            const auto node = database.get_or_create_node(args[2], args[3]);
            std::cout << "node " << node.id << " [" << node.type << "] " << node.name << '\n';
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
            std::cout << "created edge " << edge.id << ": " << edge.source_node_id << " -["
                      << edge.relation << "]-> " << edge.target_node_id << " weight="
                      << edge.weight << " confidence=" << edge.confidence << '\n';
            return EXIT_SUCCESS;
        }

        if ((args.size() == 2 || args.size() == 4) && args[0] == "recall") {
            const auto node_id = parse_id(args[1], "node-id");
            int depth = 1;
            if (args.size() == 4) {
                if (args[2] != "--depth") {
                    throw std::invalid_argument("unknown option: " + args[2]);
                }
                const auto parsed_depth = parse_id(args[3], "depth");
                if (parsed_depth > static_cast<std::int64_t>(std::numeric_limits<int>::max())) {
                    throw std::invalid_argument("depth is too large");
                }
                depth = static_cast<int>(parsed_depth);
            }
            const auto results = database.recall(node_id, depth);
            std::cout << std::setprecision(6);
            for (const auto& result : results) {
                const bool outgoing = result.edge.target_node_id == result.node.id;
                std::cout << result.node.id << '\t' << result.node.type << '\t' << result.node.name
                          << '\t' << (outgoing ? "->" : "<-") << result.edge.relation
                          << '\t' << "weight=" << result.edge.weight
                          << '\t' << "confidence=" << result.edge.confidence
                          << '\t' << "access_count=" << result.edge.access_count
                          << '\t' << "score=" << result.association_score
                          << '\t' << "depth=" << result.depth << '\n';
            }
            return EXIT_SUCCESS;
        }

        throw std::invalid_argument("invalid command; use --help for usage");
    } catch (const std::exception& error) {
        std::cerr << "error: " << error.what() << '\n';
        return EXIT_FAILURE;
    }
}

