export const $ = (selector, parent = document) => parent.querySelector(selector);
export const $$ = (selector, parent = document) => [...parent.querySelectorAll(selector)];
export const main = $('#main');
export const MEDIA = $('meta[name=media-origin]').content;
export const R4 = 'build/lake/recon4/';
export const OLD = 'build/lake/recon3/index.html';
export const pages = {compare: R4+'compare.html', atlas: R4+'index.html', review: R4+'review.html', directory: R4+'directory.html', decisions: R4+'decisions/index.html'};
export const titles = {overview:'Overview', requests:'Reviews', review:'Review', compare:'Compare', atlas:'Building atlas', directory:'Building directory', decisions:'Research decisions', scores:'Visual scores', renders:'Render queue', activity:'Workstreams', library:'Library', storage:'Storage', page:'Library', board:'Frame comparison', document:'Evidence', photo:'Image'};
export const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'}[c]));
export const img = path => (/\.(png|webp|avif|gif|jpe?g)$/i.test(path)?'/image/':MEDIA+'/file/')+path.split('/').map(encodeURIComponent).join('/');
export const num = n => Number(n).toLocaleString('en-GB');
export const bytes = n => n >= 1e9 ? (n / 1e9).toFixed(2)+' GB' : n >= 1e6 ? (n / 1e6).toFixed(1)+' MB' : n >= 1e3 ? (n/1e3).toFixed(1)+' KB' : num(n)+' B';
export const stamp = value => value ? new Date(typeof value === 'string' ? value : value*1000).toLocaleString('en-GB',{day:'numeric', month:'short',hour:'2-digit', minute:'2-digit'}) : '—';
export const elapsed = s => s>=3600 ? Math.floor(s/3600)+'h '+Math.floor(s/60)%60+'m' : s>=60 ? Math.floor(s/60)+'m '+Math.floor(s%60)+'s' : Math.max(0,Math.floor(s))+'s';
export const ago = t => {const s=Date.now()/1000-t;return s<60?'Just now':s<3600?Math.floor(s/60)+' min ago':s<86400?Math.floor(s/3600)+' hr ago':stamp(t)};
export const human = s => String(s||'').replace(/^r(\d+)_/i,'R$1 · ').replace(/_/g,' ').replace(/([a-z])([A-Z])/g,'$1 $2').replace(/(?:^|· )\w/g, s=>s.toUpperCase());
const paths = {
 overview:'M3 3h7v8H3zM14 3h7v5h-7zM3 15h7v6H3zM14 12h7v9h-7z',
 compare:'M12 2v20M9 5H4a1 1 0 0 0-1 1v12a1 1 0 0 0 1 1h5M15 5h5a1 1 0 0 1 1 1v12a1 1 0 0 1-1 1h-5M8 10l-2 2 2 2M16 10l2 2-2 2',
 atlas:'M3 5l6-2 6 3 6-2v15l-6 2-6-3-6 2zM9 3v15M15 6v15',
 requests:'M8 4H5a2 2 0 0 0-2 2v14h16V6a2 2 0 0 0-2-2h-2M8 2h7v5H8zM7 13l3 3 5-5',
 scores:'M4 20h16M5 16v-4m7 4V5m7 11V9',
 renders:'M4 5h16v12H4zM8 21h8M12 17v4m-2-13 5 3-5 3z',
 chip:'M5 5h14v14H5zM9 9h6v6H9zM9 2v3m6-3v3M9 19v3m6-3v3M2 9h3m-3 6h3m14-6h3m-3 6h3',
 mac:'M5 4h14v12H5zM2 19h20',
 activity:'M2 12h5l3-8 4 16 3-8h5',
 library:'M4 3v18M9 3v18M13 5l4-1 4 15-4 1z',
 storage:'M3 14l3-10h12l3 10M3 14h18v6H3zM6 17h1m3 0h1',
 notes:'M4 4h16a1 1 0 0 1 1 1v12H9l-6 4V5a1 1 0 0 1 1-1zM8 9h8m-8 4h5',
 search:'M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0M15 15l6 6',
 panel:'M3 4h18v16H3zM9 4v16',
 expand:'M4 9V4h5m6 0h5v5m0 6v5h-5M9 20H4v-5',
 exit:'M9 4v5H4m11-5v5h5m0 6h-5v5m-6 0v-5H4',
 right:'M5 12h14m-6-6 6 6-6 6', up:'M12 19V5m-6 6 6-6 6 6',
 arrow:'M9 5l7 7-7 7', previous:'M15 5l-7 7 7 7', swap:'M3 8h17l-4-4M21 16H4l4 4',
 close:'M6 6l12 12M18 6 6 18',check:'M4 12l5 5L20 6',
 flag:'M5 21V4m0 0c4-5 10 5 15 0v10c-5 5-11-5-15 0',
 folder:'M3 6h6l2 2h10v12H3z',doc:'M5 3h9l5 5v13H5zM14 3v6h5M9 13h6m-6 4h4',
 split:'M9 7l-5 5 5 5m6-10 5 5-5 5', camera:'M4 7h4l2-3h4l2 3h4a2 2 0 0 1 2 2v10H2V9a2 2 0 0 1 2-2M16 13a4 4 0 1 1-8 0 4 4 0 1 1 8 0',
 link:'M10 8l3-3a4 4 0 0 1 6 6l-3 3M8 10l-3 3a4 4 0 0 0 6 6l3-3M8 16l8-8',
 plus:'M5 12h14M12 5v14',minus:'M5 12h14',
 clock:'M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0M12 7v5l3 2',
 refresh:'M20 6v5h-5M4 18v-5h5M5 9a8 8 0 0 1 15 2M4 13a8 8 0 0 0 15 2',
 work:'M12 3l8 4-8 4-8-4zM4 12l8 4 8-4M4 17l8 4 8-4',
};
export const icon = (name, size=18) => `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.65" aria-hidden="true"><path d="${paths[name]||paths.doc}"/></svg>`;
export function link(page, query={}) {
 const s=new URLSearchParams(query).toString();
 return '#'+page+(s?'?'+s:'');
}
export function route(){
 const [name,query] = location.hash.slice(1).split(/\?(.*)/s);
 return {name:Object.hasOwn(titles,name)?name:'overview',q:Object.fromEntries(new URLSearchParams(query))};
}
export function toFile(target){
 const [path,hash='']=target.split(/#(.*)/s);
 const special=Object.keys(pages).find(key=>pages[key]===path);
 if(special)return '#'+special+(hash?'?'+hash:'');
 if(path==='build/render-farm/index.html')return '#renders';
 const name=path.endsWith('.review.json')?'board':path.endsWith('.html')?'page':/\.(png|webp|avif|jpe?g|gif)$/i.test(path)?'photo':'document';
 return link(name,{file:path,...(hash?{at:hash}:{})});
}
export const assetLink = (file,label,kind='') => `<a class="${kind}" href="${esc(toFile(file))}">${esc(label)}</a>`;
export const heading = (title,sub='',extra='')=>`<div class="heading"><div><h1>${esc(title)}</h1>${sub?`<p>${esc(sub)}</p>`:''}</div>${extra}</div>`;
export const empty = s=>`<div class="empty">${esc(s)}</div>`;
export const tag = (label,style='') => `<span class="tag ${esc(style)}">${esc(label)}</span>`;
export const option = (v,name,selected=false)=>`<option value="${esc(v)}" ${selected?'selected':''}>${esc(name)}</option>`;
export function set(node,html){
 if(node && node._last!==html){node.innerHTML=html;node._last=html}
}
export async function api(name,opts={}){
 const r=await fetch('/api/'+name,{cache:'no-store',signal:AbortSignal.timeout(15000),...opts});
 if(!r.ok)throw new Error((await r.text()).slice(0,150)||'No result');
 return r.json();
}
export const get=(name,query)=>api(name+'?'+new URLSearchParams(query));
export const post=message=>api('feedback',{method:'POST',headers:{'Content-Type':'application/json','X-Castle-Studio':'1'},body:JSON.stringify(message)});
let toastTimer;
export function toast(message){
 const el=$('#toast'); el.textContent=message;el.hidden=false;
 clearTimeout(toastTimer); toastTimer=setTimeout(()=>el.hidden=true,3300);
}
export function replace(query){
 history.replaceState(null,'',link(route().name,query));
}
export const styleNames={cycles:'Cycles',solid:'Massing',grey:'Greybox',canopy:'Canopy'};
export const stateText={active:'In progress',ready:'Ready',done:'Complete',queued:'Queued',waiting:'Waiting',blocked:'Blocked',cancelled:'Cancelled',failed:'Failed',held:'Held',sending:'In progress',retrieving:'Retrieving',local:'Local render'};
export const badge = key=>tag(stateText[key]||key, ['failed','blocked','held'].includes(key)?'warn':['active','local','sending','done','ready'].includes(key)?'ok':'');
export const ctx={data:null,views:[],serial:0};
export const valid=serial=>serial===ctx.serial;
export const refresh=()=>window.dispatchEvent(new Event('studio:refresh'));

