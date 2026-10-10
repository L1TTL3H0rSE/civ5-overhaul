#pragma once
#include "common.h"
namespace c3 {
void requireOutputPath(const std::string &path);
class Database {
    HMODULE library;
    void *db;
    Database(const Database &);
    Database &operator=(const Database &);
  public:
    explicit Database(const std::string &path, bool write = false, bool create = false);
    ~Database();
    J query(const std::string &sql, const J &args = J::array());
};
}
