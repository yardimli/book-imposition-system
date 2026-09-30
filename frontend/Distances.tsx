import React,{useEffect,useId,useState} from 'react';
import {LoaderCircle} from 'lucide-react';
import {t} from './i18n';
import type {Settings,Layout} from './main';
type Geometry=Layout & {mirror_axis:string};
type Measure={label:string;value:number;a:[number,number];b:[number,number]};
export function Distances({projectId,settings,load,renderControls}:{projectId?:string;settings:Settings;load:(id:string,s:Settings)=>Promise<Geometry>;renderControls:(geometry:Geometry|null)=>React.ReactNode}) {
 const [result,setResult]=useState<{geometry:Geometry;settings:Settings}|null>(null),[pending,setPending]=useState(true),[error,setError]=useState(''),[selected,setSelected]=useState(4);
 const arrow=useId().replace(/:/g,'');
 useEffect(()=>{let active=true;setPending(true);setError('');const timer=setTimeout(()=>{if(!projectId){setResult(null);setPending(false);return;}load(projectId,settings).then(geometry=>{if(active)setResult({geometry,settings});}).catch(e=>{if(active){setError(e.message);}}).finally(()=>{if(active)setPending(false);});},250);return()=>{active=false;clearTimeout(timer);};},[projectId,settings]);
 if(!result || !projectId)return <div className="distances-view"><div className="distance-workbench"><div className="distance-placeholder">{pending&&projectId?<p role="status"><LoaderCircle className="animate-spin" size={20}/>{t('Updating distances…')}</p>:<p role={error?'alert':undefined}>{t(error||'Upload an interior to see your layout')}</p>}</div><div className="distance-measurements">{renderControls(null)}</div></div></div>;
 const {geometry:g,settings:s}=result,c=g.selected;
 const xs=c.column_x||Array.from({length:c.cols},(_,i)=>c.x+i*c.pitch_x),ys=c.row_y||Array.from({length:c.rows},(_,i)=>c.y+i*c.pitch_y);
 const bx=c.bx??c.bleed,by=c.by??c.bleed,W=s.sheet_w,H=s.sheet_h;
 const x=xs[0],y=ys[0],right=xs[xs.length-1]+c.w,top=ys[ys.length-1]+c.h;
 const reserve=g.fit_terms?.mark_reserve||0,measures:Measure[]=[];
 const add=(label:string,value:number,a:[number,number],b:[number,number])=>measures.push({label,value,a,b});
 add('Sheet width',W,[0,-16],[W,-16]);add('Sheet height',H,[-16,0],[-16,H]);
 add('Page width on sheet',c.w,[x,y+c.h/2],[x+c.w,y+c.h/2]);add('Page height on sheet',c.h,[x+c.w/2,y],[x+c.w/2,y+c.h]);
 add('Left edge to trim',x,[0,H/2],[x,H/2]);add('Right trim to edge',W-right,[right,H/2],[W,H/2]);
 add('Bottom edge to trim',y,[W/2,0],[W/2,y]);add('Top trim to edge',H-top,[W/2,top],[W/2,H]);
 add('Sheet margin',s.margin,[0,12],[s.margin,12]);add('Mark reserve',reserve,[s.margin,24],[s.margin+reserve,24]);
 add('Bleed envelope X',bx,[x-bx,y+c.h*.3],[x,y+c.h*.3]);add('Bleed envelope Y',by,[x+c.w*.3,y-by],[x+c.w*.3,y]);
 xs.slice(1).forEach((v,i)=>add(`${t('Trim gap X')} ${i+1}`,v-xs[i]-c.w,[xs[i]+c.w,y+c.h*.7],[v,y+c.h*.7]));
 ys.slice(1).forEach((v,i)=>add(`${t('Trim gap Y')} ${i+1}`,v-ys[i]-c.h,[x+c.w*.7,ys[i]+c.h],[x+c.w*.7,v]));
 if(xs.length>1)add('Horizontal gutter (X)',s.gutter_x??s.gutter,[xs[0]+c.w+bx,y+c.h*.8],[xs[0]+c.w+bx+(s.gutter_x??s.gutter),y+c.h*.8]);
 if(ys.length>1)add('Vertical gutter (Y)',s.gutter_y??s.gutter,[x+c.w*.8,ys[0]+c.h+by],[x+c.w*.8,ys[0]+c.h+by+(s.gutter_y??s.gutter)]);
 xs.forEach((v,i)=>add(`${t('Column X')} ${i+1}`,v,[0,y+c.h*.2],[v,y+c.h*.2]));
 ys.forEach((v,i)=>add(`${t('Row Y')} ${i+1}`,v,[x+c.w*.2,0],[x+c.w*.2,v]));
 const backX=g.mirror_axis==='x'?W-x-c.w:x,backY=g.mirror_axis==='y'?H-y-c.h:y;
 add('Back offset X',s.offset_x,[backX,backY],[backX+s.offset_x,backY]);add('Back offset Y',s.offset_y,[backX+s.offset_x,backY],[backX+s.offset_x,backY+s.offset_y]);
 const index=Math.min(selected,measures.length-1),m=measures[index],isOffset=index>=measures.length-2;
 const left=Math.min(0,...xs.map(v=>v-bx))-45,bottom=Math.min(0,...ys.map(v=>v-by))-45;
 const vw=Math.max(W,right+bx)-left+45,vh=Math.max(H,top+by)-bottom+45;
 const X=(v:number)=>v,Y=(v:number)=>H-v;
 const a=[X(m.a[0]),Y(m.a[1])],b=[X(m.b[0]),Y(m.b[1])],horizontal=m.a[1]===m.b[1];
 const font=Math.max(W,H)/45;
 const fmt=(v:number)=>Number(v.toFixed(2)).toLocaleString(s.language,{maximumFractionDigits:2});
 return <div className="distances-view" aria-busy={pending}>
  <div className="distances-heading"><strong>{t('Setup')}</strong><span>{t('Front sheet · current settings')}</span>{pending&&<span role="status"><LoaderCircle className="animate-spin" size={15}/>{t('Updating distances…')}</span>}</div>
  <p>{t('Edit a setting to update the drawing. Focus a dimension field to highlight its arrow.')}</p>
  {error && <p role="alert">{t(error)} {t("Showing the last calculated geometry.")}</p>}
  {!!g.validation_warnings?.length&&<div className="distance-warning" role="alert"><strong>{t('Diagnostic only — this layout has validation warnings.')}</strong>{g.validation_warnings.map((v,i)=><p key={i}>{t(v)}</p>)}</div>}
  <div className="distance-workbench">
  <svg className="distance-drawing" viewBox={`${left} ${H-(bottom+vh)} ${vw} ${vh}`} role="img" aria-label={t('Imposition dimension drawing')}>
   <defs><marker id={arrow} viewBox="0 0 10 10" refX="5" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill="#245fc0"/></marker></defs>
   <rect x={0} y={0} width={W} height={H} fill="white" stroke="#34445b" strokeWidth=".7"/>
   <rect x={s.margin} y={s.margin} width={Math.max(0,W-2*s.margin)} height={Math.max(0,H-2*s.margin)} fill="none" stroke="#7b8ca4" strokeDasharray="3 2" strokeWidth=".6"/>
   {ys.flatMap((ry,row)=>xs.map((cx,col)=><g key={`${row}-${col}`}><rect x={cx-bx} y={Y(ry+c.h+by)} width={c.w+2*bx} height={c.h+2*by} fill="#fff3df" stroke="#d7a15a" strokeDasharray="2 1" strokeWidth=".5"/><rect x={cx} y={Y(ry+c.h)} width={c.w} height={c.h} fill="#f1f5fc" stroke="#657fa8" strokeWidth=".6"/><text x={cx+c.w/2} y={Y(ry+c.h/2)} textAnchor="middle" fontSize={font} fill="#657fa8">{t('Column')} {col+1} · {t('Row')} {row+1}</text></g>))}
   {s.center_cross&&<path d={`M ${W/2-3} ${H/2} h 6 M ${W/2} ${H/2-3} v 6`} stroke="#333" strokeWidth=".5"/>}
   {isOffset&&<rect x={backX+s.offset_x} y={Y(backY+s.offset_y+c.h)} width={c.w} height={c.h} fill="none" stroke="#9951a2" strokeDasharray="3 2" strokeWidth="1"/>}
   <g stroke="#245fc0" strokeWidth=".7"><line x1={a[0]} y1={a[1]} x2={b[0]} y2={b[1]} markerStart={`url(#${arrow})`} markerEnd={`url(#${arrow})`}/>{[a,b].map((p,i)=><line key={i} x1={p[0]-(horizontal?0:3)} y1={p[1]-(horizontal?3:0)} x2={p[0]+(horizontal?0:3)} y2={p[1]+(horizontal?3:0)}/>)}</g>
   <g transform={`translate(${(a[0]+b[0])/2},${(a[1]+b[1])/2-font*1.6})`}><rect x={-font*4} y={-font} width={font*8} height={font*1.6} rx="2" fill="white" stroke="#b5c9e9" strokeWidth=".4"/><text textAnchor="middle" fontSize={font} fill="#245fc0">{index+1} · {fmt(m.value)} mm</text></g>
  </svg>
  <div className="distance-measurements" onFocusCapture={e=>{
   const label=(e.target as HTMLElement).getAttribute('aria-label');
   const aliases:Record<string,string>={[t('Book trim width')]:c.rotation===90?'Page height on sheet':'Page width on sheet',[t('Book trim height')]:c.rotation===90?'Page width on sheet':'Page height on sheet',[t('Crop marks')]:'Mark reserve',[t('Registration crosses')]:'Mark reserve',[t('Draw marks without reserving space')]:'Mark reserve'};
   const wanted=label?(aliases[label]||label):'';const i=measures.findIndex(v=>v.label===wanted||t(v.label)===wanted);if(i>=0)setSelected(i);
  }}>{renderControls(g)}<details className="calculated-distances"><summary>{t('Calculated distances')}</summary><p>{t('These measurements are calculated from your settings. Change dimensions, gutters or positions above to adjust them.')}</p>{measures.map((v,i)=><button key={v.label} className={`distance-measurement ${i===index?'selected':''}`} aria-pressed={i===index} onClick={()=>setSelected(i)}><span className="distance-number">{i+1}</span><span>{t(v.label)}</span><strong>{fmt(v.value)} mm</strong></button>)}</details></div>
  </div>
  <p className="distance-legend">{t('Blue: trim boxes · Amber: maximum bleed envelope · Dashed: sheet margin')}</p>
  <p>{t('Bleed envelopes show maximum spacing allowances, not added artwork. Gutters are additional spacing; trim gaps include bleed. Back offsets are shown in the back-side coordinate system.')}</p>

 </div>;
}

