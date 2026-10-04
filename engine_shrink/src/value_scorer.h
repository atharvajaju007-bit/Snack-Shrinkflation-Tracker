#pragma once
#include <experimental/optional>
#include <string>
#include <unordered_map>
#include <vector>
#include "models.h"
#include "segment_tree.h"

// Value score, 0 to 100, higher = better deal.
//   position = where the product's latest price per 100 g sits in its category, cheapest = 100, dearest = 0
//   score    = position - shrink penalty (the existing rule: unit-price rise in %, only when a shrink is detected)
// A category where every product costs the same per 100 g gives position 100.
// No price history at all gives no score (null), never a guess.
//
// Time and Space Complexity:
// Constructor: one SegmentTree per category over the latest price per 100 g.
//   Build O(m) and range query O(log m) for the category's min and max, where m = products in the category. Space O(m).
// score(): O(1) hash lookup of the stored range.
class ValueScorer {
public:
    explicit ValueScorer(const std::vector<Product>& products);
    std::experimental::optional<int> score(const Product& product, const ShrinkEvent& shrink) const;
private:
    struct Range { double min_val; double max_val; };
    std::unordered_map<std::string, Range> ranges_;
};
