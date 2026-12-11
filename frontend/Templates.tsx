import React, {useEffect,useRef,useState} from 'react';
import {LoaderCircle,X} from 'lucide-react';
import {t} from './i18n';
import {EditorDialog} from './EditorDialog';
import type {Settings} from './main';

type Template={id:string;name:string;settings:Settings};
const workflows={sequential:'Sequential Cut & Stack',multi_up:'Multi-Up Cut & Stack',saddle:'Saddle Stitch',saddle_two:'Two-booklet Saddle Stitch',repeat:'Duplex Step & Repeat'};
function Summary({s,defaults=false}:{s:Settings;defaults?:boolean}) {
 const enabled=(v:boolean)=>t(v?'On':'Off');
 const rows:[string,string][]=[
  ['Workflow',t(workflows[s.workflow])],
  ['Book trim',defaults?t('Read from uploaded PDF'):`${s.trim_w} × ${s.trim_h} mm`],
  ['Print sheet',`${s.sheet_w} × ${s.sheet_h} mm`],
  ['Grid',`${s.rows} × ${s.cols} · ${t(s.orientation==='rotated'?'Rotated · 90°':s.orientation==='upright'?'Upright · 0°':'Automatic')}`],
  ['Duplex flip',t(s.flip==='long'?'Long edge':'Short edge')],
  ['Sheet margin',`${s.margin} mm`],
  ['Gutters X / Y',`${s.gutter_x??s.gutter} / ${s.gutter_y??s.gutter} mm`],
  ['Bleed source',t(s.bleed_mode==='auto'?'Detect from PDF':'Set manually')],
  ['Paper stock',t(s.stock==='cream'?'Cream':'White')],
 ];
 const marks=[['Crop marks',s.crop_marks],['Registration crosses',s.crosses],['Centre cross',s.center_cross],['Draw marks without reserving space',s.marks_no_layout]] as const;
 return <div className="template-summary"><dl>{rows.map(([label,value])=><div key={label}><dt>{t(label)}</dt><dd>{value}</dd></div>)}</dl>
  <details><summary>{t('More settings')}</summary><dl>
   {marks.map(([label,value])=><div key={label}><dt>{t(label)}</dt><dd>{enabled(value)}</dd></div>)}
   <div><dt>{t('Per-edge bleed')}</dt><dd>{enabled(s.edge_bleed)}</dd></div>
   {s.edge_bleed ? (['top','bottom','inside','outside'] as const).map(edge=><div key={edge}><dt>{t({top:'Top',bottom:'Bottom',inside:'Inside',outside:'Outside'}[edge])}</dt><dd>{!s[`use_${edge}`]?t('Off'):s.bleed_mode==='auto'?t('Detect from PDF'):`${s[`bleed_${edge}`]} mm`}</dd></div>):<div><dt>{t('Bleed on all edges')}</dt><dd>{s.bleed_mode==='auto'?t('Detect from PDF'):`${s.bleed} mm`}</dd></div>}
   <div><dt>{t('Column positions · X')}</dt><dd>{s.column_x?.join(', ')||t('Calculated')}</dd></div>
   <div><dt>{t('Row positions · Y')}</dt><dd>{s.row_y?.join(', ')||t('Calculated')}</dd></div>
   <div><dt>{t('Back-side alignment')}</dt><dd>{s.offset_x} / {s.offset_y} mm</dd></div>
   <div><dt>{t('Book binding side')}</dt><dd>{t(s.binding==='left'?'Left':'Right')}</dd></div>
   <div><dt>{t('First page is recto')}</dt><dd>{enabled(s.first_recto)}</dd></div>
   <div><dt>{t('Sheets per batch')}</dt><dd>{s.batch_sheets}</dd></div>
   {['saddle','saddle_two'].includes(s.workflow)&&<div><dt>{t('Pages per signature (0 = whole book)')}</dt><dd>{s.signature_pages}</dd></div>}
   {s.workflow==='repeat'&&<><div><dt>{t('Front source page')}</dt><dd>{s.repeat_page}</dd></div><div><dt>{t('Back source page')}</dt><dd>{s.repeat_back_page}</dd></div></>}
   <div><dt>{t('Output')}</dt><dd>{s.output==='standard'?t('Original color PDF'):s.output==='pdfx1a'?'PDF/X-1a':'PDF/X-3'}</dd></div>
  </dl></details>
 </div>;
}

