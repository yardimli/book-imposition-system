import math
import pytest
import pikepdf
from backend.engine import Settings,inspect_pdf,make_plan,recommend,compose,marks_commands,PT
from backend.filenames import imposed_filename
from tests.test_engine import fixture_pdf

def info(n=17):return dict(page_count=n,trim_w=130,trim_h=195,detected_bleed=0,available_bleed=0)
def settings(**kw):return Settings(**dict(schema_version=2,sheet_w=300,sheet_h=450,grid_mode='manual',rows=2,cols=2,margin=5,crop_marks=False,crosses=False,**kw))

@pytest.mark.parametrize('flip',['long','short'])
@pytest.mark.parametrize('orientation',['upright','rotated'])
def test_v2_duplex_reconstruction(flip,orientation):
    s=Settings(schema_version=2,sheet_w=450,sheet_h=450,grid_mode='manual',rows=2,cols=2,crop_marks=False,crosses=False,flip=flip,orientation=orientation,copies=2,batch_sheets=2)
    p=make_plan(info(35),s);c=p['selected']
    for copy in (1,):
        read=[]
        for batch in sorted({v['batch'] for v in p['sides'] if v['copy']==copy}):
            fronts=[v for v in p['sides'] if v['copy']==copy and v['batch']==batch and not v['back']]
            backs=[v for v in p['sides'] if v['copy']==copy and v['batch']==batch and v['back']]
            for cell in range(4):
                for f,b in zip(fronts,backs):
                    a=f['slots'][cell];x=s.sheet_w-a['x']-c['w'] if p['mirror_axis']=='x' else a['x'];y=s.sheet_h-a['y']-c['h'] if p['mirror_axis']=='y' else a['y']
                    z=next(v for v in b['slots'] if abs(v['x']-x)<1e-6 and abs(v['y']-y)<1e-6)
                    assert (z['rotation']-a['rotation'])%360==(0 if flip=='long' else 180)
                    def up(v):r=math.radians(v['rotation']);return [-math.sin(r),math.cos(r)]
                    physical=up(z);physical[0 if p['mirror_axis']=='x' else 1]*=-1
                    assert physical==pytest.approx(up(a),abs=1e-8)
                    read.extend(v for v in [a['page'],z['page']] if v is not None)
        assert read==list(range(35))

def test_multi_up_separate_complete_books():
    p=make_plan(info(9),settings(workflow='multi_up',copies=5))
    assert p['sheets']==5
    assert p['book_count']==4
    for block in range(1,5):
        sequence=[slot['page'] for side in p['sides'] for slot in side['slots'] if slot['block']==block and slot['page'] is not None]
        assert sequence==list(range(9))

@pytest.mark.parametrize('n',[4,8,12,17])
def test_saddle_signatures(n):
    s=settings(workflow='saddle',signature_pages=8)
    p=make_plan(info(n),s)
    for sig in p['signatures']:
        assert sig['padded']%4==0
    used=[slot['page'] for side in p['sides'] for slot in side['slots'] if slot['page'] is not None]
    assert sorted(used)==list(range(n))
    for i,sig in enumerate(p['signatures'],1):
        fs=[side for side in p['sides'] if side['signature']==i and not side['back']]
        bs=[side for side in p['sides'] if side['signature']==i and side['back']]
        for k,(f,b) in enumerate(zip(fs,bs)):
            assert f['slots'][1]['page']==sig['start']+2*k
            assert b['slots'][1]['page']==(sig['start']+2*k+1 if sig['start']+2*k+1<n else None)
    assert p['selected']['rows']==1 and p['selected']['cols']==2

