#!/usr/bin/env python3
"""Ten independent art studies on the unchanged Module 1 unfolded canvas.

Run from any directory: python explorations/greenland-ten/generate.py
Only this exploration's outputs/ may be written. No Blender or fabrication work.
Guide polygons are composition tools, NEVER additional panel subdivisions.
"""
from pathlib import Path
from collections import Counter
import argparse
import copy
import hashlib
import json
import math
import sys

if not __debug__:
    raise SystemExit('Refusing optimized Python: verification must remain enabled.')

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / 'scripts'))
from runtime_safety import validate_output_dir

SOURCE = REPO / 'reference/module1/perimeter_pieces.json'
PALETTE_SOURCE = REPO / 'inputs/palette/board1-onyx-palette.json'
SOURCE_SHA = '5b8892f25915ea562d4ce1f1e1463e492d8eb6f483d2f75f678993c56095117a'
ORDER = ['S', 'E', 'N', 'W']
TITLES = [
    ('01', 'harbour-roofs', 'HARBOUR ROOFS', 'A settlement of warm roofs, staggered against cold water.'),
    ('02', 'beaded-horizon', 'BEADED HORIZON', 'Nested colour and diamond rhythms, in dialogue with West Greenlandic bead collars.'),
    ('03', 'skin-stitch', 'SKIN STITCH', 'A spare, interlocking frieze inspired by avittat skin embroidery and kamik borders.'),
    ('04', 'calving-light', 'CALVING LIGHT', 'Large broken ice masses, electric-blue fractures and deep water.'),
    ('05', 'fjord-folds', 'FJORD FOLDS', 'Dark folded rock, snow cuts and a long blue channel.'),
    ('06', 'aurora-ribbon', 'AURORA RIBBON', 'A luminous green ribbon travelling through the polar night.'),
    ('07', 'tundra-ember', 'TUNDRA EMBER', 'Low autumn vegetation, warm earth and islands of green.'),
    ('08', 'eider-flight', 'EIDER FLIGHT', 'A loose formation of pale wings passing above the sea.'),
    ('09', 'qajaq-passages', 'QAJAQ PASSAGES', 'Slender hulls, angled paddles and pale wakes crossing open water.'),
    ('10', 'sun-return', 'SUN RETURN', 'Low suns and their fractured reflections, after the long dark.'),
]
BG = '#F5F4F0'
VOID = '#282E33'
TEXT = '#263137'
Q = 64


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def triangles(diag, x0, y0, x1, y1):
    if diag == 'slash':
        return [[(x0,y1),(x1,y1),(x0,y0)], [(x0,y0),(x1,y0),(x1,y1)]]
    check(diag == 'backslash', 'Invalid diagonal')
    return [[(x1,y0),(x1,y1),(x0,y1)], [(x0,y1),(x0,y0),(x1,y0)]]


def owner(diag, right):
    return ('b' if diag == 'slash' else 'a') if right else ('a' if diag == 'slash' else 'b')


def edge(piece, right):
    return piece['a'] if piece['kind'] == 'strip' else piece[owner(piece['diag'], right)]


