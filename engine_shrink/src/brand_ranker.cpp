#include "brand_ranker.h"
#include "json_writer.h"
#include "value_scorer.h"
#include "shrink_detector.h"
#include <queue>
#include <unordered_map>
#include <algorithm>

namespace BrandRanker {

    std::map<std::string, std::vector<BrandScore>> get_top_k_brands_per_category(
        const std::vector<Product>& products, int k) 
    {
        // category -> brand -> (total_score, count)
        std::unordered_map<std::string, std::unordered_map<std::string, std::pair<double, int>>> stats;
        
        const ValueScorer scorer(products);
        for (const auto& p : products) {
            ShrinkEvent shrink = ShrinkDetector::detect_shrink(p.history);
            auto score = scorer.score(p, shrink);
            if (!score) continue;
            
            stats[p.category][p.brand].first += *score;
            stats[p.category][p.brand].second += 1;
        }
        
        std::map<std::string, std::vector<BrandScore>> result;
        
        for (const auto& cat_pair : stats) {
            const std::string& category = cat_pair.first;
            
            // Min-heap to keep top-k
            std::priority_queue<BrandScore, std::vector<BrandScore>, std::greater<BrandScore>> min_heap;
            
            for (const auto& brand_pair : cat_pair.second) {
                const std::string& brand = brand_pair.first;
                double avg_score = brand_pair.second.first / brand_pair.second.second;
                
                min_heap.push({brand, avg_score});
                if ((int)min_heap.size() > k) {
                    min_heap.pop();
                }
            }
            
            // Extract from heap and reverse to get descending order
            std::vector<BrandScore> top_brands;
            while (!min_heap.empty()) {
                top_brands.push_back(min_heap.top());
                min_heap.pop();
            }
            std::reverse(top_brands.begin(), top_brands.end());
            
            result[category] = top_brands;
        }
        
        return result;
    }
}
