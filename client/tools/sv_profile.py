"""Share C4d's hash-verified CL4 bundle; retain C6d's declared test camera."""
import json

import c4d_profile
from c4b_profile import OUT, REPO, write


def main():
    c4d_profile.main()
    profile = json.loads((OUT / 'sv-profile.json').read_text())
    profile['schema'] = 'C6f-CL4-SV-profile-1'
    write(OUT / 'sv-profile.json', profile)
    write(OUT / 'sv-deployment.json', json.loads((OUT / 'm2-deployment.json').read_text()))
    inherited = json.loads((REPO / 'stand/evidence/c6d-strategic-terrain.json').read_text())
    camera = inherited['camera']
    assert camera['name'] == 'C6c-declared-C6b-camera-v1'
    assert camera['pan'] == [14669, 16448] and camera['zoom'] == 1
    write(OUT / 'sv-camera.json', camera)


if __name__ == '__main__':
    main()
