// engine_health: reads products.csv + nutrition.csv, writes health_results.json (contract v1).
// Usage: health <data_dir> <out_json> [--search <prefix>] [--groups]
#include <iostream>
#include "analysis.hpp"
#include "json_out.hpp"
#include "loader.hpp"
#include "trie.hpp"
#include "union_find.hpp"
using namespace health;

int main(int argc, char** argv) {
    if (argc < 3) { std::cerr << "usage: health <data_dir> <out_json> [--search <prefix>] [--groups]\n"; return 2; }
    std::string search; bool groups = false;
    for (int i = 3; i < argc; ++i) {
        std::string a = argv[i];
        if (a == "--search" && i + 1 < argc) search = argv[++i];
        else if (a == "--groups") groups = true;
    }
    try {
        ProductStore store; LoadStats ls = load(argv[1], store);
        std::vector<Entry> entries; CategoryBench bench;
        for (const Product& p : store.items()) {                 // pass 1: score the latest snapshot
            Entry e; e.id = p.id;
            if (!p.snaps.empty() && p.snaps.back().complete()) {
                e.complete = true; e.score = score_snapshot(p.category, p.name, p.snaps.back()); e.values = p.snaps.back().v;
                e.changes = nutrition_changes(p.snaps);
                bench.add(p.category, e.score->score100);
            }
            entries.push_back(std::move(e));
        }
        bench.finalize();
        for (size_t i = 0; i < entries.size(); ++i) {            // pass 2: category rank
            const Product& p = store.items()[i];
            entries[i].size = bench.size(p.category);
            if (entries[i].score) entries[i].rank = bench.rank(p.category, entries[i].score->score100);
        }
        write_json(argv[2], entries);
        int incomplete = 0; for (auto& e : entries) if (!e.complete) ++incomplete;
        std::cerr << entries.size() << " products, " << incomplete << " not enough data, skipped rows: " << ls.bad_rows << " bad, "
                  << ls.orphan_rows << " orphan, " << ls.duplicate_products << " duplicate ids -> " << argv[2] << "\n";
        if (!search.empty()) {
            Trie t;
            for (const Product& p : store.items()) { t.insert_text(p.name, p.id); t.insert_text(p.brand, p.id); t.insert_text(p.category, p.id); }
            for (auto& id : t.search(search)) std::cout << id << "  " << store.find(id)->name << "\n";
            std::cout << "suggestions:"; for (auto& w : t.suggest(search, 5)) std::cout << " " << w; std::cout << "\n";
        }
        if (groups) {
            const auto& it = store.items(); UnionFind uf(it.size()); std::unordered_map<std::string, size_t> first;
            for (size_t i = 0; i < it.size(); ++i) {
                auto k = group_key(it[i].name, it[i].brand);
                auto f = first.find(k);
                if (f == first.end()) first[k] = i; else uf.unite(f->second, i);
            }
            std::unordered_map<size_t, std::vector<std::string>> g;
            for (size_t i = 0; i < it.size(); ++i) g[uf.find(i)].push_back(it[i].id);
            for (auto& p : g) if (p.second.size() > 1) { std::cout << "same product family:"; for (auto& id : p.second) std::cout << " " << id; std::cout << "\n"; }
        }
    } catch (const std::exception& e) { std::cerr << "error: " << e.what() << "\n"; return 1; }
    return 0;
}
