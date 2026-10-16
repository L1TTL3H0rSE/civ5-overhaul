"""Selected original Lua closure versus the explicit CL8/CL9 permissions.

No game executable is opened. Calls and cached references use the repository's
Lua lexer, which excludes comments/strings and handles chained receivers.
The inventory deliberately includes conditional and startup-only sites: it is
a conservative source envelope, not a claim that every helper ran while pending.
"""
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'client/tools'))
from ui_catalog import lex, pairs_for, chains

GAME = Path("Z:/SteamLibrary/steamapps/common/Sid Meier's Civilization V")
MODS = Path.home()/"Documents/My Games/Sid Meier's Civilization 5/MODS"
VP = ROOT.with_name('civ5')/'vp-src/CvGameCoreDLL_Expansion2'
OUT = ROOT/'host/cl10_probe'
PREGAME = set('GetLeaderName GetCivilization GetCivilizationShortDescription GetCivilizationColor GetGameSpeed IsInternetGame IsMultiplayerGame IsVictory'.split())
EXTRA_READS = {'Game.IsNetworkMultiPlayer', 'Player.GetDominantPolicyBranchForTitle', 'Player.IsTurnActive'}
CACHE = {'Player.GetTotalValueToMe', 'Player.GetTotalValueToMeNormal',
         'Player.IsTradeItemValuedImpossible', 'Deal.GetRenewDealMessage',
         'Player.GetUnhappinessForecast','Game.SetAdvisorRecommenderCity',
         'Player.CanMajorBullyGold','Player.GetMajorBullyValue','Player.CanMajorStartProtection','Player.CountAggressiveMilitaryScore','Player.GetFriendshipChangePerTurnTimes100'}
KNOWN_WRITES = CACHE | {'Player.GetMilitaryMight'}
COMPATIBILITY_PLAYER=set('GetMinorCivCurrentHealthBonus GetCurrentCultureBonus GetAllActivePlayerPerkTypes GetBestUnitUpgrade GetPerksForUnit GetFreePerksForUnit HasPerk GetAffinityLevel GetAffinityScoreTowardsNextLevel CalculateAffinityScoreNeededForNextLevel GetDominantAffinityType'.split())
COMPATIBILITY_DEAL=set('AddAlliance AddCooperationAgreement AddFavorTrade AddResearchPerTurnTrade'.split())
# Explicit source-reviewed effects; none of these names grants a permission.
MUTATORS=set('''Deal.AddCityTrade Deal.AddDeclarationOfFriendship Deal.AddDefensivePact
 Deal.AddMapTrade Deal.AddPeaceTreaty Deal.AddResearchAgreement Deal.AddResourceTrade
 Deal.AddRevokeVassalageTrade Deal.AddTechTrade Deal.AddThirdPartyPeace Deal.AddThirdPartyWar
 Deal.AddVassalageTrade Deal.AddVoteCommitment Deal.ChangeResourceTrade Deal.RemoveCityTrade
 Deal.RemoveResourceTrade Deal.RemoveTechTrade Deal.RemoveThirdPartyPeace Deal.RemoveThirdPartyWar
 Deal.RemoveVoteCommitment Deal.SetFromPlayer Deal.SetToPlayer Deal.SetSurrenderingPlayer Deal.SetDemandingPlayer Deal.SetRequestingPlayer Game.CityPurchaseBuilding
 Game.CityPurchaseProject Game.CityPurchaseUnit Game.CityPushOrder Game.DoControl
 Game.SelectedCitiesGameNetMessage Game.SetExeWantForceResyncValue Player.AddNotification
 Player.DoBeginDiploWithHuman Player.DoEventChoice Player.DoTradeScreenOpened
 UI.AddPopup UI.ChangeStartDiploRepeatCount UI.ClearSelectedCities UI.DoDemand
 UI.DoFinalizePlayerDeal UI.DoSelectCityAtPlot UI.DoWhatDoesAIWant UI.DoWhatWillAIGive
 UI.LoadCurrentDeal UI.LoadProposedDeal UI.LookAt UI.LookAtSelectionPlot UI.OnHumanDemand
 UI.OnHumanOpenedTradeScreen UI.SelectCity UI.SelectUnit UI.SetCityScreenViewingMode
 UI.SetRepeatActionPlayer UI.UpdateCityScreen UI.decTurnTimerSemaphore UI.incTurnTimerSemaphore'''.split())
