#pragma once
#include <vector>
#include "models.h"

// Time and Space Complexity for this structure/algorithm:
// std::deque (sliding window)
// Time: O(N) per product where N is history size.
// Space: O(1) extra space (or O(W) where W=2 is window size).
namespace ShrinkDetector {
    ShrinkEvent detect_shrink(const std::vector<PriceRecord>& history);
}
