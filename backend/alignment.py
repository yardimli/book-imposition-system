"""Bounded, local body-text measurements in displayed trim coordinates (mm)."""
import base64
import io
import json
import math
import tempfile
from statistics import median
from pathlib import Path
from .engine import PT, Settings, compose, make_plan, matrix_for_page, page_geometry

def body(page, g, info):
    text=page.get_textpage()
    a,b,c,d,x,y=matrix_for_page(g)
    lines=[]
    try:
        count=text.count_chars()
        if count>16000:return None
        for i in range(count):
            l,bottom,r,top=text.get_charbox(i)
            if r<=l or top<=bottom:continue
            xx=sorted(((a*l+c*bottom+x)/PT,(a*r+c*top+x)/PT))
            yy=sorted(((b*l+d*bottom+y)/PT,(b*r+d*top+y)/PT))
            if not (0<=xx[0]<xx[1]<=g['width'] and .06*g['height']<yy[0]<yy[1]<.94*g['height']):continue
            if yy[1]-yy[0]<.5:continue
            lines.append((yy[0],xx[0],xx[1],yy[1]))
    finally:text.close()
    groups=[]
    for low,left,right,high in sorted(lines):
        if not groups or low-groups[-1][0]>1.6:groups.append([low,left,right,high,1])
        else:
            row=groups[-1]
            row[1]=min(left,row[1]);row[2]=max(right,row[2]);row[3]=max(high,row[3]);row[4]+=1
    rows=[v for v in groups if v[4]>=12 and v[2]-v[1]>.35*g['width']]
    if len(rows)<7:return None
    pitch=median(q[0]-p[0] for p,q in zip(rows,rows[1:]))
    while len(rows)>2 and rows[1][0]-rows[0][0]>1.8*pitch:rows.pop(0)
    while len(rows)>2 and rows[-1][0]-rows[-2][0]>1.8*pitch:rows.pop()
    if len(rows)<7 or rows[-1][0]-rows[0][0]<.45*g['height']:return None
    dx=(info['trim_w']-g['width'])/2
    dy=(info['trim_h']-g['height'])/2
    # Robust outer line edges avoid paragraph indents and short final lines.
    k=len(rows)//5
    return [round(v,3) for v in (sorted(v[1] for v in rows)[k]+dx,rows[0][0]+dy,
        sorted(v[2] for v in rows)[-1-k]+dx,rows[-1][3]+dy)]

def sample(plan):
    unique={}
    sides=plan['sides']
    for front,back in zip(sides[::2],sides[1::2]):
        for f,b in zip(front['slots'],back['slots']):
            key=(f['page'],b['page'])
            if None not in key:unique.setdefault(key,(front['sheet'],f,b))
    pairs=list(unique.values())
    return pairs if len(pairs)<=20 else [pairs[round(i*(len(pairs)-1)/19)] for i in range(20)]

def measure(source,info,pairs):
    import pikepdf
    import pypdfium2 as pdfium
    cache=source.with_name('text-bounds-v1.json')
    try:boxes=json.loads(cache.read_text())
    except (OSError,ValueError):boxes={}
    missing={slot['page'] for _,f,b in pairs for slot in (f,b) if str(slot['page']) not in boxes}
    if missing:
        with pikepdf.open(source) as pdf, pdfium.PdfDocument(source) as doc:
            for i in missing:
                page=doc[i]
                try:boxes[str(i)]=body(page,page_geometry(pdf.pages[i]),info)
                finally:page.close()
        with tempfile.NamedTemporaryFile(mode='w',dir=source.parent,delete=False) as tmp:
            json.dump(boxes,tmp)
        Path(tmp.name).replace(cache)
    return boxes

