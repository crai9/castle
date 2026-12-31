import {$,$$,esc,img,icon,empty,human,stamp,num,bytes,heading,link,toFile,get,api,option,assetLink,set,tag,badge,ctx,main,route,replace,valid,R4} from './common.js';

export async function library(q,serial){
 const items=await api('library?fresh=1');
 if(!valid(serial)) return;
 const groups=[...new Set(items.map(i=>i.category))].sort();
 const live=items.filter(i=>i.category!=='Snapshots').length;
 main.innerHTML=heading('Library',`${live} study pages and comparisons · ${items.length-live} archived snapshots`,
  `<button class="btn" id="rescan">${icon('refresh',16)} Refresh</button>`)+
 `<div class="filters"><label class="filter-field">${icon('search')}<input type="search" value="${esc(q.text)}" placeholder="Search titles and filenames" aria-label="Find a study"></label>
 <select id="category" aria-label="Category">${option('current','All studies')+groups.map(g=>option(g,g,g===q.group)).join('')+option('any','Include snapshots',q.group==='any')}</select>
 <select id="sort" aria-label="Sort">${option('recent','Newest first')+option('name','Title A–Z',q.sort==='name')}</select></div>
 <div class="panel listing" id="pages"></div>`;
 const render=()=>{
   const text=$('input',main).value.trim().toLowerCase(),group=$('#category').value,sort=$('#sort').value;
   const result=items.filter(i=>(group==='current'?i.category!=='Snapshots':group==='any'||i.category===group)&&
   text.split(' ').every(part=>(i.path+' '+i.title+' '+i.category).toLowerCase().includes(part)));
   if(sort==='name')result.sort((a,b)=>a.title.localeCompare(b.title));
   replace({group,sort,...(text?{text}:{})});
   $('#pages').innerHTML=`<div class="row list-title"><h3>${result.length} results</h3><span class="spacer"></span><small>All reviews open here</small></div>`+
     (result.map(i=>`<a class="list-link" href="${esc(toFile(i.path))}">${icon(i.type==='page'?'doc':'compare')}
      <span class="grow"><strong>${esc(i.title)}</strong><small class="clip">${esc(i.path)}</small></span>${tag(i.category)}
      <time>${stamp(i.updated)}</time>${icon('arrow',15)}</a>`).join('')||empty('No matches. Try another category or include snapshots.'));
 };
 $('#rescan').onclick=()=>library(route().q,serial);
 $('input',main).oninput=$('#category').onchange=$('#sort').onchange=render;
 render();
}

export function requestRows(data,compact=false){
 return data.requests.map(r=>`<div class="request">
  <div class="grow">
   <div class="eyebrow">${esc(r.owner)} <i> / </i> ${r.seen?'Viewed':'Needs feedback'}</div>
   <h2>${esc(r.title)}</h2><p>${esc(r.note)}</p>
  </div><div class="row request-actions">${compact?'':`<button class="btn" data-seen="${esc(r.id)}">${r.seen?'Mark unread':'Mark viewed'}</button>`}<a href="${esc(toFile(r.target))}" class="btn ${!r.seen?'primary':''}">Review ${icon('right',16)}</a></div>
 </div>`).join('')||empty('No new requests. Render results are available in the library.');
}

export function workRows(data,compact=false){
 const work=[...data.work].sort((a,b)=>Number(a.state==='done')-Number(b.state==='done'));
 return (compact?work.slice(0,4):work).map(w=>{
   const stale=w.state==='active'&&w.kind!=='claim'&&data.now-w.updated>5400;
   const to=w.target?toFile(w.target):link('activity',{work:w.id});
   const inner=`<div class="row"><span class="signal ${stale?'quiet':esc(w.state)}"><i class="dot"></i></span>
     <div class="grow"><strong>${esc(w.title)}</strong><small>${esc(w.owner)} · ${stamp(w.updated)}</small></div>
     ${stale?tag('Last reported'):w.kind==='claim'?tag('Claimed'):badge(w.state)}</div>`;
   return compact?`<a class="task" href="${esc(to)}">${inner}</a>`:
    `<article class="panel work-item ${route().q.work===w.id?'chosen':''}" id="task-${esc(w.id)}">${inner}
    <p>${esc(w.note)}</p>${w.target?assetLink(w.target,'Open evidence','textlink'):''}</article>`;
 }).join('')||empty('No agents have reported a task.');
}

