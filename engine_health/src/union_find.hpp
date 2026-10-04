// Optional: groups renamed or repackaged versions of one product. Amortised near O(1) (inverse Ackermann).
#pragma once
#include <cctype>
#include <numeric>
#include <string>
#include <vector>
namespace health {
class UnionFind {
public:
    explicit UnionFind(size_t n) : p_(n), r_(n, 0) { std::iota(p_.begin(), p_.end(), 0); }
    size_t find(size_t x) { size_t root = x; while (p_[root] != root) root = p_[root]; while (p_[x] != root) { size_t n = p_[x]; p_[x] = root; x = n; } return root; }
    void unite(size_t a, size_t b) {
        a = find(a); b = find(b); if (a == b) return;
        if (r_[a] < r_[b]) std::swap(a, b);
        p_[b] = a; if (r_[a] == r_[b]) ++r_[a];
    }
private:
    std::vector<size_t> p_; std::vector<int> r_;
};
// Same brand + same name after dropping digits, units and punctuation => same product family.
inline std::string group_key(const std::string& name, const std::string& brand) {
    std::string out, w;
    auto flush = [&] { if (!w.empty() && w != "g" && w != "gm" && w != "kg" && w != "ml" && w != "pack") out += w + " "; w.clear(); };
    for (char c : name + " ") { if (std::isalpha((unsigned char)c)) w += (char)std::tolower((unsigned char)c); else flush(); }
    std::string b; for (char c : brand) if (std::isalnum((unsigned char)c)) b += (char)std::tolower((unsigned char)c);
    return b + "|" + out;
}
}  // namespace health