@pytest.mark.parametrize('flip',['long','short'])
@pytest.mark.parametrize('orientation',['upright','rotated'])
def test_repeat_matching_duplex_grids(tmp_path,flip,orientation):
    s=Settings(schema_version=2,workflow='repeat',repeat_page=3,repeat_back_page=7,copies=3,
        sheet_w=450,sheet_h=450,grid_mode='manual',rows=2,cols=2,orientation=orientation,
        crop_marks=False,crosses=False,flip=flip,offset_x=1,offset_y=-2)
    p=make_plan(info(),s);c=p['selected']
    assert p['sheets']==1 and p['output_pages']==2 and p['duplex']
    assert p['blanks']==0 and p['book_count']==0
    for f,b in zip(p['sides'][::2],p['sides'][1::2]):
        assert not f['back'] and b['back']
        assert all(v['page']==2 for v in f['slots'])
        assert all(v['page']==6 for v in b['slots'])
        for front in f['slots']:
            x=s.sheet_w-front['x']-c['w'] if p['mirror_axis']=='x' else front['x']
            y=s.sheet_h-front['y']-c['h'] if p['mirror_axis']=='y' else front['y']
            back=next(v for v in b['slots'] if abs(v['x']-x-s.offset_x)<1e-6 and abs(v['y']-y-s.offset_y)<1e-6)
            def up(v):angle=math.radians(v['rotation']);return [-math.sin(angle),math.cos(angle)]
            physical=up(back);physical[0 if p['mirror_axis']=='x' else 1]*=-1
            assert physical==pytest.approx(up(front),abs=1e-8)
    source=fixture_pdf(tmp_path/'numbered.pdf');i=inspect_pdf(source);plan=make_plan(i,s)
    target=tmp_path/'duplex.pdf';compose(source,target,s,i,plan)
    import pypdfium2 as pdfium
    doc=pdfium.PdfDocument(str(target))
    assert len(doc)==2
    for j in range(2):
        text=doc[j].get_textpage().get_text_range()
        assert text.count('SOURCE PAGE '+('3' if j%2==0 else '7'))==4
    doc.close()


def test_repeat_checks_back_bounds_and_bleed():
    with pytest.raises(ValueError,match='PAGE_RANGE'):
        make_plan(info(1),settings(workflow='repeat',repeat_back_page=2))
    i=info(3);i['edge_pages']=[dict(available=[3]*4,declared=[0]*4),dict(available=[1]*4,declared=[1]*4),dict(available=[0]*4,declared=[0]*4)]
    s=settings(workflow='repeat',edge_bleed=True,bleed_mode='manual',bleed_top=2,repeat_back_page=2)
    with pytest.raises(ValueError,match=r'BLEED_BOUNDS\|2'):make_plan(i,s)
    plan=make_plan(i,s.model_copy(update={'repeat_back_page':1}))
    assert plan['selected']['by']==2 # The unused third page does not block the job.
    auto=make_plan(i,s.model_copy(update={'bleed_mode':'auto'}))
    assert auto['selected']['by']==1 # Fit must include the back page's declared bleed.


def test_fit_explains_and_never_substitutes_grid():
    i=dict(info(),trim_w=130.18,trim_h=204.96,detected_bleed=2.12,available_bleed=2.12)
    s=Settings(schema_version=2,trim_w=130.18,trim_h=204.96,grid_mode='manual',rows=2,cols=2,sheet_w=300,sheet_h=430)
    with pytest.raises(ValueError,match='GRID_FIT'):recommend(i,s)
    assert recommend(i,s.model_copy(update={'sheet_h':450}))['selected']['nup']==4

def test_asymmetric_source_bleed(tmp_path):
    source=fixture_pdf(tmp_path/'source.pdf',n=2,bleed=3)
    with pikepdf.open(source,allow_overwriting_input=True) as pdf:
        for i,p in enumerate(pdf.pages):
            box=list(p.bleedbox);trim=list(p.trimbox);box[0 if i==0 else 2]=trim[0 if i==0 else 2];p.bleedbox=pikepdf.Array(box)
        pdf.save(source)
    i=inspect_pdf(source);s=settings(edge_bleed=True)
    p=make_plan(i,s)
    assert p['page_bleeds'][0]==pytest.approx([0,3,3,3])
    assert p['page_bleeds'][1]==pytest.approx([3,3,0,3])
    target=tmp_path/'out.pdf';compose(source,target,s,i,p)
    with pikepdf.open(target) as pdf:
        box=list(pdf.pages[0].obj.Resources.XObject['/P0'].BBox)
        assert float(box[0])/PT==pytest.approx(3,abs=.001)
        assert float(box[2])/PT==pytest.approx(136,abs=.001)

