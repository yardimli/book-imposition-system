import {createPortal} from 'react-dom';
import React,{createContext,useContext,useState,useEffect,useId,useRef,useLayoutEffect} from 'react';
import translations from './tr.json';
type Language='en'|'tr';
let current:Language=localStorage.getItem('bcz-language')==='tr'?'tr':'en';
const dictionary:Record<string,string>=translations;
const Context=createContext({language:current,setLanguage:(_:Language)=>{}});
export const useLocale=()=>useContext(Context);
export function t(text:string):string{
 const bits=text.split('|');const tr=current==='tr';
 const coded:Record<string,[string,string]>={
 CALIBRATION_FONT:['Install fonts-dejavu-core on the server, or configure FOLIO_FONT_FILE.','Sunucuya fonts-dejavu-core kurun veya FOLIO_FONT_FILE ayarlayın.'],
 CALIBRATION_SIZE:['Calibration requires a larger sheet with room for offsets.','Kalibrasyon için kaydırmalara yer bırakan daha büyük tabaka gerekir.'],
  POSITION_SETTINGS:['Custom positions require a manual grid, a fixed orientation, and one coordinate per column and row. Saddle stitch uses its fixed fold layout.','Özel konumlar için elle ızgara, sabit yön ve her satır/sütun için bir koordinat gerekir. Tel dikiş sabit katlama düzenini kullanır.'],
  POSITION_ORDER:['Coordinates must increase from left to right and bottom to top.','Koordinatlar soldan sağa ve aşağıdan yukarıya artmalıdır.'],
  POSITION_FIT:['Custom positions overlap bleed areas or exceed the sheet, margin, mark or duplex-offset allowance.','Özel konumlar taşma alanlarını çakıştırıyor veya tabaka, kenar boşluğu, işaret ya da çift taraflı kaydırma sınırlarını aşıyor.'],
  MIXED_TRIM_ACCEPTED:[`Accepted with mixed trim sizes: page 1 is ${bits[1]}; PDF pages ${bits[2]} differ (${bits[3]}). Layout uses ${bits[4]}, the largest width and height. Smaller pages are centred without scaling; extra space is blank, not added bleed. Check page alignment and trimming before printing.`,`Farklı kesim ölçüleriyle kabul edildi: 1. sayfa ${bits[1]}; PDF sayfaları ${bits[2]} farklı (${bits[3]}). Yerleşim en büyük genişlik ve yüksekliği kullanır: ${bits[4]}. Küçük sayfalar ölçeklenmeden ortalanır; ek alan boştur, taşma payı eklenmez. Baskıdan önce sayfa hizalamasını ve kesimi kontrol edin.`],
  MIXED_TRIM:[`Upload rejected: page 1 trim is ${bits[1]}, but PDF pages ${bits[2]} have different trim sizes: ${bits[3]}. Allowed difference: 0.1 mm. No project was added. Re-export all pages at one consistent trim size.`,`Yükleme reddedildi: 1. sayfanın kesim ölçüsü ${bits[1]}, ancak PDF sayfaları ${bits[2]} farklı ölçülerde: ${bits[3]}. İzin verilen fark: 0,1 mm. Proje eklenmedi. Tüm sayfaları aynı kesim ölçüsünde yeniden dışa aktarın.`],
  BOX_NORMALIZED:[`Reversed page-box coordinates on ${bits[1]} pages (PDF pages: ${bits[2]}). The engine normalizes left/right and bottom/top for layout and export. Artwork is not scaled and the original upload is unchanged.`,`Ters sayfa kutusu koordinatları: ${bits[1]} sayfa (PDF sayfaları: ${bits[2]}). Motor yerleşim ve çıktı için sol/sağ ve alt/üst koordinatlarını düzeltir. İçerik ölçeklenmez, orijinal dosya değişmez.`],
  ANNOTATIONS_OMITTED:[`Accepted with annotations: ${bits[1]} on PDF pages ${bits[2]} (${bits[3]}); top-level form fields: ${bits[4]}. Export includes page artwork only. Links, comments and form widgets are omitted, not flattened: visible notes, highlights and entered field values may disappear. Review the preview; flatten in the source application if those elements must print.`,`Ek açıklamalarla kabul edildi: PDF sayfaları ${bits[2]} üzerinde ${bits[1]} öğe (${bits[3]}); üst düzey form alanı: ${bits[4]}. Çıktı yalnızca sayfa içeriğini içerir. Bağlantılar, yorumlar ve form öğeleri düzleştirilmeden çıkarılır; görünür notlar, vurgular ve girilmiş alan değerleri kaybolabilir. Önizlemeyi kontrol edin; bunlar basılacaksa kaynak uygulamada düzleştirin.`],
  BLEED_BOUNDS:[`Page ${bits[1]} has less source bleed than requested. Reduce the edge value or re-export the source.`,`Sayfa ${bits[1]} için istenen taşma payı kaynakta yok. Kenar değerini azaltın veya kaynağı yeniden dışa aktarın.`],
  TRIM_MISMATCH:[`Source trim is ${bits[1]} × ${bits[2]} mm. Match the source; automatic scaling is disabled.`,`Kaynak kesim ölçüsü ${bits[1]} × ${bits[2]} mm. Kaynakla eşleştirin; otomatik ölçekleme kapalıdır.`],
  GRID_FIT:[`Selected grid does not fit on ${bits[1]} mm. Required sheet including bleed, margins and marks: ${bits[2]}. Try a larger sheet, fewer rows/columns, another orientation or less optional spacing.`,`Seçilen ızgara ${bits[1]} mm tabakaya sığmıyor. Taşma, kenar boşlukları ve işaretler dahil gereken tabaka: ${bits[2]}. Daha büyük tabaka, daha az satır/sütun, başka yön veya daha az isteğe bağlı boşluk deneyin.`],
  SADDLE_GRID:['Saddle stitch requires 1 row × 2 columns or 2 rows × 1 column.','Tel dikiş 1 satır × 2 sütun veya 2 satır × 1 sütun gerektirir.'],
  SADDLE_ORIENTATION:['Use upright pages for 1 × 2, or rotated pages for 2 × 1.','1 × 2 için dik, 2 × 1 için döndürülmüş sayfalar kullanın.'],
  SADDLE_SETTINGS:['Saddle stitch requires zero gutter and a signature size of 0 or a multiple of 4.','Tel dikişte ara boşluk 0, forma boyutu 0 veya 4 katı olmalıdır.'],
  PAGE_RANGE:['Select a source page within this PDF.','Bu PDF içinde geçerli bir kaynak sayfa seçin.'],
  LAYOUT_CHANGED:['Choose Automatic or a layout that fits the new settings.','Otomatik veya yeni ayarlara uyan bir yerleşim seçin.'],
  JOB_LIMIT:['This job exceeds the supported output limit. Reduce copies or split the book.','Bu iş desteklenen çıktı sınırını aşıyor. Kopyaları azaltın veya kitabı bölün.']
 };
 if(coded[bits[0]])return coded[bits[0]][tr?1:0];
 if(!tr)return text;
 if(dictionary[text])return dictionary[text];
 if(text.startsWith('Source trim is '))return text.replace('Source trim is ', 'Kaynak kesim ölçüsü ').replace('Match the trim settings; this version never scales or guesses a new trim region.', 'Kesim ayarlarını eşleştirin; bu sürüm ölçeklemez veya yeni kesim alanı tahmin etmez.');
 return text.replace(/^(\d+) pages · (.+) MB · Single pages$/, '$1 sayfa · $2 MB · Tek sayfalar')
 .replace(/^Uploading (\d+)%$/,'Yükleniyor %$1').replace(/^Preparing your sheets · (\d+)%$/,'Tabakalar hazırlanıyor · %$1')
 .replace('Front + mirrored back','Ön + aynalanmış arka').replace('Front side','Ön yüz').replace('Back side','Arka yüz')
 .replace(/(\d+)-up/g,'$1 sayfa').replace('layout · no artwork preview yet','yerleşim · içerik önizlemesi henüz yok');
}
export function LocaleProvider({children}:{children:React.ReactNode}){
 const [language,setLanguage]=useState<Language>(current);current=language;
 useEffect(()=>{localStorage.setItem('bcz-language',language);document.documentElement.lang=language;document.title=t('PrintReady Imposition Service')},[language]);
 return <Context.Provider value={{language,setLanguage}}>{children}</Context.Provider>;
}
export function LanguagePicker({compact=false}:{compact?:boolean}){const {language,setLanguage}=useLocale();return <label className="language-picker"><span className="sr-only">{language==='tr'?'Dil':'Language'}</span><select aria-label={language==='tr'?'Dil':'Language'} value={language} onChange={e=>setLanguage(e.target.value as Language)}><option value="en">{compact?'EN':'English'}</option><option value="tr">{compact?'TR':'Türkçe'}</option></select></label>}
const tips:Record<string,[string,string]>={
 'Width':['Physical size in millimetres. Book trim must match the source; sheet size must match the loaded paper.','Milimetre cinsinden fiziksel ölçü. Kitap kesimi kaynakla, tabaka boyutu yüklü kağıtla eşleşmelidir.'],
 'Height':['Physical size in millimetres; bleed and printer margins need extra space beyond book trim.','Milimetre cinsinden fiziksel ölçü; taşma ve yazıcı kenar boşlukları için kesim dışında ek alan gerekir.'],
 'Workflow':['Sequential combines cut piles into one book; Multi-Up makes a separate book per cell; Saddle Stitch folds signatures; Duplex Step & Repeat repeats a selected front/back pair.','Sıralı mod kesilen yığınları tek kitapta birleştirir; Çoklu mod her hücrede kitap üretir; Tel dikiş formaları katlar; Çift taraflı tekrar modu seçilen ön/arka sayfa çiftini çoğaltır.'],
 'Grid selection':['Manual rows and columns are enforced exactly. If they do not fit, the job stops with required dimensions.','Elle girilen satır ve sütunlar aynen uygulanır. Sığmazsa gereken ölçüler gösterilir.'],
 'Rows':['Number of page positions from top to bottom in front-sheet view.','Tabakanın ön görünümünde yukarıdan aşağıya sayfa konumu sayısı.'],
 'Columns':['Number of page positions from left to right in front-sheet view.','Tabakanın ön görünümünde soldan sağa sayfa konumu sayısı.'],
 'Page orientation':['Rotate content within cells without scaling. The actual Fiery duplex setting is shown with the layout.','Hücre içeriğini ölçeklemeden döndürür. Gerçek Fiery çevirme ayarı yerleşimle gösterilir.'],
 'Book copies':['Total complete books in the PDF. Multi-Up leaves unused cells blank in a partial last group. Set Fiery quantity to 1.','PDF içindeki toplam tam kitap sayısı. Çoklu mod son gruptaki kullanılmayan hücreleri boş bırakır. Fiery adedini 1 yapın.'],
 'Sheet copies':['Number of physical two-sided sheets included in the PDF. Each sheet contributes a front and a back PDF page.','PDF içindeki fiziksel çift taraflı tabaka sayısı. Her tabaka için bir ön ve bir arka PDF sayfası oluşturulur.'],
 'Sheets per batch':['Maximum stack depth per cutting batch in Sequential mode. Multi-Up keeps each complete book together.','Sıralı modda kesim partisi başına en fazla tabaka derinliği. Çoklu mod her tam kitabı birlikte tutar.'],
 'Pages per signature (0 = whole book)':['0 makes one booklet. Otherwise use a multiple of four; the final signature is padded only to the next multiple of four. No creep correction.','0 tek kitapçık oluşturur. Diğer değerler 4 katı olmalıdır; son forma bir sonraki 4 katına tamamlanır. Kalınlık telafisi yoktur.'],
 'Front source page':['Repeat this source page in every front-side cell. Only the selected front/back pair is used, not the whole book.','Bu kaynak sayfayı tüm ön yüz hücrelerinde tekrarlar. Kitabın tamamını değil, yalnızca seçilen ön/arka çiftini kullanır.'],
 'Back source page':['Repeat this source page behind every front cell, using the selected duplex flip and back alignment offsets.','Bu kaynak sayfayı seçilen çevirme ve arka yüz kaydırmalarıyla her ön hücrenin arkasında tekrarlar.'],
 'Source page to repeat':['One-based source page number. Only this page is repeated, with no back sides.','Kaynakta 1 ile başlayan sayfa numarası. Yalnızca bu sayfa tekrarlanır; arka yüz oluşturulmaz.'],
 'Book binding side':['Controls reading direction for saddle stitch and the inside/outside bleed mapping.','Tel dikişte okuma yönünü ve iç/dış taşma payı eşlemesini belirler.'],
 'Sheet margin':['Clear space at the sheet edge, additional to bleed and the physical reach of marks.','Tabaka kenarındaki boş alan; taşma ve işaretlerin kapladığı alana eklenir.'],
 'Gutter':['Additional separation between the bleed envelopes of neighbouring cells. Saddle stitch requires zero.','Komşu hücrelerin taşma alanları arasına eklenen boşluk. Tel dikişte sıfır olmalıdır.'],
 'Duplex flip':['Long keeps back artwork upright relative to front placement; Short adds 180°. Use the derived Fiery flip instruction when pages or sheets are rotated.','Uzun, arka içeriği ön yerleşime göre dik tutar; Kısa 180° ekler. Döndürülmüş sayfa/tabakalarda hesaplanan Fiery çevirme talimatını kullanın.'],
 'Horizontal':['Back-artwork shift in millimetres: positive moves right in the back PDF view. Centre cross stays fixed.','Arka içerik kaydırması (mm): pozitif değer arka PDF görünümünde sağa kaydırır. Merkez artısı sabittir.'],
 'Vertical':['Back-artwork shift in millimetres: positive moves up in the back PDF view. Centre cross stays fixed.','Arka içerik kaydırması (mm): pozitif değer arka PDF görünümünde yukarı kaydırır. Merkez artısı sabittir.'],
 'Size preset':['Loads book and sheet dimensions; source trim must still match.','Kitap ve tabaka ölçülerini yükler; kaynak kesim ölçüsü yine eşleşmelidir.'],
 'Pages per side':['Choose among grids that fit, or use Automatic. Manual rows/columns stay fixed.','Sığan ızgaralar arasından seçin veya Otomatik kullanın. Elle girilen satır/sütun sabit kalır.'],
 'PDF format':['Ordinary PDF preserves source color. Certified PDF/X conversion is not installed.','Standart PDF kaynak rengini korur. Onaylı PDF/X dönüştürme kurulu değil.'],
 'Paper stock':['White or cream is saved as a job note. Choose matching paper and tray in Fiery; it does not recolor the PDF.','Beyaz veya krem iş notu olarak saklanır. Fiery üzerinde uygun kağıt ve tepsiyi seçin; PDF rengi değişmez.'],
 'Bleed on all edges':['Use the same amount of existing bleed on every edge.','Her kenarda aynı miktarda mevcut taşma payını kullanır.'],
 'Bleed amount':['Select existing artwork beyond trim, in millimetres. The system does not invent missing bleed.','Kesim dışındaki mevcut görseli milimetre cinsinden seçer. Sistem eksik taşma görseli üretmez.'],
};
export function Help({name,text}:{name:string;text?:string}){
 const {language}=useLocale();const [open,setOpen]=useState(false);const id=useId();
 const anchor=useRef<HTMLSpanElement>(null),bubble=useRef<HTMLSpanElement>(null),timer=useRef<ReturnType<typeof setTimeout>|null>(null);
 const [position,setPosition]=useState({left:0,top:0});
 const show=()=>{if(timer.current)clearTimeout(timer.current);setOpen(true);};
 const hide=()=>{if(timer.current)clearTimeout(timer.current);timer.current=setTimeout(()=>setOpen(false),120);};
 useEffect(()=>()=>{if(timer.current)clearTimeout(timer.current);},[]);
 useLayoutEffect(()=>{
  if(!open)return;
  const update=()=>{if(!anchor.current||!bubble.current)return;const a=anchor.current.getBoundingClientRect(),b=bubble.current.getBoundingClientRect();
   setPosition({left:Math.max(8,Math.min(a.left,document.documentElement.clientWidth-b.width-8)),top:a.bottom+b.height+8<window.innerHeight?a.bottom+6:Math.max(8,a.top-b.height-6)});
  };
  update();window.addEventListener('resize',update);window.addEventListener('scroll',update,true);
  return()=>{window.removeEventListener('resize',update);window.removeEventListener('scroll',update,true);};
 },[open,language,name,text]);
 const key=Object.keys(dictionary).find(k=>dictionary[k]===name)||name;
 const explanation=tips[key]?.[language==='tr'?1:0]||t(text||'Adjust this setting for your print layout.');
 return <span ref={anchor} className="help-wrap" onMouseEnter={show} onMouseLeave={hide}><button type="button" className="option-help" aria-label={`${t(name)} — ${language==='tr'?'yardım':'help'}`} aria-expanded={open} aria-describedby={open?id:undefined} onFocus={show} onBlur={hide} onClick={e=>{e.preventDefault();show();}} onKeyDown={e=>{if(e.key==='Escape'){if(timer.current)clearTimeout(timer.current);setOpen(false);}}}>?</button>{open&&createPortal(<span ref={bubble} id={id} role="tooltip" className="option-help-content floating-help" style={position} onMouseEnter={show} onMouseLeave={hide}>{explanation}</span>,anchor.current?.closest('dialog')||document.body)}</span>
}
