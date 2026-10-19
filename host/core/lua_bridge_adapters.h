#pragma once
#include "lua_bridge_notifications.h"

// Only the opt-in client bridge extends the executable's existing adapters.
struct Cl4UserInterface : UserInterface {
    bool scratchPublished;
    bool clientUiEnabled, focused, focusedWidget, popupUp, cityScreenUp, alt, shift, ctrl, explicitPlot;
    int selectedCityPlayer, selectedCity, plotX, plotY, modeValue;
    cl3events::Queue* callbacks;
    std::map<std::pair<int, int>, Cl4Notification> notifications;
    unsigned notificationUpdates;
    bool hudUiEnabled;
    int popupSemaphore;
    int lastSelectedPlayer, lastSelectedUnit;  // CL17: UI.GetLastSelectedUnit
    int autoUnitCycle;  // CL18: the exe's AutoUnitCycle user option for one civ5core_ui_cycle_frame (-1 outside it)
    // CL19 (opt-in, civ5core_ui_enable_c5p_stream): the exe's UI internals C5p established (client/spec/c5p-event-producers.md)
    // publish their nested setDirty/selection records; civ5core_ui_flush_dirty is the exe's per-frame dirty flush.
    bool c5pStream, selectKeepList;
    int flushTurn;
    Cl4UserInterface() : scratchPublished(false), clientUiEnabled(false), focused(false), focusedWidget(false),
        popupUp(false), cityScreenUp(false), alt(false), shift(false), ctrl(false), explicitPlot(false),
        selectedCityPlayer(-1), selectedCity(-1), plotX(-1), plotY(-1), modeValue(0), callbacks(NULL), notificationUpdates(0),
        hudUiEnabled(false), popupSemaphore(0), lastSelectedPlayer(-1), lastSelectedUnit(-1), autoUnitCycle(-1),
        c5pStream(false), selectKeepList(false), flushTurn(-1) {}
    ~Cl4UserInterface() { delete callbacks; }

    void enableCallbacks() {
        if (callbacks) return;
        callbacks = new cl3events::Queue;
        // Preserve undrained load callbacks without allocating a second stream for old callers.
        try {
            const std::deque<std::string>& records = cl3events::queue->records;
            for (std::deque<std::string>::const_iterator it = records.begin(); it != records.end(); ++it) {
                size_t comma = it->find(',');
                std::string body = it->substr(comma + 1, it->size() - comma - 2);
                if (body.find("\"kind\":\"ui\",") == 0 || body.find("\"kind\":\"engine\",") == 0)
                    callbacks->push(body);
            }
        } catch (...) { delete callbacks; callbacks = NULL; throw; }
        cl3events::install(cl3events::queue, callbacks);
    }

