"""Version-two grid validation, page assignments and duplex geometry (millimetres)."""
import math

def bleed_pages(info,s,warnings=None):
    warnings=[] if warnings is None else warnings
    result=[]
    for i in range(info['page_count']):
        data=info.get('edge_pages')
        av=data[i]['available'] if data else [info['available_bleed']]*4
        de=data[i]['declared'] if data else [info['detected_bleed']]*4
        if not s.edge_bleed:
            values=[info['detected_bleed'] if s.bleed_mode=='auto' else s.bleed]*4
        else:
            recto=(i%2==0)==s.first_recto
            inside_left=recto==(s.binding=='left')
            keys=['inside' if inside_left else 'outside','bottom','outside' if inside_left else 'inside','top']
            if s.workflow=='repeat':keys=['inside','bottom','outside','top'] # UI labels left/right in this mode.
            values=[(de[j] if s.bleed_mode=='auto' else getattr(s,'bleed_'+key)) if getattr(s,'use_'+key) else 0 for j,key in enumerate(keys)]
        if (s.workflow!='repeat' or i in (s.repeat_page-1,s.repeat_back_page-1)) and any(v>a+.01 for v,a in zip(values,av)):
            if not s.override_layout:raise ValueError(f'BLEED_BOUNDS|{i+1}')
            warnings.append(f'BLEED_BOUNDS|{i+1}')
            values=[min(v,max(0,a)) for v,a in zip(values,av)]
        result.append(values)
    return result

