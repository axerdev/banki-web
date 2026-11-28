"""A PDF.js telepítése helyi kiszolgáláshoz. Nincs CDN-kérés a látogató böngészőjéből."""
import base64
import sys
if hasattr(sys.stdout,'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')
import hashlib
import io
import json
import tarfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VERSION = '6.5.438'
DEST = ROOT / 'static' / 'vendor' / 'pdfjs'

def download(url, maximum):
    with urllib.request.urlopen(url,timeout=60) as response:
        data = response.read(maximum+1)
    if len(data)>maximum:
        raise RuntimeError('A letöltés túllépte a megengedett méretet.')
    return data

def main():
    if (DEST/'VERSION').exists() and (DEST/'VERSION').read_text().strip()==VERSION and (DEST/'build/pdf.worker.mjs').exists():
        print('PDF.js már telepítve.'); return
    metadata=json.loads(download(f'https://registry.npmjs.org/pdfjs-dist/{VERSION}',2_000_000))
    data=download(f'https://registry.npmjs.org/pdfjs-dist/-/pdfjs-dist-{VERSION}.tgz',40_000_000)
    integrity='sha512-'+base64.b64encode(hashlib.sha512(data).digest()).decode()
    if integrity != metadata['dist']['integrity']:
        raise RuntimeError('A PDF.js csomag ellenőrzőösszege hibás.')
    with tarfile.open(fileobj=io.BytesIO(data),mode='r:gz') as archive:
        for member in archive.getmembers():
            if not member.isfile() or not member.name.startswith('package/'): continue
            relative=Path(member.name.removeprefix('package/'))
            if relative.is_absolute() or '..' in relative.parts: raise RuntimeError('Érvénytelen csomagútvonal.')
            if not (relative.parts[0] in {'build','cmaps','standard_fonts','wasm'} or str(relative)=='LICENSE'): continue
            if member.size>20_000_000: raise RuntimeError('Túl nagy csomagelem.')
            target=DEST/relative
            target.parent.mkdir(parents=True,exist_ok=True)
            with archive.extractfile(member) as source: target.write_bytes(source.read())
    (DEST/'VERSION').write_text(VERSION,encoding='utf-8')
    print('PDF.js telepítve és ellenőrizve.')

if __name__=='__main__': main()
