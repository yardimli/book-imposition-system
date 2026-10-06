"""Deterministic, vector-preserving cut-and-stack imposition. All geometry is mm."""
from __future__ import annotations
import hashlib
import math
from pathlib import Path
import pikepdf
from pydantic import BaseModel, Field, ConfigDict
from typing import Literal, Annotated

PT = 72 / 25.4
VERSION = '0.2.7'

def calibration_pdf(target:Path,s:'Settings'):
    """Separate two-sided ruler/target sheet; never insert into production output."""
    if s.schema_version==2:
        from .calibration import calibration_v2
        return calibration_v2(target,s)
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
        labels=[(edge,s.sheet_h-15,12,'PrintReady / DUPLEX CALIBRATION - '+('BACK' if back else 'FRONT')),
                (edge,ruler_y-6,8,f'{length:g} mm ruler. Print at 100 percent. Verify actual size.'),
                (edge,12,8,f'{s.sheet_w:g} x {s.sheet_h:g} mm / {s.flip}-edge / back offset {s.offset_x:g}, {s.offset_y:g} mm')]
        for x,y,size,text in labels:commands.append(f'BT /F1 {size} Tf {x*PT:.6f} {y*PT:.6f} Td ({text}) Tj ET')
        commands.append('Q');p.obj.Contents=pdf.make_stream('\n'.join(commands).encode('ascii'))
    pdf.save(target)
    with pikepdf.open(target) as check:
        if len(check.pages)!=2 or any(abs(float(p.mediabox[2])/PT-s.sheet_w)>.001 or abs(float(p.mediabox[3])/PT-s.sheet_h)>.001 for p in check.pages):raise ValueError('Calibration geometry verification failed')

class Settings(BaseModel):
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)
    schema_version: Literal[1,2] = 1
    workflow: Literal['sequential','multi_up','saddle','repeat'] = 'sequential'
    grid_mode: Literal['auto','manual'] = 'auto'
    rows: int = Field(default=2,ge=1,le=8)
    cols: int = Field(default=2,ge=1,le=8)
    orientation: Literal['auto','upright','rotated'] = 'auto'
    language: Literal['en','tr'] = 'en'
    binding: Literal['left','right'] = 'left'
    first_recto: bool = True
    saddle_manual_grid: bool = False
    signature_pages: int = Field(default=0,ge=0,le=1000)
    repeat_page: int = Field(default=1,ge=1,le=10000)
    repeat_back_page: int = Field(default=2,ge=1,le=10000)
    marks_no_layout: bool = False
    override_layout: bool = False
    center_cross: bool = False
    edge_bleed: bool = False
    bleed_top: float = Field(default=0,ge=0,le=20)
    bleed_bottom: float = Field(default=0,ge=0,le=20)
    bleed_inside: float = Field(default=0,ge=0,le=20)
    bleed_outside: float = Field(default=0,ge=0,le=20)
    use_top: bool = True
    use_bottom: bool = True
    use_inside: bool = True
    use_outside: bool = True
    trim_w: float = Field(default=130, ge=20, le=1000)
    trim_h: float = Field(default=195, ge=20, le=1000)
    sheet_w: float = Field(default=285, ge=50, le=2000)
    sheet_h: float = Field(default=410, ge=50, le=2000)
    margin: float = Field(default=5, ge=0, le=100)
    gutter: float = Field(default=0, ge=0, le=100)
    gutter_x: float | None = Field(default=None, ge=0, le=100)
    gutter_y: float | None = Field(default=None, ge=0, le=100)
    column_x: list[Annotated[float, Field(ge=0,le=2000)]] | None = Field(default=None, min_length=1, max_length=8)
    row_y: list[Annotated[float, Field(ge=0,le=2000)]] | None = Field(default=None, min_length=1, max_length=8)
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

