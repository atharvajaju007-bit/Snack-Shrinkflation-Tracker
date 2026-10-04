#pragma once
#include <string>
#include <vector>
#include <map>
#include "models.h"

struct BrandScore {
    std::string brand;
    double average_value_score;
    
    bool operator>(const BrandScore& other) const {
        return average_value_score > other.average_value_score;
    }
};

namespace BrandRanker {
    std::map<std::string, std::vector<BrandScore>> get_top_k_brands_per_category(
        const std::vector<Product>& products, int k = 5);
}
