#pragma once
#include <string>

namespace Constants {
    // Severity bands. Shrink events use the pack-size drop in %, price events use the unit-price change in %.
    constexpr double SEVERITY_SLIGHT_MAX = 5.0;
    constexpr double SEVERITY_MEDIUM_MAX = 15.0;
    const std::string SEVERITY_SLIGHT = "slight";
    const std::string SEVERITY_MEDIUM = "medium";
    const std::string SEVERITY_LARGE = "large";

    // A change smaller than this (in %) between two records is treated as "no change" (rounding noise).
    constexpr double SIZE_TOLERANCE_PCT = 0.5;
    constexpr double UNIT_PRICE_TOLERANCE_PCT = 0.5;

    // Event types written to the JSON.
    const std::string EV_SHRINKFLATION = "shrinkflation";   // pack got smaller, price same or higher
    const std::string EV_STEALTH_SHRINK = "stealth_shrink"; // pack got smaller, price fell but by less than the pack did
    const std::string EV_PRICE_HIKE = "price_hike";         // price per 100 g rose without the pack getting smaller
    const std::string EV_PRICE_CUT = "price_cut";           // price per 100 g fell without the pack getting bigger
    const std::string EV_BIGGER_PACK = "bigger_pack";       // pack got bigger and price per 100 g fell
    const std::string EV_RESIZE = "resize";                 // pack size changed, price per 100 g about the same

    // Sources whose pack size and price were checked by a person against a document or a pack.
    inline bool is_verified_source(const std::string& s) { return s == "real" || s == "reported"; }
}
