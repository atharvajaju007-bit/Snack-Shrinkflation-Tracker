# engine_health (Member 3)
Build: `make`   Tests: `make test`   Run: `./health <data_dir> <out/health_results.json> [--search <prefix>] [--groups]`
Input: products.csv, nutrition.csv (contract v1). Output: health_results.json (contract v1).
`--search cris` uses the trie for search and autocomplete. `--groups` lists same-product families (union-find).
Sample data in sample/. Needs g++ with C++17.
