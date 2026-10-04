// Minimal CSV reader: header row, quoted fields, CRLF. Each engine keeps its own copy on purpose.
#pragma once
#include <fstream>
#include <stdexcept>
#include <string>
#include <vector>
namespace health {
inline std::string trim(const std::string& s) {
    size_t a = s.find_first_not_of(" \t\r\n"), b = s.find_last_not_of(" \t\r\n");
    return a == std::string::npos ? "" : s.substr(a, b - a + 1);
}
inline std::vector<std::string> split_line(const std::string& line) {
    std::vector<std::string> out; std::string cur; bool quoted = false;
    for (size_t i = 0; i < line.size(); ++i) {
        char c = line[i];
        if (quoted) {
            if (c == '"') { if (i + 1 < line.size() && line[i + 1] == '"') { cur += '"'; ++i; } else quoted = false; }
            else cur += c;
        } else if (c == '"') quoted = true;
        else if (c == ',') { out.push_back(trim(cur)); cur.clear(); }
        else cur += c;
    }
    out.push_back(trim(cur));
    return out;
}
struct Table {
    std::vector<std::string> header;
    std::vector<std::vector<std::string>> rows;
    int col(const std::string& name) const {
        for (size_t i = 0; i < header.size(); ++i) if (header[i] == name) return (int)i;
        return -1;
    }
};
inline Table read_csv(const std::string& path) {
    std::ifstream f(path);
    if (!f) throw std::runtime_error("cannot open " + path);
    Table t; std::string line; bool first = true;
    while (std::getline(f, line)) {
        if (trim(line).empty()) continue;
        auto r = split_line(line);
        if (first) { t.header = r; first = false; }
        else { r.resize(t.header.size()); t.rows.push_back(std::move(r)); }
    }
    return t;
}
}  // namespace health
