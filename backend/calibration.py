"""Localized calibration pages with embedded Unicode fonts."""
from pathlib import Path
from threading import Lock
from . import config

_font_lock=Lock()

def calibration_v2(target,s):
    from reportlab.pdfgen import canvas
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from .engine import PT
    candidates=[config.value('FOLIO_FONT_FILE'),'/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf','C:/Windows/Fonts/arial.ttf']
    fontfile=next((Path(p) for p in candidates if p and Path(p).is_file()),None)
    if not fontfile:raise ValueError('CALIBRATION_FONT')
    with _font_lock:
        if 'BCZUnicode' not in pdfmetrics.getRegisteredFontNames():pdfmetrics.registerFont(TTFont('BCZUnicode',str(fontfile)))
    if min(s.sheet_w,s.sheet_h)<80:raise ValueError('CALIBRATION_SIZE')
    tr=s.language=='tr'
    pdf=canvas.Canvas(str(target),pagesize=(s.sheet_w*PT,s.sheet_h*PT),pageCompression=1)
    pdf.setTitle('BookCoverZone — '+('Çift taraflı kalibrasyon' if tr else 'Duplex calibration'))
    pdf.setAuthor('BookCoverZone Imposition Service')
    for back in (False,True):
        dx=s.offset_x if back else 0;dy=s.offset_y if back else 0
        pdf.setStrokeGray(0);pdf.setFillGray(0);pdf.setLineWidth(.35)
        def line(x1,y1,x2,y2):pdf.line((x1+dx)*PT,(y1+dy)*PT,(x2+dx)*PT,(y2+dy)*PT)
        edge=max(25,abs(dx)+10,abs(dy)+10)
        if min(s.sheet_w,s.sheet_h)<2*edge+30:raise ValueError('CALIBRATION_SIZE')
        for x in (edge,s.sheet_w/2,s.sheet_w-edge):
            for y in (edge,s.sheet_h/2,s.sheet_h-edge):
                if s.center_cross and x==s.sheet_w/2 and y==s.sheet_h/2:continue
                line(x-5,y,x+5,y);line(x,y-5,x,y+5)
                for i in range(-4,5):line(x+i,y-.6,x+i,y+.6);line(x-.6,y+i,x+.6,y+i)
        length=min(100,s.sheet_w-2*edge);y=s.sheet_h-edge-17
        line(edge,y,edge+length,y)
        for i in range(int(length)+1):line(edge+i,y,edge+i,y+(3 if i%10==0 else 1))
        def label(text,x,y,size):
            width=(s.sheet_w-x-10)*PT
            pdf.setFont('BCZUnicode',min(size,width/max(pdfmetrics.stringWidth(text,'BCZUnicode',1),1)))
            pdf.drawString(x*PT,y*PT,text)
        heading=('ÇİFT TARAFLI KALİBRASYON — '+('ARKA' if back else 'ÖN')) if tr else ('DUPLEX CALIBRATION — '+('BACK' if back else 'FRONT'))
        label('BookCoverZone / '+heading,edge,s.sheet_h-15,10)
        pdf.setFont('BCZUnicode',8)
        label(f'{length:g} mm — '+('%100 ölçekte yazdırın. Cetvelle ölçün.' if tr else 'Print at 100%. Verify with a ruler.'),edge,y-6,8)
        label(f'{s.sheet_w:g} × {s.sheet_h:g} mm / '+('Arka kaydırma' if tr else 'Back offset')+f' {s.offset_x:g}, {s.offset_y:g} mm',edge,12,8)
        label(('Fiery çevirme: üretim işinin talimatını kullanın.' if tr else 'Fiery flip: use the production job instructions.'),edge,18,8)
        # Numbered targets and an upright arrow make physical proof orientation visible.
        for row,yy in enumerate((s.sheet_h-edge,s.sheet_h/2,edge)):
            for col,xx in enumerate((edge,s.sheet_w/2,s.sheet_w-edge)):
                label(str(row*3+col+1),xx+6+dx,yy+6+dy,8)
        x=s.sheet_w/2;y=s.sheet_h/2+15
        line(x,y,x,y+12);line(x,y+12,x-2,y+9);line(x,y+12,x+2,y+9)
        if s.center_cross:
            dx=dy=0;x=s.sheet_w/2;y=s.sheet_h/2;line(x-3,y,x+3,y);line(x,y-3,x,y+3)
        pdf.showPage()
    pdf.save()
    import pikepdf
    with pikepdf.open(target) as check:
        if len(check.pages)!=2 or any(abs(float(p.mediabox[2])/PT-s.sheet_w)>.001 or abs(float(p.mediabox[3])/PT-s.sheet_h)>.001 for p in check.pages):
            raise ValueError('Calibration geometry verification failed')
