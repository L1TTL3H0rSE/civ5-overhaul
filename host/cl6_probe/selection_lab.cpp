// Explicit copied-session fixture, never used by a normal host/core load.
extern "C" __declspec(dllexport) int Civ5CL6SelectionLab(int blocked) {
    char enabled[2]; DWORD length = GetEnvironmentVariableA("CIV5_CL6_SELECTION_LAB", enabled, sizeof enabled);
    CvGame& game = GC.getGame();
    if (length != 1 || enabled[0] != '1' || game.getActivePlayer() != 0 ||
        (game.getGameTurn() != 128 && game.getGameTurn() != 129) || !GET_PLAYER((PlayerTypes)0).isHuman() ||
        (blocked != 0 && blocked != 1)) return 0;
    CvPreGame::SetCityScreenBlocked(blocked != 0); return 1;
}
