#!/usr/bin/env python3
"""Ten unrestricted compositions, using the preserved Greenland-ten canvas engine.
Run: python explorations/free-ten/generate.py. No Blender or fabrication outputs.
"""
from pathlib import Path
import importlib.util
import json
import math
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

if not __debug__:
    raise SystemExit('Refusing optimized Python: verification must remain enabled.')
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
ENGINE = REPO/'explorations/greenland-ten/generate.py'
spec = importlib.util.spec_from_file_location('preserved_art_canvas',ENGINE)
if spec is None or spec.loader is None:
    raise RuntimeError('Cannot import preserved canvas engine')
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
TITLES = [
 ('11','counterweight','COUNTERWEIGHT','Four oversized gestures balanced by small, sharp interruptions.'),
 ('12','accelerando','ACCELERANDO','Black and white diagonal beats compress, accelerate and release.'),
 ('13','colour-organ','COLOUR ORGAN','A long chromatic chord, interrupted by oblique cuts.'),
 ('14','switchboard','SWITCHBOARD','A pale signal changes lanes across a dark green ground.'),
 ('15','copper-fold','COPPER FOLD','An abstract folded sheet: warm planes turn against one another.'),
 ('16','blue-silence','BLUE SILENCE','An almost empty blue surface, with a handful of suspended white cuts.'),
 ('17','phase-shift','PHASE SHIFT','Two displaced wave trains interfere in green, blue and pale mint.'),
 ('18','confetti-score','CONFETTI SCORE','A sparse, seeded arrangement of coloured notes and rests.'),
 ('19','long-division','LONG DIVISION','Two opposing colour territories exchange places along one long cut.'),
 ('20','impossible-ribbon','IMPOSSIBLE RIBBON','A folded band switches direction, front, back and apparent depth.'),
]


