#include "segment_tree.h"

SegmentTree::SegmentTree(const std::vector<double>& data) {
    n = data.size();
    if (n > 0) {
        tree.resize(4 * n);
        build(data, 0, 0, n - 1);
    }
}

void SegmentTree::build(const std::vector<double>& data, int node, int start, int end) {
    if (start == end) {
        tree[node] = {data[start], data[start], data[start]};
    } else {
        int mid = start + (end - start) / 2;
        int left_child = 2 * node + 1;
        int right_child = 2 * node + 2;
        build(data, left_child, start, mid);
        build(data, right_child, mid + 1, end);
        tree[node].min_val = std::min(tree[left_child].min_val, tree[right_child].min_val);
        tree[node].max_val = std::max(tree[left_child].max_val, tree[right_child].max_val);
        tree[node].sum_val = tree[left_child].sum_val + tree[right_child].sum_val;
    }
}

void SegmentTree::update(int index, double value) {
    if (index < 0 || index >= n) {
        throw std::out_of_range("Index out of range");
    }
    update_tree(0, 0, n - 1, index, value);
}

void SegmentTree::update_tree(int node, int start, int end, int idx, double value) {
    if (start == end) {
        tree[node] = {value, value, value};
    } else {
        int mid = start + (end - start) / 2;
        int left_child = 2 * node + 1;
        int right_child = 2 * node + 2;
        if (start <= idx && idx <= mid) {
            update_tree(left_child, start, mid, idx, value);
        } else {
            update_tree(right_child, mid + 1, end, idx, value);
        }
        tree[node].min_val = std::min(tree[left_child].min_val, tree[right_child].min_val);
        tree[node].max_val = std::max(tree[left_child].max_val, tree[right_child].max_val);
        tree[node].sum_val = tree[left_child].sum_val + tree[right_child].sum_val;
    }
}

SegmentTree::Node SegmentTree::query_tree(int node, int start, int end, int l, int r) const {
    if (r < start || end < l) {
        return {std::numeric_limits<double>::infinity(), -std::numeric_limits<double>::infinity(), 0.0};
    }
    if (l <= start && end <= r) {
        return tree[node];
    }
    int mid = start + (end - start) / 2;
    Node left_res = query_tree(2 * node + 1, start, mid, l, r);
    Node right_res = query_tree(2 * node + 2, mid + 1, end, l, r);
    
    Node res;
    res.min_val = std::min(left_res.min_val, right_res.min_val);
    res.max_val = std::max(left_res.max_val, right_res.max_val);
    res.sum_val = left_res.sum_val + right_res.sum_val;
    return res;
}

SegmentTreeResult SegmentTree::query(int left, int right) const {
    if (left < 0 || right >= n || left > right) {
        throw std::out_of_range("Invalid query range");
    }
    Node res = query_tree(0, 0, n - 1, left, right);
    double avg = res.sum_val / (right - left + 1);
    return {res.min_val, res.max_val, avg};
}
