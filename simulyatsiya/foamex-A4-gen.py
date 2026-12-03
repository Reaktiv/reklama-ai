from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import glob
# Unicode font for Uzbek apostrophes / ×
fp=[f for f in glob.glob('/usr/share/fonts/**/DejaVuSans.ttf',recursive=True)]
fb=[f for f in glob.glob('/usr/share/fonts/**/DejaVuSans-Bold.ttf',recursive=True)]
F,FB='Helvetica','Helvetica-Bold'
if fp and fb:
    pdfmetrics.registerFont(TTFont('DV',fp[0]));pdfmetrics.registerFont(TTFont('DVB',fb[0]));F,FB='DV','DVB'
SW,SH=210,297
def C(x,y,d): return ('c',x,y,d)
def R(x,y,w,h): return ('r',x,y,w,h)
WIN=lambda x:R(x,25,80,50)
PART={
 'P1':("Taban",210,210,'rect',[C(35,40,7),C(35,170,7),C(175,40,7),C(175,170,7)]+[R(75,50,60,12),R(75,148,60,12)]),
 'P2':("Old devor",210,110,'rect',[WIN(65)]),
 'P3':("Orqa devor",210,110,'rect',[WIN(65),R(167,22,26,26),C(164,19,3.5),C(196,19,3.5),C(164,51,3.5),C(196,51,3.5),R(24,79,12,12)]),
 'P4':("Yon devor",200,110,'rect',[WIN(60)]),
 'P5':("Qopqoq",210,210,'rect',[C(15,15,4.5),C(15,195,4.5),C(195,15,4.5),C(195,195,4.5)]),
 'P6':("Blok",20,20,'rect',[C(10,10,4.5)]),
 'P7a':("Kamera tokchasi (tik)",90,50,'rect',[]),
 'P7b':("Kamera tokchasi (asos)",90,35,'rect',[]),
 'P7c':("Uchburchak",35,35,'tri',[]),
 'P8':("Pi plitasi",110,80,'rect',[C(26,15.5,2.7),C(84,15.5,2.7),C(26,64.5,2.7),C(84,64.5,2.7)]),
 'P9a':("Fan soyaboni",50,40,'rect',[]),
 'P9b':("Fan soyaboni yoni",40,50,'tri',[]),
 'P10':("Taglik",210,50,'rect',[C(25,40,7),C(25,170,7)]),
 'P11':("Oyna soyaboni",100,25,'rect',[]),
}
# P10 holes: along its length (y of sheet when 210 long horizontally) -> holes at x=40,170, y=25
PART['P10']=("Taglik",210,50,'rect',[C(40,25,7),C(170,25,7)])
SHEETS=[
 [('P1',0,0),('P10',0,213),('P11',0,266),('P11',105,266)],
 [('P5',0,0),('P10',0,213),('P11',0,266),('P11',105,266)],
 [('P2',0,0),('P3',0,113),('P7a',0,226),('P7a',93,226),('P6',188,226),('P6',188,249),('P6',188,272)],
 [('P4',0,0),('P4',0,113),('P7a',0,226),('P7a',93,226),('P6',188,226),('P6',188,249),('P6',188,272)],
 [('P8',0,0)]+[('P7b',113,y) for y in (0,38,76,114)]+[('P9a',0,83),('P9b',53,83),('P9b',0,126)]
   +[('P7c',x,180) for x in (0,38,76,114,152)]+[('P7c',x,218) for x in (0,38,76)]+[('P6',114,218),('P6',137,218)]+[('P6',i*23,256) for i in range(8)],
]
# checks
from collections import Counter
cnt=Counter(p for s in SHEETS for p,_,_ in s)
print(cnt)
for si,s in enumerate(SHEETS):
    bx=[(p,x,y,x+PART[p][1],y+PART[p][2]) for p,x,y in s]
    for b in bx: assert b[3]<=SW and b[4]<=SH,(si,b)
    for i,a in enumerate(bx):
        for b in bx[i+1:]:
            assert not(a[1]<b[3]+2 and b[1]<a[3]+2 and a[2]<b[4]+2 and b[2]<a[4]+2),(si,a,b)
area=sum(PART[p][1]*PART[p][2]*(.5 if PART[p][3]=='tri' else 1) for s in SHEETS for p,_,_ in s)
print('area',area/1e6,'sheets used',len(SHEETS),'fill',area/(len(SHEETS)*SW*SH))

