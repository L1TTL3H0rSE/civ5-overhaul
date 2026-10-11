"""Run the existing R12 cases with CL4 UI and cached native scratch deal enabled."""
import runpy
import sys
from pathlib import Path
ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))
from host.cl3_probe import run as cl3
from host.cl4_probe.run import BridgeCore
class EnabledCore(BridgeCore):
    def open(self, directory, save, mods):
        result = super().open(directory, save, mods)
        self.execute('UI = UI or {}')
        self.checked(self.dll.civ5core_lua_install_ui(self.handle, self.state))
        assert self.execute('R12CachedDeal=UI.GetScratchDeal(); return type(R12CachedDeal), R12CachedDeal==UI.GetScratchDeal()', 2) == ['table', True]
        result['cl4_ui_enabled'] = True
        result['native_scratch_cached'] = True
        return result
cl3.Core = EnabledCore
script = sys.argv.pop(1)
assert script in ('host/r12_probe.py', 'host/r12_units.py')
sys.argv.append('--worker')
runpy.run_path(script, run_name='__main__')
