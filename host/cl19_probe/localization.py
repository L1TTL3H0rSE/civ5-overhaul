"""Compare native String and installed Locale paths on unchanged private text DB."""
import argparse
import ctypes as c
import json
import os
import sys
from common import ROOT,WORK,BUNDLE,cl3,configure,loaded_gamecore
sys.path.insert(0,str(ROOT/'host/cl10_probe'))
from pregame import Probe


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--name',required=True)
    args=parser.parse_args();configure();os.environ['CIV5_CL12_READ_LAB']='1';cl3.WORK=WORK/'inputs'
    out=WORK/args.name;out.mkdir();save=WORK/'inputs'/cl3.SAVE
    mods=out/'mods.json';cl3.write(mods,cl3.registry(save))
    vectors=ROOT/'stand/evidence/cl12-localization-vectors.json'
    report=dict(status='RUNNING',input=cl3.info(save),vectors=cl3.info(vectors),rows=[])
    core=Probe(BUNDLE.resolve(),out)
    try:
        core.open(out/'core',save,mods)
        native=loaded_gamecore()
        cl3.signature(native,'Civ5CL12StringProbe',c.c_char_p,[c.c_char_p,c.c_char_p])
        for vector in cl3.read(vectors)['vectors']:
            key=vector['input']['key'];argument=vector['input']['argument'];expected=vector['expected']['result']
            value=native.Civ5CL12StringProbe(key.encode(),argument.encode()).decode()
            locale=core.execute('return Locale.ConvertTextKey('+json.dumps(key)+','+json.dumps(argument)+')',1)[0]
            report['rows'].append(dict(id=vector['id'],native_string=value,locale=locale,expected=expected))
            assert value==locale==expected,vector['id']
        report['status']='PASS'
    except Exception as error:report.update(status='FAIL',error=str(error));raise
    finally:
        core.close();assert cl3.info(save)==report['input'];cl3.write(out/'run.json',report)


if __name__=='__main__':main()
