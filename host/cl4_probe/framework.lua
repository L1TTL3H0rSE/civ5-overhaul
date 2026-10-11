assert(type(getmetatable(Threads).__newindex) == 'function')
local rootThreads = Threads
local requests = {}
local tooltips = {StateName = 'ToolTips', quicktraceback = debug.traceback}
-- The native listener owns the context metatable; base libraries must be real entries.
for key, value in pairs(_G) do
    if rawget(tooltips, key) == nil then rawset(tooltips, key, value) end
end
tooltips.ContextPtr = {
    LoadNewContext = function(self, name)
        requests[#requests + 1] = name
        local path = CL4_CONTEXT_PATHS[name:lower()]
        if not path then error('context is absent from the supplied owner source inventory: ' .. name) end
        error('probe does not implement client XML context construction: ' .. path)
    end,
}
Threads[coroutine.create(function() end)] = tooltips
tooltips.registrationStart = true
local context = {StateName = 'CL4_probe_context'}
Threads[coroutine.create(function() end)] = context
context.registrationStart = true
context.Events = Events
context.LuaEvents = LuaEvents
context.UI = UI
context.Matchmaking = {}
context.PreGame = {}
context.Controls = {}
assert(Threads == rootThreads)
assert(#requests == 1 and requests[1] == 'VPUI_loader')
assert(tooltips.VPUI_loader == false)
assert(context.quicktraceback == debug.traceback)
return {requests = #requests, loader = requests[1], loaded = false, root_identity_preserved = true}
