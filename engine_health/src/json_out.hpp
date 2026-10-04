#pragma once
#include <cstdio>

#include <fstream>
#include <experimental/optional>
#include <sstream>
#include "analysis.hpp"
#include "scorer.hpp"
namespace health {
struct Entry {
    std::string id; bool complete = false;
    std::experimental::optional<Score> score; std::vector<Change> changes;
    int rank = 0, size = 0;
    std::array<double, NUT_COUNT> values{};   // nutrition per 100 g of the snapshot that was scored
};
inline std::string num(double v) {          // 12 -> "12", 1.80 -> "1.8", 12.5 -> "12.5"
    char b[40]; std::snprintf(b, sizeof b, "%.2f", v); std::string s = b;
    while (s.back() == '0') s.pop_back();
    if (s.back() == '.') s.pop_back();
    return s;
}
inline std::string esc(const std::string& s) {
    std::string o;
    for (unsigned char c : s) { if (c == '"' || c == '\\') { o += '\\'; o += (char)c; } else if (c < 0x20) o += ' '; else o += (char)c; }
    return o;
}
inline void write_json(const std::string& path, const std::vector<Entry>& es) {

    std::ofstream f(path);
    if (!f) throw std::runtime_error("cannot write " + path);
    f << "[\n";
    for (size_t i = 0; i < es.size(); ++i) {
        const Entry& e = es[i];
        f << "{\"product_id\":\"" << esc(e.id) << "\",\"health_score\":" << (e.score ? std::to_string(e.score->score100) : "null")
          << ",\"label\":\"" << (e.score ? e.score->label : "not_enough_data") << "\",\"grade\":" << (e.score ? "\"" + e.score->grade + "\"" : std::string("null")) << ",\"reasons\":[";
        if (e.score) for (size_t k = 0; k < e.score->reasons.size(); ++k) {
            const Reason& r = e.score->reasons[k];
            f << (k ? "," : "") << "{\"nutrient\":\"" << nut_name(r.nutrient) << "\",\"value\":" << num(r.value) << ",\"level\":\"" << r.level << "\"}";
        }
        f << "],\"nutrition_changes\":[";
        for (size_t k = 0; k < e.changes.size(); ++k) {
            const Change& c = e.changes[k];
            f << (k ? "," : "") << "{\"nutrient\":\"" << nut_name(c.nutrient) << "\",\"from\":" << num(c.from) << ",\"to\":" << num(c.to) << ",\"change_pct\":" << num(c.pct) << "}";
        }
        f << "],\"nutrition\":";
        if (e.complete) {
            f << "{";
            for (int k = 0; k < NUT_COUNT; ++k) f << (k ? "," : "") << "\"" << nut_name(k) << "\":" << num(e.values[k]);
            f << "}";
        } else f << "null";
        f << ",\"data_complete\":" << (e.complete ? "true" : "false") << ",\"category_rank\":" << (e.score ? std::to_string(e.rank) : "null")
          << ",\"category_size\":" << e.size << "}" << (i + 1 < es.size() ? "," : "") << "\n";
    }
    f << "]\n";
}
}  // namespace health
