"""Reuse independently authored canvas tests and add collection-specific checks."""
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
# The isolated test module uses this collection, without editing the original tests.
setattr(previous,'HERE',HERE)
setattr(previous,'OUT',HERE/'outputs')


class FreeCollection(previous.ArtCollection):
    def test_canvas_dependency_and_collection_numbers(self):
        self.assertEqual(previous.digest(REPO/self.manifest['canvas_engine']),self.manifest['canvas_engine_sha256'])
        self.assertEqual([e['collection_number'] for e in self.entries],list(range(11,21)))

    def test_no_reused_compositions_from_the_first_ten(self):
        oldout=HERE.parent/'greenland-ten/outputs'
        oldmanifest=json.loads((oldout/'manifest.json').read_text())
        def signature(d):
            return [(p['diag'],p['a'],p['b']) for p in d['pieces'] if p['kind']=='panel']
        old=[signature(json.loads((oldout/e['data']).read_text())) for e in oldmanifest['patterns']]
        for d in self.data:
            current=signature(d)
            for earlier in old:
                self.assertGreater(sum(a!=b for a,b in zip(current,earlier)),100)


if __name__=='__main__':
    unittest.main()
