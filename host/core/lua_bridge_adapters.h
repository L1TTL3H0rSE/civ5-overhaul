#pragma once

// Only the opt-in client bridge extends the executable's existing adapters.
struct Cl4UserInterface : UserInterface {
    bool scratchPublished;
    Cl4UserInterface() : scratchPublished(false) {}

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
};
