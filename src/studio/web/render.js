import {$,$$,esc,img,icon,empty,human,stamp,num,elapsed,heading,link,toFile,get,api,option,assetLink,set,tag,badge,ctx,main,route,replace,valid} from './common.js';

export function wipe(left,right,pct=52) {
 return `<div class="wipe" style="--cut:${pct}%">
 <img class="layer-a" alt="${esc(left.label)}" draggable="false" src="${esc(img(left.path))}">
 <img class="layer-b" alt="${esc(right.label)}" draggable="false" src="${esc(img(right.path))}">
 <div class="plate-label left">${esc(left.label)}</div><div class="plate-label right">${esc(right.label)}</div>
 <div class="cut"><span>${icon('split',22)}</span></div>
 <input type="range" min="0" max="100" step=".1" value="${pct}" aria-label="Slide between images">
 </div>`;
}
export function bindWipe(root){
 const zone=$('.wipe',root);
 if(!zone)return;
 const control=$('input',zone);
 const adjust=()=>{
   zone.style.setProperty('--cut',control.value+'%');
   $('.left',zone).hidden=control.value<18;
   $('.right',zone).hidden=control.value>82;
 };
 control.oninput=adjust;
 control.ondblclick=()=>{control.value=50;adjust()};
 $$('img',zone).forEach(image=>image.onerror=()=>zone.classList.add('unavailable'));
}
export const jobName=j=>human(j.title).replace(/^Lake · /,'Lake · ').replaceAll('Qchecked','Q');
export function gpuCards(data, selected=''){
 return data.devices.map(g=>{
  const job=g.job, frame=g.active?job.current:null;
  const status=g.active?(job.state==='sending'&&!frame?'In progress':frame?.cache?'Cache check':'Rendering'):g.busy?'In use':'Idle';
  const running=g.active||g.busy;
  const current=g.active?jobName(job):g.busy?(g.process||'Other Blender work'):job?'Last · '+jobName(job):'No recent results';
  const progress=g.active && job.frames>0?Math.min(100,100*(job.completed||0)/job.frames):0;
  const detail=frame?(job.completed||0)+'/'+job.frames+' · '+frame.side+' · '+frame.name+' · '+frame.samples+' samples':g.active?(job.completed||0)+' of '+job.frames+' frames':g.busy?'Shared Blender queue':job?job.frames+' frames · '+(job.seconds?elapsed(job.seconds)+' · ':'')+stamp(job.updated):'Standing by';
  return `<a class="gpu ${running?'running':''} ${(selected&&job?.id===selected)?'current':''}" href="${link('renders',job&&!(!g.active&&g.busy)?{job:job.id}:{})}">
    <div class="row"><span class="device-icon">${icon(g.id==='mac'?'mac':'chip',20)}</span>
      <div><strong>${esc(g.name)}</strong> <span class="faint">${esc(g.engine)}</span></div>
      <span class="spacer"></span><span class="signal"><i class="dot"></i>${status}</span></div>
    <div class="row gpu-info">${job?.preview && !(g.busy&&!g.active)?`<img alt="" loading="lazy" src="${esc(img(job.preview))}">`:''}
      <div class="grow"><div class="clip">${esc(current)}</div><small class="clip">${esc(detail)}</small></div>${icon('arrow',14)}</div>
    ${g.active?`<div class="bar"><i style="width:${progress}%"></i></div>`:''}
    </a>`;
 }).join('');
}
function jobRow(j,id){
 return `<a href="${link('renders',{job:j.id})}" class="job-row ${j.id===id?'chosen':''}"><div class="grow"><strong class="clip">${esc(jobName(j))}</strong><small class="clip">${j.gpu==='mac'?'Metal':j.gpu==='rtx'?'RTX':'Auto'} · ${j.frames} frames · ${stamp(j.created)}</small></div>${badge(j.stale?'held':j.state)}</a>`;
}
let query='', filter='all', scroll=0;
export function renderQueue(){
 main.innerHTML=heading('Render queue','Live project jobs on the two shared GPU queues.')+`<div class="device-grid" id="machines"></div>
 <div id="machine-meta"></div>
 <div class="queue-grid"><div class="panel job-list"><div class="controls"><input aria-label="Filter jobs" type="search" id="job-query" placeholder="Find a job…"><select aria-label="Job state" id="job-state"><option value="all">All jobs</option><option value="pending">Active & waiting</option><option value="issues">Attention</option><option value="done">Complete</option><option value="rtx">RTX only</option><option value="mac">Metal only</option></select></div>
 <div class="scroll" id="job-list"></div></div><section class="panel" id="job-detail"><div class="empty">Loading job…</div></section></div>`;
 $('#job-state').value=filter;$('#job-query').value=query;
 $('#job-state').onchange=$('#job-query').oninput=()=>{query=$('#job-query').value;filter=$('#job-state').value;scroll=0;list()};
 list();
 $('#job-list').scrollTop=scroll;
 $('#job-list').onscroll=e=>{scroll=e.target.scrollTop};
}
const live=j=>!j.stale&&['queued','sending','local','waiting','retrieving'].includes(j.state);
const running=j=>!j.stale&&['sending','local'].includes(j.state);
const issue=j=>['failed','held'].includes(j.state)||j.stale;
const order=j=>running(j)?0:live(j)?1:issue(j)?2:3;
export const preferred=()=>route().q.job||ctx.data.jobs.find(running)?.id||ctx.data.jobs.find(live)?.id||ctx.data.jobs[0]?.id;
function list(){
 const q=$('#job-query').value.trim().toLowerCase(), state=$('#job-state').value;
 const rows=ctx.data.jobs.filter(j=>(j.title+' '+j.id+' '+jobName(j)).toLowerCase().includes(q)
    && (state==='all'||j.state===state||state===j.gpu||state==='pending'&&live(j)||state==='issues'&&issue(j))).sort((a,b)=>order(a)-order(b));
 const id=preferred();
 set($('#job-list'),rows.map(j=>jobRow(j,id)).join('')||empty('No matching jobs'));
}
export async function updateQueue(serial){
 const data=ctx.data,id=preferred();
 set($('#machines'),gpuCards(data,id));
 const n=data.jobs.filter(live).length;
 set($('#machine-meta'),`<span>${n} active or waiting</span><span>${data.counts.done||0} completed</span><span>Overnight runner · ${esc(data.runner)}</span><span>Thermal pressure · ${esc(data.thermal)}</span><small>Local queue state · ${esc(data.mode)} mode</small>`);
 list();
 const panel=$('#job-detail');
 if(!id){set(panel,empty('No render jobs registered.'));return}
 const row=data.jobs.find(j=>j.id===id);
 if(!row){set(panel,empty('This job is unavailable.'));return}
 const signature=JSON.stringify([id,row.state,row.updated,row.completed,row.current?.name,row.current?.side,!!row.stale]);
 if(signature===panel.dataset.signature&&!live(row))return;
 const j=await get('job',{id});
 if(!valid(serial)||panel!==$('#job-detail')||preferred()!==id)return;
 let frames=(j.views||[]).filter(v=>v.images?.length);
 const current=j.current;
 const body=`<header class="box-title"><div class="grow"><h2>${esc(jobName(j))}</h2><small>${stamp(j.created)} · ${j.gpu==='mac'?'Apple Metal':j.gpu==='rtx'?'NVIDIA OptiX':'Auto'}${j.background?' · Overnight':''}</small></div>${badge(j.stale?'held':j.state)}</header>
   <div class="stats"><span>${j.completed||0} / ${j.frames} frames</span><span>${j.cached??0} reused</span>
   ${j.seconds!=null?`<span>${elapsed(j.seconds)}</span>`:''}${j.recovered?'<span>Recovered</span>':''}</div>
   ${current ? `<div class="running-view"><b>${esc(current.name)} · ${esc(current.side)}</b> · ${current.cache?'Reusing frames':current.samples+' samples'}</div>`:''}
   ${j.stale||j.message||j.warning?`<p class="warning">${esc(j.stale?'The recorded local process is no longer running. ': '')}${esc(j.message||j.warning)}</p>`:''}
   <div id="job-images"></div>
   <div class="job-footer">${j.board?assetLink(j.board,'Full comparison','btn'):''}<code>${esc(j.id)}</code></div>
   <details class="log" ${live(j)?'open':''}><summary>Frame log</summary><pre>${esc(j.log?.join('\n')||'No frame events recorded yet.')}</pre></details>`;
 const logOpen=$('.log',panel)?.open;
 if(panel.dataset.signature===signature&&live(j)){
    const lines=$('.log pre',panel);
    if(lines)lines.textContent=j.log?.join('\n')||'No frame events recorded yet.';
    return;
 }
 panel.innerHTML=body;panel.dataset.signature=signature;
 if(logOpen!=null)$('.log',panel).open=logOpen;
 if(frames.length)mountPair($('#job-images'),frames);
 else {
   const ref=current?.source||j.views?.find(v=>v.source)?.source;
   $('#job-images').innerHTML=ref?`<figure class="ref"><img alt="Source reference" src="${esc(img(ref))}"><figcaption>Reference frame · results appear after collection</figcaption></figure>`:empty('Awaiting frame evidence');
 }
}
export function mountPair(root,views){
 const params=route().q;
 let view=views.find(v=>v.name===params.view)||views[0];
 let left=Number(params.left??0),right=Number(params.right??(view.images[0].label.startsWith('Reference')?2:1));
 const pick=(idx,fallback)=>Number.isInteger(idx)&&idx>=0&&idx<view.images.length?idx:fallback;
 let mode=['wipe','mix','pair','difference'].includes(params.mode)?params.mode:'wipe';
 let scale=1;
 function draw(save=false){
  left=pick(left,0);right=pick(right,Math.min(1,view.images.length-1));
  if(right===left)right=(left+1)%view.images.length;
  const a=view.images[left],b=view.images[right];
  const choices=selected=>view.images.map(({label},i)=>option(i,label,selected===i)).join('');
  const files=view.images.length>1;
  const cut=view.crop;
  const cropped=cut&&view.size&&(cut[0]||cut[1]||cut[2]!==view.size[0]||cut[3]!==view.size[1]);
  const dims=cut?num(cut[2]-cut[0])+' × '+num(cut[3]-cut[1]):'';
  const extent=cropped?' · Crop ['+cut.join(', ')+'] in '+view.size.map(num).join(' × '):'';
  if(save)replace({...route().q,...(route().name==='renders'?{job:preferred()}:{}),view:view.name,left,right,mode});
  let body=wipe(a,b);
  if(!files)body=`<img class="single" alt="${esc(a.label)}" src="${esc(img(a.path))}">`;
  else if(mode==='pair')body=`<div class="twin">${[a,b].map(im=>`<figure><img alt="${esc(im.label)}" src="${esc(img(im.path))}"><figcaption>${esc(im.label)}</figcaption></figure>`).join('')}</div>`;
  root.innerHTML=`<div class="pair-controls"><div class="row">
    <select class="grow" data-select="view" aria-label="Frame">${views.map((v,i)=>option(v.name,(i+1)+' · '+human(v.name),v===view)).join('')}</select>
    ${files?`<select data-select="mode" aria-label="Comparison mode">${[['wipe','Wipe'],['mix','Blend'],['pair','Side by side'],['difference','Difference']].map(([k,l])=>option(k,l,k===mode)).join('')}</select>`:''}
    <button class="icon" data-size="out" aria-label="Zoom out">${icon('minus',16)}</button><button class="icon" data-size="fit" title="Fit view">Fit</button><button class="icon" data-size="in" aria-label="Zoom in">${icon('plus',16)}</button>
    </div>
    ${files?`<div class="row"><select data-select="left" aria-label="Left image">${choices(left)}</select><button class="icon" data-swap aria-label="Swap sides">${icon('swap')}</button><select data-select="right" aria-label="Right image">${choices(right)}</select></div>`:''}
    </div><div class="pair-scroll"><div class="pair-canvas ${mode}">${body}</div></div>
    <div class="row pair-info"><small>${esc(dims+extent)} ${view.samples?'· '+num(view.samples)+' samples':''}</small><span class="spacer"></span>${view.source&&!view.images[0].label.startsWith('Reference')?assetLink(view.source,'Original'):''}${assetLink(a.path,files?'Left image':'Open image')}${files?assetLink(b.path,'Right image'):''}</div>`;
  const selects=$$('select',root);
  for(const s of selects)s.onchange=()=>{
   if(s.dataset.select==='view')view=views.find(v=>v.name===s.value);
   if(s.dataset.select==='left')left=Number(s.value);
   if(s.dataset.select==='right'){right=Number(s.value);if(right===left)left=(right+1)%view.images.length}
   if(s.dataset.select==='mode')mode=s.value;
   scale=1;draw(true);
  };
  if(files)$('[data-swap]',root).onclick=()=>{[left,right]=[right,left];draw(true)};
  for(const b of $$('[data-size]',root))b.onclick=()=>{
    scale=b.dataset.size==='fit'?1:Math.max(1,Math.min(5,scale+(b.dataset.size==='in'?0.5:-0.5)));
    $('.pair-canvas',root).style.width=scale*100+'%';
  };
  bindWipe(root);
 }
 draw();
}
export async function board(q,serial){
 const data=await get('board',{file:q.file});
 if(!valid(serial))return;
 main.innerHTML=heading(human(data.title),human(data.phase)+' · '+data.views.length+(data.views.length===1?' view':' views'))+
  `<article class="panel comparison"></article><div class="controls">${data.checks.map(s=>assetLink(s,s.split('/').slice(-2).join(' / '),'btn')).join('')}</div>`;
 mountPair($('.comparison'),data.views);
}
