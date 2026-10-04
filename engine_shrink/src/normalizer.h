#pragma once
#include <unordered_map>
#include <string>
#include "models.h"

namespace Normalizer {
    void normalize_and_sort_history(std::unordered_map<std::string, Product>& store);
}