class Canvas(base.Canvas):
    def compose(self, number):
        if number == 1:
            self.begin('white')
            for colour,pts in [
                ('anthracite',[(1,0),(1,4),(10,4),(17,0)]),
                ('blue',[(21,0),(29,4),(40,4),(40,0)]),
                ('green',[(49,0),(49,4),(58,4),(65,0)]),
                ('corten steel',[(70,0),(78,4),(88,4),(88,0)]),
                ('sand',[(15,3),(19,3),(20,4),(16,4)]),
                ('clay',[(42,0),(46,0),(45,1),(41,1)]),
                ('blue',[(65,3),(69,3),(70,4),(66,4)])]:
                self.poly(colour,pts)
        elif number == 2:
            self.begin('white')
            # Variable pitch, but every slash has legal 1:1 lattice slope.
            x = -5
            widths = [4,4,3,3,2,2,1,1,1,2,3,4,5,4,3,2,1,1,2,4]
            i = 0
            while x < 95:
                w = widths[i % len(widths)]
                self.poly('anthracite',[(x,0),(x+4,4),(x+4+w,4),(x+w,0)])
                x += w + (1 if i%5 in (2,3) else 2)
                i += 1
            for x in (19,57,83):
                self.poly('blue',[(x,0),(x+1,1),(x+5,1),(x+4,0)])
        elif number == 3:
            self.begin('polar white')
            # Four offset horizontal registers rather than a procession of vertical masses.
            registers = [
                ('deep blue',0,[(0,14),(20,34),(43,59),(68,82),(87,94)]),
                ('blue',1,[(-4,6),(10,24),(31,47),(54,70),(77,91)]),
                ('green',2,[(0,18),(25,39),(47,65),(71,85)]),
                ('clay',3,[(-3,9),(15,30),(37,51),(59,77),(84,95)])]
            for col,y,runs in registers:
                for a,b in runs:
                    self.poly(col,[(a,y),(b,y),(b+1,y+1),(a+1,y+1)])
            for col,x,y,w in [('sand',3,1,5),('white',18,2,6),('corten steel',35,0,7),
                              ('lime white',42,3,5),('sand',60,1,6),('white',74,2,5),
                              ('anthracite',85,0,4)]:
                self.poly(col,[(x,y),(x+w,y),(x+w+1,y+1),(x+1,y+1)])
        elif number == 4:
            self.begin('green')
            self.poly('deep blue',[(0,0),(91,0),(91,1),(0,1)])
            path=[(-4,1.5),(5,1.5),(7,3.5),(15,3.5),(17,1.5),(26,1.5),
                  (27,2.5),(36,2.5),(38,0.5),(45,0.5),(48,3.5),(57,3.5),
                  (59,1.5),(67,1.5),(68,2.5),(78,2.5),(79,3.5),(85,3.5),(87,1.5),(96,1.5)]
            self.ribbon('lime white',path,1)
            for x,y in [(10,0),(31,0),(52,0),(72,0)]:
                self.poly('anthracite',[(x,y),(x+2,y),(x+2,y+2),(x,y+2)])
            for x in (2,22,43,63,83):
                self.poly('sand',[(x,3),(x+1,4),(x+2,3)])
        elif number == 5:
            self.begin('sand')
            # Continuous tessellation of long oblique planes, no house/sky hierarchy.
            for i,x in enumerate(range(-8,104,8)):
                self.poly('clay',[(x,0),(x+4,4),(x+8,4),(x+4,0)])
                self.poly('corten steel',[(x+4,0),(x+8,4),(x+8,2),(x+6,0)])
                self.poly('coral brown',[(x,2),(x+2,4),(x+4,4),(x+2,2)])
                if i%3==1:
                    self.poly('white',[(x+3,0),(x+5,2),(x+6,2),(x+4,0)])
        elif number == 6:
            self.begin('blue')
            for x,y,w in [(8,3,6),(29,1,9),(54,2,7),(80,3,5)]:
                self.poly('white',[(x,y),(x+w,y),(x+w+1,y+1),(x+1,y+1)])
            self.poly('deep blue',[(36,0),(40,4),(47,4),(43,0)])
            self.poly('lime white',[(65,0),(66,1),(67,0)])
        elif number == 7:
            self.begin('lime white')
            for x in range(-8,100,8):
                self.poly('green',[(x,0),(x+4,4),(x+8,0)])
                self.poly('blue',[(x+2,4),(x+6,0),(x+10,4)])
                self.poly('deep blue',[(x+4,2),(x+6,0),(x+8,2),(x+6,4)])
                self.poly('polar white',[(x+5,1),(x+6,2),(x+7,1),(x+6,0)])
        elif number == 8:
            self.begin('white')
            rng = np.random.default_rng(180018)
            # Five coloured bursts with growing density, separated by intentional rests.
            clusters=[(6,13,'blue'),(29,10,'clay'),(46,15,'green'),(69,11,'sand'),(83,13,'deep blue')]
            for start,width,col in clusters:
                for x in range(start,start+width):
                    t=(x-start)/width
                    centre=0.5+3*t
                    for y in range(4):
                        distance=abs(y+0.5-centre)
                        density=0.94 if distance<0.8 else (0.50 if distance<1.5 else 0.12)
                        if rng.random()>density:
                            continue
                        accent='anthracite' if rng.random()<0.10 else col
                        pts=([(x,y),(x+1,y),(x+1,y+1)] if rng.random()<0.5
                             else [(x,y),(x,y+1),(x+1,y+1)])
                        self.poly(accent,pts)
                self.poly(col,[(start+2,0),(start+6,0),(start+7,1),(start+3,1)])
        elif number == 9:
            self.begin('clay')
            self.poly('polar white',[(-2,0),(-2,4),(47,4),(83,0)])
            self.poly('corten steel',[(83,0),(47,4),(54,4),(90,0)])
            self.poly('white',[(12,0),(48,4),(51,4),(15,0)])
            self.poly('deep blue',[(0,0),(0,1),(30,1),(39,0)])
            self.poly('sand',[(61,3),(70,4),(91,4),(91,3)])
        elif number == 10:
            self.begin('polar grey')
            # Wide stepped runs, short turns: negative space remains between folds.
            for i,x in enumerate(range(-8,106,18)):
                self.poly('anthracite',[(x,0),(x+4,4),(x+14,4),(x+10,0)])
                self.poly('white',[(x,0),(x+4,4),(x+6,4),(x+2,0)])
                self.poly('white',[(x+4,4),(x+14,4),(x+13,3),(x+5,3)])
                self.poly('blue',[(x+10,0),(x+14,4),(x+16,4),(x+12,0)])
                self.poly('green',[(x+2,0),(x+12,0),(x+13,1),(x+3,1)])
                self.poly('polar grey',[(x+5,1),(x+7,3),(x+11,3),(x+9,1)])
        else:
            raise ValueError(number)
        return np.asarray(self.field)


