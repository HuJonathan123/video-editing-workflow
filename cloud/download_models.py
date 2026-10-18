"""Download public model assets and verify them against the migration manifest."""
import hashlib
import json
from pathlib import Path
import urllib.request

root = Path(__file__).resolve().parents[1]
for item in json.loads((root / 'cloud/models.json').read_text()):
    path = root / 'automation/models' / item['name']
    def sha(file):
        with file.open('rb') as stream:
            return hashlib.file_digest(stream, 'sha256').hexdigest()
    if path.exists() and sha(path) == item['sha256']:
        continue
    temporary = path.with_suffix(path.suffix + '.download')
    with urllib.request.urlopen(item['url'], timeout=180) as response, temporary.open('wb') as output:
        while chunk := response.read(1024 * 1024):
            output.write(chunk)
    if sha(temporary) != item['sha256']:
        temporary.unlink()
        raise RuntimeError(f'Model checksum mismatch: {item["name"]}')
    temporary.replace(path)
    print(f'Verified {item["name"]}', flush=True)
