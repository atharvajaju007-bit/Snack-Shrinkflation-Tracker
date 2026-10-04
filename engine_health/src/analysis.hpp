#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <functional>
#include <string>
#include <unordered_map>
#include <vector>
#include "model.hpp"
namespace health {
// FNV-1a 64-bit hash of a snapshot's nutrient values (rounded to 2 dp). O(1): always 6 fields.
inline uint64_t snapshot_hash(const Snapshot& s) {
    uint64_t h = 1469598103934665603ULL;
    char buf[32];
    for (int k = 0; k < NUT_COUNT; ++k) {
        int n = std::snprintf(buf, sizeof buf, "%.2f|", s.v[k]);
        for (int i = 0; i < n; ++i) { h ^= (unsigned char)buf[i]; h *= 1099511628211ULL; }
    }
    return h;
}
struct Change { int nutrient; double from, to, pct; };
// Compares the oldest and newest COMPLETE snapshots. Equal hashes mean "no change" without comparing fields.
// A nutrient whose old value is 0 has no defined percentage and is skipped.
inline std::vector<Change> nutrition_changes(const std::vector<Snapshot>& snaps) {
    const Snapshot *a = nullptr, *b = nullptr;
    for (auto& s : snaps) if (s.complete()) { if (!a) a = &s; b = &s; }
    std::vector<Change> out;
    if (!a || a == b || snapshot_hash(*a) == snapshot_hash(*b)) return out;
    for (int k = 0; k < NUT_COUNT; ++k)
        if (std::fabs(a->v[k] - b->v[k]) > 1e-9 && a->v[k] > 0) out.push_back({k, a->v[k], b->v[k], (b->v[k] - a->v[k]) / a->v[k] * 100.0});
    return out;
}
// Category benchmark: one descending-sorted score vector per category.
// finalize O(n log n); rank and size queries O(log n) by binary search. Ties share a rank (1 = healthiest).
class CategoryBench {
public:
    void add(const std::string& cat, int score) { scores_[cat].push_back(score); }
    void finalize() { for (auto& p : scores_) std::sort(p.second.begin(), p.second.end(), std::greater<int>()); }
    int rank(const std::string& cat, int score) const {
        auto it = scores_.find(cat);
        if (it == scores_.end()) return 0;
        return (int)(std::lower_bound(it->second.begin(), it->second.end(), score, std::greater<int>()) - it->second.begin()) + 1;
    }
    int size(const std::string& cat) const { auto it = scores_.find(cat); return it == scores_.end() ? 0 : (int)it->second.size(); }
private:
    std::unordered_map<std::string, std::vector<int>> scores_;
};
}  // namespace health
