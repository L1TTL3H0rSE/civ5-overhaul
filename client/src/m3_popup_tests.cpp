#include "m3.h"
#include "lua_host.h"
namespace c3 {
void m3PopupSelfTest(UI &ui) {
    J priorities = constants()["PopupPriority"], expected = jsonFile("client/spec/c5e-diplo.json")["popup_priorities"];
    const char *leaders[] = {"LeaderHead", "LeaderDiscuss", "LeaderTrade"};
    for (int i = 0; i < 3; ++i) require(priorities[leaders[i]].type == J::Number &&
        priorities[leaders[i]].dump() == expected[leaders[i]].dump(), "C5e source leader priority missing or changed");
    struct QueueHooks : Hooks {
        UI &queue; J seen;
        QueueHooks(UI &u) : queue(u), seen(J::array()) {}
        J invoke(Node *n, int, const J &args) {
            J row = J::object(); row["id"] = n->id; row["hide"] = args[0]; row["queue"] = J::array();
            for (size_t i = 0; i < queue.popups.size(); ++i) row["queue"].add(queue.popups[i].first->id);
            seen.add(row); return J();
        }
        void initialize(Node *) {} void cleanup(Node *) {}
    };
    UI queue(ui.vfs, 200,200,2,false); QueueHooks hooks(queue); queue.hooks = &hooks;
    Node *a = queue.create(parseXml("<Context ID='PopupA' Hidden='1'/>"));
    Node *b = queue.create(parseXml("<Context ID='PopupB' Hidden='1'/>"));
    a->initialized = b->initialized = true; a->handlers["show"] = b->handlers["show"] = 1;
    queue.queue(a, 10); queue.queue(b, 10); size_t before = hooks.seen.a.size(); queue.queue(b, 10);
    require(hooks.seen.a.size() == before+2 && hooks.seen[before]["hide"].boolean() && !hooks.seen[before+1]["hide"].boolean(), "C5c replacement hides/shows head");
    require(hooks.seen[before]["queue"].dump() == "[\"PopupB\",\"PopupB\",\"PopupA\"]" &&
        hooks.seen[before+1]["queue"].dump() == hooks.seen[before]["queue"].dump() && queue.popups.size() == 2,
        "C5c replacement inserts before callbacks and removes old entry afterwards");
    queue.queue(b, 9); require(queue.popups.size() == 2 && hooks.seen.a.size() == before+2, "C5c lower requeue ignored");
    queue.dequeue(b); require(queue.popups.size() == 1 && queue.popups[0].first == a && !a->hidden, "C5c dequeue reveals next head");
    queue.popups.clear(); queue.hooks = NULL; queue.destroy(a); queue.destroy(b);
}
}
