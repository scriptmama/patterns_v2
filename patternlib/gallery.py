"""The curated series to choose from: the 75% design (the default), accepted Study 04 and
the 30 exploration studies.

Everything is loaded from committed records. Each exploration manifest is pinned
here, and each study file must match the hash its manifest records.
"""
import json
from dataclasses import dataclass
from functools import lru_cache
from typing import Tuple

from .compose import apply_assignments
from .io import REPO_ROOT, SourceChanged, canonical_json_bytes, read_pinned_json, sha256_bytes
from .model import PERIMETER_SHA256, Piece, load_module1

ACCEPTED_STATUS = 'Accepted working design (Dario). Not NSF colour approval. Not for production.'
EXPLORATION_STATUS = 'Art exploration on the accepted geometry. Not an accepted design.'

COLLECTIONS = (
    ('greenland-ten', 'Greenland', 'ef577b415c20e9dfe57817a0d6241688744a77b05e720d67346d99f6eef02696'),
    ('free-ten', 'Free form', 'b73e48084180e6c6366c55a0bf8085897b60a36b0113c18ef1fcb4be7922ecbc'),
    ('feininger-ten', 'Feininger', 'ececd2692254779e78b10c512c8db0fa0c226a54c00eab5181b07cb3bc2e7195'),
)


@dataclass(frozen=True)
class Entry:
    id: str
    title: str
    collection: str
    description: str
    status: str
    accepted: bool
    source: str
    pieces: Tuple[Piece, ...]


def _title(text):
    return text.title() if text.isupper() else text


@lru_cache(maxsize=1)
def entries():
    from . import design75
    base = load_module1()
    items = [Entry('design-75', design75.NAME, 'Default', design75.DESCRIPTION, design75.STATUS, False,
                   'patternlib/design75.py', design75.pieces(1)),
             Entry('study-04', 'Study 04 (accepted)', 'Accepted',
                   'The accepted roofscape: warm masses behind unequal deep blue silhouettes, '
                   'pale accents in the upper courses, one continuous field around the module.',
                   ACCEPTED_STATUS, True, 'reference/module1/perimeter_pieces.json', base.pieces)]
    for folder, label, manifest_sha in COLLECTIONS:
        manifest = read_pinned_json(f'explorations/{folder}/outputs/manifest.json', manifest_sha)
        if manifest['source_sha256'] != PERIMETER_SHA256:
            raise SourceChanged(f'{folder}: built on a different perimeter record')
        for e in manifest['patterns']:
            rel = f'explorations/{folder}/outputs/{e["data"]}'
            data = canonical_json_bytes((REPO_ROOT / rel).read_bytes())
            if sha256_bytes(data) != e['data_sha256']:
                raise SourceChanged(f'{rel}: does not match its manifest')
            record = json.loads(data.decode('utf-8'))
            assignments = {r['code']: (r['diag'], r['a'], r['b'])
                           for r in record['pieces'] if r['kind'] != 'opening'}
            number = e.get('collection_number', e['number'])
            items.append(Entry(f'{folder}-{number:02d}', f'{number:02d} {_title(e["title"])}', label,
                               e['description'], EXPLORATION_STATUS, False, rel, apply_assignments(assignments)))
    return tuple(items)


def get(entry_id):
    for e in entries():
        if e.id == entry_id:
            return e
    raise KeyError(entry_id)
