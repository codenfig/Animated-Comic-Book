"""Reconstruct the exact verified 720p MP4 from all Git-friendly binary parts."""
import hashlib,json,os
from pathlib import Path
here=Path(__file__).resolve().parent
manifest=json.loads((here/'manifest.json').read_text())
out=here.parent/manifest['filename'];tmp=out.with_suffix('.tmp.mp4')
sha=hashlib.sha256();size=0
try:
    with tmp.open('wb') as f:
        for item in manifest['parts']:
            data=(here/item['file']).read_bytes()
            if len(data)!=item['size'] or hashlib.sha256(data).hexdigest()!=item['sha256']:
                raise RuntimeError(f"Missing or corrupt part: {item['file']}")
            f.write(data);sha.update(data);size+=len(data)
    if size!=manifest['size'] or sha.hexdigest()!=manifest['sha256']:
        raise RuntimeError('Reconstructed data failed master verification')
    tmp.replace(out);print(f'Verified full-length 720p video: {out}')
finally:
    if tmp.exists():tmp.unlink()