def normalized_boxes(page):
    boxes={};changes=[]
    for name in ('MediaBox','CropBox','TrimBox','BleedBox'):
        raw=[float(v) for v in getattr(page,name.lower())]
        if len(raw)!=4 or not all(math.isfinite(v) for v in raw):
            raise ValueError(f'{name} has invalid coordinates.')
        x0,y0,x1,y1=raw
        box=[min(x0,x1),min(y0,y1),max(x0,x1),max(y0,y1)]
        if box[0]==box[2] or box[1]==box[3]:raise ValueError(f'{name} has zero area.')
        boxes[name]=box
        if raw!=box:changes.append(dict(box=name,before=raw,after=box,inherited=('/'+name not in page.obj)))
    return boxes,changes

def page_ranges(numbers):
    result=[]
    for n in sorted(set(numbers)):
        if result and n==result[-1][1]+1:result[-1][1]=n
        else:result.append([n,n])
    return ', '.join(str(a) if a==b else f'{a}–{b}' for a,b in result)

def page_geometry(page):
    boxes,changes=normalized_boxes(page)
    trim=boxes['TrimBox'];media=boxes['MediaBox']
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
    bleedbox = boxes['BleedBox'] if explicit else trim
    available = max(0, min(x0-media[0],y0-media[1],media[2]-x1,media[3]-y1)*unit/PT)
    declared = max(0, min(x0-bleedbox[0],y0-bleedbox[1],bleedbox[2]-x1,bleedbox[3]-y1)*unit/PT) if explicit else 0
    def edges(box):
        e=[max(0,(x0-box[0])*unit/PT),max(0,(y0-box[1])*unit/PT),max(0,(box[2]-x1)*unit/PT),max(0,(box[3]-y1)*unit/PT)]
        # Raw left,bottom,right,top -> displayed orientation (PDF /Rotate is clockwise).
        shift=rotation//90
        return e[shift:]+e[:shift] if shift else e
    av=edges(media);de=[min(a,b) for a,b in zip(av,edges(bleedbox))] if explicit else [0]*4
    return dict(normalized_boxes=boxes,box_changes=changes,available_edges=av,declared_edges=de,trim=trim, unit=unit, rotation=rotation, width=w,height=h,available=available,declared=min(declared,available),explicit=explicit)

