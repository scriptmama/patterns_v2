#!/usr/bin/env python3
"""Original Feininger-inspired studies on the unchanged Module 1 canvas.
Run: python explorations/feininger-ten/generate.py
"""
from pathlib import Path
import importlib.util
import numpy as np
from PIL import Image, ImageDraw, ImageFont

if not __debug__:
    raise SystemExit('Refusing optimized Python: verification must remain enabled.')
HERE=Path(__file__).resolve().parent
REPO=HERE.parents[1]
ENGINE=REPO/'explorations/greenland-ten/generate.py'
spec=importlib.util.spec_from_file_location('preserved_art_canvas',ENGINE)
if spec is None or spec.loader is None:
    raise RuntimeError('Missing preserved canvas engine')
base=importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
TITLES = [
 ('21','city-of-glass','CITY OF GLASS','The town breaks into crystal; its shadows remain weightless.'),
 ('22','regatta-in-the-wind','REGATTA IN THE WIND','Sails lean into one another, and the sea becomes a prism.'),
 ('23','cathedral-of-air','CATHEDRAL OF AIR','A dark nave opens into a tower made of light.'),
 ('24','the-hour-between','THE HOUR BETWEEN','Sea, sky and the last light share one fractured horizon.'),
 ('25','bridge-at-midnight','BRIDGE AT MIDNIGHT','A bridge holds the night; the river gives back its broken lights.'),
 ('26','street-without-end','STREET WITHOUT END','Facades lean inward, drawing the street toward a vanishing light.'),
 ('27','green-harbour','GREEN HARBOUR','Quays, roofs and their reflections meet in green water.'),
 ('28','vespers-in-copper','VESPERS IN COPPER','Warm towers dissolve into long planes of evening light.'),
 ('29','the-absent-fleet','THE ABSENT FLEET','Almost nothing: pale sails, a distant shore, a remembered blue.'),
 ('30','fugue-in-white','FUGUE IN WHITE','Light repeats, changes key, and finally overtakes the architecture.'),
]


