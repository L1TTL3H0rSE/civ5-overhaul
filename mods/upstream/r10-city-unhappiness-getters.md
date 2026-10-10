# Expose the existing occupation and empire unhappiness getters to Lua

The player observation needs the same city needs breakdown used by VP. LuaCity
already exposes the other components but omits occupation and empire. Register
`GetUnhappinessFromOccupation` and `GetUnhappinessFromEmpire`, forwarding directly
to their existing CvCity methods. No calculation or existing getter changes.

Apply `host/vp_city_unhappiness_getters.patch` after the three R10 defect patches.
The x64 S6 recipe was generated and freshly loaded twice (four engine processes):
all save, observation and rendered bytes agree. Its native needs totals are 9
happiness and 29 unhappiness, with famine 29 and occupation/empire both 0. The
existing global unhappiness remains 0 and excess happiness remains 15. The x86
source apply check passes; native x86 execution is NOT RUN while the owner game
holds the engine slot.
