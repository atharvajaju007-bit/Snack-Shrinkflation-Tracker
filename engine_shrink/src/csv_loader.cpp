#include "csv_loader.h"
#include <fstream>
#include <sstream>
#include <iostream>

namespace CSVLoader {

    static std::vector<std::string> parse_csv_line(const std::string& line) {
        std::vector<std::string> fields;
        std::stringstream ss(line);
        std::string field;
        while (std::getline(ss, field, ',')) {
            if (!field.empty() && field.back() == '\r') {
                field.pop_back();
            }
            fields.push_back(field);
        }
        if (!line.empty() && line.back() == ',') {
            fields.push_back("");
        }
        return fields;
    }

    std::unordered_map<std::string, Product> load_products(const std::string& filepath) {
        std::unordered_map<std::string, Product> store;
        std::ifstream file(filepath);
        if (!file.is_open()) return store;

        std::string line;
        bool first = true;
        while (std::getline(file, line)) {
            if (line.empty()) continue;
            if (first) { first = false; continue; }

            auto fields = parse_csv_line(line);
            if (fields.size() < 5) continue; 

            Product p;
            p.product_id = fields[0];
            p.name = fields[1];
            p.brand = fields[2];
            p.category = fields[3];
            p.barcode = fields[4];
            p.data_sufficient = false;
            store[p.product_id] = p;
        }
        return store;
    }

    void load_price_history(const std::string& filepath, std::unordered_map<std::string, Product>& store) {
        std::ifstream file(filepath);
        if (!file.is_open()) return;

        std::string line;
        bool first = true;
        while (std::getline(file, line)) {
            if (line.empty()) continue;
            if (first) { first = false; continue; }

            auto fields = parse_csv_line(line);
            if (fields.size() < 5) continue; 

            std::string product_id = fields[0];
            if (store.find(product_id) == store.end()) continue;

            PriceRecord rec;
            rec.date = fields[1];
            
            try {
                rec.price_inr = std::stod(fields[2]);
                rec.pack_size_g = std::stod(fields[3]);
            } catch (...) {
                continue; 
            }

            if (rec.pack_size_g <= 0 || rec.price_inr <= 0) continue; 

            rec.source = fields[4];
            rec.price_per_100g = 0.0; 
            
            store[product_id].history.push_back(rec);
        }
    }
}
