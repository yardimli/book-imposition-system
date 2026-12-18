import React, { useState, useEffect, useRef, useCallback, useId } from 'react';
import { SetupChat } from './SetupChat';
import { createRoot } from 'react-dom/client';
import { CalendarDays, Clock3, ArrowDownToLine, ArrowLeft, ArrowRight, BookOpen, Check, ChevronDown, ChevronLeft, ChevronRight, ChevronsUpDown, CircleHelp, Copy, FileText, FolderOpen, Grid2X2, Layers, LoaderCircle, ExternalLink, Maximize, MoreHorizontal, Plus, Printer, RotateCw, Settings2, ShieldCheck, SlidersHorizontal, Trash2, Upload, X, AlertCircle, CheckCircle2, History, PanelLeftClose, Menu, LockKeyhole, LogOut } from 'lucide-react';
import * as pdfjs from 'pdfjs-dist';
import workerUrl from 'pdfjs-dist/build/pdf.worker.min.mjs?url';
import './style.css';
import { Distances } from './Distances';
import { EditorDialog } from './EditorDialog';
import { JobLog } from './JobLog';
import { TemplateDialog } from './Templates';
import brandIcon from './assets/bookcoverzone-icon-128.png';
import { t, LocaleProvider, LanguagePicker, useLocale, Help } from './i18n';
pdfjs.GlobalWorkerOptions.workerSrc = workerUrl;
export type Settings = {
    schema_version: 1 | 2;
    workflow: "sequential" | "multi_up" | "saddle" | "saddle_two" | "repeat";
    grid_mode: "auto" | "manual";
    rows: number;
    cols: number;
    orientation: "auto" | "upright" | "rotated";
    language: "en" | "tr";
    binding: "left" | "right";
    first_recto: boolean;
    saddle_manual_grid: boolean;
    signature_pages: number;
    repeat_page: number;
    repeat_back_page: number;
    marks_no_layout: boolean;
    override_layout: boolean;
    center_cross: boolean;
    edge_bleed: boolean;
    bleed_top: number;
    bleed_bottom: number;
    bleed_inside: number;
    bleed_outside: number;
    use_top: boolean;
    use_bottom: boolean;
    use_inside: boolean;
    use_outside: boolean;
    trim_w: number;
    trim_h: number;
    sheet_w: number;
    sheet_h: number;
    margin: number;
    gutter: number;
    gutter_x: number | null; gutter_y: number | null;
    column_x: number[] | null; row_y: number[] | null;
    bleed_mode: 'auto' | 'manual';
    bleed: number;
    crop_marks: boolean;
    crosses: boolean;
    flip: 'long' | 'short';
    offset_x: number;
    offset_y: number;
    stock: 'cream' | 'white';
    copies: number;
    batch_sheets: number;
    layout: string;
    output: 'standard' | 'pdfx1a' | 'pdfx3';
};
type Inspection = {
    edge_pages?: {
        available: number[];
        declared: number[];
    }[];
    page_count: number;
    trim_w: number;
    trim_h: number;
    detected_bleed: number;
    available_bleed: number;
    explicit_bleed: boolean;
    warnings: string[];
    size: number;
    sha256: string;
};
type Project = {
    id: string;
    name: string;
    filename: string;
    inspection: Inspection;
    settings: Settings;
    created: string;
    updated: string;
};
export type Candidate = {
    bx?:number; by?:number; required_w?:number; required_h?:number;
    id: string;
    cols: number;
    rows: number;
    rotation: number;
    nup: number;
    w: number;
    h: number;
    bleed: number;
    x: number;
    y: number;
    column_x?: number[]; row_y?: number[]; custom_positions?: boolean;
    pitch_x: number;
    pitch_y: number;
    waste: number;
};
export type Layout = {
    validation_overridden?: boolean; validation_warnings?: string[];
    book_count?:number; signature_count?:number;
    fit_terms?: {mark_reserve:number; margin:number;offset_x:number;offset_y:number;bleed_x:number;bleed_y:number;gutter:number;gutter_x?:number;gutter_y?:number};
    duplex?: boolean;
    driver_flip?: string;
    center_warning?: boolean;
    selected: Candidate;
    candidates: Candidate[];
    sheets: number;
    output_pages: number;
    blanks: number;
    bleed: number;
};
type Slot = {
    page: number | null;
    x: number;
    y: number;
    rotation: number;
    cell: number;
};
type Job = {
    id: string;
    project_id: string;
    created: string;
    status: string;
    progress: number;
    error?: string;
    settings: Settings;
    plan: Layout & {
        sides: {
            sheet: number;
            back: boolean;
            copy: number;
            batch: number;
            slots: Slot[];
        }[];
        mirror_axis: string;
        instructions: string[];
    };
    report?: {
        geometry_verified: boolean;
        structural_warnings?: string[];
        structural_warning_count?: number;
        sha256: string;
        pdfx_validated: boolean;
    };
};
const DEFAULT: Settings = { schema_version: 2, workflow: "sequential", grid_mode: "manual", rows: 2, cols: 2, orientation: "auto", language: "en", binding: "left", first_recto: true, saddle_manual_grid: false, signature_pages: 0, repeat_page: 1, repeat_back_page: 2, marks_no_layout: true, override_layout: false, center_cross: true, edge_bleed: true, bleed_top: 0, bleed_bottom: 0, bleed_inside: 0, bleed_outside: 0, use_top: true, use_bottom: true, use_inside: true, use_outside: true, trim_w: 130, trim_h: 195, sheet_w: 285, sheet_h: 410, margin: 5, gutter: 0, gutter_x: null, gutter_y: null, column_x: null, row_y: null, bleed_mode: 'auto', bleed: 0, crop_marks: false, crosses: false, flip: 'long', offset_x: 0, offset_y: 0, stock: 'cream', copies: 1, batch_sheets: 50, layout: 'auto', output: 'standard' };
const url = (path: string, query: Record<string, string> = {}) => `./api.php?${new URLSearchParams({ path, ...query })}`;
let csrfToken = '';
async function api<T>(path: string, method = 'GET', body?: unknown): Promise<T> {
    const response = await fetch(url(path), { method, credentials: 'same-origin', headers: { ...(body ? { 'Content-Type': 'application/json' } : {}), ...(method !== 'GET' ? { 'X-Folio-Request': '1', 'X-CSRF-Token': csrfToken } : {}) }, body: body ? JSON.stringify(body) : undefined });
    const text = await response.text();
    let data;
    try {
        data = JSON.parse(text);
    }
    catch {
        throw new Error('The local PDF service did not return a valid response. Check that it is running.');
    }
    if (response.status === 401 && path !== '/api/auth/login')
        window.dispatchEvent(new Event('folio-auth-expired'));
    if (!response.ok)
        throw new Error(typeof data.detail === 'string' ? data.detail : 'Please check the entered settings.');
    return data;
}
const fmt = (n: number) => Number(n.toFixed(2)).toString();
function normalized(s:Partial<Settings>):Settings{return {...DEFAULT,...s,marks_no_layout:s.marks_no_layout??false,center_cross:s.center_cross??false,crop_marks:s.crop_marks??true,crosses:s.crosses??true,schema_version:s.schema_version??1,edge_bleed:s.edge_bleed??false,override_layout:false}}
function projectDraftKey(name:string,settings:Settings){const {language,...values}=settings;return JSON.stringify([name.trim()||'Untitled',values]);}
function editableSettings(s:Partial<Settings>):Settings {
 const v=normalized(s);
 return v.schema_version===2 ? {...v,grid_mode:'manual',layout:'auto',...(v.workflow==='saddle_two'?{saddle_manual_grid:true,rows:2,cols:2}:{}),...(v.workflow==='saddle'?{saddle_manual_grid:true,rows:v.orientation==='rotated'?2:1,cols:v.orientation==='rotated'?1:2}: {})} : v;
}

