#pragma once
#include "common.h"
namespace c3 {
void requireOutputPath(const std::string &path);
class Database {
    friend class Statement;
    HMODULE library;
    void *db;
    Database(const Database &);
    Database &operator=(const Database &);
  public:
    explicit Database(const std::string &path, bool write = false, bool create = false, const J &engine = J());
    bool modWrites; // C5i: the OpenSaveData working copy admits the mods' own SQL (writes stay in the copy)
    ~Database();
    J query(const std::string &sql, const J &args = J::array());
};
class Statement {
    Database &database;
    void *statement;
    Statement(const Statement &);
    Statement &operator=(const Statement &);
  public:
    J columns;
    Statement(Database &db, const std::string &sql);
    ~Statement();
    void bind(const J &args);
    bool next(J &row);
    void reset();
};
}
