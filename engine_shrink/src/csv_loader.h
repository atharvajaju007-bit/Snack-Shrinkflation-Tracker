#pragma once
#include <string>
#include <unordered_map>
#include "models.h"

// Time and Space Complexity for this structure:
// std::unordered_map<std::string, Product>
// Time: O(1) average case for insertion and lookup by product_id. O(N) worst case.
// Space: O(P) where P is the number of unique products.
namespace CSVLoader {
    std::unordered_map<std::string, Product> load_products(const std::string& filepath);
    void load_price_history(const std::string& filepath, std::unordered_map<std::string, Product>& store);
}
