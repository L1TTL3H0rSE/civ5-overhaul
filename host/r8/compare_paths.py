"""Compare original JSON bytes for all nine PATHS, and every raw state component."""
import argparse,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).absolute().parents[2];sys.path.insert(0,str(ROOT/'stand'))
import pins,snapdiff
decoder=json.JSONDecoder()
def field_bytes(text,path):
    start=0
    def space(at):
        while at<len(text) and text[at].isspace():at+=1
        return at
    for part in path.split('.'):
        start=space(start);assert text[start]=='{',path;at=start+1
        while True:
            at=space(at)
            if text[at]=='}':raise KeyError(path)
            key,end=decoder.raw_decode(text,at);at=space(end);assert text[at]==':';at=space(at+1)
            _,end=decoder.raw_decode(text,at)
            if key==part:
                start=at;break
            at=space(end)
            if text[at]=='}':raise KeyError(path)
            assert text[at]==',';at+=1
    return text[start:end].encode('utf-8')

def compare(left,right):
    ltext,rtext=left.read_bytes().decode('utf-8'),right.read_bytes().decode('utf-8')
    l,r=json.loads(ltext),json.loads(rtext);rows=[]
    for path in pins.PATHS:
        lv,rv=field_bytes(ltext,path),field_bytes(rtext,path)
        assert snapdiff.get_path(l,path) is not None and snapdiff.get_path(r,path) is not None
        diff=snapdiff.first_diff(snapdiff.get_path(l,path),snapdiff.get_path(r,path),path)
        rows.append(dict(path=path,byte_equal=lv==rv,left_sha256=hashlib.sha256(lv).hexdigest(),right_sha256=hashlib.sha256(rv).hexdigest(),first_difference=None if not diff else snapdiff.describe(diff)))
    raw={key:dict(left=l[key],right=r[key],equal=l[key]==r[key]) for key in ('state_hash','volatile')}
    raw_present=l['state_hash'] is not None and r['state_hash'] is not None and all(k in l['volatile'] and k in r['volatile'] for k in ('state_hash_game','state_hash_players','state_hash_teams'))
    return dict(left=str(left),right=str(right),paths=rows,paths_status='PASS' if all(x['byte_equal'] for x in rows) else 'FAIL',raw_status=('PASS' if all(x['equal'] for x in raw.values()) else 'FAIL') if raw_present else 'NOT RUN',raw=raw)

def main():
    p=argparse.ArgumentParser();p.add_argument('left');p.add_argument('right');p.add_argument('output');a=p.parse_args()
    rows=[]
    for turn in range(100,106):rows.append(dict(turn=turn,**compare(Path(a.left)/f'snap_turn_{turn}.json',Path(a.right)/f'snap_turn_{turn}.json')))
    raw_status='FAIL' if any(r['raw_status']=='FAIL' for r in rows) else 'PASS' if all(r['raw_status']=='PASS' for r in rows) else 'NOT RUN'
    report=dict(paths_status='PASS' if all(r['paths_status']=='PASS' for r in rows) else 'FAIL',raw_status=raw_status,checkpoints=rows)
    Path(a.output).write_text(json.dumps(report,indent=2)+'\n');print(report['paths_status'],report['raw_status'])

assert field_bytes('{"a":0,"b":{"x": [1, 2]}}','b.x')==b'[1, 2]'
assert field_bytes('{"a":"x\\\"y", "b":{"x":false}}','b.x')==b'false'
assert field_bytes('{"x":1}','x')!=field_bytes('{"x":1.0}','x')
if __name__=='__main__':main()
