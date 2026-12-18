import React,{useEffect,useRef,useState} from 'react';
import {Send,ChevronDown,MessageSquare,LoaderCircle} from 'lucide-react';
import type {Settings} from './main';

type Pair={message:string;reply:string};
type Result={overlay?:string;sheet?:number;name:string;settings:Settings;history:Pair[]};
type Props={id:string;name:string;settings:Settings;thinking:boolean;setThinking:(v:boolean)=>void;
 api:<T>(path:string,method?:string,body?:unknown)=>Promise<T>;apply:(result:Result)=>void};

export function SetupChat({id,name,settings,thinking,setThinking,api,apply}:Props){
 const tr=settings.language==='tr';
 const [history,setHistory]=useState<Pair[]>([]),[draft,setDraft]=useState(''),[error,setError]=useState(''),[expanded,setExpanded]=useState(true);
 const log=useRef<HTMLDivElement>(null),input=useRef<HTMLTextAreaElement>(null);
 const [vision,setVision]=useState(false),[proof,setProof]=useState<Result|null>(null);
 const path='/api/projects/'+id+'/chat';
 const seq=useRef(0);
 useEffect(()=>{
   const n=++seq.current;
   api<Pair[]>(path).then(rows=>{if(n===seq.current)setHistory(rows)}).catch(e=>{if(n===seq.current)setError(e.message)});
   return ()=>{seq.current++};
 },[path,api]);
 useEffect(()=>{if(log.current)log.current.scrollTop=log.current.scrollHeight},[history,expanded,error,proof]);
 async function submit(){
   if(!draft.trim()||thinking)return;
   const n=++seq.current;
   setError('');setThinking(true);
   try{
     const result=await api<Result>(path,'POST',{name,settings,message:draft.trim(),vision});
     if(n!==seq.current)return;
     apply(result);setProof(result);setVision(false);setHistory(result.history);setDraft('');
   }catch(e){if(n===seq.current)setError((e as Error).message)}
   finally{setThinking(false);requestAnimationFrame(()=>input.current?.focus())}
 }
 const title=tr?'Ayar asistanı':'Setup assistant';
 return <section className="setup-chat">
   <button type="button" className="chat-title" aria-expanded={expanded} onClick={()=>setExpanded(!expanded)}>
     <MessageSquare size={15}/>{title}<ChevronDown size={16} style={{marginLeft:'auto',transform:expanded?'rotate(180deg)':''}}/>
   </button>
   {expanded&&<>
    <div ref={log} role="log" aria-label={title} className="chat-log">
     {history.map((pair,i)=><div key={i}><div className="chat-user">{pair.message}</div><p>{pair.reply}</p></div>)}
     {proof?.overlay&&Object.entries(proof.settings).every(([k,v])=>JSON.stringify(v)===JSON.stringify(settings[k as keyof Settings]))&&<details>
      <summary>{tr?'Üst üste görünüm · Tabaka':'Overlay · Sheet'} {proof.sheet}</summary>
      <img src={proof.overlay} alt={tr?'Ön kırmızı, arka mavi':'Red front, blue back'}/>
      <small>{tr?'Kırmızı ön · Mavi arka · Siyah kesişim':'Red front · Blue back · Black overlap'}</small>
     </details>}
     {error&&<p role="alert">{error}</p>}
    </div>
    <label className="vision-opt"><input type="checkbox" checked={vision} onChange={e=>setVision(e.target.checked)}/>{tr?'Bu mesajla örnek tabaka görsellerini OpenRouter’a gönder':'Send sample sheet images to OpenRouter with this message'}</label>
    <form onSubmit={e=>{e.preventDefault();void submit()}}>
     <textarea ref={input} rows={2} maxLength={2000} disabled={thinking} aria-label={title}
      placeholder={tr?'Örn. Kenar boşluğunu 5 mm yap':'Try “Set sheet margin to 5 mm”'} value={draft}
      onChange={e=>setDraft(e.target.value)} onKeyDown={e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.nativeEvent.isComposing){e.preventDefault();void submit()}}}/>
     <button disabled={thinking||!draft.trim()} aria-label={tr?'Gönder':'Send'}>{thinking?<LoaderCircle size={16} className="animate-spin"/>:<Send size={16}/>}</button>
    </form>
   </>}
 </section>
}