def recommend_v2(info,s):
    warnings=[]
    gx=s.gutter if s.gutter_x is None else s.gutter_x
    gy=s.gutter if s.gutter_y is None else s.gutter_y
    custom=s.column_x is not None or s.row_y is not None
    if custom and (s.grid_mode!='manual' or s.orientation=='auto' or s.workflow in ('saddle','saddle_two')):
        raise ValueError('POSITION_SETTINGS')
    if custom and (s.column_x is None or s.row_y is None or len(s.column_x)!=s.cols or len(s.row_y)!=s.rows):
        raise ValueError('POSITION_SETTINGS')
    if custom and (any(b<=a for a,b in zip(s.column_x,s.column_x[1:])) or any(b<=a for a,b in zip(s.row_y,s.row_y[1:]))):
        raise ValueError('POSITION_ORDER')
    if abs(info['trim_w']-s.trim_w)>.15 or abs(info['trim_h']-s.trim_h)>.15:
        warning=f'TRIM_MISMATCH|{info["trim_w"]:.2f}|{info["trim_h"]:.2f}'
        if not s.override_layout:raise ValueError(warning)
        warnings.append(warning)
    if s.workflow=='saddle_two' and (s.rows,s.cols)!=(2,2):raise ValueError('SADDLE_GRID')
    if s.workflow=='saddle' and s.saddle_manual_grid and (s.rows,s.cols) not in ((1,2),(2,1)):
        raise ValueError('SADDLE_GRID')
    if s.workflow in ('saddle','saddle_two') and (s.signature_pages%4 or gx!=0 or gy!=0):
        raise ValueError('SADDLE_SETTINGS')
    if s.workflow=='repeat' and max(s.repeat_page,s.repeat_back_page)>info['page_count']:raise ValueError('PAGE_RANGE')
    edges=bleed_pages(info,s,warnings)
    if s.workflow=='repeat':edges_for_fit=[edges[s.repeat_page-1],edges[s.repeat_back_page-1]]
    else:edges_for_fit=edges
    # Actual outer mark reach: crops 4 mm, corner crosses 4.5 mm, plus half stroke.
    reserve=max(4 if s.crop_marks else 0,4.5 if s.crosses else 0)+(.05 if s.crop_marks or s.crosses else 0)
    if s.marks_no_layout:reserve=0
    dx=abs(s.offset_x)
    dy=abs(s.offset_y)
    mx=s.margin+reserve+dx;my=s.margin+reserve+dy
    candidates=[];rejected=[];fallback=[]
    rotations=[0,90] if s.orientation=='auto' else [90 if s.orientation=='rotated' else 0]
    if s.workflow=='saddle' and s.saddle_manual_grid:
        wanted=90 if s.rows==2 else 0
        rotations=[r for r in rotations if r==wanted]
        if not rotations:raise ValueError('SADDLE_ORIENTATION')
    for rot in rotations:
        rotated=[([e[3],e[0],e[1],e[2]] if rot else e) for e in edges_for_fit]
        # Symmetric envelope protects both orientations of every duplex placement.
        bx=max(max(e[0],e[2]) for e in rotated);by=max(max(e[1],e[3]) for e in rotated)
        w,h=(s.trim_h,s.trim_w) if rot else (s.trim_w,s.trim_h)
        px=w+2*bx+gx;py=h+2*by+gy
        if s.workflow in ('saddle','saddle_two'):
            rows,cols=(2,2) if s.workflow=='saddle_two' else ((2,1) if rot else (1,2))
            if rot:py=h
            else:px=w
        elif s.grid_mode=='manual':rows,cols=s.rows,s.cols
        else:
            cols=min(8,math.floor((s.sheet_w-2*mx+gx)/px))
            rows=min(8,math.floor((s.sheet_h-2*my+gy)/py))
        bw=(cols-1)*px+w+2*bx;bh=(rows-1)*py+h+2*by
        rw=bw+2*mx;rh=bh+2*my
        if not custom and (rows<1 or cols<1 or rw>s.sheet_w+.00001 or rh>s.sheet_h+.00001):
            rejected.append({'rotation':rot,'required_w':round((max(1,cols)-1)*px+w+2*bx+2*mx,2),'required_h':round((max(1,rows)-1)*py+h+2*by+2*my,2)})
            if not s.override_layout:continue
            rows=max(1,rows);cols=max(1,cols)
            bw=(cols-1)*px+w+2*bx;bh=(rows-1)*py+h+2*by
            rw=bw+2*mx;rh=bh+2*my
            bucket=fallback
        else:bucket=candidates
        bucket.append(dict(id=f'{cols}x{rows}-{rot}',rows=rows,cols=cols,nup=rows*cols,rotation=rot,w=w,h=h,
            bx=bx,by=by,bleed=max(bx,by),x=(s.sheet_w-bw)/2+bx,y=(s.sheet_h-bh)/2+by,
            pitch_x=px,pitch_y=py,required_w=rw,required_h=rh,waste=round(100*(1-rows*cols*w*h/(s.sheet_w*s.sheet_h)),1)))
    if not candidates:
        sizes='; '.join(f'{v["rotation"]}°: {v["required_w"]:.2f} × {v["required_h"]:.2f} mm' for v in rejected)
        warning=f'GRID_FIT|{s.sheet_w:g} × {s.sheet_h:g}|{sizes}'
        if not s.override_layout:raise ValueError(warning)
        warnings.append(warning);candidates=fallback
    candidates.sort(key=lambda c:(-c['nup'],c['rotation']))
    c=candidates[0] if s.layout=='auto' else next((v for v in candidates if v['id']==s.layout),None)
    if c is None:
        if not s.override_layout:raise ValueError('LAYOUT_CHANGED')
        warnings.append('LAYOUT_CHANGED');c=candidates[0]
    for candidate in candidates:
        candidate['column_x']=[candidate['x']+i*candidate['pitch_x'] for i in range(candidate['cols'])]
        candidate['row_y']=[candidate['y']+i*candidate['pitch_y'] for i in range(candidate['rows'])]
    if custom:
        c['column_x']=list(s.column_x);c['row_y']=list(s.row_y)
        c['x']=s.column_x[0];c['y']=s.row_y[0]
        # Absolute trim origins. Protect bleed, marks and both duplex offsets.
        fits=(s.column_x[0]-c['bx']>=mx-.00001 and s.row_y[0]-c['by']>=my-.00001
            and s.column_x[-1]+c['w']+c['bx']<=s.sheet_w-mx+.00001
            and s.row_y[-1]+c['h']+c['by']<=s.sheet_h-my+.00001)
        overlap=(any(b-a<c['w']+2*c['bx']-.00001 for a,b in zip(s.column_x,s.column_x[1:]))
            or any(b-a<c['h']+2*c['by']-.00001 for a,b in zip(s.row_y,s.row_y[1:])))
        c['required_w']=s.column_x[-1]+c['w']+c['bx']+mx
        c['required_h']=s.row_y[-1]+c['h']+c['by']+my
        if not fits or overlap:
            warning='POSITION_FIT'
            if not s.override_layout:raise ValueError(warning)
            warnings.append(warning)
    c['custom_positions']=custom
    # Legacy copy values are accepted for saved-project compatibility, but ignored.
    s=s.model_copy(update={'copies':c['nup'] if s.workflow=='multi_up' else 1})
    n=info['page_count'];leaves=math.ceil(n/2);signatures=[]
    if s.workflow in ('saddle','saddle_two'):
        size=s.signature_pages or math.ceil(n/4)*4
        signatures=[{'start':i,'count':min(size,n-i),'padded':math.ceil(min(size,n-i)/4)*4} for i in range(0,n,size)]
        sheets=sum(v['padded']//4 for v in signatures);used=n*(2 if s.workflow=='saddle_two' else 1)
    elif s.workflow=='repeat':sheets=s.copies;used=2*sheets*c['nup']
    elif s.workflow=='multi_up':sheets=leaves*math.ceil(s.copies/c['nup']);used=n*s.copies
    else:sheets=math.ceil(leaves/c['nup'])*s.copies;used=n*s.copies
    duplex=True;output_pages=sheets*2
    if sheets>5000 or output_pages*c['nup']>200000:raise ValueError('JOB_LIMIT')
    axis=('x' if s.flip=='long' else 'y')
    if c['rotation']==90:axis='y' if axis=='x' else 'x'
    driver_flip='long' if (axis=='x')==(s.sheet_h>=s.sheet_w) else 'short'
    return dict(copy_policy='printer',validation_overridden=bool(s.override_layout),validation_warnings=warnings,selected=c,candidates=candidates,rejected=rejected,sheets=sheets,output_pages=output_pages,
        blanks=output_pages*c['nup']-used,bleed=max(max(e) for e in edges),page_bleeds=edges,
        duplex=duplex,signatures=signatures,mirror_axis=axis,driver_flip=driver_flip,
        center_warning=s.center_cross,workflow=s.workflow,language=s.language,
        book_count=2 if s.workflow=='saddle_two' else s.copies if s.workflow!='repeat' else 0,signature_count=len(signatures)*(2 if s.workflow=='saddle_two' else s.copies),
        fit_terms=dict(mark_reserve=reserve,margin=s.margin,offset_x=dx,offset_y=dy,bleed_x=c['bx'],bleed_y=c['by'],gutter=s.gutter,gutter_x=gx,gutter_y=gy))

def plan_v2(info,s):
    r=recommend_v2(info,s);c=r['selected'];n=info['page_count'];leaves=math.ceil(n/2);sides=[];sheet=0
    s=s.model_copy(update={'copies':c['nup'] if s.workflow=='multi_up' else 1})
    def emit(front,back,copy,batch,signature=0,blocks=None):
        nonlocal sheet
        sheet+=1
        for is_back,pages in [(False,front)]+([(True,back)] if back is not None else []):
            slots=[]
            for cell,page in enumerate(pages):
                row,col=divmod(cell,c['cols']);x=c['column_x'][col];y=c['row_y'][c['rows']-row-1]
                if is_back:
                    if r['mirror_axis']=='x':x=s.sheet_w-x-c['w']
                    else:y=s.sheet_h-y-c['h']
                    x+=s.offset_x;y+=s.offset_y
                rotation=(c['rotation']+(180 if is_back and s.flip=='short' else 0))%360
                slots.append(dict(page=page,cell=cell,x=x,y=y,rotation=rotation,block=(blocks[cell] if blocks else copy),blank_reason=('unused_book_position' if blocks and blocks[cell] is None else 'signature_padding' if s.workflow in ('saddle','saddle_two') else 'odd_reverse' if is_back and front[cell]==n-1 and n%2 else 'grid_padding') if page is None else None))
            sides.append(dict(sheet=sheet,back=is_back,copy=copy,batch=batch,signature=signature,slots=slots))
    if s.workflow=='repeat':
        for copy in range(s.copies):emit([s.repeat_page-1]*c['nup'],[s.repeat_back_page-1]*c['nup'],copy+1,1)
    elif s.workflow=='multi_up':
        for base in range(0,s.copies,c['nup']):
            blocks=[base+i+1 if base+i<s.copies else None for i in range(c['nup'])]
            for leaf in range(leaves):
                emit([2*leaf if b else None for b in blocks],[2*leaf+1 if b and 2*leaf+1<n else None for b in blocks],base+1,base//c['nup']+1,blocks=blocks)
    elif s.workflow in ('saddle','saddle_two'):
        for copy in range(s.copies):
            for number,sig in enumerate(r['signatures'],1):
                start=sig['start'];end=start+sig['count'];padded=sig['padded']
                def page(i):return start+i if start+i<end else None
                for k in range(padded//4):
                    front=[page(padded-1-2*k),page(2*k)]
                    # Back assignments are in FRONT physical-cell order; emit reflects them.
                    back=[page(padded-2-2*k),page(2*k+1)]
                    if s.binding=='right':front.reverse();back.reverse()
                    if c['rotation']==90:front.reverse();back.reverse()
                    if s.workflow=='saddle_two':
                        if c['rotation']==90:
                            front=[front[0],front[0],front[1],front[1]]
                            back=[back[0],back[0],back[1],back[1]]
                            blocks=[1,2,1,2]
                        else:
                            front=front*2;back=back*2;blocks=[1,1,2,2]
                        emit(front,back,1,number,number,blocks=blocks)
                    else:emit(front,back,copy+1,number,number)
    else:
        for copy in range(s.copies):
            for batch,start in enumerate(range(0,leaves,c['nup']*s.batch_sheets),1):
                count=min(c['nup']*s.batch_sheets,leaves-start);depth=math.ceil(count/c['nup'])
                for k in range(depth):
                    indices=[start+cell*depth+k for cell in range(c['nup'])]
                    emit([2*i if i<start+count and 2*i<n else None for i in indices],[2*i+1 if i<start+count and 2*i+1<n else None for i in indices],copy+1,batch)
    if s.workflow in ('saddle','saddle_two'):
        # Fold at the shared trim edge; inside bleed must not cross onto its neighbour.
        for side in sides:
            for slot in side['slots']:
                if slot['page'] is not None:
                    e=r['page_bleeds'][slot['page']][:]
                    # Determine raw displayed edge corresponding to the sheet fold.
                    # Direction toward the fold in sheet coordinates, converted to the
                    # source page's displayed orientation (before placement rotation).
                    if c['rotation']==90:
                        direction=(0,1 if slot['y']<s.sheet_h/2 else -1)
                    else:direction=(1 if slot['x']<s.sheet_w/2 else -1,0)
                    angle=math.radians(-slot['rotation'])
                    dx=round(direction[0]*math.cos(angle)-direction[1]*math.sin(angle))
                    dy=round(direction[0]*math.sin(angle)+direction[1]*math.cos(angle))
                    edge=2 if dx==1 else 0 if dx==-1 else 3 if dy==1 else 1
                    e[edge]=0;r['page_bleeds'][slot['page']]=e
    from .instructions import instructions
    r.update(sides=sides,instructions=instructions(s,r))
    return r