c=canvas.Canvas('foamex-A4-shablon.pdf',pagesize=A4);c.setTitle('Foamex korpus - A4 varaqlar uchun 1:1 shablon')
pw,ph=A4
def T(x,y): return (x*mm, ph-y*mm)
# cover
c.setFont(FB,17);c.drawString(15*mm,ph-20*mm,"4 kamerali korpus: A4 foamex uchun shablon")
c.setFont(F,10.5)
L=["Uyda pichoq bilan kesishga moslangan: katta aylana teshiklar to'rtburchakka almashtirilgan. Kichik doiralar (Ø3–7) faqat belgi: ularni qizdirilgan mix yoki bigiz bilan teshing.","Material: 5 mm foamex, A4 (210×297 mm) — 5 varaq kerak, 5 tasi zaxirada qoladi.",
"Korpus tashqi o'lchami: 210 × 210 × 120 mm (qopqoq bilan). 4 ta 80×50 oyna, har tomonda bittadan.",
"Chop etish: \"Haqiqiy o'lcham / 100%\" (masshtablashsiz). Pastdagi 50 mm kvadratni chizg'ich bilan tekshiring.",
"Har bir keyingi sahifa = bitta foamex varaq. Qog'ozni varaq ustiga, burchaklarini aniq to'g'rilab, skotch bilan qotiring.",
"Printer chetdan ~5 mm ni chop etmaydi: detallar varaq chetiga taqalgan joyda chiziq yo'q — u yerda varaq cheti kesish chizig'i.",
"Devorlarda oyna tepaga yaqin: \"↑ TEPA\" yozuvi qopqoq tomoni. Qizil chiziq — kesish. Doira va to'rtburchak — teshik. Ko'k yozuv — detal raqami.",
"Avval qog'ozni foamexdan o'lchab ko'ring: varaq 210×297 dan kichik bo'lsa, ayting — o'lchamni moslab beraman."]
y=32
from reportlab.lib.utils import simpleSplit
for l in L:
    for ln in simpleSplit(l,F,10.5,180*mm): c.drawString(15*mm,ph-y*mm,ln);y+=5.2
    y+=1.6
y+=4;c.setFont(FB,11);c.drawString(15*mm,ph-y*mm,"Detallar");y+=6;c.setFont(F,9.5)
rows=[(p,PART[p][0],f"{PART[p][1]}×{PART[p][2]}",cnt[p]) for p in PART]
for p,n,d,q in rows:
    c.drawString(15*mm,ph-y*mm,p);c.drawString(30*mm,ph-y*mm,n);c.drawString(90*mm,ph-y*mm,d+(" (uchburchak)" if PART[p][3]=='tri' else ""));c.drawString(140*mm,ph-y*mm,f"{q} dona");y+=5
c.setLineWidth(.6);c.rect(15*mm,ph-(y+60)*mm,50*mm,50*mm);c.drawString(15*mm,ph-(y+65)*mm,"50 × 50 mm tekshiruv kvadrati")
c.showPage()
for si,s in enumerate(SHEETS):
    c.setLineWidth(.5)
    for p,x,y in s:
        n,w,h,sh,f=PART[p]
        c.setStrokeColorRGB(.9,.15,.12)
        pa=c.beginPath();pa.moveTo(*T(x,y))
        if sh=='tri':pa.lineTo(*T(x+w,y));pa.lineTo(*T(x,y+h))
        else:pa.lineTo(*T(x+w,y));pa.lineTo(*T(x+w,y+h));pa.lineTo(*T(x,y+h))
        pa.close();c.drawPath(pa)
        for g in f:
            if g[0]=='c':cx,cy=T(x+g[1],y+g[2]);c.circle(cx,cy,g[3]/2*mm);c.line(cx-1.5*mm,cy,cx+1.5*mm,cy);c.line(cx,cy-1.5*mm,cx,cy+1.5*mm)
            else:tl=T(x+g[1],y+g[2]+g[4]);c.rect(tl[0],tl[1],g[3]*mm,g[4]*mm)
        c.setFillColorRGB(.04,.36,1)
        if w>=100 and h>=50 and sh!='tri':
            t=T(x+w/2,y+h/2+(14 if p in('P2','P3','P4') else 0) if p in('P2','P3','P4') else y+h/2)
            t=T(x+w/2, y+h-10 if p in('P2','P3','P4') else y+h/2)
            c.setFont(FB,11);c.drawCentredString(t[0],t[1],f"{p} {n}");c.setFont(F,8.5);c.drawCentredString(t[0],t[1]-11,f"{w}×{h} mm")
            if p in('P1','P5','P2','P4'):c.setFont(F,8);c.drawCentredString(t[0],t[1]-21,f"{si+1}-varaq")
            if p in('P2','P3','P4'):tt=T(x+w/2,y+12);c.setFont(FB,8);c.drawCentredString(tt[0],tt[1],'↑ TEPA (qopqoq tomoni)')
        elif sh=='tri':
            t=T(x+w*.28,y+h*.35);c.setFont(FB,7);c.drawString(t[0],t[1],p)
        else:
            t=T(x+w/2,y+h/2+1.5);c.setFont(FB,7 if w<30 else 9);c.drawCentredString(t[0],t[1],p)
            if w>=40:c.setFont(F,7);c.drawCentredString(t[0],t[1]-9,f"{w}×{h}")
        c.setFillColorRGB(0,0,0)
    c.showPage()
c.save()
