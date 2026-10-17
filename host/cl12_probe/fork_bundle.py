"""Isolate an iterative core-only build while the final gamecore link waits."""
import argparse
from common import ROOT,WORK,BUNDLE,cl3,configure,copy,disk_wait


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--name',required=True)
    args=parser.parse_args();configure();assert args.name.replace('-','').isalnum()
    target=(ROOT/'host/out'/args.name).resolve();assert not target.exists();target.mkdir()
    rows=[]
    for path in BUNDLE.resolve().iterdir():
        if path.is_file():copy(path,target/path.name,rows)
    old=str(BUNDLE.resolve());new=str(target)
    recipe=cl3.read(target/'build.json')
    for row in recipe['commands']:row['argv']=[arg.replace(old,new) for arg in row['argv']]
    cl3.write(target/'build.json',recipe)
    for path in target.glob('*.rsp'):path.write_text(path.read_text().replace(old,new))
    cl3.write(WORK/(args.name+'-fork.json'),dict(status='PASS',copies=rows))


if __name__=='__main__':main()
