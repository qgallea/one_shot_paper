"""Download the official portable Tectonic executable into this project only."""
import hashlib
import io
import json
from pathlib import Path
import urllib.request
import zipfile

root=Path(__file__).resolve().parents[1]
api='https://api.github.com/repos/tectonic-typesetting/tectonic/releases/tags/tectonic%400.17.0'
release=json.loads(urllib.request.urlopen(urllib.request.Request(api,headers={'User-Agent':'LA-research-paper'}),timeout=60).read())
asset=next(a for a in release['assets'] if a['name'].endswith('x86_64-pc-windows-msvc.zip'))
payload=urllib.request.urlopen(asset['browser_download_url'],timeout=120).read()
digest=hashlib.sha256(payload).hexdigest()
if asset.get('digest'):
    assert asset['digest']=='sha256:'+digest
with zipfile.ZipFile(io.BytesIO(payload)) as z:
    name=next(n for n in z.namelist() if n.endswith('tectonic.exe'))
    (root/'tools'/'tectonic.exe').write_bytes(z.read(name))
(root/'tools'/'tectonic_source.json').write_text(json.dumps({'url':asset['browser_download_url'],'sha256':digest,'version':'0.17.0'},indent=2))
print('Installed portable Tectonic 0.17.0 in project/tools')
