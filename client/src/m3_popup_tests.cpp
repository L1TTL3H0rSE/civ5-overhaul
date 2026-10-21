#include "m3.h"
#include "lua_host.h"
namespace c3 {
void m3PopupSelfTest(UI &ui) {
    J priorities = constants()["PopupPriority"], expected = jsonFile("client/spec/c5e-diplo.json")["popup_priorities"];
    const char *leaders[] = {"LeaderHead", "LeaderDiscuss", "LeaderTrade"};
    for (int i = 0; i < 3; ++i) require(priorities[leaders[i]].type == J::Number &&
        priorities[leaders[i]].dump() == expected[leaders[i]].dump(), "C5e source leader priority missing or changed");
    // C5x (LA1): every c7c contract priority, unconditionally; Keys the in-game UI compares (Win32 VK codes).
    J contract = jsonFile("client/spec/c7c-popup-data.json")["priorities"];
    for (size_t i = 0; i < contract.a.size(); ++i)
        require(priorities[contract[i]["name"].str()].dump() == contract[i]["value"].dump(), "C5x PopupPriority differs from c7c: " + contract[i]["name"].str());
    J sample = parseJson("{\"a\":[1,2.5,\"x\\\"y\",null,true,{}],\"b\":{\"c\":[]},\"\":\"\"}");
    sample["big"] = J::array(); for (int i = 0; i < 40000; ++i) sample["big"].add(contract);  // > 1 MB: several streamed pieces
    writeJson("client/out/c5x-writejson-selftest.json", sample); Bytes written = readFile("client/out/c5x-writejson-selftest.json");
    require(std::string(written.begin(), written.end()) == sample.dump() + "\n", "C5x writeJson bytes differ from dump()");
    DeleteFileW(wide("client/out/c5x-writejson-selftest.json").c_str());
    J keys = constants()["Keys"];
    require(keys["VK_SHIFT"].num() == 16 && keys["VK_CONTROL"].num() == 17 && keys["0"].num() == 48 && keys["9"].num() == 57 &&
        keys["VK_F11"].num() == 122 && keys["VK_NUMPAD8"].num() == 104 && keys["VK_OEM_3"].num() == 192 && !keys.has("VS_OEM_MINUS"), "C5x LA1 Keys");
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
    // The application transition suppresses the normal HUD, retains original
    // leader children, and restores the HUD when the leader popup is removed.
    queue.root = queue.create(parseXml("<Context ID='HUD'/>"));
    queue.leaderRoot = queue.create(parseXml("<Context ID='LeaderRoot' Hidden='1'/>"));
    Node *discussion = queue.create(parseXml("<Context ID='Discussion' Hidden='1'/>"), queue.leaderRoot);
    Node *ribbon = queue.create(parseXml("<Container ID='CivPanel'/>"), discussion);
    queue.queue(discussion, 64);
    queue.queue(queue.leaderRoot, 63);
    require(queue.popups[0].first == discussion && queue.leaderRoot->hidden,
        "later original Root callback must not replace the higher-priority Discussion");
    std::vector<DrawItem> leaderItems; queue.collectDraw(queue.root, leaderItems);
    bool hudDrawn=false, discussionDrawn=false, ribbonDrawn=false;
    for (size_t i=0;i<leaderItems.size();++i) {
        hudDrawn |= leaderItems[i].node == queue.root;
        discussionDrawn |= leaderItems[i].node == discussion;
        ribbonDrawn |= leaderItems[i].node == ribbon;
    }
    require(!hudDrawn && discussionDrawn && ribbonDrawn, "leader application must retain its original panel/ribbon and suppress the HUD");
    queue.dequeue(discussion);
    queue.dequeue(queue.leaderRoot);
    std::vector<DrawItem> hudItems; queue.collectDraw(queue.root, hudItems);
    require(!hudItems.empty() && hudItems[0].node == queue.root, "leaving leader application restores the HUD");
    Node *processing = queue.create(parseXml("<AlphaAnim ID='Processing' AlphaStart='0' AlphaEnd='1' Cycle='once'/>"),queue.root);
    Node *title = queue.create(parseXml("<Label ID='ProcessingTitle' String='Processing turn'/>"),processing);
    queue.resetAnimation(processing,true); queue.tick(processing,1.5);
    require(processing->animationStopped && processing->alpha == 1 && processing->animationFailure.empty(),
        "original lowercase once must retain the endpoint after a large real frame delta");
    std::vector<DrawItem> processingItems; queue.collectDraw(processing,processingItems);
    bool titleDrawn=false;
    for (size_t i=0;i<processingItems.size();++i) titleDrawn |= processingItems[i].node==title && processingItems[i].opacity==1;
    require(titleDrawn,"completed original processing fade must leave its label drawable");
}
}
