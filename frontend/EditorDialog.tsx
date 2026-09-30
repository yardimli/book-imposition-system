import React,{useEffect,useId,useRef} from 'react';
import {X} from 'lucide-react';
import {t} from './i18n';

export function EditorDialog({title,onClose,children}:{title:string;onClose:()=>void;children:React.ReactNode}) {
 const dialog=useRef<HTMLDialogElement>(null),heading=useId();
 useEffect(()=>{const el=dialog.current!,prior=document.activeElement as HTMLElement|null;el.showModal();return()=>{el.close();prior?.focus();};},[]);
 return <dialog ref={dialog} className="template-dialog editor-dialog" aria-labelledby={heading} onCancel={e=>{e.preventDefault();onClose();}}>
  <button className="modal-close icon-button" aria-label={t('Close')} onClick={onClose}><X size={20}/></button>
  <h2 id={heading}>{t(title)}</h2>{children}
  <div className="template-actions"><button className="button secondary" onClick={onClose}>{t('Close')}</button></div>
 </dialog>;
}
