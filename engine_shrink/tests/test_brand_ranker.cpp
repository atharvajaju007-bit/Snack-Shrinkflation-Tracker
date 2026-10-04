#include "../src/brand_ranker.h"
#include <iostream>
#include <cassert>

void run_test_brand_ranker() {
    std::cout << "Testing Brand Ranker... ";
    
    std::vector<Product> products;
    
    // Add some products
    for(int i=0; i<3; ++i) {
        Product p;
        p.category = "Snacks";
        p.brand = "BrandA";
        p.history.push_back({"2026-01-01", 10.0, 100.0, 10.0, "real"}); // value score 100
        products.push_back(p);
    }
    
    Product p_bad;
    p_bad.category = "Snacks";
    p_bad.brand = "BrandB";
    // Price stays same, size drops -> shrinkflation
    p_bad.history.push_back({"2026-01-01", 10.0, 100.0, 10.0, "real"});
    p_bad.history.push_back({"2026-02-01", 10.0, 80.0, 12.5, "real"});
    products.push_back(p_bad);
    
    auto rankings = BrandRanker::get_top_k_brands_per_category(products, 5);
    
    assert(rankings.count("Snacks") == 1);
    assert(rankings["Snacks"].size() == 2);
    // BrandA should be first since it didn't shrink
    assert(rankings["Snacks"][0].brand == "BrandA");
    assert(rankings["Snacks"][1].brand == "BrandB");
    
    std::cout << "PASSED" << std::endl;
}
