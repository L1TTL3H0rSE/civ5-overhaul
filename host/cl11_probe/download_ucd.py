"""Download official UCD files and record URL/hash in status BEFORE any parsing."""
import hashlib
import json
from urllib.request import urlopen
from common import STORAGE, STATUS, WORK, cl3, configure, disk_wait

VERSIONS = ('5.0.0','5.1.0','5.2.0','6.0.0','6.1.0','6.2.0','6.3.0','7.0.0','8.0.0','11.0.0')
FILES = ('UnicodeData.txt','SpecialCasing.txt','DerivedCoreProperties.txt','PropList.txt','auxiliary/WordBreakProperty.txt')


def main():
    configure(); disk_wait('CL11 official UCD downloads', WORK/'disk-gates.jsonl')
    directory = STORAGE/'ucd'
    manifest = []
    for version in VERSIONS:
        for name in FILES:
            url = 'https://www.unicode.org/Public/'+version+'/ucd/'+name
            target = directory/version/name
            assert not target.exists()
            with urlopen(url, timeout=60) as response:
                assert response.url.startswith('https://www.unicode.org/Public/'), response.url
                data = response.read()
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            row = dict(url=url,sha256=hashlib.sha256(data).hexdigest(),bytes=len(data),path=str(target))
            with STATUS.open('a',encoding='utf8') as stream:
                stream.write(f"- {url} SHA-256 `{row['sha256']}`; {len(data)} bytes; `{target}`. Recorded before parsing.\n")
            manifest.append(row)
            cl3.write(directory/'downloads.json',manifest)
            print('RECORDED',version,name,row['sha256'],flush=True)


if __name__ == '__main__': main()
