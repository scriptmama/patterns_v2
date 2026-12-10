"""Whole Module 1 preliminary fabrication layout from verified Study 04 piece data.
No source, Blender, geometry-engine or canonical file is modified.
"""
from pathlib import Path
from collections import Counter, defaultdict
from decimal import Decimal, ROUND_HALF_UP
import argparse
import csv
import hashlib
import json
import math
import sys

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS_DIR))
from runtime_safety import require_assertions_enabled, validate_output_dir

require_assertions_enabled()

import ezdxf
from ezdxf.enums import TextEntityAlignment
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor, Color, white, black
from reportlab.pdfbase.pdfmetrics import stringWidth
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment
import fitz

def _parse_args():
    import argparse
    ap = argparse.ArgumentParser(
        description='Whole Module 1 preliminary fabrication package from verified perimeter data.')
    ap.add_argument('--input', required=True,
                    help='perimeter_pieces.json (verified Study 04 perimeter)')
    ap.add_argument('--output-dir', required=True,
                    help='isolated output directory, created if missing')
    return ap.parse_args()

_ARGS = _parse_args()
ROOT = validate_output_dir(_ARGS.output_dir, SCRIPTS_DIR.parent)
ROOT.mkdir(parents=True, exist_ok=True)
SRC = Path(_ARGS.input).resolve()
D=json.loads(SRC.read_text());PAL=D['palette'];ORDER=D['order']
NAMES={'S':'SOUTH','E':'EAST','N':'NORTH','W':'WEST'}
THICK_MM=6.0  # VISUALIZATION ONLY, not a confirmed glass specification.
STATUS='PRELIMINARY / NOT FOR PRODUCTION'
Q=Decimal('0.0001')

def dec(v):return Decimal(str(v)).quantize(Q,rounding=ROUND_HALF_UP)
def fmt(v):return f'{float(v):.4f}'
def nums(poly):return [[float(x),float(y)] for x,y in poly]
def signed(poly):return sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(poly,poly[1:]+poly[:1]))/2

