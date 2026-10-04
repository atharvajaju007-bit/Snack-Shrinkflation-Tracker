#pragma once
#include <array>
#include <string>
#include <unordered_map>
#include <vector>
namespace health {
enum Nut { ENERGY = 0, SAT, SUGAR, SALT, FIBRE, PROTEIN, NUT_COUNT };
inline const char* nut_name(int n) {
    static const char* k[NUT_COUNT] = {"energy_kj", "sat_fat_g", "sugars_g", "salt_g", "fibre_g", "protein_g"};
    return k[n];
}
struct Snapshot {                       // nutrition per 100 g, valid from a date
    std::string valid_from;
    std::array<double, NUT_COUNT> v{};
    std::array<bool, NUT_COUNT> has{};
    bool flagged_complete = false;      // is_complete column
    bool complete() const {
        if (!flagged_complete) return false;
        for (bool b : has) if (!b) return false;
        return true;
    }
};
struct Product {
    std::string id, name, brand, category, barcode;
    std::vector<Snapshot> snaps;        // sorted by valid_from after loading
};
// Hash map for O(1) average lookup by id; the vector keeps file order for output.
class ProductStore {
public:
    bool add(Product p) {
        if (idx_.count(p.id)) return false;
        idx_[p.id] = items_.size(); items_.push_back(std::move(p)); return true;
    }
    Product* find(const std::string& id) { auto it = idx_.find(id); return it == idx_.end() ? nullptr : &items_[it->second]; }
    const Product* find(const std::string& id) const { auto it = idx_.find(id); return it == idx_.end() ? nullptr : &items_[it->second]; }
    std::vector<Product>& items() { return items_; }
    const std::vector<Product>& items() const { return items_; }
private:
    std::vector<Product> items_;
    std::unordered_map<std::string, size_t> idx_;
};
}  // namespace health
