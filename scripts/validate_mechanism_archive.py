"""Validate committed raw-text archive and exact multireference source hashes."""
from pathlib import Path
import json,zipfile,hashlib
R=Path(__file__).resolve().parents[1]/'results/mechanism'
manifest=json.loads((R/'archive_manifest.json').read_text())
with zipfile.ZipFile(R/'raw_text_inputs.zip') as z:
    assert set(z.namelist())=={x['member'] for x in manifest}
    for x in manifest:
        b=z.read(x['member'])
        assert len(b)==x['bytes'] and hashlib.sha256(b).hexdigest()==x['sha256'],x['member']
hashes={x['sha256'] for x in manifest}
sources=json.loads((R/'extracted/source_manifest.json').read_text())
assert len(sources)==15
assert all(x['sha256'] in hashes for x in sources)
assert sum(x['member'].startswith('scan/') and x['member'].endswith('.out') for x in manifest)==42
assert sum(x['member'].startswith('nh23_soc/') for x in manifest)==9
print(f'PASS: {len(manifest)} raw members and all 15 multireference extraction sources match SHA256')
