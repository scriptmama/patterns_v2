"""Read-back verification of studies 21-30, reusing the preserved canvas tests."""
from pathlib import Path
import importlib.util
import json
import unittest

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[1]
spec=importlib.util.spec_from_file_location('preserved_canvas_tests',HERE.parent/'greenland-ten/test_art.py')
if spec is None or spec.loader is None:
    raise RuntimeError('Missing original art canvas tests')
previous=importlib.util.module_from_spec(spec)
spec.loader.exec_module(previous)
setattr(previous,'HERE',HERE)
setattr(previous,'OUT',HERE/'outputs')


class PrismaticCollection(previous.ArtCollection):
    def test_canvas_dependency_and_collection_numbers(self):
        self.assertEqual(previous.digest(REPO/self.manifest['canvas_engine']),self.manifest['canvas_engine_sha256'])
        self.assertEqual([e['collection_number'] for e in self.entries],list(range(21,31)))

    def test_no_reused_compositions_from_previous_twenty(self):
        def signature(d):
            return [(p['diag'],p['a'],p['b']) for p in d['pieces'] if p['kind']=='panel']
        earlier=[]
        for collection in ('greenland-ten','free-ten'):
            oldout=HERE.parent/collection/'outputs'
            manifest=json.loads((oldout/'manifest.json').read_text())
            earlier.extend(signature(json.loads((oldout/e['data']).read_text())) for e in manifest['patterns'])
        self.assertEqual(len(earlier),20)
        for d in self.data:
            current=signature(d)
            for old in earlier:
                self.assertGreater(sum(a!=b for a,b in zip(current,old)),100)


if __name__=='__main__':
    unittest.main()
