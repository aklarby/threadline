// Run the viewer logic in Node against a live, synthetic server.
// The DOM stand-in supplies element sizes, without emulating a browser layout engine.
const { test } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const { spawn } = require("node:child_process");
const { setTimeout: delay } = require("node:timers/promises");

class Element {
  constructor(tag) {
    this.tagName = tag.toUpperCase();
    this.children = [];
    this.classList = {add(){}, remove(){}, toggle(){}};
    this.dataset = {};
    this.style = {setProperty(){}};
    this.value = "";
    this.scrollTop = 0;
    this.clientHeight = 660;
    this.options = [{}];
    this.attrs = {};
  }
  select(){}
  reset(){}
  focus(){}
  setAttribute(k,v){this.attrs[k]=String(v);}
  addEventListener(){}
  showModal(){this.open=true;}
  close(){this.open=false;}
  get firstChild(){return this.children[0]||null;}
  get nextSibling(){return this.parent?.children[this.parent.children.indexOf(this)+1]||null;}
  querySelector(){return this.inner ||= new Element("span");}
  getBoundingClientRect(){return {height: this.stub ? 76 : (Number(this.dataset.index)%5 ? 74 : 132),top:0};}
  append(...kids){
    for(const kid of kids) {
      if(kid.fragment)this.append(...kid.children);
      else if(typeof kid==="object")this.insertBefore(kid,null);
      else this.children.push(kid);
    }
  }
  prepend(kid){this.children.unshift(kid);}
  remove(){
    if(this.parent)this.parent.children.splice(this.parent.children.indexOf(this),1);
    this.parent=null;
  }
  insertBefore(kid,ref){
    kid.remove();
    kid.parent=this;
    this.children.splice(ref===null ? this.children.length : this.children.indexOf(ref),0,kid);
  }
  replaceChildren(...kids){this.children=[];this.append(...kids);}
}

async function waitFor(predicate){
  for(let i=0;i<600;i++){
    if(predicate())return;
    await delay(25);
  }
  throw Error("Timed out waiting for synthetic thread");
}

test("jump, variable heights, search, switching chats, and range estimates",async t=>{
  const proc = spawn(process.env.PYTHON || "python3",
    [process.env.THREADLINE_APP || "run.py","view","--demo","--no-browser"],{stdio:["ignore","pipe","inherit"]});
  t.after(()=>proc.kill("SIGINT"));
  let text = "";
  proc.stdout.on("data",b=>text+=b);
  await waitFor(()=>text.includes("Press Control-C"));
  const location = new URL(text.split("\n")[2]);
  const assets = async path=>(await fetch(new URL(path,location))).text();
  const html = await assets("/");
  const nodes = {};
  for(const match of html.matchAll(/<(\w+)[^>]*?\bid="(\w+)"/g))nodes[match[2]]=new Element(match[1]);
  const doc = {
    getElementById:id=>{assert.ok(nodes[id],"Missing "+id);return nodes[id];},
    querySelectorAll:()=>[], querySelector:()=>new Element("div"),
    createElement:tag=>new Element(tag), createElementNS:(_,tag)=>new Element(tag),
    createDocumentFragment:()=>Object.assign(new Element("div"),{fragment:true}),
    addEventListener(){}
  };
  const context = vm.createContext({
    document:doc, location, sessionStorage:{setItem(){}}, history:{replaceState(){}},
    console, setTimeout, clearTimeout, AbortController,
    matchMedia:()=>({matches:false}), ResizeObserver:class{observe(){}},
    requestAnimationFrame:fn=>setTimeout(fn,0),
    fetch:(path,opts)=>fetch(new URL(path,location),{...opts,headers:{...opts.headers,Origin:location.origin}})
  });
  const run=code=>vm.runInContext(code,context);
  run(await assets("/app.js"));
  run(await assets("/gallery.js"));
  await waitFor(()=>run("!!current?.n && !current.initializing"));
  assert.equal(run("current.n"),28461);
  assert.equal(nodes.list.children.length,14);
  assert.ok(run("current.visible")>28400);
  nodes.first.onclick();
  await waitFor(()=>run("!!current.cache[0]"));
  assert.equal(run("current.visible"),0);
  assert.ok(run("current.cache[0].text").includes("window"));
  run("jump(14230,'start')");
  assert.equal(run("current.visible"),14230);
  run("find();$('query').value='observatory';lookup()");
  await waitFor(()=>run("current.ready && current.selected===14230"));
  assert.equal(nodes.results.textContent,"1 of 1");
  assert.ok(nodes.rows.children.length<55);
  assert.equal(nodes.rows.children.filter(c=>!c.stub).length,nodes.rows.children.length);
  for(const i of [285,1,17000,28121,900,2333,20100,500,7]){
    run("jump("+i+",'start')");
    assert.equal(run("current.visible"),i);
    assert.equal(nodes.rows.children.length,run("current.hi-current.lo"));
  }
  run("closeFind()");
  nodes.last.onclick();
  assert.ok(run("current.visible")>28400);
  nodes.export.onclick();
  assert.match(nodes.estimate.textContent,/28,461 records/);
  run("$('from').value=iso(current.end);estimate()");
  assert.match(nodes.estimate.textContent,/11 records/);
  run("openChat(chats[1]);openChat(chats[2])");
  await waitFor(()=>run("current.ready && current.chat.id===3"));
  assert.equal(nodes.name.textContent,"Julian Ross");
  assert.equal(run("current.received"),run("current.n"));
  assert.ok(run("current.cache.every(m=>m.me||m.author==='Julian Ross')"));
});
