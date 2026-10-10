// CvCity::doCheckProduction brackets a culture refund with these two native UI callbacks.
#pragma once
struct WonderRefund {
    int turn, player, city, building, classId, limit, created, production100, culture100, percent, culturePercent;
    std::string type;
};
static std::map<std::pair<int,int>,WonderRefund> pendingWonderRefunds;
// shortcut: refund proofs cover this process's commands; persist them only if audit-history reload becomes a contract.

static void captureWonderRemoval(ICvGameContext1* ctx, ScriptSystem& script, Database::Connection* db, ICvCity1* city, int building) {
    ICvGame1* game=ctx->GetGame(); ICvPlayer1* owner=game->GetPlayer(city->GetOwner());
    bool human=owner && owner->IsHuman(); if(owner) owner->Destroy();
    int turn=game->GetGameTurn(); game->Destroy();
    if (!human) return;
    Database::Results row;
    std::string sql="SELECT b.Type,c.ID,c.MaxGlobalInstances,a.Value,p.Value,k.Value FROM Buildings b JOIN BuildingClasses c ON c.Type=b.BuildingClass,Defines a,Defines p,Defines k WHERE b.ID="+num(building)
        +" AND a.Name='MAXED_BUILDING_GOLD_PERCENT' AND p.Name='BALANCE_CULTURE_PERCENTAGE_VALUE' AND k.Name='BALANCE_WONDER_BEATEN_CONSOLATION_PRIZE'";
    if (!db || !db->Execute(row,sql.c_str()) || !row.Step()) { fail("wonder refund metadata unavailable"); return; }
    if (row.GetInt(2)<=0 || row.GetInt(5)!=2) return; // Other consolation yields keep the ordinary strict guard.
    WonderRefund value; value.turn=turn; value.player=city->GetOwner(); value.city=city->GetID(); value.building=building;
    value.type=row.GetText(0); value.classId=row.GetInt(1); value.limit=row.GetInt(2); value.percent=row.GetInt(3); value.culturePercent=row.GetInt(4);
    lua_State* L=script.state(); std::string lp="Players["+num(value.player)+"]", lc=lp+":GetCityByID("+num(value.city)+")";
    int variable=0,maxed=0;
    if (!readOnlyScalar(L,"Game.IsCustomModOption('BALANCE_WONDERS_VARIABLE_CONSOLATION')",variable)
        || !readOnlyScalar(L,lp+":IsProductionMaxedBuildingClass("+num(value.classId)+",false)",maxed)
        || !readOnlyScalar(L,"Game.GetBuildingClassCreatedCount("+num(value.classId)+")",value.created)
        || !readOnlyScalar(L,lc+":GetOrderProductionTimes100(1,"+num(building)+")",value.production100)
        || !readOnlyScalar(L,lp+":GetJONSCultureTimes100()",value.culture100)) { fail("native wonder refund before-state unavailable"); return; }
    if (!variable || !maxed || value.production100<100) return;
    if (value.created<value.limit || value.percent<0 || value.culturePercent<0) { fail("native wonder refund limit/rule mismatch"); return; }
    std::pair<int,int> key(value.player,value.city);
    if (pendingWonderRefunds.count(key)) { fail("overlapping native wonder refund"); return; }
    pendingWonderRefunds[key]=value;
}

static void completeWonderRefund(ICvGameContext1* ctx, ScriptSystem& script, int player, int city, int building, int x, int y, const char* text) {
    std::pair<int,int> key(player,city);
    std::map<std::pair<int,int>,WonderRefund>::iterator pending=pendingWonderRefunds.find(key);
    if (pending==pendingWonderRefunds.end()) return; // Rebroadcast saved notifications do not prove a new refund.
    const WonderRefund& v=pending->second;
    int after=0; ICvGame1* game=ctx->GetGame(); int turn=game->GetGameTurn(); game->Destroy();
    long long refund=((long long)(v.production100/100)*v.percent/100)*v.culturePercent/100;
    if (building!=v.building || turn!=v.turn || refund<=0 || refund>INT_MAX/100
        || !readOnlyScalar(script.state(),"Players["+num(player)+"]:GetJONSCultureTimes100()",after)
        || (long long)after-v.culture100!=refund*100) { fail("native wonder culture refund does not match its exact production/rule delta"); return; }
    std::string event="{\"seq\":"+num((int)g.productionRefunds.size()+1)+",\"turn\":"+num(turn)+",\"player\":"+num(player)+",\"city\":"+num(city)
        +",\"x\":"+num(x)+",\"y\":"+num(y)+",\"building\":"+num(building)+",\"type\":"+jstr(v.type)+",\"class_id\":"+num(v.classId)
        +",\"global_limit\":"+num(v.limit)+",\"created\":"+num(v.created)+",\"production100\":"+num(v.production100)
        +",\"production_percent\":"+num(v.percent)+",\"culture_percent\":"+num(v.culturePercent)+",\"culture_before100\":"+num(v.culture100)
        +",\"culture_after100\":"+num(after)+",\"refund\":"+num((int)refund)+",\"text\":"+jstr(text?text:"")+"}";
    FILE* file=fopen((std::string(g.arg("out"))+"\\production_refunds.jsonl").c_str(),"a");
    if (!file) { fail("cannot journal native wonder refund"); return; }
    bool wrote=fwrite(event.data(),1,event.size(),file)==event.size() && fputc('\n',file)!=EOF; int closed=fclose(file);
    if (!wrote || closed) { fail("native wonder refund journal write failed"); return; }
    g.productionRefunds.push_back(event); pendingWonderRefunds.erase(pending);
}
