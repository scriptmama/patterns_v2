"""Verify frozen repository inputs/reference artifacts without NAS or credentials."""
from pathlib import Path
from collections import Counter
import hashlib
import json
import re
from PIL import Image

from runtime_safety import require_assertions_enabled

require_assertions_enabled()

REPO = Path(__file__).resolve().parents[1]

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def verify():
    imported = json.loads((REPO/'provenance/import_manifest.json').read_text())
    assert len(imported['files']) == imported['file_count']
    seen = set()
    for record in imported['files']:
        path = REPO/record['path']
        assert path.is_relative_to(REPO) if hasattr(path, 'is_relative_to') else str(path).startswith(str(REPO))
        assert record['path'] not in seen
        seen.add(record['path'])
        assert path.is_file(), record['path']
        assert path.stat().st_size == record['bytes'], record['path']
        assert digest(path) == record['sha256'], record['path']
    source = REPO/'reference/module1/perimeter_pieces.json'
    data = json.loads(source.read_text())
    assert digest(source) == '5b8892f25915ea562d4ce1f1e1463e492d8eb6f483d2f75f678993c56095117a'
    assert data['units'] == 'inches' and data['order'] == ['S','E','N','W'] and data['reversed'] == []
    assert data['faces'] == {'S':1069.0,'E':624.75,'N':1069.0,'W':624.75}
    pieces = data['pieces']; counts = Counter(p['kind'] for p in pieces)
    assert counts == {'panel':334,'strip':51,'wedge':37,'opening':28}
    assert len({p['code'] for p in pieces}) == len(pieces) == 450
    model = json.loads((REPO/'inputs/geometry/accepted_model_pieces.json').read_text())
    physical = {p['code']:p for p in pieces if p['kind'] != 'opening'}
    assert len(model['pieces']) == len(physical) == 422
    for p in model['pieces']:
        target = physical[p['code']]
        for key in ('face','kind','code','x0','y0','x1','y1','fx0','fy0','fx1','fy1','poly'):
            assert p.get(key) == target.get(key), (p['code'],key)
    for p in pieces:
        if p['kind'] == 'opening':
            assert p['a'] is None and p['b'] is None and p['diag'] is None
        else:
            assert p['a'] in data['palette']
            if p['kind'] == 'panel':
                assert p['diag'] in ('slash','backslash') and p['b'] in data['palette']
            else:
                assert p['diag'] == 'solid' and p['b'] is None
    seams = json.loads((REPO/'reference/module1/verification.json').read_text())
    assert seams['corner_row_matches'] == len(seams['seam_checks']) == 16
    assert seams['corner_pixel_matches'] == len(seams['seam_pixel_checks']) == 80
    assert all(p['match'] and p['left_colour']==p['right_colour'] for p in seams['seam_checks'])
    assert all(p['match'] for p in seams['seam_pixel_checks'])
    fab = json.loads((REPO/'reference/module1/fabrication/fabrication_data.json').read_text())
    assert fab['source_sha256'] == digest(source)
    assert len(fab['types']) == 186 and len(fab['pieces']) == 422 and len(fab['openings']) == 28
    assert sum(t['quantity'] for t in fab['types']) == 422
    assert Counter(p['type_id'] for p in fab['pieces']) == Counter({t['type_id']:t['quantity'] for t in fab['types']})
    assert fab['rotation_credit'] is False and fab['mirror_credit'] is False
    assert fab['status'] == 'PRELIMINARY / NOT FOR PRODUCTION'
    folder = REPO/'reference/module1/blender'
    application = json.loads((folder/'application_verification.json').read_text())
    saved = json.loads((folder/'saved_blend_verification.json').read_text())
    assert digest(REPO/'inputs/blender/MODULE1_corrected.blend') == application['base_sha256']
    assert digest(source) == application['data_sha256']
    assert digest(folder/'MODULE1_ROOFSCAPE_04.blend') == saved['blend_sha256']
    projection = json.loads((folder/'proof_projections.json').read_text())
    samples = 0
    for face, record in projection.items():
        with Image.open(folder/record['image']) as im:
            for item in record['samples']:
                expected = tuple(int(item['hex'].lstrip('#')[i:i+2],16) for i in (0,2,4))
                pixel = im.getpixel((item['px'],item['py']))
                assert isinstance(pixel, tuple) and len(pixel) >= 3
                actual = pixel[:3]
                assert actual == expected, (face,item['code'],actual,expected)
                samples += 1
    assert samples == 756
    # Test all local links in the landing README; historical docs have their original layout.
    readme = (REPO/'README.md').read_text()
    for link in re.findall(r'\]\(([^)]+)\)',readme):
        if not link.startswith(('http:','https:','#')):
            assert (REPO/link.split('#',1)[0]).exists(), link
    return {'imported_files_hash_verified':len(seen),'physical_pieces':len(physical),
            'types':len(fab['types']),'openings_excluded':len(fab['openings']),
            'corner_row_checks':16,'corner_pixel_checks':80,'reference_rgb_samples':samples,
            'reference_blend_hash_verified':True,'credentials_required':False}

if __name__ == '__main__':
    print(json.dumps(verify(),indent=2))
