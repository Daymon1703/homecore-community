'use strict';
const $=id=>document.getElementById(id);
const token=document.querySelector('meta[name=homecore-token]').content;
let current=null,role='infra',busy=false,inflight=false;
let ambientFrame=0,ambientLast=0,ambientWidth=0,ambientHeight=0,ambientRatio=1,ambientColor='203,181,255';const ambient=$('ambientCanvas');const ac=ambient.getContext('2d');const reduceMotion=window.matchMedia('(prefers-reduced-motion: reduce)');
const fmt=new Intl.NumberFormat('ru-RU',{maximumFractionDigits:2});
const money=n=>typeof n==='number'?fmt.format(n)+' ₽':'—';
const pct=n=>typeof n==='number'?fmt.format(n)+' %':'—';
const gb=n=>typeof n==='number'?fmt.format(n)+' ГиБ':'—';
const bytes=n=>n>=1024**3?fmt.format(n/1024**3)+' ГиБ':n>=1024**2?fmt.format(n/1024**2)+' МиБ':n>=1024?fmt.format(n/1024)+' КиБ':n+' Б';
const set=(id,v)=>{$(id).textContent=v===null||v===undefined?'—':String(v)};
function notice(msg,err=false){$('notice').hidden=false;$('notice').textContent=msg;$('notice').classList.toggle('error',err);}
async function request(path,options={}){
 const headers=new Headers(options.headers||{});headers.set('X-HomeCore-Token',token);
 const r=await fetch(path,{...options,headers,cache:'no-store'});
 if(!r.ok){let msg='Ошибка '+r.status;try{msg=(await r.json()).error||msg}catch{}throw new Error(msg)}
 return r;
}
async function post(path,data){return (await request(path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)})).json()}
const titles={overview:'Обзор ядра',infra:'Инфраструктура',storage:'Хранилище',knowledge:'База знаний',budget:'Подписки и бюджет',agents:'Диагностика',media:'Медиацентр',iot:'IoT / Arduino'};
const sectionPalette={overview:'graphite',infra:'cobalt',storage:'graphite',knowledge:'cobalt',budget:'jade',agents:'violet',media:'ocean',iot:'jade'};
let currentView='overview',autoTheme=true;
const brainCanvas=$('brainCanvas'),bc=brainCanvas.getContext('2d');
const brainNames={infra:'Infrastructure',storage:'Data Guardian',budget:'Cost Intelligence'};
const brainRuns={success:0,error:0};let brainRole=null,brainState='idle';
const brainPoints=[],brainEdges=[];
for(const side of [-1,1])for(let i=0;i<54;i++){
 const y=1-2*(i+.5)/54,r=Math.sqrt(1-y*y),a=i*2.39996323;
 const x=Math.cos(a)*r,z=Math.sin(a)*r;
 brainPoints.push([side*.47+x*.46,y*.77,z*.58]);
}
for(let i=0;i<brainPoints.length;i++)for(let j=i+1;j<brainPoints.length;j++){
 const a=brainPoints[i],b=brainPoints[j],d=Math.hypot(a[0]-b[0],a[1]-b[1],a[2]-b[2]);
 if(d<.40)brainEdges.push([i,j]);
}
function drawBrain(t){
 if(!bc||currentView!=='overview'||document.hidden)return;
 const w=brainCanvas.clientWidth,h=brainCanvas.clientHeight||230;if(!w||!h)return;
 const ratio=Math.min(window.devicePixelRatio||1,1.25);
 const bw=Math.round(w*ratio),bh=Math.round(h*ratio);
 if(brainCanvas.width!==bw||brainCanvas.height!==bh){brainCanvas.width=bw;brainCanvas.height=bh}
 bc.setTransform(ratio,0,0,ratio,0,0);bc.clearRect(0,0,w,h);
 const moving=!document.body.classList.contains('motion-off')&&!reduceMotion.matches;
 const yaw=moving?Math.sin(t/4300)*.62+.18:.22,tilt=.20;
 const cy=Math.cos(yaw),sy=Math.sin(yaw),ct=Math.cos(tilt),st=Math.sin(tilt);
 const scale=Math.min(w*.41,h*.53);
 const points=brainPoints.map(([x,y,z])=>{const xx=x*cy+z*sy, zz=-x*sy+z*cy,yy=y*ct-zz*st,depth=y*st+zz*ct,q=2.7/(3.1-depth);return [w/2+xx*scale*q,h/2+yy*scale*q,depth]});
 bc.lineWidth=.85;
 for(const [i,j] of brainEdges){const a=points[i],b=points[j];bc.beginPath();bc.strokeStyle='rgba(102,202,255,'+(.18+Math.max(0,(a[2]+b[2])*.14)+(brainState==='running'?.15:0))+')';bc.moveTo(a[0],a[1]);bc.lineTo(b[0],b[1]);bc.stroke()}
 points.forEach(([x,y,z],i)=>{const a=.42+Math.max(0,z*.55),active=brainState==='running'&&i%7===Math.floor(t/150)%7;bc.beginPath();bc.fillStyle=active?'#e1faff':'rgba(155,218,255,'+Math.min(1,a)+')';bc.arc(x,y,active?3:1.35+Math.max(0,z),0,Math.PI*2);bc.fill()});
}
function markBrain(who,state){
 brainRole=who;brainState=state;if(state==='success'||state==='error')brainRuns[state]++;
 $('brainPanel').dataset.state=state;
 set('brainSuccess',brainRuns.success);
 set('brainStatus',brainNames[who]+' · '+({running:'анализ',success:'завершён',error:'ошибка'}[state]||'ожидание'));
 document.querySelectorAll('[data-brain-role]').forEach(x=>x.classList.toggle('engaged',x.dataset.brainRole===who&&state==='running'));
 drawBrain(performance.now());
}
function selectAgent(who){if(!brainNames[who])return;role=who;document.querySelectorAll('[data-role]').forEach(y=>y.classList.toggle('selected',y.dataset.role===who));}
document.querySelectorAll('[data-brain-role]').forEach(x=>x.addEventListener('click',()=>{selectAgent(x.dataset.brainRole);go('agents')}));

