#include "normalizer.h"
#include <algorithm>

namespace Normalizer {
    void normalize_and_sort_history(std::unordered_map<std::string, Product>& store) {
        for (auto& pair : store) {
            auto& product = pair.second;
            std::sort(product.history.begin(), product.history.end(),
                      [](const PriceRecord& a, const PriceRecord& b) {
                          return a.date < b.date;
                      });

            auto it = std::unique(product.history.begin(), product.history.end(),
                                  [](const PriceRecord& a, const PriceRecord& b) {
                                      return a.date == b.date;
                                  });
            product.history.erase(it, product.history.end());

            int valid_records = 0;
            for (auto& rec : product.history) {
                if (rec.pack_size_g > 0) {
                    rec.price_per_100g = (rec.price_inr / rec.pack_size_g) * 100.0;
                    valid_records++;
                }
            }

            product.data_sufficient = (valid_records >= 2);
        }
    }
}
