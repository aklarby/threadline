"use strict";
const $=id=>document.getElementById(id);
const bridge=globalThis.webkit?.messageHandlers?.threadline;
const paths={
  check:"M5 12l4 4 10-10",
  filters:"M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M6.5 9h11M8.5 12h7M10.5 15h3",
  photos:"M7 3h13q1 0 1 1v13q0 1-1 1H7q-1 0-1-1V4q0-1 1-1ZM3 7v12q0 2 2 2h12M6 15l5-5 4 4 2-2 4 4M16 7.5a1.25 1.25 0 1 0 2.5 0 1.25 1.25 0 1 0-2.5 0",
  play:"M7 4l13 8-13 8Z",
  folder:"M3 7V5q0-1 1-1h5l3 3h8q1 0 1 1v10q0 2-2 2H5q-2 0-2-2V7zm0 3h18",
  messages:"M21 11c0 4.4-4 8-9 8a11 11 0 0 1-3.2-.45Q7 20 3 21q2-2.4 2-5C3.7 14.7 3 13 3 11c0-4.4 4-8 9-8s9 3.6 9 8Z",
  sample:"M15 10v3q0 2-2 2H8l-4 3v-3q-2 0-2-2V6q0-2 2-2h9q2 0 2 2v4ZM18 9h1q3 0 3 3v5q0 2-2 2v3l-4-3h-5q-2 0-2-1",
  menu:"M3 6h18M6 12h12M9 18h6",
  pin:"m15 3 6 6-3 1-4 5v4l-9-9h4l5-4zM9 15l-6 6",
  history:"M3 11a9 9 0 1 1 2.2 7M3 5v6h6M12 7v5l3 2",
  back:"M19 12H5m6-6-6 6 6 6",
  right:"m9 6 6 6-6 6",
  share:"M12 15V3m-4 4 4-4 4 4M7 10H5a1 1 0 0 0-1 1v9a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-9a1 1 0 0 0-1-1h-2",
  external:"M6 18 18 6M7 6h11v11",
  contact:"M20 21v-2a6 6 0 0 0-6-6h-4a6 6 0 0 0-6 6v2M16 6a4 4 0 1 0-8 0 4 4 0 1 0 8 0",
  search:"M19.5 19.5 15 15 M17 10a7 7 0 1 1-14 0 7 7 0 0 1 14 0",
  reload:"M20 11a8 8 0 1 0-2 6 M20 4v7h-7",
  download:"M12 3v12m-5-5 5 5 5-5M4 15v4a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-4",
  panel:"M5 4h14a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2M9 4v16",
  calendar:"M5 5h14a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2M7 3v4m10-4v4M3 10h18M7 14h2m3 0h2m-7 3h2",
  chevron:"m6 9 6 6 6-6",up:"m6 15 6-6 6 6",down:"m6 9 6 6 6-6",x:"m6 6 12 12M6 18 18 6",
  first:"M5 4h14M12 21V8m-5 5 5-5 5 5",last:"M5 20h14M12 3v13m-5-5 5 5 5-5",
  lock:"M6 10h12a2 2 0 0 1 2 2v8H4v-8a2 2 0 0 1 2-2M8 10V7a4 4 0 1 1 8 0v3m-4 4v2",
  keyboard:"M4 5h16a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2M6 9h.1M10 9h.1M14 9h.1M18 9h.1M6 12h.1M10 12h.1M14 12h.1M18 12h.1M8 15.5h8",
  users:"M15 20v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2M12 7.5a3.5 3.5 0 1 1-7 0 3.5 3.5 0 0 1 7 0M16 4a3.5 3.5 0 0 1 0 7m2 3a4 4 0 0 1 4 4v2",
  copy:"M10 9h9q2 0 2 2v8q0 2-2 2h-9q-2 0-2-2v-8q0-2 2-2M15 5V4q0-2-2-2H5Q3 2 3 4v9q0 2 2 2",
  file:"M6 3h8l5 5v13H5V3h1M14 3v6h5M9 13h6M9 17h4",
  reply:"M9 5 3 11l6 6M3 11h10q7 0 7 8"
};
function icon(name){
  const svg=document.createElementNS("http://www.w3.org/2000/svg","svg");
  const path=document.createElementNS(svg.namespaceURI,"path");
  for(const [k,v] of Object.entries({viewBox:"0 0 24 24",fill:"none",stroke:"currentColor","stroke-width":1.7,"stroke-linecap":"round","stroke-linejoin":"round","aria-hidden":"true"}))svg.setAttribute(k,v);
  path.setAttribute("d",paths[name]);svg.append(path);return svg;
}
document.querySelectorAll("[data-icon]").forEach(el=>el.prepend(icon(el.dataset.icon)));
function el(tag,cls,txt){
  const n=document.createElement(tag);if(cls)n.className=cls;if(txt!=null)n.textContent=txt;return n;
}
const fmt=opts=>new Intl.DateTimeFormat("en-US",opts);
const clock=fmt({hour:"numeric",minute:"2-digit"}),short=fmt({month:"short",day:"numeric"}),
      month=fmt({month:"short",year:"numeric"}), full=fmt({weekday:"long",month:"long",day:"numeric",year:"numeric"}),
      dayFmt=fmt({month:"short",day:"numeric",year:"numeric"});
