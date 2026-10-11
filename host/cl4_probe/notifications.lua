local player = Players[Game.GetActivePlayer()]
local notifications = {}
for index = 0, player:GetNumNotifications() - 1 do
    if not player:GetNotificationDismissed(index) then
        notifications[#notifications + 1] = {
            id = player:GetNotificationIndex(index),
            text = player:GetNotificationStr(index),
            summary = player:GetNotificationSummaryStr(index),
            turn = player:GetNotificationTurn(index),
        }
    end
end
return notifications