def normalize(p):
    if p['kind']=='wedge':poly=[(dec(x),dec(y)) for x,y in p['poly']]
    else:
        x0,y0,x1,y1=[dec(p[k]) for k in ('fx0','fy0','fx1','fy1')]
        poly=[(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
    if poly[-1]==poly[0]:poly.pop()
    x0=min(x for x,y in poly);y0=min(y for x,y in poly)
    poly=[(x-x0,y-y0) for x,y in poly]
    if signed(poly)<0:poly.reverse()
    # Ignore only the cyclic start vertex, never rotate/reflect the physical shape.
    k=min(range(len(poly)),key=lambda i:poly[i]);poly=poly[k:]+poly[:k]
    return poly,x0,y0

physical=[p for p in D['pieces'] if p['kind']!='opening']
openings=[p for p in D['pieces'] if p['kind']=='opening']
assert Counter(p['kind'] for p in physical)=={'panel':334,'strip':51,'wedge':37}
assert len(openings)==28 and len({p['code'] for p in D['pieces']})==450
geom={};groups=defaultdict(list)
for p in physical:
    assert p['a'] in PAL and (p['b'] is None or p['b'] in PAL)
    poly,x0,y0=normalize(p);geom[p['code']]={'poly':poly,'x':x0,'y':y0}
    key=(p['kind'],tuple(poly),p['diag'],p['a'],p['b'] or '',THICK_MM)
    groups[key].append(p)
types=[];mapping={};running=Counter()
for key,occ in sorted(groups.items(),key=lambda kv:({'panel':0,'strip':1,'wedge':2}[kv[0][0]],
              -max(x for x,y in kv[0][1]),-max(y for x,y in kv[0][1]),str(kv[0][1:]))):
    kind,poly,diag,a,b,thickness=key
    running[kind]+=1;tid={'panel':'P','strip':'S','wedge':'G'}[kind]+f'{running[kind]:03d}'
    t={'type_id':tid,'kind':kind,'width_in':float(max(x for x,y in poly)),
       'height_in':float(max(y for x,y in poly)),'outline':nums(list(poly)),
       'diag':diag,'colour_a':a,'colour_b':b,'quantity':len(occ),
       'occurrences':sorted(p['code'] for p in occ),
       'by_face':{f:sum(p['face']==f for p in occ) for f in ORDER},
       'area_sq_in':float(abs(signed(list(poly)))), 'model_thickness_mm':thickness}
    types.append(t)
    for p in occ:mapping[p['code']]=tid
T={t['type_id']:t for t in types}
assert sum(t['quantity'] for t in types)==len(physical)==422
assert len(mapping)==len(physical)
face_counts={f:dict(Counter(p['kind'] for p in physical if p['face']==f)) for f in ORDER}
face_types={f:len({mapping[p['code']] for p in physical if p['face']==f}) for f in ORDER}
offsets={};u=0.0
for f in ORDER:offsets[f]=u;u+=D['faces'][f]

# Strict grouping checks, including exact orientation of wedge polygons.
for p in physical:
    t=T[mapping[p['code']]];g=geom[p['code']]
    assert nums(g['poly'])==t['outline']
    assert (p['diag'],p['a'],p['b'] or '')==(t['diag'],t['colour_a'],t['colour_b'])
    assert abs(float(g['x'])-(min(x for x,y in p['poly']) if p['kind']=='wedge' else p['fx0']))<=0.00005
    assert abs(float(g['y'])-(min(y for x,y in p['poly']) if p['kind']=='wedge' else p['fy0']))<=0.00005

# Recheck actual corner edge ownership before creating fabrication labels.
def edge(p,right):return (p['b'] if p['diag']=='slash' else p['a']) if right else (p['a'] if p['diag']=='slash' else p['b'])
for i,f in enumerate(ORDER):
    nxt=ORDER[(i+1)%4]
    for row in range(4):
        l=max([p for p in physical if p['face']==f and p['kind']=='panel' and p['y0']==row*54],key=lambda p:p['x1'])
        r=min([p for p in physical if p['face']==nxt and p['kind']=='panel' and p['y0']==row*54],key=lambda p:p['x0'])
        assert edge(l,True)==edge(r,False)

piece_rows=[]
for p in sorted(physical,key=lambda p:(ORDER.index(p['face']),p['y0'],p['x0'],p['code'])):
    t=T[mapping[p['code']]];g=geom[p['code']]
    piece_rows.append({'instance_id':p['code'],'face':p['face'],'type_id':t['type_id'],'kind':p['kind'],
        'cut_width_in':t['width_in'],'cut_height_in':t['height_in'],
        'cut_origin_x_in':float(g['x']),'cut_origin_y_in':float(g['y']),
        'unfolded_cut_origin_x_in':offsets[p['face']]+float(g['x']),
        'grid_x0_in':p['x0'],'grid_y0_in':p['y0'],'grid_x1_in':p['x1'],'grid_y1_in':p['y1'],
        'diagonal':p['diag'],'colour_a':p['a'],'colour_b':p['b'] or '',
        'model_thickness_mm':THICK_MM,'quantity':1,'cut_area_sq_in':t['area_sq_in'],
        'outline_local_in':json.dumps(t['outline'],separators=(',',':')),
        'orientation':'FRONT / EXTERIOR; TOP EDGE UP','status':STATUS})
type_rows=[]
for t in types:
    type_rows.append({'type_id':t['type_id'],'kind':t['kind'],'cut_width_in':t['width_in'],
       'cut_height_in':t['height_in'],'diagonal':t['diag'],'colour_a':t['colour_a'],'colour_b':t['colour_b'],
       'quantity':t['quantity'],**{f'qty_{f}':t['by_face'][f] for f in ORDER},
       'model_thickness_mm':THICK_MM,'cut_area_sq_in':t['area_sq_in'],
       'outline_local_in':json.dumps(t['outline'],separators=(',',':')),
       'instances':';'.join(t['occurrences']),'status':STATUS})
opening_rows=[{'instance_id':p['code'],'face':p['face'],'x0_in':p['x0'],'y0_in':p['y0'],
              'x1_in':p['x1'],'y1_in':p['y1'],'note':'OPENING REFERENCE ONLY / NOT A FABRICATED PIECE'} for p in openings]
vertex_rows=[]
for t in types:
    poly=t['outline']
    for i,(x,y) in enumerate(poly):
        nx,ny=poly[(i+1)%len(poly)]
        vertex_rows.append({'type_id':t['type_id'],'vertex':f'V{i+1}','x_local_in':x,'y_local_in':y,
                           'next_vertex':f'V{(i+1)%len(poly)+1}','edge_length_in':math.hypot(nx-x,ny-y),
                           'edge_angle_deg':math.degrees(math.atan2(ny-y,nx-x))})

def csv_out(name,rows):
    with (ROOT/name).open('w',newline='',encoding='utf-8-sig') as fp:
        w=csv.DictWriter(fp,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
csv_out('MODULE1_piece_schedule.csv',piece_rows)
csv_out('MODULE1_type_schedule.csv',type_rows)
csv_out('MODULE1_cut_vertices.csv',vertex_rows)
csv_out('MODULE1_opening_references.csv',opening_rows)
result={'source_sha256':hashlib.sha256(SRC.read_bytes()).hexdigest(),'status':STATUS,
        'units':'inches','orientation':'front/exterior, top edge up','rotation_credit':False,'mirror_credit':False,
        'model_thickness_mm':THICK_MM,'thickness_note':'Visualization assumption, not confirmed glass specification.',
        'types':types,'pieces':piece_rows,'openings':opening_rows}
(ROOT/'fabrication_data.json').write_bytes(json.dumps(result,indent=2).encode('utf-8'))

# Workbook uses calculated literal values, no unevaluated formulas or cached totals.
wb=Workbook();ws=wb.active;ws.title='Summary'
summary_rows=[['MODULE 1 / STUDY 04',STATUS],['Units','Decimal inches'],
              ['Physical pieces',len(physical)],['Combined geometry/graphic types',len(types)],
              ['Rectangular panels',334],['Solid strips',51],['Roof wedges',37],['Openings (not fabricated)',28],
              ['Rotation / mirroring credit','NONE'],['Model thickness, mm',THICK_MM],
              ['Thickness status','Visualization only. Supplier confirmation required.'],
              ['Cut dimensions','Accepted visible panel outline, including existing joint insets.'],
              ['Manufacturing tolerances','Not specified or approved.'],
              ['Connections / mounting / wiring','Not designed by this package.'],
              ['Colour values','Approximate digital Onyx samples, not manufacturing standards.']]
for row in summary_rows:ws.append(row)
for name,rows in [('Types',type_rows),('Pieces',piece_rows),('Cut vertices',vertex_rows),('Openings',opening_rows)]:
    sh=wb.create_sheet(name);sh.append(list(rows[0]))
    for row in rows:sh.append([row[k] for k in rows[0]])
    sh.freeze_panes='A2';sh.auto_filter.ref=sh.dimensions
    for c in sh[1]:c.font=Font(bold=True,color='FFFFFF');c.fill=PatternFill('solid',fgColor='273742');c.alignment=Alignment(wrap_text=True)
    sh.row_dimensions[1].height=34
    for i,key in enumerate(rows[0],1):
        sh.column_dimensions[sh.cell(1,i).column_letter].width=18 if key not in ('instances','outline_local_in','status','orientation') else 45
        if key in ('colour_a','colour_b'):
            for c in list(sh.columns)[i-1][1:]:
                if c.value in PAL:
                    h=PAL[c.value].lstrip('#');c.fill=PatternFill('solid',fgColor=h)
                    rgb=[int(h[k:k+2],16) for k in (0,2,4)]
                    c.font=Font(color='FFFFFF' if sum(rgb)<400 else '000000')
        if key.endswith('_in') or key.endswith('_sq_in'):
            for row in sh.iter_rows(min_row=2,min_col=i,max_col=i):row[0].number_format='0.0000'
    sh.sheet_properties.pageSetUpPr.fitToPage=True
    sh.page_setup.orientation='landscape';sh.page_setup.paperSize=sh.PAPERSIZE_A3
    sh.page_setup.fitToWidth=1;sh.page_setup.fitToHeight=0
    sh.print_title_rows='1:1'
ws.column_dimensions['A'].width=40;ws.column_dimensions['B'].width=85
ws.freeze_panes='A2'
wb.save(ROOT/'MODULE1_fabrication_schedule.xlsx')

# Geometry draw helpers. The graphic divider is NOT a cut in the physical panel.
def tri(diag,w,h):
    if diag=='slash':return [[(0,h),(w,h),(0,0)],[(0,0),(w,0),(w,h)]]
    assert diag=='backslash'
    return [[(w,0),(w,h),(0,h)],[(0,h),(0,0),(w,0)]]

# Vector PDF: ARCH D 36 x 24 in. Every face is drawn at 3/8 in = 1 ft (1:32).
PAGE_W,PAGE_H=36*72,24*72
pdf_path=ROOT/'MODULE1_fabrication_layout.pdf'
c=canvas.Canvas(str(pdf_path),pagesize=(PAGE_W,PAGE_H),pageCompression=1)
c.setTitle('SuMR 12-1001 / Module 1 / Study 04 preliminary fabrication layout')
c.setAuthor('FNDN / Hermes');c.setSubject('Pattern-specific fabrication planning, not issued for production')
page_number=0;page_titles=[]

def text(x,y,s,size=12,bold=False,colour='#273742',align='left'):
    c.setFont('Helvetica-Bold' if bold else 'Helvetica',size);c.setFillColor(HexColor(colour))
    if align=='center':c.drawCentredString(x,y,str(s))
    elif align=='right':c.drawRightString(x,y,str(s))
    else:c.drawString(x,y,str(s))

def lines(x,y,strings,size=12,leading=19):
    for s in strings:text(x,y,s,size);y-=leading
    return y

def start(title,subtitle,bookmark):
    global page_number
    page_number+=1;page_titles.append(title)
    c.bookmarkPage(bookmark);c.addOutlineEntry(title,bookmark,level=0,closed=False)
    text(55,PAGE_H-48,'SuMR 12-1001 / MODULE 1 / STUDY 04',22,True)
    text(55,PAGE_H-82,title,18,True)
    text(55,PAGE_H-109,subtitle,12)
    c.setStrokeColor(HexColor('#A8B3BA'));c.setLineWidth(0.6);c.line(55,PAGE_H-125,PAGE_W-55,PAGE_H-125)
    text(55,35,STATUS,12,True,colour='#9D5D43')
    text(55,18,'Dimensions in inches. Confirm supplier geometry, thickness, tolerances and connections before release.',10)
    text(PAGE_W-55,28,f'{page_number}',12,align='right')

def polygon(poly,colour,ox,oy,sc,stroke=False):
    path=c.beginPath();path.moveTo(ox+poly[0][0]*sc,oy+poly[0][1]*sc)
    for x,y in poly[1:]:path.lineTo(ox+x*sc,oy+y*sc)
    path.close();c.setFillColor(HexColor(colour));c.setStrokeColor(HexColor('#53626A'))
    c.setLineWidth(0.45);c.drawPath(path,fill=1,stroke=1 if stroke else 0)

def draw_type(t,ox,oy,sc,outline=True,letters=False):
    w,h=t['width_in'],t['height_in']
    if t['kind']=='panel':
        for poly,col in zip(tri(t['diag'],w,h),(t['colour_a'],t['colour_b'])):polygon(poly,PAL[col],ox,oy,sc)
        line=((0,0),(w,h)) if t['diag']=='slash' else ((0,h),(w,0))
        c.setStrokeColor(HexColor('#53626A'));c.setLineWidth(0.35);c.line(ox+line[0][0]*sc,oy+line[0][1]*sc,ox+line[1][0]*sc,oy+line[1][1]*sc)
        if letters:
            for poly,label in zip(tri(t['diag'],w,h),('A','B')):
                px=sum(x for x,y in poly)/3;py=sum(y for x,y in poly)/3
                c.setFillColor(white);c.circle(ox+px*sc,oy+py*sc,9,stroke=0,fill=1)
                text(ox+px*sc,oy+py*sc-4,label,11,True,align='center')
    else:polygon(t['outline'],PAL[t['colour_a']],ox,oy,sc)
    if outline:
        path=c.beginPath();path.moveTo(ox+t['outline'][0][0]*sc,oy+t['outline'][0][1]*sc)
        for x,y in t['outline'][1:]:path.lineTo(ox+x*sc,oy+y*sc)
        path.close();c.setStrokeColor(HexColor('#273742'));c.setLineWidth(0.5);c.drawPath(path,stroke=1,fill=0)

def dim_horizontal(x0,x1,y,label):
    c.setStrokeColor(HexColor('#64767F'));c.setLineWidth(0.4);c.line(x0,y,x1,y)
    for x in (x0,x1):c.line(x,y-5,x,y+5)
    text((x0+x1)/2,y-15,label,10,align='center')

def draw_face(face,ox,oy,sc,tags=False):
    mine=[p for p in physical if p['face']==face]
    for p in mine:
        t=T[mapping[p['code']]];g=geom[p['code']]
        x,y=ox+float(g['x'])*sc,oy+float(g['y'])*sc
        draw_type(t,x,y,sc)
        if tags:
            w,h=t['width_in']*sc,t['height_in']*sc
            if p['kind']=='wedge':continue
            cx,cy=x+w/2,y+h/2
            c.saveState();c.translate(cx,cy)
            if w<32:
                c.rotate(90)
                caption=p['code']+' / '+t['type_id']
                boxw=stringWidth(caption,'Helvetica',8)+8;boxh=11
                assert boxh<w and boxw<h, (p['code'],w,h)
                c.setFillColor(Color(1,1,1,alpha=0.92));c.rect(-boxw/2,-boxh/2,boxw,boxh,stroke=0,fill=1)
                text(0,-2.5,caption,8,align='center')
            else:
                boxw=max(51,stringWidth(p['code'],'Helvetica',8)+8);boxh=25
                c.setFillColor(Color(1,1,1,alpha=0.92));c.rect(-boxw/2,-boxh/2,boxw,boxh,stroke=0,fill=1)
                text(0,3,p['code'],8,align='center');text(0,-8,t['type_id'],9,True,align='center')
            c.restoreState()
    for p in openings:
        if p['face']!=face:continue
        c.setFillColor(HexColor('#30373E'));c.rect(ox+p['x0']*sc,oy+p['y0']*sc,(p['x1']-p['x0'])*sc,(p['y1']-p['y0'])*sc,stroke=0,fill=1)
        if tags:
            left,bottom=ox+p['x0']*sc,oy+p['y0']*sc
            width,height=(p['x1']-p['x0'])*sc,(p['y1']-p['y0'])*sc
            c.setStrokeColor(HexColor('#ADB7BE'));c.setLineWidth(0.5)
            c.line(left,bottom,left+width,bottom+height);c.line(left,bottom+height,left+width,bottom)
            cx=ox+(p['x0']+p['x1'])/2*sc;cy=oy+(p['y0']+p['y1'])/2*sc
            c.setFillColor(HexColor('#30373E'));c.rect(cx-24,cy-15,48,29,stroke=0,fill=1)
            text(cx,cy+2,p['code'],8,colour='#FFFFFF',align='center')
            text(cx,cy-11,'OPEN',9,True,colour='#FFFFFF',align='center')
    if tags:
        wedges=sorted([p for p in mine if p['kind']=='wedge'],key=lambda p:geom[p['code']]['x'])
        roof=max((max(y for x,y in p['poly']) for p in wedges),default=216)
        for i,p in enumerate(wedges):
            g=geom[p['code']];t=T[mapping[p['code']]]
            cx=ox+(float(g['x'])+t['width_in']/2)*sc
            py=oy+sum(y for x,y in p['poly'])/len(p['poly'])*sc
            label_y=oy+roof*sc+28+(i%2)*28
            c.setStrokeColor(HexColor('#64767F'));c.setLineWidth(0.4);c.line(cx,py,cx,label_y-7)
            c.setFillColor(HexColor('#273742'));c.circle(cx,py,0.6,stroke=0,fill=1)
            text(cx,label_y,p['code'],8,align='center');text(cx,label_y-11,t['type_id'],8,True,align='center')

start('PACKAGE INDEX / QUANTITIES / FABRICATION BASIS','ARCH D 36 x 24 in / all four faces / no rotation or mirroring credit','overview')
y=PAGE_H-170
text(60,y,f'{len(physical)} physical pieces in {len(types)} combined geometry/graphic types',18,True)
y-=40
headers=['FACE','PANELS','STRIPS','WEDGES','PHYSICAL TOTAL','TYPES ON FACE','OPENINGS (REFERENCE)']
xs=[60,250,450,650,850,1130,1400]
for x,h in zip(xs,headers):text(x,y,h,12,True)
y-=27
for f in ORDER:
    vals=[NAMES[f],face_counts[f].get('panel',0),face_counts[f].get('strip',0),face_counts[f].get('wedge',0),sum(face_counts[f].values()),face_types[f],sum(p['face']==f for p in openings)]
    for x,v in zip(xs,vals):text(x,y,v,12)
    y-=25
vals=['TOTAL',334,51,37,len(physical),str(len(types))+' (unique)',len(openings)]
for x,v in zip(xs,vals):text(x,y,v,12,True)
text(60,y-29,'Face type counts overlap. The module total is deduplicated by exact installed geometry/graphic configuration.',11)
ox=60;oy=PAGE_H-615;sc=(PAGE_W-120)/u
for f in ORDER:
    draw_face(f,ox+offsets[f]*sc,oy,sc)
    text(ox+offsets[f]*sc+5,oy+240*sc,NAMES[f],11,True)
    if f!='S':
        x=ox+offsets[f]*sc;c.setStrokeColor(HexColor('#9D5D43'));c.line(x,oy-5,x,oy+240*sc)
text(60,oy-24,'UNFOLDED OVERVIEW / schematic size / order S - E - N - W / W closes back to S',11)
y=oy-77
notes=[
    '01  Source: verified Study 04 perimeter_pieces.json and its matching Blender scene.',
    '02  Each regular panel is one rectangle with one corner-to-corner graphic divider and exactly two front-colour regions.',
    '03  P = rectangular panel type; S = solid infill/strip type; G = roof-wedge type. Instance IDs are unchanged.',
    '04  Type grouping includes kind, actual cut polygon, diagonal and ordered A/B colours. No rotation or reflection credit.',
    '05  Dimensions describe accepted visible model outlines after joint insets, not a supplier-approved laminated glass design.',
    '06  Rectangular panel joints are 1/2 in. Opening-adjacent strip edges follow the accepted drawing, not a blanket inset rule.',
    '07  Roof wedges retain the accepted outline: existing end insets and raised base; no second joint deduction is made.',
    '08  6 mm is modeled visualization depth only. Final glass/assembly thickness, edge finish and tolerances are unconfirmed.',
    '09  A and B follow the exterior/front view, top edge up: slash A=NW, B=SE; backslash A=NE, B=SW.',
    '10  Digital colour samples are approximate. Specify manufacturer colour names; confirm physical samples before release.',
    '11  Mounting, frames, drilling, connections, corner details, electrical wiring, loads and thermal movements are not designed here.',
    '12  Quantities are net installed pieces only. No spares, waste, nesting, manufacturing-cost or interchangeability claim.',
    '13  Openings are reference-only and excluded from all physical-piece and type quantities.',
    '14  Check substrate/module dimensions and approve supplier shop drawings before production. Do not scale the PDF for cutting.',
    '15  Coordinate precision of 0.0001 in identifies archived geometry; it is not an approved manufacturing tolerance.'
]
y=lines(60,y,notes,size=12,leading=25)
text(60,y-15,'PACKAGE CONTENTS',14,True)
lines(60,y-45,['Four coded face elevations: 3/8 in = 1 ft (1:32) when printed on ARCH D without scaling.',
              'One detail per combined geometry/graphic type, with quantities, exterior orientation and normalized cut vertices.',
              'Full installation index, workbook, type/piece/vertex CSVs and a 1:1 inch DXF with type blocks and installed instances.'],12,24)
# Palette legend, exact material names.
ly=190
for i,(name,h) in enumerate(PAL.items()):
    x=60+(i%6)*405;yy=ly-(i//6)*35;c.setFillColor(HexColor(h));c.rect(x,yy-4,26,18,fill=1,stroke=0)
    text(x+35,yy,name,11)
c.showPage()

for f in ORDER:
    mine=[p for p in physical if p['face']==f]
    start(f'{NAMES[f]} / CODED INSTALLATION ELEVATION',
          f'Exterior/front view; top edge up / 3/8 in = 1 ft (1:32) / {D["faces"][f]:.4f} in face width',f'face_{f}')
    sc=72/32;ox=(PAGE_W-D['faces'][f]*sc)/2;oy=850
    draw_face(f,ox,oy,sc,tags=True)
    dim_horizontal(ox,ox+D['faces'][f]*sc,oy-40,f'{D["faces"][f]:.4f} in overall drawing width')
    text(ox,oy-80,'UP / exterior view. Panels: instance over type. Narrow pieces: rotated INSTANCE / TYPE. Crossed dark areas: OPENINGS.',12,True)
    for row in range(5):
        y=oy+row*54*sc;c.setStrokeColor(HexColor('#A8B3BA'));c.setLineWidth(0.35);c.line(ox-18,y,ox-5,y)
        text(ox-25,y-3,f'{row*54:g}',10,align='right')
    wedges_on_face=[p for p in mine if p['kind']=='wedge']
    if wedges_on_face:
        roof=max(y for p in wedges_on_face for x,y in p['poly'])
        y=oy+roof*sc;c.setStrokeColor(HexColor('#A8B3BA'));c.line(ox-18,y,ox-5,y)
        text(ox-25,y-3,fmt(roof),10,align='right')
    text(60,700,f'FACE TOTAL: {len(mine)} pieces / {face_types[f]} combined types / '+str(sum(p['face']==f for p in openings))+' opening references',16,True)
    lines(60,655,[
        'Cut sizes and exact colour assignments are in the type catalogue and full installation index.',
        'Panel type dimensions include accepted joint insets. Do not deduct the joint twice.',
        'Strip types remain solid; the short E-door infill inherits its left horizontal neighbour.',
        'The diagonal is a graphic/material boundary within one panel, not a cut that makes two separate panels.',
        'Wedge type details include their entire normalized polygon, not just a width/height bounding box.',
        'All four corner colour profiles are continuous, including the last WEST to first SOUTH join.'
    ],12,27)
    text(60,449,'TYPE KEY: P = rectangular panel / S = solid strip or infill / G = roof wedge. Source ID numbering gaps are intentional.',12)
    text(60,425,'MANUFACTURER REVIEW REQUIRED',14,True)
    lines(60,390,['Confirm actual cut sizes, glass build-up, colour samples, mounting orientation and corner details.',
                  'No connection or drilling geometry has been supplied; no piece may be rotated or mirrored by assumption.',
                  'This sheet locates the verified pattern. It is not a released shop drawing or structural/electrical design.'],12,27)
    text(60,275,'OPENING REFERENCE SIZES / NOT FABRICATED / INCHES',12,True)
    refs=sorted([p for p in openings if p['face']==f],key=lambda p:(p['x0'],p['y0']))
    for j,p in enumerate(refs):
        bx=60+(j//7)*1220;by=230-(j%7)*21
        if j%7==0:
            for px,caption in zip((0,180,350,520,690),('ID','X0','Y0','WIDTH','HEIGHT')):text(bx+px,253,caption,10,True)
        for px,value in zip((0,180,350,520,690),(p['code'],fmt(p['x0']),fmt(p['y0']),fmt(p['x1']-p['x0']),fmt(p['y1']-p['y0']))):text(bx+px,by,value,11)
    c.showPage()

# Type detail cards: 6 columns x 4 rows, 24 types per sheet.
cols,rows=6,4;cw=(PAGE_W-110)/cols;ch=360
for page_start in range(0,len(types),cols*rows):
    subset=types[page_start:page_start+cols*rows]
    start('TYPE CATALOGUE / '+subset[0]['type_id']+' TO '+subset[-1]['type_id'],
          'Exterior/front view; arrows indicate UP / details diagrammatic / dimensions and vertex coordinates govern',f'types_{page_start}')
    for i,t in enumerate(subset):
        x=55+(i%cols)*cw;top=PAGE_H-150-(i//cols)*ch
        c.setStrokeColor(HexColor('#CED5D9'));c.setLineWidth(0.5);c.rect(x,top-ch+8,cw-8,ch-12,stroke=1,fill=0)
        text(x+10,top-22,t['type_id'],16,True)
        text(x+cw-20,top-22,f'QTY {t["quantity"]}',13,True,align='right')
        text(x+10,top-44,t['kind'].upper()+f' / {fmt(t["width_in"])} x {fmt(t["height_in"])} in',11)
        text(x+10,top-62,'FRONT / TOP EDGE UP / no rotation or mirror credit',10)
        scale=min(2.5,(cw-105)/max(t['width_in'],1),145/max(t['height_in'],1))
        sx=x+60;sy=top-210
        vertical_factor=1.0
        if t['kind']=='wedge':
            vertical_factor=90/(t['height_in']*scale)
            display=dict(t);display['outline']=[[px,py*vertical_factor] for px,py in t['outline']]
            display['height_in']=t['height_in']*vertical_factor
            draw_type(display,sx,sy,scale,letters=True)
            text(x+10,top-82,'Diagram vertically enlarged; coordinates govern.',9)
        else:draw_type(t,sx,sy,scale,letters=True)
        dim_horizontal(sx,sx+t['width_in']*scale,sy-12,fmt(t['width_in']))
        c.saveState();c.translate(sx-18,sy+t['height_in']*scale*vertical_factor/2);c.rotate(90)
        text(0,0,fmt(t['height_in']),10,align='center');c.restoreState()
        # UP arrow outside the cut outline.
        ax=x+cw-42;ay=top-120;c.setStrokeColor(HexColor('#273742'));c.setLineWidth(0.7);c.line(ax,ay-22,ax,ay)
        c.line(ax,ay,ax-4,ay-6);c.line(ax,ay,ax+4,ay-6);text(ax,ay+7,'UP',9,True,align='center')
        if t['kind']=='panel':
            position='A=NW / B=SE' if t['diag']=='slash' else 'A=NE / B=SW'
            yy=sy-51
            text(x+10,yy,t['diag'].upper()+' / '+position,10)
            text(x+10,yy-18,'A: '+t['colour_a'],11)
            text(x+10,yy-36,'B: '+t['colour_b'],11)
            text(x+10,yy-57,'/'.join(f'{f}:{t["by_face"][f]}' for f in ORDER)+' / units',10)
            ids=', '.join(t['occurrences'][:4])+(' ...' if len(t['occurrences'])>4 else '')
            text(x+10,yy-75,ids,9)
        else:
            text(x+10,sy-51,'SOLID: '+t['colour_a'],11)
            if t['kind']=='wedge':
                text(x+10,sy-69,'CUT VERTICES (local inches, CCW):',9,True)
                for vi,(vx,vy) in enumerate(t['outline']):text(x+10,sy-84-vi*11,f'V{vi+1}: {fmt(vx)}, {fmt(vy)}',9)
                for vi,(vx,vy) in enumerate(t['outline']):text(sx+vx*scale,sy+vy*scale*vertical_factor+4,f'V{vi+1}',7,align='center')
            else:
                text(x+10,sy-71,'/'.join(f'{f}:{t["by_face"][f]}' for f in ORDER)+' / units',10)
                text(x+10,sy-91,', '.join(t['occurrences'][:4])+(' ...' if len(t['occurrences'])>4 else ''),9)
    c.showPage()

# Full instance index: every physical piece exactly once, with orientation/colour identifiers.
headers=['INSTANCE','FACE','TYPE','KIND','CUT W','CUT H','CUT X','CUT Y','DIAGONAL','COLOUR A','COLOUR B']
colx=[55,180,250,340,490,610,735,870,1010,1210,1455]
for at in range(0,len(piece_rows),85):
    sub=piece_rows[at:at+85]
    start('FULL INSTALLATION INDEX / '+str(at+1)+' TO '+str(at+len(sub)),
          'Coordinates in each face exterior view / cut origin = minimum x/y of the actual cut polygon / inches',f'index_{at}')
    y=PAGE_H-152
    for x,h in zip(colx,headers):text(x,y,h,10,True)
    y-=24
    for ri,r in enumerate(sub):
        if ri%2==0:c.setFillColor(HexColor('#F0F3F4'));c.rect(50,y-4,PAGE_W-100,17,fill=1,stroke=0)
        vals=[r['instance_id'],r['face'],r['type_id'],r['kind'],fmt(r['cut_width_in']),fmt(r['cut_height_in']),fmt(r['cut_origin_x_in']),fmt(r['cut_origin_y_in']),r['diagonal'],r['colour_a'],r['colour_b']]
        for x,v in zip(colx,vals):text(x,y,v,10)
        y-=17
    c.showPage()
c.save()

# True-size DXF blocks and installed layout; never use the legacy 3x type-catalogue scaling.
doc=ezdxf.new('R2013',setup=True)
doc.header['$INSUNITS']=1;doc.header['$MEASUREMENT']=0;doc.header['$LUNITS']=2;doc.header['$LUPREC']=4
for name,col in [('CUT_OUTLINE',7),('GRAPHIC_DIAGONAL',8),('COLOUR_A',7),('COLOUR_B',7),
                 ('INSTALLED_PIECES',7),('TYPE_CATALOGUE',7),('IDENTIFICATION',7),
                 ('OPENING_REFERENCE',8),('DIMENSIONS',8),('CORNER_REFERENCE',1)]:doc.layers.add(name,color=col)
msp=doc.modelspace()

def truecol(name):
    h=PAL[name].lstrip('#');return ezdxf.colors.rgb2int(tuple(int(h[i:i+2],16) for i in (0,2,4)))

def label(space,s,at,height=3,layer='IDENTIFICATION'):
    return space.add_text(str(s),height=height,dxfattribs={'layer':layer}).set_placement(at)
for t in types:
    block=doc.blocks.new('TYPE_'+t['type_id']);poly=t['outline'];w,h=t['width_in'],t['height_in']
    block.add_lwpolyline(poly,close=True,dxfattribs={'layer':'CUT_OUTLINE'})
    if t['kind']=='panel':
        for which,pts,col in zip(('A','B'),tri(t['diag'],w,h),(t['colour_a'],t['colour_b'])):
            hatch=block.add_hatch(color=7,dxfattribs={'layer':'COLOUR_'+which,'true_color':truecol(col)})
            hatch.paths.add_polyline_path(pts,is_closed=True)
        ends=((0,0),(w,h)) if t['diag']=='slash' else ((0,h),(w,0))
        block.add_line(*ends,dxfattribs={'layer':'GRAPHIC_DIAGONAL'})
    else:
        hatch=block.add_hatch(color=7,dxfattribs={'layer':'COLOUR_A','true_color':truecol(t['colour_a'])})
        hatch.paths.add_polyline_path(poly,is_closed=True)
    for tag,pos in [('INSTANCE',(w/2,h/2+2)),('TYPE',(w/2,h/2-2))]:
        if w<14:pos=(w/2,h/2-10 if tag=='INSTANCE' else h/2+10)
        att=block.add_attdef(tag,insert=pos,height=2.5,dxfattribs={'layer':'IDENTIFICATION','rotation':90 if w<14 else 0})
        att.set_placement(pos,align=TextEntityAlignment.MIDDLE_CENTER)
for p in physical:
    g=geom[p['code']];tid=mapping[p['code']]
    ref=msp.add_blockref('TYPE_'+tid,(offsets[p['face']]+float(g['x']),float(g['y'])),
                         dxfattribs={'layer':'INSTALLED_PIECES','xscale':1,'yscale':1,'zscale':1,'rotation':0})
    ref.add_auto_attribs({'INSTANCE':p['code'],'TYPE':tid})
for p in openings:
    ox=offsets[p['face']]
    msp.add_lwpolyline([(ox+p['x0'],p['y0']),(ox+p['x1'],p['y0']),(ox+p['x1'],p['y1']),(ox+p['x0'],p['y1'])],close=True,dxfattribs={'layer':'OPENING_REFERENCE'})
    label(msp,p['code']+' OPENING',(ox+p['x0'],p['y1']+2),height=2.5,layer='OPENING_REFERENCE')
label(msp,'MODULE 1 / STUDY 04 / '+STATUS,(0,330),height=8)
label(msp,'ALL GEOMETRY 1:1 IN INCHES. DIAGONAL = GRAPHIC BOUNDARY, NOT A SEPARATE PANEL CUT.',(0,311),height=5)
label(msp,'NO ROTATION / MIRROR CREDIT. 6 MM MODELED DEPTH IS NOT A CONFIRMED GLASS SPECIFICATION.',(0,298),height=5)
for f in ORDER:
    label(msp,NAMES[f]+f' / {D["faces"][f]:.4f} in',(offsets[f]+5,280),height=6)
    if f!='S':msp.add_line((offsets[f],-8),(offsets[f],247),dxfattribs={'layer':'CORNER_REFERENCE'})
    dim=msp.add_linear_dim(base=(offsets[f],-25),p1=(offsets[f],0),p2=(offsets[f]+D['faces'][f],0),
                           angle=0,dimstyle='EZDXF',override={'dimtxt':3,'dimasz':2.5,'dimdec':4,'dimlfac':1})
    dim.render()
# Catalogue inserts retain unit scale; every detail is dimensioned by exact outline and coordinate CSV.
maxw=max(t['width_in'] for t in types);cellw=maxw+70;cellh=120
label(msp,'TRUE-SIZE TYPE CATALOGUE / TOP EDGE UP / QUANTITIES ARE NET INSTALLED',(0,-105),height=7)
for i,t in enumerate(types):
    x=(i%10)*cellw;y=-240-(i//10)*cellh
    ref=msp.add_blockref('TYPE_'+t['type_id'],(x,y),dxfattribs={'layer':'TYPE_CATALOGUE','xscale':1,'yscale':1,'zscale':1,'rotation':0})
    ref.add_auto_attribs({'INSTANCE':'DETAIL','TYPE':t['type_id']})
    label(msp,f'{t["type_id"]} / QTY {t["quantity"]} / {fmt(t["width_in"])} x {fmt(t["height_in"])} in',(x,y+65),height=3.5)
    label(msp,t['colour_a']+' / '+(t['colour_b'] or 'SOLID')+' / '+t['diag'],(x,y+76),height=2.8)
    if t['kind']=='wedge':
        for vi,(vx,vy) in enumerate(t['outline']):label(msp,f'V{vi+1} {fmt(vx)},{fmt(vy)}',(x+maxw+5,y+vi*8),height=2.5)
dxf_path=ROOT/'MODULE1_fabrication_layout.dxf';doc.saveas(dxf_path)

# Round-trip verification: CSV, workbook, PDF, DXF and independent aggregate reconciliation.
with (ROOT/'MODULE1_piece_schedule.csv').open(encoding='utf-8-sig',newline='') as fp:reread=list(csv.DictReader(fp))
assert len(reread)==422 and len({r['instance_id'] for r in reread})==422
with (ROOT/'MODULE1_type_schedule.csv').open(encoding='utf-8-sig',newline='') as fp:reread_types=list(csv.DictReader(fp))
assert sum(int(t['quantity']) for t in reread_types)==422
assert Counter(r['type_id'] for r in reread)==Counter({t['type_id']:t['quantity'] for t in types})
book=load_workbook(ROOT/'MODULE1_fabrication_schedule.xlsx',data_only=True)
assert book['Pieces'].max_row==423 and book['Types'].max_row==len(types)+1 and book['Openings'].max_row==29
assert len({book['Pieces'].cell(i,1).value for i in range(2,424)})==422
pdf=fitz.open(pdf_path);assert len(pdf)==len(page_titles)
alltext='\n'.join(page.get_text() for page in pdf)
assert '\u2014' not in alltext
assert all(p['code'] in alltext for p in physical)
assert all(p['code'] in alltext for p in openings)
for i,f in enumerate(ORDER,1):
    face_text=pdf[i].get_text()
    assert all(p['code'] in face_text for p in physical+openings if p['face']==f)
assert all(t['type_id'] in alltext for t in types)
for page in pdf:
    assert abs(page.rect.width-PAGE_W)<0.1 and abs(page.rect.height-PAGE_H)<0.1
    for block in page.get_text('dict')['blocks']:
        for line in block.get('lines',[]):
            for span in line['spans']:
                x0,y0,x1,y1=span['bbox'];assert x0>=-0.1 and y0>=-0.1 and x1<=PAGE_W+0.1 and y1<=PAGE_H+0.1,(page.number,span)
# Review images: cover, all faces, first panel type, first wedge type.
review={0,1,2,3,4,5}
for i in range(5,len(pdf)):
    if 'CUT VERTICES' in pdf[i].get_text():review.add(i);break
for i in sorted(review):pdf[i].get_pixmap(matrix=fitz.Matrix(0.8,0.8),alpha=False).save(ROOT/f'REVIEW_page_{i+1:02d}.png')
roundtrip=ezdxf.readfile(dxf_path)
assert roundtrip.header['$INSUNITS']==1
assert not roundtrip.audit().errors
refs=list(roundtrip.modelspace().query('INSERT[layer=="INSTALLED_PIECES"]'))
assert len(refs)==422
for ref in refs:
    assert ref.dxf.xscale==ref.dxf.yscale==ref.dxf.zscale==1 and ref.dxf.rotation==0
    pid=ref.get_attrib_text('INSTANCE');tid=ref.get_attrib_text('TYPE')
    assert mapping[pid]==tid
    source_piece=next(p for p in physical if p['code']==pid);g=geom[pid]
    assert abs(ref.dxf.insert.x-offsets[source_piece['face']]-float(g['x']))<1e-8
    assert abs(ref.dxf.insert.y-float(g['y']))<1e-8
    block=roundtrip.blocks.get('TYPE_'+tid)
    outline=list(block.query('LWPOLYLINE[layer=="CUT_OUTLINE"]'))
    assert len(outline)==1 and outline[0].closed
    actual=[(round(x,4),round(y,4)) for x,y in outline[0].get_points('xy')]
    assert actual==[tuple(v) for v in T[tid]['outline']]
    divider=list(block.query('LINE[layer=="GRAPHIC_DIAGONAL"]'))
    assert len(divider)==(1 if T[tid]['kind']=='panel' else 0)
    t=T[tid]
    if divider:
        ends=((0,0),(t['width_in'],t['height_in'])) if t['diag']=='slash' else ((0,t['height_in']),(t['width_in'],0))
        assert tuple(divider[0].dxf.start)[:2]==ends[0] and tuple(divider[0].dxf.end)[:2]==ends[1]
    hatches=list(block.query('HATCH'))
    assert len(hatches)==(2 if t['kind']=='panel' else 1)
    assert hatches[0].dxf.true_color==truecol(t['colour_a'])
    if t['kind']=='panel':assert hatches[1].dxf.true_color==truecol(t['colour_b'])
assert len(roundtrip.modelspace().query('LWPOLYLINE[layer=="OPENING_REFERENCE"]'))==28
assert sum(sum(t['by_face'].values()) for t in types)==422
assert hashlib.sha256(SRC.read_bytes()).hexdigest()==result['source_sha256']
manifest={'source_sha256':result['source_sha256'],'source_unchanged':True,'piece_counts':dict(Counter(p['kind'] for p in physical)),
          'physical_total':len(physical),'type_counts':dict(Counter(t['kind'] for t in types)),'total_types':len(types),
          'face_piece_counts':face_counts,'face_distinct_type_counts':face_types,
          'openings_excluded':len(openings),'no_rotation_credit':True,'no_mirror_credit':True,
          'full_polygon_type_grouping':True,'catalogue_quantities_sum':sum(t['quantity'] for t in types),
          'dxf_insert_scale':1,'dxf_units':'inches','dxf_installed_piece_inserts':len(refs),
          'pdf_pages':len(pdf),'pdf_page_titles':page_titles,'all_piece_ids_in_pdf':True,
          'xlsx_roundtrip':True,'csv_roundtrip':True,'corner_rows_matched':16,
          'status':STATUS,'model_thickness_note':'6 mm is a visualization assumption, not approved glass thickness.'}
(ROOT/'verification.json').write_bytes(json.dumps(manifest,indent=2).encode('utf-8'))
print(json.dumps({k:v for k,v in manifest.items() if k!='pdf_page_titles'},indent=2))