function detectedEdge(info:Inspection|undefined,s:Settings,edge:'top'|'bottom'|'inside'|'outside'){
 if(!info?.edge_pages)return fmt(info?.detected_bleed||0);
 const values=info.edge_pages.map((p,i)=>{const insideLeft=((i%2===0)===s.first_recto)===(s.binding==='left');const idx=edge==='top'?3:edge==='bottom'?1:s.workflow==='repeat'?(edge==='inside'?0:2):edge==='inside'?(insideLeft?0:2):(insideLeft?2:0);return p.declared[idx]});
 return `${fmt(Math.min(...values))}–${fmt(Math.max(...values))}`;
}
function AuthGate() {
    useLocale();
    const [state, setState] = useState<'loading' | 'login' | 'ready' | 'setup'>('loading');
    const [username, setUsername] = useState('admin'), [password, setPassword] = useState(''), [error, setError] = useState(''), [busy, setBusy] = useState(false);
    useEffect(() => { let active = true; api<{
        configured: boolean;
        authenticated: boolean;
        csrf?: string;
    }>('/api/auth/session').then(s => { if (!active)
        return; csrfToken = s.csrf || ''; setState(!s.configured ? 'setup' : s.authenticated ? 'ready' : 'login'); }).catch(e => { if (active) {
        setError(e.message);
        setState('login');
    } }); const expired = () => { csrfToken = ''; setPassword(''); setState('login'); setError('Your session expired. Please sign in again.'); }; window.addEventListener('folio-auth-expired', expired); return () => { active = false; window.removeEventListener('folio-auth-expired', expired); }; }, []);
    async function login(e: React.FormEvent) { e.preventDefault(); setBusy(true); setError(''); try {
        const result = await api<{
            csrf: string;
        }>('/api/auth/login', 'POST', { username, password });
        csrfToken = result.csrf;
        setPassword('');
        setState('ready');
    }
    catch (e) {
        setError((e as Error).message);
    }
    finally {
        setBusy(false);
    } }
    async function logout() { try {
        await api('/api/auth/logout', 'POST');
        csrfToken = '';
        setPassword('');
        setState('login');
    }
    catch (e) {
        setError('Sign out failed. Your session may still be active. Please try again.');
    } }
    if (state === 'ready')
        return <><App onLogout={logout}/>{error && <div className="toast" role="alert">{t(error)}</div>}</>;
    return <main className="login-shell"><div className="login-card"><LanguagePicker /><a href="./" className="login-brand"><img className="brand-image" src={brandIcon} alt="" width={36} height={36}/>{t("PrintReady")}<span>{t(".")}</span></a><p className="service-name">{t("PrintReady Imposition Service")}</p><div className="login-lock"><LockKeyhole size={25}/></div><h1>{state === 'setup' ? t('Set up your workspace') : t('Your print studio, secured.')}</h1><p>{state === 'setup' ? t('The administrator needs to configure the private .env file and restart the service. Access stays locked until then.') : t('Sign in to prepare interiors and access your saved projects.')}</p>{state === 'loading' ? <div className="login-loading"><LoaderCircle className="animate-spin" size={20}/>{t("Checking your session\u2026")}</div> : state !== 'setup' && <form onSubmit={login}><label className="field" style={{ marginBottom: 16 }}><span>{t("Username")}</span><input className="login-password" type="text" autoComplete="username" autoCapitalize="none" spellCheck={false} name="username" value={username} onChange={e => setUsername(e.target.value)} required maxLength={64}/></label><label className="field"><span>{t("Workspace password")}</span><input className="login-password" type="password" autoComplete="current-password" name="password" value={password} onChange={e => setPassword(e.target.value)} required maxLength={256} autoFocus/></label>{error && <div className="login-error" role="alert"><AlertCircle size={16}/>{t(error)}</div>}<button className="button primary w-full" disabled={busy || !username || !password}>{busy ? <LoaderCircle className="animate-spin" size={16}/> : <LockKeyhole size={16}/>} {busy ? t('Signing in…') : t('Unlock workspace')}<ArrowRight size={16}/></button></form>}<div className="login-footnote"><ShieldCheck size={15}/>{t("Private projects \u00B7 Secure sessions \u00B7 Fiery workflow")}</div></div></main>;
}
function NumberField({ label, value, onChange, min = 0, max = 2000, step = .5, unit = 'mm', disabled = false, help }: {
    label: string;
    value: number;
    onChange: (n: number) => void;
    min?: number;
    max?: number;
    step?: number;
    unit?: string;
    help?: string;
    disabled?: boolean;
}) {
    const [text, setText] = useState(String(value));
    useEffect(() => setText(String(value)), [value]);
    return <label className="field"><span>{t(label)} <Help name={label} text={help}/></span><div className="number-wrap"><input aria-label={t(label)} disabled={disabled} type="number" min={min} max={max} step={step} value={text} onChange={e => { setText(e.target.value); const n = Number(e.target.value); if (e.target.value !== '' && Number.isFinite(n) && n >= min && n <= max)
        onChange(n); }} onBlur={() => setText(String(value))}/>{unit && <small>{unit}</small>}</div></label>;
}
function Toggle({ label, description, checked, onChange }: {
    label: string;
    description?: string;
    checked: boolean;
    onChange: (v: boolean) => void;
}) {
    const id = useId();
    return <div className="toggle-row"><span><strong><label htmlFor={id}>{t(label)}</label> <Help name={label} text={description}/></strong>{description && <small id={`${id}-description`}>{t(description)}</small>}</span><label className="switch-control" htmlFor={id}><input id={id} aria-label={t(label)} aria-describedby={description ? `${id}-description` : undefined} className="setting-checkbox" type="checkbox" checked={checked} onChange={e => onChange(e.target.checked)}/></label></div>;
}
function Section({ number, title, children, tag, active }: {
    active: string;
    number: string;
    title: string;
    children: React.ReactNode;
    tag?: string;
}) { if(active!=='all' && active!==number)return null; return <section className="settings-section" aria-label={t(title)}>{children}</section>; }
function PreviewLoading({label = 'Loading PDF preview…'}:{label?:string}) { return <div className="preview-loading" role="status"><LoaderCircle className="animate-spin" size={30}/><span>{t(label)}</span></div>; }
function PdfPage({ pdf, page, mirror, opacity = 1, onError }: {
    onError: (message:string)=>void;
    pdf: pdfjs.PDFDocumentProxy;
    page: number;
    mirror?: string;
    opacity?: number;
}) {
    const container = useRef<HTMLDivElement>(null), canvas = useRef<HTMLCanvasElement>(null);
    const [width, setWidth] = useState(400);
    const [rendering, setRendering] = useState(true);
    const [error, setError] = useState('');
    useEffect(()=>{onError(error);return()=>onError('');},[error,onError]);
    useEffect(() => { const obs = new ResizeObserver(e => setWidth(e[0].contentRect.width)); if (container.current)
        obs.observe(container.current); return () => obs.disconnect(); }, []);
    useEffect(() => { let gone = false; let task: pdfjs.RenderTask | undefined; setError(''); setRendering(true); (async () => { const p = await pdf.getPage(page); if (gone || !canvas.current)
        return; const base = p.getViewport({ scale: 1 }); const ratio = Math.min(window.devicePixelRatio || 1, 2); const view = p.getViewport({ scale: Math.max(width, 50) / base.width * ratio }); const c = canvas.current; c.width = view.width; c.height = view.height; task = p.render({ canvas: c, viewport: view }); await task.promise; })().catch(e => { if (!gone && e.name !== 'RenderingCancelledException')
        setError('Preview could not render this page.'); }).finally(() => { if (!gone) setRendering(false); }); return () => { gone = true; task?.cancel(); }; }, [pdf, page, width]);
    return <div ref={container} className="pdf-page" style={{ opacity, transform: mirror === 'x' ? 'scaleX(-1)' : mirror === 'y' ? 'scaleY(-1)' : undefined }}><canvas ref={canvas} style={{visibility:rendering?'hidden':'visible'}}/>{rendering && <div className="preview-render-loading" style={{transform:mirror === 'x' ? 'scaleX(-1)' : mirror === 'y' ? 'scaleY(-1)' : undefined}}><PreviewLoading label="Rendering preview…"/></div>}</div>;
}
function EmptySheet() { return <div className="empty-sheet"><div className="empty-sheet-lines"/><div className="empty-sheet-center"><BookOpen size={38} strokeWidth={1.2}/><span>{t("Your next book,")}<br />{t("ready for the press.")}</span></div><div className="sheet-corner tl"/><div className="sheet-corner tr"/><div className="sheet-corner bl"/><div className="sheet-corner br"/></div>; }
function Diagram({ layout, settings }: {
    layout: Layout;
    settings: Settings;
}) { const c = layout.selected; return <svg viewBox={`0 0 ${settings.sheet_w} ${settings.sheet_h}`} className="layout-diagram" role="img" aria-label={t('Layout diagram')}><rect width={settings.sheet_w} height={settings.sheet_h} fill="white"/>{Array.from({ length: c.nup }, (_, i) => { const col = i % c.cols, row = Math.floor(i / c.cols); const px=c.column_x?.[col]??(c.x+col*c.pitch_x), py=settings.sheet_h-(c.row_y?.[c.rows-row-1]??(c.y+(c.rows-row-1)*c.pitch_y))-c.h; return <g key={i}><rect x={px - (c.bx??c.bleed)} y={py - (c.by??c.bleed)} width={c.w+2*(c.bx??c.bleed)} height={c.h+2*(c.by??c.bleed)} fill="#fff3df" stroke="#d7a15a" strokeDasharray="2 1" strokeWidth=".3"/><rect x={px} y={py} width={c.w} height={c.h} fill="#f3f5f8" stroke="#b7c1d2" strokeWidth=".6"/><text x={px + c.w / 2} y={py + c.h / 2} textAnchor="middle" fill="#7b899e" fontSize="12">{i + 1}</text><text x={px + c.w / 2} y={py + c.h / 2 + 12} textAnchor="middle" fill="#9ba6b4" fontSize="4">{t("PAGE POSITION")}</text></g>; })}{settings.center_cross && <path d={`M ${settings.sheet_w/2-3} ${settings.sheet_h/2} h 6 M ${settings.sheet_w/2} ${settings.sheet_h/2-3} v 6`} stroke="black" strokeWidth=".25"/>}</svg>; }
function App({ onLogout }: {
    onLogout: () => void;
}) {
    const { language } = useLocale();
    const [projectSort,setProjectSort]=useState<'created'|'updated'>(()=>localStorage.getItem('folio-project-sort')==='created'?'created':'updated');
    const [projects, setProjects] = useState<Project[]>([]), [project, setProject] = useState<Project | null>(null), [settings, setSettings] = useState<Settings>(DEFAULT);
    const [distanceError,setDistanceError]=useState('');
    const errorHint=useRef<HTMLSpanElement>(null);
    const [pageError,setPageError]=useState(''),[overlayError,setOverlayError]=useState('');
    const [layout, setLayout] = useState<Layout | null>(null), [layoutError, setLayoutError] = useState(''), [error, setError] = useState(''), [notice, setNotice] = useState('');
    useEffect(()=>{if(error){const timer=setTimeout(()=>{const hint=errorHint.current;const panel=hint?.closest('.preview-information');if(panel&&hint)panel.scrollTop=hint.offsetTop-(panel as HTMLElement).offsetTop;hint?.focus({preventScroll:true});},0);return()=>clearTimeout(timer);}},[error]);
    const [jobs, setJobs] = useState<Job[]>([]), [job, setJob] = useState<Job | null>(null), [pdf, setPdf] = useState<pdfjs.PDFDocumentProxy | null>(null);
    const [distanceView,setDistanceView]=useState(true);
    const [pdfLoading, setPdfLoading] = useState(false);
    const [uploading, setUploading] = useState(false), [uploadPercent, setUploadPercent] = useState(0), [generating, setGenerating] = useState(false), [service, setService] = useState(false);
    const [saveState, setSaveState] = useState('Saved'), [side, setSide] = useState<'front' | 'back' | 'overlay'>('front'), [sheet, setSheet] = useState(1);
    const [editorDialog,setEditorDialog]=useState<'01'|'05'|'inspection'|'log'|null>(null);
    const [previewZoom, setPreviewZoom] = useState<'normal' | 'width'>('normal');
    const [mobileMenu, setMobileMenu] = useState(false), [help, setHelp] = useState(false), [deleting, setDeleting] = useState(false);
    const [templateMode,setTemplateMode] = useState<'new'|'save'|'load'|null>(null);
    const [uploadFailure,setUploadFailure]=useState<{name:string;message:string}|null>(null);
    const uploadTemplate = useRef('');
    const fileInput = useRef<HTMLInputElement>(null);
    const projectRef = useRef<string | null>(null);
    const requestNumber = useRef(0);
    const openNumber = useRef(0);
    const saveSequence = useRef(Promise.resolve());
    const savedDrafts=useRef(new Map<string,string>());
    const draftRef = useRef<{
        project: Project | null;
        settings: Settings;
    }>({ project: null, settings: DEFAULT });
    draftRef.current = { project, settings };
    useEffect(() => { setSettings(s => ({ ...s, language })); }, [language]);
    const refreshProjects = useCallback(async () => { const p = await api<Project[]>('/api/projects'); setProjects(p); return p; }, []);
    const open = useCallback(async (p: Project) => { const previous = draftRef.current; if(previous.project?.id===p.id){setMobileMenu(false);return;} const opening = ++openNumber.current; if (previous.project && previous.project.id !== p.id) {
        try {
            await saveSequence.current;
            const key=projectDraftKey(previous.project.name,previous.settings);
            if(savedDrafts.current.get(previous.project.id)!==key){
                const updated=await api<Project>(`/api/projects/${previous.project.id}`, 'PUT', { name: previous.project.name, settings: previous.settings });
                savedDrafts.current.set(previous.project.id,key);
                setProjects(ps=>ps.map(v=>v.id===updated.id?updated:v));
            }
        }
        catch (e) {
            setError((e as Error).message);
            return;
        }
    } try { p = await api<Project>(`/api/projects/${p.id}`); } catch(e) { if(opening === openNumber.current) setError((e as Error).message); return; } if(opening !== openNumber.current) return; projectRef.current = p.id; setProject(p); setDistanceView(true);setEditorDialog(null); const loadedSettings:Settings={ ...editableSettings(p.settings), repeat_back_page: p.settings.repeat_back_page ?? Math.min(2,p.inspection.page_count), language: (localStorage.getItem('bcz-language') === 'tr' ? 'tr' : 'en') }; savedDrafts.current.set(p.id,projectDraftKey(p.name,loadedSettings)); setSettings(loadedSettings); setJobs([]); setJob(null); setPdf(null); setLayout(null); setError(''); setLayoutError(''); setSheet(1); setMobileMenu(false); setSaveState('Saved'); localStorage.setItem('folio-project', p.id); try {
        const j = await api<Job[]>(`/api/projects/${p.id}/jobs`);
        if (projectRef.current !== p.id)
            return;
        setJobs(j);
        setJob(j.find(v => ['queued', 'running', 'cancelling'].includes(v.status)) || j.find(v => v.status === 'complete') || null);
    }
    catch (e) {
        setError((e as Error).message);
    } }, []);
    useEffect(() => { api('/api/health').then(() => { setService(true); return refreshProjects(); }).then(p => { const id = localStorage.getItem('folio-project'); const saved = p.find(v => v.id === id); if (saved)
        open(saved); }).catch(e => setError(e.message)); }, [refreshProjects, open]);
    useEffect(() => { if (!project)
        return; const id = project.id; const seq = ++requestNumber.current; const timer = setTimeout(() => { api<Layout>(`/api/projects/${id}/layout`, 'POST', settings).then(v => { if (seq !== requestNumber.current || projectRef.current !== id)
        return; setLayout(v); setLayoutError(''); }).catch(e => { if (seq !== requestNumber.current || projectRef.current !== id)
        return; setLayout(null); setLayoutError(e.message); }); }, 250); return () => clearTimeout(timer); }, [settings, project?.id]);
    useEffect(() => { if (!project)
        return; const key=projectDraftKey(project.name,settings); if(savedDrafts.current.get(project.id)===key){setSaveState('Saved');return;} setSaveState('Saving…'); const p = project; const s = settings; const timer = setTimeout(() => { saveSequence.current = saveSequence.current.catch(() => { }).then(async () => { try {
        if(savedDrafts.current.get(p.id)===key)return;
        const updated = await api<Project>(`/api/projects/${p.id}`, 'PUT', { name: p.name, settings: s });
        savedDrafts.current.set(p.id,key);
        if (projectRef.current === p.id)
            setSaveState('Saved');
        setProjects(ps => ps.map(v => v.id === p.id ? updated : v));
    }
    catch (e) {
        setSaveState('Not saved');
        setError((e as Error).message);
    } }); }, 650); return () => clearTimeout(timer); }, [settings, project?.id, project?.name]);
    useEffect(() => { if (!job || !['queued', 'running', 'cancelling'].includes(job.status))
        return; const id = job.id; const timer = setInterval(async () => { try {
        const j = await api<Job>(`/api/jobs/${id}`);
        if (projectRef.current !== j.project_id)
            return;
        setJob(j);
        setJobs(js => j.status==='complete'?[j]:[j, ...js.filter(v => v.id !== j.id)]);
        if (j.status === 'failed')
            setError(j.error || 'Export failed');
    }
    catch (e) {
        setError((e as Error).message);
    } }, 1000); return () => clearInterval(timer); }, [job?.id, job?.status]);
    useEffect(() => { setPdf(null); setPdfLoading(job?.status === 'complete'); setSheet(1); setSide('front'); if (job?.status !== 'complete')
        return; const task = pdfjs.getDocument({ url: url(`/api/jobs/${job.id}/file`, { inline: 'true' }), disableRange: true, disableStream: true, enableXfa: false }); let active = true; task.promise.then(p => { if (active)
        setPdf(p); }).catch(e => { if (active)
        setError('PDF preview failed. Download the export or try again.'); }).finally(() => { if (active) setPdfLoading(false); }); return () => { active = false; task.destroy(); }; }, [job?.id, job?.status]);
    useEffect(() => { if (!notice)
        return; const timer = setTimeout(() => setNotice(''), 4500); return () => clearTimeout(timer); }, [notice]);
    const change = <K extends keyof Settings>(key: K, value: Settings[K]) => setSettings(s => ({ ...s, [key]: value, ...(['gutter_x','gutter_y','grid_mode','orientation'].includes(key) ? {column_x:null,row_y:null} : {}), ...(key==='orientation' && s.workflow==='saddle' && value!=='auto' ? {rows:value==='rotated'?2:1,cols:value==='rotated'?1:2,saddle_manual_grid:true} : {}), ...(key === 'layout' ? {} : { layout: 'auto' }) }));
    function editPosition(axis:'column_x'|'row_y',index:number,value:number,c=layout?.selected) {
        const xs=settings.column_x ?? c?.column_x, ys=settings.row_y ?? c?.row_y;
        if(!xs || !ys)return;
        const next={column_x:[...xs],row_y:[...ys]};next[axis][index]=value;
        setSettings(s=>({...s,...next,grid_mode:'manual',cols:xs.length,rows:ys.length,
            orientation:c ? (c.rotation===90?'rotated':'upright') : s.orientation,layout:'auto'}));
    }
    async function upload(file: File) { setUploadFailure(null); setUploading(true); setUploadPercent(0); setError(''); try {
        if (!file.name.toLowerCase().endsWith('.pdf'))
            throw new Error('Please choose a PDF file.');
        if (file.size > 200 * 1024 * 1024)
            throw new Error('Maximum PDF size is 200 MB.');
        const p = await new Promise<Project>((resolve, reject) => { const xhr = new XMLHttpRequest(); xhr.open('POST', url('/api/projects', { filename: file.name, ...(uploadTemplate.current ? {template_id:uploadTemplate.current}: {}) })); xhr.timeout=180000; xhr.ontimeout=()=>reject(new Error('Upload timed out. Refresh the project list before retrying.')); xhr.onabort=()=>reject(new Error('Upload cancelled.')); xhr.setRequestHeader('Content-Type', 'application/pdf'); xhr.setRequestHeader('X-Folio-Request', '1'); xhr.setRequestHeader('X-CSRF-Token', csrfToken); xhr.upload.onprogress = e => { if (e.lengthComputable)
            setUploadPercent(Math.round(e.loaded / e.total * 100)); }; xhr.onload = () => { if (xhr.status === 401)
            window.dispatchEvent(new Event('folio-auth-expired')); let data; try {
            data = JSON.parse(xhr.responseText);
        }
        catch {
            reject(new Error(`Upload failed (HTTP ${xhr.status}). Check the local PDF service.`));
            return;
        } if (xhr.status >= 200 && xhr.status < 300)
            resolve(data);
        else
            reject(new Error(typeof data.detail==='string' ? data.detail : `Upload failed (HTTP ${xhr.status}).`)); }; xhr.onerror = () => reject(new Error('The upload connection failed. Please retry.')); xhr.send(file); });
        await refreshProjects();
        await open(p);
        setService(true);
        if (projectRef.current === p.id) setNotice('Interior uploaded. Your project is saved.');
    }
    catch (e) {
        const message=(e as Error).message || 'Upload failed';
        setError(message);setUploadFailure({name:file.name,message});
    }
    finally {
        setUploading(false);
        if (fileInput.current)
            fileInput.current.value = '';
    } }
    async function generate(override = false) { if (!project)
        return; setGenerating(true); setError(''); try {
        await api(`/api/projects/${project.id}`, 'PUT', { name: project.name, settings });
        const j = await api<Job>(`/api/projects/${project.id}/jobs`, 'POST', {...settings, override_layout: override});
        setJob(j);
        setJobs(js => j.status==='complete'?[j]:[j, ...js.filter(v => v.id !== j.id)]);
        setSide('front');
        setDistanceView(false);
    }
    catch (e) {
        setError((e as Error).message);
    }
    finally {
        setGenerating(false);
    } }
    async function remove() { if (!project)
        return; try {
        await api(`/api/projects/${project.id}`, 'DELETE');
        projectRef.current = null;
        setProject(null);
        setJob(null);
        setJobs([]);
        setLayout(null);
        setPdf(null);
        setDeleting(false);
        localStorage.removeItem('folio-project');
        await refreshProjects();
        setNotice('Project and its files deleted.');
    }
    catch (e) {
        setError((e as Error).message);
        setDeleting(false);
    } }
    const busy = generating || !!job && ['queued', 'running', 'cancelling'].includes(job.status);
    const riskOverride=settings.schema_version===2 && ['TRIM_MISMATCH','BLEED_BOUNDS','GRID_FIT','LAYOUT_CHANGED','POSITION_FIT'].includes(layoutError.split('|')[0]);
    const [thinking,setThinking]=useState(false);
    const processing = busy || uploading || thinking;
    const progressOverlay=useRef<HTMLDivElement>(null);
    useEffect(()=>{if(!processing)return;const old=document.body.style.overflow;const focus=document.activeElement as HTMLElement|null;document.body.style.overflow='hidden';progressOverlay.current?.focus();return()=>{document.body.style.overflow=old;focus?.focus();};},[processing]);
    const setupView = distanceView || !pdf;
    const previewStage=useRef<HTMLDivElement>(null),previewTop=useRef<HTMLDivElement>(null),previewBottom=useRef<HTMLDivElement>(null);
    const [fitWidth,setFitWidth]=useState(0);
    useEffect(()=>{setPreviewZoom('normal');},[project?.id]);
    useEffect(()=>{
        const stage=previewStage.current;
        if(setupView||!stage)return;
        const update=()=>{
            const css=getComputedStyle(stage);
            const width=stage.clientWidth-parseFloat(css.paddingLeft)-parseFloat(css.paddingRight);
            const outerHeight=(element:HTMLElement|null)=>{if(!element)return 0;const style=getComputedStyle(element);return element.getBoundingClientRect().height+parseFloat(style.marginTop)+parseFloat(style.marginBottom);};
            const height=stage.clientHeight-parseFloat(css.paddingTop)-parseFloat(css.paddingBottom)-outerHeight(previewTop.current)-outerHeight(previewBottom.current);
            const ratio=(job?.settings.sheet_w||settings.sheet_w)/(job?.settings.sheet_h||settings.sheet_h);
            setFitWidth(Math.max(0,Math.floor(Math.min(width,height*ratio))-2));
        };
        const observer=new ResizeObserver(update);
        [stage,previewTop.current,previewBottom.current].forEach(element=>{if(element)observer.observe(element);});
        update();return()=>observer.disconnect();
    },[setupView,job?.settings.sheet_w,job?.settings.sheet_h,settings.sheet_w,settings.sheet_h,previewZoom]);
    const stale = !!job && ((settings.workflow === 'repeat' && job.plan.duplex === false) || JSON.stringify(normalized(job.settings)) !== JSON.stringify(normalized(settings)));
    const logJob=jobs[0]||job;
    const downloadJob=job?.status==='complete'?job:jobs.find(v=>v.status==='complete');
    const currentComplete = job?.status === 'complete' && !stale;
    const totalSheets = job?.plan.sheets || 1;
    const singleSided = pdf && job ? job.plan.duplex === false : layout?.duplex === false;
    const previewPlan = pdf && job ? job.plan : layout;
    const metrics = currentComplete ? job.plan : layout;
    const setupControls=(coordinateLayout:Layout|null)=><div className="setup-controls"><Section active="all" number="02" title={t("Paper & dimensions")}><div className="field-grid"><NumberField label="Book trim width" help="Finished page width after cutting, before any page rotation." value={settings.trim_w} min={20} onChange={v => change('trim_w', v)}/><NumberField label="Book trim height" help="Finished page height after cutting, before any page rotation." value={settings.trim_h} min={20} onChange={v => change('trim_h', v)}/></div><div className="field-grid"><NumberField label="Sheet width" help="Physical printer sheet width in millimetres." value={settings.sheet_w} min={50} onChange={v => change('sheet_w', v)}/><NumberField label="Sheet height" help="Physical printer sheet height in millimetres." value={settings.sheet_h} min={50} onChange={v => change('sheet_h', v)}/></div><div className="field inline-choice"><span>{t("Paper stock")} <Help name="Paper stock"/></span><div className="stock-options">{(['cream', 'white'] as const).map(stock => <button key={stock} className={settings.stock === stock ? 'selected' : ''} onClick={() => change('stock', stock)}><i className={stock}/>{stock === 'cream' ? t('Cream') : t('White')}{settings.stock === stock && <Check size={13}/>}</button>)}</div></div></Section><Section active="all" number="04" title={t("Layout & duplex")} tag="v0.2"><fieldset disabled={settings.schema_version === 1}><label className="field"><span>{t("Workflow")}<Help name="Workflow"/></span><select aria-label={t("Workflow")} value={settings.workflow} onChange={e => { const workflow = e.target.value as Settings['workflow']; setSettings(s => ({ ...s, workflow, layout: 'auto', ...(['saddle','saddle_two'].includes(workflow) ? { rows: 2, cols: workflow==='saddle_two'?2:1, saddle_manual_grid:true, grid_mode: 'manual', orientation: 'rotated', gutter: 0, gutter_x:0,gutter_y:0,column_x:null,row_y:null } : {}) })); }}><option value="sequential">{t("Sequential Cut & Stack")}</option><option value="multi_up">{t("Multi-Up Cut & Stack")}</option><option value="saddle">{t("Saddle Stitch")}</option><option value="saddle_two">{t("Two-booklet Saddle Stitch")}</option><option value="repeat">{t("Duplex Step & Repeat")}</option></select></label><p className="field-hint">{t({ sequential: 'Cut and combine piles to make one ordered book. Set additional copies at the printer.', multi_up: 'Every grid position makes one complete book. Set the number of collated PDF sets at the printer.', saddle: 'Standard booklet order: 24/1, then 2/23 for 24 pages. Use 1 row × 2 columns upright or 2 rows × 1 column rotated. Zero gutter at the fold; no creep compensation.', saddle_two: 'Two identical booklets on a 2 × 2 grid. Cut into two piles, then nest, fold and stitch each booklet. No creep compensation.', repeat: 'Choose a front page and a back page. Repeat this pair across matching two-sided grids; other source pages are not included.' }[settings.workflow])}</p><div className="field-grid"><NumberField disabled={settings.workflow==='saddle_two'} label={t("Rows")} value={settings.rows} min={1} max={settings.workflow==='saddle'?2:8} step={1} unit="" onChange={v => Number.isInteger(v) && setSettings(s => ({ ...s, rows: v, ...(s.workflow==='saddle' ? {cols:v===2?1:2,orientation:v===2?'rotated':'upright',saddle_manual_grid:true} : {}), column_x:null,row_y:null, grid_mode: 'manual', layout: 'auto' }))}/><NumberField disabled={settings.workflow==='saddle_two'} label={t("Columns")} value={settings.cols} min={1} max={settings.workflow==='saddle'?2:8} step={1} unit="" onChange={v => Number.isInteger(v) && setSettings(s => ({ ...s, cols: v, ...(s.workflow==='saddle' ? {rows:v===2?1:2,orientation:v===2?'upright':'rotated',saddle_manual_grid:true} : {}), column_x:null,row_y:null, grid_mode: 'manual', layout: 'auto' }))}/></div><label className="field mt-3"><span>{t("Page orientation")}<Help name="Page orientation"/></span><select aria-label={t("Page orientation")} value={settings.orientation} onChange={e => change('orientation', e.target.value as Settings['orientation'])}><option value="auto">{t("Automatic")}</option><option value="upright">{t("Upright \u00B7 0\u00B0")}</option><option value="rotated">{t("Rotated \u00B7 90\u00B0")}</option></select></label>{['saddle','saddle_two'].includes(settings.workflow) && <NumberField label={t("Pages per signature (0 = whole book)")} value={settings.signature_pages} max={1000} step={4} unit="" onChange={v => Number.isInteger(v) && change('signature_pages', v)}/>} {settings.workflow === 'repeat' && <><NumberField label={t("Front source page")} value={settings.repeat_page} min={1} max={project?.inspection.page_count || 10000} step={1} unit="" onChange={v => Number.isInteger(v) && change('repeat_page', v)}/><NumberField label={t("Back source page")} value={settings.repeat_back_page} min={1} max={project?.inspection.page_count || 10000} step={1} unit="" onChange={v => Number.isInteger(v) && change('repeat_back_page', v)}/></>}<label className="field mt-3"><span>{t("Book binding side")}<Help name="Book binding side"/></span><select disabled={settings.workflow === "repeat"} aria-label={t("Book binding side")} value={settings.binding} onChange={e => change('binding', e.target.value as Settings['binding'])}><option value="left">{t("Left")}</option><option value="right">{t("Right")}</option></select></label>{settings.workflow !== "repeat" && <Toggle label={t("First page is recto")} description={t("Determines inside/outside bleed by source page parity.")} checked={settings.first_recto} onChange={v => change('first_recto', v)}/>}</fieldset><div className="field-grid"><NumberField label={t("Sheet margin")} value={settings.margin} max={100} onChange={v => change('margin', v)}/>{settings.schema_version === 1 && <NumberField label={t("Gutter")} value={settings.gutter} max={100} onChange={v => change('gutter', v)}/>}</div>{settings.schema_version === 2 && <><div className="field-grid"><NumberField disabled={['saddle','saddle_two'].includes(settings.workflow)} label={t('Horizontal gutter (X)')} help={"Additional horizontal space between bleed envelopes. Changing this recalculates centred positions."} value={settings.gutter_x??settings.gutter} max={100} onChange={v=>change('gutter_x',v)}/><NumberField disabled={['saddle','saddle_two'].includes(settings.workflow)} label={t('Vertical gutter (Y)')} help={"Additional vertical space between bleed envelopes. Changing this recalculates centred positions."} value={settings.gutter_y??settings.gutter} max={100} onChange={v=>change('gutter_y',v)}/></div><p className="field-hint">{t('Gutters add space between bleed envelopes. Changing a gutter recalculates centred positions.')}</p>{!['saddle','saddle_two'].includes(settings.workflow) && <div className="position-panel"><h4>{t('Column and row positions')}</h4><p className="field-hint">{t('One X coordinate per column and one Y coordinate per row. A 2 × 2 grid has X1, X2, Y1 and Y2. These are page positions, not gutter widths.')}</p><p className="field-hint">{t('Trim origins in mm from the left and bottom of the front sheet. Columns run left to right; rows run bottom to top. Defaults are centred. Editing locks the grid and orientation; back positions are mirrored automatically.')}</p><div className="position-axis"><h5>{t('Column positions · X')}</h5><div className="field-grid">{(settings.column_x??coordinateLayout?.selected.column_x??[]).map((v,i)=><NumberField key={'x'+i} label={`${t('Column X')} ${i+1}`} help={"Left edge of this column, measured from the left sheet edge. Editing switches to custom positions."} value={Math.round(v*1000)/1000} min={0} max={2000} step={.1} onChange={v=>editPosition('column_x',i,v,coordinateLayout?.selected)}/>)}</div></div><div className="position-axis"><h5>{t('Row positions · Y')}</h5><div className="field-grid">{(settings.row_y??coordinateLayout?.selected.row_y??[]).map((v,i)=><NumberField key={'y'+i} label={`${t('Row Y')} ${i+1}`} help={"Bottom edge of this row, measured from the bottom sheet edge. Row 1 is the bottom row. Editing switches to custom positions."} value={Math.round(v*1000)/1000} min={0} max={2000} step={.1} onChange={v=>editPosition('row_y',i,v,coordinateLayout?.selected)}/>)}</div></div>{!coordinateLayout && !settings.column_x && <p className="field-hint">{t('Choose a valid grid and matching trim size to calculate the coordinate fields.')}</p>}<button className="button secondary mt-3" disabled={!settings.column_x && !settings.row_y} onClick={()=>setSettings(s=>({...s,column_x:null,row_y:null,layout:'auto'}))}>{t('Reset to calculated positions')}</button></div>}</>}<label className="field mt-3"><span>{t("Duplex flip")} <Help name="Duplex flip"/></span><select aria-label={t("Duplex flip")} value={settings.flip} onChange={e => change('flip', e.target.value as 'long' | 'short')}><option value="long">{t("Long edge \u00B7 upright back")}</option><option value="short">{t("Short edge \u00B7 inverted back")}</option></select></label><details className="advanced"><summary>{t("Back-side alignment")}<ChevronDown size={14}/></summary><p className="field-hint">{t("Offsets in the back PDF view: +X moves right, +Y moves up. Confirm with a duplex proof.")}</p><div className="field-grid"><NumberField label="Back offset X" help="Move the back artwork horizontally in the back-side view. Positive moves right." value={settings.offset_x} min={-20} max={20} step={.1} onChange={v => change('offset_x', v)}/><NumberField label="Back offset Y" help="Move the back artwork vertically in the back-side view. Positive moves up." value={settings.offset_y} min={-20} max={20} step={.1} onChange={v => change('offset_y', v)}/></div></details><div className="field-grid mt-4"><NumberField disabled={settings.schema_version === 2 && settings.workflow !== "sequential"} label={t("Sheets per batch")} value={settings.batch_sheets} min={1} max={1000} step={1} unit="" onChange={v => Number.isInteger(v) && change('batch_sheets', v)}/></div><p className="field-hint">{t("100% print scale")}</p>{project && <a className="text-link mt-3" href={url(`/api/projects/${project.id}/calibration`)} onClick={e => { if (saveState !== 'Saved') {
            e.preventDefault();
            setNotice('Wait for settings to finish saving, then download calibration.');
        } }}><ArrowDownToLine size={14}/>{t("Download duplex calibration sheet")}</a>}</Section><Section active="all" number="03" title={t("Bleed & print marks")}>{settings.schema_version === 1 && <p className="field-hint">{t("Enable v0.2 in Layout before using per-edge bleed.")}</p>}<fieldset disabled={settings.schema_version === 1}><Toggle label={t("Per-edge bleed")} description={t("Use existing PDF bleed independently on each edge; never add artwork.")} checked={settings.edge_bleed} onChange={v => change('edge_bleed', v)}/><div className="field inline-choice"><span>{t("Bleed source")} <Help name="Bleed source" text="Automatic reads declared PDF boxes per page. Manual selects existing bleed; it never creates new artwork."/></span><div className="segmented"><button className={settings.bleed_mode === 'auto' ? 'active' : ''} onClick={() => change('bleed_mode', 'auto')}>{t("Detect from PDF")}</button><button className={settings.bleed_mode === 'manual' ? 'active' : ''} onClick={() => change('bleed_mode', 'manual')}>{t("Set manually")}</button></div></div>{settings.edge_bleed ? <div>{(['top', 'bottom', 'inside', 'outside'] as const).map(edge => <div className="edge-control" key={edge}><Toggle label={settings.workflow === 'repeat' && edge === 'inside' ? 'Left' : settings.workflow === 'repeat' && edge === 'outside' ? 'Right' : { top: 'Top', bottom: 'Bottom', inside: 'Inside', outside: 'Outside' }[edge]} description={t("Only use bleed already present in the source PDF.")} checked={settings[`use_${edge}`]} onChange={v => change(`use_${edge}`, v)}/>{settings.bleed_mode === 'manual' ? <NumberField label={t("Bleed amount")} value={settings[`bleed_${edge}`]} max={20} onChange={v => change(`bleed_${edge}`, v)}/> : <small>{t('Detected per page')}{t("\u00B7")}{detectedEdge(project?.inspection, settings, edge)}{t("mm")}</small>}</div>)}</div> : settings.bleed_mode === 'manual' ? <NumberField label={t("Bleed on all edges")} value={settings.bleed} max={20} onChange={v => change('bleed', v)}/> : <p className="field-hint">{fmt(project?.inspection.detected_bleed || 0)}{t("mm \u00B7")}{t('Detected from PDF boxes')}</p>}</fieldset><Toggle label={t("Crop marks")} description={t("Show where to trim the sheet")} checked={settings.crop_marks} onChange={v => change('crop_marks', v)}/><Toggle label={t("Registration crosses")} description={t("Help check front-to-back alignment")} checked={settings.crosses} onChange={v => change('crosses', v)}/><Toggle label={t("Centre cross")} description={t("Fixed at sheet centre on both sides; may overlap artwork. Does not follow back offsets.")} checked={settings.center_cross} onChange={v => change('center_cross', v)}/><fieldset disabled={settings.schema_version === 1}><Toggle label={"Draw marks without reserving space"} description={"Keep the same grid and page positions. Marks outside the sheet are clipped and may disappear; marks can overlap artwork."} checked={settings.marks_no_layout} onChange={v => change('marks_no_layout', v)}/></fieldset></Section></div>;
    const projectGroups:{key:string;label:string;items:Project[]}[]=[];
    const projectTime=(p:Project)=>{const value=Date.parse(p[projectSort]);return Number.isNaN(value)?0:value;};
    for(const p of [...projects].sort((a,b)=>projectTime(b)-projectTime(a)||a.id.localeCompare(b.id))){
        const time=projectTime(p),date=new Date(time);
        const key=time?`${date.getFullYear()}-${date.getMonth()+1}-${date.getDate()}`:'unknown';
        let group=projectGroups[projectGroups.length-1];
        if(!group||group.key!==key){group={key,label:time?date.toLocaleDateString(language==='tr'?'tr-TR':'en-GB',{day:'numeric',month:'short',year:'numeric'}):t('Unknown date'),items:[]};projectGroups.push(group);}
        group.items.push(p);
    }
    return <div className="app-shell">{processing && <div className="generation-overlay" role="dialog" aria-modal="true" aria-labelledby="generation-title" ref={progressOverlay} tabIndex={-1}><div className="generation-card"><LoaderCircle className="animate-spin" size={46}/><h2 id="generation-title">{thinking ? (language==='tr'?'Ayar asistanı düşünüyor…':'Assistant is thinking…') : t(uploading ? 'Uploading interior' : 'Generating imposition')}</h2><p role="status">{thinking ? null : uploading ? (uploadPercent < 100 ? t(`Uploading ${uploadPercent}%`) : t('Inspecting PDF and opening your book…')) : generating ? t('Submitting your job…') : job?.status==='queued' ? t('Waiting for the PDF service…') : job?.status==='cancelling' ? t('Cancelling…') : t(`Preparing your sheets · ${job?.progress || 0}%`)}</p><p>{t('Please wait. This overlay closes when processing finishes.')}</p>{!thinking && !uploading && !generating && job && job.status!=='cancelling' && <button className="button secondary" onClick={async()=>{try{setJob(await api<Job>(`/api/jobs/${job.id}/cancel`,'POST'));}catch(e){setError((e as Error).message);}}}>{t('Cancel')}</button>}{error && <p role="alert">{t(error)}</p>}</div></div>}
  <aside inert={processing || templateMode!==null || editorDialog!==null} className={`sidebar ${mobileMenu ? 'mobile-open' : ''}`}>
   <a href="./" className="brand"><span className="brand-icon"><img className="brand-image" src={brandIcon} alt="" width={28} height={28}/></span>{t("PrintReady")}</a>
   <div className="sidebar-heading"><span>{t("YOUR PROJECTS")}</span><div className="project-sort" role="group" aria-label={t('Sort projects')}>{(['created','updated'] as const).map(key=><button key={key} className={projectSort===key?'active':''} aria-pressed={projectSort===key} aria-label={t(key==='created'?'Sort by upload date':'Sort by last update')} title={t(key==='created'?'Sort by upload date':'Sort by last update')} onClick={()=>{setProjectSort(key);localStorage.setItem('folio-project-sort',key);}}>{key==='created'?<CalendarDays size={13}/>:<Clock3 size={13}/>}</button>)}</div></div>
   <div className="project-list">{projects.length ? projectGroups.map(group=><section className="project-date-group" key={group.key}><h3>{group.label}</h3>{group.items.map(p => <button key={p.id} className={`project-item ${p.id === project?.id ? 'selected' : ''}`} title={[p.name,p.filename,`${p.inspection.page_count} ${t('pages')} · ${(p.inspection.size/1024/1024).toFixed(2)} MB`,`${t('Book trim')}: ${fmt(p.inspection.trim_w)} × ${fmt(p.inspection.trim_h)} mm`,`${t('Print sheet')}: ${fmt(p.settings.sheet_w)} × ${fmt(p.settings.sheet_h)} mm`,...(Number.isNaN(Date.parse(p.updated))?[]:[`${t('Last updated')}: ${new Date(p.updated).toLocaleString(language==='tr'?'tr-TR':'en-GB')}`])] .join('\n')} onClick={() => open(p)}><FileText size={16}/><span>{p.name}</span></button>)}</section>) : <p className="empty-projects">{t("Your saved interiors will")}<br />{t("appear here.")}</p>}</div>
   <div className="sidebar-bottom"><button className="button secondary new-project-button" disabled={uploading} onClick={()=>{uploadTemplate.current='';setMobileMenu(false);setTemplateMode('new');}}><Plus size={16}/>{t("New project")}</button><div className="sidebar-utilities"><LanguagePicker compact/><button className="icon-button" aria-label={t("Print setup help")} title={t("Print setup help")} onClick={()=>{setMobileMenu(false);setHelp(true);}}><CircleHelp size={17}/></button><button className="icon-button" aria-label={t("Log out")} title={t("Log out")} onClick={onLogout}><LogOut size={17}/></button></div><div className="sidebar-service" role="status"><span className={`service-dot ${service?'online':''}`}/><span>{t(service?'Service connected':'Connecting to service')}</span></div></div>
  </aside>
  {mobileMenu && <button className="sidebar-scrim" aria-label={t("Close navigation")} onClick={() => setMobileMenu(false)}/>}
  <main inert={processing || templateMode!==null || editorDialog!==null} className="main-shell">
   <input ref={fileInput} type="file" accept="application/pdf,.pdf" className="sr-only" onChange={e => { if (e.target.files?.[0])
        {setTemplateMode(null);upload(e.target.files[0]);} }}/>
   <div className="editor-card">
    <div className="editor-heading"><button className="mobile-menu" aria-label={t("Open navigation")} onClick={()=>setMobileMenu(true)}><Menu size={20}/></button><button className={`button secondary distance-toggle ${setupView?'active':''}`} aria-pressed={setupView} disabled={!pdf} title={!pdf?t('Generate a PDF to enable Preview.'):undefined} onClick={()=>setDistanceView(!setupView)}><Grid2X2 size={17}/>{t(setupView?'Preview':'Setup')}</button><div className="editor-title"><span className="doc-icon"><FileText size={20}/></span><div>{project ? <input aria-label={t("Project name")} value={project.name} maxLength={160} onChange={e => setProject({ ...project, name: e.target.value })}/> : <strong>{t("Untitled interior")}</strong>}<span>{project ? t(`${project.inspection.page_count} pages · ${(project.inspection.size / 1024 / 1024).toFixed(2)} MB · Single pages`) : t('A new beginning for your next book')}</span></div></div><div className="editor-actions"><button className="button secondary" onClick={()=>setEditorDialog('01')}>{t("Interior")}</button><button className="button secondary" onClick={()=>setEditorDialog('05')}>{t("Output")}</button>{project && <><button className="button secondary" onClick={()=>setTemplateMode('load')}>{t("Load template")}</button><button className="button secondary save-template-button" onClick={()=>setTemplateMode('save')}>{t("Save as template")}</button><span className="saved"><Check size={13}/>{t(saveState)}</span><button className="icon-button" aria-label={t("Delete project")} onClick={() => setDeleting(true)}><Trash2 size={16}/></button></>}<span className="interior-tag">{t("INTERIOR ONLY")}</span></div></div>
    <div className="editor-body unified-editor">
     <div className={`preview-pane ${setupView?'distance-mode':''}`}>
      <div className="preview-controls"><div className="segmented side-tabs"><button className={side === 'front' ? 'active' : ''} onClick={() => setSide('front')}>{t("Front")}</button><button className={side === 'back' ? 'active' : ''} disabled={singleSided} onClick={() => setSide('back')}>{t("Back")}</button><button className={side === 'overlay' ? 'active' : ''} disabled={singleSided} onClick={() => setSide('overlay')}><Layers size={13}/>{t("Overlay")}</button></div><span className="scale-label">{t("100% print scale")}</span></div>
      <div className="preview-view-controls"><div className="preview-size-control"><span>{t('Preview size')}</span><div className="segmented" role="group" aria-label={t('Preview size')}><button aria-pressed={previewZoom === 'normal'} className={previewZoom === 'normal' ? 'active' : ''} onClick={() => setPreviewZoom('normal')}>{t('Best fit')}</button><button aria-pressed={previewZoom === 'width'} className={previewZoom === 'width' ? 'active' : ''} onClick={() => setPreviewZoom('width')}>{t('Fit width')}</button></div></div>{pdf && job ? <a className="button secondary preview-open" target="_blank" rel="noopener noreferrer" href={`${url(`/api/jobs/${job.id}/file`, {inline:'true'})}#page=${singleSided ? sheet : sheet * 2 - (side === 'back' ? 0 : 1)}&zoom=100`} title={t('Opens the original PDF at the current page with full PDF quality. Overlay opens the front page; the mirrored overlay is available here.')}><ExternalLink size={14}/>{t('Open full resolution')}</a> : <button className="button secondary preview-open" disabled title={t('Generate a PDF to open its full-resolution preview.')}><ExternalLink size={14}/>{t('Open full resolution')}</button>}</div>
      <div ref={previewStage} className={`preview-stage ${previewZoom === 'width' ? 'preview-fit-width' : 'preview-best-fit'}`}>{setupView ? <Distances chat={project&&<SetupChat key={project.id} id={project.id} name={project.name} settings={settings} thinking={thinking} setThinking={setThinking} api={api} apply={result=>{
        if(projectRef.current!==project.id)return;
        setProject(p=>p?.id===project.id?{...p,name:result.name}:p);
        setSettings(previous=>({...previous,...result.settings}));
    }}/>} onError={setDistanceError} key={project?.id || 'empty'} projectId={project?.id} settings={settings} load={(id,s)=>api(`/api/projects/${id}/distances`,'POST',s)} renderControls={geometry=>setupControls(geometry||layout)}/> : <div className="sheet-wrapper" style={{ width: previewZoom === 'width' ? '100%' : fitWidth, maxWidth:'100%' }}><div ref={previewTop} className="dimension-top"><span>{fmt(pdf && job ? job.settings.sheet_w : settings.sheet_w)}{t("mm")}</span></div>{pdf && job ? <div className="rendered-sheet" style={{ aspectRatio: `${job.settings.sheet_w}/${job.settings.sheet_h}` }}><PdfPage onError={setPageError} pdf={pdf} page={singleSided ? sheet : sheet * 2 - (side === 'back' ? 0 : 1)}/>{!singleSided && side === 'overlay' && <div className="overlay-page"><PdfPage onError={setOverlayError} pdf={pdf} page={sheet * 2} mirror={job.plan.mirror_axis} opacity={.4}/></div>}</div> : pdfLoading ? <div className="preview-download-sheet" style={{aspectRatio:`${job?.settings.sheet_w || settings.sheet_w}/${job?.settings.sheet_h || settings.sheet_h}`}}><PreviewLoading/></div> : layout ? <Diagram layout={layout} settings={settings}/> : <EmptySheet />}<div ref={previewBottom} className="dimension-bottom">{pdfLoading ? t('Loading PDF preview…') : pdf ? t(`${side === 'overlay' ? 'Front + mirrored back' : side === 'front' ? 'Front side' : 'Back side'} · ${job?.plan.selected.nup}-up`) : layout ? t(`${layout.selected.cols} × ${layout.selected.rows} layout · no artwork preview yet`) : t('Upload an interior to see your layout')}</div></div>}</div>
      <div className="sheet-navigation"><button className="icon-button" aria-label={t("Previous sheet")} disabled={!pdf || sheet <= 1} onClick={() => setSheet(s => s - 1)}><ChevronLeft size={17}/></button><span>{pdf ? <>{t("Sheet")}<strong>{sheet}</strong>{t("of")} {totalSheets}</> : <>{t("Sheet")}<strong>{t("\u2014")}</strong>{t("of \u2014")}</>}</span><button className="icon-button" aria-label={t("Next sheet")} disabled={!pdf || sheet >= totalSheets} onClick={() => setSheet(s => s + 1)}><ChevronRight size={17}/></button></div>
      <div className="preview-information" tabIndex={0} aria-label={t("PDF inspection & print instructions")}><div className="preview-summary"><div><Grid2X2 size={18}/><span><strong>{metrics ? metrics.selected.nup : '—'} {t("pages")}</strong><small>{t("per printed side")}</small></span></div><div><Layers size={18}/><span><strong>{metrics ? metrics.sheets : '—'} {t("sheets")}</strong><small>{t("physical sheets")}</small></span></div><div><Copy size={18}/><span><strong>{metrics ? metrics.blanks : '—'} {t("blanks")}</strong><small>{t("padding included")}</small></span></div></div>
      <div className="preview-hints">{!setupView && (pageError||overlayError) && <span className="layout-error" role="alert"><AlertCircle size={13}/><strong>{t(pageError||overlayError)}</strong></span>}
      {error && <span ref={errorHint} tabIndex={-1} className="layout-error" role="alert"><AlertCircle size={13}/><strong>{t(error)}</strong> <button className="icon-button hint-dismiss" aria-label={t("Dismiss error")} onClick={()=>setError('')}><X size={13}/></button></span>}
      {notice && <span className="hint-info" role="status"><CheckCircle2 size={13}/>{t(notice)}</span>}
      {pdfLoading && <span className="hint-info" role="status"><LoaderCircle size={13} className="animate-spin"/>{t("Loading PDF preview…")}</span>}
      {stale && job?.status==='complete' && <span className="layout-error" role="status"><AlertCircle size={13}/><strong>{t("Settings changed. Showing the previous export. Generate again to update.")}</strong></span>}
      {riskOverride && !job?.plan.validation_overridden && <span className="layout-error" role="alert"><AlertCircle size={13}/><strong>{t('High risk: generating will override layout validation and may produce unusable or unexpected results.')}</strong></span>}
      {setupView && distanceError && <span className="layout-error" role="alert"><AlertCircle size={13}/><strong>{t(distanceError)}</strong></span>}
{!!downloadJob?.report?.structural_warnings?.length && <span className="layout-error" role="alert"><AlertCircle size={13} aria-hidden="true"/><strong>{t("PDF generated with structural warnings. The result may be broken or print incorrectly. Review every page and print a proof before production. Open Job log for details.")}</strong></span>}{previewPlan?.driver_flip && <p className="field-hint">{t('Fiery duplex setting')}: {previewPlan.duplex ? t(previewPlan.driver_flip === 'long' ? 'Long edge' : 'Short edge') : t('Single-sided')}</p>}{metrics?.book_count != null && metrics.book_count > 0 && <p className="field-hint">{t('Books')}: {metrics.book_count}{!!metrics.signature_count && <> · {t('Signatures')}: {metrics.signature_count}</>}</p>}{layout && settings.schema_version === 2 && <p className="field-hint">{t("Minimum sheet for this layout")}: {fmt(layout.selected.required_w!)} × {fmt(layout.selected.required_h!)} mm. {t("Fit reserves the largest selected bleed on each axis for safe duplex spacing.")}</p>}{layout?.fit_terms && <p className="field-hint">{t("Fit allowance (mm)")}: {t("Bleed envelope X/Y")} {fmt(layout.fit_terms.bleed_x)}/{fmt(layout.fit_terms.bleed_y)} · {t("Sheet margin")} {fmt(layout.fit_terms.margin)} · {t("Marks")} {fmt(layout.fit_terms.mark_reserve)} · {t("Offsets X/Y")} {fmt(layout.fit_terms.offset_x)}/{fmt(layout.fit_terms.offset_y)} · {t("Horizontal gutter (X)")} {fmt(layout.fit_terms.gutter_x??layout.fit_terms.gutter)} · {t("Vertical gutter (Y)")} {fmt(layout.fit_terms.gutter_y??layout.fit_terms.gutter)}</p>}{settings.schema_version === 1 && <span className="layout-error" role="status"><AlertCircle size={13} aria-hidden="true"/><strong>{t('Legacy geometry is preserved. Enable v0.2 to use new workflows.')}</strong> <button className="text-link" onClick={()=>setSettings(s=>({...s,schema_version:2,grid_mode:'manual',layout:'auto'}))}>{t('Enable v0.2')}</button></span>}
      {settings.center_cross && <span className="layout-error" role="status"><AlertCircle size={13} aria-hidden="true"/><strong>{t('Centre cross may overlap artwork. Check the preview before printing.')}</strong></span>}
      {job?.plan.validation_overridden && <span className="layout-error" role="alert"><AlertCircle size={13} aria-hidden="true"/><strong>{t("Validation overridden: high chance of unusable or unexpected results. Content may be clipped or overlap. Missing bleed is limited to available source artwork. No scaling is applied. Check a physical proof before production.")}</strong>{job.plan.validation_warnings?.filter((w,i,all)=>all.indexOf(w)===i && t(w)!==t(layoutError)).map((w,i)=><span className="inline-warning-detail" key={i}><AlertCircle size={13} aria-hidden="true"/><strong>{t(w)}</strong></span>)}</span>}
      {layoutError && <span className="layout-error" role="alert"><AlertCircle size={13} aria-hidden="true"/><strong>{t(layoutError)}</strong></span>}
      {project?.inspection.warnings.filter(w=>w.startsWith('BOX_NORMALIZED|')||w.startsWith('ANNOTATIONS_OMITTED|')||w.startsWith('MIXED_TRIM_ACCEPTED|')||w.startsWith('C2PA provenance')||w.startsWith('PDF opening-view')).map((w,i)=><span key={'import-'+i} className="layout-error" role="status"><AlertCircle size={13} aria-hidden="true"/><strong>{t(w)}</strong></span>)}
      </div>
      </div>
     </div>
    </div>
    <footer className="editor-footer"><div className="footer-status"><ShieldCheck size={18}/><span>{busy ? t(`Preparing your sheets · ${job?.progress || 0}%`) : currentComplete ? t(job?.plan.validation_overridden ? 'High-risk export · validation overridden' : 'Sheet dimensions verified') : project ? t('Your original PDF stays untouched') : t('Your files stay in your local workspace')}<small>{currentComplete ? t('Ordinary PDF · not PDF/X certified') : t('Original colors preserved · no automatic scaling')}</small></span></div><div className="footer-actions">{logJob&&<button className="button secondary" onClick={()=>setEditorDialog('log')}>{t("Job log")}</button>}{project && <button className="button secondary inspection-button" onClick={()=>setEditorDialog('inspection')}><ShieldCheck size={15}/>{t("PDF inspection & print instructions")}</button>}{busy ? <button className="button secondary" onClick={async () => { if (job) {
        const j = await api<Job>(`/api/jobs/${job.id}/cancel`, 'POST');
        setJob(j);
    } }}><X size={15}/>{t("Cancel")}</button> : null}{downloadJob ? <a className="button secondary" href={url(`/api/jobs/${downloadJob.id}/file`)}><ArrowDownToLine size={16}/>{t("Download PDF")}</a> : job ? <button className="button secondary" disabled><ArrowDownToLine size={16}/>{t("Download PDF")}</button> : null}<button className="button primary" disabled={!project || (!layout && !riskOverride) || (!!layoutError && !riskOverride) || busy || uploading} onClick={() => generate(riskOverride)}>{busy ? <LoaderCircle className="animate-spin" size={16}/> : <Layers size={16}/>} {busy ? t('Generating…') : t('Generate imposition')}{!busy && <ArrowRight size={16}/>}</button></div></footer>
   </div>
  </main>
  {uploadFailure && !uploading && <EditorDialog title="Upload failed" onClose={()=>setUploadFailure(null)}><p><strong>{uploadFailure.name}</strong></p><p role="alert">{t(uploadFailure.message)}</p></EditorDialog>}
  {editorDialog && <EditorDialog title={editorDialog==='01'?'Interior':editorDialog==='05'?'Output':editorDialog==='log'?'Job log':'PDF inspection & print instructions'} onClose={()=>setEditorDialog(null)}>{editorDialog==='log'?logJob&&<JobLog id={logJob.id} load={id=>api(`/api/jobs/${id}/logs`)}/>:editorDialog==='01'?<Section active="all" number="01" title={t("Your interior")}><div className="upload-box has-file"><FileText size={24}/><strong>{project ? project.filename : t('No PDF uploaded')}</strong><span>{t('Use New project in the top bar to choose a template and upload a PDF.')}</span></div>{project && <a className="button secondary w-full mt-4" href={url(`/api/projects/${project.id}/source`)}><ArrowDownToLine size={16}/>{t('Download original PDF')}</a>}</Section>:editorDialog==='05'?<Section active="all" number="05" title={t("Output")}><label className="field"><span>{t("PDF format")} <Help name="PDF format"/></span><select aria-label={t("PDF format")} value={settings.output} onChange={e => change('output', e.target.value as Settings['output'])}><option value="standard">{t("Original color PDF")}</option><option value="pdfx1a" disabled>{t("PDF/X-1a \u00B7 validation engine required")}</option><option value="pdfx3" disabled>{t("PDF/X-3 \u00B7 validation engine required")}</option></select></label><div className="fiery-note"><Printer size={17}/><div><strong>{t("Prepared for your Fiery workflow")}</strong><p>{t("Actual size \u00B7 correct stock \u00B7 no extra imposition. PDF/X certification is not yet available.")}</p></div></div></Section>:<div className="inspection-dialog-content">{!!downloadJob?.report?.structural_warnings?.length && <p role="alert"><strong>{t("PDF generated with structural warnings. The result may be broken or print incorrectly. Review every page and print a proof before production. Open Job log for details.")}</strong></p>}{project?.inspection.warnings.map((w,i)=><p key={'warning-'+i}>{t(w)}</p>)}{!project?.inspection.warnings.length&&<p>{t("No PDF inspection warnings.")}</p>}{downloadJob?.plan.instructions.map((w,i)=><p key={'instruction-'+i}>{t(w)}</p>)}{!downloadJob&&<p>{t("Generate a PDF to see its print instructions.")}</p>}{downloadJob&&<a className="text-link mt-4" href={url(`/api/jobs/${downloadJob.id}/manifest`)}><ArrowDownToLine size={14}/>{t('Download job manifest')}</a>}</div>}</EditorDialog>}
  {templateMode && <TemplateDialog mode={templateMode} settings={settings} defaultSettings={DEFAULT} initialName={project?.name || ''} list={()=>api('/api/templates')} rename={(id,name)=>api(`/api/templates/${id}`,'PUT',{name})} remove={id=>api(`/api/templates/${id}`,'DELETE')} save={(name,values)=>api('/api/templates','POST',{name,settings:values})} onClose={()=>setTemplateMode(null)} onSaved={()=>{setTemplateMode(null);setNotice('Template saved.');}} onChoose={id=>{uploadTemplate.current=id;fileInput.current?.click();}} onApply={values=>{if(!project)return;setSettings({...editableSettings(values),language});setTemplateMode(null);setDistanceView(true);setError('');setNotice('Template applied. Generate a new PDF to use these settings.');}}/>}
  {help && <div className="modal-backdrop" onClick={() => setHelp(false)}><div className="modal" role="dialog" aria-modal="true" aria-labelledby="help-title" onClick={e => e.stopPropagation()}><button className="modal-close icon-button" aria-label={t("Close help")} onClick={() => setHelp(false)}><X size={20}/></button><span className="modal-icon"><Printer size={26}/></span><h2 id="help-title">{t("Your Fiery print setup")}</h2><p>{t("The PDF contains imposed sheet fronts and backs. Apply these settings in your Fiery job properties.")}</p><ol><li>{t("Select the exact sheet size and the correct cream or white stock.")}</li><li>{t("Set scale to 100%. Turn off Scale to Fit and any additional booklet or N-up imposition.")}</li><li>{t("Use the Fiery duplex setting shown below the layout; it accounts for page rotation.")}</li><li>{t("Set quantity at the printer and print collated complete PDF sets. Multi-Up produces one book per grid position in each set.")}</li><li>{t("Print a numbered proof. Keep sheets front-up in ascending order before cutting and stacking.")}</li></ol><div className="help-warning">{t("PDF/X-1a and PDF/X-3 export require a conversion and independent validation engine. This version exports an ordinary, dimension-checked PDF; it is not certified for your machine yet.")}</div><button className="button primary w-full" onClick={() => setHelp(false)}>{t("Got it")}<Check size={16}/></button></div></div>}
  {deleting && <div className="modal-backdrop"><div className="modal" role="alertdialog" aria-modal="true" aria-labelledby="delete-title"><span className="modal-icon danger"><Trash2 size={25}/></span><h2 id="delete-title">{t("Delete this project?")}</h2><p>{t("\u201C")}{project?.name}{t("\u201D and its original PDF, saved exports, and job settings will be permanently removed from this workspace.")}</p><div className="flex justify-end gap-3 mt-6"><button className="button secondary" onClick={() => setDeleting(false)}>{t("Keep project")}</button><button className="button danger-button" onClick={remove}>{t("Delete project")}</button></div></div></div>}
 </div>;
}
createRoot(document.getElementById('root')!).render(<LocaleProvider><AuthGate /></LocaleProvider>);

