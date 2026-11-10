#pragma once
#include "common.h"
struct lua_State;
namespace c3 {
class LuaHost; class UI; class Renderer; class C6Surface;
struct C6CameraClock {
    LARGE_INTEGER origin, frequency;
    double previous, accumulated, delta, scale, fixedStep, positiveCap;
    unsigned count;
    C6CameraClock();
    void start();
    double sample() const;
    J update(double elapsed);
};
class C6Camera {
    CRITICAL_SECTION records;
    DWORD drainThread;
    C6Camera(const C6Camera &);
    C6Camera &operator=(const C6Camera &);
  public:
    bool connected, graphicsReady, draining, failed, force, inertia;
    bool directions[4];
    unsigned generation, requestSequence;
    J initial, current, pose, target, basis, binding, retained, pending, delivery, history;
    double heightParameter;
    C6CameraClock clock;
    C6Camera();
    ~C6Camera();
    void connect(const J &projection,const J &world,const J &qualified);
    bool accepts(const J &eye) const;
    J focus(const J &point);
    void post(const J &point);
    template<class Synchronize,class Consume>
    void drain(bool busy,Synchronize synchronize,Consume consume) {
        require(GetCurrentThreadId()==drainThread,"C6 focus drain must run on its owning UI thread");
        require(!failed,"C6 camera queue invalid after failed admitted delivery");
        if(busy || draining) return;
        draining=true;struct Unlock { bool &held;~Unlock(){held=false;} } unlock={draining};
        {
            EnterCriticalSection(&records);
            struct RecordUnlock { CRITICAL_SECTION *lock;~RecordUnlock(){LeaveCriticalSection(lock);} } recordUnlock={&records};
            // Only this producer is installed here. Refuse mixed/modified lifecycles before mutation.
            const J *buffers[]={&delivery,&pending};
            for(int b=0;b<2;++b) for(size_t i=0;i<buffers[b]->a.size();++i) {
                const J &r=(*buffers[b])[i];
                require(r["kind"].str()=="focus" && r["retention"].num(-1)==0 && r["flags"].num(-1)==0 &&
                    r["scalar_keys"].dump()=="[-1,-1]" && r["paired_keys"].dump()=="[[-1,0],[-1,0],[-1,0],[-1,0]]" &&
                    r["dependency_token"].num(-1)==0 && r["immediate"].type==J::Bool && !r["immediate"].boolean(),
                    "C6 focus queue unsupported mixed/modified lifecycle; no records dispatched");
            }
            delivery=J::array(); // Admitted records have zero retention, regardless of acceptance/listener count.
            delivery.a.swap(pending.a);
        }
        J suffix=delivery;
        try {
            if(!delivery.a.empty()) synchronize();
            for(size_t i=0;i<suffix.a.size();++i) consume(suffix[i]);
        } catch(...) { failed=true;throw; }
        // Callback posts remain pending; the physical delivery is retired only by a later admitted pass.
    }
    bool follow(double delta);
    J step(LuaHost &host);
    J advance(LuaHost &host,double elapsed);
    bool publishBounds(LuaHost &host,const J &next);
    J snapshot() const;
    double distance() const;
};
void c6RequireFocusMode(lua_State *L,int index);
int c6LookAt(LuaHost &host,lua_State *L);
void c6FinishChoiceFocus(LuaHost &host,const J &reply);
void c6ObserveLuaEvent(LuaHost &host,lua_State *L,const std::string &name,int first);
void c6FocusCheck(UI &ui,LuaHost &host,Renderer &renderer,C6Surface &surface);
void c6CameraSelfTest(LuaHost &host);
}
