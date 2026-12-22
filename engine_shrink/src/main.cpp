// engine_shrink: reads products.csv + price_history.csv, writes shrink_results.json.
// Usage: shrink <data_dir> <out_json>
#include <algorithm>
#include <fstream>
#include <iostream>
#include <map>
#include "brand_ranker.h"
#include "csv_loader.h"
#include "json_writer.h"
#include "normalizer.h"
#include "shrink_detector.h"

int main(int argc, char* argv[]) {
    if (argc < 3) {
        std::cerr << "usage: shrink <data_dir> <out_json>\n";
        return 2;
    }
    const std::string dir = argv[1];
    auto store = CSVLoader::load_products(dir + "/products.csv");
    if (store.empty()) {
        std::cerr << "error: no products loaded from " << dir << "/products.csv\n";
        return 1;
    }
    if (!std::ifstream(dir + "/price_history.csv")) {
        std::cerr << "error: cannot open " << dir << "/price_history.csv\n";
        return 1;
    }
    CSVLoader::load_price_history(dir + "/price_history.csv", store);
    Normalizer::normalize_and_sort_history(store);

    std::vector<Product> products;                 // unordered_map -> vector, sorted by id for stable output
    products.reserve(store.size());
    for (auto& kv : store) products.push_back(std::move(kv.second));
    std::sort(products.begin(), products.end(),
              [](const Product& a, const Product& b) { return a.product_id < b.product_id; });

    if (!JSONWriter::write_products_to_json(products, argv[2])) {
        std::cerr << "error: cannot write " << argv[2] << "\n";
        return 1;
    }

    int insufficient = 0;
    std::map<std::string, int> by_type;
    for (const auto& p : products) {
        if (!p.data_sufficient) { ++insufficient; continue; }
        for (const auto& ev : ShrinkDetector::detect_events(p.history)) ++by_type[ev.type];
    }
    int priced = static_cast<int>(products.size()) - insufficient;
    std::cerr << products.size() << " products, " << priced << " with 2+ dated price records, " << insufficient << " without enough history";
    for (const auto& kv : by_type) std::cerr << " | " << kv.first << ": " << kv.second;
    std::cerr << " -> " << argv[2] << "\n";
    return 0;
}
