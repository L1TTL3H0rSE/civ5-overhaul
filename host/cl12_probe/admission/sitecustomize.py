"""Phase gates around the unchanged copied client's child processes."""
import os
from pathlib import Path
import subprocess
import sys

if os.environ.get('CIV5_CL12_CLIENT_RUN')=='1':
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
                    gate('unchanged client child '+name,4096 if name=='client.exe' else 6144)
            super().__init__(args,*positional,**options)
    subprocess.Popen=AdmittedPopen
