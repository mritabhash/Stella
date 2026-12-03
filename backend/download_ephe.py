"""Fetch public upstream data once; record exact revision and content hashes."""
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen

root = Path(__file__).parent / 'ephe'
root.mkdir(exist_ok=True)
commit = json.load(urlopen('https://api.github.com/repos/aloistr/swisseph/commits/master'))['sha']
files = []
for name in ['sepl_18.se1', 'semo_18.se1']:
    url = f'https://raw.githubusercontent.com/aloistr/swisseph/{commit}/ephe/{name}'
    data = urlopen(url).read()
    (root / name).write_bytes(data)
    files.append(dict(file=name, url=url, sha256=hashlib.sha256(data).hexdigest()))
(root / 'manifest.json').write_text(json.dumps(dict(commit=commit, files=files), indent=2))
(root / 'LICENSE').write_bytes(urlopen(f'https://raw.githubusercontent.com/aloistr/swisseph/{commit}/LICENSE').read())
print('Downloaded and fingerprinted Sun/Moon ephemerides:', commit)
