#include "../src/json_writer.h"
#include <iostream>
#include <cassert>
#include <fstream>
#include <sstream>

void run_test_json_writer() {
    std::cout << "Testing JSON Writer... ";
    
    std::vector<Product> products;
    Product p;
    p.product_id = "P001";
    p.history.push_back({"2026-01-01", 20.0, 52.0, 38.5, "real"});
    p.history.push_back({"2026-03-01", 20.0, 48.0, 41.7, "real"});
    products.push_back(p);
    Product empty; empty.product_id = "P002";      // no price record at all
    products.push_back(empty);
    
    std::string out_path = "test_output.json";
    JSONWriter::write_products_to_json(products, out_path);
    
    std::ifstream in(out_path);
    assert(in.is_open());
    std::stringstream buffer;
    buffer << in.rdbuf();
    std::string contents = buffer.str();
    
    // Check for some expected elements
    assert(contents.find("\"product_id\": \"P001\"") != std::string::npos);
    assert(contents.find("\"detected\": true") != std::string::npos);
    assert(contents.find("\"value_score\":") != std::string::npos);
    
    assert(contents.find("\"events\": [{\"type\": \"shrinkflation\"") != std::string::npos);
    assert(contents.find("\"source\": \"real\"") != std::string::npos);
    assert(contents.find("\"price_summary\": null") != std::string::npos);     // P002 has no history
    assert(contents.find("\"pack_now_g\": null") != std::string::npos);        // null, never 0
    in.close();
    
    std::cout << "PASSED" << std::endl;
}