def placed(box,slot,s):
    l,b,r,t=box
    w,h=s.trim_w,s.trim_h
    for _ in range(slot['rotation']//90):
        l,b,r,t=h-t,l,h-b,r
        w,h=h,w
    return [l+slot['x'],b+slot['y'],r+slot['x'],t+slot['y']]

def analyze(plan,s,pairs,boxes):
    results=[]
    axis=plan['mirror_axis']
    for sheet,f,b in pairs:
        front,back=[boxes.get(str(slot['page'])) for slot in (f,b)]
        if not front or not back:continue
        l,y,r,t=placed(front,f,s)
        if axis=='x':l,r=s.sheet_w-r,s.sheet_w-l
        else:y,t=s.sheet_h-t,s.sheet_h-y
        u,v,w,z=placed(back,b,s)
        results.append(dict(sheet=sheet,pages=[f['page']+1,b['page']+1],front=front,back=back,
            dx=round((l+r-u-w)/2,2),dy=round((y+t-v-z)/2,2),
            size_difference=round(max(abs(r-l-w+u),abs(t-y-z+v)),2)))
    result=dict(sampled=len(pairs),measured=len(results),status='insufficient',examples=results[:4],
                sheet=results[len(results)//2]['sheet'] if results else pairs[len(pairs)//2][0] if pairs else 1)
    if not results:return result
    x,y=[median(row[k] for row in results) for k in ('dx','dy')]
    spread=sorted(max(abs(row['dx']-x),abs(row['dy']-y)) for row in results)
    result['variation_mm']=spread[math.ceil(.8*len(spread))-1]
    if len(results)<3 or len(results)*2<len(pairs):return result
    if result['variation_mm']>1 or median(v['size_difference'] for v in results)>2:
        result['status']='variable'
        return result
    offsets=dict(offset_x=round(s.offset_x+x,2),offset_y=round(s.offset_y+y,2))
    if max(map(abs,offsets.values()))>20:
        result['status']='out_of_range'
        return result
    result.update(status='consistent',recommended_absolute_mm=offsets)
    return result

def previews(source,info,s,plan,sheet):
    import pypdfium2 as pdfium
    from PIL import Image,ImageDraw,ImageOps
    sides=plan['sides'][2*sheet-2:2*sheet]
    scale=850/max(s.sheet_w,s.sheet_h)
    with tempfile.TemporaryDirectory(dir=source.parent) as folder:
        target=Path(folder)/'proof.pdf'
        compose(source,target,s,info,{**plan,'sides':sides})
        with pdfium.PdfDocument(target) as doc:
            images=[]
            for i in range(2):
                page=doc[i]
                bitmap=page.render(scale=scale/PT)
                images.append(bitmap.to_pil().convert('RGB').copy())
                bitmap.close();page.close()
    reverse=(ImageOps.mirror if plan['mirror_axis']=='x' else ImageOps.flip)(images[1])
    front=images[0].convert('L')
    back=reverse.convert('L')
    from PIL import ImageChops
    overlay=Image.merge('RGB',(back,ImageChops.darker(front,back),front))
    diagram=Image.new('RGB',front.size,'white')
    draw=ImageDraw.Draw(diagram)
    c=plan['selected']
    for slot in sides[0]['slots']:
        x=slot['x']*scale;y=(s.sheet_h-slot['y']-c['h'])*scale
        draw.rectangle((x,y,x+c['w']*scale,y+c['h']*scale),outline='#477abe',width=2)
        draw.text((x+5,y+5),str(slot['page']+1) if slot['page'] is not None else '-',fill='black')
    def encode(im):
        buf=io.BytesIO();im.save(buf,'PNG')
        return 'data:image/png;base64,'+base64.b64encode(buf.getvalue()).decode()
    return [encode(image) for image in [*images,overlay,diagram]]

def run(payload):
    from . import store
    args=json.loads(payload)
    project=store.project(args['id'])
    info=project['inspection']
    source=store.DATA/project['id']/'source.pdf'
    s=Settings.model_validate(args['settings']).model_copy(update={'override_layout':True})
    plan=make_plan(info,s)
    if 'sheet' in args:return previews(source,info,s,plan,args['sheet'])
    pairs=sample(plan)
    return analyze(plan,s,pairs,measure(source,info,pairs))
