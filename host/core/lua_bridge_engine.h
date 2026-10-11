#pragma once

struct Cl4Engine : Engine {
    bool altKey() override { return ui.clientUiEnabled ? ui.alt : Engine::altKey(); }
    bool shiftKey() override { return ui.clientUiEnabled ? ui.shift : Engine::shiftKey(); }
    bool ctrlKey() override { return ui.clientUiEnabled ? ui.ctrl : Engine::ctrlKey(); }
};
