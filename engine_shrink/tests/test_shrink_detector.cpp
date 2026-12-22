#include <iostream>
#include <cassert>
#include <cmath>
#include "../src/models.h"
#include "../src/shrink_detector.h"

void run_test_shrink_detector() {
    // P001: clear shrink (52g to 48g at same price)
    std::vector<PriceRecord> h1 = {
        {"2026-01-01", 20.0, 52.0, 38.46, "real"},
        {"2026-03-01", 20.0, 48.0, 41.66, "real"}
    };
    auto e1 = ShrinkDetector::detect_shrink(h1);
    assert(e1.detected == true);
    assert(e1.size_before_g == 52.0);
    assert(e1.size_after_g == 48.0);
    assert(e1.confirmed == true);
    assert(e1.severity == "medium");

    // P002: price rise with same size
    std::vector<PriceRecord> h2 = {
        {"2026-01-01", 30.0, 100.0, 30.0, "real"},
        {"2026-04-01", 35.0, 100.0, 35.0, "synthetic"}
    };
    auto e2 = ShrinkDetector::detect_shrink(h2);
    assert(e2.detected == false);

    // P003: clean no change
    std::vector<PriceRecord> h3 = {
        {"2026-01-01", 50.0, 200.0, 25.0, "real"},
        {"2026-05-01", 50.0, 200.0, 25.0, "real"}
    };
    auto e3 = ShrinkDetector::detect_shrink(h3);
    assert(e3.detected == false);

    // P005: size increase
    std::vector<PriceRecord> h5 = {
        {"2026-01-01", 40.0, 300.0, 13.33, "real"},
        {"2026-06-01", 40.0, 350.0, 11.42, "real"}
    };
    auto e5 = ShrinkDetector::detect_shrink(h5);
    assert(e5.detected == false);

    // ---- detect_events: every change is classified ----
    auto first = [](const std::vector<PriceRecord>& h) { auto v = ShrinkDetector::detect_events(h); assert(v.size() == 1); return v[0]; };

    // price hike with the same pack (the "price maxing, same amount" case)
    auto hike = first({{"2026-01-01", 30.0, 100.0, 30.0, "real"}, {"2026-04-01", 35.0, 100.0, 35.0, "reported"}});
    assert(hike.type == "price_hike" && hike.confirmed == true);
    assert(std::fabs(hike.unit_price_change_pct - 16.67) < 0.01);
    assert(hike.severity == "large");

    // stealth shrink: pack 100 g -> 90 g, price 20 -> 19 (unit price still up 5.3%)
    auto stealth = first({{"2026-01-01", 20.0, 100.0, 20.0, "real"}, {"2026-02-01", 19.0, 90.0, 21.1, "real"}});
    assert(stealth.type == "stealth_shrink");
    assert(std::fabs(stealth.unit_price_change_pct - 5.56) < 0.01);

    // proportional shrink is not a hidden price rise
    std::vector<PriceRecord> proportional = {{"2026-01-01", 20.0, 100.0, 20.0, "real"}, {"2026-02-01", 18.0, 90.0, 20.0, "real"}};
    assert(first(proportional).type == "resize");
    assert(ShrinkDetector::detect_shrink(proportional).detected == false);

    // price cut, bigger pack, resize
    assert(first({{"2026-01-01", 54.0, 1000.0, 5.4, "reported"}, {"2026-02-01", 53.0, 1000.0, 5.3, "reported"}}).type == "price_cut");
    assert(first({{"2026-01-01", 40.0, 300.0, 13.3, "real"}, {"2026-06-01", 40.0, 350.0, 11.4, "real"}}).type == "bigger_pack");
    assert(first({{"2026-01-01", 42.0, 1000.0, 4.2, "reported"}, {"2026-02-01", 44.0, 1050.0, 4.19, "reported"}}).type == "resize");

    // synthetic or openprices records never give a confirmed event
    assert(first({{"2026-01-01", 20.0, 52.0, 38.46, "real"}, {"2026-03-01", 20.0, 48.0, 41.66, "synthetic"}}).confirmed == false);
    assert(first({{"2026-01-01", 20.0, 52.0, 38.46, "openprices"}, {"2026-03-01", 20.0, 48.0, 41.66, "real"}}).confirmed == false);

    // a full timeline (Nandini toned milk): resize, then shrinkflation, then a big hike
    std::vector<PriceRecord> nandini = {
        {"2024-06-25", 42.0, 1000.0, 4.2, "reported"}, {"2024-06-26", 44.0, 1050.0, 4.19, "reported"},
        {"2025-04-01", 46.0, 1000.0, 4.6, "reported"}, {"2026-11-01", 54.0, 1000.0, 5.4, "reported"}};
    auto ne = ShrinkDetector::detect_events(nandini);
    assert(ne.size() == 3);
    assert(ne[0].type == "resize" && ne[1].type == "shrinkflation" && ne[2].type == "price_hike");
    assert(ne[1].confirmed && ne[1].date == "2025-04-01");
    auto ns = ShrinkDetector::detect_shrink(nandini);
    assert(ns.detected && ns.size_before_g == 1050.0 && ns.size_after_g == 1000.0);

    // two shrinks: detect_shrink reports the bigger one, not the last one
    auto big = ShrinkDetector::detect_shrink({{"2026-01-01", 20.0, 100.0, 20.0, "real"}, {"2026-02-01", 20.0, 80.0, 25.0, "real"},
                                              {"2026-03-01", 20.0, 78.0, 25.6, "real"}});
    assert(big.detected && big.size_before_g == 100.0 && big.size_after_g == 80.0);

    // no history / one record -> no events
    assert(ShrinkDetector::detect_events({}).empty());
    assert(ShrinkDetector::detect_events({{"2026-01-01", 20.0, 50.0, 40.0, "real"}}).empty());

    std::cout << "Shrink Detector tests passed." << std::endl;
}