class Canvas(base.Canvas):
    def planes(self, layers):
        for colour, points in layers:
            self.poly(colour,points)

    def spire(self,x,w,h,lit,shade):
        # Guides only: fitting still yields two legal regions per physical rectangle.
        self.poly(shade,[(x-w,0),(x-1,h-1),(x,h),(x+w,0)])
        self.poly(lit,[(x,0),(x,h),(x+w,0)])

    def compose(self, number):
        if number == 1:
            self.begin('polar white')
            self.planes([
                ('white',[(-4,0),(17,4),(33,4),(9,0)]),
                ('lime white',[(23,0),(40,4),(52,4),(34,0)]),
                ('white',[(51,0),(70,4),(85,4),(65,0)]),
                ('polar grey',[(-4,0),(11,3),(22,1),(36,3),(49,1),(65,3),(80,1),(95,3),(95,0)])])
            for x,w,h,lit,shade in [(7,6,3,'sand','coral brown'),(19,5,4,'white','polar grey'),
                                    (32,7,3,'polar white','deep blue'),(46,5,4,'sand','clay'),
                                    (59,7,3,'white','polar grey'),(73,5,4,'polar white','deep blue'),
                                    (86,6,3,'sand','coral brown')]:
                self.spire(x,w,h,lit,shade)
            self.planes([
                ('white',[(0,0),(18,2),(39,0)]),
                ('polar white',[(32,0),(53,2),(72,0)]),
                ('deep blue',[(1,0),(14,1),(25,0)]),
                ('deep blue',[(58,0),(69,1),(88,0)]),
                ('white',[(75,0),(90,3),(96,4),(88,0)])])
        elif number == 2:
            self.begin('polar grey')
            self.planes([
                ('polar white',[(-2,4),(25,1),(44,4)]),
                ('lime white',[(37,4),(62,1),(92,4)]),
                ('deep blue',[(-4,0),(-4,1),(96,1),(96,0)])])
            # Unequal overlapping sail groups, with a dominant tall fleet to the right.
            for x,w,h in [(5,4,2),(25,10,4),(39,5,3),(63,13,4),(81,5,3)]:
                self.poly('white',[(x-w,1),(x+2,h),(x+1,1)])
                self.poly('sand',[(x+3,1),(x+2,h),(x+w,1)])
                self.poly('polar grey',[(x+1,1),(x+2,h),(x+3,1)])
                self.poly('anthracite',[(x-w-1,1),(x+w+2,1),(x+w-1,0),(x-w+2,0)])
            self.planes([
                ('blue',[(9,0),(21,1),(35,0)]),
                ('polar white',[(40,0),(54,1),(67,0)]),
                ('white',[(57,0),(64,1),(79,0)]),
                ('blue',[(78,0),(86,1),(96,0)])])
        elif number == 3:
            self.begin('deep blue')
            # One central luminous event rather than a repeated roof row.
            self.planes([
                ('grey',[(-3,0),(9,2),(24,1),(35,3),(45,4),(55,3),(67,1),(82,2),(96,0)]),
                ('polar grey',[(5,4),(25,0),(39,0),(22,4)]),
                ('polar grey',[(55,0),(70,4),(87,4),(69,0)]),
                ('polar white',[(18,4),(38,0),(47,0),(33,4)]),
                ('polar white',[(44,0),(56,4),(70,4),(56,0)]),
                ('white',[(31,0),(45,4),(47,4),(61,0)]),
                ('lime white',[(45,4),(47,4),(53,0),(45,0)]),
                ('anthracite',[(3,0),(11,2),(19,0)]),
                ('anthracite',[(73,0),(82,2),(91,0)]),
                ('blue',[(30,0),(38,2),(41,0)]),
                ('blue',[(53,0),(56,2),(64,0)]),
                ('sand',[(44,0),(46,3),(48,0)])])
        elif number == 4:
            self.begin('polar white')
            self.planes([
                ('white',[(-4,4),(37,1),(70,4)]),
                ('lime white',[(40,4),(67,2),(97,4)]),
                ('polar grey',[(-3,0),(-3,2),(25,1),(50,2),(74,1),(95,2),(95,0)]),
                ('deep blue',[(-4,0),(18,2),(43,0)]),
                ('blue',[(22,0),(45,2),(70,0)]),
                ('deep blue',[(52,0),(76,2),(96,0)]),
                ('polar white',[(-3,1),(31,0),(62,1),(33,2)]),
                ('white',[(39,1),(66,0),(94,1),(72,2)]),
                ('sand',[(35,2),(48,3),(61,2)]),
                ('clay',[(46,2),(49,3),(51,2)])])
        elif number == 5:
            self.begin('anthracite')
            self.planes([
                ('deep blue',[(-4,4),(15,0),(37,4)]),
                ('grey',[(21,4),(47,0),(73,4)]),
                ('deep blue',[(54,4),(80,0),(99,4)]),
                ('polar grey',[(-4,2),(95,2),(95,3),(-4,3)])])
            for x,w in [(8,8),(28,10),(51,11),(76,10)]:
                self.poly('anthracite',[(x-w,0),(x,2),(x+w,0)])
                self.poly('blue',[(x,0),(x+2,2),(x+w,0)])
            self.planes([
                ('sand',[(15,3),(19,4),(23,3)]),
                ('white',[(47,3),(50,4),(54,3)]),
                ('sand',[(76,3),(80,4),(85,3)]),
                ('white',[(43,0),(48,1),(60,0)]),
                ('sand',[(9,0),(17,1),(28,0)]),
                ('polar white',[(70,0),(79,1),(91,0)])])
        elif number == 6:
            self.begin('sand')
            self.planes([
                ('coral brown',[(-3,4),(20,4),(39,1),(3,0)]),
                ('corten steel',[(-3,0),(-3,4),(8,4),(34,1)]),
                ('clay',[(9,4),(20,4),(37,1),(29,0)]),
                ('polar grey',[(38,1),(55,4),(70,4),(63,0)]),
                ('deep blue',[(60,0),(68,4),(80,4),(89,0)]),
                ('coral brown',[(77,4),(96,4),(96,0),(66,1)]),
                ('white',[(13,0),(39,2),(57,0)]),
                ('polar white',[(37,2),(53,4),(61,4),(47,0)]),
                ('white',[(55,0),(72,2),(97,0)]),
                ('anthracite',[(1,0),(21,1),(31,0)]),
                ('deep blue',[(36,0),(41,1),(45,0)])])
        elif number == 7:
            self.begin('lime white')
            self.planes([
                ('white',[(-4,4),(29,1),(56,4)]),
                ('polar grey',[(41,4),(64,1),(96,4)]),
                ('green',[(-4,0),(-4,2),(96,2),(96,0)]),
                ('deep blue',[(-4,0),(23,2),(42,0)]),
                ('blue',[(29,0),(54,2),(76,0)]),
                ('deep blue',[(65,0),(87,2),(96,0)])])
            for x,w,col in [(8,7,'sand'),(29,5,'white'),(50,8,'coral brown'),(74,7,'white')]:
                self.poly(col,[(x-w,2),(x,4),(x+w,2)])
                self.poly('polar grey',[(x,4),(x+w,2),(x+2,2)])
                self.poly('lime white',[(x-w,0),(x,2),(x+w,0)])
            self.poly('green',[(0,0),(35,1),(57,0),(79,1),(96,0)])
        elif number == 8:
            self.begin('coral brown')
            self.planes([
                ('sand',[(-3,4),(28,0),(47,4)]),
                ('clay',[(22,4),(57,0),(82,4)]),
                ('sand',[(58,4),(84,0),(98,4)])])
            for x,w,h,lit,shade in [(6,5,3,'sand','corten steel'),(24,5,4,'coral brown','terracota'),
                                    (43,8,3,'sand','corten steel'),(65,6,4,'sand','terracota'),
                                    (86,7,3,'coral brown','corten steel')]:
                self.spire(x,w,h,lit,shade)
            self.planes([
                ('white',[(12,4),(33,0),(39,0),(20,4)]),
                ('lime white',[(48,4),(69,0),(74,0),(57,4)]),
                ('deep blue',[(-3,0),(15,1),(29,0)]),
                ('corten steel',[(35,0),(51,1),(62,0)]),
                ('deep blue',[(70,0),(85,1),(97,0)])])
        elif number == 9:
            self.begin('white')
            self.planes([
                ('lime white',[(-4,4),(28,1),(55,4)]),
                ('polar white',[(45,4),(70,1),(96,4)]),
                ('polar white',[(-4,0),(-4,1),(96,1),(96,0)])])
            for x,w,h in [(11,6,3),(39,9,4),(75,7,3)]:
                self.poly('polar grey',[(x-w,1),(x+1,h),(x+2,1)])
                self.poly('white',[(x+2,1),(x+1,h),(x+w,1)])
                self.poly('deep blue',[(x-w,1),(x+w,1),(x+w-2,0),(x-w+3,0)])
                self.poly('white',[(x-w-2,0),(x+2,1),(x+w+4,0)])
            self.poly('sand',[(53,1),(55,2),(58,1)])
            # One substantial shadow anchors the otherwise deliberately near-empty fleet.
            self.poly('deep blue',[(26,0),(39,2),(45,0)])
            self.poly('polar grey',[(39,2),(45,0),(52,0)])
        elif number == 10:
            self.begin('polar grey')
            self.planes([
                ('deep blue',[(-4,0),(10,4),(21,4),(8,0)]),
                ('green',[(13,0),(31,4),(42,4),(29,0)]),
                ('blue',[(39,0),(56,4),(68,4),(52,0)]),
                ('deep blue',[(65,0),(82,4),(96,4),(80,0)]),
                ('polar white',[(-4,4),(24,0),(38,0),(12,4)]),
                ('lime white',[(23,4),(51,0),(65,0),(41,4)]),
                ('polar white',[(51,4),(80,0),(95,0),(69,4)])])
            for x,w,h in [(8,5,3),(26,9,4),(49,7,3),(68,9,4),(87,6,3)]:
                self.spire(x,w,h,'white','polar white')
            self.planes([
                ('white',[(1,0),(19,2),(40,0)]),
                ('white',[(43,0),(66,2),(91,0)]),
                ('sand',[(31,0),(36,1),(42,0)]),
                ('blue',[(73,0),(77,1),(83,0)])])
        else:
            raise ValueError(number)
        return np.asarray(self.field)


def main():
    out=base.validate_output_dir(HERE/'outputs',REPO)
    base.check(out==HERE/'outputs','Output directory must not resolve elsewhere')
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
        data={'name':title,'description':description,'status':'ORIGINAL FEININGER-INSPIRED ART STUDY / NOT AN ACCEPTED REPLACEMENT',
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
    draw.text((40,25),'PRISMATIC LIGHT / TEN STUDIES',fill=base.TEXT,font=ImageFont.load_default(size=42))
    draw.text((40,80),'MODULE 1 / IN DIALOGUE WITH LYONEL FEININGER',fill=base.TEXT,font=ImageFont.load_default(size=21))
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


if __name__=='__main__':
    main()
