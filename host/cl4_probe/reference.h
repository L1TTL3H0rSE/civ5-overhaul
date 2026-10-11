static bool cl4Readback(ICvGameContext1* ctx, Engine& engine, const std::string& out) {
    CvInterfacePtr<ICvGame1> game(ctx->GetGame());
    CvInterfacePtr<ICvGameDeals1> deals(game->GetGameDeals());
    unsigned id = deals->CreateDeal();
    std::string result;
    {
        CvInterfacePtr<ICvDeal1> deal(deals->GetDeal(id));
        CvInterfacePtr<ICvPlayer1> player(game->GetPlayer(game->GetActivePlayer()));
        CvInterfacePtr<ICvUnit1> unit(player->GetUnit(1002));
        CvInterfacePtr<ICvCity1> city(player->GetCity(1174));
        CvInterfacePtr<ICvMap1> map(ctx->GetMap());
        if (!deal || !unit || !city) { fail("CL4 T128 reference native object missing"); return false; }
        result = "{\"scratch_deal\":{\"from_player\":" + num(deal->GetFromPlayer())
            + ",\"to_player\":" + num(deal->GetToPlayer()) + ",\"start_turn\":" + cl3events::integer(deal->GetStartTurn())
            + ",\"duration\":" + cl3events::integer(deal->GetDuration()) + ",\"end_turn\":" + cl3events::integer(deal->GetEndTurn()) + "}"
            + ",\"unit\":{\"id\":" + num(unit->GetID()) + ",\"player\":" + num(unit->GetOwner())
            + ",\"x\":" + num(unit->GetX()) + ",\"y\":" + num(unit->GetY()) + "}"
            + ",\"city\":{\"id\":" + num(city->GetID()) + ",\"player\":" + num(city->GetOwner())
            + ",\"x\":" + num(city->GetX()) + ",\"y\":" + num(city->GetY()) + ",\"population\":" + num(city->GetPopulation()) + "}"
            + ",\"map_width_cells\":" + num(map->GetGridWidth()) + ",\"map_height_cells\":" + num(map->GetGridHeight()) + "}\n";
    }
    deals->DestroyDeal(id);
    std::ofstream file((out + "\\cl4-native.json").c_str(), std::ios::binary);
    file << result; file.close();
    if (file.fail()) { fail("cannot write CL4 native reference"); return false; }
    return true;
}
