// Live clocks are held without changing serialized pause/player state.
#include "CvGameCoreDLLPCH.h"
static bool cl5TimerHeld=false;
static float cl5HeldCurrent=0,cl5HeldStart=0;
extern "C" __declspec(dllexport) void Civ5CL5HoldTimer(int hold) {
    if(hold && !cl5TimerHeld) GC.getGame().GetTurnTimerData(cl5HeldCurrent,cl5HeldStart);
    if(!hold && cl5TimerHeld) GC.getGame().TurnTimerSync(cl5HeldCurrent,cl5HeldStart);
    cl5TimerHeld=hold!=0;
}
