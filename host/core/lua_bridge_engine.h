#pragma once

struct Cl4Engine : Engine {
    bool altKey() override { return ui.clientUiEnabled ? ui.alt : Engine::altKey(); }
    bool shiftKey() override { return ui.clientUiEnabled ? ui.shift : Engine::shiftKey(); }
    bool ctrlKey() override { return ui.clientUiEnabled ? ui.ctrl : Engine::ctrlKey(); }
    void AutoSave(bool initial, bool postTurn) override {
        if (ui.clientUiEnabled) {
            cl3events::Event event("engine", "engine.AutoSave");
            event.arg("initial", "bool", cl3events::boolean(initial));
            event.arg("postTurn", "bool", cl3events::boolean(postTurn)); event.emit();
        }
        Engine::AutoSave(initial, postTurn);
    }
};
