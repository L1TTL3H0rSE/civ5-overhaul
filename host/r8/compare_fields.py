"""Exact byte comparison of R8 source-tagged serialized fields and real cache blobs."""
import argparse,collections,hashlib,itertools,json,struct
from pathlib import Path

def digest(b):return hashlib.sha256(b).hexdigest()
def compare(a,b):
    result=[]
    for key in a.keys()|b.keys():
        left,right=a.get(key),b.get(key)
        if left and right and left['data']==right['data']:continue
        row=dict(field=key)
        for side,value in [('left',left),('right',right)]:
            row[side]=None if value is None else {k:v for k,v in value.items() if k!='data'}
            if value is not None:
                data=value['data'];row[side]['prefix_hex']=data[:32].hex()
                if len(data) in (1,4,8):
                    row[side]['integer_le']=int.from_bytes(data,'little',signed=True)
                    row[side]['unsigned_le']=int.from_bytes(data,'little',signed=False)
        if left and right:
            first=next((i for i,(x,y) in enumerate(zip(left['data'],right['data'])) if x!=y),min(len(left['data']),len(right['data'])))
            row['first_byte']=first
        result.append(row)
    return sorted(result,key=lambda row:(row['field'][0],min(x['start'] for x in (row['left'],row['right']) if x),min(x['bytes'] for x in (row['left'],row['right']) if x),row['field']))

def main():
    p=argparse.ArgumentParser();p.add_argument('left');p.add_argument('left_checkpoint');p.add_argument('right');p.add_argument('right_checkpoint');p.add_argument('output');a=p.parse_args()
    def stream(directory,checkpoint):
        d=Path(directory);raw=(d/f'state_{checkpoint}.bin').read_bytes();cache=(d/f'r8_{checkpoint}.bin').read_bytes()
        snapshot=d/f'snap_{checkpoint}.json'
        if snapshot.exists():assert json.loads(snapshot.read_text(encoding='utf-8'))['state_hash']['bytes']==len(raw)
        def entries():
            counts=collections.Counter()
            with (d/f'r8_{checkpoint}.tsv').open() as f:
                for line in f:
                    kind,start,end,name=line.rstrip('\n').split('\t');start,end=int(start),int(end)
                    counts[(kind,name)]+=1;key=f'{kind}:{name}#{counts[(kind,name)]}'
                    data=(raw if kind=='S' else cache)[start:end]
                    assert len(data)==end-start
                    yield key,dict(start=start,end=end,bytes=len(data),data=data)
        return raw,entries()
    raw_l,l=stream(a.left,a.left_checkpoint);raw_r,r=stream(a.right,a.right_checkpoint)
    rows=[];count=0
    for left,right in itertools.zip_longest(l,r):
        assert left is not None and right is not None and left[0]==right[0],('field order mismatch',count,None if left is None else left[0],None if right is None else right[0])
        count+=1
        if left[1]['data']==right[1]['data']:continue
        for entry in (left,right):entry[1]['sha256']=digest(entry[1]['data'])
        rows.extend(compare(dict([left]),dict([right])))
    first=next((i for i,(x,y) in enumerate(zip(raw_l,raw_r)) if x!=y),min(len(raw_l),len(raw_r)) if len(raw_l)!=len(raw_r) else None)
    first_fields=[row for row in rows if row['field'].startswith('S:') and row['left'] and first is not None and row['left']['start']<=first<row['left']['end']]
    first_fields.sort(key=lambda row:row['left']['bytes'])
    report=dict(left=dict(directory=a.left,checkpoint=a.left_checkpoint,raw_bytes=len(raw_l),raw_sha256=digest(raw_l)),right=dict(directory=a.right,checkpoint=a.right_checkpoint,raw_bytes=len(raw_r),raw_sha256=digest(raw_r)),status='PASS' if not rows and raw_l==raw_r else 'FAIL',alignment='identical ordered field keys',first_raw_byte=first,first_serialized_fields=first_fields[:4],field_count=dict(left=count,right=count),differences=rows)
    Path(a.output).write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='differences'},indent=2));print('different fields/caches',len(rows))

assert compare({'x':dict(start=0,end=1,bytes=1,sha256=digest(b'a'),data=b'a')},{'x':dict(start=0,end=1,bytes=1,sha256=digest(b'a'),data=b'a')})==[]
assert compare({'x':dict(start=0,end=1,bytes=1,sha256=digest(b'a'),data=b'a')},{'x':dict(start=0,end=1,bytes=1,sha256=digest(b'b'),data=b'b')})[0]['first_byte']==0
if __name__=='__main__':main()
