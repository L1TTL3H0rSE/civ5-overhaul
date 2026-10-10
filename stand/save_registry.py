"""Read the explicit activated-mod/DLC lists from a copied CIV5 v8 header."""
import struct
import uuid
from pathlib import Path


def registry(path):
    data=Path(path).read_bytes(); at=0
    def take(size):
        nonlocal at
        if size<0 or size>len(data)-at: raise ValueError('truncated save header')
        value=data[at:at+size]; at+=size; return value
    def integer(): return struct.unpack('<I',take(4))[0]
    def string():
        size=integer()
        if size>4096: raise ValueError('save header string exceeds 4096 bytes')
        value=take(size).decode('utf-8')
        if '\0' in value: raise ValueError('NUL in save header string')
        return value
    def count():
        value=integer()
        if value>=256: raise ValueError('too many save header entries')
        return value
    if take(4)!=b'CIV5' or integer()!=8: raise ValueError('registry extraction requires a CIV5 v8 save')
    string();string();integer();take(1)
    for _ in range(7): string()
    dlc=[]
    for _ in range(count()):
        identity=str(uuid.UUID(bytes_le=take(16))); enabled=integer(); string()
        if enabled not in (0,1): raise ValueError('invalid DLC enabled flag')
        if enabled: dlc.append(identity)
    mods=[]
    for _ in range(count()):
        identity=str(uuid.UUID(string())); version=integer(); name=string()
        if not version or not name: raise ValueError('invalid mod version/name')
        mods.append(dict(id=identity,version=version,name=name))
    if len(set(dlc))!=len(dlc) or len({m['id'] for m in mods})!=len(mods): raise ValueError('duplicate registry GUID')
    return dict(version=1,mods=sorted(mods,key=lambda m:m['id']),dlc=sorted(dlc))
