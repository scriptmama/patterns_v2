#!/usr/bin/env python3
"""Render neutral geometry previews of selected SuMR DXFs; never recolour source panels."""
from pathlib import Path
import hashlib, json, math, sys
import ezdxf
from PIL import Image, ImageDraw, ImageFont

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[1]
sys.path.insert(0,str(REPO/'scripts'))
from runtime_safety import validate_output_dir
ROOT=HERE/'selected'
OUT=HERE/'outputs'
FACES=('SOUTH','EAST','NORTH','WEST')
PAPER='#F8F7F2'
INK='#24343E'
COLOURS={'PANEL':'#D4DDE1','DUMMY':'#B8CED4','OPENING':'#25313A','ELEV_BOUNDARY':'#748894','0':'#748894'}
SCALE=1.55
PAD=80
TOP=94
BOTTOM=74


def main():
    manifest=json.loads((HERE/'manifest.json').read_text())
    entries=manifest['selected_files']
    if len(entries)!=16:raise RuntimeError('Incomplete intake')
    output=validate_output_dir(OUT,REPO)
    if output!=OUT or OUT.is_symlink() or (OUT.exists() and any(p.is_symlink() for p in OUT.rglob('*'))):
        raise RuntimeError('Refusing an output symlink or redirected path')
    output.mkdir(exist_ok=True)
    font=ImageFont.load_default(size=24)
    small=ImageFont.load_default(size=17)
    summary=[]
    for module in range(1,5):
        by_face={e['face']:e for e in entries if e['module']==module}
        if set(by_face)!=set(FACES):raise RuntimeError('Missing elevation')
        docs={}
        for face in FACES:
            item=by_face[face]
            path=HERE/item['selected']
            if hashlib.sha256(path.read_bytes()).hexdigest()!=item['sha256']:
                raise RuntimeError('Selected drawing checksum failed: '+str(path))
            d=ezdxf.readfile(path)
            active=[]
            for e in d.modelspace():
                if e.dxf.layer not in ('PANEL','DUMMY','OPENING'):continue
                pts=[(float(x),float(y)) for x,y,*_ in e.get_points()]
                active.append((e.dxf.layer,pts))
            widths=[x for kind,pts in active for x,y in pts]
            docs[face]=(active,round(max(widths)-min(widths),3))
        width=sum(v[1] for v in docs.values())
        # Roof wedges are treated as source polygons, not geometric pattern guides.
        im=Image.new('RGB',(math.ceil(width*SCALE)+2*PAD,math.ceil(232*SCALE)+TOP+BOTTOM),PAPER)
        draw=ImageDraw.Draw(im)
        draw.text((PAD,18),f'MODULE {module:02d} / UNFOLDED GEOMETRY / S  E  N  W',font=font,fill=INK)
        draw.text((PAD,51),'Selected DXF polygons, inches. Neutral readback only; no pattern or approval.',font=small,fill=INK)
        offset=0
        for face in FACES:
            active,w=docs[face]
            # Draw opaque pieces, then real openings last so the apertures remain legible.
            for kind,pts in sorted(active,key=lambda e:(e[0]=='OPENING',e[0]=='DUMMY')):
                poly=[(round(PAD+(offset+x)*SCALE),round(TOP+(232-y)*SCALE)) for x,y in pts]
                draw.polygon(poly,fill=COLOURS[kind],outline='#909FA8' if kind!='OPENING' else INK,width=1)
            x=round(PAD+offset*SCALE)
            draw.line([(x,TOP),(x,TOP+232*SCALE)],fill='#314752',width=3)
            draw.text((x,im.height-55),f'{face} / {w:g} in',font=small,fill=INK)
            offset+=w
        x=round(PAD+offset*SCALE)
        draw.line([(x,TOP),(x,TOP+232*SCALE)],fill='#314752',width=3)
        target=OUT/f'MODULE_{module:02d}_unfolded_geometry.png'
        im.save(target)
        with Image.open(target) as reopened:
            reopened.verify()
        summary.append({'module':module,'png':str(target.relative_to(HERE)),
                        'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),
                        'width_in':width,'faces_in':{k:v[1] for k,v in docs.items()},
                        'pixels':list(im.size)})
        print(target.name,'W',width,'px',im.size)
    (OUT/'preview_manifest.json').write_text(json.dumps({'status':'GEOMETRY PREVIEW ONLY','images':summary},indent=2)+'\n')

if __name__=='__main__':main()
