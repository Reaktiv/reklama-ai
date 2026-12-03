import json, math
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm

SHEET=(1200,500)
def C(x,y,d): return {'t':'c','x':x,'y':y,'d':d}
def R(x,y,w,h): return {'t':'r','x':x,'y':y,'w':w,'h':h}
WIN=lambda x: R(x,25,80,50)
P=[
 dict(id='P1',name="Taban",w=320,h=320,shape='rect',f=[C(40,60,7),C(40,260,7),C(280,60,7),C(280,260,7)]+[C(120+i*20,110,6) for i in range(5)]+[C(120+i*20,210,6) for i in range(5)],
      note="4 ta Ø7 magnit/bolt uchun; 10 ta Ø6 havo kirishi (ichkaridan to'r)",at=[(370,5)]),
 dict(id='P2',name="Old devor",w=320,h=110,shape='rect',f=[WIN(120)],note="80×50 old kamera oynasi",at=[(695,5)]),
 dict(id='P3',name="Orqa devor",w=320,h=110,shape='rect',f=[WIN(120),C(265,35,38),C(249,19,3.5),C(281,19,3.5),C(249,51,3.5),C(281,51,3.5),C(50,85,12.5)],
      note="80×50 orqa kamera oynasi, Ø38 fan (+4×Ø3.5), Ø12.5 PG7 sal'nik",at=[(695,120)]),
 dict(id='P4',name="Yon devor",w=310,h=110,shape='rect',f=[WIN(115)],note="2 dona, har birida 80×50 yon kamera oynasi",at=[(695,235),(695,350)]),
 dict(id='P5',name="Qopqoq",w=360,h=360,shape='rect',f=[C(35,35,4.5),C(35,325,4.5),C(325,35,4.5),C(325,325,4.5)],
      note="Har tomondan 20 mm chiqib, 4 ta oynaga soyabon bo'ladi; 4×Ø4.5 M4 uchun",at=[(5,5)]),
 dict(id='P6',name="Burchak bloki",w=20,h=20,shape='rect',f=[C(10,10,4.5)],note="16 dona: 4 tadan ustma-ust, 4 ta 20 mm ustun",
      at=[(330+i*25,470) for i in range(16)]),
 dict(id='P7a',name="Kamera tokchasi (tik)",w=100,h=50,shape='rect',f=[],note="4 dona, har kameraga bittadan",at=[(1020,5+i*55) for i in range(4)]),
 dict(id='P7b',name="Kamera tokchasi (asos)",w=100,h=40,shape='rect',f=[],note="4 dona, tabanga yelimlanadi",at=[(1020,225+i*45) for i in range(4)]),
 dict(id='P7c',name="Tokcha uchburchagi",w=40,h=40,shape='tri',f=[],note="8 dona, har tokchaga 2 ta",at=[(1125,5+i*45) for i in range(8)]),
 dict(id='P8',name="Pi plitasi",w=120,h=90,shape='rect',f=[C(31,20.5,2.7),C(89,20.5,2.7),C(31,69.5,2.7),C(89,69.5,2.7)],
      note="Raspberry Pi teshiklari 58×49 mm, M2.5 stoykalar",at=[(330,370)]),
 dict(id='P9a',name="Fan soyaboni (tom)",w=70,h=45,shape='rect',f=[],note="Orqa devorga, fan ustiga",at=[(455,370)]),
 dict(id='P9b',name="Fan soyaboni (yon)",w=45,h=60,shape='tri',f=[],note="2 dona",at=[(530,370),(580,370)]),
 dict(id='P10',name="Mahkamlash tagligi",w=320,h=60,shape='rect',f=[C(60,30,7),C(260,30,7)],note="2 dona, taban ostiga, magnit yoki bolt joyida",at=[(5,370),(5,435)]),
]
# overlap check
boxes=[]
for p in P:
    for (x,y) in p['at']:
        boxes.append((p['id'],x,y,x+p['w'],y+p['h']))
for i,a in enumerate(boxes):
    assert a[3]<=SHEET[0]-3 and a[4]<=SHEET[1]-3, a
    for b in boxes[i+1:]:
        if a[1]<b[3]+3 and b[1]<a[3]+3 and a[2]<b[4]+3 and b[2]<a[4]+3: raise SystemExit(f"overlap {a} {b}")
area=sum(p['w']*p['h']*(0.5 if p['shape']=='tri' else 1)*len(p['at']) for p in P)
print('area m2',area/1e6,'mass g',area*5/1000*0.55,'pieces',sum(len(p['at']) for p in P))

