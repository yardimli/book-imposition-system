"""Deterministic, vector-preserving cut-and-stack imposition. All geometry is mm."""
from __future__ import annotations
import hashlib
import math
from pathlib import Path
import pikepdf
from pydantic import BaseModel, Field, ConfigDict
from typing import Literal

PT = 72 / 25.4
VERSION = '0.1.0'

def calibration_pdf(target:Path,s:'Settings'):
    """Separate two-sided ruler/target sheet; never insert into production output."""
    pdf=pikepdf.Pdf.new()
    font=pdf.make_indirect(pikepdf.Dictionary(Type=pikepdf.Name.Font,Subtype=pikepdf.Name.Type1,BaseFont=pikepdf.Name.Helvetica))
    for back in (False,True):
        p=pdf.add_blank_page(page_size=(s.sheet_w*PT,s.sheet_h*PT));p.trimbox=p.mediabox
        p.obj.Resources=pikepdf.Dictionary(Font=pikepdf.Dictionary(F1=font))
        dx=s.offset_x if back else 0;dy=s.offset_y if back else 0
        commands=['q 0 G 0 g 0.35 w']
        def line(x1,y1,x2,y2):commands.append(f'{(x1+dx)*PT:.6f} {(y1+dy)*PT:.6f} m {(x2+dx)*PT:.6f} {(y2+dy)*PT:.6f} l S')
        edge=max(25,abs(dx)+10,abs(dy)+10)
        if s.sheet_w<2*edge+30 or s.sheet_h<2*edge+30:raise ValueError('Calibration requires a sheet at least 80 mm on each edge, with room for the selected offsets.')
        for x in (edge,s.sheet_w/2,s.sheet_w-edge):
            for y in (edge,s.sheet_h/2,s.sheet_h-edge):
                line(x-5,y,x+5,y);line(x,y-5,x,y+5)
                for t in range(-4,5):
                    line(x+t,y-.6,x+t,y+.6);line(x-.6,y+t,x+.6,y+t)
        length=min(100,s.sheet_w-2*edge)
        ruler_y=s.sheet_h-edge-17
        line(edge,ruler_y,edge+length,ruler_y)
        for t in range(math.floor(length)+1):line(edge+t,ruler_y,edge+t,ruler_y+(3 if t%10==0 else 1))
        labels=[(edge,s.sheet_h-15,12,'FOLIO / DUPLEX CALIBRATION - '+('BACK' if back else 'FRONT')),
                (edge,ruler_y-6,8,f'{length:g} mm ruler. Print at 100 percent. Verify actual size.'),
                (edge,12,8,f'{s.sheet_w:g} x {s.sheet_h:g} mm / {s.flip}-edge / back offset {s.offset_x:g}, {s.offset_y:g} mm')]
        for x,y,size,text in labels:commands.append(f'BT /F1 {size} Tf {x*PT:.6f} {y*PT:.6f} Td ({text}) Tj ET')
        commands.append('Q');p.obj.Contents=pdf.make_stream('\n'.join(commands).encode('ascii'))
    pdf.save(target)
    with pikepdf.open(target) as check:
        if len(check.pages)!=2 or any(abs(float(p.mediabox[2])/PT-s.sheet_w)>.001 or abs(float(p.mediabox[3])/PT-s.sheet_h)>.001 for p in check.pages):raise ValueError('Calibration geometry verification failed')

class Settings(BaseModel):
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)
    trim_w: float = Field(default=130, ge=20, le=1000)
    trim_h: float = Field(default=195, ge=20, le=1000)
    sheet_w: float = Field(default=285, ge=50, le=2000)
    sheet_h: float = Field(default=410, ge=50, le=2000)
    margin: float = Field(default=5, ge=0, le=100)
    gutter: float = Field(default=0, ge=0, le=100)
    bleed_mode: Literal['auto','manual'] = 'auto'
    bleed: float = Field(default=0, ge=0, le=20)
    crop_marks: bool = True
    crosses: bool = True
    flip: Literal['long','short'] = 'long'
    offset_x: float = Field(default=0, ge=-20, le=20)
    offset_y: float = Field(default=0, ge=-20, le=20)
    stock: Literal['cream','white'] = 'cream'
    copies: int = Field(default=1, ge=1, le=1000)
    batch_sheets: int = Field(default=50, ge=1, le=1000)
    layout: str = Field(default='auto', max_length=40)
    output: Literal['standard','pdfx1a','pdfx3'] = 'standard'

