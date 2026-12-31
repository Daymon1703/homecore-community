/* Browser-independent JS smoke: exercise actual UI helpers with a minimal DOM/Canvas stand-in. */
const vm=require('vm'),fs=require('fs'),assert=require('assert');
const els=new Map();
function make(id){
 const classes=new Set();const attrs={};
 return {id,dataset:{},textContent:'—',clientWidth:320,style:{},classList:{add(x){classes.add(x)},remove(x){classes.delete(x)},contains(x){return classes.has(x)},toggle(x,on){if(on===undefined)on=!classes.has(x);on?classes.add(x):classes.delete(x)}},setAttribute(k,v){attrs[k]=v},getAttribute(k){return attrs[k]},addEventListener(){},getContext(){return new Proxy({},{get:(t,k)=>t[k]||(()=>{}),set:(t,k,v)=>(t[k]=v,true)})}};
}
const get=id=>{if(!els.has(id))els.set(id,make(id));return els.get(id)};
const body=get('body'),themeButtons=['violet','ocean','jade','cobalt','graphite'].map(x=>{const e=make(x);e.dataset.color=x;return e});
let frame=0,cancels=0;const media={matches:false,addEventListener(){}};
const doc={body,hidden:false,querySelector:()=>({content:'testtoken'}),getElementById:get,querySelectorAll:q=>q==='[data-color]'?themeButtons:[],addEventListener(){},createElement:()=>make('node')};
const window={innerWidth:1000,innerHeight:650,devicePixelRatio:1,matchMedia:()=>media,addEventListener(){},scrollTo(){}};
const prefs=new Map();const ctx=vm.createContext({document:doc,window,console,Intl,Date,Math,Number,performance:{now:()=>1000},getComputedStyle:()=>({getPropertyValue:()=> '100,110,120'}),localStorage:{getItem:k=>prefs.get(k)??null,setItem:(k,v)=>prefs.set(k,v)},requestAnimationFrame:()=>++frame,cancelAnimationFrame:()=>cancels++,setInterval:()=>0,setTimeout:()=>0,Headers,fetch:()=>new Promise(()=>{})});
vm.runInContext(fs.readFileSync('web/app.js','utf8'),ctx);
vm.runInContext("ring('cpuRing',19);metricReadout('cpu',19);ring('ramRing',43.2);metricReadout('ram',43.2);ring('diskRing',null);theme('amber'); if(document.body.dataset.theme!=='cobalt')throw Error('legacy amber mapping');theme('berry');motion(true)",ctx);
assert.strictEqual(get('cpuRing').getAttribute('stroke-dasharray'),'19 81');
assert.strictEqual(get('cpu').textContent,'19');assert.strictEqual(get('ram').textContent,'43,2');
assert.strictEqual(get('diskRing').getAttribute('stroke-dasharray'),'0 100');
assert.strictEqual(body.dataset.theme,'graphite');assert(body.classList.contains('motion-off'));
assert.strictEqual(vm.runInContext('ambientFrame',ctx),0);assert(cancels>0);
assert.notStrictEqual(get('nodeClock').textContent,'—');
vm.runInContext("setAutoTheme(true);go('infra')",ctx);assert.strictEqual(body.dataset.theme,'cobalt');
vm.runInContext("go('storage')",ctx);assert.strictEqual(body.dataset.theme,'graphite');
vm.runInContext("go('budget')",ctx);assert.strictEqual(body.dataset.theme,'jade');
vm.runInContext("go('agents')",ctx);assert.strictEqual(body.dataset.theme,'violet');
vm.runInContext("go('media')",ctx);assert.strictEqual(body.dataset.theme,'ocean');
vm.runInContext("selectManual('cobalt');go('budget')",ctx);assert.strictEqual(body.dataset.theme,'cobalt');assert.strictEqual(get('autoTheme').getAttribute('aria-pressed'),'false');assert.strictEqual(prefs.get('homecore-auto-theme-v112'),'off');assert.strictEqual(prefs.get('homecore-theme-v11'),'cobalt');
vm.runInContext("setAutoTheme(true)",ctx);assert.strictEqual(body.dataset.theme,'jade');assert.strictEqual(get('autoTheme').getAttribute('aria-pressed'),'true');assert.strictEqual(prefs.get('homecore-auto-theme-v112'),'on');
console.log('PASS: all previous UI helpers and section auto themes, manual override and resuming automatic mode.');
vm.runInContext("go('knowledge')",ctx);assert.strictEqual(body.dataset.theme,'cobalt');
vm.runInContext("markBrain('infra','running');markBrain('infra','success')",ctx);
assert.strictEqual(get('brainStatus').textContent,'Infrastructure · завершён');
assert.strictEqual(vm.runInContext('brainRuns.success',ctx),1);
assert.strictEqual(vm.runInContext('brainRuns.error',ctx),0);
console.log('PASS: brain reflects explicit agent transitions, knowledge theme.');
