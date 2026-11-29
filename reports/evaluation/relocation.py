"""Read-only path migration and whole-tree integrity checks; no fitting or network."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = Path(__file__).with_name('Relocation_Manifest.json')


def current_path(historical_name):
    """Resolve recorded repository paths without rewriting historical receipts."""
    name = str(historical_name).replace('\\', '/')
    if name == 'technical_evaluation' or name.startswith('technical_evaluation/'):
        name = 'reports/evaluation' + name[len('technical_evaluation'):]
    return ROOT / name


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def verify():
    manifest = json.loads(MANIFEST.read_text(encoding='utf8'))
    assert manifest['source_commit'] == 'ced6bafc5beceb965780fccf94b43fccab7394c7'
    for record in manifest['files']:
        path = ROOT / record['new_path']
        assert path.is_file(), record['new_path']
        assert sha(path) == record['after_sha256'], record['new_path']
        if record['old_path'].startswith('technical_evaluation/') and path.suffix in {'.json', '.csv', '.png', '.txt'}:
            assert record['before_sha256'] == record['after_sha256'], record['new_path']
    for record in manifest['added_verification_sources']:
        assert sha(ROOT / record['path']) == record['sha256'], record['path']
    assert not (ROOT / 'technical_evaluation').exists()
    return {'status': 'PASS', 'files_checked': len(manifest['files']),
            'files_relocated': manifest['relocated_files'], 'historical_receipts_unchanged': True}


if __name__ == '__main__':
    print(json.dumps(verify(), indent=2))
