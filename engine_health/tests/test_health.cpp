#include <cassert>
#include <cstdio>
#include "analysis.hpp"
#include "loader.hpp"
#include "scorer.hpp"
#include "trie.hpp"
#include "union_find.hpp"
using namespace health;

static Snapshot snap(double kj, double sat, double sug, double salt, double fib, double pro) {
    Snapshot s; s.flagged_complete = true; s.v = {kj, sat, sug, salt, fib, pro}; s.has.fill(true); return s;
}
int main() {
    // scorer: hand-computed. energy 2280->6, sat 13->10, sugar 2->0, salt 1.6*400=640->7 => neg 23; fibre 3->3; protein ignored (neg>=11) => raw 20
    Score a = score_snapshot(snap(2280, 13, 2, 1.6, 3, 6));
    assert(a.raw == 20 && a.label == "think_twice" && a.score100 == 36);
    assert(a.reasons.front().nutrient == SAT && std::string(a.reasons.front().level) == "very_high");
    // healthy: energy 1700->5, sat 2->1 (>1 only), sugar 3->0, salt 0.8*400=320->3 => neg 9; fibre 8->5, protein 12->5 => raw -1 (grade A)
    Score b = score_snapshot(snap(1700, 2, 3, 0.8, 8, 12));
    assert(b.raw == -1 && b.label == "healthy");
    // boundaries are strict: exactly 335 kJ earns 0 points, 336 earns 1
    assert(score_snapshot(snap(335, 0, 0, 0, 0, 0)).raw == 0 && score_snapshot(snap(336, 0, 0, 0, 0, 0)).raw == 1);
    // extremes stay in 0..100
    assert(score_snapshot(snap(4000, 30, 60, 5, 0, 0)).score100 == 0);
    assert(score_snapshot(snap(0, 0, 0, 0, 10, 20)).score100 == 91);   // best reachable: raw -10 (no fruit/veg points in data)
    // hash: equal values equal hash, different value different hash
    assert(snapshot_hash(snap(1, 2, 3, 4, 5, 6)) == snapshot_hash(snap(1, 2, 3, 4, 5, 6)));
    assert(snapshot_hash(snap(1, 2, 3, 4, 5, 6)) != snapshot_hash(snap(1, 2, 3, 4.1, 5, 6)));
    // nutrition changes: salt 1.6 -> 1.8 is +12.5%
    auto ch = nutrition_changes({snap(2280, 13, 2, 1.6, 3, 6), snap(2280, 13, 2, 1.8, 3, 6)});
    assert(ch.size() == 1 && ch[0].nutrient == SALT && std::fabs(ch[0].pct - 12.5) < 1e-9);
    assert(nutrition_changes({snap(1, 2, 3, 4, 5, 6)}).empty());
    // benchmark: ties share a rank, size counts scored products
    CategoryBench cb; for (int s : {50, 80, 80, 20}) cb.add("x", s); cb.finalize();
    assert(cb.rank("x", 80) == 1 && cb.rank("x", 50) == 3 && cb.rank("x", 20) == 4 && cb.size("x") == 4 && cb.rank("none", 1) == 0);
    // trie
    Trie t; t.insert_text("Golden Crisp Salted", "A"); t.insert_text("Crispy Corn", "B"); t.insert_text("Chips", "C");
    assert((t.search("cris") == std::vector<std::string>{"A", "B"}));
    assert(t.search("zzz").empty() && t.search("CHI").size() == 1);
    assert((t.suggest("cr", 5) == std::vector<std::string>{"crisp", "crispy"}));
    assert(t.suggest("cr", 1).size() == 1);
    // union-find
    UnionFind uf(5); uf.unite(0, 1); uf.unite(3, 4); uf.unite(1, 4);
    assert(uf.find(0) == uf.find(3) && uf.find(2) != uf.find(0));
    assert(group_key("Plain Wave 52g", "Brand A") == group_key("Plain Wave 90 g", "brand a"));
    assert(group_key("Plain Wave", "A") != group_key("Plain Wave", "B"));
    // loader on the sample folder (run from engine_health/)
    ProductStore st; LoadStats ls = load("sample", st);
    assert(st.items().size() == 5 && ls.bad_rows == 0 && ls.orphan_rows == 0);
    assert(st.find("S1")->snaps.size() == 2 && !st.find("S4")->snaps.back().complete() && st.find("nope") == nullptr);
    double d; assert(parse_num("1.5", d) && d == 1.5 && !parse_num("", d) && !parse_num("-2", d) && !parse_num("abc", d));
    // letter grades: boundaries of the Nutri-Score bands
    assert(std::string(grade_for(-5)) == "A" && std::string(grade_for(-1)) == "A" && std::string(grade_for(0)) == "B" && std::string(grade_for(2)) == "B");
    assert(std::string(grade_for(3)) == "C" && std::string(grade_for(10)) == "C" && std::string(grade_for(11)) == "D" && std::string(grade_for(18)) == "D" && std::string(grade_for(19)) == "E");
    assert(a.grade == "E" && b.grade == "A");
    std::puts("all tests passed");
    return 0;
}
