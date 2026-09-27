import math
from pathlib import Path
import pikepdf
import pytest
import pypdfium2 as pdfium
from backend.engine import Settings, PT, inspect_pdf, recommend, make_plan, compose, calibration_pdf

def fixture_pdf(path:Path,n=17,w=130,h=195,bleed=0,rotation=0,origin=0,unit=1):
    pdf=pikepdf.Pdf.new()
    font=pdf.make_indirect(pikepdf.Dictionary(Type=pikepdf.Name.Font,Subtype=pikepdf.Name.Type1,BaseFont=pikepdf.Name.Helvetica))
    for i in range(n):
        # The raw trim is reversed for a source rotated by 90 degrees.
        rw,rh=(h,w) if rotation in (90,270) else (w,h)
        x=origin+bleed*PT/unit; y=origin+bleed*PT/unit
        p=pdf.add_blank_page(page_size=((rw+2*bleed)*PT/unit,(rh+2*bleed)*PT/unit))
        p.mediabox=pikepdf.Array([origin,origin,origin+(rw+2*bleed)*PT/unit,origin+(rh+2*bleed)*PT/unit])
        p.trimbox=pikepdf.Array([x,y,x+rw*PT/unit,y+rh*PT/unit]);p.bleedbox=p.mediabox
        p.obj.Rotate=rotation;p.obj.UserUnit=unit
        p.obj.Resources=pikepdf.Dictionary(Font=pikepdf.Dictionary(F1=font))
        p.obj.Contents=pdf.make_stream(f'q 0 g BT /F1 20 Tf {x+20} {y+40} Td (SOURCE PAGE {i+1}) Tj ET 0.1 0.3 0.7 rg {x+20} {y+70} 30 20 re f Q'.encode())
    pdf.save(path)
    return path

@pytest.mark.parametrize('trim,sheet,expected',[((130,195),(285,410),4),((140,210),(285,440),4),((160,230),(330,480),4),((210,210),(330,480),2),((210,297),(330,480),2)])
def test_geometric_presets(trim,sheet,expected):
    info=dict(trim_w=trim[0],trim_h=trim[1],page_count=33,detected_bleed=0,available_bleed=0)
    s=Settings(trim_w=trim[0],trim_h=trim[1],sheet_w=sheet[0],sheet_h=sheet[1],crop_marks=False,crosses=False,margin=0)
    assert recommend(info,s)['selected']['nup']==expected

@pytest.mark.parametrize('n',[1,2,3,7,8,9,17,101])
@pytest.mark.parametrize('flip',['long','short'])
def test_physical_cut_stack(n,flip):
    info=dict(trim_w=130,trim_h=195,page_count=n,detected_bleed=0,available_bleed=0)
    s=Settings(margin=0,crop_marks=False,crosses=False,copies=2,batch_sheets=3,flip=flip)
    plan=make_plan(info,s);c=plan['selected'];allpages=[]
    for copy in (1,2):
        sequence=[]
        batches=sorted({v['batch'] for v in plan['sides'] if v['copy']==copy})
        for batch in batches:
            fronts=[v for v in plan['sides'] if v['copy']==copy and v['batch']==batch and not v['back']]
            backs=[v for v in plan['sides'] if v['copy']==copy and v['batch']==batch and v['back']]
            for cell in range(c['nup']):
                for front,back in zip(fronts,backs):
                    a=front['slots'][cell]
                    # Locate the back by physical geometry, not by its cell id.
                    tx=s.sheet_w-a['x']-c['w'] if plan['mirror_axis']=='x' else a['x']
                    ty=s.sheet_h-a['y']-c['h'] if plan['mirror_axis']=='y' else a['y']
                    candidates=[b for b in back['slots'] if abs(b['x']-tx)<1e-6 and abs(b['y']-ty)<1e-6]
                    assert len(candidates)==1
                    b=candidates[0]
                    # Independent head-direction check after the physical duplex reflection.
                    front_angle=math.radians(a['rotation']);back_angle=math.radians(b['rotation'])
                    front_up=(-math.sin(front_angle),math.cos(front_angle))
                    back_up=(-math.sin(back_angle),math.cos(back_angle))
                    physical_up=(-back_up[0],back_up[1]) if plan['mirror_axis']=='x' else (back_up[0],-back_up[1])
                    assert physical_up==pytest.approx(front_up,abs=1e-9)
                    if a['page'] is not None: sequence.append(a['page'])
                    if b['page'] is not None: sequence.append(b['page'])
        assert sequence==list(range(n))
        allpages.extend(sequence)
    assert len(allpages)==n*2

