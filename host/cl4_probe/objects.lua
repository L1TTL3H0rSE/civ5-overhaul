local deal = UI.GetScratchDeal()
assert(deal and getmetatable(deal) == LuaTypes.Deal)
assert(deal == UI.GetScratchDeal())
local child = coroutine.create(function() assert(UI.GetScratchDeal() == deal) end)
assert(coroutine.resume(child))
deal:ResetIterator()
assert(select('#', deal:GetNextItem()) == 0)
return {
    from_player = deal:GetFromPlayer(), to_player = deal:GetToPlayer(),
    start_turn = deal:GetStartTurn(), duration = deal:GetDuration(),
    end_turn = deal:GetEndTurn(), items = deal:GetNumItems(),
    surrendering_player = deal:GetSurrenderingPlayer(),
    demanding_player = deal:GetDemandingPlayer(), requesting_player = deal:GetRequestingPlayer(),
}
