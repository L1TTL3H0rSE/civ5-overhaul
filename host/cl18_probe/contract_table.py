"""CL18: the dirty-bit -> Lua transport table of the interim resume contract (markdown), from resume18's map."""
from resume18 import BITS, DIRTY

NOTE = {8: ' (name match only; set with PercentButtons at CvPlayer.cpp:34432-34433)',
        21: ' (CL17 delivers `ui.updateCityScreen` the same way)'}


def table():
    rows = ['| Bit | `InterfaceDirtyBits` | Lua transport |', '|---|---|---|']
    for i, name in enumerate(BITS):
        transport = f'`Events.{DIRTY[i]}()`{NOTE.get(i, "")}' if i in DIRTY else 'none (no installed Lua subscriber)'
        rows.append(f'| {i} | `{name}_DIRTY_BIT` | {transport} |')
    return '\n'.join(rows)


if __name__ == '__main__':
    assert len(BITS) == 37 and BITS[11] == 'GameData' and BITS[19] == 'UnitInfo' and BITS[36] == 'GreatWorksScreen'
    print(table())