@pytest.mark.parametrize('rotation',[0,90,180,270])
@pytest.mark.parametrize('unit',[1,2])
def test_source_geometry_and_output(tmp_path,rotation,unit):
    source=fixture_pdf(tmp_path/'input.pdf',n=9,bleed=3,rotation=rotation,origin=25,unit=unit)
    info=inspect_pdf(source)
    assert info['trim_w']==pytest.approx(130,abs=.01)
    assert info['detected_bleed']==pytest.approx(3,abs=.01)
    s=Settings(sheet_w=330,sheet_h=480)
    plan=make_plan(info,s)
    target=tmp_path/'out.pdf'
    report=compose(source,target,s,info,plan)
    assert report['geometry_verified'] and not report['pdfx_validated']
    with pikepdf.open(target) as pdf:
        assert len(pdf.pages)==plan['output_pages']
        assert float(pdf.pages[0].mediabox[2])/PT==pytest.approx(330,abs=.001)
        assert '/P0' in pdf.pages[0].obj.Resources.XObject
    rendered=pdfium.PdfDocument(target)
    texts=' '.join(rendered[i].get_textpage().get_text_range() for i in range(len(rendered)))
    for number in range(1,10): assert f'SOURCE PAGE {number}' in texts
    rendered.close()

def test_bleed_missing_and_failure(tmp_path):
    source=fixture_pdf(tmp_path/'input.pdf',n=2)
    info=inspect_pdf(source)
    with pytest.raises(ValueError,match='Requested bleed'): recommend(info,Settings(bleed_mode='manual',bleed=3))
    with pytest.raises(ValueError,match='No layout'): recommend(info,Settings(sheet_w=100,sheet_h=100))
    with pytest.raises(ValueError,match='Source trim'): recommend(info,Settings(trim_w=140))
    plan=make_plan(info,Settings())
    with pytest.raises(ValueError,match='PDF/X'): compose(source,tmp_path/'x.pdf',Settings(output='pdfx1a'),info,plan)

def test_offset_reserve_and_landscape():
    info=dict(trim_w=130,trim_h=195,page_count=20,detected_bleed=0,available_bleed=0)
    for flip in ('long','short'):
        s=Settings(sheet_w=480,sheet_h=330,flip=flip,offset_x=4,offset_y=-3)
        plan=make_plan(info,s);c=plan['selected']
        assert plan['mirror_axis']==('y' if flip=='long' else 'x')
        for side in plan['sides']:
            for slot in side['slots']:
                assert slot['x']>=s.margin and slot['x']+c['w']<=s.sheet_w-s.margin
                assert slot['y']>=s.margin and slot['y']+c['h']<=s.sheet_h-s.margin

@pytest.mark.parametrize('flip',['long','short'])
def test_rotated_back_head_alignment(flip):
    info=dict(trim_w=210,trim_h=297,page_count=12,detected_bleed=0,available_bleed=0)
    s=Settings(trim_w=210,trim_h=297,sheet_w=330,sheet_h=480,flip=flip)
    plan=make_plan(info,s)
    assert plan['selected']['rotation']==90
    a=plan['sides'][0]['slots'][0];b=plan['sides'][1]['slots'][0]
    def up(slot):
        theta=math.radians(slot['rotation']);return (-math.sin(theta),math.cos(theta))
    f=up(a);b=up(b)
    reflected=(-b[0],b[1]) if plan['mirror_axis']=='x' else (b[0],-b[1])
    assert reflected==pytest.approx(f,abs=1e-9)

def test_cancellation_does_not_publish(tmp_path):
    source=fixture_pdf(tmp_path/'input.pdf');info=inspect_pdf(source);s=Settings();plan=make_plan(info,s);target=tmp_path/'out.pdf'
    with pytest.raises(InterruptedError): compose(source,target,s,info,plan,cancelled=lambda:True)
    assert not target.exists()

def test_calibration_and_source_color_operators(tmp_path):
    target=tmp_path/'calibration.pdf';calibration_pdf(target,Settings())
    with pikepdf.open(target) as pdf: assert len(pdf.pages)==2
    source=fixture_pdf(tmp_path/'colors.pdf',n=2)
    with pikepdf.open(source,allow_overwriting_input=True) as pdf:
        pdf.pages[0].obj.Contents=pdf.make_stream(b'q 0.2 0.4 0.1 0 k 30 30 40 40 re f 0.5 g 80 30 40 40 re f Q')
        pdf.save(source)
    info=inspect_pdf(source);s=Settings();plan=make_plan(info,s);compose(source,tmp_path/'imposed.pdf',s,info,plan)
    with pikepdf.open(tmp_path/'imposed.pdf') as pdf:
        form=pdf.pages[0].obj.Resources.XObject['/P0']
        assert b'0.2 0.4 0.1 0 k' in form.read_bytes()
        assert b'0.5 g' in form.read_bytes()

def test_inherited_rotation(tmp_path):
    source=fixture_pdf(tmp_path/'inherited.pdf',n=2,rotation=90)
    with pikepdf.open(source,allow_overwriting_input=True) as pdf:
        for page in pdf.pages:
            page.obj.Parent.Rotate=90
            del page.obj['/Rotate']
        pdf.save(source)
    info=inspect_pdf(source)
    assert info['trim_w']==pytest.approx(130,abs=.01)
    assert info['trim_h']==pytest.approx(195,abs=.01)
