import os, re, collections, sys
G = r"Z:\SteamLibrary\steamapps\common\Sid Meier's Civilization V\Assets"
M = os.path.expandvars(r"%USERPROFILE%\Documents\My Games\Sid Meier's Civilization 5\MODS")
lua = []; xml = []
for root in (G, M):
    for dp, dn, fn in os.walk(root):
        for f in fn:
            p = os.path.join(dp, f); e = f.lower().rsplit('.', 1)[-1]
            if e == 'lua': lua.append(p)
            elif e == 'xml': xml.append(p)
def read(p):
    try: return open(p, encoding='utf-8', errors='replace').read()
    except OSError: return ''
loc = 0
ns = collections.defaultdict(set)      # namespace -> member names
ctl = set(); ctx = set()
NS = ['UI', 'UIManager', 'ContextPtr', 'Events', 'LuaEvents', 'PreGame', 'Network', 'Matchmaking', 'Modding', 'OptionsManager',
      'Locale', 'Steam', 'ContentManager', 'Game', 'Map', 'GameInfo', 'DB', 'Path', 'GameCore', 'FOW_SetAll', 'Controls',
      'InGameUtmost', 'GameEvents', 'Teams', 'Players', 'GameDefines', 'GameInfoTypes', 'MapModData', 'Fractal', 'TerrainBuilder', 'Mouse', 'Keys', 'ButtonPopupTypes']
pat = re.compile(r'\b(' + '|'.join(NS) + r')\s*[.:]\s*([A-Za-z_]\w*)')
cpat = re.compile(r'\bControls\s*\.\s*\w+\s*:\s*([A-Za-z_]\w*)\s*\(')
anym = re.compile(r':\s*([A-Z]\w*)\s*\(')
allmeth = collections.Counter()
for p in lua:
    s = read(p); loc += s.count('\n')
    for a, b in pat.findall(s): ns[a].add(b)
    ctl.update(cpat.findall(s))
    allmeth.update(anym.findall(s))
print('lua files', len(lua), 'LOC', loc, '| xml files', len(xml))
for k in NS:
    if k in ns: print(f'  {k:16s} {len(ns[k]):5d}')
print('control methods called on Controls.X:', len(ctl))
print(sorted(ctl)[:400])
# UI xml: control tags
tags = collections.Counter(); uixml = 0
tagpat = re.compile(r'<([A-Z][A-Za-z0-9]*)[\s>/]')
for p in xml:
    s = read(p)
    if '<Context' in s[:3000]:
        uixml += 1; tags.update(tagpat.findall(s))
print('UI context xml files:', uixml, 'distinct tags:', len(tags))
print(tags.most_common(60))