def inspect_pdf(path: Path):
    try:
        with pikepdf.open(path) as pdf:
            if pdf.is_encrypted: raise ValueError('Encrypted PDFs are not supported. Upload an unlocked copy.')
            if len(pdf.objects)>200000:raise ValueError('The PDF exceeds the supported object complexity limit.')
            # A finished print interior should have no executable actions, attachments,
            # external-file streams. Static annotations are accepted but omitted from output.
            for obj in pdf.objects:
                if isinstance(obj,(pikepdf.Dictionary,pikepdf.Stream)):
                    if any(k in obj for k in ('/JS','/JavaScript','/OpenAction','/AA','/EmbeddedFiles','/RichMediaContent','/XFA','/AF')):
                        raise ValueError('This PDF contains active actions or attachments. Export a static print PDF first.')
                    if obj.get('/S') in (pikepdf.Name('/Launch'),pikepdf.Name('/JavaScript'),pikepdf.Name('/SubmitForm'),pikepdf.Name('/ImportData'),pikepdf.Name('/GoToR')):
                        raise ValueError('Active PDF actions are not supported. Export a static print PDF.')
                    if obj.get('/Type') in (pikepdf.Name('/EmbeddedFile'),pikepdf.Name('/Filespec')) or (isinstance(obj,pikepdf.Stream) and '/F' in obj):
                        raise ValueError('Embedded or external file references are not supported.')
            if not 1 <= len(pdf.pages) <= 10000: raise ValueError('Upload a PDF with 1–10,000 pages.')
            pages=[]
            for number,page in enumerate(pdf.pages,1):
                try:pages.append(page_geometry(page))
                except ValueError as exc:raise ValueError(f'Page {number}: {exc}') from exc
            first=pages[0]
            mismatched=[i+1 for i,p in enumerate(pages) if abs(p['width']-first['width'])>.1 or abs(p['height']-first['height'])>.1]
            warnings=[]
            mixed_trim=bool(mismatched)
            trim_w=max(p['width'] for p in pages) if mixed_trim else first['width']
            trim_h=max(p['height'] for p in pages) if mixed_trim else first['height']
            if mismatched:
                sizes=sorted({(round(pages[i-1]['width'],3),round(pages[i-1]['height'],3)) for i in mismatched})
                dimensions='; '.join(f'{w:.3f} × {h:.3f} mm' for w,h in sizes[:8])
                warnings.append(f"MIXED_TRIM_ACCEPTED|{first['width']:.3f} × {first['height']:.3f} mm|{page_ranges(mismatched)}|{dimensions}|{trim_w:.3f} × {trim_h:.3f} mm")
            normalizations=[dict(page=i+1,changes=g['box_changes']) for i,g in enumerate(pages) if g['box_changes']]
            if normalizations:
                affected=page_ranges([v['page'] for v in normalizations])
                warnings.append(f"BOX_NORMALIZED|{len(normalizations)}|{affected}")
            annotations={};annot_pages=[]
            for i,page in enumerate(pdf.pages,1):
                for annot in page.obj.get('/Annots',[]):
                    kind=str(annot.get('/Subtype','Unknown')).lstrip('/')
                    annotations[kind]=annotations.get(kind,0)+1;annot_pages.append(i)
            form=pdf.Root.get('/AcroForm')
            field_count=len(form.get('/Fields',[])) if form is not None else 0
            if annotations or field_count:
                types=', '.join(f'{k}: {v}' for k,v in sorted(annotations.items())) or 'none'
                warnings.append(f"ANNOTATIONS_OMITTED|{sum(annotations.values())}|{page_ranges(annot_pages) or '—'}|{types}|{field_count}")
            if not all(p['explicit'] for p in pages): warnings.append('Some pages have no explicit TrimBox/BleedBox pair. Automatic bleed is 0 mm; no bleed artwork is invented.')
            if all('/TrimBox' not in p.obj for p in pdf.pages): warnings.append('No explicit TrimBox: the CropBox is used as trim. Upload a PDF with a TrimBox if the page includes bleed or printer marks.')
            warnings.append('Color and source objects are preserved. This inspection is not PDF/X certification or a check of image sharpness.')
            return dict(inspection_version=3,mixed_trim=mixed_trim,box_normalizations=normalizations,annotation_summary=dict(types=annotations,pages=sorted(set(annot_pages)),form_fields=field_count),page_count=len(pages),trim_w=round(trim_w,4),trim_h=round(trim_h,4),
                detected_bleed=round(min(p['declared'] for p in pages),4),available_bleed=round(min(p['available'] for p in pages),4),
                explicit_bleed=all(p['explicit'] for p in pages),edge_pages=[{'available':p['available_edges'],'declared':p['declared_edges']} for p in pages],warnings=warnings,sha256=digest(path),size=path.stat().st_size)
    except pikepdf.PasswordError as e: raise ValueError('Password-protected PDF: upload an unlocked copy.') from e
    except pikepdf.PdfError as e: raise ValueError('The PDF cannot be read. Re-export it from the original application.') from e

def recommend(info,s):
    if s.schema_version==1:
        from .legacy_engine import recommend as old
        return old(info,s)
    from .workflows import recommend_v2
    return recommend_v2(info,s)

def make_plan(info,s):
    if s.schema_version==1:
        from .legacy_engine import make_plan as old
        return old(info,s)
    from .workflows import plan_v2
    return plan_v2(info,s)

def matrix_for_page(g):
    x0,y0,x1,y1=g['trim']; u=g['unit']; r=g['rotation']
    return {0:[u,0,0,u,-x0*u,-y0*u],90:[0,-u,u,0,-y0*u,x1*u],
            180:[-u,0,0,-u,x1*u,y1*u],270:[0,u,-u,0,y1*u,-x0*u]}[r]

