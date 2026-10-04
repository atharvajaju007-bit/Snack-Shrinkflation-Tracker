#include "json_writer.h"
#include "shrink_detector.h"
#include "brand_ranker.h"
#include <fstream>
#include <sstream>
#include <iomanip>
#include <cmath>

#include <experimental/optional>
#include "value_scorer.h"

namespace JSONWriter {

    int calculate_value_score(const Product& product, const ShrinkEvent& shrink) {
        (void)product; // Suppress unused warning
        int score = 100;
        if (shrink.detected) {
            score -= static_cast<int>(shrink.unit_price_change_pct);
        }
        if (score < 0) score = 0;
        if (score > 100) score = 100;
        return score;
    }
    
    static std::string escape_json(const std::string& s) {
        std::string res;
        for (char c : s) {
            if (c == '"') res += "\\\"";
            else if (c == '\\') res += "\\\\";
            else if (c == '\b') res += "\\b";
            else if (c == '\f') res += "\\f";
            else if (c == '\n') res += "\\n";
            else if (c == '\r') res += "\\r";
            else if (c == '\t') res += "\\t";
            else res += c;
        }
        return res;
    }

    // Fixed decimals with trailing zeros removed (41.70 -> 41.7), so the JSON matches the contract examples.
    static std::string num(double v, int dp) {
        std::ostringstream s;
        s << std::fixed << std::setprecision(dp) << v;
        std::string t = s.str();
        if (t.find('.') != std::string::npos) {
            while (t.back() == '0') t.pop_back();
            if (t.back() == '.') t.pop_back();
        }
        return t == "-0" ? "0" : t;
    }

    bool write_products_to_json(const std::vector<Product>& products, const std::string& output_path) {

        std::ofstream out(output_path);
        if (!out.is_open()) return false;
        const ValueScorer scorer(products);
        
        out << "{\n";
        out << "  \"products\": [\n";
        for (size_t i = 0; i < products.size(); ++i) {
            const auto& p = products[i];
            
            ShrinkEvent shrink = ShrinkDetector::detect_shrink(p.history);
            std::experimental::optional<int> v_score = scorer.score(p, shrink);
            
            double pack_now = p.history.empty() ? 0.0 : p.history.back().pack_size_g;
            double price_now = p.history.empty() ? 0.0 : p.history.back().price_inr;
            double price_100g = p.history.empty() ? 0.0 : p.history.back().price_per_100g;
            
            out << "  {\n";
            out << "    \"product_id\": \"" << escape_json(p.product_id) << "\",\n";
            out << "    \"pack_now_g\": " << pack_now << ",\n";
            out << "    \"price_now\": " << price_now << ",\n";
            out << "    \"price_per_100g_now\": " << num(price_100g, 2) << ",\n";
            
            // history array
            out << "    \"history\": [";
            for (size_t j = 0; j < p.history.size(); ++j) {
                out << "{\"date\": \"" << escape_json(p.history[j].date) << "\", \"price_per_100g\": " << num(p.history[j].price_per_100g, 2) << "}";
                if (j + 1 < p.history.size()) out << ", ";
            }
            out << "],\n";
            
            // shrink object
            out << "    \"shrink\": {\n";
            if (shrink.detected) {
                out << "      \"detected\": true,\n";
                out << "      \"size_before_g\": " << shrink.size_before_g << ",\n";
                out << "      \"size_after_g\": " << shrink.size_after_g << ",\n";
                out << "      \"price_before\": " << shrink.price_before << ",\n";
                out << "      \"price_after\": " << shrink.price_after << ",\n";
                out << "      \"size_change_pct\": " << num(shrink.size_change_pct, 1) << ",\n";
                out << "      \"unit_price_change_pct\": " << num(shrink.unit_price_change_pct, 1) << ",\n";
                out << "      \"date\": \"" << escape_json(shrink.date) << "\",\n";
                out << "      \"severity\": \"" << escape_json(shrink.severity) << "\",\n";
                out << "      \"confirmed\": " << (shrink.confirmed ? "true" : "false") << "\n";
            } else {
                out << "      \"detected\": false,\n";
                out << "      \"size_before_g\": null,\n";
                out << "      \"size_after_g\": null,\n";
                out << "      \"price_before\": null,\n";
                out << "      \"price_after\": null,\n";
                out << "      \"size_change_pct\": null,\n";
                out << "      \"unit_price_change_pct\": null,\n";
                out << "      \"date\": null,\n";
                out << "      \"severity\": null,\n";
                out << "      \"confirmed\": null\n";
            }
            out << "    },\n";
            
            out << "    \"value_score\": " << (v_score ? std::to_string(*v_score) : std::string("null")) << ",\n";
            out << "    \"data_sufficient\": " << (p.data_sufficient ? "true" : "false") << "\n";
            
            out << "  }";
            if (i + 1 < products.size()) out << ",";
            out << "\n";
        }
        out << "  ],\n";
        
        out << "  \"brand_ranking\": {\n";
        auto rankings = BrandRanker::get_top_k_brands_per_category(products, 5);
        size_t cat_idx = 0;
        for (const auto& cat_pair : rankings) {
            out << "    \"" << escape_json(cat_pair.first) << "\": [\n";
            size_t b_idx = 0;
            for (const auto& b : cat_pair.second) {
                out << "      {\"brand\": \"" << escape_json(b.brand) << "\", \"score\": " << num(b.average_value_score, 1) << "}";
                if (b_idx + 1 < cat_pair.second.size()) out << ",";
                out << "\n";
                b_idx++;
            }
            out << "    ]";
            if (cat_idx + 1 < rankings.size()) out << ",";
            out << "\n";
            cat_idx++;
        }
        out << "  }\n";
        out << "}\n";
        return true;
    }
}
