import React,{useEffect,useState} from 'react';
import {LoaderCircle} from 'lucide-react';
import {t} from './i18n';
type Log={status:string;progress:number;error:string|null;entries:{id:number;created:string;level:string;message:string}[]};
export function JobLog({id,load}:{id:string;load:(id:string)=>Promise<Log>}){
 const [data,setData]=useState<Log|null>(null),[error,setError]=useState(''),[retry,setRetry]=useState(0);
 useEffect(()=>{let active=true;let timer:ReturnType<typeof setTimeout>;setData(null);setError('');const refresh=async()=>{try{const value=await load(id);if(!active)return;setData(value);if(['queued','running','cancelling'].includes(value.status))timer=setTimeout(refresh,1500);}catch(e){if(active)setError((e as Error).message);}};refresh();return()=>{active=false;clearTimeout(timer);};},[id,retry]);
 return <div className="job-log"><p>{t('Job')}: <code>{id}</code></p>{error?<p role="alert">{t(error)} <button className="button secondary" onClick={()=>setRetry(v=>v+1)}>{t('Retry')}</button></p>:!data?<p role="status"><LoaderCircle size={16} className="animate-spin"/> {t('Loading job log…')}</p>:<><p role="status">{t(data.status)} · {data.progress}%</p>{data.error&&<p className="template-error">{t(data.error)}</p>}{!data.entries.length&&<p>{t('Detailed logs were not recorded for this job. Generate again after updating the service to capture diagnostics.')}</p>}<ol>{data.entries.map(e=><li key={e.id}><small>{new Date(e.created).toLocaleString()} · {e.level}</small><pre>{e.message}</pre></li>)}</ol></>}</div>;
}
