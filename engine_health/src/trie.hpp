// Trie over lower-cased words of product names, brands and categories.
// insert O(L); prefix lookup O(L) to reach the node, plus O(size of matched subtree) to collect results.
// Space O(total characters).
#pragma once
#include <algorithm>
#include <cctype>
#include <string>
#include <unordered_map>
#include <vector>
namespace health {
class Trie {
public:
    static std::string lower(std::string s) { for (auto& c : s) c = (char)std::tolower((unsigned char)c); return s; }
    void insert(const std::string& word, const std::string& id) {
        int cur = 0;
        for (char c : lower(word)) {
            auto it = nodes_[cur].next.find(c);
            if (it == nodes_[cur].next.end()) { nodes_.emplace_back(); nodes_[cur].next[c] = (int)nodes_.size() - 1; cur = (int)nodes_.size() - 1; }
            else cur = it->second;
        }
        nodes_[cur].word = true;
        auto& ids = nodes_[cur].ids;
        if (std::find(ids.begin(), ids.end(), id) == ids.end()) ids.push_back(id);
    }
    void insert_text(const std::string& text, const std::string& id) {   // splits on non-alphanumerics
        std::string w;
        for (char c : text + " ") {
            if (std::isalnum((unsigned char)c)) w += c;
            else if (!w.empty()) { insert(w, id); w.clear(); }
        }
    }
    // product ids having any word that starts with prefix (sorted, unique)
    std::vector<std::string> search(const std::string& prefix) const {
        std::vector<std::string> ids;
        walk(prefix, [&](const std::string&, const Node& n) { ids.insert(ids.end(), n.ids.begin(), n.ids.end()); });
        std::sort(ids.begin(), ids.end()); ids.erase(std::unique(ids.begin(), ids.end()), ids.end());
        return ids;
    }
    // up to k completions of prefix, alphabetical
    std::vector<std::string> suggest(const std::string& prefix, size_t k) const {
        std::vector<std::string> words;
        walk(prefix, [&](const std::string& w, const Node&) { words.push_back(w); });
        std::sort(words.begin(), words.end()); if (words.size() > k) words.resize(k);
        return words;
    }
private:
    struct Node { std::unordered_map<char, int> next; std::vector<std::string> ids; bool word = false; };
    std::vector<Node> nodes_ = std::vector<Node>(1);
    template <class F> void walk(const std::string& prefix, F visit) const {   // visits every word node under prefix
        std::string p = lower(prefix); int cur = 0;
        for (char c : p) { auto it = nodes_[cur].next.find(c); if (it == nodes_[cur].next.end()) return; cur = it->second; }
        std::vector<std::pair<int, std::string>> stack{{cur, p}};
        while (!stack.empty()) {
            auto p_item = stack.back(); stack.pop_back();
            int n = p_item.first; std::string w = p_item.second;
            if (nodes_[n].word) visit(w, nodes_[n]);
            for (auto& p_next : nodes_[n].next) stack.push_back({p_next.second, w + p_next.first});
        }
    }
};
}  // namespace health