def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024*1024), b''):
            h.update(block)
    return h.hexdigest()

def page_geometry(page):
    trim = [float(x) for x in page.trimbox]
    media = [float(x) for x in page.mediabox]
    unit = float(page.obj.get('/UserUnit',1))
    rotation = int(page.obj.get('/Rotate',0)) % 360
    if rotation not in (0,90,180,270) or not math.isfinite(unit) or unit <= 0:
        raise ValueError('Unsupported page rotation or unit scale.')
    if not all(math.isfinite(v) for v in trim+media):
        raise ValueError('Invalid page dimensions.')
    x0,y0,x1,y1 = trim
    if x1 <= x0 or y1 <= y0 or x0 < media[0]-.01 or y0 < media[1]-.01 or x1 > media[2]+.01 or y1 > media[3]+.01:
        raise ValueError('TrimBox is invalid or extends outside the MediaBox.')
    w,h = (x1-x0)*unit/PT,(y1-y0)*unit/PT
    if rotation in (90,270): w,h=h,w
    explicit = '/BleedBox' in page.obj and '/TrimBox' in page.obj
    bleedbox = [float(v) for v in page.bleedbox] if explicit else trim
    available = max(0, min(x0-media[0],y0-media[1],media[2]-x1,media[3]-y1)*unit/PT)
    declared = max(0, min(x0-bleedbox[0],y0-bleedbox[1],bleedbox[2]-x1,bleedbox[3]-y1)*unit/PT) if explicit else 0
    return dict(trim=trim, unit=unit, rotation=rotation, width=w,height=h,available=available,declared=min(declared,available),explicit=explicit)

def inspect_pdf(path: Path):
    try:
        with pikepdf.open(path) as pdf:
            if pdf.is_encrypted: raise ValueError('Encrypted PDFs are not supported. Upload an unlocked copy.')
            if len(pdf.objects)>200000:raise ValueError('The PDF exceeds the supported object complexity limit.')
            # A finished print interior should have no executable actions, attachments,
            # interactive forms or external-file streams. Reject rather than silently retain.
            for obj in pdf.objects:
                if isinstance(obj,(pikepdf.Dictionary,pikepdf.Stream)):
                    if any(k in obj for k in ('/JS','/JavaScript','/OpenAction','/AA','/EmbeddedFiles','/RichMediaContent','/XFA','/AF')):
                        raise ValueError('This PDF contains active actions or attachments. Export a static print PDF first.')
                    if obj.get('/S') in (pikepdf.Name('/Launch'),pikepdf.Name('/JavaScript'),pikepdf.Name('/SubmitForm'),pikepdf.Name('/ImportData'),pikepdf.Name('/GoToR')):
                        raise ValueError('Active PDF actions are not supported. Export a static print PDF.')
                    if obj.get('/Type') in (pikepdf.Name('/EmbeddedFile'),pikepdf.Name('/Filespec')) or (isinstance(obj,pikepdf.Stream) and '/F' in obj):
                        raise ValueError('Embedded or external file references are not supported.')
            if not 1 <= len(pdf.pages) <= 10000: raise ValueError('Upload a PDF with 1–10,000 pages.')
            pages = [page_geometry(p) for p in pdf.pages]
            first=pages[0]
            if any(abs(p['width']-first['width'])>.1 or abs(p['height']-first['height'])>.1 for p in pages):
                raise ValueError('Mixed trim sizes are not supported. Export single pages at one consistent trim size.')
            if any(len(p.obj.get('/Annots',[])) for p in pdf.pages):
                raise ValueError('This PDF contains annotations or form fields. Flatten/remove them in the source application first.')
            warnings=[]
            if not all(p['explicit'] for p in pages): warnings.append('Some pages have no explicit TrimBox/BleedBox pair. Automatic bleed is 0 mm; no bleed artwork is invented.')
            if all('/TrimBox' not in p.obj for p in pdf.pages): warnings.append('No explicit TrimBox: the CropBox is used as trim. Upload a PDF with a TrimBox if the page includes bleed or printer marks.')
            warnings.append('Color and source objects are preserved. This inspection is not PDF/X certification or a check of image sharpness.')
            return dict(page_count=len(pages),trim_w=round(first['width'],4),trim_h=round(first['height'],4),
                detected_bleed=round(min(p['declared'] for p in pages),4),available_bleed=round(min(p['available'] for p in pages),4),
                explicit_bleed=all(p['explicit'] for p in pages),warnings=warnings,sha256=digest(path),size=path.stat().st_size)
    except pikepdf.PasswordError as e: raise ValueError('Password-protected PDF: upload an unlocked copy.') from e
    except pikepdf.PdfError as e: raise ValueError('The PDF cannot be read. Re-export it from the original application.') from e

