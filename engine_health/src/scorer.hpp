// Nutri-Score-style scorer (2017 general-food tables, per 100 g). Returns reason CODES, not sentences.
// Simplification: no fruit/veg/nut component (not in the data), so it counts as 0 points.
#pragma once
#include <algorithm>
#include <cmath>
#include <string>
#include <vector>
#include "model.hpp"
namespace health {
struct Reason { int nutrient; double value; std::string level; int points; };
struct Score { int raw = 0; int score100 = 0; std::string grade, label; std::vector<Reason> reasons; };

inline bool is_beverage(const std::string& cat) {
    std::string c = cat;
    for (char& x : c) x = std::tolower(x);
    return c == "drinks" || c == "beverage" || c == "beverages";
}

inline bool is_plain_water(const std::string& name, const Snapshot& s) {
    std::string n = name;
    for (char& x : n) x = std::tolower(x);
    if (n.find("water") == std::string::npos) return false;
    return s.v[ENERGY] == 0 && s.v[SUGAR] == 0 && s.v[SAT] == 0 && s.v[SALT] <= 0.01;
}

inline int points_for(double v, const double* th, int n) {   // number of thresholds strictly exceeded: O(n), n <= 10
    int p = 0; for (int i = 0; i < n; ++i) if (v > th[i]) ++p; return p;
}
inline const char* level_for(int nutrient, int pts) {
    if (nutrient == FIBRE || nutrient == PROTEIN) return pts >= 3 ? "high" : pts >= 1 ? "medium" : "low";
    return pts >= 8 ? "very_high" : pts >= 5 ? "high" : pts >= 2 ? "medium" : "low";
}
// Nutri-Score letter from the raw points: A <= -1, B 0..2, C 3..10, D 11..18, E >= 19
inline const char* grade_for(int raw) { return raw <= -1 ? "A" : raw <= 2 ? "B" : raw <= 10 ? "C" : raw <= 18 ? "D" : "E"; }
inline const char* grade_for_beverage(int raw, bool is_water) {
    if (is_water) return "A";
    if (raw <= 1) return "B";
    if (raw <= 5) return "C";
    if (raw <= 9) return "D";
    return "E";
}
inline Score score_snapshot(const std::string& cat, const std::string& name, const Snapshot& s) { // call only when s.complete()
    bool bev = is_beverage(cat);
    
    // https://www.santepubliquefrance.fr/media/files/02-determinants-de-sante/nutrition-et-activite-physique/nutri-score/q-a-en
    static const double ENERGY_TH[10] = {335, 670, 1005, 1340, 1675, 2010, 2345, 2680, 3015, 3350};
    static const double SUGAR_TH[10] = {4.5, 9, 13.5, 18, 22.5, 27, 31, 36, 40, 45};
    static const double BEV_ENERGY_TH[10] = {0, 30, 60, 90, 120, 150, 180, 210, 240, 270};
    static const double BEV_SUGAR_TH[10] = {0, 1.5, 3, 4.5, 6, 7.5, 9, 10.5, 12, 13.5};
    
    static const double SAT_TH[10] = {1, 2, 3, 4, 5, 6, 7, 8, 9, 10};
    static const double SODIUM_TH[10] = {90, 180, 270, 360, 450, 540, 630, 720, 810, 900};   // mg
    static const double FIBRE_TH[5] = {0.9, 1.9, 2.8, 3.7, 4.7};
    static const double PROTEIN_TH[5] = {1.6, 3.2, 4.8, 6.4, 8.0};
    
    int pts[NUT_COUNT];
    pts[ENERGY] = points_for(s.v[ENERGY], bev ? BEV_ENERGY_TH : ENERGY_TH, 10);
    pts[SAT] = points_for(s.v[SAT], SAT_TH, 10);
    pts[SUGAR] = points_for(s.v[SUGAR], bev ? BEV_SUGAR_TH : SUGAR_TH, 10);
    pts[SALT] = points_for(s.v[SALT] * 400.0, SODIUM_TH, 10);   // salt g -> sodium mg (salt = sodium x 2.5)
    pts[FIBRE] = points_for(s.v[FIBRE], FIBRE_TH, 5);
    pts[PROTEIN] = points_for(s.v[PROTEIN], PROTEIN_TH, 5);
    
    int neg = pts[ENERGY] + pts[SAT] + pts[SUGAR] + pts[SALT];
    Score out;
    out.raw = neg >= 11 ? neg - pts[FIBRE] : neg - pts[FIBRE] - pts[PROTEIN];   // protein ignored when negative >= 11
    
    // clamp(round((40 - raw) * 100 / 55), 0, 100) (same formula as for foods)
    out.score100 = std::max(0, std::min(100, (int)std::lround((40 - out.raw) * 100.0 / 55.0)));
    
    if (bev) {
        bool is_water = is_plain_water(name, s);
        out.grade = grade_for_beverage(out.raw, is_water);
        out.label = (out.grade == "A" || out.grade == "B") ? "healthy" : (out.grade == "C" ? "ok" : "think_twice");
    } else {
        out.grade = grade_for(out.raw);
        out.label = out.raw <= 2 ? "healthy" : out.raw <= 10 ? "ok" : "think_twice";  // Nutri-Score A-B / C / D-E
    }
    
    for (int k = 0; k < NUT_COUNT; ++k)
        if (pts[k] > 0) out.reasons.push_back({k, s.v[k], level_for(k, pts[k]), pts[k]});
    std::stable_sort(out.reasons.begin(), out.reasons.end(), [](const Reason& a, const Reason& b) { return a.points > b.points; });
    if (out.reasons.size() > 4) out.reasons.resize(4);
    return out;
}
}  // namespace health
