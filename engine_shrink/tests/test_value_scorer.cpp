#include "../src/value_scorer.h"
#include <cassert>
#include <iostream>

static Product make(const std::string& id, const std::string& cat, double pp100) {
    Product p; p.product_id = id; p.category = cat;
    p.history.push_back({"2026-01-01", pp100 * 0.5, 50.0, pp100, "real"});
    return p;
}

void run_test_value_scorer() {
    std::cout << "Testing Value Scorer... ";
    std::vector<Product> ps = {make("A", "chips", 10), make("B", "chips", 15), make("C", "chips", 20), make("D", "namkeen", 99)};
    Product none; none.product_id = "E"; none.category = "chips";   // no history
    ps.push_back(none);
    ValueScorer vs(ps);
    ShrinkEvent no;
    assert(*vs.score(ps[0], no) == 100);        // cheapest per 100 g in the category
    assert(*vs.score(ps[1], no) == 50);
    assert(*vs.score(ps[2], no) == 0);          // dearest
    assert(*vs.score(ps[3], no) == 100);        // alone in its category: other categories do not affect it
    assert(!vs.score(none, no).has_value());    // no price -> null, never a guess
    ShrinkEvent shrunk; shrunk.detected = true; shrunk.unit_price_change_pct = 25.0;
    assert(*vs.score(ps[0], shrunk) == 75);     // 100 - 25 penalty
    assert(*vs.score(ps[2], shrunk) == 0);      // clamped at 0
    std::cout << "PASSED" << std::endl;
}