def test_fixed_center_cross_and_safe_name():
    s=settings(center_cross=True,offset_x=3,offset_y=-2)
    p=make_plan(info(),s);front=marks_commands(s,p['selected'],False);back=marks_commands(s,p['selected'],True)
    assert front==back # only the centre cross is enabled
    assert f'{150*PT:.6f} {(225-3)*PT:.6f} m' in front
    assert imposed_filename('Türkçe Kitap.pdf')=='Türkçe Kitap_PrintReady_IMPOSITION.pdf'
    assert '\r' not in imposed_filename('../book\r\n.pdf')

@pytest.mark.parametrize('rotation',[0,90,180,270])
def test_rotated_asymmetric_bleed(tmp_path,rotation):
    source=fixture_pdf(tmp_path/'rotated.pdf',n=1,bleed=3,rotation=rotation)
    with pikepdf.open(source,allow_overwriting_input=True) as pdf:
        p=pdf.pages[0];box=list(p.bleedbox);box[0]=p.trimbox[0];p.bleedbox=pikepdf.Array(box);pdf.save(source)
    i=inspect_pdf(source);raw=[0,3,3,3];shift=rotation//90
    expected=raw[shift:]+raw[:shift]
    assert i['edge_pages'][0]['declared']==pytest.approx(expected)
    s=settings(edge_bleed=True);plan=make_plan(i,s);target=tmp_path/'imposed.pdf';compose(source,target,s,i,plan)
    with pikepdf.open(target) as pdf:
        assert float(pdf.pages[0].obj.Resources.XObject['/P0'].BBox[0])/PT==pytest.approx(3,abs=.001)

@pytest.mark.parametrize('workflow',['sequential','multi_up','saddle','repeat'])
def test_all_workflow_pdf_outputs(tmp_path,workflow):
    source=fixture_pdf(tmp_path/'book.pdf',n=9);i=inspect_pdf(source);s=settings(workflow=workflow,copies=4,center_cross=True)
    p=make_plan(i,s);out=tmp_path/f'{workflow}.pdf';compose(source,out,s,i,p)
    with pikepdf.open(out) as pdf:
        assert len(pdf.pages)==p['output_pages']
        assert all(float(page.mediabox[2])/PT==pytest.approx(300,abs=.001) for page in pdf.pages)

@pytest.mark.parametrize('language',['en','tr'])
def test_calibration_unicode_dimensions(tmp_path,language):
    import pypdfium2 as pdfium
    from backend.engine import calibration_pdf
    target=tmp_path/'calibration.pdf'
    s=settings(language=language,center_cross=True,offset_x=1,offset_y=-1)
    calibration_pdf(target,s)
    with pikepdf.open(target) as p:
        assert len(p.pages)==2
        for page in p.pages:
            assert list(map(float,page.mediabox))==pytest.approx([0,0,300*PT,450*PT],abs=.001)
    doc=pdfium.PdfDocument(str(target))
    text=doc[0].get_textpage().get_text_range()
    assert ('KALİBRASYON' if language=='tr' else 'CALIBRATION') in text
    assert ('ÖN' if language=='tr' else 'FRONT') in text
    doc.close()

