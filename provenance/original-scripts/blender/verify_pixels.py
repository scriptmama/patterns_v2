"""Verify all front colours in Blender's flat proof images against the source palette."""
from pathlib import Path
import json
import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parent
projection=json.loads((ROOT/'proof_projections.json').read_text())
checks=[]
for face,view in projection.items():
    image=np.asarray(Image.open(ROOT/view['image']).convert('RGB'))
    for p in view['samples']:
        h=p['hex'].lstrip('#')
        expected=np.array([int(h[i:i+2],16) for i in (0,2,4)])
        actual=image[p['py'],p['px']].astype(int)
        delta=int(np.max(abs(actual-expected)))
        assert delta==0,(face,p['code'],p['colour'],expected,actual)
        checks.append({'face':face,'code':p['code'],'colour':p['colour'],
                       'expected':expected.tolist(),'actual':actual.tolist(),'max_channel_delta':delta})
assert len(checks)==756
result={'front_samples_checked':len(checks),'all_exact_matches':True,
        'max_channel_delta':max(c['max_channel_delta'] for c in checks),'samples':checks,
        'scope':'Flat emission proof pass; presentation lighting naturally changes apparent colour.'}
(ROOT/'pixel_colour_verification.json').write_text(json.dumps(result,indent=2))
print(json.dumps({k:v for k,v in result.items() if k!='samples'},indent=2))
