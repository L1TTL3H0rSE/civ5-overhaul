"""Phase gates around the unchanged copied client's child processes."""
import os
from pathlib import Path
import subprocess
import sys

if os.environ.get('CIV5_CL13_CLIENT_RUN')=='1':
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    from common import STORAGE, gate
    original_popen=subprocess.Popen
    class AdmittedPopen(original_popen):
        def __init__(self,args,*positional,**options):
            if isinstance(args,(list,tuple)):
                name=Path(args[0]).name.lower()
                if name in ('client.exe','clang-cl.exe','lld-link.exe','fxc.exe'):
                    if name=='client.exe':
                        assert STORAGE in Path(args[0]).resolve().parents
                    # Decision 113: native start 4096, compiler/linker 6144, shader compilation 1024.
                    gate('unchanged client child '+name,{'client.exe':4096,'fxc.exe':1024}.get(name,6144))
            super().__init__(args,*positional,**options)
    subprocess.Popen=AdmittedPopen