def shape_path(p,x,y):
    w,h=p['w'],p['h']
    if p['shape']=='tri': return f"M{x} {y}h{w}L{x} {y+h}Z"
    return f"M{x} {y}h{w}v{h}h{-w}Z"

def svg(full=True):
    W,H=SHEET
    o=[]
    if full:
        o.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}mm" height="{H}mm" viewBox="0 0 {W} {H}">')
        o.append('<style>.cut{fill:none;stroke:#e6261f;stroke-width:.3}.hole{fill:none;stroke:#e6261f;stroke-width:.3}.lbl{font:600 9px sans-serif;fill:#0a5cff}.dim{font:7px sans-serif;fill:#0a5cff}.sheet{fill:none;stroke:#999;stroke-width:.3;stroke-dasharray:4 3}</style>')
    else:
        o.append(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-6 -6 {W+12} {H+12}" id="sheetSvg" role="img" aria-label="Foamex kesish chizmasi">')
    o.append(f'<rect class="sheet" x="0" y="0" width="{W}" height="{H}"/>')
    for p in P:
        for k,(x,y) in enumerate(p['at']):
            o.append(f'<g class="pc" data-id="{p["id"]}">')
            o.append(f'<path class="cut" d="{shape_path(p,x,y)}"/>')
            for f in p['f']:
                if f['t']=='c': o.append(f'<circle class="hole" cx="{x+f["x"]}" cy="{y+f["y"]}" r="{f["d"]/2}"/>')
                else: o.append(f'<rect class="hole" x="{x+f["x"]}" y="{y+f["y"]}" width="{f["w"]}" height="{f["h"]}"/>')
            small=p['w']<60
            mid=not small and (p['w']<150 or p['h']<80)
            if p['shape']=='tri':
                tx,ty=x+p['w']*.3,y+p['h']*.32
                o.append(f'<text class="lbl" x="{tx}" y="{ty}" text-anchor="middle">{p["id"]}</text>')
            elif small:
                o.append(f'<text class="dim" x="{x+p["w"]/2}" y="{y+p["h"]-2.5}" text-anchor="middle">{p["id"]}</text>')
            elif mid:
                o.append(f'<text class="lbl" x="{x+p["w"]/2}" y="{y+p["h"]/2}" text-anchor="middle">{p["id"]}</text>')
                o.append(f'<text class="dim" x="{x+p["w"]/2}" y="{y+p["h"]/2+10}" text-anchor="middle">{p["w"]}×{p["h"]}</text>')
            else:
                cx=x+p['w']/2; cy=y+p['h']/2
                if p['id']=='P2': cy=y+p['h']-12
                if p['id']=='P3': cx=x+80
                o.append(f'<text class="lbl" x="{cx}" y="{cy}" text-anchor="middle">{p["id"]} {p["name"]}</text>')
                o.append(f'<text class="dim" x="{cx}" y="{cy+10}" text-anchor="middle">{p["w"]} × {p["h"]} mm</text>')
            o.append('</g>')
    o.append('</svg>')
    return '\n'.join(o)

open('foamex-kesish-1x1.svg','w').write(svg(True))
open('sheet-inline.svg','w').write(svg(False))
json.dump([{k:v for k,v in p.items()} for p in P],open('panels.json','w'))

# ---- tiled A4 PDF at 1:1
pw,ph=A4; margin=10*mm
tw,th=(pw-2*margin)/mm,(ph-2*margin)/mm  # tile size in mm
ov=0
nx=math.ceil(SHEET[0]/tw); ny=math.ceil(SHEET[1]/th)
c=canvas.Canvas('foamex-kesish-A4.pdf',pagesize=A4)
c.setTitle('Foamex korpus - kesish shabloni 1:1')
# cover page
c.setFont('Helvetica-Bold',18);c.drawString(margin,ph-margin-10*mm,'Foamex korpus v4 (4 kamera) - kesish shabloni 1:1')
c.setFont('Helvetica',11)
lines=[f'Material: 5 mm foamex (PVC kopik list), list {SHEET[0]}x{SHEET[1]} mm.',
 f'Sahifalar: {nx} ustun x {ny} qator = {nx*ny} ta A4. Har sahifada qaysi joy ekani yozilgan.',
 'Chop etish: "Actual size / 100%" (masshtablashsiz). Pastdagi 50 mm kvadratni chizg\'ich bilan tekshiring.',
 'Sahifalarni kesish chizig\'i (kulrang ramka) bo\'yicha qirqib, yonma-yon yopishtiring.',
 'Qizil chiziq - kesish. Ko\'k yozuv - detal raqami (sayt jadvalidagi P1...P10).']
for i,l in enumerate(lines): c.drawString(margin,ph-margin-22*mm-i*7*mm,l)
c.setStrokeColorRGB(0,0,0);c.rect(margin,margin+40*mm,50*mm,50*mm);c.drawString(margin,margin+33*mm,'50 x 50 mm tekshiruv kvadrati')
# overview mini map
sc=(pw-2*margin)/SHEET[0]*0.95
ox,oy=margin,ph-margin-75*mm
c.setFont('Helvetica',7)
for p in P:
    for (x,y) in p['at']:
        c.setStrokeColorRGB(.9,.15,.12)
        if p['shape']=='tri':
            pa=c.beginPath();pa.moveTo(ox+x*sc,oy-y*sc);pa.lineTo(ox+(x+p['w'])*sc,oy-y*sc);pa.lineTo(ox+x*sc,oy-(y+p['h'])*sc);pa.close();c.drawPath(pa)
        else: c.rect(ox+x*sc,oy-(y+p['h'])*sc,p['w']*sc,p['h']*sc)
c.setStrokeColorRGB(.5,.5,.5)
for i in range(nx):
    for j in range(ny):
        c.rect(ox+i*tw*sc,oy-min((j+1)*th,SHEET[1])*sc,min(tw,SHEET[0]-i*tw)*sc,(min((j+1)*th,SHEET[1])-j*th)*sc)
        c.setFillColorRGB(.4,.4,.4);c.drawString(ox+i*tw*sc+2,oy-j*th*sc-8,f'{chr(65+j)}{i+1}');c.setFillColorRGB(0,0,0)
c.showPage()
for j in range(ny):
    for i in range(nx):
        x0,y0=i*tw,j*th
        def T(x,y): return (margin+(x-x0)*mm, ph-margin-(y-y0)*mm)
        c.saveState()
        pth=c.beginPath();pth.rect(margin,margin,tw*mm,th*mm);c.clipPath(pth,stroke=0)
        c.setStrokeColorRGB(.6,.6,.6);c.setDash(4,3);c.setLineWidth(.6)
        sx,sy=T(0,0);c.rect(sx,sy-SHEET[1]*mm,SHEET[0]*mm,SHEET[1]*mm)
        c.setDash();c.setLineWidth(.5)
        for p in P:
            for (x,y) in p['at']:
                c.setStrokeColorRGB(.9,.15,.12)
                pa=c.beginPath();a=T(x,y);pa.moveTo(*a)
                if p['shape']=='tri': pa.lineTo(*T(x+p['w'],y));pa.lineTo(*T(x,y+p['h']))
                else: pa.lineTo(*T(x+p['w'],y));pa.lineTo(*T(x+p['w'],y+p['h']));pa.lineTo(*T(x,y+p['h']))
                pa.close();c.drawPath(pa)
                for f in p['f']:
                    if f['t']=='c': cc=T(x+f['x'],y+f['y']);c.circle(cc[0],cc[1],f['d']/2*mm)
                    else: tl=T(x+f['x'],y+f['y']+f['h']);c.rect(tl[0],tl[1],f['w']*mm,f['h']*mm)
                c.setFillColorRGB(.04,.36,1)
                if p['w']>=150 and p['h']>=80 and p['shape']!='tri':
                    t=T(x+8,y+12);c.setFont('Helvetica-Bold',10);c.drawString(t[0],t[1],f"{p['id']} {p['name'].replace(chr(39),'')}");c.setFont('Helvetica',8);c.drawString(t[0],t[1]-11,f"{p['w']} x {p['h']} mm")
                else:
                    t=T(x+2,y+7);c.setFont('Helvetica-Bold',7);c.drawString(t[0],t[1],p['id']+('' if p['w']<40 else f"  {p['w']}x{p['h']}"))
                c.setFillColorRGB(0,0,0)
        c.restoreState()
        c.setStrokeColorRGB(.75,.75,.75);c.setLineWidth(.3);c.rect(margin,margin,tw*mm,th*mm)
        c.setFont('Helvetica',8);c.setFillColorRGB(.3,.3,.3)
        c.drawString(margin,margin-6*mm,f"Varaq {chr(65+j)}{i+1}  (ustun {i+1}/{nx}, qator {j+1}/{ny})  -  1:1, 100% da chop eting")
        c.showPage()
c.save()
print('tiles',nx,ny,tw,th)
