#include "value_scorer.h"
#include <algorithm>
#include <cmath>
#include "json_writer.h"

ValueScorer::ValueScorer(const std::vector<Product>& products) {
    std::unordered_map<std::string, std::vector<double>> prices;   // category -> latest price per 100 g
    for (const auto& p : products)
        if (!p.history.empty()) prices[p.category].push_back(p.history.back().price_per_100g);
    for (const auto& kv : prices) {
        SegmentTree tree(kv.second);
        SegmentTreeResult r = tree.query(0, static_cast<int>(kv.second.size()) - 1);
        ranges_[kv.first] = {r.min_val, r.max_val};
    }
}

std::experimental::optional<int> ValueScorer::score(const Product& product, const ShrinkEvent& shrink) const {
    if (product.history.empty()) return std::experimental::nullopt;
    auto it = ranges_.find(product.category);
    if (it == ranges_.end()) return std::experimental::nullopt;               // product was not part of the scorer's input
    const double now = product.history.back().price_per_100g;
    const double span = it->second.max_val - it->second.min_val;
    const double position = span > 0 ? 100.0 * (it->second.max_val - now) / span : 100.0;
    const int penalty = 100 - JSONWriter::calculate_value_score(product, shrink);   // 0 when no shrink
    return std::max(0, std::min(100, static_cast<int>(std::lround(position)) - penalty));
}