def main():
    out = base.validate_output_dir(HERE/'outputs',REPO)
    base.check(out == HERE/'outputs','Output directory must not resolve elsewhere')
    out.mkdir(exist_ok=True)
    c=Canvas()
    entries=[]
    for number,(code,slug,title,description) in enumerate(TITLES,1):
        pieces=c.fit(c.compose(number))
        image=c.render(pieces)
        draw=ImageDraw.Draw(image)
        draw.text((64,20),code+' / '+title,fill=base.TEXT,font=ImageFont.load_default(size=40))
        draw.text((64,72),description,fill=base.TEXT,font=ImageFont.load_default(size=20))
        for face in base.ORDER:
            draw.text((round(64+c.offsets[face]*2.4),image.height-42),
                      {'S':'SOUTH','E':'EAST','N':'NORTH','W':'WEST'}[face],
                      fill=base.TEXT,font=ImageFont.load_default(size=17))
        name=code+'_'+slug
        png=out/(name+'.png')
        image.save(png)
        with Image.open(png) as im:
            verification=c.verify(pieces,im)
        data={'name':title,'description':description,'status':'ART EXPLORATION / NOT AN ACCEPTED REPLACEMENT',
              'source_sha256':base.SOURCE_SHA,'units':'inches','faces':c.widths,'order':base.ORDER,'reversed':[],
              'palette':c.palette,'pieces':pieces,'composition_guides':c.guides,'verification':verification}
        base.write_json(out/(name+'.json'),data)
        entries.append({'number':number,'collection_number':int(code),'title':title,'description':description,
                        'png':png.name,'data':name+'.json','png_sha256':base.sha(png),
                        'data_sha256':base.sha(out/(name+'.json')),'verification':verification})
        base.write_json(out/'manifest.json',{'source_sha256':base.SOURCE_SHA,
                        'palette_source_sha256':base.sha(base.PALETTE_SOURCE),'generator_sha256':base.sha(__file__),
                        'canvas_engine':'explorations/greenland-ten/generate.py','canvas_engine_sha256':base.sha(ENGINE),
                        'patterns':entries})
        print(code,title,'OK',verification['two_colour_panels'],'split-colour panels',flush=True)
    base.check(len(entries)==10 and len({e['png_sha256'] for e in entries})==10,'Expected ten unique PNGs')
    board=Image.new('RGB',(2440,2720),base.BG)
    draw=ImageDraw.Draw(board)
    draw.text((40,25),'FREE FORM / TEN MORE STUDIES',fill=base.TEXT,font=ImageFont.load_default(size=42))
    draw.text((40,80),'MODULE 1 / ONLY THE CANVAS AND PALETTE',fill=base.TEXT,font=ImageFont.load_default(size=21))
    for i,entry in enumerate(entries):
        with Image.open(out/entry['png']) as im:
            art=im.crop((64,105,im.width-64,im.height-57))
            art.thumbnail((2360,210),Image.Resampling.LANCZOS)
            y=142+i*254
            draw.text((40,y),f"{entry['collection_number']:02d}  {entry['title']}",
                      fill=base.TEXT,font=ImageFont.load_default(size=25))
            board.paste(art,(40,y+44))
    board.save(out/'00_ten-studies.png')
    base.check(base.sha(base.SOURCE)==base.SOURCE_SHA,'Accepted source changed')
    print('Saved',len(entries),'studies in',out)


if __name__ == '__main__':
    main()
