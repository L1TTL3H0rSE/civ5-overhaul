#pragma once
#include <string>
#include "perf.h"

// Optional wall-time attribution on the existing single owner thread.
// Scopes surround protected calls; none may span an interactive fiber yield.
namespace cl9perf {
enum Phase { NativeUpdate, Interface, BaseLua, AttachedLua, Progress, Snapshot, Observe, Legal, Journal, Count };
struct Scope {
    Scope* parent;
    Phase phase;
    double started, children;
    bool enabled;
    explicit Scope(Phase value) : enabled(perfEnabled()) {
        if(enabled) {phase=value;children=0;start();}
    }
    ~Scope() {if(enabled) finish();}
private:
    void start();
    void finish();
    Scope(const Scope&);
    Scope& operator=(const Scope&);
};
void journal(double seconds);
void reset();
std::string json();
}
