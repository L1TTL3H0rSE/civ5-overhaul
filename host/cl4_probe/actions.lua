-- UnitPanel.lua:1041-1044 and 1114 filter Visible before evaluating action predicates.
local plot = UI.GetHeadSelectedUnit():GetPlot()
local result = {visible = 0, offered = 0}
for id = 0, #GameInfoActions do
    local action = GameInfoActions[id]
    if action.Visible then
        result.visible = result.visible + 1
        local offered = Game.CanHandleAction(id, plot, true)
        assert(type(offered) == 'boolean')
        if offered then
            result.offered = result.offered + 1
            assert(type(Game.CanHandleAction(action.ID, plot, false)) == 'boolean')
        end
    end
end
-- VP emits a renderer request even from this control predicate.
assert(Game.CanDoControl(ControlTypes.CONTROL_TOGGLE_STRATEGIC_VIEW) == false)
return result
