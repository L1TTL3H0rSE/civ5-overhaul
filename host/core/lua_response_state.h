#pragma once
struct Cl8PendingResponse {
    bool active, invalid, clear, leave;
    int choice, giver, repeatCount;
    std::string type;
    Cl8PendingResponse() : active(false), invalid(false), clear(false), leave(false), choice(-1), giver(-1), repeatCount(-1) {}
};
