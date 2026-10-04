#include "../src/segment_tree.h"
#include <iostream>
#include <vector>
#include <random>
#include <cmath>
#include <cassert>

static bool almost_equal(double a, double b, double epsilon = 1e-9) {
    return std::abs(a - b) < epsilon;
}

void run_test_segment_tree() {
    std::cout << "  Testing Segment Tree against brute force... ";
    
    std::mt19937 gen(12345); // deterministic seed
    std::uniform_real_distribution<double> val_dist(1.0, 1000.0);
    
    int n = 100;
    std::vector<double> data(n);
    for(int i=0; i<n; ++i) data[i] = val_dist(gen);
    
    SegmentTree tree(data);
    
    std::uniform_int_distribution<int> idx_dist(0, n-1);
    
    for (int step = 0; step < 1000; ++step) {
        int l = idx_dist(gen);
        int r = idx_dist(gen);
        if (l > r) std::swap(l, r);
        
        // Brute force calculation
        double bf_min = data[l];
        double bf_max = data[l];
        double bf_sum = 0;
        for (int i = l; i <= r; ++i) {
            bf_min = std::min(bf_min, data[i]);
            bf_max = std::max(bf_max, data[i]);
            bf_sum += data[i];
        }
        double bf_avg = bf_sum / (r - l + 1);
        
        // Query segment tree
        SegmentTreeResult res = tree.query(l, r);
        
        assert(almost_equal(res.min_val, bf_min));
        assert(almost_equal(res.max_val, bf_max));
        assert(almost_equal(res.avg_val, bf_avg));
        
        // Point update
        int u_idx = idx_dist(gen);
        double u_val = val_dist(gen);
        data[u_idx] = u_val;
        tree.update(u_idx, u_val);
    }
    
    std::cout << "PASSED" << std::endl;
}