class Canvas:
    def __init__(self):
        check(sha(SOURCE) == SOURCE_SHA, 'Accepted source drift: do not substitute another canvas')
        self.source = json.loads(SOURCE.read_text())
        palette = json.loads(PALETTE_SOURCE.read_text())
        forbidden = {item['name'] for item in palette['forbidden']}
        self.palette = {c['name']: c['hex'] for c in palette['colors'] if c['name'] not in forbidden}
        self.names = list(self.palette)
        self.widths = self.source['faces']
        self.offsets = {}
        self.xb = []
        offset = 0.0
        for face in ORDER:
            self.offsets[face] = offset
            top = sorted((p for p in self.source['pieces'] if p['face'] == face
                          and p['kind'] == 'panel' and abs(p['y0']-162) < 1e-5), key=lambda p:p['x0'])
            check(abs(top[0]['x0']) < 1e-5 and abs(top[-1]['x1']-self.widths[face]) < 1e-5,
                  'Incomplete top-course lattice')
            check(all(abs(a['x1']-b['x0']) < 1e-5 for a,b in zip(top,top[1:])), 'Lattice gap')
            self.xb.extend(offset+p['x0'] for p in top)
            offset += self.widths[face]
        self.xb.append(offset)
        self.perimeter = offset
        self.period = len(self.xb)-1
        check(self.period == 91, 'Unexpected composition lattice')
        self.ridge = max(y for p in self.source['pieces'] if p['kind'] == 'wedge' for x,y in p['poly'])
        self.guides = []
        # Precompute both legal triangle sample lattices for the real panel cuts.
        self.samples = {}
        n = 18
        weights = [(1-(i+1/3)/n-(j+1/3)/n, (i+1/3)/n, (j+1/3)/n)
                   for i in range(n) for j in range(n-i)]
        for p in self.source['pieces']:
            if p['kind'] != 'panel':
                continue
            for diag in ('slash','backslash'):
                index_pairs = []
                for tri in triangles(diag, p['fx0'],p['fy0'],p['fx1'],p['fy1']):
                    pts = np.asarray(weights) @ np.asarray(tri)
                    u = np.interp(pts[:,0]+self.offsets[p['face']], self.xb, np.arange(self.period+1))
                    xx = np.clip(np.rint(u*Q).astype(int), 0, self.period*Q)
                    yy = np.clip(np.rint((4-pts[:,1]/54)*Q).astype(int), 0, 4*Q)
                    index_pairs.append((xx, yy))
                self.samples[(p['code'],diag)] = index_pairs

    def begin(self, colour):
        self.field = Image.new('L', (self.period*Q+1,4*Q+1), self.names.index(colour))
        self.draw = ImageDraw.Draw(self.field)
        self.guides = [{'background': colour}]

    def poly(self, colour, points):
        check(colour in self.palette, 'Unknown palette colour '+colour)
        self.guides.append({'colour':colour, 'polygon_lattice':points})
        for shift in (-self.period,0,self.period):
            shifted = [(x+shift,y) for x,y in points]
            if max(x for x,y in shifted) < 0 or min(x for x,y in shifted) > self.period:
                continue
            self.draw.polygon([(round(x*Q),round((4-y)*Q)) for x,y in shifted], fill=self.names.index(colour))

    def diamond(self, colour, x, y, rx, ry):
        self.poly(colour, [(x-rx,y),(x,y+ry),(x+rx,y),(x,y-ry)])

    def ribbon(self, colour, path, width):
        self.poly(colour, [(x,y+width/2) for x,y in path] + [(x,y-width/2) for x,y in reversed(path)])

    def hills(self, colour, path):
        self.poly(colour, [(path[0][0],0)] + path + [(path[-1][0],0)])

    def compose(self, number):
        # Deliberately different grammars, not ten random seeds of one roofscape.
        if number == 1:
            self.begin('polar white')
            self.hills('polar grey', [(-5,1),(3,2),(11,1),(18,3),(27,1),(35,2),(44,1),
                                      (53,3),(64,1),(73,2),(84,1),(91,2),(96,1)])
            roofs = [(-2,3,2,'clay'),(4,4,3,'sand'),(10,3,2,'corten steel'),(15,5,4,'clay'),
                     (23,3,2,'green'),(28,4,3,'sand'),(35,5,4,'terracota'),(43,3,2,'clay'),
                     (49,5,3,'sand'),(57,4,2,'corten steel'),(64,5,4,'clay'),(72,3,2,'green'),
                     (78,5,3,'sand'),(87,4,3,'terracota')]
            for x,w,h,col in roofs:
                self.poly(col, [(x-w,0),(x,h),(x+w,0)])
            self.hills('deep blue', [(-2,1),(2,0),(5,1),(9,0),(13,2),(18,0),(22,1),(25,0),(30,2),
                                    (34,0),(39,1),(44,0),(48,2),(53,0),(58,1),(62,0),(68,2),
                                    (73,0),(77,1),(82,0),(87,2),(91,1),(95,0)])
        elif number == 2:
            self.begin('deep blue')
            # Nested, broad diamonds are abstract beadwork cadence, not a copied garment motif.
            for i,x in enumerate(range(-3,99,7)):
                self.diamond('white', x,2,3.5,2)
                self.diamond('clay' if i%2 == 0 else 'green', x,2,2.5,1.5)
                self.diamond('blue', x,2,1.5,1)
                self.diamond('white', x,2,0.7,0.55)
            for x in range(0,94,7):
                self.poly('sand', [(x,0),(x+1,1),(x+2,0)])
                self.poly('sand', [(x,4),(x+1,3),(x+2,4)])
        elif number == 3:
            self.begin('white')
            # Interlaced threads with a slower repeat than the bead-collar study.
            for x in range(-6,103,12):
                path = [(x,0.5),(x+3,3.5),(x+6,0.5),(x+9,3.5),(x+12,0.5)]
                self.ribbon('corten steel', path, 1.0)
                self.ribbon('sand', [(u,v-1) for u,v in path], 0.95)
                self.poly('anthracite',[(x+1,0),(x+2,1),(x+3,0)])
                self.poly('anthracite',[(x+7,0),(x+8,1),(x+9,0)])
        elif number == 4:
            self.begin('polar white')
            self.hills('deep blue',[(-4,1),(5,1),(12,0),(21,1),(30,1),(37,0),(48,1),(56,0),(68,1),(80,1),(91,1),(96,1)])
            for x,w,h in [(2,5,3),(13,7,4),(27,4,2),(37,8,4),(53,5,3),(64,7,4),(78,4,2),(88,6,4)]:
                self.poly('white', [(x-w,1),(x-1,h),(x+1,h-1),(x+w,0)])
                self.poly('polar grey',[(x-1,h),(x+1,h-1),(x+w,0),(x+2,1)])
                self.poly('blue',[(x+2,1),(x+w,0),(x+w+2,1)])
        elif number == 5:
            self.begin('white')
            self.hills('polar grey',[(-3,3),(5,4),(15,1),(25,4),(33,2),(43,4),(52,1),(62,4),(74,2),(84,4),(94,2)])
            self.hills('anthracite',[(-3,1),(4,3),(13,0),(22,3),(31,1),(39,3),(49,0),(58,3),(68,1),(78,3),(88,0),(95,2)])
            path=[(-4,1),(3,0.5),(10,2),(18,0.5),(26,1.5),(34,0.5),(42,2),(51,0.5),(60,1.5),(68,0.5),(77,2),(85,0.5),(94,1)]
            self.ribbon('blue',path,1.05)
            self.ribbon('polar white',[(x,y+0.8) for x,y in path],0.6)
        elif number == 6:
            self.begin('deep blue')
            self.hills('anthracite',[(-3,0),(6,1),(16,0),(24,1),(35,0),(44,1),(55,0),(64,1),(75,0),(84,1),(94,0)])
            path=[(-4,1),(2,3),(10,2),(16,4),(24,1),(32,3),(40,2),(48,4),(56,1),(64,3),(73,2),(82,4),(88,2),(94,1)]
            self.ribbon('green',path,1.8)
            self.ribbon('lime white',[(x,y+0.25) for x,y in path],0.85)
            self.ribbon('polar white',[(x,y+0.55) for x,y in path],0.35)
        elif number == 7:
            self.begin('lime white')
            self.hills('sand',[(-4,2),(5,4),(14,2),(23,3),(33,2),(42,4),(54,2),(64,3),(74,2),(85,4),(95,2)])
            self.hills('clay',[(-4,1),(4,3),(15,1),(25,3),(35,1),(45,3),(56,1),(65,3),(76,1),(87,3),(95,1)])
            self.hills('corten steel',[(-4,0),(9,2),(19,0),(33,2),(45,0),(58,2),(70,0),(84,2),(95,0)])
            for x,w,h in [(4,5,2),(30,7,3),(57,5,2),(80,8,3)]:
                self.poly('green',[(x-w,0),(x,h),(x+w,0)])
            for x in (16,44,69,90):
                self.poly('ocher',[(x-2,3),(x,1),(x+3,3)])
        elif number == 8:
            self.begin('polar grey')
            self.hills('deep blue',[(-3,0.5),(8,1),(19,0),(30,1),(42,0),(53,1),(64,0),(75,1),(85,0),(94,0.5)])
            # Each paired wedge reads as one open wing gesture across several panels.
            for i,(x,y,w) in enumerate([(4,2,4),(14,3,3),(23,2,5),(34,3,3),(43,2,4),(55,3,5),(65,2,3),(74,3,4),(85,2,5)]):
                self.poly('white',[(x-w,y+1),(x,y),(x+w,y+1),(x,y-1)])
                self.poly('polar grey',[(x-w,y+1),(x,y+0.25),(x+w,y+1),(x,y+1.5)])
                self.poly('anthracite',[(x,y),(x+2,y+0.5),(x,y-0.6)])
        elif number == 9:
            self.begin('polar white')
            for x,y,w in [(5,1,7),(24,2,9),(46,1,8),(65,2,7),(84,1,9)]:
                self.diamond('white',x-2,y,w+2,1.25)
                self.poly('sand',[(x-2,0),(x-1,0),(x+2,4),(x+1,4)])
                self.diamond('anthracite',x,y,w,0.8)
                self.diamond('deep blue',x-1,y,w-3,0.45)
            self.ribbon('polar grey',[(-3,3),(10,2.5),(22,4),(34,3),(47,4),(59,3),(72,4),(84,2.5),(94,3)],0.65)
        elif number == 10:
            self.begin('polar white')
            for x,w in [(8,8),(29,6),(53,9),(78,7)]:
                self.diamond('sand',x,2,w,3)
                self.diamond('clay',x,2,w-2,2)
                self.diamond('corten steel',x,2,w-4,1)
            self.poly('deep blue',[(-2,0),(-2,1),(93,1),(93,0)])
            for x,w in [(8,6),(29,4),(53,7),(78,5)]:
                self.poly('sand',[(x-w,0),(x,1),(x+w,0)])
            self.ribbon('white',[(-2,1.7),(8,1),(18,1.7),(29,1),(41,1.7),(53,1),(66,1.7),(78,1),(91,1.7)],0.7)
        else:
            raise ValueError(number)
        return np.asarray(self.field)

    def fit(self, field):
        pieces = copy.deepcopy(self.source['pieces'])
        required = {}
        for i,face in enumerate(ORDER):
            nxt = ORDER[(i+1)%4]
            u = np.interp(self.offsets[face]+self.widths[face],self.xb,np.arange(self.period+1)) % self.period
            for row in range(4):
                col = self.names[int(field[round((4-row-0.5)*Q),round(u*Q)])]
                required[(face,True,row)] = required[(nxt,False,row)] = col
        panels = [p for p in pieces if p['kind'] == 'panel']
        for p in panels:
            p.pop('colour_roles',None)
            row = int(p['y0']//54)
            boundaries = ([False] if abs(p['x0']) < 1e-5 else []) + ([True] if abs(p['x1']-self.widths[p['face']]) < 1e-5 else [])
            candidates = []
            for diag in ('slash','backslash'):
                histograms = [np.bincount(field[yy,xx],minlength=len(self.names)) for xx,yy in self.samples[(p['code'],diag)]]
                cols = {key:self.names[int(np.argmax(hist))] for key,hist in zip(('a','b'),histograms)}
                for right in boundaries:
                    cols[owner(diag,right)] = required[(p['face'],right,row)]
                score = sum(int(hist[self.names.index(cols[key])]) for key,hist in zip(('a','b'),histograms))
                candidates.append((score,cols['a']!=cols['b'],diag,cols['a'],cols['b']))
            _,_,p['diag'],p['a'],p['b'] = max(candidates,key=lambda c:(c[0],c[1]))
        for p in pieces:
            if p['kind'] == 'strip':
                left = [q for q in panels if q['face']==p['face'] and abs(q['x1']-p['x0'])<1e-3 and abs(q['y0']-p['y0'])<1e-3]
                right = [q for q in panels if q['face']==p['face'] and abs(q['x0']-p['x1'])<1e-3 and abs(q['y0']-p['y0'])<1e-3]
                check(len(left)<=1 and len(right)<=1 and bool(left+right),'Strip neighbour: '+p['code'])
                p['a'] = edge(left[0],True) if left else edge(right[0],False)
                p['b'],p['diag'] = None,'solid'
            elif p['kind'] == 'wedge':
                mid = (min(x for x,y in p['poly'])+max(x for x,y in p['poly']))/2
                under = [q for q in pieces if q['face']==p['face'] and q['kind'] in ('panel','strip')
                         and abs(q['y1']-216)<1e-5 and q['x0']-1e-4<=mid<=q['x1']+1e-4]
                check(bool(under),'Wedge neighbour: '+p['code'])
                p['a'],p['b'],p['diag'] = under[0]['a'],None,'solid'
        return pieces

    def render(self, pieces, scale=2.4, inset=True, margin=True):
        pad,top,bottom = (64,110,64) if margin else (0,0,1)
        image = Image.new('RGB',(math.ceil(self.perimeter*scale)+2*pad,math.ceil(self.ridge*scale)+top+bottom),BG)
        draw = ImageDraw.Draw(image)
        for p in pieces:
            kind = p['kind']
            if kind == 'opening':
                continue
            if kind == 'wedge':
                polys,cols = [p['poly']],[p['a']]
            else:
                keys = ('fx0','fy0','fx1','fy1') if inset else ('x0','y0','x1','y1')
                x0,y0,x1,y1 = [p[k] for k in keys]
                polys = triangles(p['diag'],x0,y0,x1,y1) if kind=='panel' else [[(x0,y0),(x1,y0),(x1,y1),(x0,y1)]]
                cols = [p['a'],p['b']] if kind=='panel' else [p['a']]
            for poly,col in zip(polys,cols):
                draw.polygon([(round(pad+(self.offsets[p['face']]+x)*scale),round(top+(self.ridge-y)*scale)) for x,y in poly],fill=self.palette[col])
        for p in pieces:
            if p['kind'] == 'opening':
                draw.rectangle([round(pad+(self.offsets[p['face']]+p['x0'])*scale),round(top+(self.ridge-p['y1'])*scale),
                                round(pad+(self.offsets[p['face']]+p['x1'])*scale),round(top+(self.ridge-p['y0'])*scale)],fill=VOID)
        return image

    def verify(self, pieces, image):
        original = {p['code']:p for p in self.source['pieces']}
        check(len(pieces)==450 and len({p['code'] for p in pieces})==450,'Inventory mismatch')
        check(Counter(p['kind'] for p in pieces)==Counter(p['kind'] for p in self.source['pieces']),'Kind counts changed')
        colours = Counter()
        for p in pieces:
            old = original[p['code']]
            check({k:v for k,v in p.items() if k not in ('a','b','diag','colour_roles')} ==
                  {k:v for k,v in old.items() if k not in ('a','b','diag','colour_roles')},'Geometry changed: '+p['code'])
            if p['kind']=='opening':
                check(p==old,'Opening changed')
                continue
            check(p['a'] in self.palette,'Palette error')
            colours[p['a']] += 1
            if p['kind']=='panel':
                check(p['b'] in self.palette and p['diag'] in ('slash','backslash'),'Triangle contract')
                colours[p['b']] += 1
            else:
                check(p['b'] is None and p['diag']=='solid','Solid-piece contract')
        panels = [p for p in pieces if p['kind']=='panel']
        seams = []
        proof = self.render(pieces,scale=4,inset=False,margin=False)
        for i,face in enumerate(ORDER):
            nxt = ORDER[(i+1)%4]
            boundary = self.offsets[face]+self.widths[face]
            for row in range(4):
                left = max((p for p in panels if p['face']==face and p['y0']==row*54),key=lambda p:p['x1'])
                right = min((p for p in panels if p['face']==nxt and p['y0']==row*54),key=lambda p:p['x0'])
                check(edge(left,True)==edge(right,False),'Corner edge discontinuity')
                for fraction in (0.1,0.25,0.5,0.75,0.9):
                    yp = round((self.ridge-row*54-fraction*54)*4)
                    a = proof.getpixel((round(boundary*4)-2,yp))
                    b = proof.getpixel((2 if nxt=='S' else round(boundary*4)+2,yp))
                    check(a==b,'Rendered corner discontinuity')
                seams.append({'join':face+'|'+nxt,'row':row+1,'colour':edge(left,True)})
        # Pixel-level palette checks on every actually delivered colour region.
        sample_count = 0
        for p in pieces:
            if p['kind']=='opening':
                poly = [(p['x0'],p['y0']),(p['x1'],p['y0']),(p['x1'],p['y1']),(p['x0'],p['y1'])]
                polycols = [(poly,VOID)]
            elif p['kind']=='panel':
                polycols = list(zip(triangles(p['diag'],p['fx0'],p['fy0'],p['fx1'],p['fy1']),[self.palette[p['a']],self.palette[p['b']]]))
            elif p['kind']=='wedge':
                polycols = [(p['poly'],self.palette[p['a']])]
            else:
                polycols = [([(p['fx0'],p['fy0']),(p['fx1'],p['fy0']),(p['fx1'],p['fy1']),(p['fx0'],p['fy1'])],self.palette[p['a']])]
            for poly,col in polycols:
                x,y = np.mean(np.asarray(poly),axis=0)
                xx,yy = round(64+(self.offsets[p['face']]+x)*2.4),round(110+(self.ridge-y)*2.4)
                rgb = tuple(int(col.lstrip('#')[j:j+2],16) for j in (0,2,4))
                check(image.getpixel((xx,yy))==rgb,'Delivered pixel mismatch: '+p['code'])
                sample_count += 1
        return {'geometry_preserved':True,'physical_pieces':422,'openings_preserved':28,
                'corner_edges':seams,'corner_pixel_checks':80,'delivered_region_pixel_checks':sample_count,
                'colour_region_counts':dict(colours),'diagonals':dict(Counter(p['diag'] for p in panels)),
                'two_colour_panels':sum(p['a']!=p['b'] for p in panels)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--only',type=int,choices=range(1,11),help='Rebuild one study while refining it')
    args = parser.parse_args()
    out = validate_output_dir(HERE/'outputs',REPO)
    check(out == HERE/'outputs','Output directory must not resolve elsewhere')
    out.mkdir(exist_ok=True)
    c = Canvas()
    manifest_path = out/'manifest.json'
    entries = json.loads(manifest_path.read_text())['patterns'] if args.only and manifest_path.exists() else []
    for number,(code,slug,title,description) in enumerate(TITLES,1):
        if args.only and args.only != number:
            continue
        field = c.compose(number)
        pieces = c.fit(field)
        image = c.render(pieces)
        draw = ImageDraw.Draw(image)
        draw.text((64,20),code+' / '+title,fill=TEXT,font=ImageFont.load_default(size=40))
        draw.text((64,72),description,fill=TEXT,font=ImageFont.load_default(size=20))
        for face in ORDER:
            x = round(64+c.offsets[face]*2.4)
            y = image.height-42
            draw.text((x,y),{'S':'SOUTH','E':'EAST','N':'NORTH','W':'WEST'}[face],fill=TEXT,font=ImageFont.load_default(size=17))
        # No outlines, no grid, no dimensions or fabrication codes on the art.
        name = code+'_'+slug
        png = out/(name+'.png')
        image.save(png)
        with Image.open(png) as reopened:
            verification = c.verify(pieces,reopened)
        data = {'name':title,'description':description,'status':'ART EXPLORATION / NOT AN ACCEPTED REPLACEMENT',
                'source_sha256':SOURCE_SHA,'units':'inches','faces':c.widths,'order':ORDER,'reversed':[],
                'palette':c.palette,'pieces':pieces,'composition_guides':c.guides,'verification':verification}
        write_json(out/(name+'.json'),data)
        record = {'number':number,'title':title,'description':description,'png':png.name,'data':name+'.json',
                  'png_sha256':sha(png),'data_sha256':sha(out/(name+'.json')),'verification':verification}
        entries = [e for e in entries if e['number']!=number]+[record]
        entries.sort(key=lambda e:e['number'])
        write_json(manifest_path,{'source_sha256':SOURCE_SHA,'palette_source_sha256':sha(PALETTE_SOURCE),
                                  'generator_sha256':sha(__file__),'patterns':entries})
        print(code,title,'OK',verification['two_colour_panels'],'split-colour panels',flush=True)
    if len(entries)==10:
        check([e['number'] for e in entries]==list(range(1,11)),'Need all ten studies')
        check(len({e['png_sha256'] for e in entries})==10,'Duplicate PNG outputs')
        thumbs = []
        for entry in entries:
            with Image.open(out/entry['png']) as im:
                # Crop only the elevation strip; larger separate title aids overview reading.
                art = im.crop((64,105,im.width-64,im.height-57))
                art.thumbnail((2360,210),Image.Resampling.LANCZOS)
                thumbs.append((entry,art.copy()))
        board = Image.new('RGB',(2440,2720),BG)
        draw = ImageDraw.Draw(board)
        draw.text((40,25),'GREENLAND / TEN STUDIES',fill=TEXT,font=ImageFont.load_default(size=42))
        draw.text((40,80),'MODULE 1 / THE SAME CANVAS, TEN DIFFERENT VOICES',fill=TEXT,font=ImageFont.load_default(size=21))
        for i,(entry,art) in enumerate(thumbs):
            y = 142+i*254
            draw.text((40,y),f"{entry['number']:02d}  {entry['title']}",fill=TEXT,font=ImageFont.load_default(size=25))
            board.paste(art,(40,y+44))
        board.save(out/'00_ten-studies.png')
    check(sha(SOURCE)==SOURCE_SHA,'Source changed during generation')
    print('Saved',len(entries),'pattern records in',out)


if __name__ == '__main__':
    main()