    void publishScratchDeal() {
        if (scratchDeal == UINT_MAX) {
            CvInterfacePtr<ICvGame1> game(ctx->GetGame());
            CvInterfacePtr<ICvGameDeals1> deals(game->GetGameDeals());
            scratchDeal = deals->CreateDeal();
        }
        scratchPublished = true;
    }
    void releaseScratchDeal() {
        // EUI caches this native object across turns; retain its allocation until core teardown.
        if (!scratchPublished) UserInterface::releaseScratchDeal();
    }
    ICvUnit1* GetHeadSelectedUnit() override {
        if (!clientUiEnabled) return UserInterface::GetHeadSelectedUnit();
        if (selectedUnit < 0) return NULL;
        CvInterfacePtr<ICvGame1> game(ctx->GetGame());
        CvInterfacePtr<ICvPlayer1> player(game->GetPlayer((PlayerTypes)selectedPlayer));
        ICvUnit1* unit = player->GetUnit(selectedUnit);
        if (!unit) selectedPlayer = selectedUnit = -1;
        return unit;
    }
    // CL22 (C5r Q1): ICvUserInterface::GetSelectedUnits enumerates the engine selection list of row 35 (at most one entry;
    // an owner outside 0..63 or a stale unit ID resolves to no unit and is skipped). Reached by Player
    // GetRecommendedWorkerPlots/GetRecommendedFoundCityPlots (InGame.lua:997). The caller owns the enumerator and each
    // GetCurrent result (CvEnumerator / CvInterfacePtr destroy them).
    struct SelectedUnits : ICvEnumerator {
        ICvGameContext1* ctx; int player, unit, index;
        SelectedUnits(ICvGameContext1* c, int p, int u) : ctx(c), player(p), unit(u), index(-1) {}
        void* DLLCALL QueryInterface(GUID id) override {
            return !memcmp(&id, &guidICvUnknown, sizeof id) || !memcmp(&id, &guidICvEnumerator, sizeof id) ? this : NULL;
        }
        void DLLCALL Destroy() override { delete this; }
        bool DLLCALL MoveNext() override { return unit >= 0 && ++index == 0; }
        void DLLCALL Reset() override { index = -1; }
        ICvUnknown* DLLCALL GetCurrent() override {
            if (index != 0 || unit < 0) return NULL;
            CvInterfacePtr<ICvGame1> game(ctx->GetGame());
            CvInterfacePtr<ICvPlayer1> owner(game->GetPlayer((PlayerTypes)player));
            return owner ? owner->GetUnit(unit) : NULL;
        }
    };
    ICvEnumerator* DLLCALL GetSelectedUnits() override {
        int player = -1, unit = -1;
        if (selectedUnit >= 0 && selectedPlayer >= 0 && selectedPlayer <= 63) {
            CvInterfacePtr<ICvGame1> game(ctx->GetGame());
            CvInterfacePtr<ICvPlayer1> owner(game->GetPlayer((PlayerTypes)selectedPlayer));
            CvInterfacePtr<ICvUnit1> resolved(owner ? owner->GetUnit(selectedUnit) : NULL);
            if (resolved) { player = selectedPlayer; unit = selectedUnit; }
        }
        return new SelectedUnits(ctx, player, unit);
    }
    // CL19 (C5P-SELECT-03): the exe's selectUnit calls setNoSelectionListCycle(false), then CvGame::selectUnit, whose
    // ClearSelectionList (bClear only), InsertIntoSelectionList (counter 0) and makeSelectionListDirty are published here.
    // Not reproduced: CvGame::selectUnit's IncrementFirstTimeSelected (a saved unit field) and its renderer calls.
    void selectUnit(ICvUnit1* unit, bool clear, bool toggle, bool sound) override {
        if (c5pStream) { setNoSelectionListCycle(false); if (clear && !selectKeepList) ClearSelectionList(); }
        UserInterface::selectUnit(unit, clear, toggle, sound);
        if (g.status != "fail") {
            selectedCityPlayer = selectedCity = -1; explicitPlot = false;
            if (unit) { lastSelectedPlayer = unit->GetOwner(); lastSelectedUnit = unit->GetID(); }
            if (c5pStream) { cycle = 0; makeSelectionListDirty(); }
        }
    }
    // CL19 (C5P-SELECT-05): a non-empty list posts UnitSelectionCleared; then makeSelectionListDirty and counter 1.
    void ClearSelectionList() override {
        if (!c5pStream) { UserInterface::ClearSelectionList(); return; }
        bool nonEmpty = selectedUnit >= 0;
        UserInterface::ClearSelectionList();
        if (nonEmpty) cl3events::Event("ui", "CL19.UnitSelectionCleared").emit();
        makeSelectionListDirty(); setCycleSelectionCounter(1);
    }
    // CL19 (C5P-DIRTY-05): the exe sets these 16 bits in this order, not all 37.
    void makeInterfaceDirty() override {
        if (!c5pStream) { UserInterface::makeInterfaceDirty(); return; }
        if (cl3events::active()) cl3events::Event("ui", "ui.makeInterfaceDirty").emit();
        static const int bits[] = {3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 21, 22, 19, 15};
        for (unsigned i = 0; i < sizeof bits / sizeof *bits; ++i) setDirty((InterfaceDirtyBits)bits[i], true);
    }
    // CL19 (C5P-SELECT-06): a change publishes CL19.InterfaceModeChanged(old, new) (the exe's second queue), then
    // setDirty 10,14,6,17,23,24,18; the same mode other than SELECTION re-enters as setInterfaceMode(SELECTION).
    void setInterfaceMode(InterfaceModeTypes m) override {
        InterfaceModeTypes old = mode;
        UserInterface::setInterfaceMode(m);
        if (!c5pStream) return;
        if (m == old) { if (old != INTERFACEMODE_SELECTION) setInterfaceMode(INTERFACEMODE_SELECTION); return; }
        cl3events::Event event("ui", "CL19.InterfaceModeChanged");
        event.arg("old", "InterfaceModeTypes", cl3events::integer(old));
        event.arg("new", "InterfaceModeTypes", cl3events::integer(m)); event.emit();
        static const int bits[] = {10, 14, 6, 17, 23, 24, 18};
        for (unsigned i = 0; i < sizeof bits / sizeof *bits; ++i) setDirty((InterfaceDirtyBits)bits[i], true);
    }
    // CL17: the last unit selected through this adapter in the session (none before the first selection).
    ICvUnit1* getLastSelectedUnit() override {
        if (!clientUiEnabled) return UserInterface::getLastSelectedUnit();
        if (lastSelectedUnit < 0) return NULL;
        CvInterfacePtr<ICvGame1> game(ctx->GetGame());
        CvInterfacePtr<ICvPlayer1> player(game->GetPlayer((PlayerTypes)lastSelectedPlayer));
        return player->GetUnit(lastSelectedUnit);
    }
    // CL18: CvGame::updateSelectionList (CvGame.cpp:2004) asks the exe whether the user's AutoUnitCycle
    // option is on; the client passes it to civ5core_ui_cycle_frame. Outside that frame it stays unsupported.
    bool DoAutoUnitCycle() override {
        if (autoUnitCycle < 0) return UserInterface::DoAutoUnitCycle();
        return autoUnitCycle != 0;
    }
    // CL18: the exe's "original plot" of a multi-unit plot cycle; this engine records none (interim, not measured).
    int getOriginalPlotIndex() override { return autoUnitCycle < 0 ? UserInterface::getOriginalPlotIndex() : -1; }
    ICvCity1* getHeadSelectedCity() override {
        if (!clientUiEnabled) return UserInterface::getHeadSelectedCity();
        if (selectedCity < 0) return NULL;
        CvInterfacePtr<ICvGame1> game(ctx->GetGame());
        CvInterfacePtr<ICvPlayer1> player(game->GetPlayer((PlayerTypes)selectedCityPlayer));
        ICvCity1* city = player->GetCity(selectedCity);
        if (!city) selectedCityPlayer = selectedCity = -1;
        return city;
    }
    bool isCitySelected(ICvCity1* city) override {
        if (!clientUiEnabled) return UserInterface::isCitySelected(city);
        return city && city->GetOwner() == selectedCityPlayer && city->GetID() == selectedCity;
    }
    bool isCitySelection() override {
        if (!clientUiEnabled) return UserInterface::isCitySelection();
        CvInterfacePtr<ICvCity1> city(getHeadSelectedCity());
        return city.get() != NULL;
    }
    void clearSelectedCities() override {
        if (!clientUiEnabled) { UserInterface::clearSelectedCities(); return; }
        selectedCityPlayer = selectedCity = -1;
    }
    void selectCity(ICvCity1* city, bool testProduction) override {
        if (!clientUiEnabled) { UserInterface::selectCity(city, testProduction); return; }
        if (testProduction) { engineUnsupported("CL4.selectCity.production_requires_player_v1"); return; }
        if (!city || city->GetOwner() != CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetActivePlayer()) {
            engineUnsupported("CL4.selectCity.requires_owned_city"); return;
        }
        ClearSelectionList(); selectedCityPlayer = city->GetOwner(); selectedCity = city->GetID(); explicitPlot = false;
        cl3events::Event event("ui", "ui.selectCity");
        event.arg("city", "ICvCity1*", cl3events::city(city));
        event.arg("testProduction", "bool", "false"); event.emit();
    }
    void selectCityFromCommand(ICvCity1* city) override {
        if(!clientUiEnabled) { UserInterface::selectCityFromCommand(city); return; }
        CvInterfacePtr<ICvCity1> previous(getHeadSelectedCity());
        selectCity(city,false);
        if(!cityScreenUp) {
            CvInterfacePtr<ICvGame1>(ctx->GetGame())->EndTurnTimerSemaphoreIncrement(); cityScreenUp=true;
            cl3events::Event event("ui","CL6.CityScreenChanged"); event.arg("up","bool","true"); event.emit();
        }
        updateCityScreen(previous.get());
        cl3events::Event event("ui","CL8.CityScreenEntered");
        event.arg("city","ICvCity1*",cl3events::city(city)); event.emit();
    }
    ICvPlot1* getSelectionPlot() override {
        if (!clientUiEnabled) return UserInterface::getSelectionPlot();
        if (explicitPlot) {
            if (plotX < 0) return NULL;
            CvInterfacePtr<ICvMap1> map(ctx->GetMap()); return map->GetPlot(plotX, plotY);
        }
        if (selectedUnit >= 0) return UserInterface::getSelectionPlot();
        CvInterfacePtr<ICvCity1> city(getHeadSelectedCity());
        if (!city) return NULL;
        CvInterfacePtr<ICvMap1> map(ctx->GetMap()); return map->GetPlot(city->GetX(), city->GetY());
    }
    bool isFocused() override { return clientUiEnabled ? focused : UserInterface::isFocused(); }
    bool isFocusedWidget() override { return clientUiEnabled ? focusedWidget : UserInterface::isFocusedWidget(); }
    bool isPopupUp() override { return hudUiEnabled ? popupSemaphore > 0 : clientUiEnabled ? popupUp : UserInterface::isPopupUp(); }
    void updateCityScreen(ICvCity1* oldCity) override {
        if (!hudUiEnabled) { UserInterface::updateCityScreen(oldCity); return; }
        cl3events::Event event("ui", "ui.updateCityScreen");
        event.arg("pOldCity", "ICvCity1*", cl3events::city(oldCity)); event.emit();
        if (!c5pStream) return;
        // CL19 (C5P-CITY-01): no direct event; these bits (CityScreenDirty via 21 at the next flush), then
        // setInterfaceMode(SELECTION) when a head city exists. The exe's plot-data refresh is renderer-side.
        static const int bits[] = {2, 1, 3, 4, 7, 8, 11, 14, 12, 19, 21, 24};
        for (unsigned i = 0; i < sizeof bits / sizeof *bits; ++i) setDirty((InterfaceDirtyBits)bits[i], true);
        CvInterfacePtr<ICvCity1> head(getHeadSelectedCity());
        if (head) setInterfaceMode(INTERFACEMODE_SELECTION);
    }
    bool isCityScreenUp() override { return clientUiEnabled ? cityScreenUp : UserInterface::isCityScreenUp(); }
    int GetInterfaceModeValue() override { return clientUiEnabled ? modeValue : UserInterface::GetInterfaceModeValue(); }
    bool CanDoInterfaceMode(InterfaceModeTypes value, bool testVisible) override {
        if (!clientUiEnabled) return UserInterface::CanDoInterfaceMode(value, testVisible);
        if (value < 0 || value >= NUM_INTERFACEMODE_TYPES || isCitySelection()) return false;
        CvInterfacePtr<ICvUnit1> unit(GetHeadSelectedUnit());
        return unit && !unit->IsDelayedDeathExported() && unit->CanDoInterfaceMode(value, testVisible);
    }
    void ToggleStrategicView() override {
        if (!clientUiEnabled) { UserInterface::ToggleStrategicView(); return; }
        // Native canDoControl also emits this request; only the client owns the renderer state.
        cl3events::Event("ui", "ui.ToggleStrategicView").emit();
    }
    void AddNotification(int id, NotificationTypes type, const char* text, const char* summary, int data, int extra, PlayerTypes player, int x, int y) override {
        Cl4Notification value(id, type, text, summary, data, extra, player, x, y);
        std::pair<int, int> key(player, id);
        notifications.erase(key); notifications.insert(std::make_pair(key, value));
        UserInterface::AddNotification(id, type, text, summary, data, extra, player, x, y);
    }
    void RemoveNotification(int id, PlayerTypes player) override {
        notifications.erase(std::make_pair((int)player, id));
        UserInterface::RemoveNotification(id, player);
    }
};
