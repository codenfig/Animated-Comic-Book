"""Join the HD movie chunks and verify the original full-video SHA256."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parent
PARTS=ROOT/'hd_parts'
manifest=json.loads((PARTS/'manifest.json').read_text())
destination=ROOT/manifest['filename']
temporary=destination.with_suffix('.mp4.tmp')
digest=hashlib.sha256();size=0
with temporary.open('wb') as out:
    for entry in manifest['parts']:
        data=(PARTS/entry['name']).read_bytes()
        if len(data)!=entry['size'] or hashlib.sha256(data).hexdigest()!=entry['sha256']:
            raise RuntimeError(f"Part integrity check failed: {entry['name']}")
        out.write(data);digest.update(data);size+=len(data)
if size!=manifest['size'] or digest.hexdigest()!=manifest['sha256']:
    raise RuntimeError('Full video integrity check failed.')
temporary.replace(destination)
print(f'Verified and assembled {destination.name} ({size:,} bytes).')
