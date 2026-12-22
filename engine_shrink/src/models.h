#pragma once
#include <string>
#include <vector>

struct PriceRecord {
    std::string date;
    double price_inr;
    double pack_size_g;
    double price_per_100g;
    std::string source;
};

struct ShrinkEvent {
    bool detected = false;
    double size_before_g = 0.0;
    double size_after_g = 0.0;
    double price_before = 0.0;
    double price_after = 0.0;
    double size_change_pct = 0.0;
    double unit_price_change_pct = 0.0;
    std::string date = "";
    std::string severity = "";
    bool confirmed = false;
};

// One change between two consecutive dated records of the same product.
struct PriceEvent {
    std::string type;                 // see Constants::EV_*
    std::string date;                 // date of the newer record
    double size_before_g = 0.0, size_after_g = 0.0;
    double price_before = 0.0, price_after = 0.0;
    double unit_before = 0.0, unit_after = 0.0;   // price per 100 g
    double size_change_pct = 0.0;
    double unit_price_change_pct = 0.0;
    std::string severity;
    bool confirmed = false;           // both records come from a verified source (real or reported)
    bool is_shrink() const { return type == "shrinkflation" || type == "stealth_shrink"; }
};

struct Product {
    std::string product_id;
    std::string name;
    std::string brand;
    std::string category;
    std::string barcode;
    
    // Time and Space Complexity for this structure:
    // Time: O(1) to append, O(N log N) to sort by date (one pass), O(N) for the shrink-detector scan.
    // Space: O(N) where N is the number of price history records for this product.
    std::vector<PriceRecord> history; 
    
    bool data_sufficient = false;
};