def recommend(info: dict, s: Settings):
    if abs(info['trim_w']-s.trim_w)>.15 or abs(info['trim_h']-s.trim_h)>.15:
        raise ValueError(f"Source trim is {info['trim_w']:.2f} × {info['trim_h']:.2f} mm. Match the trim settings; this version never scales or guesses a new trim region.")
    bleed = info['detected_bleed'] if s.bleed_mode=='auto' else s.bleed
    if bleed > info['available_bleed']+.05:
        raise ValueError(f"Requested bleed is {bleed:g} mm but only {info['available_bleed']:.2f} mm is available outside the source trim.")
    reserve = 6 if (s.crop_marks or s.crosses) else 0
    mx=s.margin+reserve+abs(s.offset_x)
    my=s.margin+reserve+abs(s.offset_y)
    avail_w=s.sheet_w-2*mx; avail_h=s.sheet_h-2*my
    candidates=[]
    for rot in (0,90):
        w,h=(s.trim_w,s.trim_h) if rot==0 else (s.trim_h,s.trim_w)
        cols=math.floor((avail_w+s.gutter+.00001)/(w+2*bleed+s.gutter))
        rows=math.floor((avail_h+s.gutter+.00001)/(h+2*bleed+s.gutter))
        if cols<1 or rows<1: continue
        if cols*rows>64: raise ValueError('Layouts above 64 pages per side are not supported.')
        bw=cols*(w+2*bleed)+(cols-1)*s.gutter; bh=rows*(h+2*bleed)+(rows-1)*s.gutter
        nup=cols*rows
        candidates.append(dict(id=f'{cols}x{rows}-{rot}',cols=cols,rows=rows,rotation=rot,nup=nup,
            w=w,h=h,bleed=bleed,x=(s.sheet_w-bw)/2+bleed,y=(s.sheet_h-bh)/2+bleed,
            pitch_x=w+2*bleed+s.gutter,pitch_y=h+2*bleed+s.gutter,
            waste=round(100*(1-nup*s.trim_w*s.trim_h/(s.sheet_w*s.sheet_h)),1)))
    if not candidates: raise ValueError('No layout fits at 100%. Increase the sheet size or adjust margins, marks, gutter, or bleed.')
    candidates.sort(key=lambda c:(-c['nup'],c['rotation']))
    chosen=candidates[0] if s.layout=='auto' else next((c for c in candidates if c['id']==s.layout),None)
    if not chosen: raise ValueError('The selected layout no longer fits. Choose Automatic.')
    leaves=math.ceil(info['page_count']/2)
    sheets=math.ceil(leaves/chosen['nup'])*s.copies
    if sheets>5000: raise ValueError('This job exceeds the 5,000-sheet limit. Reduce the copy quantity.')
    blanks=sheets*chosen['nup']*2-info['page_count']*s.copies
    return dict(selected=chosen,candidates=candidates,sheets=sheets,output_pages=sheets*2,blanks=blanks,bleed=bleed)

