#include "shrink_detector.h"
#include "constants.h"
#include <cmath>
#include <deque>

namespace ShrinkDetector {

    static std::string band(double magnitude) {
        if (magnitude < Constants::SEVERITY_SLIGHT_MAX) return Constants::SEVERITY_SLIGHT;
        if (magnitude <= Constants::SEVERITY_MEDIUM_MAX) return Constants::SEVERITY_MEDIUM;
        return Constants::SEVERITY_LARGE;
    }

    // Classify one pair of records. Returns false when nothing changed beyond the tolerance.
    static bool classify(const PriceRecord& prev, const PriceRecord& curr, PriceEvent& ev) {
        const double unit_prev = prev.price_inr / prev.pack_size_g * 100.0;   // computed here so the result never depends on a stale field
        const double unit_curr = curr.price_inr / curr.pack_size_g * 100.0;
        const double size_pct = (curr.pack_size_g - prev.pack_size_g) / prev.pack_size_g * 100.0;
        const double unit_pct = (unit_curr - unit_prev) / unit_prev * 100.0;
        const bool size_down = size_pct < -Constants::SIZE_TOLERANCE_PCT;
        const bool size_up = size_pct > Constants::SIZE_TOLERANCE_PCT;
        const bool unit_up = unit_pct > Constants::UNIT_PRICE_TOLERANCE_PCT;
        const bool unit_down = unit_pct < -Constants::UNIT_PRICE_TOLERANCE_PCT;

        std::string type;
        if (size_down) {
            if (unit_up) type = curr.price_inr >= prev.price_inr ? Constants::EV_SHRINKFLATION : Constants::EV_STEALTH_SHRINK;
            else if (unit_down) type = Constants::EV_PRICE_CUT;
            else type = Constants::EV_RESIZE;
        } else if (size_up) {
            if (unit_down) type = Constants::EV_BIGGER_PACK;
            else if (unit_up) type = Constants::EV_PRICE_HIKE;
            else type = Constants::EV_RESIZE;
        } else {
            if (unit_up) type = Constants::EV_PRICE_HIKE;
            else if (unit_down) type = Constants::EV_PRICE_CUT;
            else return false;
        }
        ev.type = type;
        ev.date = curr.date;
        ev.size_before_g = prev.pack_size_g;  ev.size_after_g = curr.pack_size_g;
        ev.price_before = prev.price_inr;     ev.price_after = curr.price_inr;
        ev.unit_before = unit_prev;           ev.unit_after = unit_curr;
        ev.size_change_pct = size_pct;        ev.unit_price_change_pct = unit_pct;
        ev.severity = ev.is_shrink() ? band(-size_pct) : band(std::fabs(unit_pct));
        ev.confirmed = Constants::is_verified_source(prev.source) && Constants::is_verified_source(curr.source);
        return true;
    }

    std::vector<PriceEvent> detect_events(const std::vector<PriceRecord>& history) {
        std::vector<PriceEvent> events;
        if (history.size() < 2) return events;
        std::deque<PriceRecord> window;
        for (const auto& rec : history) {
            if (rec.pack_size_g <= 0 || rec.price_inr <= 0) continue;
            window.push_back(rec);
            if (window.size() > 2) window.pop_front();
            if (window.size() == 2) {
                PriceEvent ev;
                if (classify(window.front(), window.back(), ev)) events.push_back(ev);
            }
        }
        return events;
    }

    ShrinkEvent detect_shrink(const std::vector<PriceRecord>& history) {
        ShrinkEvent event;
        event.detected = false;
        const PriceEvent* best = nullptr;
        const auto events = detect_events(history);
        for (const auto& ev : events)
            if (ev.is_shrink() && (!best || ev.size_change_pct < best->size_change_pct)) best = &ev;   // most negative = biggest drop
        if (!best) return event;
        event.detected = true;
        event.size_before_g = best->size_before_g;
        event.size_after_g = best->size_after_g;
        event.price_before = best->price_before;
        event.price_after = best->price_after;
        event.size_change_pct = best->size_change_pct;
        event.unit_price_change_pct = best->unit_price_change_pct;
        event.date = best->date;
        event.severity = best->severity;
        event.confirmed = best->confirmed;
        return event;
    }
}
