-- CL15 harness for installed original UI Lua inside the probe root. Natives (Players, Teams, Game,
-- Map, UI, Locale, PreGame, LuaTypes methods) are the core's real guarded functions; every call is
-- traced with its outcome. Only presentation objects (Controls, ContextPtr, instance managers,
-- textures) hold no game state. CL31 tracked popup visibility synchronously invokes the
-- installed show/hide handler, including its real native calls.
CL15Trace = {}
CL15Enumerate = false -- true: a refused native returns nil so later reads are reached (census only)
local trace = CL15Trace
local function record(kind, name, ok, err)
	trace[#trace+1] = {kind=kind, name=name, ok=ok, error=err and tostring(err):sub(1,300) or nil}
end
local function refused(err)
	err = tostring(err)
	return err:find('refused',1,true) or err:find('requires',1,true) or err:find('cannot reenter',1,true)
end
local function wrap(kind, name, f)
	return function(...)
		local r = {pcall(f, ...)}
		if r[1] then record(kind, name, true); return unpack(r, 2, table.maxn(r)) end
		record(kind, name, false, r[2])
		if CL15Enumerate and refused(r[2]) then return nil end
		error(r[2], 0)
	end
end
-- Trace the real natives in place (receivers keep their identity; the core wrappers stay underneath).
local traced = {}
local function traceTable(t, kind)
	if type(t) ~= 'table' or traced[t] then return end
	traced[t] = true
	for k, v in pairs(t) do
		if type(k) == 'string' and type(v) == 'function' then rawset(t, k, wrap(kind, kind..'.'..k, v)) end
	end
end
-- Switched on at the R129 boundary (after the T128 answers). Functions a context captured as locals
-- at load stay untraced; they are still the core's guarded natives, so a refusal still errors.
function CL15TraceOn()
	for _, g in ipairs{'Game','Map','UI','Locale','PreGame'} do traceTable(_G[g], g) end
	if LuaTypes then for name, t in pairs(LuaTypes) do traceTable(t, name) end end
end

-- Inert presentation stand-in: absorbs any method call and returns itself; getters return neutral values.
local Inert = {}
local neutral = {GetSizeX=0, GetSizeY=0, GetOffsetX=0, GetOffsetY=0, GetSizeVal=0, GetVoid1=-1, GetVoid2=-1,
	GetScrollValue=0, GetRatio=0, GetText='', GetToolTipString='', GetTextureSizeVal=0, GetValue=0}
local function inert(name)
	return setmetatable({__name=name, __callbacks={}, __voids={}}, Inert)
end
Inert.__index = function(self, k)
	if k == 'GetScreenSizeVal' then return function() return 1920, 1080 end end
	if neutral[k] ~= nil then local v = neutral[k]; return function(s) if k=='GetVoid1' then return s.__voids[1] or -1 elseif k=='GetVoid2' then return s.__voids[2] or -1 end return v, v end end
	if type(k) == 'string' and (k:find('^Is') or k:find('^Has')) then return function() return false end end
	if k == 'RegisterCallback' then return function(s, event, f) s.__callbacks[event] = f end end
	if k == 'SetVoid1' then return function(s, v) s.__voids[1] = v end end
	if k == 'SetVoid2' then return function(s, v) s.__voids[2] = v end end
	-- CL17: displayed text is kept (TopPanel CurrentTurn); a failed key conversion keeps the key.
	if k == 'SetText' then return function(s, t) rawset(s, '__text', t) end end
	if k == 'LocalizeAndSetText' then return function(s, key, ...) local ok, t = pcall(Locale.ConvertTextKey, key, ...); rawset(s, '__text', ok and t or key) end end
	if k == 'SetVoids' then return function(s, a, b) s.__voids[1], s.__voids[2] = a, b end end
	-- CL18: visibility and the disabled flag are kept (UnitPanel CycleLeft/action buttons, ActionInfoPanel End Turn).
	if k == 'SetHide' then return function(s, h) rawset(s, '__hidden', h and true or false) end end
	if k == 'IsHidden' then return function(s) return rawget(s, '__hidden') == true end end
	if k == 'SetDisabled' then return function(s, d) rawset(s, '__disabled', d and true or false) end end
	if k == 'IsDisabled' then return function(s) return rawget(s, '__disabled') == true end end
	local child = rawget(self, '__children'); if not child then child = {}; rawset(self, '__children', child) end
	if child[k] == nil then child[k] = inert(tostring(self.__name)..'.'..tostring(k)) end
	return function(s, ...) if s == self then return child[k] end return child[k] end
end
Inert.__call = function(self) return self end
-- Presentation arithmetic (sizes/offsets of inert controls) absorbs to 0; no game value flows through.
for _, op in ipairs{'__add','__sub','__mul','__div','__mod','__pow','__unm'} do Inert[op] = function() return 0 end end
Inert.__concat = function(a, b) return tostring(type(a)=='table' and '' or a)..tostring(type(b)=='table' and '' or b) end
Inert.__lt = function() return false end
Inert.__le = function() return false end
Inert.__len = function() return 0 end
CL15Controls = {}
local function controlTable(name)
	return setmetatable({}, {__index=function(t, k) local c = inert(name..'.'..tostring(k)); rawset(t, k, c); CL15Controls[#CL15Controls+1] = c; return c end})
end
function CL15Context(name)
	local ctx = inert('ContextPtr:'..name)
	ctx.BuildInstanceForControl = function(self, instanceName, tbl, parent)
		setmetatable(tbl, getmetatable(controlTable(name..'/'..instanceName)))
	end
	ctx.BuildInstanceForControlAtIndex = function(self, instanceName, tbl) ctx.BuildInstanceForControl(self, instanceName, tbl) end
	ctx.SetShowHideHandler = function(self, f) self.__showhide = f end
	ctx.SetInputHandler = function(self, f) self.__input = f end
	ctx.SetUpdate = function(self, f) self.__update = f end
	-- CL16: visibility is tracked (RandomVCPopup hides itself on GameplaySetActivePlayer).
	ctx.SetHide = function(self, h) self.__hidden = h and true or false end
	ctx.IsHidden = function(self) return self.__hidden == true end
	ctx.GetID = function() return name end
	return ctx
end
-- CL31: selected popup contexts use real visibility transitions. Their installed show/hide
-- handler runs synchronously, including any native reads or notifications it performs.
CL31Visibility = {}
function CL31TrackVisibility(ctx)
	local name = ctx:GetID()
	assert(not CL31Visibility[name], 'popup visibility already tracked')
	local row = {shows=0, hides=0, transitions={}}
	CL31Visibility[name] = row
	rawset(ctx, '__hidden', true)
	ctx.SetHide = function(self, hide)
		hide = hide and true or false
		if rawget(self, '__hidden') == hide then return end
		rawset(self, '__hidden', hide)
		row[hide and 'hides' or 'shows'] = row[hide and 'hides' or 'shows'] + 1
		row.transitions[#row.transitions+1] = {hidden=hide, trace_start=#CL15Trace}
		local h = rawget(self, '__showhide')
		if h then h(hide, false) end -- errors propagate to the measured caller
	end
end
function CL31PopupVisibility(ctx, hide)
	if CL31Visibility[ctx:GetID()] then ctx:SetHide(hide); return true end
	return false
end
-- Synchronous event objects (listener order = registration order).
local function eventTable(prefix)
	return setmetatable({}, {__index=function(t, k)
		local listeners = {}
		-- CL16: a failing listener does not skip later ones (as the client's dispatcher); errors are kept.
		local function dispatch(...)
			local first
			for _, f in ipairs(listeners) do
				local ok, err = pcall(f, ...)
				if not ok then CL16ListenerErrors[#CL16ListenerErrors+1] = prefix..'.'..k..': '..tostring(err); first = first or err end
			end
			if first then error(first, 0) end
		end
		local e = setmetatable({}, {__call=function(_, ...) dispatch(...) end})
		e.Add = function(f) listeners[#listeners+1] = f end
		e.Remove = function(f) for i, g in ipairs(listeners) do if g == f then table.remove(listeners, i) return end end end
		e.RemoveAll = function() listeners = {} end
		e.Count = function() return #listeners end
		e.CallImmediate = function(...) dispatch(...) end
		rawset(t, k, e); return e end})
end
CL16ListenerErrors = {}
Events = Events or eventTable('Events')
-- Engine-provided shared table and alias the original UI expects; both hold no game state.
MapModData = MapModData or {}
-- CL16: the client's checkedLocaleKey (lua_host.cpp) coerces the key with luaL_checkstring before the core.
if Locale and not CL16LocaleWrapped then
	CL16LocaleWrapped = true
	local convert = Locale.ConvertTextKey
	Locale.ConvertTextKey = function(key, ...) if type(key) == 'number' then key = tostring(key) end return convert(key, ...) end
end
if Locale and not Locale.Lookup then Locale.Lookup = Locale.ConvertTextKey end
-- CL24: the exe's text-length services EUI TechTree reads at load (TechTree.lua:100, 362); UTF-8 characters, presentation only.
if Locale and not Locale.Length then
	Locale.Length = function(s) local n = 0; for _ in tostring(s):gmatch('[^\128-\191]') do n = n + 1 end; return n end
	Locale.TruncateString = function(s, n, ellipsis)
		s = tostring(s); if Locale.Length(s) <= n then return s end
		local cut = 0; for i = 1, #s do if not s:sub(i, i):find('[\128-\191]') then cut = cut + 1; if cut > n then return s:sub(1, i - 1)..(ellipsis and '...' or '') end end end
		return s
	end
end
LuaEvents = LuaEvents or eventTable('LuaEvents')
-- CL16: the probe root has no GameEvents table; registrations are inert here (never fired by the probe).
GameEvents = GameEvents or eventTable('GameEvents')

-- GameInfo over the private modded.db copy through the probe's read-only SQLite callback.
local cache = {}
local function rows(tableName, condition)
	local src = CL15GameInfoRows(tableName, condition)
	return assert(loadstring(src, '=GameInfo.'..tableName))()
end
local function gameInfoTable(name)
	local all = rows(name, nil)
	local byKey = {}
	for _, r in ipairs(all) do if r.ID ~= nil then byKey[r.ID] = r end; if r.Type ~= nil then byKey[r.Type] = r end end
	return setmetatable({}, {
		__index = function(_, k) return byKey[k] end,
		__call = function(_, condition)
			local list = all
			if type(condition) == 'string' then list = rows(name, condition)
			elseif type(condition) == 'table' then
				list = {}
				for _, r in ipairs(all) do
					local match = true
					-- CL24: the engine's table condition is SQL (`WHERE col = ?`): column names match case-insensitively
					-- (TechButtonInclude's Units{PreReqTech=...} against VP's PrereqTech) and a boolean column equals 1/0.
					for ck, cv in pairs(condition) do
						local v = r[ck]
						if v == nil and type(ck) == 'string' then
							local lk = ck:lower()
							for rk, rv in pairs(r) do if type(rk) == 'string' and rk:lower() == lk then v = rv break end end
						end
						if type(v) == 'boolean' then v = v and 1 or 0 end
						if type(cv) == 'boolean' then cv = cv and 1 or 0 end
						if v ~= cv then match = false break end
					end
					if match then list[#list+1] = r end
				end
			end
			local i = 0
			return function() i = i + 1; return list[i] end
		end})
end
GameInfo = setmetatable({}, {__index=function(t, name) local v = gameInfoTable(name); rawset(t, name, v); return v end})
GameInfoTypes = setmetatable({}, {__index=function(t, k)
	if k == nil then return nil end -- SocialPolicyPopup reads a branch's optional EraPrereq.
	local v = CL15TypeID(k); rawset(t, k, v); return v end})

-- include() through the recorded VFS winners (CL15Includes[name] = absolute path), into the caller env.
function CL15LoadFile(path, env)
	local f = assert(io.open(path, 'rb')); local src = f:read('*a'); f:close()
	local chunk = assert(loadstring(src, '@'..path))
	setfenv(chunk, env); return chunk()
end
function CL15Environment(name)
	local env = setmetatable({}, {__index=function(_, k)
		local v = rawget(_G, k); if v ~= nil then return v end
		return CL15Missing(k) end})
	env.ContextPtr = CL15Context(name)
	env.Controls = controlTable(name)
	env.include = function(file)
		local key = file:gsub('%.lua$', '')
		local path = CL15Includes[key]
		if not path then CL15MissingIncludes[#CL15MissingIncludes+1] = file; return {} end
		CL15LoadFile(path, env)
		return {path} -- the engine's include returns the list of files it loaded (CPK counts it)
	end
	return env
end
CL15MissingGlobals, CL15MissingIncludes = {}, {}
local missing = {}
-- Presentation-only engine globals get inert stand-ins; every other missing global reads nil (the
-- original code tests existence, e.g. VPUI_core's `if not VP`), and its name is recorded.
local presentation = {UIManager=true, Mouse=true, Keys=true, KeyEvents=true, OptionsManager=true, Steam=true,
	ToHexFromGrid=true, ToGridFromHex=true, HexToWorld=true, Path=true, ContentManager=true, TTManager=true, Mouse=true}
function CL15Missing(k)
	if missing[k] == nil then
		CL15MissingGlobals[#CL15MissingGlobals+1] = k
		missing[k] = presentation[k] and inert('global.'..tostring(k)) or false
	end
	return missing[k] or nil
end
-- CL17: client render-API conversions (m2_renderapi.cpp) return numeric tables; positions are presentation only.
ToHexFromGrid = ToHexFromGrid or function(v) return {x=v.x, y=v.y} end
ToGridFromHex = ToGridFromHex or function(x, y) return x, y end
HexToWorld = HexToWorld or function(v) return {x=0, y=0, z=0} end
-- CL17: Mouse event ids are stable values (callback tables are keyed by them); presentation only.
Mouse = Mouse or setmetatable({}, {__index=function(t, k) local n = 0; for _ in pairs(t) do n = n + 1 end; rawset(t, k, 1000 + n); return 1000 + n end})
InStrategicView = InStrategicView or function() return false end
-- CL16: the client's IsGameCoreBusy at an idle/returned boundary (C5j reached NotificationPanel.lua:1403).
IsGameCoreBusy = IsGameCoreBusy or function() return false end
-- Client presentation read (no touch screen in the client); not a core native.
if UI and not UI.IsTouchScreenEnabled then UI.IsTouchScreenEnabled = function() return false end end
-- CL17: exe city-screen presentation flag (the engine has no viewing mode; client-provided, no game state).
if UI and not UI.SetCityScreenViewingMode then UI.SetCityScreenViewingMode = function() end end
if UI and not UI.IsDX9 then UI.IsDX9 = function() return false end end
-- CL18: camera requests (UI.LookAt from CP ActionInfoPanel Actions.SelectUnit, UI.LookAtSelectionPlot from the
-- CityView exit listener) belong to the client's map line; inert here and recorded.
CL18Camera = {}
if UI and not UI.LookAt then UI.LookAt = function(plot, zoom) CL18Camera[#CL18Camera+1] = 'LookAt' end end
if UI and not UI.LookAtSelectionPlot then UI.LookAtSelectionPlot = function() CL18Camera[#CL18Camera+1] = 'LookAtSelectionPlot' end end
-- CL18: single-player exe network state read by CP ActionInfoPanel (SetEndTurnDirty/Waiting); presentation only.
if UI and not UI.WaitingForRemotePlayers then UI.WaitingForRemotePlayers = function() return false end end
-- Client Locale.Compare (presentation order of the luxury list only).
if Locale and not Locale.Compare then Locale.Compare = function(a, b) a, b = Locale.ConvertTextKey(a), Locale.ConvertTextKey(b); return a < b and -1 or a > b and 1 or 0 end end
-- CL17: tooltip control tables (EUI g_leftTipControls.Box) are inert presentation controls, as instances.
TTManager = TTManager or {GetTypeControlTable=function(self, name, tbl) setmetatable(tbl, getmetatable(controlTable('TT/'..tostring(name)))) end}
LookUpControl = LookUpControl or function(path) return inert('LookUpControl:'..tostring(path)) end
-- CL18: the owner's AutoUnitCycle user option (CL18AutoUnitCycle, read by the probe from the private
-- UserSettings.ini copy) for CP ActionInfoPanel OnEndTurnBlockingChanged; every other option is inert.
if not OptionsManager then
	local base = inert('OptionsManager')
	OptionsManager = setmetatable({GetAutoUnitCycle=function() return CL18AutoUnitCycle == true end},
		{__index=function(_, k) return Inert.__index(base, k) end})
end
-- The probe's UIManager (DequeuePopup hook) gains inert presentation methods for anything else.
if UIManager and not getmetatable(UIManager) then
	local base = inert('UIManager')
	setmetatable(UIManager, {__index=function(_, k) return Inert.__index(base, k) end})
end
-- Exe configuration services the EUI library reads at load: content activation (owner profile:
-- all packages active - an assumption, not measured here), DB.Query over the private modded.db copy,
-- and GameDefines from its Defines table.
ContentType = ContentType or {COMMON=0, GAMEPLAY=1, UISKIN=2}
-- Exe enums absent from the core root; values as client/src/environment.cpp.
YieldDisplayTypes = YieldDisplayTypes or {USER_ALL_ON=0, USER_ALL_OFF=1, USER_ALL_RESOURCE_ON=2, USER_ALL_RESOURCE_OFF=3, EMPIRE=4, CITY_OWNED=5, CITY_WORKED=6, CITY_PURCHASABLE=7, AREA=8}
InfoCornerID = InfoCornerID or {None=0, Tech=1, Units=2, Cities=3, Diplo=4}
GameTypes = GameTypes or {GAME_TYPE_NONE=-1, GAME_SINGLE_PLAYER=0, GAME_NETWORK_MULTIPLAYER=1, GAME_HOTSEAT_MULTIPLAYER=2, GAME_EMAIL_MULTIPLAYER=3}
-- No UI addin entry points are loaded into this harness (the client's addins are measured there).
-- EUI's option store starts empty (the client's private user-data copy is measured in the client).
Modding = Modding or {GetActivatedModEntryPoints=function() return function() end end,
	OpenUserData=function() return {GetValue=function() return nil end, SetValue=function() end} end,
	-- CL18: the save's activated-mod registry (mods.json, as the client's Modding.GetActivatedMods); EUI UnitPanel IsModActive.
	GetActivatedMods=function() return CL18ActivatedMods or {} end}
-- CL21: InfoAddict's per-save mod data (Modding.OpenSaveData, a client/mod service, not engine state): an inert stand-in
-- whose queries return no rows and whose values are unset.
Modding.OpenSaveData = Modding.OpenSaveData or function()
	return {Query=function() return function() end end, GetValue=function() return nil end, SetValue=function() end}
end
ContentManager = ContentManager or {IsActive=function() return true end, IsUpgrade=function() return false end}
local function sqlLiteral(v)
	if type(v) == 'string' then return "'"..v:gsub("'", "''").."'" elseif type(v) == 'boolean' then return v and '1' or '0' end
	return tostring(v)
end
local function query(sql, ...)
	local args, n = {...}, 0
	sql = sql:gsub('%?', function() n = n + 1; return sqlLiteral(args[n]) end)
	-- CL21: SQLite named parameters (CPK.Util.Color `:type`): one parameter per distinct name, in order of first use.
	if select('#', ...) > n then  -- only when arguments remain after the positional ones
		local named = {}
		sql = sql:gsub(':([%a_][%w_]*)', function(name) if not named[name] then n = n + 1; named[name] = n end return sqlLiteral(args[named[name]]) end)
	end
	local list = assert(loadstring(CL15Query(sql), '=DB.Query'))(); local i = 0
	return function() i = i + 1; return list[i] end
end
DB = DB or {Query=query, CreateQuery=function(sql) return function(...) return query(sql, ...) end end}
if not GameDefines then GameDefines = {}; for row in DB.Query('SELECT Name, Value FROM Defines') do GameDefines[row.Name] = row.Value end end
CL15Enums = {}
for _, name in ipairs{'YieldTypes','OrderTypes','ButtonPopupTypes','NotificationTypes','MissionTypes','GameMessageTypes',
	'InterfaceModeTypes','CityUpdateTypes','CityAIFocusTypes','GameOptionTypes','DomainTypes','ResourceUsageTypes','TaskTypes',
	'GameDefines','TradeableItems','ActivityTypes','FaithPurchaseTypes','EndTurnBlockingTypes','DiploUIStateTypes','GameInfoActions'} do
	CL15Enums[name] = type(_G[name])
end

-- CL21 (item 4): the listeners of the chain contexts outside the M3 path (state20.py --chains) run as a census: inside
-- them only, a refused native returns nil so the rest of the chain is reached; every native and refusal is counted per
-- context, event and native; their errors stay inside the wrapper (the M3 contexts' dispatch is unchanged).
CL21Chains = {}
function CL21WrapEvents(env, name)
	local row = {calls=0, natives=0, refused={}, names={}, errors={}, error_count=0}; CL21Chains[name] = row
	local function proxy(src)
		return setmetatable({}, {__index=function(t, k)
			local e = src[k]
			local p = setmetatable({Add=function(f) e.Add(function(...)
				row.calls = row.calls + 1
				local mark, old = #CL15Trace, CL15Enumerate; CL15Enumerate = true
				local ok, err = pcall(f, ...); CL15Enumerate = old
				for i = mark+1, #CL15Trace do
					local tr = CL15Trace[i]; row.natives = row.natives + 1; row.names[tr.name] = (row.names[tr.name] or 0) + 1
					if not tr.ok then local key = k..' '..tr.name..': '..tostring(tr.error):sub(1,80); row.refused[key] = (row.refused[key] or 0) + 1 end
				end
				if not ok then
					row.error_count = row.error_count + 1
					if #row.errors < 20 then row.errors[#row.errors+1] = k..': '..tostring(err):sub(1,200) end
				end
			end) end}, {__index=e, __call=function(_, ...) return e(...) end})
			rawset(t, k, p); return p end})
	end
	env.Events = proxy(Events); env.LuaEvents = proxy(LuaEvents)
	MapModData.InfoAddict = MapModData.InfoAddict or {}
end
