# Complexity notes (each owner should confirm and rewrite their own part in their own words)

## engine_shrink (Member 2)
n = history records per product, P = products, B = brands in a category, k = brands kept.

| Structure | Where | Time | Space |
|---|---|---|---|
| Hash map (`unordered_map`) | `csv_loader`: product store by id | O(1) average, O(P) worst | O(P) |
| Date-sorted vector | `Product::history`, sorted in `normalizer` | sort O(n log n); append O(1) | O(n) |
| Sliding window (`deque`, size 2) | `shrink_detector::detect_events` classifies each consecutive pair; `detect_shrink` picks the biggest shrink | O(n) per product | O(1) extra window + O(e) events |
| Segment tree | `segment_tree`: range min, max, average of price per 100 g | build O(n); query and update O(log n) | O(n) |
| Min-heap (`priority_queue`) | `brand_ranker`: top-k brands per category | O(B log k) per category | O(k) |

Honest status: the segment tree is built and tested against brute force but the pipeline does not call it yet. The history vector supports binary search by date, but the detector scans linearly.

## engine_health (Member 3)
See `engine_health/COMPLEXITY.md` (hash map, trie, sorted-vector rank, snapshot hash, union-find, scorer).
