import {$,$$,esc,img,icon,empty,human,stamp,num,bytes,heading,link,toFile,get,api,post,option,assetLink,set,tag,badge,ctx,main,route,replace,valid,R4,MEDIA,pages,titles,toast,styleNames} from './common.js';
import {renderQueue,updateQueue,board,jobName,preferred,gpuCards,wipe,bindWipe} from './render.js';
import {library,activity,requests,requestRows,workRows,storage,scores} from './inspect.js';

const nav=[['Studio',['overview','requests','compare','atlas','scores']],['Operations',['renders','activity','storage']],['Browse',['library','decisions']]];
const shell=$('#shell'),search=$('#search'),notes=$('#feedback');
let currentPage='',busy=false, refreshAgain=false, scoreTime;
const pulse=$('#pulse');
const navOf=key=>({review:'requests',page:'library',directory:'atlas',document:'library',photo:'library',board:'compare'})[key]||key;
const navIcon=key=>({activity:'activity',decisions:'folder'})[key]||key;
const reviewTarget=r=>toFile(r.target)===location.hash||(!r.target.includes('#')&&toFile(r.target)==='#'+route().name);
const scoreVersion=d=>JSON.stringify([d.outputs.scoring,d.score_runs]);
function chrome(){
 const {name}=route(), d=ctx.data, disk=d.disk;
 const count={requests:d.requests.filter(r=>!r.seen).length,renders:d.jobs.filter(j=>!j.stale&&['waiting','queued','sending','retrieving','local'].includes(j.state)).length,
    activity:d.work.filter(w=>w.state==='active'&&d.now-w.updated<5400).length};
 set($('#navigation'),nav.map(([title,ids])=>`<div class="nav-group"><div class="section-label">${title}</div>${ids.map(k=>`<a class="nav-link" href="#${k}" ${k===navOf(name)?'aria-current="page"':''} title="${titles[k]}">${icon(navIcon(k),18)}<span>${titles[k]}</span>${count[k]?`<b>${count[k]}</b>`:''}</a>`).join('')}</div>`).join(''));
 set($('#side-bottom'),`<a href="#storage" class="disk"><div class="row">${icon('storage',16)} Local disk</div>
 <div class="bar ${disk.free-disk.reserved<disk.warning?'low':''}"><i style="width:${100*(1-disk.free/disk.total)}%"></i></div>
 <small>${bytes(disk.free)} free</small></a>`);
 const n=d.notes.filter(x=>!x.resolved).length;
 set($('#notes'),icon('notes',16)+'<span>Feedback</span>'+(n?`<b>${n}</b>`:''));
 $('#crumb').textContent=titles[name];
 document.title=titles[name]+' · Castle Studio';
 $('#focus').hidden=!['atlas','compare','page','review','photo','board','directory','decisions','document'].includes(name);
}
function sidebar(open){
 if(matchMedia('(max-width: 960px)').matches){
  shell.classList.toggle('menu',open);$('#scrim').hidden=!open;
 }else{
  shell.classList.toggle('collapsed',!open);
  localStorage.setItem('castle-rail',open?'full':'mini');
 }
}
function focus(toggle){
 shell.classList.toggle('focus',toggle);
 $('#focus').innerHTML=icon(toggle?'exit':'expand');
}
$('#focus').onclick=()=>focus(!shell.classList.contains('focus'));
$('#collapse').innerHTML=icon('panel',17);
$('#collapse').onclick=()=>sidebar(matchMedia('(max-width: 960px)').matches?!shell.classList.contains('menu'):shell.classList.contains('collapsed'));
$('#scrim').onclick=()=>sidebar(false);
$('#find').innerHTML=icon('search',15)+'<span>Search</span><kbd>⌘ K</kbd>';
$('#find').onclick=find;
$('#notes').onclick=feedback;
$('#live').onclick=()=>{
 if(!ctx.data)return;
 pulse.innerHTML=`<div class="box-title"><h2>Render queue</h2><span class="spacer"></span><a class="textlink" href="#renders">All jobs ${icon('arrow',14)}</a>
 <button class="icon close" aria-label="Close status">${icon('close')}</button></div>
 <div id="pulse-devices"></div><div class="box-title"><h2>Workstreams</h2><span class="spacer"></span>
 <a class="textlink" href="#activity">All updates ${icon('arrow',14)}</a></div>
 <div id="pulse-work"></div><small id="pulse-time"></small>`;
 $('.close',pulse).onclick=()=>pulse.close();
 pulse.showModal();
 updatePulse(ctx.data);
};
function updatePulse(d){
 const busy=d.devices.filter(g=>g.active||g.busy);
 set($('#live'),'<i class="dot"></i>'+(busy.length?busy.length+' GPU'+(busy.length>1?'s':'')+' busy':'Live'));
 $('#live').title='Show GPU and team status · refreshed at '+new Date(d.now*1000).toLocaleTimeString();
 if(!pulse.open)return;
 set($('#pulse-devices'),gpuCards(d));set($('#pulse-work'),workRows(d,true));
 $('#pulse-time').textContent='Local records · '+new Date(d.now*1000).toLocaleTimeString();
}
if(localStorage.getItem('castle-rail')==='mini')shell.classList.add('collapsed');
document.addEventListener('click',e=>{
 if(e.target.closest('[data-notes]'))feedback();
 const seen=e.target.closest('[data-seen]');
 if(seen){
   const record=ctx.data.requests.find(r=>r.id===seen.dataset.seen);
   if(!record)return;
   post({action:'seen',id:record.id,seen:!record.seen}).then(()=>{
     toast(record.seen?'Returned to reviews':'Marked viewed. Approval is separate.');refresh();
   }).catch(e=>toast(e.message));
 }
 if(e.target.closest('a[href^="#"]')) {search.close();notes.close();pulse.close();shell.classList.remove('menu');$('#scrim').hidden=true}
});
function fullLink(v,key,style) {return link('compare',{view:v.id,model:key,show:style,left:'ref',mode:'wipe'});}
let selectedView=localStorage.getItem('castle-home-view')||'wide';
let selectedModel=localStorage.getItem('castle-home-model-z2')||'Z2';
function defaultModel(v){
 return ['Z2','Z','Q','J'].find(key=>v.models[key]?.cycles||v.models[key]?.solid);
}
function featured(){
 const mount=$('#featured');if(!mount)return;
 const v=ctx.views.find(f=>f.id===selectedView)||ctx.views[0];
 if(!v){
   mount.innerHTML=empty('No current comparison set. Open the library to review earlier studies.');
   return;
 }
 const model=v.models[selectedModel]||{},style=model.cycles?'cycles':'solid';
 if(!model[style]){selectedModel=defaultModel(v);if(!selectedModel){mount.innerHTML=empty('Model unavailable');return}return featured()}
 const deep=fullLink(v,selectedModel,style);
 const idx=ctx.views.indexOf(v);
 mount.innerHTML=`<div class="box-title hero-title"><div class="grow"><h2>${esc(v.title)}</h2>
 <small>${esc(v.camera)} · ${v.lens.toFixed(2)} mm · ${v.size.join(' × ')} source</small></div>
 <select id="variant" aria-label="Preview model">${Object.keys(v.models).filter(k=>Object.keys(v.models[k]).length).map(k=>option(k,'Model '+k,k===selectedModel)).join('')}</select>
 <a class="icon" href="${esc(deep)}" title="Inspect this comparison" aria-label="Inspect this comparison">${icon('expand',17)}</a>
 </div>
 <div class="hero-image">${wipe({label:v.preview===v.thumb&&v.ref!==v.thumb?'Reference preview':'Reference',path:v.preview||v.thumb},{label:selectedModel+' · '+styleNames[style],path:model[style]},49)}</div>
 <div class="film"><button class="icon" data-step="-1" aria-label="Previous view">${icon('previous',17)}</button>
 <div class="thumbs">${ctx.views.map((f,i)=>`<button class="thumb" title="${esc(f.title)}" aria-label="${esc(f.title)}" aria-pressed="${i===idx}" data-index="${i}"><img alt="" src="${esc(img(f.thumb))}"></button>`).join('')}</div>
 <button class="icon" data-step="1" aria-label="Next view">${icon('arrow',17)}</button></div>
 <div class="row hero-footer"><span class="faint">${String(idx+1).padStart(2,'0')} / ${ctx.views.length} views</span>
 <span class="spacer"></span><a href="${esc(link('atlas',{model:selectedModel,view:v.id}))}">${icon('atlas',16)} Identify buildings</a>
 <a href="${esc(deep)}" class="textlink">Open comparison ${icon('right',15)}</a></div>`;
 bindWipe(mount);
 const rail=$('.thumbs',mount), chosen=$('[aria-pressed="true"]',rail);
 rail.scrollLeft=chosen.offsetLeft-rail.offsetLeft+chosen.offsetWidth/2-rail.clientWidth/2;
 const pick=i=>{selectedView=ctx.views[(i+ctx.views.length)%ctx.views.length].id;localStorage.setItem('castle-home-view',selectedView);featured()};
 for(const button of $$('[data-index]',rail))button.onclick=()=>pick(Number(button.dataset.index));
 for(const button of $$('[data-step]',mount))button.onclick=()=>pick(idx+Number(button.dataset.step));
 $('#variant').onchange=e=>{selectedModel=e.target.value;localStorage.setItem('castle-home-model-z2',selectedModel);featured()};
}
function overview(d){
 if(!$('#featured')){
   main.innerHTML=`<div class="dashboard-heading"><div><div class="eyebrow">Lake reconstruction</div><h1>Review desk</h1></div><div class="row" id="summary"></div></div>
   <div class="overview-grid">
    <div class="column"><section class="panel" id="featured"></section>
    <section id="priority"></section></div>
    <div class="column"><section class="panel" id="gpu-block"><a href="#renders" class="box-title"><h2>Render queue</h2><span class="spacer"></span><small id="pending"></small>${icon('arrow',15)}</a>
     <div id="gpu-summary"></div></section>
    <section class="panel"><a href="#activity" class="box-title"><h2>Workstreams</h2><span class="spacer"></span><small id="activity-summary"></small>${icon('arrow',15)}</a>
     <div id="team-summary"></div></section></div>
   </div>
   <section class="panel recent"><div class="box-title"><h2>Latest results</h2><span class="spacer"></span><a href="#renders" class="textlink">All jobs ${icon('right',14)}</a></div><div id="recent"></div></section>`;
   featured();
 }
 const waiting=d.requests.filter(r=>!r.seen);
 const active=d.work.filter(w=>w.state==='active'&&d.now-w.updated<5400).length;
 const queue=d.jobs.filter(j=>!j.stale&&['local','queued','waiting','sending','retrieving'].includes(j.state)).length;
 const issues=d.jobs.filter(j=>['held','failed'].includes(j.state)||j.stale).length;
 set($('#summary'),`${issues?`<a href="#renders" class="tag warn">${issues} job alerts</a>`:''}<a class="btn" href="#scores">${icon('scores',16)} Visual scores</a><a class="btn primary" href="${esc(waiting.length===1?toFile(waiting[0].target):'#requests')}">${waiting.length?waiting.length+' to review':'Reviews'} ${icon('right',16)}</a>`);
 set($('#priority'), `<div class="panel attention">${requestRows({...d,requests:waiting.length?waiting.slice(0,2):d.requests.slice(0,1)},true)}</div>`);
 set($('#pending'),queue?queue+' pending':'No jobs waiting');
 set($('#gpu-summary'),gpuCards(d));
 set($('#activity-summary'),active?active+' active':'Recent');
 set($('#team-summary'),workRows(d,true));
 set($('#recent'),d.jobs.filter(j=>j.state==='done').slice(0,4).map(j=>`<a class="list-link" href="${link('renders',{job:j.id})}"><span class="signal done"><i class="dot"></i></span><span class="grow clip">${esc(jobName(j))}</span><small>${j.gpu==='rtx'?'RTX 4080':'Metal'} · ${j.frames} frames</small><time>${stamp(j.updated)}</time>${icon('arrow',15)}</a>`).join('')||empty('No finished results.'));
}
function legacy(name,q){
 const path=pages[name]||q.file;
 if(!path||!path.endsWith('.html'))throw Error('Page unavailable');
 const target=img(path)+(pages[name]?'#'+new URLSearchParams(q):(q.at?'#'+q.at:''));
 const req=ctx.data.requests.find(reviewTarget);
 main.classList.add('viewer');
 main.innerHTML=`<div class="viewer-tools">${req?`<span class="grow clip">${esc(req.title)}</span>${name==='review'?assetLink(R4+'HANDOFF.md','Study notes','textlink'):''}<button class="btn" id="seen">${icon('check',15)} ${req.seen?'Mark unread':'Mark viewed'}</button>`:''}
 ${name==='page'?`<a class="textlink" href="#library">${icon('previous',14)} Library</a><span class="clip">${esc(path)}</span>`:''}</div>
 <iframe id="workspace" title="${esc(titles[name])}" sandbox="allow-scripts allow-same-origin" allow="clipboard-write" src="${esc(target)}"></iframe>`;
 if(req){
  $('#seen').onclick=async()=>{
   try{
    await post({action:'seen',id:req.id,seen:!req.seen});
    req.seen=!req.seen;
    $('#seen').innerHTML=icon('check',15)+(req.seen?'Mark unread':'Mark viewed');
    toast(req.seen?'Marked viewed. Approval is separate.':'Returned to reviews');refresh();
   }catch(e){toast(e.message)}
  };
 }
}
window.addEventListener('message',e=>{
 const frame=$('#workspace');
 if(e.origin!==MEDIA||!frame||e.source!==frame.contentWindow||typeof e.data?.url!=='string')return;
 let url;
 try{url=new URL(e.data.url)}catch{return}
 if(url.origin!==MEDIA||!url.pathname.startsWith('/file/'))return;
 let path;
 try{path=decodeURIComponent(url.pathname.slice(6))}catch{return}
 if(e.data.castle==='copied'){toast('Studio link copied');return}
 if(e.data.castle==='copy-error'){toast('Copy the address from the browser instead.');return}
 const dest=toFile(path+url.hash);
 if(e.data.castle==='follow'){location.hash=dest;return}
 if(e.data.castle==='find'){find();return}
 if(['position','ready'].includes(e.data.castle)&&path===(pages[route().name]||route().q.file)){
   history.replaceState(null,'',dest);
   sessionStorage.setItem('castle-last-z2-'+route().name,dest);
 }
});
function renderPhoto(q){
 const x=Number(q.x),y=Number(q.y),mark=Number.isFinite(x)&&Number.isFinite(y);
 main.innerHTML=`<div class="box-title"><button id="back" class="btn">${icon('previous')} Back</button><h2 class="clip">${esc(q.file.split('/').pop())}</h2>
 <span class="spacer"></span><button class="btn" id="zoom">Actual size</button></div>
 <div id="photo-area"><div id="photo-inner"><img id="photo" alt="Study image" src="${esc(img(q.file))}"><i id="point" hidden></i></div></div>`;
 $('#back').onclick=()=>history.back();
 const photo=$('#photo');
 photo.onload=()=>{
   if(mark){const el=$('#point');el.hidden=false;el.style.left=x/photo.naturalWidth*100+'%';el.style.top=y/photo.naturalHeight*100+'%'}
 };
 $('#zoom').onclick=e=>{
   const natural=$('#photo-inner').classList.toggle('natural');
   e.target.textContent=natural?'Fit image':'Actual size';
   if(natural&&mark)$('#point').scrollIntoView({block:'center',inline:'center'});
 };
}
function markdown(txt,file){
 const source=new URL(img(file));
 const single=s=>s.split(/(\[[^\]\n]+\]\([^)]+\)|\*\*[^*]+\*\*|`[^`]+`)/g).map(chunk=>{
   if(chunk.startsWith('**'))return '<strong>'+esc(chunk.slice(2,-2))+'</strong>';
   if(chunk.startsWith('`'))return '<code>'+esc(chunk.slice(1,-1))+'</code>';
   const m=chunk.match(/^\[([^\]]+)\]\(([^)]+)\)$/);
   if(m){
    try{
     const u=new URL(m[2],source);
     if(u.origin===MEDIA&&u.pathname.startsWith('/file/'))return assetLink(decodeURIComponent(u.pathname.slice(6))+u.hash,m[1],'textlink');
     if(u.origin===location.origin&&u.pathname==='/'&&u.hash)return `<a class="textlink" href="${esc(u.hash)}">${esc(m[1])}</a>`;
    }catch{return esc(chunk)}
   }
   return esc(chunk);
 }).join('');
 const prose=piece=>{
   const lines=piece.split('\n'),html=[];
   const row=(s,tag)=>'<tr>'+s.trim().slice(1,-1).split('|').map(t=>'<'+tag+'>'+single(t.trim())+'</'+tag+'>').join('')+'</tr>';
   for(let i=0;i<lines.length;i++){
     const line=lines[i].trim();
     if(!line)continue;
     if(/^\|.*\|$/.test(line)&&/^\|[\s:|-]+\|$/.test(lines[i+1]?.trim()||'')){
       html.push('<div class="grid-wrap"><table><thead>',row(line,'th'),'</thead><tbody>');i++;
       while(/^\|.*\|$/.test(lines[i+1]?.trim()||''))html.push(row(lines[++i],'td'));
       html.push('</tbody></table></div>');continue;
     }
     const h=line.match(/^(#{1,5})\s+(.+)/);
     if(h){
       const level=Math.min(4,h[1].length+1);
       const id=h[2].toLowerCase().replace(/[^\p{L}\p{N}_ -]/gu,'').replaceAll(' ','-');
       html.push(`<h${level} id="doc-${esc(id)}">${single(h[2])}</h${level}>`);continue;
     }
     html.push('<p>'+single(line)+'</p>');
   }
   return html.join('');
 };
 return txt.split(/```[^\n]*\n([\s\S]*?)```/).map((piece,i)=>i%2?'<pre>'+esc(piece)+'</pre>':prose(piece)).join('');
}
async function doc(q,serial){
 const info=await get('document',{file:q.file});if(!valid(serial))return;
 const pdf=info.name.endsWith('.pdf');
 main.innerHTML=`<div class="box-title"><button id="back" class="btn">${icon('previous')} Back</button><strong class="clip">${esc(info.name)}</strong><small>${bytes(info.bytes)}</small>
 <span class="spacer"></span>${info.preview?assetLink(info.preview,'Image preview','btn'):''}<button class="btn" id="copy">${icon('link',15)} Copy path</button></div>`+
 (pdf?`<iframe class="print" title="PDF" src="${esc(img(q.file))}"></iframe>`:
   info.text==null?`<article class="panel file-preview">${icon('work',38)}<h2>${esc(info.name)}</h2><pre>${esc(info.absolute)}</pre><p>Use this original path in Blender to keep relative camera and model links intact.</p></article>`:
    `<article class="panel paper">${info.name.endsWith('.md')?markdown(info.text,q.file):'<pre>'+esc(info.text)+'</pre>'}${info.truncated?'<p>Showing the first 500 KB.</p>':''}</article>`);
 $('#back').onclick=()=>history.back();
 if(q.at)document.getElementById('doc-'+q.at)?.scrollIntoView();
 $('#copy').onclick=async()=>{await navigator.clipboard.writeText(info.absolute);toast('Local path copied')};
}

async function draw(){
 if(!ctx.data)return;
 const serial=++ctx.serial;
 const {name,q}=route();
 if(!Object.keys(q).length&&['compare','atlas'].includes(name)){
    const last=sessionStorage.getItem('castle-last-z2-'+name);
    if(last?.startsWith('#'+name+'?')){history.replaceState(null,'',last);Object.assign(q,route().q)}
    else q.model='Z2';
 }
 if(name!==currentPage)focus(false);
 currentPage=name;
 main.className='screen-'+name;
 main.scrollTop=0;
 main.innerHTML='';
 shell.classList.remove('menu');$('#scrim').hidden=true;
 chrome();
 try{
   if(name==='overview')overview(ctx.data);
   else if(pages[name]||name==='page')legacy(name,q);
   else if(name==='renders'){renderQueue();await updateQueue(serial)}
   else if(name==='activity')activity(ctx.data);
   else if(name==='requests')requests(ctx.data);
   else if(name==='library')await library(q,serial);
   else if(name==='board')await board(q,serial);
   else if(name==='document')await doc(q,serial);
   else if(name==='storage')await storage(ctx.data,serial);
   else if(name==='photo')renderPhoto(q);
   else if(name==='scores'){scoreTime=scoreVersion(ctx.data);await scores(q,serial)}
 }catch(e){if(valid(serial))main.innerHTML=empty(e.message)+'<a class="btn" href="#library">Return to library</a>'}
}
async function refresh(){
 if(busy){refreshAgain=true;return}
 busy=true;
 try{
  const initial=!ctx.data;
  const d=await api('state');
  const changed=initial||ctx.data.version!==d.version||(!ctx.views.length&&d.study);
  if(changed){
     ctx.views=await api('views').catch(()=>[]);
  }
  ctx.data=d;
  $('#offline').hidden=true;
  updatePulse(d);
  if(initial||route().name!==currentPage)await draw();
  else {
   chrome();
   if(currentPage==='overview'){overview(d);if(changed)featured()}
   if(currentPage==='renders')await updateQueue(ctx.serial);
   if(currentPage==='activity')activity(d);
   if(currentPage==='requests')requests(d);
   if(currentPage==='storage')await storage(d,ctx.serial);
   if(currentPage==='scores'&&scoreTime!==scoreVersion(d))await draw();
  }
 }catch(e){
  $('#offline').hidden=false;
  $('#offline').textContent='Could not refresh the local workspace. Retrying… '+e.message;
  set($('#live'),'<i class="dot off"></i>Offline');
 }finally{
  busy=false;
  if(refreshAgain){refreshAgain=false;refresh()}
 }
}
let pendingSearch=0;
async function find(){
 if(search.open)return;
 const serial=++pendingSearch;
 search.innerHTML=`<div class="row search-box">${icon('search',20)}<input aria-label="Search everything" type="search" placeholder="Search buildings, views, studies or jobs…"><button class="icon close" aria-label="Close search">${icon('close')}</button></div>
 <div id="results"></div><div class="search-foot">↑ ↓ Navigate &nbsp; · &nbsp; Return to open &nbsp; · &nbsp; Esc to close</div>`;
 search.showModal();
 $('.close',search).onclick=()=>search.close();
 const input=$('input',search);input.focus();
 const results=$('#results');
 let pos=0;
 const all=Object.entries(titles).filter(([k])=>!['board','page','photo','document'].includes(k)).map(([k,title])=>({title,url:'#'+k,kind:'Workspace'}));
 for(const v of ctx.views){
   const k=defaultModel(v);
   if(k)all.push({title:v.title,url:fullLink(v,k,v.models[k].cycles?'cycles':'solid'),extra:v.id+' '+v.camera,kind:'Camera'});
 }
 function display(){
  const searchTerms=input.value.toLowerCase().trim().split(/\s+/);
  const hits=all.filter(i=>searchTerms.every(s=>(i.title+' '+i.kind+' '+(i.extra||'')).toLowerCase().includes(s))).slice(0,45);
  pos=0;
  results.innerHTML=hits.map((h,i)=>`<a class="list-link ${i===0?'selected':''}" href="${esc(h.url)}"><span class="grow clip">${esc(h.title)}</span>${tag(h.kind)}${icon('arrow',14)}</a>`).join('')||empty('No matching local evidence');
 }
 input.oninput=display;
 input.onkeydown=e=>{
  const links=$$('a',results); if(!links.length)return;
  if(e.key==='Enter'){e.preventDefault();links[pos].click()}
  if(['ArrowUp','ArrowDown'].includes(e.key)){
   e.preventDefault();links[pos].classList.remove('selected');pos=(pos+(e.key==='ArrowDown'?1:-1)+links.length)%links.length;
   links[pos].classList.add('selected');links[pos].scrollIntoView({block:'nearest'});
  }
 };
 display();
 const [buildings,pages,cameras]=await Promise.all([api('buildings').catch(()=>[]),api('library').catch(()=>[]),api('cameras').catch(()=>[])]);
 if(serial!==pendingSearch||!search.open)return;
 for(const v of cameras){
  if(ctx.views.some(k=>k.id===v.id))continue;
  const q={view:v.id,model:v.model,show:v.style,...(v.paired?{mode:'wipe',left:'ref'}:{mode:'model'})};
  all.push({title:v.title,url:link('compare',q),extra:v.camera+' '+v.id,kind:'Camera'});
 }
 for(const b of buildings)all.push({title:b.code+' · '+b.title,url:link('atlas',{model:b.model,view:b.view,part:b.code}),extra:b.group,kind:b.visible?'Building · '+b.model:'Atlas entry'});
 for(const r of ctx.data?.requests||[])all.push({title:r.title,url:toFile(r.target),extra:r.note,kind:'Review'});
 for(const r of ctx.data?.handoffs||[])all.push({title:r.title,url:toFile(r.target),extra:r.owner,kind:'Handoff'});
 for(const r of ctx.data?.notes||[])all.push({title:r.title,url:r.route,extra:r.note,kind:'Feedback'});
 for(const w of ctx.data?.work||[])all.push({title:w.title,url:w.target?toFile(w.target):link('activity',{work:w.id}),extra:w.owner,kind:'Team'});
 for(const p of pages)all.push({title:p.title,url:toFile(p.path),kind:p.category,extra:p.path});
 for(const j of ctx.data?.jobs||[])all.push({title:jobName(j),url:link('renders',{job:j.id}),kind:'GPU job',extra:j.id+' '+j.title});
 display();
}
function noteContext(){
 const r=route();
 let title=titles[r.name],url=location.hash||'#overview';
 if(r.name==='overview'){
  const v=ctx.views.find(v=>v.id===selectedView)||ctx.views[0];
  if(v){title=v.title+' · '+selectedModel;url=fullLink(v,selectedModel,v.models[selectedModel].cycles?'cycles':'solid')}
 }else if(r.name==='renders'){
   const job=ctx.data.jobs.find(j=>j.id===preferred());
   if(job){title=jobName(job);url=link('renders',{job:job.id,...r.q})}
 }else if(r.q.file)title=r.q.file.split('/').pop();
 if(r.name==='board'){
  const group=$('.comparison');
  if(group){
    const titleEl=$('h1',main),view=$('[data-select=view]',group);
    title=titleEl.textContent+' · '+view.value;
    url=link('board',{...r.q,view:view.value,left:$('[data-select=left]',group).value,right:$('[data-select=right]',group).value,mode:$('[data-select=mode]',group).value});
  }
 }
 if(r.name!=='board'&&(r.q.view||r.q.part))title+=' · '+[r.q.view,r.q.model,r.q.part].filter(Boolean).join(' / ');
 return {title:title.slice(0,195),route:url};
}
function feedback(){
 if(!ctx.data||notes.open)return;
 const target=noteContext();
 const draft='castle-draft-'+target.route;
 notes.innerHTML=`<div class="box-title"><h2>Feedback</h2><span class="spacer"></span><button class="icon close" aria-label="Close feedback">${icon('close')}</button></div>
 <form><label for="note-text" class="clip">${icon('link',15)} ${esc(target.title)}</label>
 <textarea id="note-text" rows="5" maxlength="4000" required placeholder="What needs attention in this view?"></textarea>
 <div class="row"><small>Stored on this Mac</small><span class="spacer"></span><button class="btn primary" type="submit">Save note</button></div>
 </form><div class="row note-label"><h3>Saved notes</h3><span class="spacer"></span><label><input id="resolved" type="checkbox"> Include resolved</label></div><div id="comments"></div>`;
 notes.showModal();$('.close',notes).onclick=()=>notes.close();
 const textarea=$('textarea',notes);
 textarea.value=localStorage.getItem(draft)||'';textarea.focus();
 textarea.oninput=()=>localStorage.setItem(draft,textarea.value);
 async function load(){
   const list=(await api('state')).notes.filter(n=>!n.resolved||$('#resolved',notes).checked);
   $('#comments').innerHTML=list.map(n=>`<article><div class="row"><a href="${esc(n.route)}" class="textlink">${esc(n.title)}</a><span class="spacer"></span><time>${stamp(n.created)}</time></div><p>${esc(n.note)}</p>
    <button data-id="${n.id}" class="small-button">${n.resolved?'Reopen':'Resolve'}</button></article>`).join('')||empty('No open notes.');
   for(const el of $$('[data-id]',notes))el.onclick=async()=>{
     try{await post({action:'resolve',id:el.dataset.id,resolved:!list.find(n=>n.id===el.dataset.id).resolved});await load();refresh()}
     catch(e){toast(e.message)}
   };
 }
 $('#resolved',notes).onchange=load;
 $('form',notes).onsubmit=async e=>{
   e.preventDefault();if(!textarea.value.trim())return;
   const btn=$('[type=submit]',notes);btn.disabled=true;
   try{await post({action:'note',note:textarea.value,...target});localStorage.removeItem(draft);textarea.value='';await load();refresh()}
   catch(e){btn.textContent='Retry save';alert(e.message)}
   finally{btn.disabled=false}
 };
 load().catch(()=>$('#comments').innerHTML=empty('Unable to load notes.'));
}
for(const dialog of [search,notes,pulse])dialog.addEventListener('click',e=>{
 if(e.target!==dialog)return;
 const b=dialog.getBoundingClientRect();
 if(e.clientX<b.left||e.clientX>b.right||e.clientY<b.top||e.clientY>b.bottom)dialog.close();
});
document.addEventListener('keydown',e=>{
 if((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==='k'){e.preventDefault();if(!notes.open&&!pulse.open)find();return}
 if(search.open||notes.open||pulse.open||e.target.matches('input,textarea,select')||e.metaKey||e.ctrlKey||e.altKey)return;
 if(e.key==='Escape'){focus(false);if(shell.classList.contains('menu'))sidebar(false)}
 if(e.key==='f'&&!$('#focus').hidden)$('#focus').click();
});
window.addEventListener('hashchange',draw);
window.addEventListener('studio:refresh',refresh);
document.addEventListener('visibilitychange',()=>{if(!document.hidden)refresh()});
setInterval(()=>{if(!document.hidden)refresh()},4000);
refresh();