export function activity(data){
 if(!$('#streams')){
  main.innerHTML=heading('Workstreams','Agent updates, building assignments and completed investigations.')+
    `<section class="work-grid" id="streams"></section><div class="heading small"><h2>Investigation handoffs</h2>
    <a class="btn" href="#decisions">Research decisions ${icon('right',15)}</a></div><div class="panel listing" id="papers"></div>`;
 }
 set($('#streams'),workRows(data));
 set($('#papers'),data.handoffs.map(p=>`<a class="list-link" href="${esc(toFile(p.target))}">${icon('doc')}
   <span class="grow"><strong>${esc(p.title)}</strong><small>${esc(p.owner)}</small></span><time>${stamp(p.updated)}</time>${icon('arrow',16)}</a>`).join('')||empty('No reports yet.'));
}
export function requests(data){
 if(!$('#requests')){
   main.innerHTML=heading('Reviews','Only items explicitly flagged for your feedback appear here.')+`<div id="requests"></div>
    <div class="heading small"><h2>Open feedback</h2><button data-notes class="btn">All notes</button></div><div class="panel listing" id="open-notes"></div>`;
 }
 set($('#requests'),`<div class="panel">${requestRows(data)}</div>`);
 set($('#open-notes'),data.notes.filter(n=>!n.resolved).map(n=>`<a class="list-link" href="${esc(n.route)}">${icon('notes')}<div class="grow"><strong>${esc(n.title)}</strong><small>${esc(n.note)}</small></div><time>${stamp(n.created)}</time></a>`).join('')||empty('No open notes.'));
}
const stat=(label,value,small='')=>`<div><small>${esc(label)}</small><strong>${esc(value)}</strong>${small?`<small>${esc(small)}</small>`:''}</div>`;
export async function storage(data,serial){
 if(!$('#disk-report')){
  main.innerHTML=heading('Local storage','The working models, comparison assets and recovery copies stay on this Mac.',
  assetLink(R4+'retention/index.html','Original inventory','btn'))+
    `<div class="panel stat-grid" id="disk-report"></div><div id="inventory"></div>`;
 }
 const d=data.disk;
 set($('#disk-report'),stat('Free on the Mac',bytes(d.free))+stat('Jobs reserved',bytes(d.reserved))+stat('Reserve for large jobs',bytes(d.reserve))+stat('Warning threshold',bytes(d.warning)));
 const el=$('#inventory'), signature=JSON.stringify(data.outputs);
 if(el.dataset.version===signature)return;
 const [geometry,archive]=await Promise.all(['geometry','archive'].map(k=>data.outputs[k]?api(k):null));
 if(!valid(serial))return;
 el.dataset.version=signature;
 const inv=archive?.inventory;
 el.innerHTML=(geometry?`<div class="heading small"><h2>Incremental geometry</h2>${assetLink('docs/incremental.md','Workflow','textlink')}</div>
 <article class="panel summary"><div class="stat-grid">
 ${stat('Standalone scenes',bytes(geometry.scene_bytes))+stat('Shared changesets',bytes(geometry.delta_bytes))+stat('Linked previews',bytes(geometry.preview_bytes))+stat('Base',geometry.base)}
 </div><p>The base model stays in place. Shared files count once across variants. Full scenes are retained.</p>
 ${geometry.variants.map(v=>`<div class="list-link">${tag(v.name,'amber')}<div class="grow"><strong>${esc(human(v.state))}</strong><small>${num(v.reused)} reused · ${num(v.changed)} changed · ${num(v.removed)} removed from the variant</small>
 ${v.previews.map(path=>assetLink(path,path.split('/').pop(),'textlink')).join(' ')}</div>${assetLink(v.manifest,'Manifest','btn')}</div>`).join('')}</article>`:empty('No incremental geometry report yet.'))+
 (archive?`<div class="heading small"><h2>Historical scenes</h2>${assetLink('docs/scene_archives.md','Recovery guide','textlink')}</div>
 <article class="panel summary"><div class="stat-grid">${stat('Scenes and backups',num(inv.files))+stat('Estimated footprint',inv.estimated_physical_bytes==null?'Unavailable':bytes(inv.estimated_physical_bytes),'APFS shared blocks counted once')+stat('Logical size',bytes(inv.logical_bytes))+stat('Protected files',num(inv.protected))}</div>
 <p>Scanned ${stamp(archive.generated_utc)} · ${inv.referenced} referenced · ${inv.reviewable} available for archive review · ${inv.unclassified} unclassified</p>
 ${archive.archives.map(a=>`<div class="archive-row"><div class="row"><h3>${esc(human(a.name))}</h3>${tag(a.verified?'Verified':'Unverified',a.verified?'ok':'warn')}</div>
 <p>${a.tested_restores} test restores · ${a.originals_present} of ${a.files} originals present</p>
 <div class="bar"><i style="width:${100*a.archive_bytes/a.original_bytes}%"></i></div>
 <div class="row"><small>Archive · ${bytes(a.archive_bytes)}</small><span class="spacer"></span><small>Originals · ${bytes(a.original_bytes)}</small></div>
 <p>${a.estimated_net_bytes>0?'Potential saving after separate approval · '+bytes(a.estimated_net_bytes):'No verified net savings estimate.'} No files are removed by this app.</p>
 <details><summary>Archive checksum</summary><code>${esc(a.manifest_sha256)}</code></details></div>`).join('')}</article>`:empty('Scene inventory has not been generated.'))+
 `<div class="heading small"><h2>Local recovery</h2></div><div class="panel listing">
 ${[['build/archives/CAMERA-RECOVERY.md','Original camera sets'],['build/maintenance/20261229/RESULTS.md','December cleanup and recovery'],['docs/storage.md','Retention rules and disk forecasts']].map(([p,t])=>assetLink(p,t,'list-link')).join('')}</div>`;
}
function value(x) {
 if(!Number.isFinite(x))return '—';
 return x.toLocaleString('en-GB',{maximumFractionDigits:2});
}
export async function scores(q,serial){
 if(!ctx.data.outputs.scoring){main.innerHTML=heading('Visual scores')+empty('No scorecard yet. The results will appear here when the measurement run finishes.');return}
 const data=await get('scoring',q.run?{run:q.run}:{});
 if(!valid(serial))return;
 const groups=['landmark','silhouette','terrain','occlusion'];
 let id=data.views.some(v=>v.id===q.view)?q.view:data.views.find(v=>v.id==='winter')?.id||data.views[0].id;
 main.innerHTML=heading('Visual scores',`${data.references} reference sources · ${data.views.length} views · measured ${stamp(data.generated_at)}`,
 `<div class="controls"><select id="score-run" aria-label="Scorecard">${option('','Full study')+Object.keys(ctx.data.score_runs||{}).map(k=>option(k,k,k===q.run)).join('')}</select>${assetLink('docs/visual_scoring.md','Method','btn')}</div>`)+
 `<div class="score-layout"><select id="mobile-view" aria-label="Scored view">${data.views.map(v=>option(v.id,v.name+' · '+human(v.camera),v.id===id)).join('')}</select><aside class="panel" id="viewlist"></aside><div class="panel score-details">
 <div id="score-view"></div>
 <div class="controls"><select aria-label="Score category" id="metric-filter">${option('all','All categories')+groups.map(k=>option(k,human(k),q.category===k)).join('')}</select>
 <select aria-label="Evidence" id="evidence-filter">${option('all','All evidence')+['annotation','proxy','control'].map(k=>option(k,human(k),q.evidence===k)).join('')}</select></div>
 <div id="score-grid"></div><div id="score-info"></div></div></div>`;
 function show(){
   const current=data.views.find(v=>v.id===id), cat=$('#metric-filter').value, evidence=$('#evidence-filter').value;
   replace({view:id,category:cat,evidence,...(q.run?{run:q.run}:{})});
   const metrics=current.metrics.filter(m=>(cat==='all'||m.category===cat)&&(evidence==='all'||m.evidence===evidence));
   $('#viewlist').innerHTML=data.views.map(v=>`<button class="view-pick ${v.id===id?'chosen':''}" data-view="${esc(v.id)}"><span class="grow">${esc(v.name)}<small>${esc(human(v.camera))}</small></span>${v.metrics.length}</button>`).join('');
   for(const b of $$('[data-view]',$('#viewlist')))b.onclick=()=>{id=b.dataset.view;show()};
   $('#mobile-view').value=id;
   $('#mobile-view').onchange=e=>{id=e.target.value;show()};
   const btn=$('.view-pick.chosen'), panel=$('#viewlist');
   if(btn.offsetTop<panel.scrollTop||btn.offsetTop+btn.offsetHeight>panel.scrollTop+panel.clientHeight)panel.scrollTop=btn.offsetTop-panel.clientHeight/2;
   const rhs=['Z2','Z'].find(k=>data.candidates.includes(k))||'Q';
   $('#score-view').innerHTML=`<div class="row"><div class="grow"><h2>${esc(current.name)}</h2>
    <small>${esc(human(current.camera))} · ${current.size?.join(' × ')||''} native pixels</small></div>
    <a class="btn" href="${esc(link('compare',{view:id,model:rhs,show:'solid'}))}">Compare ${icon('right',16)}</a></div>
    <p>Lower errors are better. Expand a measurement to check sample counts and the source of the evidence. Green indicates less error than Q on matching samples, orange more. A dash means the result is unavailable.</p>`;
   const header=`<div class="score-row head"><strong>Measurement</strong>${data.candidates.map(k=>`<span>${esc(k)}</span>`).join('')}</div>`;
   $('#score-grid').style.setProperty('--n',data.candidates.length);
   $('#score-grid').innerHTML=metrics.length?header+metrics.map(m=>{
     const vals=data.candidates.map(k=>m.values[k]);
     return `<details><summary class="score-row"><div class="grow"><strong>${esc(m.label)} · ${esc(m.unit)}</strong><small>${esc(human(m.category))} / ${esc(m.evidence)}</small></div>
      ${vals.map((x,i)=>{
        const delta=m.delta?.[data.candidates[i]],same=Number.isFinite(delta);
        return `<span class="${same&&delta<0?'better':same&&delta>0?'worse':''}" title="${esc(data.candidates[i])}${same?' · '+value(delta)+' vs '+esc(data.baseline):' · no paired delta'}">${value(x)}</span>`;
      }).join('')}</summary>
      <div class="metric-note"><p>${esc(m.note)}</p>${data.candidates.map(k=>{
       const worst=m.worst?.[k], delta=m.delta?.[k];
       const target=link('compare',{view:id,model:k,show:'solid',mode:'wipe'});
       const detail=worst&&Number.isFinite(worst.x)&&Number.isFinite(worst.y)&&current.source?
        `<a href="${esc(link('photo',{file:current.source,x:worst.x,y:worst.y}))}">Inspect location · ${esc(worst.label||'source point')} (${value(worst.x)}, ${value(worst.y)})</a>`:'';
       return `<p>${['Q','J','Z','Z2'].includes(k)?`<a href="${esc(target)}">${esc(k)} ↗</a>`:esc(k)} · ${value(m.counts?.[k])}${Number.isFinite(m.expected)?' / '+value(m.expected):''} samples ${Number.isFinite(delta)&&k!==data.baseline?' · '+(delta>0?'+':'')+value(delta)+' '+esc(m.unit)+' vs '+esc(data.baseline):''} ${detail}</p>`;
      }).join('')}</div></details>`;
   }).join(''):empty('No measurements for this filter and view.');
   $('#score-info').innerHTML=[...(current.notes||[]),...(data.notes||[])].map(t=>`<p>${esc(t)}</p>`).join('');
 }
 $('#score-run').onchange=e=>{location.hash=link('scores',{...route().q,run:e.target.value})};
 $('#metric-filter').onchange=$('#evidence-filter').onchange=show;
 show();
}
