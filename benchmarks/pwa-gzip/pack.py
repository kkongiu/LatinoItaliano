"""Pack a locally supplied SQLite test fixture. Never commit packed data."""
import argparse, gzip, hashlib, json
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('source',type=Path);p.add_argument('out',type=Path)
p.add_argument('--block-kib',type=int, choices=[128,512,2048],required=True)
p.add_argument('--raw',action='store_true')
a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
sha=lambda b:hashlib.sha256(b).hexdigest()
size=a.block_kib*1024; transport=2**21; rows=[]; packed=0
with a.source.open('rb') as src,(a.out/'packed.bin').open('wb') as dst:
    while data:=src.read(size):
        encoded=gzip.compress(data,compresslevel=6,mtime=0)
        codec='gzip' if not a.raw and len(encoded)<len(data) else 'raw'
        if codec=='raw': encoded=data
        rows.append(dict(start=packed,length=len(encoded),bytes=len(data),codec=codec,sha=sha(data)))
        dst.write(encoded);packed+=len(encoded)
with (a.out/'packed.bin').open('rb') as f:
    hashes=[sha(b) for b in iter(lambda:f.read(transport),b'')]
m=dict(bytes=a.source.stat().st_size,blockBytes=size,rows=rows,packed=dict(bytes=packed,chunkBytes=transport,hashes=hashes))
(a.out/'manifest.json').write_text(json.dumps(m,separators=(',',':')))
print(json.dumps(dict(raw=m['bytes'],packed=packed,manifest=(a.out/'manifest.json').stat().st_size,blocks=len(rows))))
