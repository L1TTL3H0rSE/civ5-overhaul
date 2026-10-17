-- Pure reads reached by the unchanged NotificationPanel callback on owner T128.
local values = {}
local function add(name, owner, value)
    values[#values+1] = name .. ':' .. owner .. '=' .. tostring(value)
end
for id=0,63 do
    local player=Players[id]
    if player:IsAlive() then
        local team=Teams[player:GetTeam()]
        for _,name in ipairs({'GetNumMembers','GetScore','IsHuman'}) do
            add('Team.'..name,id,team[name](team))
        end
        for _,name in ipairs({'IsDefensivePact','IsHasResearchAgreement'}) do
            add('Team.'..name,id,team[name](team,0))
        end
        local capital=player:GetCapitalCity()
        add('Player.GetCapitalCity',id,capital and capital:GetID() or -1)
        add('Player.GetExcessHappiness',id,player:GetExcessHappiness())
        add('Player.GetMajorCivApproach',id,player:GetMajorCivApproach(0))
        if player:IsMinorCiv() then
            for _,name in ipairs({'GetMinorCivFriendshipWithMajor','IsAllies','IsFriends','IsMarried',
                'IsProxyWarActiveForMajor','IsQuestInfluenceDisabled','IsThreateningBarbariansEventActiveForPlayer'}) do
                add('Player.'..name,id,player[name](player,0))
            end
            add('Player.IsProtectingMinor',id,Players[0]:IsProtectingMinor(id))
            for _,quest in ipairs({2,4,5,7,17,18}) do
                for _,name in ipairs({'GetQuestData1','IsMinorCivDisplayedQuestForPlayer'}) do
                    add('Player.'..name..'.'..quest,id,player[name](player,0,quest))
                end
                for _,name in ipairs({'IsGlobalQuest','IsPersonalQuest'}) do
                    add('Player.'..name..'.'..quest,id,player[name](player,quest))
                end
            end
        end
    end
end
-- Resource IDs 0,1,2 occur in the sealed T128 dictionary; this is not an enum guess.
for _,id in ipairs({0,1,2}) do add('Game.GetResourceUsageType',id,Game.GetResourceUsageType(id)) end
add('Map.PlotDistance',0,Map.PlotDistance(65,33,65,40))
return table.concat(values,'|')
