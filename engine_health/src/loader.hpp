#pragma once
#include <algorithm>
#include <cmath>
#include <cstdlib>
#include "csv.hpp"
#include "model.hpp"
namespace health {
struct LoadStats { int bad_rows = 0, orphan_rows = 0, duplicate_products = 0; };

inline bool parse_num(const std::string& s, double& out) {   // empty, junk or negative -> missing
    if (s.empty()) return false;
    char* end = nullptr; double v = std::strtod(s.c_str(), &end);
    if (end == s.c_str() || *end != '\0' || !std::isfinite(v) || v < 0) return false;
    out = v; return true;
}
inline int need(const Table& t, const std::string& c, const std::string& file) {
    int i = t.col(c);
    if (i < 0) throw std::runtime_error(file + ": missing column " + c);
    return i;
}
// Reads <dir>/products.csv and <dir>/nutrition.csv (contract v1). Bad rows are skipped and counted, never fatal.
inline LoadStats load(const std::string& dir, ProductStore& store) {
    LoadStats st;
    Table p = read_csv(dir + "/products.csv");
    int ci = need(p, "product_id", "products.csv"), cn = need(p, "name", "products.csv"), cb = need(p, "brand", "products.csv"),
        cc = need(p, "category", "products.csv"), cr = need(p, "barcode", "products.csv");
    for (auto& r : p.rows) {
        if (r[ci].empty() || r[cn].empty()) { ++st.bad_rows; continue; }
        if (!store.add({r[ci], r[cn], r[cb], r[cc], r[cr], {}})) ++st.duplicate_products;
    }
    Table n = read_csv(dir + "/nutrition.csv");
    int ni = need(n, "product_id", "nutrition.csv"), nd = need(n, "valid_from", "nutrition.csv"), nc = need(n, "is_complete", "nutrition.csv");
    int col[NUT_COUNT];
    for (int k = 0; k < NUT_COUNT; ++k) col[k] = need(n, nut_name(k), "nutrition.csv");
    for (auto& r : n.rows) {
        Product* prod = store.find(r[ni]);
        if (!prod) { ++st.orphan_rows; continue; }
        if (r[nd].empty()) { ++st.bad_rows; continue; }
        Snapshot s; s.valid_from = r[nd]; s.flagged_complete = (r[nc] == "1");
        for (int k = 0; k < NUT_COUNT; ++k) s.has[k] = parse_num(r[col[k]], s.v[k]);
        prod->snaps.push_back(s);
    }
    for (auto& prod : store.items())
        std::stable_sort(prod.snaps.begin(), prod.snaps.end(), [](const Snapshot& a, const Snapshot& b) { return a.valid_from < b.valid_from; });
    return st;
}
}  // namespace health