function go(view){if(!titles[view])return;document.querySelectorAll('.view').forEach(x=>x.hidden=x.id!=='view-'+view);document.querySelectorAll('.nav').forEach(x=>{x.classList.toggle('active',x.dataset.view===view);x.setAttribute('aria-current',x.dataset.view===view?'page':'false')});set('page-title',titles[view]);currentView=view;if(autoTheme)theme(sectionPalette[view],false,true);window.scrollTo({top:0,behavior:'instant'});if(view==='overview'){if(current)drawChart(current.history);drawBrain(performance.now());}if(view==='knowledge'&&current)renderNotes(current);}
document.querySelectorAll('[data-view]').forEach(x=>x.addEventListener('click',()=>go(x.dataset.view)));
document.querySelectorAll('[data-go]').forEach(x=>x.addEventListener('click',()=>go(x.dataset.go)));
function drawAmbient(t){
 if(!ac)return;
 const w=ambientWidth,h=ambientHeight;if(!w||!h)return;
 const sec=t/1000;ac.clearRect(0,0,w,h);
 // Atmospheric luminous strands are decorative, not telemetry.
 for(let i=0;i<5;i++){
  ac.beginPath();ac.lineWidth=1+i*.36;ac.strokeStyle='rgba('+ambientColor+','+(0.075+i*.015)+')';
  for(let x=-15;x<=w+15;x+=22){
   const y=h*(.12+i*.105)+Math.sin(x/w*Math.PI*2+sec*.28+i*.65)*(40+i*6)+Math.sin(x/w*4+sec*.13)*(22+i*3);
   if(x===-15)ac.moveTo(x,y);else ac.lineTo(x,y);
  }ac.stroke();
 }
 for(let i=0;i<28;i++){
  const x=((i*137.5+sec*(i%3+1)*1.8)%w),y=((i*89.2+Math.sin(sec*.25+i)*24+h)%h);
  ac.fillStyle='rgba('+ambientColor+','+(.12+(i%5)*.045)+')';ac.beginPath();ac.arc(x,y,0.65+i%3*.55,0,Math.PI*2);ac.fill();
 }
}
function resizeAmbient(){
 const w=window.innerWidth,h=window.innerHeight;ambientRatio=Math.min(window.devicePixelRatio||1,1.25);ambientWidth=w;ambientHeight=h;
 ambient.width=Math.round(w*ambientRatio);ambient.height=Math.round(h*ambientRatio);if(ac)ac.setTransform(ambientRatio,0,0,ambientRatio,0,0);drawAmbient(performance.now());drawBrain(performance.now());
}
function ambientTick(t){
 if(document.hidden||document.body.classList.contains('motion-off')||reduceMotion.matches){ambientFrame=0;return;}
 if(t-ambientLast>=1000/24){drawAmbient(t);drawBrain(t);ambientLast=t}
 ambientFrame=requestAnimationFrame(ambientTick);
}
function refreshAmbient(){
 if(ambientFrame)cancelAnimationFrame(ambientFrame);ambientFrame=0;
 if(!ac)return;ambientColor=getComputedStyle(document.body).getPropertyValue('--accent-rgb').trim()||'203,181,255';
 resizeAmbient();if(!document.hidden&&!document.body.classList.contains('motion-off')&&!reduceMotion.matches)ambientFrame=requestAnimationFrame(ambientTick);
}
function normalizeTheme(color){if(color==='berry')color='graphite';if(color==='amber')color='cobalt';return ['jade','ocean','cobalt','violet','graphite'].includes(color)?color:'graphite'}
function theme(color,persist=true,animate=false){
 color=normalizeTheme(color);const changed=document.body.dataset.theme!==color;document.body.dataset.theme=color;
 document.querySelectorAll('[data-color]').forEach(x=>{x.classList.toggle('selected',x.dataset.color===color);x.setAttribute('aria-pressed',String(x.dataset.color===color))});
 if(persist)try{localStorage.setItem('homecore-theme-v11',color)}catch{}
 if(changed&&animate&&!document.body.classList.contains('motion-off')&&!reduceMotion.matches){document.body.classList.remove('theme-shift');void document.body.offsetWidth;document.body.classList.add('theme-shift');}
 refreshAmbient();if(current)drawChart(current.history);
}
function displayAutoTheme(){
 const b=$('autoTheme');b.setAttribute('aria-pressed',String(autoTheme));b.classList.toggle('enabled',autoTheme);set('autoTheme',autoTheme?'◈ Автотема: вкл.':'◈ Автотема: выкл.');
}
function setAutoTheme(value){
 autoTheme=Boolean(value);try{localStorage.setItem('homecore-auto-theme-v112',autoTheme?'on':'off')}catch{}
 displayAutoTheme();if(autoTheme)theme(sectionPalette[currentView],false,true);else theme(document.body.dataset.theme,true,false);
}
function selectManual(color){autoTheme=false;try{localStorage.setItem('homecore-auto-theme-v112','off')}catch{}displayAutoTheme();theme(color,true,true);}
document.querySelectorAll('[data-color]').forEach(x=>x.addEventListener('click',()=>selectManual(x.dataset.color)));
$('autoTheme').addEventListener('click',()=>setAutoTheme(!autoTheme));
function motion(off){off=off||reduceMotion.matches;document.body.classList.toggle('motion-off',off);$('motion').setAttribute('aria-pressed',String(!off));set('motion',off?'◈ Эффекты выкл.':'◈ Анимация');try{localStorage.setItem('homecore-motion',off?'off':'on')}catch{}refreshAmbient()}
$('motion').addEventListener('click',()=>motion(!document.body.classList.contains('motion-off')));
try{autoTheme=localStorage.getItem('homecore-auto-theme-v112')!=='off';displayAutoTheme();theme(autoTheme?sectionPalette[currentView]:localStorage.getItem('homecore-theme-v11'),false);motion(localStorage.getItem('homecore-motion')==='off'||reduceMotion.matches)}catch{displayAutoTheme();theme(sectionPalette[currentView],false)}
function updateClock(){if(!document.hidden)set('nodeClock',new Date().toLocaleTimeString('ru-RU',{hour:'2-digit',minute:'2-digit',second:'2-digit'}))}
updateClock();setInterval(updateClock,1000);reduceMotion.addEventListener?.('change',()=>motion(reduceMotion.matches||localStorage.getItem('homecore-motion')==='off'));
function metricReadout(id,n){
 const el=$(id),value=Number.isFinite(n)?fmt.format(n):'—';
 if(el.textContent!==value){el.textContent=value;el.classList.remove('changed');if(!document.body.classList.contains('motion-off')){void el.offsetWidth;el.classList.add('changed')}}
}
function ring(id,n){
 const p=Number.isFinite(n)?Math.min(100,Math.max(0,n)):0;
 $(id).setAttribute('stroke-dasharray',p+' '+(100-p));
}
const stateLabel={running:'АКТИВЕН',present:'ДОСТУПЕН',unavailable:'НЕДОСТУПЕН',unknown:'ОЖИДАНИЕ'};
function el(tag,cls,text){const x=document.createElement(tag);if(cls)x.className=cls;if(text!==undefined)x.textContent=text;return x}
function services(container,items){const rows=[['◈','HomeCore',{state:'running',detail:'Локальный API отвечает'}],['▥','Docker Engine',items.docker],['⌘','WSL',items.wsl],['▷','Jellyfin',items.media]];
 container.replaceChildren(...rows.map(([icon,name,value])=>{let v=value||{state:'unknown',detail:'Проверяем'};let row=el('div','service-row'),info=el('div','service-info');info.append(el('b','',name),el('small','',v.detail));row.append(el('span','',icon),info,el('span','status '+v.state,stateLabel[v.state]||'—'));return row}));
}
function drawChart(history){
 const canvas=$('chart');if(canvas.clientWidth===0)return;const w=canvas.clientWidth,h=180,ratio=Math.min(window.devicePixelRatio||1,2);canvas.width=Math.round(w*ratio);canvas.height=Math.round(h*ratio);const ctx=canvas.getContext('2d');ctx.scale(ratio,ratio);const pad=27,top=10,bottom=h-20;ctx.clearRect(0,0,w,h);ctx.font='11px Segoe UI';ctx.fillStyle=getComputedStyle(document.body).getPropertyValue('--muted');ctx.strokeStyle='#ffffff20';ctx.lineWidth=1;
 [0,25,50,75,100].forEach(v=>{const y=bottom-(bottom-top)*v/100;ctx.beginPath();ctx.moveTo(pad,y);ctx.lineTo(w-7,y);ctx.stroke();ctx.fillText(String(v),2,y+3)});
 const rows=(history||[]).slice(-80);
 for(const [key,color,fill] of [['cpu_pct',getComputedStyle(document.body).getPropertyValue('--accent').trim()||'#cbb5ff','rgba('+ambientColor+',0.14)'],['ram_pct','#8ea7ff','rgba(142,167,255,0.12)']]){
  let segments=[],points=[];rows.forEach((v,i)=>{const a=v[key];if(typeof a!=='number'){if(points.length)segments.push(points);points=[];return;}points.push([pad+(w-pad-7)*(rows.length===1?.5:i/(rows.length-1)),bottom-(bottom-top)*a/100])});if(points.length)segments.push(points);
  for(const seg of segments){if(seg.length>1){let g=ctx.createLinearGradient(0,top,0,bottom);g.addColorStop(0,fill);g.addColorStop(1,'rgba(0,0,0,0)');ctx.fillStyle=g;ctx.beginPath();ctx.moveTo(seg[0][0],bottom);seg.forEach(p=>ctx.lineTo(...p));ctx.lineTo(seg[seg.length-1][0],bottom);ctx.closePath();ctx.fill();}
   ctx.strokeStyle=color;ctx.fillStyle=color;ctx.lineWidth=2;ctx.beginPath();seg.forEach((p,i)=>i?ctx.lineTo(...p):ctx.moveTo(...p));ctx.stroke();
   const last=seg[seg.length-1];ctx.beginPath();ctx.arc(last[0],last[1],3.2,0,Math.PI*2);ctx.fill();
  }
 }
 set('chartInfo',rows.length+' реальных замеров · каждые 15 сек. · текущий сеанс');
}
function row(name,detail,action,label,cls=''){let r=el('div','data-row '+cls),info=el('div');info.append(el('b','',name),el('small','',detail));r.append(info);if(action){const btn=el('button','ghost',label);btn.addEventListener('click',()=>action(btn));r.append(btn)}return r}
function displayRows(id,rows,empty){$(id).replaceChildren(...(rows.length?rows:[el('div','empty',empty)]))}
async function download(name,backup,button){button.disabled=true;try{const r=await request((backup?'/api/backup-download':'/api/download')+'?name='+encodeURIComponent(name));const blob=await r.blob();const a=el('a');a.href=URL.createObjectURL(blob);a.download=name;document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),1000)}catch(e){notice(e.message,true)}finally{button.disabled=false}}
function render(s){
 current=s;const m=s.metrics,sub=s.subscriptions;set('node-os',(m.os||'Не определено')+' · узел 01');set('sampleAt','Замер: '+new Date(m.timestamp*1000).toLocaleTimeString('ru-RU'));metricReadout('cpu',m.cpu_pct);metricReadout('ram',m.ram_pct);metricReadout('disk',m.disk_free_gb);set('monthly',money(sub.monthly_rub));$('cpuBar').value=m.cpu_pct??0;$('ramBar').value=m.ram_pct??0;const diskUsed=m.disk_total_gb>0&&m.disk_free_gb!==null?100*(1-m.disk_free_gb/m.disk_total_gb):null;$('diskBar').value=diskUsed??0;ring('cpuRing',m.cpu_pct);ring('ramRing',m.ram_pct);ring('diskRing',diskUsed);
 set('cpuModel',m.cpu_model+' · '+(m.logical_cores??'—')+' потоков');set('ramDetail',gb(m.ram_free_gb)+' свободно из '+gb(m.ram_total_gb));set('diskDetail','Занято '+pct(diskUsed)+' · всего '+gb(m.disk_total_gb));set('subOverview',sub.active_count+' активных записей');set('storageSummary',s.files.length+' файлов · '+s.backups.length+' снимков');
 services($('servicesOverview'),s.services);services($('infraServices'),s.services);drawChart(s.history);
 set('infraOS',m.os);set('infraCPU',m.cpu_model);set('infraCores',m.logical_cores);set('infraRAM',gb(m.ram_total_gb));set('infraSystem',gb(m.system_disk_free_gb));set('rootPath',s.root);
 $('autoBackup').checked=s.auto_backup;set('backupStatus',s.backup_status);displayRows('filesList',s.files.map(x=>row(x.name,bytes(x.size)+' · '+x.modified.replace('T',' '),b=>download(x.name,false,b),'Скачать')),'Нет файлов. Добавь первый файл.');displayRows('backupList',s.backups.slice().reverse().map(x=>row(x.name,bytes(x.size)+' · '+x.modified.replace('T',' '),b=>download(x.name,true,b),'Скачать')),'Снимков пока нет.');
 set('budgetMonthly',money(sub.monthly_rub));set('budgetAnnual',money(sub.annual_rub));set('budgetDue',sub.rows.filter(x=>x.active&&x.days_until>=0&&x.days_until<=7).length);
 displayRows('subscriptionList',sub.rows.map(x=>{const r=row(x.name,money(x.amount)+' / '+(x.cycle==='monthly'?'месяц':'год')+' · '+x.renewal+(x.active?(x.days_until<0?' · дата прошла':x.days_until<=7?' · скоро продление':''):' · отключено в учёте'),x.active?async b=>{if(!confirm('Отключить только эту запись в учёте? Реальная подписка не отменится.'))return;b.disabled=true;try{await post('/api/subscriptions/disable',{id:x.id});await refresh();notice('Запись отключена')}catch(e){notice(e.message,true)}finally{b.disabled=false}}:null,'Отключить',x.active&&x.days_until>=0&&x.days_until<=7?'due':'');if(x.active){const renew=el('button','ghost','Изменить дату');renew.addEventListener('click',async()=>{const value=prompt('Следующая дата продления (ГГГГ-ММ-ДД)',x.renewal);if(value===null)return;renew.disabled=true;try{await post('/api/subscriptions/renew',{id:x.id,renewal:value});await refresh();notice('Дата обновлена.')}catch(e){notice(e.message,true)}finally{renew.disabled=false}});r.insertBefore(renew,r.lastElementChild)}return r}),'Пока нет подписок.');
 renderNotes(s);set('brainAttempts',0);set('payloadPreview',JSON.stringify(s.privacy,null,2));set('mediaState',s.services.media?.detail||'Статус не определён');
}
function renderNotes(s){
 const notes=s.notes||[];if($('knowledgePath').value!==s.knowledge_path)$('knowledgePath').value=s.knowledge_path||'';
 set('noteCount',notes.length);const q=($('noteSearch').value||'').trim().toLocaleLowerCase('ru');
 displayRows('notesList',notes.filter(n=>!q||n.name.toLocaleLowerCase('ru').includes(q)).map(n=>row(n.name,bytes(n.size)+' · '+n.modified.replace('T',' '),async b=>{b.disabled=true;try{const r=await(await request('/api/note?name='+encodeURIComponent(n.name))).json();set('noteTitle',r.name);set('notePreview',r.content)}catch(e){notice(e.message,true)}finally{b.disabled=false}},'Открыть')),'Нет подходящих заметок.');
}
$('noteSearch').addEventListener('input',()=>{if(current)renderNotes(current)});
const noteTemplates={runbook:'# Runbook\n\n## Цель\n\n## Предварительная проверка\n\n## Действия\n\n## Проверка результата\n\n## Откат\n',incident:'# Инцидент\n\n## Симптом\n\n## Факты и время\n\n## Гипотезы\n\n## Решение\n\n## Контроль\n',decision:'# Архитектурное решение\n\n## Контекст\n\n## Варианты\n\n## Решение и аргументы\n\n## Ограничения\n'};
$('noteTemplate').addEventListener('change',()=>{const v=noteTemplates[$('noteTemplate').value];if(v&&(!$('noteContent').value.trim()||confirm('Заменить только черновик формы шаблоном?'))) $('noteContent').value=v;});
$('noteForm').addEventListener('submit',async e=>{e.preventDefault();const f=e.currentTarget,btn=f.querySelector('button');btn.disabled=true;try{const r=await post('/api/notes',Object.fromEntries(new FormData(f)));f.reset();notice('Заметка создана: '+r.name);await refresh()}catch(e){notice(e.message,true)}finally{btn.disabled=false}});
async function refresh(){if(inflight)return;inflight=true;try{const s=await(await request('/api/state')).json();render(s);$('live').classList.remove('off');set('live-text','Локальная связь')}catch(e){$('live').classList.add('off');set('live-text','Связь потеряна');if(!current)notice('Не удалось получить состояние: '+e.message,true)}finally{inflight=false}}
$('upload').addEventListener('click',async()=>{const f=$('fileInput').files[0];if(!f)return notice('Выбери файл.',true);if(f.size>64*1024**2)return notice('Файл превышает лимит 64 МиБ.',true);$('upload').disabled=true;try{await request('/api/upload?name='+encodeURIComponent(f.name),{method:'POST',body:f});$('fileInput').value='';notice('Файл сохранён.');await refresh()}catch(e){notice(e.message,true)}finally{$('upload').disabled=false}});
$('backupMake').addEventListener('click',async()=>{$('backupMake').disabled=true;try{const r=await post('/api/backup',{});notice('Снимок готов: '+r.name);await refresh()}catch(e){notice(e.message,true)}finally{$('backupMake').disabled=false}});
$('autoBackup').addEventListener('change',async()=>{const x=$('autoBackup');x.disabled=true;try{await post('/api/settings',{auto_backup:x.checked});notice(x.checked?'Ежедневные снимки включены при работающей платформе.':'Ежедневные снимки выключены.');await refresh()}catch(e){notice(e.message,true);x.checked=!x.checked}finally{x.disabled=false}});
$('subForm').addEventListener('submit',async e=>{e.preventDefault();const form=e.currentTarget,btn=form.querySelector('button');btn.disabled=true;try{await post('/api/subscriptions',Object.fromEntries(new FormData(form)));form.reset();notice('Подписка добавлена.');await refresh()}catch(err){notice(err.message,true)}finally{btn.disabled=false}});
function power(){const v=['watts','hours','tariff'].map(id=>$(id).value);if(v.some(x=>x===''))return set('powerCost','—');const [w,h,t]=v.map(Number);set('powerCost',[w,h,t].every(Number.isFinite)&&w>=0&&h>=0&&h<=24&&t>=0?money(w/1000*h*30*t):'—')}
['watts','hours','tariff'].forEach(id=>$(id).addEventListener('input',power));
document.querySelectorAll('[data-role]').forEach(x=>x.addEventListener('click',()=>selectAgent(x.dataset.role)));
async function agent(){
 if(busy)return;
 const chosenRole=role;busy=true;markBrain(chosenRole,'running');$('localRun').disabled=true;set('agentMode','РАБОТА');set('agentAnswer','Агент анализирует текущие данные…');
 try{const r=await post('/api/agent',{role:chosenRole,mode:'local'});markBrain(chosenRole,'success');set('agentAnswer',r.answer);set('agentMode','ЛОКАЛЬНЫЕ ПРАВИЛА');notice('Анализ завершён.')}catch(e){markBrain(chosenRole,'error');set('agentMode','ОШИБКА');set('agentAnswer',e.message);notice(e.message,true)}finally{busy=false;$('localRun').disabled=false;await refresh()}}
$('localRun').addEventListener('click',agent);
window.addEventListener('resize',()=>{refreshAmbient();if(current)drawChart(current.history)});document.addEventListener('visibilitychange',()=>{refreshAmbient();if(!document.hidden){updateClock();refresh()}});
refresh();setInterval(()=>{if(!document.hidden)refresh()},15000);