REVIEWED_READS=set('''Deal.GetDemandingPlayer Deal.GetRequestingPlayer Team.GetNameKey
 Team.GetNumCities Team.GetNumTurnsLockedIntoWar Team.GetTurnsSinceMeetingTeam Team.IsDefensivePact
 Team.IsHasResearchAgreement Team.IsHuman Game.IsCustomModOption Game.IsBuildingRecommended
 Game.IsUnitRecommended Game.IsProjectRecommended Locale.Compare Locale.IsNilOrEmpty Locale.Length
 Locale.Lookup Locale.Substring Locale.ToLower Locale.ToUpper Locale.TruncateString
 UI.AltKeyDown UI.CtrlKeyDown UI.GetHeadSelectedCity UI.GetHeadSelectedUnit UI.GetLastSelectedUnit
 UI.GetNumCurrentDeals UI.GetUnitPortraitIcon UI.HasMadeProposal UI.IsAIRequestingConcessions
 UI.IsCityScreenUp UI.ProposedDealExists UI.ShiftKeyDown'''.split())


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def physical(name):
    prefix, rest = name.split('/', 1)
    assert prefix in ('game', 'mods'), name
    return (GAME if prefix == 'game' else MODS)/rest


def lists(path, symbol):
    text = subprocess.check_output(['git','show','a9b38d1:'+path.relative_to(ROOT).as_posix()],cwd=ROOT).decode()
    block = text[text.index(symbol):text.index('};', text.index(symbol))]
    return {kind+'.'+name for kind, names in re.findall(r'\{"(\w+)",\s*"([^"]+)"\}', block)
            for name in names.split()}


