#include <iostream>
#include <cassert>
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

    std::cout << "Shrink Detector tests passed." << std::endl;
}