def marks_commands(s,c,back):
    dx=s.offset_x if back else 0; dy=s.offset_y if back else 0
    commands=[f'q 0 0 {s.sheet_w*PT:.6f} {s.sheet_h*PT:.6f} re W n 0 G 0 g 0.25 w']
    def line(x1,y1,x2,y2): commands.append(f'{(x1+dx)*PT:.6f} {(y1+dy)*PT:.6f} m {(x2+dx)*PT:.6f} {(y2+dy)*PT:.6f} l S')
    b=c['bleed']; bx=c.get('bx',b);by=c.get('by',b)
    xs=c.get('column_x',[c['x']+i*c['pitch_x'] for i in range(c['cols'])])
    ys=c.get('row_y',[c['y']+i*c['pitch_y'] for i in range(c['rows'])])
    if back and s.schema_version==2:
        axis='x' if s.flip=='long' else 'y'
        if c['rotation']==90:axis='y' if axis=='x' else 'x'
        if axis=='x':xs=sorted(s.sheet_w-x-c['w'] for x in xs)
        else:ys=sorted(s.sheet_h-y-c['h'] for y in ys)
    left=min(xs)-bx;bottom=min(ys)-by
    right=max(xs)+c['w']+bx;top=max(ys)+c['h']+by
    if s.crop_marks:
        for origin in xs:
            for x in (origin,origin+c['w']):
                if s.schema_version==2 and s.workflow=='saddle' and c['cols']==2 and abs(x-s.sheet_w/2)<.001:continue
                line(x,bottom-1,x,bottom-4); line(x,top+1,x,top+4)
        for origin in ys:
            for y in (origin,origin+c['h']):
                if s.schema_version==2 and s.workflow=='saddle' and c['rows']==2 and abs(y-s.sheet_h/2)<.001:continue
                line(left-1,y,left-4,y); line(right+1,y,right+4,y)
    if s.crosses:
        for x,y in [(left-3,bottom-3),(right+3,bottom-3),(left-3,top+3),(right+3,top+3)]:
            line(x-1.5,y,x+1.5,y); line(x,y-1.5,x,y+1.5)
    if s.center_cross:
        dx=dy=0
        x=s.sheet_w/2;y=s.sheet_h/2
        line(x-3,y,x+3,y);line(x,y-3,x,y+3)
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
                    p=source_pages[number]; g=page_geometry(p)
                    # Normalize only the in-memory composition source; retain the uploaded file.
                    for box,values in g['normalized_boxes'].items():p.obj['/'+box]=pikepdf.Array(values)
                    form=p.as_form_xobject(handle_transformations=False)
                    x0,y0,x1,y1=g['trim']
                    if s.schema_version==2:
                        edges=plan['page_bleeds'][number]
                        shift=g['rotation']//90
                        raw=edges[-shift:]+edges[:-shift] if shift else edges
                        l,bo,r,t=[v*PT/g['unit'] for v in raw]
                    else:l=bo=r=t=b*PT/g['unit']
                    form.BBox=pikepdf.Array([x0-l,y0-bo,x1+r,y1+t])
                    matrix=matrix_for_page(g)
                    if info.get('mixed_trim'):
                        # Centre each original trim within the common largest-page envelope.
                        matrix[4]+=(info['trim_w']-g['width'])*PT/2
                        matrix[5]+=(info['trim_h']-g['height'])*PT/2
                    form.Matrix=pikepdf.Array(matrix); cache[number]=form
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
        pdf.docinfo['/Producer']=f'PrintReady Imposition Service {VERSION} / pikepdf {pikepdf.__version__}'
        pdf.docinfo['/Title']=('Kitap içi forma yerleşimi — standart PDF' if s.language=='tr' else 'Imposed book interior — ordinary PDF')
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
                # Recoverable syntax diagnostics do not prevent the user from exporting.
                # Opening/reading failures and geometry/count checks above remain fatal.
                from .job_logs import safe_message
                structural_warnings=[safe_message(problem) for problem in problems]
            if cancelled(): raise InterruptedError('Job cancelled')
            temp.replace(target)
        finally:
            temp.unlink(missing_ok=True)
    return dict(sheet_w=s.sheet_w,sheet_h=s.sheet_h,dimension_tolerance_mm=.001,pages=len(plan['sides']),
        geometry_verified=True,mixed_trim=bool(info.get('mixed_trim')),source_warnings=info.get('warnings',[]),structural_warnings=structural_warnings,
        structural_warning_count=len(structural_warnings),pdfx_validated=False,sha256=digest(target),size=target.stat().st_size)