def make_plan(info:dict,s:Settings):
    result=recommend(info,s); c=result['selected']; n=info['page_count']; leaves=math.ceil(n/2)
    sides=[]; sheet_no=0; batch_no=0
    # Front-view cell indices: left to right, TOP to bottom.
    mirror_x=(s.flip=='long') == (s.sheet_h>=s.sheet_w)
    for copy in range(s.copies):
        for start in range(0,leaves,c['nup']*s.batch_sheets):
            batch_no+=1; count=min(c['nup']*s.batch_sheets,leaves-start); size=math.ceil(count/c['nup'])
            for k in range(size):
                sheet_no+=1
                for back in (False,True):
                    slots=[]
                    for cell in range(c['nup']):
                        row,col=divmod(cell,c['cols'])
                        x=c['x']+col*c['pitch_x']; y=c['y']+(c['rows']-1-row)*c['pitch_y']
                        leaf=start+cell*size+k
                        page=leaf*2+(1 if back else 0)
                        if leaf>=start+count or page>=n: page=None
                        if back:
                            if mirror_x: x=s.sheet_w-x-c['w']
                            else: y=s.sheet_h-y-c['h']
                            x+=s.offset_x; y+=s.offset_y
                        # Keep the book's head edge physically aligned through the sheet.
                        # Reflection affects positions, but text is rotated, never mirrored.
                        rotation=c['rotation']
                        if back: rotation=(-rotation if mirror_x else 180-rotation)%360
                        slots.append(dict(page=page,cell=cell,x=x,y=y,rotation=rotation))
                    sides.append(dict(sheet=sheet_no,back=back,copy=copy+1,batch=batch_no,slots=slots))
    return dict(**result,sides=sides,mirror_axis='x' if mirror_x else 'y',instructions=[
        'Print at 100% / Actual size. Disable Fit, booklet and N-up in the driver/RIP.',
        f'Use {s.sheet_w:g} × {s.sheet_h:g} mm stock; {s.flip}-edge duplex. Set the desired number of collated sets at the printer.',
        'Keep physical sheets in ascending order with fronts facing up. Verify printer output-stack order with a numbered proof.',
        'For each copy and batch: cut cells, keep each pile in sheet order, then stack piles left-to-right, top-to-bottom as viewed on the front.',
        'Remove only the extra blank leaves at the end of each copy. Keep an odd final page’s blank back.',
        'Ordinary PDF, not PDF/X certified. A physical machine proof is required before production.'
    ])

def matrix_for_page(g):
    x0,y0,x1,y1=g['trim']; u=g['unit']; r=g['rotation']
    return {0:[u,0,0,u,-x0*u,-y0*u],90:[0,-u,u,0,-y0*u,x1*u],
            180:[-u,0,0,-u,x1*u,y1*u],270:[0,u,-u,0,y1*u,-x0*u]}[r]

def marks_commands(s,c,back):
    dx=s.offset_x if back else 0; dy=s.offset_y if back else 0
    commands=['q 0 G 0 g 0.25 w']
    def line(x1,y1,x2,y2): commands.append(f'{(x1+dx)*PT:.6f} {(y1+dy)*PT:.6f} m {(x2+dx)*PT:.6f} {(y2+dy)*PT:.6f} l S')
    b=c['bleed']; left=c['x']-b; bottom=c['y']-b
    right=c['x']+(c['cols']-1)*c['pitch_x']+c['w']+b
    top=c['y']+(c['rows']-1)*c['pitch_y']+c['h']+b
    if s.crop_marks:
        for col in range(c['cols']):
            for x in (c['x']+col*c['pitch_x'],c['x']+col*c['pitch_x']+c['w']):
                line(x,bottom-1,x,bottom-4); line(x,top+1,x,top+4)
        for row in range(c['rows']):
            for y in (c['y']+row*c['pitch_y'],c['y']+row*c['pitch_y']+c['h']):
                line(left-1,y,left-4,y); line(right+1,y,right+4,y)
    if s.crosses:
        for x,y in [(left-3,bottom-3),(right+3,bottom-3),(left-3,top+3),(right+3,top+3)]:
            line(x-1.5,y,x+1.5,y); line(x,y-1.5,x,y+1.5)
    commands.append('Q'); return '\n'.join(commands)

