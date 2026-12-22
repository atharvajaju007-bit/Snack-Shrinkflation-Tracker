#pragma once
#include <vector>
#include "models.h"

// Time and Space Complexity for this structure/algorithm:
// std::deque (sliding window of the last two records)
// detect_events: Time O(N) per product, N = history size, one pass over a date-sorted history.
//                Space O(1) for the window plus O(E) for the E events returned.
// detect_shrink: O(N + E), picks the biggest pack-size drop among the shrink events.
namespace ShrinkDetector {
    // Every change between consecutive records, classified (shrinkflation, stealth_shrink, price_hike, price_cut, bigger_pack, resize).
    // History must be sorted by date, as Normalizer leaves it.
    std::vector<PriceEvent> detect_events(const std::vector<PriceRecord>& history);

    // Biggest shrink (shrinkflation or stealth_shrink) in the history, or detected=false.
    ShrinkEvent detect_shrink(const std::vector<PriceRecord>& history);
}
