"use strict";

// Search resolves to conversation IDs. A display name never serves as a key.
let gallery;
const galleryMonth=fmt({month:"long",year:"numeric"});
const peopleDialog=$("peopleDialog"),mediaGrid=$("galleryGrid"),galleryViewport=$("galleryViewport");
const galleryView=$("galleryView"),mediaPane=$("mediaPane");
const mediaChat=$("mediaChat"),mediaSearch=$("mediaSearch"),mediaOptions=$("galleryOptions");
const picker=$("conversationPicker"),pickerMenu=$("conversationMenu");
const pickerInput=$("conversationSearch"),pickerList=$("conversationList");
let choices=[],activeChoice=0;

// Bound the popover to the gallery. System select menus expand to the longest
// group title, which can be wider than the entire window.
function conversationLabel(c){
  const person=c.participants[0],handle=person?.handle||c.identifier;
  const known=person?.name&&person.name!==handle;
  const title=!c.group&&known?person.name:c.title;
  const detail=c.group?c.participants.map(p=>p.name).join(", "):handle;
  // A direct match should appear before every group containing that person.
  const named=known||title!==handle||!/^[+\d(]|@/.test(title);
  const rank=c.group?1:named?0:2;
  return {title,detail:detail!==title?detail:"",rank};
}
function allConversationsLabel(){
  return mediaSearch.value.trim()?"All Matches":"All Conversations";
}
function closePicker(){
  pickerMenu.hidden=true;
  $("mediaChatLabel").hidden=mediaChat.hidden=false;
  mediaChat.setAttribute("aria-expanded",false);
  pickerInput.removeAttribute("aria-activedescendant");
  pickerInput.value="";
  pickerList.replaceChildren();
  choices=[];
}
function chooseConversation(c){
  mediaChat.value=c?String(c.id):"";
  const {title,detail}=c?conversationLabel(c):{title:allConversationsLabel()};
  $("mediaChatTitle").textContent=mediaChat.title=[title,detail].filter(Boolean).join(" · ");
}
function moreChoices(){
  const start=pickerList.children.length;
  for(let i=start;i<Math.min(start+50,choices.length);i++){
    const {chat,title,detail}=choices[i];
    const row=el("div","conversationOption");
    row.id="conversationChoice"+i;
    row.setAttribute("role","option");
    row.setAttribute("aria-selected",mediaChat.value===(chat?String(chat.id):""));
    row.append(chat?avatar(title,chat.participants,chat.portrait):icon("messages"));
    const text=el("span","choiceText"+(chat?.group?" groupChoice":""));
    text.append(el("b","",title));
    if(detail)text.append(el("small","",detail));
    row.title=[title,detail].filter(Boolean).join(" · ");
    row.append(text,icon("check"));
    row.onmousedown=e=>e.preventDefault();
    row.onclick=()=>{
      chooseConversation(chat);
      closePicker();mediaChat.focus();
      startGallery(null,gallery.kind);
    };
    pickerList.append(row);
  }
}
function highlightChoice(index){
  if(index<0||index>=choices.length)return;
  if(index>=pickerList.children.length)moreChoices();
  pickerList.children[activeChoice]?.classList.remove("active");
  activeChoice=index;
  const row=pickerList.children[index];
  row.classList.add("active");
  pickerInput.setAttribute("aria-activedescendant",row.id);
  row.scrollIntoView({block:"nearest"});
}
function searchChoices(){
  const matches=matchingChats(pickerInput.value,matchingChats(mediaSearch.value));
  const collator=new Intl.Collator(undefined,{numeric:true,sensitivity:"base"});
  choices=matches.map(chat=>({chat,...conversationLabel(chat)}))
    .sort((a,b)=>a.rank-b.rank||collator.compare(a.title,b.title));
  if(!pickerInput.value.trim())choices.unshift({title:allConversationsLabel()});
  pickerList.replaceChildren();
  pickerList.scrollTop=0;
  pickerInput.removeAttribute("aria-activedescendant");
  if(!choices.length){pickerList.append(el("div","noChoices","No matching conversations"));return;}
  moreChoices();highlightChoice(0);
}
mediaChat.onmousedown=e=>{if(!pickerMenu.hidden)e.preventDefault();};
mediaChat.onclick=()=>{
  if(!pickerMenu.hidden){closePicker();return;}
  mediaChat.setAttribute("aria-expanded",true);
  $("mediaChatLabel").hidden=mediaChat.hidden=true;
  pickerMenu.hidden=false;
  pickerInput.focus();searchChoices();
};
$("pickerBack").onclick=()=>{closePicker();mediaChat.focus();};
pickerInput.oninput=searchChoices;
pickerInput.onkeydown=e=>{
  if(e.key==="ArrowDown"||e.key==="ArrowUp"){
    e.preventDefault();highlightChoice(activeChoice+(e.key==="ArrowDown"?1:-1));
  }else if(e.key==="Enter"){
    e.preventDefault();
    if(choices.length)pickerList.children[activeChoice].click();
  }
};
picker.onkeydown=e=>{
  if(!pickerMenu.hidden&&e.key==="Escape"){
    e.preventDefault();e.stopPropagation();closePicker();mediaChat.focus();
  }
};
pickerList.onscroll=()=>{
  if(pickerList.scrollTop+pickerList.clientHeight>=pickerList.scrollHeight-100)moreChoices();
};

function resetMediaFilters(){
  mediaSearch.value=$("mediaStart").value=$("mediaEnd").value="";
  $("mediaDate").value="any";$("mediaDates").hidden=true;
  $("mediaDirection").value="all";
  closePicker();
  chooseConversation(null);
}
function expandMediaFilters(open){
  mediaOptions.hidden=!open;
  $("toggleMediaFilters").setAttribute("aria-expanded",open);
  if(open)mediaChat.focus({preventScroll:true});
  else closePicker();
}
$("toggleMediaFilters").onclick=()=>expandMediaFilters(mediaOptions.hidden);
function finishFiltering(){
  expandMediaFilters(false);
  $("toggleMediaFilters").focus({preventScroll:true});
}
$("doneFiltering").onclick=finishFiltering;
function dismissFilters(e){
  if(!mediaOptions.hidden&&!mediaOptions.contains(e.target)&&!$("toggleMediaFilters").contains(e.target))
    expandMediaFilters(false);
}
document.addEventListener("pointerdown",dismissFilters);
document.addEventListener("focusin",e=>{
  // WebKit may focus an ancestor when a button is pressed.
  if(!e.target.contains(mediaOptions))dismissFilters(e);
});
$("clearMedia").onclick=()=>{
  resetMediaFilters();
  finishFiltering();
  startGallery(null,"all");
};
$("mediaSort").onchange=()=>{
  if(gallery)startGallery(null,gallery.kind,0,gallery.selection);
};
mediaOptions.onchange=e=>{
  if(!gallery||e.target===pickerInput)return;
  if(e.target===$("mediaDate")){
    const period=e.target.value;
    $("mediaDates").hidden=period!=="custom";
    const today=iso(Date.now());
    $("mediaStart").value=period==="year"?today.slice(0,4)+"-01-01":
      ["7","30"].includes(period)?iso(localDay(today,1-Number(period))):"";
    $("mediaEnd").value=$("mediaStart").value?today:"";
  }
  startGallery(null,gallery.kind);
};
function focusMediaSearch(){
  if(narrow.matches)shell.classList.add("collapsed");
  expandMediaFilters(false);
  galleryView.classList.add("searchingMedia");
  mediaSearch.focus();mediaSearch.select();
}
function finishMediaSearch(){
  galleryView.classList.remove("searchingMedia");
  galleryViewport.focus({preventScroll:true});
}
$("findMedia").onclick=focusMediaSearch;
$("endMediaSearch").onclick=finishMediaSearch;
mediaSearch.onkeydown=e=>{
  if(e.key==="Enter"||e.key==="Escape"){
    e.preventDefault();
    if(e.key==="Escape"&&mediaSearch.value){mediaSearch.value="";mediaSearch.oninput();}
    else finishMediaSearch();
  }
};
mediaSearch.oninput=()=>{
  chooseConversation(null);
  if(gallery)startGallery(null,gallery.kind,160);
};

function galleryQuery(chat,kind){
  if(chat)return {request:{chat:chat.id,kind},byChat:new Map([[chat.id,chat]])};
  const term=mediaSearch.value.trim(),selected=mediaChat.value;
  const matches=selected?chats.filter(c=>c.id===Number(selected)):matchingChats(term);
  const sort=$("mediaSort").value,direction=$("mediaDirection").value;
  const start=$("mediaStart").value,end=$("mediaEnd").value;
  const filters=[selected,direction!=="all",start||end].filter(Boolean).length;
  $("mediaFilterCount").hidden=!filters;
  $("mediaFilterCount").textContent=filters;
  $("clearMedia").hidden=!(term||filters||kind!=="all");
  const summary=selected?[conversationLabel(matches[0]).title]:term?["“"+term+"”"]:[];
  if(direction!=="all")summary.push(direction==="sent"?"Sent":"Received");
  const range=$("mediaDate");
  if(!["any","custom"].includes(range.value))summary.push(range.selectedOptions[0].textContent);
  else if(start&&start===end)summary.push(dayFmt.format(localDay(start)));
  else if(start&&end)summary.push(short.format(localDay(start))+" – "+dayFmt.format(localDay(end)));
  else{
    if(start)summary.push("From "+dayFmt.format(localDay(start)));
    if(end)summary.push("Through "+dayFmt.format(localDay(end)));
  }
  $("galleryScope").textContent=$("galleryScope").title=summary.join(" · ")||"Across all conversations";

  // Send exact IDs for selective searches. For broad matches, stay within
  // SQLite's parameter limit and use the same ID map on every result page.
  const byChat=new Map(matches.map(c=>[c.id,c]));
  const scope=selected?Number(selected):term&&byChat.size<=500?[...byChat.keys()]:"all";
  return {request:{chat:scope,kind,sort,direction,start,end},byChat,summary,term,
    sized:sort==="largest"||sort==="smallest",filtered:!!(term||filters||kind!=="all")};
}

function showGallery(chat){
  resetMediaFilters();
  expandMediaFilters(false);
  $("mediaSort").value="newest";
  $("clearMedia").hidden=true;
  $("galleryActions").hidden=$("galleryTools").hidden=$("mediaSearchBox").hidden=!!chat;
  $("galleryTitle").classList.toggle("srOnly",!chat);
  $("contactDetails").open=false;
  $("contactDetails").hidden=$("pin").hidden=$("chatSummary").hidden=!chat;
  $("galleryScope").hidden=!!chat;
  $("peopleTitle").textContent=chat?.title||"All Media";
  $("galleryPortrait").replaceChildren();
  if(chat)$("galleryPortrait").append(avatar(chat.title,chat.participants,chat.portrait));
  galleryView.classList.remove("searchingMedia");
  if(chat){
    peopleDialog.classList.remove("compactGallery","fewItems");
    peopleDialog.append(galleryView);
    contactDetails(chat);
    peopleDialog.showModal();
  }else{
    // Keep the virtualized transcript laid out so its scroll anchor survives.
    mediaPane.append(galleryView);
    $("content").inert=true;
    mediaPane.hidden=false;
    refreshSelection();
    galleryViewport.focus({preventScroll:true});
  }
  startGallery(chat,"all");
}
function refreshMedia(){
  // Contacts and Refresh from Disk can replace every chat while the pane is open.
  const selected=chats.find(c=>c.id===Number(mediaChat.value));
  chooseConversation(selected);
  if(!pickerMenu.hidden)searchChoices();
  startGallery(null,gallery.kind);
}
function clearGallery(){
  clearTimeout(gallery?.timer);
  gallery?.stop.abort();
  gallery?.observer?.disconnect();
  gallery=null;
  mediaGrid.replaceChildren();
  delete mediaGrid.dataset.items;
  $("moreMedia").hidden=true;
  $("galleryNotice").hidden=true;
  $("galleryNotice").replaceChildren();
  $("gallerySkeleton").hidden=true;
  galleryViewport.setAttribute("aria-busy",false);
  $("galleryStatus").replaceChildren();
}
function resetGallery(){
  clearGallery();
  expandMediaFilters(false);
  resetMediaFilters();
  $("galleryScope").textContent=$("galleryScope").title="";
  $("members").replaceChildren();
  $("galleryPortrait").replaceChildren();
  $("peopleTitle").textContent="";
}
peopleDialog.onclose=()=>{
  // A queued close event can arrive after the gallery has moved to the main pane.
  if(!peopleDialog.open&&!viewingMedia())resetGallery();
};
function leaveMedia(){
  resetGallery();
  mediaPane.hidden=true;
  $("content").inert=false;
  refreshSelection();
}
function startGallery(chat,kind,delay=0,selection=null){
  const reset=gallery?.selection&&!selection&&!chat;
  const lost=reset&&gallery.selection.size;
  clearGallery();
  const g=gallery={chat,kind,before:null,selection:reset?new Map():selection,cells:[],
    stop:new AbortController(),thumbnails:new Map(),photoQueue:Promise.resolve(),total:0};
  if(lost)toast("Selection cleared for the new filters.");
  updateGalleryActions(g);
  for(const b of $("mediaFilters").children)b.setAttribute("aria-pressed",b.dataset.kind===kind);
  galleryViewport.scrollTop=0;
  showPlaceholders(g);
  if(delay)g.timer=setTimeout(()=>beginGallery(g),delay);
  else beginGallery(g);
}
function beginGallery(g){
  Object.assign(g,galleryQuery(g.chat,g.kind));
  const {start,end}=g.request;
  const invalidDates=!!(start&&end&&localDay(start)>localDay(end));
  $("mediaDateError").hidden=!invalidDates;
  $("mediaEnd").setAttribute("aria-invalid",invalidDates);
  if(invalidDates){
    hidePlaceholders();
    $("galleryStatus").className="emptyGallery";
    $("galleryStatus").append(icon("calendar"),el("b","","Check the date range"),
      el("span","","The start date must be on or before the end date."));
    return;
  }
  // Only decode the visible grid and one nearby row. Discard distant images
  // to bound memory while retaining the positions of already browsed items.
  g.observer=new IntersectionObserver(entries=>{
    if(g!==gallery)return;
    for(const {target,isIntersecting} of entries){
      if(target===$("moreMedia")){
        if(isIntersecting&&!target.hidden)loadGallery(g);
        continue;
      }
      target.nearby=isIntersecting;
      if(isIntersecting)target.loadTile();
      else if(!target.contains(document.activeElement))target.querySelector(".photoTile").replaceChildren();
    }
  },{root:galleryViewport,rootMargin:"165px 0px"});
  loadGallery(g);
}
$("mediaFilters").onclick=e=>{
  const kind=e.target.closest("button")?.dataset.kind;
  if(gallery&&kind&&kind!==gallery.kind)startGallery(gallery.chat,kind);
};
$("moreMedia").onclick=()=>loadGallery(gallery);

function showPlaceholders(g){
  const grid=$("gallerySkeleton"),n=g.chat?3:12;
  if(grid.childElementCount!==n){
    grid.replaceChildren();
    for(let i=0;i<n;i++)grid.append(el("i","shimmer"));
  }
  grid.hidden=false;
  galleryViewport.setAttribute("aria-busy",true);
}
function hidePlaceholders(){
  $("gallerySkeleton").hidden=true;
  galleryViewport.setAttribute("aria-busy",false);
}
async function loadGallery(g){
  if(!g||g!==gallery||g.loading)return;
  const more=$("moreMedia"),status=$("galleryStatus");
  g.loading=true;g.observer.unobserve(more);more.hidden=true;
  status.className="";status.replaceChildren();
  showPlaceholders(g);
  try{
    let added=0;
    do{
      const result=await call("gallery",{...g.request,before:g.before},g.stop.signal);
      if(g!==gallery)return;
      const fragment=document.createDocumentFragment();
      let pageCount=0;
      g.before=result.before;
      for(const file of result.items){
        const c=g.byChat.get(file.chat);
        if(!c)continue;
        const monthName=g.sized?null:galleryMonth.format(file.time);
        if(monthName&&g.month!==monthName){
          g.month=monthName;
          fragment.append(el("h3","",monthName));
        }
        fragment.append(galleryItem(g,c,file));pageCount++;
      }
      mediaGrid.append(fragment);g.total+=pageCount;added+=pageCount;
    }while(g.before!==null&&added<24);
    if(!g.chat&&g.before===null&&g.total<=3)mediaGrid.dataset.items=g.total;
    updateGalleryActions(g);
    if(g.chat&&g.kind==="all"&&g.before===null){
      peopleDialog.classList.toggle("compactGallery",g.total<=3);
      peopleDialog.classList.toggle("fewItems",!!g.chat&&g.total<=2);
    }
    status.replaceChildren();
    if(!g.total){
      const what=g.kind==="video"?"videos":g.kind==="photo"?"photos":"photos or videos";
      status.className="emptyGallery";
      status.append(icon("photos"),el("b","","No "+what),el("span","",
        g.chat?"No matching attachments in this conversation.":g.filtered?
          "Try a different search or clear your filters.":"No matching attachments in this library."));
    }
    if(g.before!==null){
      more.hidden=false;more.textContent="Show More";
      g.observer.observe(more);
    }
  }catch{
    if(g===gallery){
      updateGalleryActions(g);
      status.textContent="Couldn’t load shared media.";
      more.hidden=false;more.textContent="Try Again";
    }
  }finally{
    g.loading=false;
    if(g===gallery)hidePlaceholders();
  }
}

function mediaSize(bytes){
  if(!(bytes>0))return "Size unknown";
  const scale=Math.min(4,Math.floor(Math.log10(bytes)/3));
  return (bytes/1000**scale).toLocaleString(undefined,{maximumFractionDigits:1})+" "+["B","KB","MB","GB","TB"][scale];
}
function galleryItem(g,chat,file){
  const cell=el("div","mediaItem");
  const sender=chat.group&&!file.me&&file.author;
  const label=sender||chat.title;
  const member=sender?chat.participants.find(p=>p.handle===file.handle):null;
  const stamp=dayFmt.format(file.time)+" · "+clock.format(file.time);
  const size=g.sized?mediaSize(file.size):null;
  cell.title=[label,sender?chat.title:null,stamp,size,file.name].filter(Boolean).join("\n");
  cell.loadTile=photoTile(current,cell,file,g);
  if(!g.chat||chat.group){
    const caption=el("div","mediaCaption");
    const token=sender?member?.portrait:chat.group?null:chat.portrait||chat.participants[0]?.portrait;
    if(token)caption.append(avatar(label,[],token));
    const text=el("span","",label);
    if(size)text.append(el("small","mediaSize",size));
    caption.append(text);
    cell.append(caption);
  }
  const locate=el("button","locate icon");
  locate.append(icon("messages"));locate.title="Show in Conversation";
  locate.setAttribute("aria-label","Show in conversation with "+chat.title+", "+stamp);
  locate.onclick=()=>showMediaMessage(file);
  cell.append(locate);
  if(!g.chat)enableSelection(g,cell,file);
  g.observer.observe(cell);
  return cell;
}

function updateGalleryActions(g){
  const picking=!!g.selection;
  galleryView.classList.toggle("selecting",picking);
  if(g.chat)return;
  const selected=g.selection?.size||0;
  $("selectMedia").disabled=!g.total&&!picking;
  $("selectMedia").textContent=picking?"Cancel":"Select";
  $("selectMedia").setAttribute("aria-pressed",picking);
  $("saveMedia").disabled=!g.total||(picking&&!selected);
  const label=picking?"Save Selected":g.filtered?"Export Matches":"Export All";
  $("saveMediaLabel").textContent=label+(bridge?"…":" as ZIP");
  $("saveMedia").title=$("saveMediaLabel").textContent;
  const parts=[...(g.summary||[])];
  if(picking)parts.unshift(count(selected)+" selected");
  else if(g.request&&g.before===null)parts.unshift(count(g.total)+(g.total===1?" item":" items"));
  $("galleryScope").textContent=$("galleryScope").title=parts.join(" · ")||"Across all conversations";
}
function setSelecting(g,enabled){
  g.selection=enabled?new Map():null;
  g.anchor=null;
  for(const cell of g.cells){
    cell.querySelector(".photoTile").inert=enabled;
    cell.querySelector(".pickMedia").setAttribute("aria-pressed",false);
  }
  updateGalleryActions(g);
}
$("selectMedia").onclick=()=>setSelecting(gallery,!gallery.selection);
function escapeMedia(){
  if(narrow.matches&&!shell.classList.contains("collapsed"))shell.classList.add("collapsed");
  else if(!pickerMenu.hidden){closePicker();mediaChat.focus();}
  else if(!mediaOptions.hidden)finishFiltering();
  else if(galleryView.classList.contains("searchingMedia"))finishMediaSearch();
  else if(gallery?.selection)setSelecting(gallery,false);
  else{leaveMedia();scroll.focus({preventScroll:true});}
}
function enableSelection(g,cell,file){
  const index=g.cells.length,button=el("button","pickMedia");
  cell.share=[file.chat,file.message,file.id];
  cell.shareKey=cell.share.join("/");
  g.cells.push(cell);
  button.setAttribute("aria-label","Select "+cell.title.replaceAll("\n",", "));
  button.setAttribute("aria-pressed",!!g.selection?.has(cell.shareKey));
  button.append(icon("check"));
  cell.querySelector(".photoTile").inert=!!g.selection;
  cell.append(button);
  function toggle(range){
    if(!g.selection)setSelecting(g,true);
    const start=range?g.anchor??index:index;
    const add=range||!g.selection.has(cell.shareKey);
    for(let i=Math.min(start,index);i<=Math.max(start,index);i++){
      const target=g.cells[i];
      if(add)g.selection.set(target.shareKey,target.share);
      else g.selection.delete(target.shareKey);
      target.querySelector(".pickMedia").setAttribute("aria-pressed",add);
    }
    g.anchor=index;
    updateGalleryActions(g);
  }
  button.onclick=e=>toggle(e.shiftKey);
  cell.addEventListener("click",e=>{
    if(!g.selection&&(e.metaKey||e.ctrlKey)&&e.target.closest(".enlarge")){
      e.preventDefault();e.stopPropagation();toggle(false);button.focus();
    }
  },true);
}

function mediaProgress(copied,skipped,total){
  const bar=$("mediaBar");
  bar.max=total;bar.value=copied+skipped;
  $("mediaCounts").textContent=count(copied+skipped)+" of "+count(total)+" items";
}
$("stopMedia").onclick=()=>{
  $("stopMedia").disabled=true;
  $("stopMedia").textContent="Stopping…";
  call("stopMediaExport").catch(()=>{$("stopMedia").disabled=false;});
};
$("mediaSaving").oncancel=e=>{e.preventDefault();$("stopMedia").click();};
function saveReport(result){
  clearTimeout(timer);
  const note=$("galleryNotice"),{saved,skipped,failed,stopped}=result;
  let text=(stopped?"Stopped. ":"")+count(saved)+(saved===1?" file saved.":" files saved.");
  if(skipped)text+=" "+count(skipped)+" unavailable locally.";
  if(failed)text+=" Couldn’t finish. Check folder permissions and free space.";
  note.replaceChildren(el("span","",text));
  if(saved){
    const show=el("button","","Show in Finder");
    show.onclick=()=>call("showMediaFolder").catch(()=>toast("Couldn’t open the folder."));
    note.append(show);
  }
  const close=el("button","icon");
  close.setAttribute("aria-label","Dismiss");close.append(icon("x"));
  close.onclick=()=>note.hidden=true;
  note.append(close);note.hidden=false;
}
$("saveMedia").onclick=async()=>{
  const g=gallery;
  if(!g?.total||g.chat||g.selection?.size===0)return;
  const data={...g.request,mode:g.selection?"selected":"matches"};
  if(g.selection)data.selection=[...g.selection.values()];
  // Include every matched conversation when search used client-side ID filtering.
  if(g.term&&data.chat==="all")data.chat=[...g.byChat.keys()];
  if(!bridge){
    $("mediaToken").value=secret;
    $("mediaPayload").value=JSON.stringify(data);
    $("mediaDownload").submit();
    $("mediaToken").value=$("mediaPayload").value="";
    return;
  }
  try{
    if(!info.media){
      if(!await call("allowAttachments")||gallery!==g)return;
      info.media=true;
      mediaGrid.querySelectorAll(".photoTile").forEach(tile=>tile.recheck?.());
    }
    $("mediaCounts").textContent="Preparing originals…";
    $("mediaBar").removeAttribute("value");
    $("stopMedia").disabled=false;$("stopMedia").textContent="Stop";
    $("mediaSaving").showModal();
    const result=await call("exportMedia",data);
    if(!result||g!==gallery)return;
    if(!result.stopped&&!result.failed&&!result.skipped&&g.selection)setSelecting(g,false);
    saveReport(result);
  }catch(error){toast(error.message);}
  finally{if($("mediaSaving").open)$("mediaSaving").close();}
};

function showMediaMessage(file){
  const chat=gallery?.byChat.get(file.chat);
  if(!chat)return;
  if($("photo").open)$("photo").close();
  if(peopleDialog.open)peopleDialog.close();
  if($("filter").value){$("filter").value="";filterLibrary();}
  if(narrow.matches)shell.classList.add("collapsed");
  openChat(chat,file.message,"",true);
}
