#pragma once
struct Cl9AutoSaveRequest {
    bool initial,postTurn;
    int turn,player;
    unsigned sequence;
    Cl9AutoSaveRequest(bool i,bool p,int t,int owner,unsigned n) : initial(i),postTurn(p),turn(t),player(owner),sequence(n) {}
};
