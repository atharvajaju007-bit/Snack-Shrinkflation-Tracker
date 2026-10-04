#pragma once
#include <vector>
#include <limits>
#include <stdexcept>
#include <algorithm>

struct SegmentTreeResult {
    double min_val;
    double max_val;
    double avg_val;
};

class SegmentTree {
public:
    explicit SegmentTree(const std::vector<double>& data);
    
    // Update value at given index (0-based)
    void update(int index, double value);
    
    // Query range [left, right] inclusive (0-based)
    SegmentTreeResult query(int left, int right) const;

private:
    struct Node {
        double min_val;
        double max_val;
        double sum_val;
    };
    
    int n;
    std::vector<Node> tree;
    
    void build(const std::vector<double>& data, int node, int start, int end);
    void update_tree(int node, int start, int end, int idx, double value);
    Node query_tree(int node, int start, int end, int l, int r) const;
};
