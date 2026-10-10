// Native checkpoint history: validate canonical callback JSON before restoring it.
#pragma once
#include <string>
#include <vector>
#include <stdexcept>
#include <climits>
#include <cstring>

struct RuntimeSaveHistory {
    int selectedPlayer, selectedUnit;
    RuntimeSaveHistory() : selectedPlayer(-1), selectedUnit(-1) {}
    std::vector<std::string> combat, cityDamage;
    struct Event {
        const std::string& text; size_t at;
        Event(const std::string& value) : text(value), at(0) {}
        void literal(const char* value) {
            size_t n = strlen(value);
            if (text.compare(at, n, value)) throw std::runtime_error("invalid runtime save history JSON");
            at += n;
        }
        bool take(const char* value) {
            size_t n = strlen(value);
            if (text.compare(at, n, value)) return false;
            at += n; return true;
        }
        int integer() {
            bool negative = take("-"); size_t start = at; unsigned long long n = 0;
            while (at < text.size() && text[at] >= '0' && text[at] <= '9') {
                n = n * 10 + text[at++] - '0';
                if (n > (negative ? 2147483648ULL : 2147483647ULL))
                    throw std::runtime_error("runtime save history integer overflow");
            }
            if (at == start || (at > start + 1 && text[start] == '0') || (negative && n == 0))
                throw std::runtime_error("invalid runtime save history integer");
            return negative ? int(-static_cast<long long>(n)) : int(n);
        }
        void boolean() { if (!take("true")) literal("false"); }
        void nullableInteger() { if (!take("null")) integer(); }
        void participant() {
            if (take("null")) return;
            literal("{\"kind\":"); if (!take("\"unit\"")) literal("\"city\"");
            literal(",\"player\":"); int player = integer();
            literal(",\"id\":"); int id = integer(); literal("}");
            if (player < 0 || player >= 64 || id < 0) throw std::runtime_error("invalid runtime save history participant");
        }
        int parse(bool isCombat, size_t sequence, int saveTurn) {
            if (text.size() > 4096) throw std::runtime_error("runtime save history event exceeds bound");
            literal("{\"seq\":"); int seq = integer(); literal(",\"turn\":"); int turn = integer();
            if (seq != int(sequence) || turn < 0 || turn > saveTurn)
                throw std::runtime_error("runtime save history sequence/turn mismatch");
            if (isCombat) {
                literal(",\"phase\":\"engine_callback\",\"type\":\"combat\",\"attacker\":"); participant();
                literal(",\"defender\":"); participant();
                literal(",\"plot\":{\"x\":"); integer(); literal(",\"y\":"); integer(); literal("}");
                literal(",\"ranged\":"); boolean();
                literal(",\"attacker_advances\":"); boolean();
                literal(",\"defender_retaliates\":"); boolean();
                literal(",\"attacker_inflicts\":"); integer();
                literal(",\"defender_inflicts\":"); integer();
                literal(",\"attacker_before_damage\":"); nullableInteger();
                literal(",\"defender_before_damage\":"); nullableInteger();
                literal(",\"attacker_final_damage\":"); integer();
                literal(",\"defender_final_damage\":"); integer();
            } else {
                literal(",\"player\":"); int player = integer(); literal(",\"id\":"); int id = integer();
                if (player < 0 || player >= 64 || id < 0) throw std::runtime_error("invalid runtime save city history participant");
                literal(",\"old_damage\":"); integer(); literal(",\"new_damage\":"); integer();
                literal(",\"observed_damage\":"); integer();
            }
            literal("}");
            if (at != text.size()) throw std::runtime_error("runtime save history trailing bytes");
            return turn;
        }
    };
    void validate(int saveTurn) const {
        if (!((selectedPlayer == -1 && selectedUnit == -1) ||
              (selectedPlayer >= 0 && selectedPlayer < 64 && selectedUnit >= 0)))
            throw std::runtime_error("invalid runtime save UI selection");
        size_t bytes = 0;
        for (int k = 0; k < 2; ++k) {
            const std::vector<std::string>& events = k ? cityDamage : combat;
            if (events.size() > 100000) throw std::runtime_error("runtime save history count exceeds bound");
            int previous = 0;
            for (size_t i = 0; i < events.size(); ++i) {
                bytes += events[i].size() + 4;
                if (bytes > (16u << 20)) throw std::runtime_error("runtime save history exceeds 16 MiB");
                int turn = Event(events[i]).parse(k == 0, i + 1, saveTurn);
                if (turn < previous) throw std::runtime_error("runtime save history turn order mismatch");
                previous = turn;
            }
        }
    }
};

RuntimeSaveHistory captureRuntimeSaveHistory();
void restoreRuntimeSaveHistory(const RuntimeSaveHistory& history);
