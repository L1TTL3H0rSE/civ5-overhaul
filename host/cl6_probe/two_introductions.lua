-- Explicit T128 copied-session setup. Real first contacts enqueue native AI greetings;
-- the next Game::Update emits them. No fabricated leader-message callback.
assert(Game.GetGameTurn()==128 and Game.GetActivePlayer()==0)
local human=Teams[Players[0]:GetTeam()]
local targets={}
for id=1,42 do
  local player=Players[id]
  if player and player:IsAlive() and not player:IsMinorCiv() and not human:IsHasMet(player:GetTeam()) then
    targets[#targets+1]=id
    if #targets==2 then break end
  end
end
assert(#targets==2,"CL6 needs two actual unmet major civilizations")
for _,id in ipairs(targets) do human:Meet(Players[id]:GetTeam(),false) end
print("CL6 native first-contact fixture",targets[1],targets[2])
