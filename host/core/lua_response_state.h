#pragma once
struct Cl8PendingResponse {
    bool active, invalid, clear, leave;
    int choice, giver, repeatCount;
    unsigned backup; // CL14: copy of the scratch deal taken before the eager staged ClearItems.
    std::string type;
    Cl8PendingResponse() : active(false), invalid(false), clear(false), leave(false), choice(-1), giver(-1), repeatCount(-1), backup(UINT_MAX) {}
};
