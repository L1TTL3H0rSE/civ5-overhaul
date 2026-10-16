"""Check the explicit pending read names against the pinned open source registration."""
import json
import re
from common import ROOT,WORK,cl3


def main():
    vp=cl3.read(ROOT/'host/out/cl9/build.json')['vp']
    from pathlib import Path
    base=Path(vp)/'CvGameCoreDLL_Expansion2/Lua'
    code=(ROOT/'host/core/lua_bridge_choices.cpp').read_text()
    rows=[]
    for kind,names in re.findall(r'\{"(\w+)"," ([^"]+)"\}',code):
        path=base/('CvLua'+kind+'.cpp')
        source=path.read_text(errors='replace')
        rows.append(dict(type=kind,source=cl3.info(path),registered=[n for n in names.split() if 'Method('+n+')' in source],
            absent=[n for n in names.split() if 'Method('+n+')' not in source]))
    cl3.write(WORK/'choice-read-registration.json',rows)
    print(json.dumps([{k:r[k] for k in ('type','absent')} for r in rows],indent=2))
    # Keep the outstanding source dependencies visible. Registration is not
    # runtime qualification, and a getter-looking name is not permission.
    cl3.write(WORK/'choice-read-exclusions.json',dict(
        scope='Audited original choice contexts; remaining operations are refused while mandatory-pending',
        operations=[
            dict(name='Player.GetUnhappinessForecast',reason='Calls DoUpdateTotalUnhappiness and restores only the player total; other serialized caches are not proven unchanged'),
            dict(name='Game.IsProcessingMessages',reason='Delegates to the unimplemented engine.IsProcessingGameCoreMessages service; no constant success substitute'),
            dict(name='Game.SetAdvisorRecommenderCity',reason='Advisor-state mutation is outside the mandatory answer command list'),
            dict(name='City.SetBuildingHidden / City.ClearHiddenBuildings',reason='CityView visibility preferences mutate native city state; not a production answer'),
            dict(name='Game.CityPurchaseUnit / CityPurchaseBuilding / CityPurchaseProject',reason='Pending original-call mapping is not qualified; CL7 unit/building commands remain available through the existing ABI, project purchase remains CL10'),
            dict(name='Game.SelectedCitiesGameNetMessage / Game.DoControl',reason='General city/citizen control is outside the explicit mandatory-answer list'),
            dict(name='Player.DoBeginDiploWithHuman',reason='Human-initiated diplomacy remains CL10'),
            dict(name='City.ChooseProduction and capture-specific previews',reason='Capture popup/OCC/legacy liberation is a separate unqualified C7c group')]))


if __name__=='__main__':main()