def compose(source:Path,target:Path,s:Settings,info:dict,plan:dict,cancelled=lambda:False,progress=lambda v:None):
    if s.output!='standard': raise ValueError('PDF/X export is not configured. A conversion and independent validation engine are required; ordinary PDF is available.')
    with pikepdf.open(source) as pdf:
        source_pages=list(pdf.pages); cache={}; c=plan['selected']; b=plan['bleed']
        # Compose in the original document to preserve catalog-level color resources.
        for idx,side in enumerate(plan['sides']):
            if cancelled(): raise InterruptedError('Job cancelled')
            out=pdf.add_blank_page(page_size=(s.sheet_w*PT,s.sheet_h*PT))
            out.trimbox=out.mediabox; out.cropbox=out.mediabox; out.bleedbox=out.mediabox
            out.obj.Resources=pikepdf.Dictionary(XObject=pikepdf.Dictionary())
            chunks=['q']
            for slot in side['slots']:
                number=slot['page']
                if number is None: continue
                if number not in cache:
                    p=source_pages[number]; g=page_geometry(p); form=p.as_form_xobject(handle_transformations=False)
                    x0,y0,x1,y1=g['trim']; rawb=b*PT/g['unit']
                    form.BBox=pikepdf.Array([x0-rawb,y0-rawb,x1+rawb,y1+rawb])
                    form.Matrix=pikepdf.Array(matrix_for_page(g)); cache[number]=form
                name=f'/P{number}'; out.obj.Resources.XObject[name]=cache[number]
                x=slot['x']*PT; y=slot['y']*PT
                mat={0:[1,0,0,1,x,y],90:[0,1,-1,0,x+s.trim_h*PT,y],
                     180:[-1,0,0,-1,x+s.trim_w*PT,y+s.trim_h*PT],
                     270:[0,-1,1,0,x,y+s.trim_w*PT]}[slot['rotation']]
                chunks.append('q '+' '.join(f'{v:.7f}' for v in mat)+f' cm {name} Do Q')
            chunks.extend([marks_commands(s,c,side['back']),'Q'])
            out.obj.Contents=pdf.make_stream('\n'.join(chunks).encode('ascii'))
            progress(round(10+80*(idx+1)/len(plan['sides'])))
        for _ in source_pages: del pdf.pages[0]
        for key in ['/AcroForm','/Outlines','/Names','/OpenAction','/AA','/StructTreeRoot','/MarkInfo','/PageLabels','/Metadata','/Perms','/Threads','/AF','/Collection']:
            if key in pdf.Root: del pdf.Root[key]
        for key in list(pdf.docinfo.keys()): del pdf.docinfo[key]
        pdf.docinfo['/Producer']=f'Folio {VERSION} / pikepdf {pikepdf.__version__}'
        pdf.docinfo['/Title']='Imposed book interior — ordinary PDF'
        pdf.Root.ViewerPreferences=pikepdf.Dictionary(PrintScaling=pikepdf.Name('/None'))
        temp=target.with_suffix('.partial.pdf')
        try:
            pdf.save(temp,compress_streams=True)
            with pikepdf.open(temp) as check:
                if len(check.pages)!=len(plan['sides']): raise ValueError('Output page-count verification failed.')
                for page in check.pages:
                    box=[float(v) for v in page.mediabox]
                    if abs((box[2]-box[0])/PT-s.sheet_w)>.001 or abs((box[3]-box[1])/PT-s.sheet_h)>.001:
                        raise ValueError('Output sheet-size verification failed.')
                problems=check.check_pdf_syntax()
                if problems: raise ValueError('Output structural verification failed: '+'; '.join(problems[:3]))
            if cancelled(): raise InterruptedError('Job cancelled')
            temp.replace(target)
        finally:
            temp.unlink(missing_ok=True)
    return dict(sheet_w=s.sheet_w,sheet_h=s.sheet_h,dimension_tolerance_mm=.001,pages=len(plan['sides']),
        geometry_verified=True,pdfx_validated=False,sha256=digest(target),size=target.stat().st_size)
