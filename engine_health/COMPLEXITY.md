# engine_health: complexity notes (DRAFT. The owner should rewrite in their own words)

n = products, s = snapshots per product (small), L = length of a word or prefix, W = total characters inserted into the trie.

| Structure | Where | Time | Space |
|---|---|---|---|
| Hash map (`unordered_map`) | `ProductStore`: find by product_id | O(1) average, O(n) worst case | O(n) |
| Trie | `trie.hpp`: search and autocomplete | insert O(L); prefix lookup O(L) + O(size of matched subtree) | O(W) |
| Sorted vector + binary search | `CategoryBench`: category rank | build O(n log n); rank and size O(log n) | O(n) |
| Hash of a snapshot (FNV-1a) | `analysis.hpp`: spot changed nutrition | O(1) (always 6 fields) | O(1) |
| Union-find (optional) | `union_find.hpp`: renamed or repackaged versions | amortised O(alpha(n)), nearly O(1) | O(n) |
| Scorer | `scorer.hpp` | O(1) per product (at most 10 thresholds per nutrient) | O(1) |

Whole run: loading O(rows); sorting snapshots O(n s log s); scoring O(n); ranking O(n log n). Output is O(n).

Why these choices
- Hash map: lookups by id happen for every nutrition row, so O(1) beats scanning.
- Trie: cost depends on the prefix length, not on how many products exist.
- Sorted vector instead of a balanced tree for ranks: all scores are known before any rank is asked, so sort once and binary-search.
- Hash gate: equal hashes skip the field-by-field comparison. Different hashes still need a diff to report which nutrient moved.

Known limits
- (1) our data has no fruit, vegetable or nut content, so fruit juices grade harsher than the official Nutri-Score; and the best reachable score is 91, not 100.
- (2) no sweetener data, so diet drinks may grade better than the official grade.
- (3) dairy, cheese and fats still use the general-food tables, an approximation.
- Changes compare the oldest and newest complete snapshots only. A rise and fall in between is not shown.
- A nutrient with an old value of 0 has no percentage change and is left out of `nutrition_changes`.
