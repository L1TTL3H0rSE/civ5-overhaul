-- Test client implementation of the published C4l event contract, shared by context namespaces.
-- Native transport connects this retained root; no queued hook replay occurs here.
local shared = {}
local errors = {}
local counts = {}
local function namespace()
  return setmetatable({}, {__index=function(ns,name)
    local bus=shared[name]
    if not bus then bus=setmetatable({}, {__mode='v'}); shared[name]=bus end
    local list={}; bus[#bus+1]=list
    local ev={}
    function ev.Add(...) local n=select('#',...); local value; if n>0 then value=select(n,...) end; list[#list+1]=value; return value end
    function ev.Count() return #list end
    function ev.Remove(...)
      local n=select('#',...); local value; if n>0 then value=select(n,...) end; local i=1
      while i<=#list do if list[i]==value then table.remove(list,i) end; i=i+1 end
    end
    function ev.RemoveAll() for i=1,#list do list[i]=nil end end
    for _,how in ipairs({'Call','TestAll','TestAny','Accumulate','AccumulateINT'}) do
      ev[how]=function(...)
        counts[name]=(counts[name] or 0)+1
        local args={n=select('#',...),...}; local handled=false
        local result=how=='TestAll' or false
        if how=='Accumulate' or how=='AccumulateINT' then result=0 end
        for _,callbacks in pairs(bus) do
          local n=#callbacks
          if how=='Call' then result=n>0 end
          if n>0 then handled=true end
          for i=1,n do
            local fn=callbacks[i]
            local thread=coroutine.create(function() return fn(unpack(args,1,args.n)) end)
            local ok,value=coroutine.resume(thread)
            if not ok then errors[#errors+1]={name=name,error=tostring(value)}
            elseif how=='TestAll' or how=='Call' then result=(not not value) and result
            elseif how=='TestAny' then result=(not not value) or result
            elseif how=='Accumulate' then result=CL8Float32(result+(tonumber(value) or 0))
            else result=result+CL8Integer(value) end
          end
        end
        if handled then return result end
        return nil
      end
    end
    setmetatable(ev,{__metatable={}}); rawset(ns,name,ev); return ev
  end})
end
CL8EventNamespace=namespace
CL8EventErrors=errors
CL8EventCounts=counts
GameEvents=namespace()
