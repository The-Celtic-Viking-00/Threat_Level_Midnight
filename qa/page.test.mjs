import {JSDOM} from "jsdom";
import fc from "fast-check";
import fs from "fs";
const html=fs.readFileSync(process.argv[2],"utf8");
function boot(hot){
  const dom=new JSDOM(html.replace(/<link[^>]*>/g,""),{runScripts:"dangerously",pretendToBeVisual:true,beforeParse(w){
    w.matchMedia=()=>({matches:true});w.Element.prototype.scrollIntoView=()=>{};
    w.claude={hot:{data:hot,snapshot(){}} };
    w.onerror=(m)=>{w.__err=m};
  }});
  return dom.window;
}
const RAW=JSON.parse(new JSDOM(html).window.document.getElementById("range-data").textContent);
const NMOD=RAW.modules.length,PLAN=RAW.tiers.reduce((a,t)=>a+t.planned,0);
const ptsOf=t=>RAW.tiers.find(x=>x.id===t).points_per_task;
const MAX=RAW.modules.reduce((a,m)=>a+ptsOf(m.tier)*(m.hunt.length+2),0);
let fails=0;const ok=(c,m)=>{if(!c){fails++;console.log("FAIL",m)}};
// dynamic: basic render and interaction (counts come from the baked data, so new batches need no test edits)
let w=boot({});const d=w.document;
ok(!w.__err,"script error "+w.__err);
ok(d.querySelectorAll("details.mod").length===NMOD,NMOD+" modules render");
ok(d.querySelectorAll(".node.soon").length===PLAN-NMOD,(PLAN-NMOD)+" placeholders");
const NGUIDE=RAW.modules.filter(m=>m.guide).length;
ok(d.querySelectorAll("details.guide").length===NGUIDE,NGUIDE+" guides render");
ok(!NGUIDE||d.querySelector("details.guide pre code").textContent.length>0,"guide queries render as text");
const cb=d.getElementById("F01-t0");cb.checked=true;cb.dispatchEvent(new w.Event("change",{bubbles:true}));
ok(d.getElementById("pts").textContent===String(ptsOf("F")),"ticking a task gives tier points, got "+d.getElementById("pts").textContent);
const n=d.getElementById("F01-n");n.value="<img src=x onerror=alert(1)>";n.dispatchEvent(new w.Event("input",{bubbles:true}));
ok(!d.querySelector("img"),"notes not rendered as markup");
d.getElementById("q").value="zzqqxx-no-match";d.getElementById("q").dispatchEvent(new w.Event("input"));
ok([...d.querySelectorAll("details.mod")].every(x=>x.hidden),"search filters");
// fuzz: hostile saved state via hot data
const evil=fc.oneof(fc.string(),fc.constant("<script>x()</script>"),fc.constant("__proto__"),fc.integer(),fc.double(),fc.constant(Infinity),fc.constant(null));
const modState=fc.record({done:fc.oneof(fc.array(fc.oneof(fc.integer({min:-5,max:20}),evil),{maxLength:30}),evil),notes:fc.oneof(evil,fc.string({maxLength:50000})),hours:evil},{requiredKeys:[]});
const keys=fc.oneof(fc.constantFrom("F01","F02","F20","__proto__","constructor","m01"),fc.string());
await fc.assert(fc.asyncProperty(fc.dictionary(keys,fc.oneof(modState,evil)),async S=>{
  const w=boot({S});const d=w.document;
  if(w.__err)throw new Error("script error: "+w.__err);
  const pts=+d.getElementById("pts").textContent, hrs=+d.getElementById("hrs").textContent;
  if(!(pts>=0&&pts<=MAX))throw new Error("points out of range "+pts);
  if(!Number.isFinite(hrs)||hrs<0)throw new Error("hours invalid "+hrs);
  if(d.querySelector("script:not([src])")&&d.querySelectorAll("script").length>2)throw new Error("injected script");
  if(d.querySelector("img"))throw new Error("injected img");
  for(const el of d.querySelectorAll(".prog")){const [a,b]=el.textContent.split(" ")[0].split("/").map(Number);if(a>b)throw new Error("progress over 100%: "+el.textContent)}
  // let the page finish its async start-up, then free the window (keeps memory flat at 100+ modules)
  await new Promise(r=>setTimeout(r,0));
  w.close();return true;
}),{numRuns:200});
console.log(fails?fails+" checks failed":"all checks passed");
process.exitCode=fails?1:0; // the QA gate reads the exit code, so a failed check must fail the run
