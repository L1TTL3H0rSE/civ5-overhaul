"""An installed package alone cannot authorize a Pak mount."""
import copy
from c4p_paks import eligible

profile = dict(eligible_descriptors_in_order=['DLC_04/Denmark.Civ5Pkg'])
row = dict(descriptor='game/Assets/DLC/DLC_04/Denmark.Civ5Pkg', available=True, owned=True, active={'2': True})
assert eligible(profile, row)
for key in ('available', 'owned'):
    rejected = copy.deepcopy(row)
    rejected[key] = False
    assert not eligible(profile, rejected)
rejected = copy.deepcopy(row)
rejected['active']['2'] = False
assert not eligible(profile, rejected)
assert not eligible(dict(eligible_descriptors_in_order=[]), row)
print('PASS Pak eligibility rejects unavailable/unowned/inactive/unselected packages')
