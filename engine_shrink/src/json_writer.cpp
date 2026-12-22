#include "json_writer.h"
#include "shrink_detector.h"
#include "brand_ranker.h"
#include "constants.h"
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

    // Writes one price event as a JSON object (no trailing newline).
    static void write_event(std::ostream& out, const PriceEvent& e) {
        out << "{\"type\": \"" << escape_json(e.type) << "\", \"date\": \"" << escape_json(e.date) << "\""
            << ", \"size_before_g\": " << num(e.size_before_g, 1) << ", \"size_after_g\": " << num(e.size_after_g, 1)
            << ", \"price_before\": " << num(e.price_before, 2) << ", \"price_after\": " << num(e.price_after, 2)
            << ", \"unit_before\": " << num(e.unit_before, 2) << ", \"unit_after\": " << num(e.unit_after, 2)
            << ", \"size_change_pct\": " << num(e.size_change_pct, 1) << ", \"unit_price_change_pct\": " << num(e.unit_price_change_pct, 1)
            << ", \"severity\": \"" << escape_json(e.severity) << "\", \"confirmed\": " << (e.confirmed ? "true" : "false") << "}";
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
            const std::vector<PriceEvent> events = ShrinkDetector::detect_events(p.history);
            std::experimental::optional<int> v_score = scorer.score(p, shrink);
            
            const bool has = !p.history.empty();
            out << "  {\n";
            out << "    \"product_id\": \"" << escape_json(p.product_id) << "\",\n";
            // No history means no price and no pack size: null, never 0, so the page can say "no price record yet".
            out << "    \"pack_now_g\": " << (has ? num(p.history.back().pack_size_g, 1) : std::string("null")) << ",\n";
            out << "    \"price_now\": " << (has ? num(p.history.back().price_inr, 2) : std::string("null")) << ",\n";
            out << "    \"price_per_100g_now\": " << (has ? num(p.history.back().price_per_100g, 2) : std::string("null")) << ",\n";
            
            // history array: one entry per dated record, with the raw price, pack size and source so the page can plot and cite it
            out << "    \"history\": [";
            for (size_t j = 0; j < p.history.size(); ++j) {
                const auto& r = p.history[j];
                out << "{\"date\": \"" << escape_json(r.date) << "\", \"price_per_100g\": " << num(r.price_per_100g, 2)
                    << ", \"price_inr\": " << num(r.price_inr, 2) << ", \"pack_size\": " << num(r.pack_size_g, 1)
                    << ", \"source\": \"" << escape_json(r.source) << "\"}";
                if (j + 1 < p.history.size()) out << ", ";
            }
            out << "],\n";

            // events array: every classified change between consecutive records
            out << "    \"events\": [";
            for (size_t j = 0; j < events.size(); ++j) {
                write_event(out, events[j]);
                if (j + 1 < events.size()) out << ", ";
            }
            out << "],\n";

            // price_summary: first record to latest record
            if (has) {
                const auto& f = p.history.front(); const auto& l = p.history.back();
                int verified = 0; for (const auto& r : p.history) if (Constants::is_verified_source(r.source)) ++verified;
                out << "    \"price_summary\": {\"records\": " << p.history.size() << ", \"verified_records\": " << verified
                    << ", \"first_date\": \"" << escape_json(f.date) << "\", \"last_date\": \"" << escape_json(l.date) << "\"";
                if (p.history.size() > 1 && f.price_per_100g > 0)
                    out << ", \"unit_price_change_pct\": " << num((l.price_per_100g - f.price_per_100g) / f.price_per_100g * 100.0, 1);
                else out << ", \"unit_price_change_pct\": null";
                out << "},\n";
            } else {
                out << "    \"price_summary\": null,\n";
            }
            
            // shrink object: the biggest shrink in the history (kept from contract v1)
            out << "    \"shrink\": {\n";
            if (shrink.detected) {
                out << "      \"detected\": true,\n";
                out << "      \"size_before_g\": " << num(shrink.size_before_g, 1) << ",\n";
                out << "      \"size_after_g\": " << num(shrink.size_after_g, 1) << ",\n";
                out << "      \"price_before\": " << num(shrink.price_before, 2) << ",\n";
                out << "      \"price_after\": " << num(shrink.price_after, 2) << ",\n";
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
