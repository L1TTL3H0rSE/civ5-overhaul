"""CL11 admission around the unchanged copied client launchers and compilers."""
import os
from pathlib import Path
import subprocess
import sys

if os.environ.get('CIV5_CL11_CLIENT_RUN')=='1':
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    from common import STORAGE,gate
    original_popen=subprocess.Popen
    class AdmittedPopen(original_popen):
        def __init__(self,args,*positional,**options):
            if isinstance(args,(list,tuple)):
                name=Path(args[0]).name.lower()
                if name in ('client.exe','clang-cl.exe','lld-link.exe','fxc.exe'):
                    if name=='client.exe':
                        assert Path(args[0]).resolve()==STORAGE/'client-runtime/client/out/client.exe'
                    gate('unchanged client child '+name)
            super().__init__(args,*positional,**options)
    subprocess.Popen=AdmittedPopen