def main():
    effects=read(OUT/'effects.json')
    reviewed={name:group for group in effects['groups'] for name in group['calls'].split()}
    vfs = read(ROOT/'client/spec/vfs-winners.json')
    diplo = read(ROOT/'client/spec/c5e-diplo.json')
    windows = read(ROOT/'client/spec/c7c-windows.json')['windows']
    include = {r['request']: r['winner'].get('opened_source', r['winner'])
               for r in vfs['include_requests'] if r.get('winner')}
    no_match = set()
    for window in windows:
        for entry in window['source']['includes']:
            if entry['status']=='NO_MATCH': no_match.add(entry['request'])
            if len(entry['selected'])==1:
                include[entry['request']]=entry['selected'][0]['opened_source']
    roots = [dict(path=diplo['aliases'][n], group='diplomacy') for n in
             ('EUI.Root', 'VP.Discussion', 'EUI.Trade', 'EUI.DiploTrade', 'EUI.DiploCorner')]
    roots += [dict(path=r['source']['lua']['winner']['path'], group='choice')
              for r in windows if r['category']=='choice']
    roots += [dict(path=include['GameplayUtilities']['path'], group='diplomacy'),
              dict(path='game/Assets/UI/InGame/TurnProcessing.lua', group='progress')]
    expected = {r['path']:r['sha256'] for r in diplo['files']}
    for r in windows:
        w = r['source']['lua']['winner']; expected[w['path']] = w['sha256']
    for r in include.values(): expected[r['path']] = r['sha256']
    sources, edges, pending = {}, [], list(roots)
    while pending:
        row = pending.pop(0); name, group = row['path'], row['group']
        if name in sources:
            if group in sources[name]['groups']: continue
            sources[name]['groups'].add(group)
            pending.extend(dict(path=e['target'], group=group) for e in edges if e['source']==name and e['target'])
            continue
        data = physical(name).read_bytes(); digest = hashlib.sha256(data).hexdigest()
        assert name not in expected or expected[name]==digest, ('selected source drift', name)
        tokens = lex(data.decode('utf-8-sig', errors='replace').replace('\r\n','\n'))
        refs = chains(tokens, pairs_for(tokens))
        sources[name] = dict(path=name, sha256=digest, bytes=len(data), groups={group}, refs=refs, tokens=tokens)
        for ref in refs:
            if ref['call'] and ref['name']=='include':
                a,b = ref['args'][0]
                assert b==a+1 and tokens[a].kind=='string', ('dynamic include', name, ref['line'])
                request = tokens[a].value
                if request in no_match:
                    edges.append(dict(source=name,line=ref['line'],request=request,target=None,status='C7c NO_MATCH; conditional branch remains unqualified'))
                    continue
                assert request in include, ('unresolved include', name, request)
                target = include[request]['path']
                edges.append(dict(source=name, line=ref['line'], request=request, target=target))
                pending.append(dict(path=target, group=group))
    registered = defaultdict(set)
    native_sources = []
    entrypoints={}
    for kind in ('Game','Player','Team','Deal','City','League','Unit','Plot','TeamTech'):
        path = VP/'Lua'/('CvLua'+kind+'.cpp'); data=path.read_bytes()
        native_sources.append(dict(path='vp-src/CvGameCoreDLL_Expansion2/Lua/'+path.name, sha256=hashlib.sha256(data).hexdigest()))
        for line,text in enumerate(data.decode('utf-8',errors='replace').splitlines(),1):
            match=re.match(r'int CvLua'+kind+r'::l(\w+)\(',text)
            if match:entrypoints[kind+'.'+match[1]]=dict(source=native_sources[-1]['path'],line=line)
        for name in re.findall(r'\bMethod\((\w+)\)', data.decode('utf-8',errors='replace')):
            registered[name].add(kind)
    old = lists(ROOT/'host/core/lua_bridge_pending.cpp', 'const Cl8ReadList cl8Reads')
    choice = old | lists(ROOT/'host/core/lua_bridge_choices.cpp', 'const Cl8ReadList cl9Reads')
    common = {'PreGame.IsVictory','Locale.ConvertTextKey','Locale.ToNumber'}
    diplo_ui_reads={'UI.GetScratchDeal','UI.GetLeaderHeadRootUp','UI.GetOfferTradeRepeatCount'}
    answers = set('Game.DoFromUIDiploEvent Player.DoTradeScreenClosed UI.RequestLeaveLeader UI.DoProposeDeal UI.DoEqualizeDealWithHuman Deal.AddGoldTrade Deal.ChangeGoldTrade Deal.AddGoldPerTurnTrade Deal.ChangeGoldPerTurnTrade Deal.AddAllowEmbassy Deal.AddOpenBorders Deal.RemoveByType'.split())
    helpers = {'UI.SetLeaderHeadRootUp','Deal.ClearItems','UI.SetOfferTradeRepeatCount'}
    sites = defaultdict(set)
    aliases = {}
    def captured_native(name):
        match=re.match(r'^(Players\[\*\]|[\w]*[Pp]layer|player)\.(\w+)$',name)
        if match and 'Player' in registered.get(match[2],set()):return 'Player.'+match[2]
        return name
    # Branch unions retain both cached quest closures. Never infer execution
    # from a property-presence check or a reference alone.
    for source in sources.values():
        ts=source['tokens']; alias=defaultdict(set)
        for ref in source['refs']:
            i=ref['start']
            if not ref['call'] and i>=2 and ts[i-1].value=='=' and ts[i-2].kind=='id':
                name=captured_native(ref['name'])
                if re.match(r'^(Game|PreGame|Locale|UI|Player|Team|Deal)\.',name):alias[ts[i-2].value].add(name)
        aliases[source['path']]={k:sorted(v) for k,v in alias.items()}
        for ref in source['refs']:
          for name in alias.get(ref['name'],{captured_native(ref['name'])}):
            kind=None; method=re.split(r'[.:]',name)[-1]
            direct=re.match(r'^(PreGame|Game|UI|Locale|Player|Team|Deal)[.:](\w+)$',name)
            if direct: candidates={direct[1]}; method=direct[2]
            elif ':' in name:
                receiver=name.rsplit(':',1)[0].lower()
                candidates=registered.get(method,set())
                if not candidates and method in COMPATIBILITY_PLAYER and receiver in ('minorplayer','cityowner','g_activeplayer','player'):candidates={'Player'}
                if not candidates and method in COMPATIBILITY_DEAL and receiver=='g_deal':candidates={'Deal'}
                if not candidates: continue
                hints = [('city','City'),('cities','City'),('teamtech','TeamTech'),('team','Team'),('deal','Deal'),('league','League'),('unit','Unit'),('plot','Plot'),('player','Player')]
                hinted=next((k for token,k in hints if token in receiver and k in candidates),None)
                candidates={hinted} if hinted else candidates
            else: continue
            for kind in candidates:
                if kind not in ('PreGame','Game','Player','Team','Deal','UI','Locale'):continue
                sites[kind+'.'+method].add((source['path'], ref['line'], ref['call'],
                    'direct' if direct else 'registered receiver candidates' if len(candidates)>1 else 'native receiver'))
          if ref['name']=='g_deal[*]' and ref['call'] and source['path'].endswith('/EUI_core_library.lua'):
            for method in ('SetFromPlayer','SetToPlayer','SetSurrenderingPlayer','SetDemandingPlayer','SetRequestingPlayer'):
                sites['Deal.'+method].add((source['path'],ref['line'],True,'finite keys saved at lines 49-53, restored by PopScratchDeal'))
    rows=[]
    for name in sorted(sites):
        effect = ('writes-cache' if name in KNOWN_WRITES else
                  'mutates' if name in {'Deal.ResetIterator','Deal.GetNextItem'} else
                  'read-only' if name in old|choice|common|diplo_ui_reads|EXTRA_READS|REVIEWED_READS or name in reviewed or name.startswith('PreGame.') else
                  'mutates' if name in answers|helpers|MUTATORS else 'UNQUALIFIED (refused)')
        current = ('read: diplomacy/progress/choice' if name in old|common else
                   'read: choice only' if name in choice else
                   'read: diplomacy/progress; REFUSED choice UI wrapper' if name in diplo_ui_reads else
                   'answer: explicit shared command' if name in answers else
                   'UI/response preparation only' if name in helpers else
                   'mandatory answer transaction only' if name in {'Game.CityPushOrder','Player.DoEventChoice'} else
                   'choice UI window only' if name in {'UI.GetHeadSelectedCity','UI.IsCityScreenUp','UI.DoSelectCityAtPlot','UI.incTurnTimerSemaphore','UI.decTurnTimerSemaphore'} else
                   'outside native pending lists; client-owned or absent' if name.startswith(('UI.','Locale.')) else
                   'REFUSED')
        new = ('read: diplomacy/progress/choice' if name in EXTRA_READS or name in {'PreGame.'+n for n in PREGAME} else
               'native cache effect: pending diplomacy/choice UI; refused progress/hooks' if name in CACHE else
               'idle native ICvGameDeals1; refused pending/progress/hooks' if name in {'UI.HasMadeProposal','UI.ProposedDealExists'} else
               'ASCII after native text-key resolution; Unicode REFUSED' if name in {'Locale.ToUpper','Locale.ToLower'} else current)
        note=effects['exceptions'].get(name)
        if name in {'Player.'+n for n in COMPATIBILITY_PLAYER}|{'Deal.'+n for n in COMPATIBILITY_DEAL}:
            current=new='UNAVAILABLE: conditional compatibility branch; no selected VP registration'
            note='Source envelope includes the compatibility branch; no native effect or runtime acceptance is claimed.'
        if name in reviewed:note=reviewed[name]['evidence']+'; '+reviewed[name]['reason']
        rows.append(dict(call=name,effect=effect,current=current,new=new,native_entrypoint=entrypoints.get(name),native_effect_note=note,sites=[dict(source=s,line=l,call=c,resolution=r) for s,l,c,r in sorted(sites[name])]))
    result=dict(schema='CL10-source-audit-1',base='a9b38d1aa3c24b35d10300e217861c12d60aacaa',
        scope='Conservative complete selected-file/include closure; conditional helpers and cached references included. Receiver ambiguity is explicit. UNQUALIFIED never grants permission. Runtime reachable sites are measured separately.',
        roots=roots,sources=[{k:(sorted(v) if k=='groups' else v) for k,v in s.items() if k not in ('tokens','refs')} for s in sorted(sources.values(),key=lambda s:s['path'])],
        includes=edges,captured_aliases=aliases,native_sources=native_sources,effect_scope=effects['scope'],rows=rows)
    assert {r['call'].split('.')[1] for r in rows if r['call'].startswith('PreGame.')}==PREGAME
    for call, suffix, line in [('PreGame.GetLeaderName','GameplayUtilities.lua',24),
        ('PreGame.IsMultiplayerGame','TurnProcessing.lua',27),
        ('Player.GetTotalValueToMeNormal','TradeLogic.lua',964)]:
        assert any(s['source'].endswith(suffix) and s['line']==line for s in next(r for r in rows if r['call']==call)['sites'])
    assert CACHE <= {r['call'] for r in rows}
    (OUT/'audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    lines=['# CL10 selected original source audit','',result['scope'],'',
        'C4j winners and C5e/C7c hashes are checked before scanning. Line numbers use normalized newlines. The JSON retains every occurrence and receiver-resolution qualification. No executable inspection. New verdicts below are the proposed CL10 scope; measured results are separate.','',
        'Native effect evidence and argument-shape limits: [effects.json](effects.json); per-call exceptions and every source occurrence: [audit.json](audit.json). '+result['effect_scope'],'',
        '| Call | Source:line (all occurrences) | Effect | CL8/CL9 verdict | CL10 verdict |','|---|---|---|---|---|']
    for row in rows:
        refs=defaultdict(list)
        for s in row['sites']:refs[s['source']].append(str(s['line']))
        at='; '.join(p+':'+','.join(dict.fromkeys(ns)) for p,ns in refs.items())
        lines.append('| '+ ' | '.join([row['call'],at,row['effect'],row['current'],row['new']])+' |')
    (OUT/'audit.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(json.dumps(dict(sources=len(sources),calls=len(rows),sites=sum(len(r['sites']) for r in rows),
                         pregame=[r['call'] for r in rows if r['call'].startswith('PreGame.')]),indent=2))


if __name__=='__main__':main()
