local function typeName(prefix, id)
  for name, value in pairs(GameInfoTypes) do
    if value == id and name:sub(1, #prefix) == prefix then return name end
  end
  error('missing gamecore type: '..prefix..id)
end
local active = Game.GetActivePlayer()
local p = assert(Players[active], 'active player missing')
local city
for c in p:Cities() do if not city or c:GetID() < city:GetID() then city = c end end
local unit
for u in p:Units() do if not unit or u:GetID() < unit:GetID() then unit = u end end
assert(city and unit, 'owner save must have cities and units')
local team = p:GetTeam()
return {
  turn = Game.GetGameTurn(), active_player = active,
  player_name = p:GetName(), civilization_short = p:GetCivilizationShortDescription(),
  civilization_type = typeName('CIVILIZATION_', p:GetCivilizationType()),
  gold = p:GetGold(), gold_times100 = p:GetGoldTimes100(), num_cities = p:GetNumCities(),
  science = p:GetScience(), happiness = p:GetHappiness(), excess_happiness = p:GetExcessHappiness(),
  team = team, tech_count = Teams[team]:GetTeamTechs():GetNumTechsKnown(),
  city_id = city:GetID(), city_name = city:GetName(), city_name_key = city:GetNameKey(),
  city_population = city:GetPopulation(), unit_id = unit:GetID(),
  unit_type = typeName('UNIT_', unit:GetUnitType()), unit_x = unit:GetX(), unit_y = unit:GetY()
}
