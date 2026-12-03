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
 '1':("Taban",210,210,'rect',[R(75,150,60,12)]),
 '2':("Old devor",210,110,'rect',[WIN(65)]),
 '3':("Orqa devor",210,110,'rect',[WIN(65),R(167,22,26,26),R(24,79,12,12)]),
 '4':("Yon devor",200,110,'rect',[WIN(60)]),
 '5':("Qopqoq",210,210,'rect',[]),
 '6':("Kamera tagligi",90,55,'rect',[]),
}
SHEETS=[
 [('1',0,0),('6',0,213),('6',100,213)],
 [('5',0,0),('6',0,213),('6',100,213)],
 [('2',0,0),('3',0,113)],
 [('4',0,0),('4',0,113)],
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

c=canvas.Canvas('foamex-A4-sodda.pdf',pagesize=A4);c.setTitle('Foamex korpus - A4 varaqlar uchun 1:1 shablon')
pw,ph=A4
def T(x,y): return (x*mm, ph-y*mm)
# cover
c.setFont(FB,17);c.drawString(15*mm,ph-20*mm,"Sodda korpus: 4 varaq A4 foamex, 11 detal")
c.setFont(F,10.5)
L=["Kerak: 4 varaq A4 foamex (5 mm), pichoq, metall chizg'ich, yelim, skotch.",
"Tayyor quti: 210 × 210 × 120 mm, har tomonida kamera uchun 80×50 oyna.",
"1) Sahifalarni 100% masshtabda chop eting. 50 mm kvadratni chizg'ich bilan tekshiring.",
"2) Har bir sahifani bitta foamex varaq ustiga burchagini to'g'rilab skotch bilan yopishtiring.",
"3) Qizil chiziq bo'yicha kesing. Oynalarni oxirigacha kesing, burchaklarini oldin mix bilan teshing.",
"4) Taban ustiga 4 ta devorni yelimlang: old va orqa devor tashqarida (eni 210), yon devorlar ular orasida (eni 200).",
"5) Har bir oyna oldidan tabanga 6-detalni tik qilib yelimlang. Kamera qisqichi shu plastinkaga ilinadi.",
"6) Qopqoqni yelimlamang: usti velcro yoki keng skotch bilan yopiladi, keyin ochish mumkin bo'ladi.",
"Devorlarda \"↑ TEPA\" yozuvi qopqoq tomoni. Qizil chiziq — kesish, ichidagi to'rtburchaklar — teshik."]
from reportlab.lib.utils import simpleSplit
y=32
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
            t=T(x+w/2,y+h/2+(14 if p in('2','3','4') else 0) if p in('2','3','4') else y+h/2)
            t=T(x+w/2, y+h-10 if p in('2','3','4') else y+h/2)
            c.setFont(FB,11);c.drawCentredString(t[0],t[1],f"{p}. {n}");c.setFont(F,8.5);c.drawCentredString(t[0],t[1]-11,f"{w}×{h} mm")
            if p in('1','5','2','4'):c.setFont(F,8);c.drawCentredString(t[0],t[1]-21,f"{si+1}-varaq")
            if p in('2','3','4'):tt=T(x+w/2,y+12);c.setFont(FB,8);c.drawCentredString(tt[0],tt[1],'↑ TEPA (qopqoq tomoni)')
        elif sh=='tri':
            t=T(x+w*.28,y+h*.35);c.setFont(FB,7);c.drawString(t[0],t[1],p)
        else:
            t=T(x+w/2,y+h/2+1.5);c.setFont(FB,7 if w<30 else 9);c.drawCentredString(t[0],t[1],p)
            if w>=40:c.setFont(F,7);c.drawCentredString(t[0],t[1]-9,f"{w}×{h}")
        c.setFillColorRGB(0,0,0)
    c.showPage()
c.save()
