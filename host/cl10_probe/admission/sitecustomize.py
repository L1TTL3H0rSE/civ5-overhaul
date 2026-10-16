"""Additional CL10 admission around unchanged Python client launchers."""
import os
from pathlib import Path
import subprocess
import sys

if os.environ.get('CIV5_CL10_CLIENT_RUN')=='1':
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    from common import ROOT,STORAGE,gate
    original_popen=subprocess.Popen
    class AdmittedPopen(original_popen):
        def __init__(self,args,*positional,**options):
            if isinstance(args,(list,tuple)) and Path(args[0]).name.lower()=='client.exe':
                executable=Path(args[0]).resolve()
                assert executable==ROOT.joinpath('client/out/client.exe').resolve()
                gate('unchanged client load '+(' '.join(map(str,args[1:3]))))
                if '--m2' not in args:
                    # Native M1's existing path guard requires physical client/out
                    # beneath cwd. The Python driver reads the same files via the junction.
                    runtime=STORAGE/'client-runtime'
                    assert runtime.joinpath('client/out').resolve()==executable.parent
                    options['cwd']=runtime
            super().__init__(args,*positional,**options)
    subprocess.Popen=AdmittedPopen
