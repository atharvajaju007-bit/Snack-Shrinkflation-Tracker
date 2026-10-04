#include "shrink_detector.h"
#include "constants.h"
#include <deque>

namespace ShrinkDetector {
    ShrinkEvent detect_shrink(const std::vector<PriceRecord>& history) {
        ShrinkEvent event;
        event.detected = false;
        
        if (history.size() < 2) return event;
        
        std::deque<PriceRecord> window;
        
        for (const auto& rec : history) {
            window.push_back(rec);
            
            if (window.size() > 2) {
                window.pop_front();
            }
            
            if (window.size() == 2) {
                const auto& prev = window.front();
                const auto& curr = window.back();
                
                if (curr.pack_size_g < prev.pack_size_g && curr.price_inr >= prev.price_inr) {
                    event.detected = true;
                    event.size_before_g = prev.pack_size_g;
                    event.size_after_g = curr.pack_size_g;
                    event.price_before = prev.price_inr;
                    event.price_after = curr.price_inr;
                    
                    event.size_change_pct = ((curr.pack_size_g - prev.pack_size_g) / prev.pack_size_g) * 100.0;
                    event.unit_price_change_pct = ((curr.price_per_100g - prev.price_per_100g) / prev.price_per_100g) * 100.0;
                    event.date = curr.date;
                    
                    double drop_magnitude = -event.size_change_pct; 
                    if (drop_magnitude < Constants::SEVERITY_SLIGHT_MAX) {
                        event.severity = Constants::SEVERITY_SLIGHT;
                    } else if (drop_magnitude <= Constants::SEVERITY_MEDIUM_MAX) {
                        event.severity = Constants::SEVERITY_MEDIUM;
                    } else {
                        event.severity = Constants::SEVERITY_LARGE;
                    }
                    
                    event.confirmed = (prev.source == "real" && curr.source == "real");
                }
            }
        }
        
        return event;
    }
}
