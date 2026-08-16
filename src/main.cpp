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
    output << R"(NeuroFS 0.3

Usage:
  neurofs [--db PATH] node create <type> <name>
  neurofs [--db PATH] node get-or-create <type> <name>
  neurofs [--db PATH] link create <source-id> <target-id> <relation> [--weight N] [--confidence N]
  neurofs [--db PATH] source get-or-create <kind> <locator> [--name NAME] [--independence-key KEY] [--reliability N]
  neurofs [--db PATH] source reliability <source-id> <value>
  neurofs [--db PATH] item get-or-create <source-id> <external-ref> <content-hash>
  neurofs [--db PATH] evidence observe <item-id> <source-node-id> <target-node-id> <relation> <support|contradict> [--confidence N]
  neurofs [--db PATH] evidence list <edge-id>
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

neurofs::EvidenceStance parse_stance(const std::string& value) {
    if (value == "support") {
        return neurofs::EvidenceStance::Support;
    }
    if (value == "contradict") {
        return neurofs::EvidenceStance::Contradict;
    }
    throw std::invalid_argument("stance must be support or contradict");
}

const char* stance_name(neurofs::EvidenceStance stance) {
    return stance == neurofs::EvidenceStance::Support ? "support" : "contradict";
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
            std::cout << "source " << source.id << ' ' << source.kind << ' ' << source.locator
                      << " reliability=" << source.reliability
                      << " independence_key=" << source.independence_key << '\n';
            return EXIT_SUCCESS;
        }

        if (args.size() == 4 && args[0] == "source" && args[1] == "reliability") {
            const auto source_id = parse_id(args[2], "source-id");
            const double reliability = parse_number(args[3], "reliability");
            const auto source = database.set_source_reliability(source_id, reliability);
            std::cout << "source " << source.id << " reliability=" << source.reliability
                      << '\n';
            return EXIT_SUCCESS;
        }

        if (args.size() == 5 && args[0] == "item" && args[1] == "get-or-create") {
            const auto source_id = parse_id(args[2], "source-id");
            const auto item =
                database.get_or_create_information_item(source_id, args[3], args[4]);
            std::cout << "item " << item.id << " source=" << item.source_id
                      << " ref=" << item.external_ref << " hash=" << item.content_hash
                      << '\n';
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
            std::cout << "evidence " << observation.evidence.id
                      << " edge=" << observation.edge.id
                      << " stance=" << stance_name(observation.evidence.stance)
                      << " weight=" << observation.edge.weight
                      << " confidence=" << observation.edge.confidence
                      << " support=" << observation.summary.support_count
                      << " contradict=" << observation.summary.contradiction_count << '\n';
            return EXIT_SUCCESS;
        }

        if (args.size() == 3 && args[0] == "evidence" && args[1] == "list") {
            const auto edge_id = parse_id(args[2], "edge-id");
            const auto evidence = database.list_evidence(edge_id);
            for (const auto& item : evidence) {
                std::cout << item.id << '\t' << "item=" << item.information_item_id
                          << '\t' << "stance=" << stance_name(item.stance)
                          << '\t' << "confidence=" << item.extraction_confidence << '\n';
            }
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