@pytest.mark.parametrize('sheet_h,valid',[(420,False),(430,False),(450,True)])
def test_reported_2x2_dimensions(sheet_h,valid):
    i=dict(page_count=236,trim_w=130.18,trim_h=204.96,detected_bleed=2.12,available_bleed=2.12)
    s=Settings(schema_version=2,trim_w=130.18,trim_h=204.96,sheet_w=300 if sheet_h>420 else 285,sheet_h=sheet_h,grid_mode='manual',rows=2,cols=2,margin=5,gutter=0)
    if valid:assert recommend(i,s)['selected']['nup']==4
    else:
        with pytest.raises(ValueError,match='GRID_FIT'):recommend(i,s)


@pytest.mark.parametrize('copies',[1,2,5,1000])
@pytest.mark.parametrize('rows,cols',[(1,2),(1,3),(2,2)])
def test_printer_quantity_fills_every_position(copies,rows,cols):
    s=Settings(schema_version=2,workflow='multi_up',copies=copies,grid_mode='manual',rows=rows,cols=cols,sheet_w=600,sheet_h=600,crop_marks=False,crosses=False)
    p=make_plan(info(9),s)
    assert p['book_count']==rows*cols and p['sheets']==5
    assert p['blanks']==rows*cols
    for side in p['sides'][:-1]:assert all(slot['page'] is not None for slot in side['slots'])
    assert all(slot['page'] is None for slot in p['sides'][-1]['slots'])
    assert p['copy_policy']=='printer'


@pytest.mark.parametrize('orientation',['upright','rotated'])
@pytest.mark.parametrize('flip',['long','short'])
@pytest.mark.parametrize('binding',['left','right'])
@pytest.mark.parametrize('n,signature',[(24,0),(17,8)])
def test_two_booklet_saddle_matches_single(orientation,flip,binding,n,signature):
    s=Settings(schema_version=2,workflow='saddle_two',rows=2,cols=2,
        sheet_w=460,sheet_h=460,orientation=orientation,flip=flip,binding=binding,
        signature_pages=signature,crop_marks=False,crosses=False,bleed_mode='manual',bleed=2)
    source=info(n);source['available_bleed']=3
    two=make_plan(source,s)
    single=make_plan(source,s.model_copy(update={'workflow':'saddle'}))
    assert two['book_count']==2
    assert two['sheets']==single['sheets']
    assert two['blanks']==2*single['blanks']
    assert two['signature_count']==2*single['signature_count']
    assert two['selected']['nup']==4
    assert two['page_bleeds']==single['page_bleeds']
    for side,reference in zip(two['sides'],single['sides']):
        for block in (1,2):
            slots=[v for v in side['slots'] if v['block']==block]
            assert [v['page'] for v in slots]==[v['page'] for v in reference['slots']]
            assert [v['rotation'] for v in slots]==[v['rotation'] for v in reference['slots']]
            assert len(slots)==2
    c=two['selected']
    for front,back in zip(two['sides'][::2],two['sides'][1::2]):
        for f,b in zip(front['slots'],back['slots']):
            assert b['x']==pytest.approx(s.sheet_w-f['x']-c['w'] if two['mirror_axis']=='x' else f['x'])
            assert b['y']==pytest.approx(s.sheet_h-f['y']-c['h'] if two['mirror_axis']=='y' else f['y'])
    for block in (1,2):
        assert sorted(v['page'] for side in two['sides'] for v in side['slots'] if v['block']==block and v['page'] is not None)==list(range(n))


def test_two_booklet_pdf_export(tmp_path):
    source=fixture_pdf(tmp_path/'source.pdf',n=24)
    data=inspect_pdf(source)
    s=Settings(schema_version=2,workflow='saddle_two',rows=2,cols=2,sheet_w=460,sheet_h=460,
        trim_w=data['trim_w'],trim_h=data['trim_h'],crop_marks=False,crosses=False)
    plan=make_plan(data,s);out=tmp_path/'two.pdf'
    report=compose(source,out,s,data,plan)
    assert report['geometry_verified']
    with pikepdf.open(out) as pdf:
        assert len(pdf.pages)==12
        assert not pdf.check_pdf_syntax()
        assert all(len(page.Resources.XObject)==2 for page in pdf.pages)