export function TemplateDialog({mode,settings,defaultSettings,initialName,list,save,onClose,onSaved,onChoose,onApply,rename,remove}:{
 mode:'new'|'save'|'load';settings:Settings;defaultSettings:Settings;initialName:string;
 rename:(id:string,name:string)=>Promise<Template>;remove:(id:string)=>Promise<unknown>;
 list:()=>Promise<Template[]>;save:(name:string,settings:Settings)=>Promise<unknown>;
 onClose:()=>void;onSaved:()=>void;onChoose:(id:string)=>void;onApply:(settings:Settings)=>void;
}) {
 const dialog=useRef<HTMLDialogElement>(null);
 const [templates,setTemplates]=useState<Template[]>([]),[selected,setSelected]=useState('');
 const [name,setName]=useState(initialName),[loading,setLoading]=useState(mode!=='save'),[saving,setSaving]=useState(false),[error,setError]=useState('');
 const [action,setAction]=useState<'rename'|'delete'|null>(null),[editName,setEditName]=useState(''),[actionError,setActionError]=useState(''),[mutating,setMutating]=useState(false);
 const [retry,setRetry]=useState(0);
 useEffect(()=>{const el=dialog.current!;const prior=document.activeElement as HTMLElement|null;el.showModal();return()=>{el.close();prior?.focus();};},[]);
 useEffect(()=>{if(mode==='save')return;let active=true;setLoading(true);setError('');list().then(v=>{if(active)setTemplates(v);}).catch(e=>{if(active)setError(e.message);}).finally(()=>{if(active)setLoading(false);});return()=>{active=false;};},[mode,retry]);
 const chosen=templates.find(v=>v.id===selected);
 return <dialog ref={dialog} className="template-dialog" aria-labelledby="template-title" onCancel={e=>{e.preventDefault();if(!saving)onClose();}}>
  <button className="modal-close icon-button" aria-label={t('Close')} disabled={saving} onClick={onClose}><X size={20}/></button>
  <h2 id="template-title">{t(mode==='new'?'New project':mode==='load'?'Load template':'Save as template')}</h2>
  <p>{t(mode==='new'?'Choose a settings template, then select your book PDF.':mode==='load'?'Replace this book’s settings with a saved template. Your PDF and existing exports stay unchanged.':'Save the current book settings as a reusable named template.')}</p>
  {mode!=='save'?<>
   {loading?<div className="template-loading" role="status"><LoaderCircle className="animate-spin" size={22}/>{t('Loading templates…')}</div>:<>
    <label className="field"><span>{t('Settings template')}</span><select aria-label={t('Settings template')} value={selected} onChange={e=>setSelected(e.target.value)} autoFocus><option value="">{t(mode==='load'?'Select a saved template':'Default settings · detect book trim')}</option>{templates.map(v=><option key={v.id} value={v.id}>{v.name}</option>)}</select></label>
    {mode==='load'&&chosen&&<div className="template-actions"><button className="button secondary" onClick={()=>{setEditName(chosen.name);setActionError('');setAction('rename');}}>{t('Rename template')}</button><button className="button danger-button" onClick={()=>{setActionError('');setAction('delete');}}>{t('Delete template')}</button></div>}
    {(mode==='new'||chosen)&&<Summary s={chosen?.settings||defaultSettings} defaults={!chosen}/>}
    {mode==='load'&&!templates.length&&!error&&<p>{t('No saved templates yet. Save a book’s settings as a template first.')}</p>}
    <p className="template-note">{t(mode==='load'?'The template’s trim size and page selections are applied as saved. Review any warnings for this PDF, then generate a new export. Validation overrides are not reused.':'Templates keep their trim size and page selections. Each new PDF is inspected; mismatches remain visible for review. Automatic bleed is detected from the new file. Validation overrides are not reused.')}</p>
   </>}
   {error&&<div role="alert" className="template-error">{t(error)} <button className="text-link" onClick={()=>setRetry(v=>v+1)}>{t('Retry')}</button></div>}
   <div className="template-actions"><button className="button secondary" onClick={onClose}>{t('Cancel')}</button><button className="button primary" disabled={loading||!!error||(mode==='load'&&!chosen)} onClick={()=>{if(mode==='load'){if(chosen)onApply(chosen.settings);}else onChoose(selected);}}>{t(mode==='load'?'Apply template':'Choose PDF')}</button></div>
  </>:<form onSubmit={async e=>{e.preventDefault();setSaving(true);setError('');try{await save(name.trim(),settings);onSaved();}catch(e){setError((e as Error).message);}finally{setSaving(false);}}}>
   <label className="field"><span>{t('Template name')}</span><input value={name} onChange={e=>setName(e.target.value)} autoFocus required maxLength={160} disabled={saving}/></label>
   <Summary s={settings}/>
   {error&&<p className="template-error" role="alert">{t(error)}</p>}
   <div className="template-actions"><button type="button" className="button secondary" onClick={onClose} disabled={saving}>{t('Cancel')}</button><button className="button primary" disabled={saving||!name.trim()}>{saving&&<LoaderCircle className="animate-spin" size={16}/>} {t(saving?'Saving…':'Save template')}</button></div>
  </form>}
 {action&&chosen&&<EditorDialog title={action==='rename'?'Rename template':'Delete template?'} onClose={()=>{if(!mutating)setAction(null);}}><form onSubmit={async e=>{e.preventDefault();if(mutating)return;setMutating(true);setActionError('');try{if(action==='rename'){const updated=await rename(chosen.id,editName.trim());setTemplates(v=>v.map(item=>item.id===updated.id?updated:item));}else{await remove(chosen.id);setTemplates(v=>v.filter(item=>item.id!==chosen.id));setSelected('');}setAction(null);}catch(e){setActionError((e as Error).message);}finally{setMutating(false);}}}>
  {action==='rename'?<label className="field"><span>{t('Template name')}</span><input aria-label={t('Template name')} autoFocus value={editName} onChange={e=>setEditName(e.target.value)} maxLength={160} required disabled={mutating}/></label>:<><p><strong>{chosen.name}</strong></p><p>{t('Delete this saved template permanently? Existing projects and PDFs will not be changed.')}</p></>}
  {actionError&&<p className="template-error" role="alert">{t(actionError)}</p>}
  <div className="template-actions"><button type="button" className="button secondary" disabled={mutating} onClick={()=>setAction(null)}>{t('Cancel')}</button><button className={`button ${action==='delete'?'danger-button':'primary'}`} disabled={mutating||(action==='rename'&&!editName.trim())}>{mutating&&<LoaderCircle size={16} className="animate-spin"/>}{t(action==='rename'?'Save name':'Delete template')}</button></div>
 </form></EditorDialog>}
 </dialog>;
}

