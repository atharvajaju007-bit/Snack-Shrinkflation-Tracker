#pragma once
#include <string>
#include <vector>
#include "models.h"

namespace JSONWriter {
    int calculate_value_score(const Product& product, const ShrinkEvent& shrink);
    bool write_products_to_json(const std::vector<Product>& products, const std::string& output_path);
}
