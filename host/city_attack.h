static bool cityAttackAction(const std::string& type) { return type=="attack_city" || type=="ranged_attack_city" || type=="city_ranged_attack"; }
static bool checkCityAttack(ICvGameContext1* ctx, Engine& engine, const Action& a, std::string& error) {
    CvInterfacePtr<ICvGame1> game(ctx->GetGame());
    CvInterfacePtr<ICvPlayer1> own(game->GetPlayer((PlayerTypes)a.player)), enemy(game->GetPlayer((PlayerTypes)a.targetPlayer));
    if(!own || !enemy || !enemy->IsAlive()) { error="city combat requires a living target player"; return false; }
    CvInterfacePtr<ICvMap1> map(ctx->GetMap()); CvInterfacePtr<ICvPlot1> target(map->GetPlot(a.x,a.y));
    CvInterfacePtr<ICvTeam1> team(ctx->GetTeam(own->GetTeam()));
    if(!target || !target->IsVisible(own->GetTeam(),false) || !team->IsAtWar(enemy->GetTeam())) { error="city combat requires a visible target at war"; return false; }
    std::string predicate;
    if(a.type=="city_ranged_attack") {
        CvInterfacePtr<ICvCity1> city(own->GetCity(a.unit)); CvInterfacePtr<ICvUnit1> unit(enemy->GetUnit(a.targetUnit));
        if(!city || !unit || !unit->IsCombatUnit() || unit->IsInvisible(own->GetTeam(),false) || unit->GetX()!=a.x || unit->GetY()!=a.y) { error="city bombard requires an owned city and the visible target unit at the supplied coordinates"; return false; }
        predicate="Players["+num(a.player)+"]:GetCityByID("+num(a.unit)+"):CanRangeStrikeAt("+num(a.x)+","+num(a.y)+")";
    } else {
        CvInterfacePtr<ICvUnit1> unit(own->GetUnit(a.unit)); CvInterfacePtr<ICvCity1> city(enemy->GetCity(a.targetUnit));
        if(!unit || unit->IsBusy() || !unit->ReadyToSelect() || unit->MovesLeft()<=0 || !city || city->GetX()!=a.x || city->GetY()!=a.y) { error="city attack requires a ready owned unit and the enemy city at the supplied coordinates"; return false; }
        std::string lu="Players["+num(a.player)+"]:GetUnitByID("+num(a.unit)+")";
        if(a.type=="attack_city") {
            CvInterfacePtr<ICvPlot1> from(map->GetPlot(unit->GetX(),unit->GetY()));
            if(!from->IsAdjacent(target.get())) { error="melee city attack requires an adjacent city"; return false; }
            predicate=lu+":IsCanAttackWithMoveNow() and not "+lu+":IsCanAttackRanged() and "+lu+":CanMoveOrAttackInto(Map.GetPlot("+num(a.x)+","+num(a.y)+"),0,1)";
        } else predicate=lu+":CanRangeStrikeAt("+num(a.x)+","+num(a.y)+",true,false)";
    }
    int allowed=0;
    if(!readOnlyScalar(engine.script.state(),predicate,allowed)) { error="native city combat validation unavailable"; return false; }
    if(!allowed) { error="native CanRangeStrikeAt/CanMoveOrAttackInto refused city combat"; return false; }
    return true;
}
static bool executeCityAttack(ICvGameContext1* ctx, Engine& engine, const Action& a, std::string& error) {
    bool bombard=a.type=="city_ranged_attack", ranged=a.type!="attack_city";
    CvInterfacePtr<ICvGame1> game(ctx->GetGame()); CvInterfacePtr<ICvPlayer1> own(game->GetPlayer((PlayerTypes)a.player));
    int sequence=g.combatSequence;
    if(!journal(ctx,a.phase.c_str(),a.player,a.unit,a.type.c_str(),"{\"x\":"+num(a.x)+",\"y\":"+num(a.y)+",\"target_player\":"+num(a.targetPlayer)+",\"target_id\":"+num(a.targetUnit)+"}")) return false;
    if(bombard) ctx->GetNetMessageHandler()->ResponseCityDoTask((PlayerTypes)a.player,a.unit,TASK_RANGED_ATTACK,a.x,a.y,false,false,false,false);
    else ctx->GetNetMessageHandler()->ResponsePushMission((PlayerTypes)a.player,a.unit,(MissionTypes)infoType(ctx,ranged?"MISSION_RANGE_ATTACK":"MISSION_MOVE_TO"),a.x,a.y,ranged?0:CvUnit::MOVEFLAG_ATTACK,false);
    for(int frame=0;frame<200;++frame) {
        engine.update(game.get()); CvInterfacePtr<ICvUnit1> unit(bombard?NULL:own->GetUnit(a.unit));
        if(!unit || !unit->IsBusy()) break;
    }
    if(g.combatSequence!=sequence+1 || g.combatAttackerPlayer!=a.player || g.combatAttackerUnit!=(bombard?-1:a.unit)
        || g.combatDefenderPlayer!=a.targetPlayer || g.combatDefenderUnit!=(bombard?a.targetUnit:-1)) { error="native city combat resolved a different participant or no combat"; return false; }
    int damage=-1;
    std::string target="Players["+num(a.targetPlayer)+"]:"+(bombard?"GetUnitByID(":"GetCityByID(")+num(a.targetUnit)+")";
    std::string observed="("+target+" and "+target+":GetDamage() or -1)";
    if(!readOnlyScalar(engine.script.state(),observed,damage)) { error="native city combat damage unavailable"; return false; }
    if(damage>=0 && damage!=g.combatFinalDefender) { error="native city combat damage differs from combat callback"; return false; }
    if(!bombard && g.movedUnit==a.unit) { g.movedUnit=-1; g.movesAfterCommand=-1; }
    return g.errMsg.empty();
}
