import json, hashlib
from updater import ROOT,verify,VERSION
if __name__=='__main__':
    files={}
    for name in (ROOT/'package.txt').read_text('utf8').splitlines():
        p=ROOT/name
        if not p.is_file() or p.is_symlink() or not p.resolve().is_relative_to(ROOT):
            raise ValueError(name)
        files[name]=hashlib.sha256(p.read_bytes()).hexdigest()
    (ROOT/'manifest.json').write_text(json.dumps(dict(version=VERSION,files=files),indent=2),encoding='utf8')
    print(len(verify(ROOT)),'Dateien geprüft')