const count=n=>n.toLocaleString("en-US");
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
const narrow=matchMedia("(max-width:760px)");
const scroll=$("scroll"),shell=$("shell"),rail=$("rail");
function iso(ts){
  const d=new Date(ts);
  return [d.getFullYear(),String(d.getMonth()+1).padStart(2,"0"),String(d.getDate()).padStart(2,"0")].join("-");
}
const localDay=(s,next=0)=>{const d=new Date(s+"T00:00:00");d.setDate(d.getDate()+next);return +d;};
const pinned=new Set();
function avatar(name,members=[],portrait=members[0]?.portrait){
  const node=el("span","avatar");
  if(members.length>1){
    node.className="avatar group";
    for(const p of members.slice(0,3))node.append(avatar(p.name,[],p.portrait));
  }
  else if(/^[+\d(]/.test(name)||name.includes("@"))node.append(icon("contact"));
  else {
    const parts=name.trim().split(/\s+/);
    node.textContent=[parts[0],parts.length>1?parts.at(-1):""].map(p=>Array.from(p)[0]||"").join("").toUpperCase();
  }
  if(bridge&&useNames&&portrait&&members.length<2){
    const img=el("img","portraitPhoto");img.alt="";img.loading="lazy";img.decoding="async";
    img.onload=()=>img.classList.add("loaded");
    img.onerror=()=>img.remove();
    img.src="threadline-contact://portrait/"+encodeURIComponent(portrait);
    node.append(img);
  }
  if(info?.demo&&members.length<2){
    const tones=["#7974bd","#4f9188","#717ca1","#bf837b","#5c94bc","#a47193","#908364"];
    node.style.setProperty("--tone",tones[Array.from(name).reduce((v,c)=>v+c.codePointAt(0),0)%tones.length]);
  }
  node.setAttribute("aria-hidden","true");return node;
}
let timer;
function toast(t){
  clearTimeout(timer);
  const note=viewingMedia()||$("peopleDialog").open?$("galleryNotice"):$("toast");
  $("toast").hidden=$("galleryNotice").hidden=true;
  note.hidden=false;note.textContent=t;timer=setTimeout(()=>note.hidden=true,3600);
}
function gate(title,text,mode="error"){
  const blocked=mode==="blocked",privacy=mode==="privacy",local=mode==="local";
  $("welcome").textContent=title;
  $("explain").textContent=text;
  $("accessDetails").hidden=!blocked&&!privacy;
  $("privacyNotes").hidden=!privacy;
  $("settingsNotes").hidden=!blocked;
  $("copyFolder").textContent="Copy Path";
  $("settings").hidden=!blocked;
  $("authorize").hidden=!privacy&&!local;
  $("retry").hidden=!blocked&&!local;
  $("done").hidden=blocked||local;
  $("accessDialog").showModal();
}
$("privacy").onclick=()=>gate("Access and privacy",
  "Threadline reads conversations locally. It can’t send messages, change your history, or mark anything as read.","privacy");
let secret=location.hash.slice(1);
if(!bridge)try{
  if(secret)sessionStorage.setItem("threadline",secret);
  else secret=sessionStorage.getItem("threadline")||"";
  history.replaceState(null,"",location.pathname);
}catch{}
function imageBlob({bytes,mime}){
  const raw=atob(bytes),buffer=new Uint8Array(raw.length);
  for(let i=0;i<raw.length;i++)buffer[i]=raw.charCodeAt(i);
  return new Blob([buffer],{type:mime});
}
async function call(endpoint, data={},signal){
  if(bridge){
    const reply=JSON.parse(await bridge.postMessage({action:endpoint,data}));
    if(signal?.aborted)throw new DOMException("Cancelled","AbortError");
    if(reply.error)throw Object.assign(Error(reply.error),{needsAccess:!!reply.needsAccess});
    if(endpoint==="preview")return imageBlob(reply.value);
    return reply.value;
  }
  const res=await fetch("/"+endpoint,{method:"POST",signal,credentials:"omit",
    headers:{"Content-Type":"application/json","X-Threadline":secret},body:JSON.stringify(data)});
  if(!res.ok)throw Error((await res.json()).error||"Request failed.");
  return endpoint==="preview"||endpoint==="video"?res.blob():res.json();
}
let chats=[], current, info, filterTimer, librarySearch;
const viewingMedia=()=>$("content").inert;
let useNames=false;
function matchesPerson(v,q,num){
  return v.toLowerCase().includes(q)||(num.length>=3&&v.replace(/\D/g,"").includes(num));
}
function matchingChats(value,source=chats){
  const q=value.toLowerCase().trim(),num=q.replace(/\D/g,"");
  if(!q)return source;
  return source.filter(c=>[c.title,c.identifier,...c.members,...c.participants.map(p=>p.name)]
        .some(v=>matchesPerson(v,q,num)));
}
function list(expand=false){
  const q=$("filter").value.trim(),shown=matchingChats(q);
  $("total").textContent=count(shown.length)+(shown.length===1?" conversation":" conversations");
  const fragment=document.createDocumentFragment(),tiles=document.createDocumentFragment();
  const now=new Date();
  const weekday=fmt({weekday:"long"});
  const date=fmt({month:"numeric",day:"numeric",year:"2-digit"});
  $("peopleLabel").hidden=!q||!shown.length;
  $("morePeople").hidden=!q||shown.length<=3||expand;
  for(const c of $("morePeople").hidden?shown:shown.slice(0,3)){
    const b=el("button","chat");b.dataset.id=c.id;
    b.title=[c.title,...c.members].join("\n");
    b.setAttribute("aria-current",!viewingMedia()&&!librarySearch?.selected&&c.id===current?.chat.id);
    const meta=el("div","chatInfo"),line=el("div","chatTop");
    const ts=new Date(c.last),days=Math.round((localDay(iso(now))-localDay(iso(ts)))/86400000);
    const label=days===0?clock.format(ts):days===1?"Yesterday":days>1&&days<7?weekday.format(ts):date.format(ts);
    line.append(el("b","",c.title),el("time","",label));
    meta.append(line,el("small","",c.preview));
    b.append(avatar(c.title,c.participants,c.portrait));
    const tile=!q&&pinned.has(c.id);
    if(tile){
      b.className="chat tile";
      b.append(el("span","pinName",c.group?c.title:c.title.split(" ")[0]));
      b.setAttribute("aria-label",c.title);
    }else b.append(meta);
    b.onclick=()=>{
      if(narrow.matches)shell.classList.add("collapsed");
      if(c.id!==current?.chat.id||librarySearch?.selected)openChat(c);
      else if(viewingMedia())leaveMedia();
    };
    (tile?tiles:fragment).append(b);
  }
  $("pinned").hidden=!tiles.firstChild;
  $("pinned").replaceChildren(tiles);
  $("list").replaceChildren(fragment);
}
function resetSearch(){
  clearTimeout(filterTimer);
  librarySearch?.stop.abort();
  if(librarySearch?.selected&&!$("query").value)closeFind();
  librarySearch=null;
  $("messageResults").hidden=true;
  $("hits").replaceChildren();
  $("moreMessages").hidden=true;
}
function filterLibrary(){
  resetSearch();
  list();
  $("library").scrollTop=0;
  const query=$("filter").value.trim();
  if(!query)return;
  const job=librarySearch={query,stop:new AbortController(),before:null,byChat:new Map(chats.map(c=>[c.id,c]))};
  $("messageResults").hidden=false;
  $("searchState").textContent="Searching messages…";
  filterTimer=setTimeout(()=>searchLibrary(job),200);
}
async function searchLibrary(job){
  if(!job||job!==librarySearch||job.running)return;
  job.running=true;
  $("moreMessages").hidden=true;
  $("searchState").textContent="Searching messages…";
  let added=0;
  try{
    do{
      const page=await call("search",{query:job.query,before:job.before},job.stop.signal);
      if(job!==librarySearch)return;
      job.before=page.before;
      for(const hit of page.hits){
        const c=job.byChat.get(hit.chat);
        if(!c)continue;
        const b=el("button","chat hit"),meta=el("div","chatInfo"),line=el("div","chatTop");
        const ts=new Date(hit.time),when=iso(ts)===iso(Date.now())?clock.format(ts):dayFmt.format(ts);
        line.append(el("b","",c.title),el("time","",when));
        const snippet=el("small");
        if(c.group&&hit.author)snippet.append(el("b","",hit.author+" · "));
        highlighted(snippet,hit.text,job.query);
        meta.append(line,snippet);b.append(avatar(c.title,c.participants,c.portrait),meta);
        b.title=hit.author+" · "+ts.toLocaleString();
        b.onclick=()=>{
          if(narrow.matches)shell.classList.add("collapsed");
          job.selected?.removeAttribute("aria-current");
          job.selected=b;
          b.setAttribute("aria-current",true);
          openChat(c,hit.id,job.query);
        };
        $("hits").append(b);added++;
      }
      if(job.enter&&added){job.enter=false;$("hits").firstChild.click();}
    }while(job.before!==null&&added<24);
    $("searchState").textContent=$("hits").firstChild?"":"No matching messages";
    $("moreMessages").hidden=job.before===null;
  }catch{
    if(job===librarySearch)$("searchState").textContent="Search stopped. Edit your search to retry.";
  }finally{job.running=false;}
}
$("moreMessages").onclick=()=>searchLibrary(librarySearch);
$("morePeople").onclick=()=>list(true);
$("filter").oninput=filterLibrary;
$("filter").onkeydown=e=>{
  if(e.key!=="Enter")return;
  const first=$("list").querySelector("button")||$("hits").firstChild;
  if(first)first.click();
  else if(librarySearch){librarySearch.enter=true;clearTimeout(filterTimer);searchLibrary(librarySearch);}
};
function options(open){
  $("options").hidden=!open;
  $("libraryMenu").setAttribute("aria-expanded",open);
}
$("libraryMenu").onclick=()=>options($("options").hidden);
document.addEventListener("click",e=>{if(!e.target.closest("#libraryMenu"))options(false);});
function sidebar(){shell.classList.toggle("collapsed");}
$("showTimeline").onclick=()=>{
  $("timeline").hidden=!$("timeline").hidden;
  $("showTimeline").setAttribute("aria-pressed",!$("timeline").hidden);
  if(current?.n){buildRail(current);queuePaint(current);}
};
$("toggle").onclick=$("mediaSidebar").onclick=sidebar;
if(narrow.matches)shell.classList.add("collapsed");
narrow.onchange=e=>shell.classList.toggle("collapsed",e.matches);
shell.addEventListener("click",e=>{if(narrow.matches&&!e.target.closest("#sidebar,#toggle,#mediaSidebar"))shell.classList.add("collapsed");});
function busy(value){
  for(const id of ["open","database","sample","privacy","reload","contacts","closeLibrary","export","person","allMedia"])$(id).disabled=value;
}
function libraryControls(){
  $("mode").textContent=info.demo?"Sample data":"Read only";
  $("mode").hidden=!!bridge;
  $("contacts").hidden=!bridge||info.demo;
  $("contactLabel").textContent=useNames?"Hide Names":"Use Contacts";
  $("contacts").setAttribute("aria-pressed",useNames);
  $("contacts").title=useNames?"Hide contact names and photos for this session":"Show names and photos from Contacts on this Mac";
  $("closeLibrary").hidden=!bridge||!info.demo;
  $("leave").hidden=!bridge;
  $("closeLibrary").title=info.demo?"Close sample data":"Close library";
}
async function load(action="chats"){
  if($("open").disabled)return;
  busy(true);
  $("opening").hidden=false;
  try{
    const enabling=action==="contacts"&&!useNames;
    let result;
    try{
      result=await call(action,action==="contacts"?{enabled:enabling}:{});
    }catch(error){
      // Only a user-initiated read of the default library can open the
      // Messages picker automatically. Never loop on denial or cancellation.
      if(!bridge||action!=="open"||!error.needsAccess)throw error;
      action="authorize";
      result=await call(action);
    }
    if(result===null)return;
    let rows=result.chats??result;
    if(!rows.length)throw Error("No conversations found. Check that Messages has history on this Mac.");
    if(action==="contacts")useNames=enabling;
    if(bridge&&!current){
      info={demo:result.demo,media:result.media,local:action==="open"||action==="authorize"};
      // Ask only after a real library has opened. A declined or unavailable
      // address book must leave the original conversations usable.
      if(!info.demo){
        try{
          rows=await call("contacts",{enabled:true});
          useNames=true;
        }catch{
          useNames=false;
        }
      }
    }
    if(!current&&info.demo&&bridge)rows.slice(0,3).forEach(c=>pinned.add(c.id));
    chats=rows;
    libraryControls();
    $("gate").hidden=true;shell.inert=false;
    const previous=current?.chat.id;
    const anchor=current?.n&&scroll.scrollTop<metrics(current).limit-2?current.index[current.visible][0]:null;
    if($("filter").value.trim())filterLibrary();else list();
    const reading=readChat(chats.find(c=>c.id===previous)||chats[0],anchor);
    if(viewingMedia())refreshMedia();
    await reading;
    if(action==="contacts")toast(useNames?"Contact names and photos are on for this session.":"Contact names and photos hidden.");
  }catch(e){
    if(current)toast(e.message);
    else if(bridge&&action==="authorize"&&e.needsAccess)gate("Allow access to Messages",e.message,"blocked");
    else gate("Couldn’t open conversations",e.message,bridge&&["open","authorize"].includes(action)?"local":"error");
  }finally{busy(false);$("opening").hidden=true;}
}
$("reload").onclick=()=>load();
$("open").onclick=()=>load(bridge?"open":"chats");
$("database").onclick=()=>load("database");
$("authorize").onclick=()=>{$("accessDialog").close();load("authorize");};
$("retry").onclick=()=>{$("accessDialog").close();load("open");};
$("copyFolder").onclick=async()=>{
  await call("copyFolder");
  $("copyFolder").textContent="Copied";
};
$("sample").onclick=()=>load("sample");
$("settings").onclick=()=>call("settings");
$("contacts").onclick=()=>load("contacts");
$("leave").onclick=()=>$("closeLibrary").click();
$("closeLibrary").onclick=async()=>{
  busy(true);
  try{
    if(viewingMedia())leaveMedia();
    resetSearch();
    current?.stop.abort();
    await call("close");
    location.reload();
  }catch(e){busy(false);toast(e.message);}
};
$("person").onclick=()=>showGallery(current.chat);
$("allMedia").onclick=()=>{
  if(narrow.matches)shell.classList.add("collapsed");
  if(!viewingMedia())showGallery(null);
};
function contactDetails(c){
  $("service").textContent=c.service;
  $("pinLabel").textContent=pinned.has(c.id)?"Unpin Conversation":"Pin Conversation";
  $("pin").disabled=!pinned.has(c.id)&&pinned.size>=9;
  $("pin").title=$("pin").disabled?"Pin up to nine conversations for this session":$("pinLabel").textContent;
  $("pin").setAttribute("aria-pressed",pinned.has(c.id));
  const members=c.participants.length?c.participants:[{name:c.title,handle:c.identifier,portrait:c.portrait}];
  $("memberLabel").textContent=c.group?count(members.length)+" participants":"Contact information";
  $("members").replaceChildren();
  for(const p of members){
    const line=el("div","member"),label=el("div");
    label.append(el("b","",p.name));
    if(p.handle!==p.name)label.append(el("small","",p.handle));
    line.append(avatar(p.name,[],p.portrait),label);$("members").append(line);
  }
}
$("pin").onclick=()=>{
  const id=current.chat.id;
  if(pinned.has(id))pinned.delete(id);else if(pinned.size<9)pinned.add(id);
  $("peopleDialog").close();list();$("library").scrollTop=0;
};
async function start(){
  if(bridge){
    shell.classList.add("desktop");
    $("open").disabled=false;
    $("sample").hidden=$("database").hidden=$("privacy").hidden=false;
    $("note").hidden=true;
    $("openTitle").textContent="Messages on This Mac";
    $("openHint").textContent="Open your conversations";
    $("saveHint").textContent="Choose a destination in the next step.";
    return;
  }
  try{
    info=await call("info");
    $("open").disabled=false;
    if(info.demo)await load();
  }catch{
    $("open").disabled=false;
    gate("Session unavailable","Reopen the private link printed by Threadline in your terminal.");
    $("open").onclick=()=>location.reload();
    $("openTitle").textContent="Reconnect";
  }
}

// A prefix-sum tree maps pixels to rows in O(log n). Measured heights replace
// estimates without losing the first visible line, including after a resize.
class Heights{
  constructor(n){
    this.n=n;this.tree=new Float64Array(n+1);this.sizes=new Float64Array(n).fill(54);
    for(let i=1;i<=n;i++)this.tree[i]=(i&-i)*54;
  }
  change(i,h){
    const diff=h-this.sizes[i];if(Math.abs(diff)<.1)return;
    this.sizes[i]=h;for(let j=i+1;j<=this.n;j+=j&-j)this.tree[j]+=diff;
  }
  sum(n){let s=0;for(;n>0;n-=n&-n)s+=this.tree[n];return s;}
  at(px){
    let pos=0;
    for(let v=2**Math.floor(Math.log2(this.n||1));v;v>>=1){
      const j=pos+v;
      if(j<=this.n&&this.tree[j]<=px){px-=this.tree[j];pos=j;}
    }
    return clamp(pos,0,this.n-1);
  }
}
function lower(s,ms){
  let a=0,b=s.n;while(a<b){const m=(a+b)>>1;if(s.index[m][1]<ms)a=m+1;else b=m;}return a;
}
function loading(text=""){
  $("conversationSkeleton").hidden=true;
  $("loading").hidden=!text;$("loading").textContent=text;
}
function refreshSelection(){
  const media=viewingMedia();
  $("allMedia").setAttribute("aria-current",media);
  librarySearch?.selected?.setAttribute("aria-current",!media);
  for(const b of [...$("list").children,...$("pinned").children]){
    if(b.dataset.id)b.setAttribute("aria-current",!media&&!librarySearch?.selected&&+b.dataset.id===current.chat.id);
  }
}
function openChat(...args){
  if(viewingMedia())leaveMedia();
  return readChat(...args);
}
async function readChat(chat,anchor=null,match="",select=!!match){
  if(select&&current?.chat.id===chat.id&&!current.initializing&&current.byId.has(anchor)){
    closeFind();refreshSelection();
    current.term=match;
    jump(current.byId.get(anchor),"center",true);
    return;
  }
  current?.stop.abort();
  if(!match&&librarySearch?.selected){
    librarySearch.selected.removeAttribute("aria-current");
    librarySearch.selected=null;
  }
  const s=current={chat,stop:new AbortController(),index:[],n:0,cache:[],byId:new Map(),refs:new Map(),
    thumbnails:new Map(),photoQueue:Promise.resolve(),
    received:0, nodes:new Map(),pending:new Set(), selected:-1, matches:[],match:-1,term:"",waiting:false,frame:0};
  closeFind();s.term=match;
  $("portrait").replaceChildren(avatar(chat.title,chat.participants,chat.portrait));
  $("name").textContent=chat.title;$("name").title=chat.members.join(", ")||chat.identifier||chat.title;$("details").textContent=chat.service;
  refreshSelection();$("rows").replaceChildren();$("space").style.height="0px";
  $("ticks").replaceChildren();$("bars").replaceChildren();$("position").textContent="";
  $("day").querySelector("span").textContent="Jump to date";
  loading();
  const placeholder=$("conversationSkeleton");
  if(!placeholder.firstChild)for(let i=0;i<12;i++)placeholder.append(el("div","skeleton"));
  placeholder.hidden=false;
  try{
    const ix=await call("index",{id:chat.id},s.stop.signal);if(s!==current)return;
    if(!ix.length){loading("No messages in this thread.");return;}
    s.index=ix;s.n=ix.length;s.h=new Heights(s.n);s.cache=new Array(s.n);
    s.start=ix[0][1];s.end=ix.at(-1)[1];
    ix.forEach(([id],i)=>s.byId.set(id,i));
    $("details").textContent=count(s.n)+(s.n===1?" message":" messages")+"  ·  "+month.format(s.start)+
      (month.format(s.start)===month.format(s.end)?"":" – "+month.format(s.end));
    const target=s.byId.get(anchor)??s.n-1;
    if(select&&!s.byId.has(anchor)){toast("Message no longer available.");s.term="";select=false;}
    buildRail(s);loading();s.initializing=true;
    jump(target,select?"center":target===s.n-1?"end":"start",select);
    // Refresh and contact changes keep the same first visible record.
    const hi=Math.min(s.n,target+100),lo=Math.max(0,hi-180);
    await fetchRows(s,lo,hi);if(current!==s)return;
    s.initializing=false;
    if(s.selected===target)jump(target,"center",true);else paint(s);
    hydrate(s,hi===s.n?lo:s.n);
  }catch(e){if(s===current){s.failed=true;loading(e.message);}}
}
async function fetchRows(s,lo,hi){
  const ids=[];
  for(let i=lo;i<hi;i++){
    if(!s.cache[i]&&!s.pending.has(i)){s.pending.add(i);ids.push(s.index[i][0]);}
  }
  if(!ids.length)return;
  try{
    const rows=await call("read",{id:s.chat.id,ids},s.stop.signal);
    if(s!==current)return;
    for(const m of rows){
      const i=s.byId.get(m.id);s.cache[i]=m;s.received++;
      if(m.guid)s.refs.set(m.guid,i);
    }
    for(const id of ids){
      const i=s.byId.get(id);
      if(!s.cache[i]){
        s.cache[i]={id,time:s.index[i][1],kind:"unavailable",author:"Unavailable",text:"[Record changed. Refresh to recheck.]",files:[]};
        s.received++;
      }
    }
    if(hi>=s.lo&&lo<=s.hi)queuePaint(s);
  }finally{for(const id of ids)s.pending.delete(s.byId.get(id));}
}
async function hydrate(s,hi){
  try{
    while(s===current&&hi>0){
      const lo=Math.max(0,hi-480);
      await fetchRows(s,lo,hi);hi=lo;
      if(s===current&&s.waiting)progress(s);
    }
    if(s!==current)return;
    while(s.pending.size&&s===current)await new Promise(r=>setTimeout(r,50));
    if(s!==current)return;
    s.ready=true;
    if(s.waiting)lookup();
    s.nodes.clear();queuePaint(s);
  }catch(e){if(s===current){toast("Background reading stopped. Refresh to retry.");s.failed=true;progress(s);}}
}
function queuePaint(s){
  if(s!==current||s.frame||!s.n)return;
  s.frame=requestAnimationFrame(()=>{s.frame=0;if(s===current)paint(s);});
}
// Keep the first/last records clear of the floating header and search field.
const cap=12000000;
const viewport=()=>Math.max(1,scroll.clientHeight-158);
function metrics(s){
  const total=s.h.sum(s.n),box=viewport();
  const height=Math.min(cap,total),limit=Math.max(0,height-box);
  return {height,limit,scale:limit?Math.max(1,(total-box)/limit):1};
}
function jump(i,alignment="center",select=false){
  const s=current;
  if(!s?.n)return;
  i=clamp(i,0,s.n-1);
  if(select||s.selected!==-1){
    s.selected=select?i:-1;
    s.nodes.clear();
  }
  // The first pass measures the destination. A second pass recenters it when
  // a previously unseen long message changed the estimate above the target.
  for(let pass=0;pass<2;pass++){
    const {height,scale,limit}=metrics(s);
    $("space").style.height=height+"px";
    const y=s.h.sum(i);
    const margin=alignment==="center"?Math.max(0,(viewport()-s.h.sizes[i])/2):0;
    const top=alignment==="end"?limit:clamp(Math.ceil((y-margin)/scale),0,limit);
    if(pass&&Math.abs(top-scroll.scrollTop)<1)break;
    scroll.scrollTop=top;
    paint(s);
  }
}
function paint(s){
  if(!s?.n||s!==current)return;
  const initial=metrics(s),offset=clamp(scroll.scrollTop,0,initial.limit)*initial.scale;
  const bottom=initial.limit-scroll.scrollTop<=1&&initial.limit>0;
  const anchor=s.h.at(offset),inside=offset-s.h.sum(anchor);
  const lo=Math.max(0,anchor-12),hi=Math.min(s.n,s.h.at(offset+scroll.clientHeight)+15);
  const changed=s.remeasure||s.lo!==lo||s.hi!==hi||s.nodes.size===0||
    [...s.nodes].some(([i,n])=>n.stub&&s.cache[i]);
  s.remeasure=false;
  s.lo=lo;s.hi=hi;
  if(changed){
    const next=new Map();
    for(let i=lo;i<hi;i++){
      let n=s.nodes.get(i);
      if(!n||(n.stub&&s.cache[i]))n=row(s,i);
      next.set(i,n);
    }
    // Preserve DOM nodes (and text selection) as the window moves.
    const parent=$("rows");
    if(!s.nodes.size)parent.replaceChildren();
    for(const [i,n] of s.nodes)if(next.get(i)!==n)n.remove();
    let cursor=parent.firstChild;
    for(const n of next.values()){
      if(n===cursor)cursor=cursor.nextSibling;
      else parent.insertBefore(n,cursor);
    }
    s.nodes=next;
    for(const [i,n] of next)if(!n.stub)s.h.change(i,n.getBoundingClientRect().height);
  }
  const m=metrics(s);
  $("space").style.height=m.height+"px";
  if(changed){
    const target=bottom?m.limit:(s.h.sum(anchor)+inside)/m.scale;
    if(Math.abs(scroll.scrollTop-target)>.5)scroll.scrollTop=target;
  }
  const y=clamp(scroll.scrollTop,0,m.limit)*m.scale;
  $("rows").style.transform="translateY("+(s.h.sum(lo)+scroll.scrollTop-y)+"px)";
  const first=s.h.at(y+1),last=s.h.at(y+viewport()-1);
  s.visible=first;
  for(let i=first-1;i<=last+1;i++)s.nodes.get(i)?.loadPhotos?.();
  const pos=scroll.scrollTop>=m.limit-1?s.n-1:first;
  updateRail(s,s.index[pos][1]);
  $("day").querySelector("span").textContent=dayFmt.format(s.index[first][1]);
  if(!s.ready&&!s.failed&&!s.initializing&&[...s.nodes].some(([i,n])=>n.stub&&!s.pending.has(i))&&!s.seek){
    const a=Math.max(0,first-95),b=Math.min(s.n,last+96);
    s.seek=true;
    fetchRows(s,a,b).catch(()=>{if(current===s){s.failed=true;loading("Read failed. Refresh to retry.");}})
      .finally(()=>{s.seek=false;if(s===current&&!s.failed)queuePaint(s);});
  }
}
scroll.addEventListener("scroll",()=>{if(current?.n)queuePaint(current);},{passive:true});
new ResizeObserver(()=>{
  const s=current;if(!s?.n)return;
  const bottom=scroll.scrollHeight-scroll.clientHeight-scroll.scrollTop<3;
  s.nodes.clear();buildRail(s);
  if(bottom&&s.selected===-1)jump(s.n-1,"end");else queuePaint(s);
}).observe(scroll);
$("first").onclick=()=>jump(0,"start");
$("last").onclick=()=>jump(current.n-1,"end");
function highlighted(host,text,q){
  if(!q){host.textContent=text;return;}
  const rx=new RegExp(q.replace(/[.*+?^$()|[\]\\]/g,"\\$&"),"giu");
  let end=0;
  for(const match of text.matchAll(rx)){
    host.append(text.slice(end,match.index),el("mark","",match[0]));end=match.index+match[0].length;
  }
  host.append(text.slice(end));
}
function row(s,i){
  const node=el("div","row"),m=s.cache[i];node.dataset.index=i;
  if(!m){node.stub=true;node.append(el("div","skeleton"));return node;}
  const before=s.cache[i-1],after=s.cache[i+1];
  const day=iso(m.time);
  const separated=!i||day!==iso(s.index[i-1][1])||m.time-s.index[i-1][1]>3600000;
  if(separated){
    const label=day===iso(Date.now())?"Today":day===iso(localDay(iso(Date.now()),-1))?"Yesterday":full.format(m.time);
    node.append(el("div","divider",label+"  "+clock.format(m.time)));
  }
  const sameSender=other=>other&&m.me===other.me&&m.handle===other.handle&&
        m.kind===other.kind&&Math.abs(other.time-m.time)<300000&&day===iso(other.time);
  const card=el("article","message kind-"+m.kind+(m.me?" mine":"")+(s.selected===i?" chosen":""));
  if(sameSender(before))card.classList.add("continued");
  if(!sameSender(after))card.classList.add("tail");
  if(/^(sms|rcs|mms)$/i.test(m.service||s.chat.service))card.classList.add("sms");
  const content=el("section","bubble");
  const time=el("time","",clock.format(m.time));time.title=new Date(m.time).toLocaleString();
  const who=el("b","author",m.author);
  who.title=m.handle||m.author;
  if(m.me||!s.chat.group||sameSender(before))who.className="srOnly";
  if(s.chat.group&&!m.me){
    card.classList.add("fromGroup");
    if(!sameSender(after))card.append(avatar(m.author,[],s.chat.participants.find(p=>p.handle===m.handle)?.portrait));
  }
  card.append(who);
  const target=m.reply||m.associated;
  if(target){
    const key=target.replace(/^(?:p:\d+\/|bp:)/,""),idx=s.refs.get(key);
    const snippet=s.cache[idx]?.text?.slice(0,95);
    const reply=el(idx==null?"div":"button","reply");
    reply.append(icon("reply"),el("span","",snippet|| (m.reply?"Reply":"Related message")));
    if(idx!=null)reply.onclick=()=>jump(idx,"center",true);
    card.append(reply);
  }
  if(m.subject){const sub=el("div","subject");highlighted(sub,m.subject,s.term);content.append(sub);}
  if(m.text){const body=el("div","body");highlighted(body,m.text,s.term);content.append(body);}
  const photos=[];
  for(const f of m.files){
    if(f.kind||/\.(jpe?g|png|gif|webp|heic|heif|avif)$/i.test(f.name)||
       /^image\/(jpeg|png|gif|webp|heic|heif|avif)$/i.test(f.mime)){
      photos.push(f);
    }else{
      const file=el("div","file");file.append(icon("file"),el("span","",f.name));
      file.title="Use Export with attachments to save available files";
      content.append(file);
    }
  }
  if(photos.length){
    const group=el("div","photos"+(photos.length>1?" multiple":""));
    const loaders=photos.map(f=>photoTile(s,group,f));
    card.append(group);
    node.loadPhotos=()=>{node.loadPhotos=null;for(const load of loaders)load();};
  }
  if(content.firstChild)card.append(content);
  if(m.edited)card.append(el("small","edited","Edited"));
  if(m.text){
    const copy=el("button","copy icon");copy.append(icon("copy"));copy.title="Copy text";copy.ariaLabel="Copy text";
    copy.onclick=async()=>{try{await navigator.clipboard.writeText(m.text);toast("Message copied");}catch{toast("Select the message text and press ⌘ C.");}};
    card.append(copy);
  }
  card.append(time);node.append(card);return node;
}
// Web browsers can decode a frame from a small local clip. Keep only the
// reduced still and release the video before processing the next thumbnail.
async function browserPoster(id,signal){
  const blob=await call("video",{id,poster:true},signal);
  const clip=el("video"),url=URL.createObjectURL(blob);
  clip.muted=true;clip.playsInline=true;clip.preload="auto";
  try{
    await new Promise((resolve,reject)=>{
      const fail=()=>finish(new Error("Video preview unavailable"));
      const timeout=setTimeout(fail,3500);
      function finish(error){
        clearTimeout(timeout);
        signal.removeEventListener("abort",fail);
        clip.onerror=clip.onloadedmetadata=clip.onseeked=null;
        if(error)reject(error);else resolve();
      }
      clip.onerror=fail;
      clip.onloadedmetadata=()=>{
        if(!Number.isFinite(clip.duration)||clip.duration<=0)return fail();
        clip.currentTime=Math.min(.5,clip.duration/3);
      };
      clip.onseeked=()=>finish();
      signal.addEventListener("abort",fail,{once:true});
      clip.src=url;
    });
    const frame=el("canvas"),scale=Math.min(1,640/Math.max(clip.videoWidth,clip.videoHeight));
    frame.width=Math.round(clip.videoWidth*scale);frame.height=Math.round(clip.videoHeight*scale);
    frame.getContext("2d").drawImage(clip,0,0,frame.width,frame.height);
    const poster=await new Promise(resolve=>frame.toBlob(resolve,"image/jpeg",.88));
    if(!poster)throw Error("No video frame");
    return {blob:poster,duration:Math.max(1,Math.round(clip.duration))};
  }finally{
    clip.removeAttribute("src");clip.load();URL.revokeObjectURL(url);
  }
}
// Only load thumbnails as their rows enter the viewport. Serialize work so a
// quick scroll can discard detached rows before any files are opened.
function photoTile(s,group,file,g=null){
  const tile=el("div","photoTile");
  const video=file.kind==="video",type=video?"Video":"Photo",scope=g||s;
  if(!g)tile.title=file.name;
  group.append(tile);
  const active=()=>s===current&&tile.isConnected&&!scope.stop.signal.aborted&&(!g||group.nearby);
  const resize=()=>{if(!g){s.remeasure=true;queuePaint(s);}};
  let busy=false;
  function ready(img,duration){
    const button=el("button","enlarge"+(video?" videoTile":""));
    button.setAttribute("aria-label",(video?"Play ":"View ")+file.name+(g?", "+group.title.replaceAll("\n",", "):""));
    button.onclick=()=>preview(s,file,g);
    if(img){
      button.append(img);
      if(!g)tile.style.aspectRatio=clamp(img.naturalWidth/img.naturalHeight,.75,2);
    }
    if(video){
      const badge=el("span","playBadge");
      badge.append(icon("play"));
      if(duration)badge.append(Math.floor(duration/60)+":"+String(duration%60).padStart(2,"0"));
      if(!img){
        if(g)button.classList.add("noPoster");
        else button.append(el("span","videoName",file.name));
      }
      button.append(badge);
    }
    tile.replaceChildren(button);
    resize();
  }
  function schedule(download=false,attempt=0){
    if(!active()||busy)return;
    // Native thumbnails use AVFoundation. Leave large browser movies and
    // the inline transcript on demand until the user asks to play them.
    if(video&&!bridge&&(!g||file.size>16*1024*1024)){ready();return;}
    busy=true;
    tile.recheck=null;
    tile.replaceChildren(download?el("span","","Requesting…"):el("div","tilePlaceholder shimmer"));
    scope.photoQueue=scope.photoQueue.then(async()=>{
      try{
        if(!active())return;
        let {blob,duration}=scope.thumbnails.get(file.id)||{};
        if(!blob){
          const data={id:file.id,video};
          if(bridge){
            const result=await call(download?"downloadPhoto":"thumbnail",data,scope.stop.signal);
            if(result.state!=="ready"){
              if(active())status(result.state,attempt);
              return;
            }
            blob=imageBlob(result);duration=result.duration;
          }else if(video)({blob,duration}=await browserPoster(file.id,scope.stop.signal));
          else blob=await call("preview",data,scope.stop.signal);
          if(blob.size<=1024*1024){
            if(scope.thumbnails.size>=36)scope.thumbnails.delete(scope.thumbnails.keys().next().value);
            scope.thumbnails.set(file.id,{blob,duration});
          }
        }
        if(!active())return;
        const img=el("img");
        img.alt=file.name;
        img.src=URL.createObjectURL(blob);
        try{await img.decode();}finally{URL.revokeObjectURL(img.src);}
        if(!active())return;
        ready(img,duration);
      }catch{
        if(active()){
          if(video&&!bridge)ready();
          else status(download?"failed":"unavailable",attempt);
        }
      }finally{busy=false;}
    });
  }
  function status(state,attempt){
    const labels={
      missing:info.local?type+" not on this Mac"+(g?"":". Open it in Messages, then come back."):type+" missing from this library",
      folder:"Allow access to media",
      cloud:type+" in iCloud",downloading:"Downloading…",failed:"Couldn’t download",
      large:"Photo exceeds 32 MB",unsupported:"Unsupported "+type.toLowerCase()+" format"
    };
    const controls=el("div","photoActions");
    tile.replaceChildren(el("b","",file.name),el("span","",labels[state]||type+" unavailable"),controls);
    function action(label,handler){
      const b=el("button","",label);
      b.onclick=handler;controls.append(b);
    }
    if(state==="folder"&&bridge&&!info.demo){
      action(g?"Allow Access…":"Choose Attachments…",async()=>{
        try{
          if(await call("allowAttachments")){
            info.media=true;
            if(s===current){s.nodes.clear();queuePaint(s);}
            if(g&&g===gallery)document.querySelectorAll("#galleryGrid .photoTile").forEach(t=>t.recheck?.());
          }
        }catch(e){toast(e.message);}
      });
      tile.recheck=()=>schedule();
    }else if(state==="cloud"||state==="failed"){
      action("Download",()=>schedule(true));
    }else if(state==="downloading"&&attempt<6){
      const timer=setTimeout(()=>schedule(false,attempt+1),Math.min(8000,1500*2**attempt));
      scope.stop.signal.addEventListener("abort",()=>clearTimeout(timer),{once:true});
    }else if(state!=="large"&&state!=="unsupported"){
      if(state==="missing"&&info.local){
        action("Open Messages",async()=>{
          s.recheckPhotos=true;
          try{await call("openMessages");}
          catch{s.recheckPhotos=false;toast("Open the attachment in Messages, then try again.");}
        });
      }
      action("Retry",()=>schedule());
      tile.recheck=()=>schedule();
    }
    resize();
  }
  return schedule;
}
function recheckPhotos(){
  if(!current?.recheckPhotos)return;
  current.recheckPhotos=false;
  document.querySelectorAll(".photoTile").forEach(tile=>tile.recheck?.());
}
globalThis.addEventListener?.("focus",recheckPhotos);
async function preview(s,file,g=null){
  const video=file.kind==="video",signal=(g||s).stop.signal;
  try{
    if(video&&bridge){
      await call("playVideo",{id:file.id},signal);
      return;
    }
    const data=await call(video?"video":"preview",{id:file.id},signal);
    if(current!==s||signal.aborted||$("photo").open)return;
    const pic=$(video?"movie":"picture");
    $("picture").hidden=video;$("movie").hidden=!video;
    $("mediaFooter").hidden=!g;
    if(g){
      $("mediaSource").textContent=g.byChat.get(file.chat).title+" · "+dayFmt.format(file.time);
      $("goToMessage").onclick=()=>showMediaMessage(file);
    }
    $("filename").textContent=file.name;
    pic.onerror=()=>{$("photo").close();toast("This format can’t be displayed.");};
    pic.src=URL.createObjectURL(data);$("photo").showModal();
    if(video)pic.play().catch(()=>{});
  }catch{
    if(current===s&&!signal.aborted)toast(video?
      (bridge?"This video is unavailable or unsupported.":"Video unavailable. The browser supports files up to 256 MB."):
      "Preview unavailable. The file may be missing or over 32 MB.");
  }
}
$("photo").onclose=()=>{
  if($("photo").open)return;
  for(const pic of [$("picture"),$("movie")]){
    if(!pic.hasAttribute("src"))continue;
    pic.onerror=null;
    if(pic===$("movie"))pic.pause();
    URL.revokeObjectURL(pic.src);pic.removeAttribute("src");
    if(pic===$("movie"))pic.load();
  }
  $("goToMessage").onclick=null;$("mediaSource").textContent="";
};

function buildRail(s){
  const span=Math.max(1,s.end-s.start);
  const h=rail.clientHeight||460,bins=Math.max(1,Math.floor(h/6));
  s.bins=bins;s.span=span;
  const density=new Uint32Array(bins);
  for(const [,ts] of s.index)density[Math.min(bins-1,Math.floor((ts-s.start)*bins/span))]++;
  const peak=Math.max(1,...density);
  const b=document.createDocumentFragment();
  density.forEach(v=>{
    const item=el("div","bar");item.style.width=(v?12+88*Math.sqrt(v/peak):5)+"%";
    b.append(item);
  });
  $("bars").replaceChildren(b);$("ticks").replaceChildren();
  const first=new Date(s.start),end=new Date(s.end);
  const year=first.getFullYear(),years=end.getFullYear()-year;
  const maxTicks=Math.max(2,Math.floor(h/44));
  const slices=years>=2?years+1:Math.min(maxTicks,Math.max(1,Math.ceil(span/86400000)));
  const ticks=[];
  for(let i=0;i<slices;i+=Math.max(1,Math.ceil(slices/maxTicks))){
    const time=years>=2?Math.max(+first,+new Date(year+i,0,1)):s.start+i*span/Math.max(1,slices-1);
    const label=years>=2?String(year+i):span>180*86400000?month.format(time).split(" ")[0]:short.format(time);
    let fraction=(time-s.start)/span;
    if(ticks.length&&fraction-ticks.at(-1).f<34/h)continue;
    const tick=el("span","tick",label);tick.style.top=100*fraction+"%";
    ticks.push({f:fraction,tick});$("ticks").append(tick);
  }
  s.ticks=ticks;rail.setAttribute("aria-valuemax","100");s.bar=-1;s.railTime=null;
}
function updateRail(s,ms){
  if(s.railTime===ms)return;s.railTime=ms;
  const fraction=(ms-s.start)/s.span,bar=clamp(Math.floor(fraction*s.bins),0,s.bins-1);
  if(bar!==s.bar){
    $("bars").children[s.bar]?.classList.remove("hot");$("bars").children[bar]?.classList.add("hot");s.bar=bar;
  }
  s.ticks.forEach(({tick,f},i)=>tick.classList.toggle("hot",fraction>=f&&fraction<(s.ticks[i+1]?.f??2)));
  $("thumb").style.top=100*fraction+"%";$("position").textContent=month.format(ms);
  rail.setAttribute("aria-valuenow",String(Math.round(fraction*100)));rail.setAttribute("aria-valuetext",dayFmt.format(ms));
}
function scrub(e,seek){
  const s=current;if(!s?.n)return;
  const rect=rail.getBoundingClientRect(),ratio=clamp((e.clientY-rect.top)/rect.height,0,1);
  const i=clamp(lower(s,s.start+s.span*ratio),0,s.n-1);
  $("tip").hidden=false;$("tip").style.top=(ratio*100)+"%";$("tip").textContent=dayFmt.format(s.index[i][1]);
  if(seek)jump(i,i===s.n-1?"end":"start");
}
rail.onpointerdown=e=>{rail.setPointerCapture(e.pointerId);scrub(e,true);};
rail.onpointermove=e=>scrub(e,rail.hasPointerCapture(e.pointerId));
rail.onpointerleave=rail.onpointerup=rail.onpointercancel=()=>{$("tip").hidden=true;};
rail.onkeydown=e=>{
  if(!current?.n||!["ArrowDown","ArrowUp"].includes(e.key))return;
  const s=current;e.preventDefault();
  const step=e.key==="ArrowDown"?1:-1;
  const i=lower(s,s.index[s.visible][1]+s.span/s.bins*step);
  jump(i,"start");
};
$("day").onclick=()=>{
  const s=current;if(!s?.n)return;
  $("date").min=iso(s.start);$("date").max=iso(s.end);$("date").value=iso(s.index[s.visible][1]);
  $("range").textContent=dayFmt.format(s.start)+" – "+dayFmt.format(s.end)+". Shows the first message on or after that day.";
  $("dateDialog").showModal();
};
$("jump").onsubmit=e=>{
  e.preventDefault();const i=lower(current,localDay($("date").value));
  $("dateDialog").close();jump(i,"start",true);
  if(iso(current.index[i][1])!==$("date").value)toast("Showing the next day with messages.");
};
function closeFind(){
  clearTimeout(searchTimer);$("matchTools").hidden=true;$("query").value="";$("results").textContent="";
  if(current){current.term="";current.waiting=false;current.matches=[];current.selected=-1;current.nodes.clear();queuePaint(current);}
}
function find(){
  $("matchTools").hidden=false;$("query").focus();$("query").select();$("prev").disabled=$("next").disabled=!current?.matches.length;
}
$("find").onclick=find;$("closeFind").onclick=closeFind;
let searchTimer;
function progress(s){
  $("results").textContent=s.failed?"Refresh to retry":"Reading "+Math.floor(s.received/s.n*100)+"%";
}
function lookup(){
  const s=current;if(!s?.n)return;
  const term=$("query").value.trim();
  $("matchTools").hidden=!term;
  s.matches=[];s.match=-1;s.waiting=false;s.term=term;s.selected=-1;s.nodes.clear();
  $("prev").disabled=$("next").disabled=true;
  if(!term){$("results").textContent="";queuePaint(s);return;}
  if(!s.ready){s.waiting=true;progress(s);return;}
  const q=term.toLowerCase(),num=q.replace(/\D/g,"");
  for(let i=0;i<s.n;i++){
    const m=s.cache[i];
    if(!m)continue;
    if(m.text?.toLowerCase().includes(q) || m.subject?.toLowerCase().includes(q) ||
       matchesPerson(m.author,q,num) || matchesPerson(m.handle||"",q,num) || m.files.some(f=>f.name.toLowerCase().includes(q))){
      s.matches.push(i);
    }
  }
  if(!s.matches.length){$("results").textContent="No matches";queuePaint(s);return;}
  $("prev").disabled=$("next").disabled=false;
  matchAt(s.matches.length-1);
}
function matchAt(j){
  const s=current,n=s?.matches.length;if(!n)return;
  s.match=(j+n)%n;$("results").textContent=count(s.match+1)+" of "+count(n);
  jump(s.matches[s.match],"center",true);
}
$("query").oninput=()=>{clearTimeout(searchTimer);searchTimer=setTimeout(lookup,170);};
$("prev").onclick=()=>matchAt(current.match-1);
$("next").onclick=()=>matchAt(current.match+1);
$("query").onkeydown=e=>{
  if(e.key==="Enter"){
    clearTimeout(searchTimer);
    if($("query").value.trim()!==current.term)lookup();
    else matchAt(current.match+(e.shiftKey?-1:1));
  }
};
function estimate(){
  const s=current,all=$("scope").value==="all",a=$("from").value,b=$("through").value;
  const bad=a&&b&&a>b;$("download").disabled=!!bad;
  const n=(b?lower(s,localDay(b,1)):s.n)-(a?lower(s,localDay(a)):0);
  $("estimate").textContent=bad?"Choose an end date on or after the start date.":
       all?count(chats.length)+" conversations in one ZIP.":
       count(n)+" records · "+(a||b?"Dates are inclusive.":"Entire conversation.");
  $("download").replaceChildren(icon("download"),"Export "+(all||$("media").checked?"ZIP":$("format").value.toUpperCase()));
}
$("export").onclick=()=>{
  const s=current;if(!s?.n)return;
  $("save").reset();
  $("scope").options[0].textContent=s.chat.title;$("scope").options[0].value=s.chat.id;$("scope").selectedIndex=0;
  $("namesOption").hidden=!useNames;
  $("mediaOption").hidden=$("media").disabled=info?.media===false;
  $("fileHint").hidden=info?.media!==false;
  $("ticket").value=secret;
  estimate();$("exportDialog").showModal();
};
$("save").oninput=estimate;
$("save").onsubmit=async e=>{
  if(!bridge){
    setTimeout(()=>{$("exportDialog").close();$("ticket").value="";},100);
    return;
  }
  e.preventDefault();
  const data={id:$("scope").value,format:$("format").value,media:$("media").checked,
              names:useNames&&$("names").checked,start:$("from").value,end:$("through").value};
  $("exportDialog").close();busy(true);loading("Exporting…");
  try{
    if(await call("export",data))toast("Export saved.");
  }catch(error){toast(error.message);}
  finally{loading();busy(false);}
};
$("keys").onclick=()=>$("shortcuts").showModal();
document.querySelectorAll(".close").forEach(b=>b.onclick=()=>b.closest("dialog").close());
function activate(id){
  if(!$("gate").hidden||document.querySelector("dialog[open]"))return;
  if(viewingMedia()){
    if(id==="find")return focusMediaSearch();
    if(id==="toggle")return sidebar();
    if(id==="export")return $("saveMedia").click();
    if(id==="day"||id==="showTimeline")return;
  }
  if(id==="filter"){
    shell.classList.remove("collapsed");$("filter").focus();$("filter").select();
  }else $(id).click();
}
document.addEventListener("keydown",e=>{
  if(e.defaultPrevented||!$("gate").hidden||document.querySelector("dialog[open]"))return;
  const key=e.key.toLowerCase(),mod=e.metaKey||e.ctrlKey;
  if(mod&&key==="f"){e.preventDefault();activate("find");}
  else if(mod&&e.shiftKey&&key==="g"){e.preventDefault();activate("allMedia");}
  else if(mod&&key==="k"){e.preventDefault();activate("filter");}
  else if(key==="escape"){
    if(!$("options").hidden)options(false);
    else if(e.target===$("filter")&&$("filter").value){e.preventDefault();$("filter").value="";filterLibrary();}
    else if(viewingMedia()){e.preventDefault();escapeMedia();}
    else if(e.target===$("filter")){$("filter").value="";list();scroll.focus();}
    else {closeFind();scroll.focus();}
  }
  else if(!viewingMedia()&&!mod&&!e.altKey&&e.target.tagName!=="INPUT"&&current?.n){
    const actions={home:"first",end:"last",e:"export",j:"day","?":"keys"};
    if(actions[key]){e.preventDefault();$(actions[key]).click();}
  }
});
start();
