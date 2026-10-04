#include <iostream>
#include <cassert>
#include "../src/csv_loader.h"
#include "../src/normalizer.h"

void run_test_csv_loader() {
    auto store = CSVLoader::load_products("sample/sample_products.csv");
    assert(store.size() == 5);
    assert(store.find("P001") != store.end());
    
    CSVLoader::load_price_history("sample/sample_price_history.csv", store);
    
    assert(store["P001"].history.size() == 2);
    
    Normalizer::normalize_and_sort_history(store);
    
    assert(store["P001"].data_sufficient == true);
    assert(store["P001"].history[0].price_per_100g > 0);
    
    assert(store.find("P004") != store.end());
    assert(store["P004"].data_sufficient == false);
    assert(store["P004"].history.size() == 1);
    
    std::cout << "CSV Loader tests passed." << std::endl;
}
