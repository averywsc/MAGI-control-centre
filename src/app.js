'use strict';
const $=id=>document.getElementById(id), all=s=>[...document.querySelectorAll(s)], post=msg=>window.chrome.webview.postMessage(msg);
const paths={
search:'M16 16l5 5M18 10.5a7.5 7.5 0 1 1-15 0 7.5 7.5 0 1 1 15 0',
settings:'M10 2h4l.7 2.5 2.1 1.2 2.6-.5 2 3.6-1.9 2v2.4l1.9 2-2 3.6-2.6-.5-2.1 1.2L14 22h-4l-.7-2.5-2.1-1.2-2.6.5-2-3.6 1.9-2v-2.4l-1.9-2 2-3.6 2.6.5 2.1-1.2zM15.5 12a3.5 3.5 0 1 1-7 0 3.5 3.5 0 1 1 7 0',
audio:'M3 9h4l5-5v16l-5-5H3ZM16 8q4 4 0 8M19 5q6 7 0 14',
mute:'M3 9h4l5-5v16l-5-5H3ZM16 9l6 6m0-6-6 6',
full:'M3 9V3h6M15 3h6v6m0 6v6h-6m-6 0H3v-6',
minus:'M4 12h16',square:'M5 5h14v14H5z',x:'M5 5l14 14M19 5 5 19',plus:'M3 12h18M12 3v18',
expand:'M13 4h7v7m0-7-7 7M4 13v7h7m-7 0 7-7',
pulse:'M1 12h5l4-9 4 18 4-9h5',
tasks:'M9 6h12M9 12h12M9 18h12M2 5l1.5 1.5 3-3M2 11l1.5 1.5 3-3M2 17l1.5 1.5 3-3',
rocket:'M3 12V4h8v8ZM15 4h6v6h-6ZM3 16h8v5H3ZM15 14h6v7h-6Z',
edit:'M4 16 17 3l4 4L8 20l-5 1ZM14 6l4 4',
note:'M4 3h16v13l-5 5H4ZM14 21v-6h6M8 8h8m-8 4h5',
timer:'M20 14a8 8 0 1 1-16 0 8 8 0 1 1 16 0M9 2h6m-3 0v4m0 4v4l3 1M18 8l2-3',
person:'M16 7a4 4 0 1 1-8 0 4 4 0 1 1 8 0M4 21v-2q0-5 8-5t8 5v2Z',
power:'M12 2v10M7 5a9 9 0 1 0 10 0',
folder:'M2 6V4h8l3 3h9v13H2ZM2 10h20', calc:'M4 2h16v20H4ZM7 6h10v3H7ZM7 13h1m3.5 0h1m3.5 0h1M7 17h1m3.5 0h1m3.5 0h1',
download:'M12 3v12m-6-6 6 6 6-6M3 16v5h18v-5',
file:'M5 2h9l5 5v15H5ZM14 2v6h5m-11 5h8m-8 4h6',
reset:'M3 4v6h6M3 10a9 9 0 1 1 2 9',
play:'M6 3l14 9-14 9Z',pause:'M8 4v16M16 4v16',tick:'m4 12 5 5L20 6',
empty:'M2 9V3h6M16 3h6v6M2 15v6h6M16 21h6v-6M7 12l3 3 7-7',
trash:'M3 6h18M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7m4-7v7',
link:'M13 4h7v7M10 14 20 4M10 5H4v15h15v-6'};
function icon(key){return `<svg aria-hidden="true" viewBox="0 0 24 24" stroke="currentColor" fill="none" stroke-width="1.8" stroke-linejoin="round"><path d="${paths[key]}"/></svg>`}
function ic(key){return `<i>${icon(key)}</i>`}
all('i[data-i]').forEach(n=>n.innerHTML=icon(n.dataset.i));
const pad=n=>String(n).padStart(2,'0'), gb=n=>(n/2**30).toFixed(n<100*2**30?1:0);
let data={folders:null,contents:true,tasks:[],note:'',duration:1500,left:1500,end:0,audio:false,scan:true,alias:'',sessions:0};
let loaded=false,meta={},mode='',links=[],metrics,page='',notice;
const defaultLabels=['Explorer','Notepad','Calculator','Settings','Downloads','Documents'], symbols=['folder','note','calc','settings','download','file'];
function save(){if(loaded){$('saved').textContent='Saving…';post('save '+JSON.stringify(data))}}
function toast(t){let n=$('toast');(page?modal:document.body).append(n);n.innerText=t;n.style.display='block';clearTimeout(notice);notice=setTimeout(()=>n.style.display='none',3600)}
let ac;
function beep(f=790,length=.05,delay=0){
 if(!data.audio)return;
 try{ac=ac||new AudioContext();ac.resume();let osc=ac.createOscillator(),g=ac.createGain(),t=ac.currentTime+delay;
 osc.frequency.value=f*(data.theme==='nerv'?.84:1);osc.frequency.exponentialRampToValueAtTime(f*.62,t+length);osc.type='sine';osc.connect(g);g.connect(ac.destination);
 g.gain.setValueAtTime(.035,t);g.gain.exponentialRampToValueAtTime(.0001,t+length);osc.start(t);osc.stop(t+length)}catch{}
}
function shortcuts(){
 $('apps').innerHTML='';
 defaultLabels.forEach((name,i)=>{
 let label=links[i]||name,b=document.createElement('button');b.innerHTML=ic(links[i]?'link':symbols[i])+'<span></span>';b.lastChild.textContent=label;b.title='Open '+label;b.onclick=()=>post('launch '+i);$('apps').append(b)
 });
 if(page==='shortcuts')editLinks()
}
function buildTasks(host){
 host.innerHTML=`<form><input aria-label="New task" maxlength="200" autocomplete="off" placeholder="Add a task…" required><button class="solid" title="Add task">${ic('plus')}</button></form><div class="list"></div><div class="line count"></div>`;
 let form=host.firstChild,box=form.firstChild;
 form.onsubmit=e=>{e.preventDefault();if(!box.value.trim())return;
 data.tasks.unshift({text:box.value.trim(),done:false});box.value='';host.children[1].scrollTop=0;save();drawTasks();box.focus()};
}
function drawTasks(){
 let done=data.tasks.filter(t=>t.done).length;
 all('.tasksBody').forEach(host=>{
 let list=host.children[1],count=host.lastChild,scroll=list.scrollTop;
 count.innerHTML=`<span><b>${data.tasks.length-done}</b> left</span><span>${done} done</span>`;
 list.replaceChildren();
 if(!data.tasks.length)list.innerHTML=`<div class="empty">${ic('empty')}<strong>No tasks yet</strong></div>`;
 [...data.tasks].sort((a,b)=>a.done-b.done).forEach(task=>{
 let row=document.createElement('div');row.className='taskRow';
 row.innerHTML=`<button class="check ${task.done?'done':''}" title="${task.done?'Reopen':'Complete'}">${task.done?ic('tick'):''}</button><button class="item" title="Edit task"></button><button class="trash" title="Delete task">${ic('trash')}</button>`;
 const [check,item,del]=row.children;
 check.onclick=()=>{task.done=!task.done;save();drawTasks()};item.textContent=task.text;
 item.onclick=()=>{
 let input=document.createElement('input');input.value=task.text;input.maxLength=200;item.replaceWith(input);input.focus();input.select();
 let cancel=false;input.onkeydown=e=>{if(e.key==='Escape'){e.preventDefault();e.stopPropagation();cancel=true;input.blur()}if(e.key==='Enter')input.blur()};
 input.onblur=()=>{if(!cancel&&input.value.trim()){task.text=input.value.trim();save()}item.textContent=task.text;input.replaceWith(item);if(page==='tasks')drawHomeLater=true}
 };
 del.onclick=()=>{const i=data.tasks.indexOf(task);data.tasks.splice(i,1);save();drawTasks();undo(task,i,host)};
 list.append(row)
 });list.scrollTop=scroll
 })
}
let drawHomeLater=false;
function undo(task,i,host){
 let box=host.lastChild;box.innerHTML='<span>Task removed</span><button>Undo</button>';
 let undoButton=box.lastChild;
 undoButton.onclick=()=>{data.tasks.splice(i,0,task);save();drawTasks()};
 setTimeout(()=>{if(box.lastChild===undoButton){let done=data.tasks.filter(t=>t.done).length;box.innerHTML=`<span><b>${data.tasks.length-done}</b> left</span><span>${done} done</span>`}},4200)
}
function setDuration(n){data.duration=n*60;resetTimer()}
$('ack').onclick=()=>{resetTimer()};
function resetTimer(){data.end=0;data.left=data.duration;save();drawTimers()}
function toggleTimer(){
 if(data.end){data.left=Math.max(0,Math.ceil((data.end-Date.now())/1000));data.end=0}
 else{if(data.left<=0)data.left=data.duration;data.end=Date.now()+data.left*1000}
 save();drawTimers()
}
function drawTimers(){
 $('alert').hidden=data.left!==0||!!data.end;
 
 if(page==='timer'&&$('timerStatus'))$('timerStatus').textContent=data.left===0&&!data.end?'Time’s up':data.sessions+' finished';
 all('.timerBody').forEach(h=>{
 h.innerHTML=`<div class="row presets">${[25,5,15].map(n=>`<button data-min="${n}" class="choice ${data.duration===n*60?'active':''}">${n} min</button>`).join('')}</div>
 <div class="readout"></div><div class="progress"><div></div></div><div class="row"><button class="solid toggle">${ic(data.end?'pause':'play')} ${data.end?'Pause':data.left>0&&data.left<data.duration?'Resume':'Start'}</button><button class="hollow reset" title="Reset timer">${ic('reset')}</button></div>`;
 h.classList.toggle('running',!!data.end);
 h.querySelectorAll('.choice').forEach(b=>{b.onclick=()=>{if(!data.end)setDuration(+b.dataset.min)};b.disabled=!!data.end});
 h.querySelector('.toggle').onclick=toggleTimer;h.querySelector('.reset').onclick=resetTimer;
 });timeDisplay()
}
function timeDisplay(){
 const t=data.end?Math.max(0,Math.ceil((data.end-Date.now())/1000)):data.left;
 all('.readout').forEach(n=>n.textContent=pad(Math.floor(t/60))+':'+pad(t%60));
 all('.progress div').forEach(n=>n.style.width=(t/data.duration*100)+'%')
}
function tick(){
 const d=new Date();
 $('time').textContent=[d.getHours(),d.getMinutes()].map(pad).join(':');
 $('date').textContent=d.toLocaleDateString('en-NZ',{weekday:'long',day:'numeric',month:'long'});
 if(data.end&&data.end<=Date.now()){
 data.end=0;data.left=0;data.sessions++;save();drawTimers();post('finish');
 [523,659,784,1046].forEach((n,i)=>beep(n,.55,i*.15));
 
 if(page==='timer')dismiss()
 }
 if(data.end)timeDisplay();
}
function noteInput(e){
 data.note=e.target.value;
 if(e.target!==$('note'))$('note').value=data.note;
 save()
}
$('note').oninput=noteInput;
const modal=$('modal'),content=$('content');
function dismiss(){if(page==="choose")reiSend({op:"choose",index:-1});if(page==="approval")reiSend({op:"confirm",accepted:false});modal.close();page='';content.replaceChildren();queueMicrotask(syncGlassSize);if(drawHomeLater){drawHomeLater=false;drawTasks()}}
$('exit').onclick=dismiss;modal.oncancel=e=>{e.preventDefault();dismiss()};
modal.addEventListener('click',e=>{if(e.target!==modal)return;let r=modal.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)dismiss()});
function editLinks(){
 content.innerHTML='<p>Choose an app or folder for each shortcut.</p>';
 defaultLabels.forEach((label,i)=>{
 let z=document.createElement('div');z.className='line';z.innerHTML=`<span></span><button class="hollow">App</button><button class="hollow">Folder</button><button class="hollow" ${links[i]?'':'disabled'}>Reset</button>`;
 z.firstElementChild.textContent=links[i]||label;
 z.querySelectorAll('button').forEach((b,j)=>b.onclick=()=>post(['app','folder','default'][j]+' '+i));
 content.append(z)
 })
}
function openPane(which){
 if(page)dismiss();
 $('title').textContent=({tasks:'Tasks',timer:'Focus timer',shortcuts:'Shortcuts',notes:'Notes',settings:'Settings',folders:'Search folders'})[which];
 page=which;syncGlassSize();modal.showModal();
 switch(which){
 case 'tasks':content.innerHTML='<div class="tasksBody"></div>';buildTasks(content.firstChild);drawTasks();content.querySelector('input').focus();break;
 case 'timer':content.innerHTML=`<div class="timerBody"></div><div class="line"><span id="timerStatus">${data.sessions} finished</span><form id="custom"><input type="number" title="Minutes" min="1" max="99" placeholder="Min" required><button class="hollow">Set</button></form></div><p id="next"></p>`;drawTimers();
 $('next').textContent=data.tasks.find(t=>!t.done)?.text||'';
 $('custom').onsubmit=e=>{e.preventDefault();if(data.end){$('timerStatus').textContent='Pause to change the time';return}setDuration(+$('custom').firstChild.value);$('timerStatus').textContent='Timer updated'};break;
 case 'notes':content.innerHTML='<textarea aria-label="Notes" placeholder="Write a note…" maxlength="50000"></textarea>';content.firstChild.value=data.note;content.firstChild.oninput=noteInput;content.firstChild.focus();break;
 case 'settings':settings();break;
 case 'admin':adminTools();break;
 case 'shortcuts':editLinks();break;
 case 'folders':folderSettings();break;
 }
}
function toggleAudio(){data.audio=!data.audio;prefs();save();beep(1100,.14)}
Object.assign(paths,{
 home:'M3 10l9-8 9 8v11H15v-7H9v7H3Z',
 broom:'M14 10l7-8M11 8l6 5-3 8H2q5-2 6-8ZM8 13l7 5M8 21l2-3',
 side:'M2 4H22V20H2ZM15 4V20M5 12h6m-3-3 3 3-3 3',
 arrow:'M4 12H20M13 5l7 7-7 7',
 cpu:'M5 5H19V19H5ZM9 9H15V15H9ZM9 2V5M15 2V5M9 19V22M15 19V22M2 9H5M2 15H5M19 9H22M19 15H22',
 ram:'M2 6H22V16H2ZM5 16v3M9 16v3M15 16v3M19 16v3M6 9v4M10 9v4M14 9v4M18 9v4',
 disk:'M5 4h14l3 10v6H2v-6ZM2 14h20M6 17h2m2 0h1',
 battery:'M2 6H20V18H2ZM22 10v4M5 9v6M8 9v6M11 9v6M14 9v6',
 bolt:'M14 2 4 14h7l-1 8 10-12h-7Z',
 boost:'M14 15l-5-5q5-8 13-8 0 8-8 13Zm-5-5H3l6-5h4M14 15v6l5-6v-4M8 15l-5 6 6-3M16 8l1-1',
 large:'M3 4h7l3 3h8v6M3 4v15h8M3 10h9M21 16a4 4 0 1 1-8 0 4 4 0 1 1 8 0M20 19l3 3',
 pin:'M14 2l8 8-3 1-5 5v4L4 10h4l5-5ZM9 15l-7 7'
});
all('i[data-i]').forEach(n=>n.innerHTML=icon(n.dataset.i));
const label={home:'Home',files:'Find files',clean:'Clean up',speed:'Performance',tools:'My tools'};
let view='home',engine=false,offline=false,defaults=[],idx={indexing:true,count:0,smart:0},seq=0,pending,cache=null,tabFolders=[],scanning=false,adviceKey='';
const q=$('q'),worker=obj=>post('worker '+JSON.stringify(obj));
const bytes=n=>{let v=n,i=0;while(v>=1024&&i<4){v/=1024;i++}return v.toFixed(i>0&&v<100?1:0)+' '+['B','KB','MB','GB','TB'][i]};
const make=(tag,cls,t)=>{let el=document.createElement(tag);el.className=cls;if(t!==undefined)el.textContent=t;return el};
function prefs(){
 applyTheme();updateReiControls();
 $('sound').innerHTML=ic(data.audio?'audio':'mute');$('sound').title=data.audio?'Mute sounds':'Enable sounds';
 const hour=new Date().getHours(), name=data.alias||meta.user||'';
 const greeting='Good '+(hour<12?'morning':hour<18?'afternoon':'evening');
 $('hello').replaceChildren(greeting+(name?', ':''));
 if(name)$('hello').append(make('em','',name));
 $('hello').classList.toggle('long',name.length>10);
 document.body.classList.toggle('clean',!data.scan);
}
function settings(){
 content.innerHTML=`<label for="alias">Your name</label><form style="margin-top:.6em"><input id="alias" maxlength="18" autocomplete="off"><button class="solid">Save</button></form>
 <div class="line">Appearance<select id="appearance"><option value="glass">Tokyo Glass</option><option value="nerv">NERV Tactical</option><option value="liquid">Liquid Glass</option></select></div>
 <label class="line">Glass corner<select id="cornerSetting"><option value="br">Bottom right</option><option value="bl">Bottom left</option><option value="tr">Top right</option><option value="tl">Top left</option></select></label>
 <label class="line">Liquid Glass effect<select id="glassEffect"><option value="blur">Blur behind</option><option value="clear">See through</option></select></label>
 <small id="glassNote" hidden>Background capture unavailable. Using See through.</small>
 <label class="line" id="alphaLine">Window opacity<input type="range" id="glassOpacity" min="50" max="96" value="${data.clarity||77}"><output id="opacityValue"></output></label>
 <div class="line">Zoom<div class="row"><button class="hollow" data-zoom="-10">−</button><button class="hollow" id="settingsZoom" data-zoom="0">${data.zoom||100}%</button><button class="hollow" data-zoom="10">+</button></div></div>
 <label class="line">Listen for follow-ups<input type="checkbox" id="conversation" ${data.conversation===false?'':'checked'}></label>
 <label class="line">Use my screen for questions<input type="checkbox" id="vision" ${data.screen===false?'':'checked'}></label>
 <label class="line">Voice speed<input type="range" id="speechRate" min="90" max="190" step="5" value="${Math.round((data.speed||1.45)*100)}"><output id="spokenRate"></output></label>
 <div class="line">Administrator tools<button class="hollow" data-open="admin">Open</button></div>
 <div class="line">Sounds<button id="audioSetting" class="hollow">${data.audio?'On':'Off'}</button></div>
 <div class="line">Film effect<button id="scan" class="hollow">${data.scan?'On':'Off'}</button></div>
 <div class="line">Search folders<button class="hollow" data-open="folders">Choose</button></div>
 <div class="line">Saved notes and settings<button class="hollow" data-do="data">Open folder</button></div>
 <label class="line">Spoken replies after voice commands<input type="checkbox" id="speakSetting" ${data.speak===false?'':'checked'}></label>
 <label class="line">Usage and battery alerts<input type="checkbox" id="alertSetting" ${data.alerts===false?'':'checked'}></label>
 <details><summary>Keyboard shortcuts</summary><div class="line">Talk to Rei<kbd>Alt Space</kbd></div><div class="line">Type a command<kbd>Ctrl J</kbd></div><div class="line">Find files<kbd>Ctrl K</kbd></div><div class="line">Full screen<kbd>F11</kbd></div><div class="line">Back<kbd>Esc</kbd></div></details>`;
 $('cornerSetting').value=data.corner||'br';
 $('cornerSetting').onchange=e=>{data.corner=e.target.value;post('corner '+data.corner);save()};
 $('glassEffect').value=data.effect||'blur';
 $('opacityValue').textContent=(data.clarity||77)+'%';
 updateGlassOptions();
 $('glassEffect').onchange=e=>{data.effect=e.target.value;updateGlassOptions();$('appearance').value='liquid';switchTheme('liquid')};
 $('glassOpacity').oninput=e=>{data.clarity=+e.target.value;$('opacityValue').textContent=data.clarity+'%';post('clarity '+data.clarity);save()};
 $('appearance').value=data.theme||'glass';
 $('appearance').onchange=e=>switchTheme(e.target.value);
 $('conversation').onchange=e=>{data.conversation=e.target.checked;if(!data.conversation&&running)stopping();save()};
 $('vision').onchange=e=>setScreen(e.target.checked);
 $('spokenRate').textContent=(data.speed||1.45)+'×';
 $('speechRate').oninput=e=>{data.speed=e.target.value/100;$('spokenRate').textContent=data.speed+'×';save()};
 $('speakSetting').onchange=e=>{data.speak=e.target.checked;save()};
 $('alertSetting').onchange=e=>{data.alerts=e.target.checked;save()};
 $('alias').value=data.alias||meta.user;
 content.querySelector('form').onsubmit=e=>{e.preventDefault();data.alias=$('alias').value.trim();prefs();save();dismiss()};
 $('audioSetting').onclick=e=>{toggleAudio();e.currentTarget.textContent=data.audio?'On':'Off'};
 $('scan').onclick=e=>{data.scan=!data.scan;prefs();save();e.currentTarget.textContent=data.scan?'On':'Off'}
}
function actions(id,rows){
 const target=action=>action[0]==='@'?'nav':action[0]==='#'?'open':'do';
 $(id).innerHTML=rows.map(([sym,name,action])=>`<button data-${target(action)}="${action.replace(/^[@#]/,'')}">${ic(sym)}<span>${name}</span></button>`).join('')
}
const big=['large','Find large files','@large'],startup=['boost','Startup apps','startupapps'],
      power=['bolt','Power settings','powersleep'],uninstall=['rocket','Installed apps','appsfeatures'];
actions('quick',[['broom','Free up space','@clean'],big,startup,power]);
actions('cleanActions',[big,['trash','Recycle Bin','bin'],['disk','Storage settings','storage'],uninstall]);
actions('performanceActions',[startup,power,uninstall,['reset','Windows Update','windowsupdate']]);
actions('personal',[['tasks','Tasks','#tasks'],['timer','Focus timer','#timer']]);
const meters=[['cpu','Processor','#ff966c'],['ram','Memory','#83d6c4'],['disk','Storage','#b7a1f0']];
for(const host of ['meters','performance']){
 $(host).innerHTML=meters.map(([id,title,c])=>`<button class="meter ${id}" style="--accent:${c}" data-${id==='disk'?'nav="clean"':host==='meters'?'nav="speed"':'do="taskmgr"'}>
 <div class="reading"><span class="infoTitle">${ic(id)}${title}</span><b class="value">—</b></div>
 <div class="track"><div></div></div><small></small></button>`).join('');
}
let hotSamples=0;
function readings(m){
 metrics=m;
 updateCharts(m);
 const ram=100*(1-m.free/m.total),disk=100*(1-m.space/m.disk);
 function update(key,v,caption){
  all('.meter.'+key).forEach(n=>{
   n.querySelector('b').textContent=Math.round(v)+'%';
   n.querySelector('small').textContent=caption;
   n.querySelector('.track div').style.width=v+'%';
  })
 }
 update('cpu',m.cpu,Math.round(100-m.cpu)+'% available');
 update('ram',ram,gb(m.free)+' GB available');
 update('disk',disk,bytes(m.space)+' free');
 const battery=m.battery>=0&&m.battery<=1&&!m.charging.includes('NoSystemBattery');
 $('battery').innerHTML=ic(m.power==='Online'?'bolt':'battery')+(battery?Math.round(m.battery*100)+'%':m.power==='Online'?'Plugged in':'');
 $('battery').title=m.power==='Online'?'Plugged in':'On battery';
 hotSamples=m.cpu>90?hotSamples+1:0;
 const tip=disk>90?['Storage is almost full.','Find large files',()=>go('large')]:
  ram>90&&pressure.ram.active?['Memory is almost full.','Check apps',()=>go('speed')]:
  hotSamples>=21?['Your processor is busy.','Open Task Manager',()=>post('taskmgr')]:null;
 const el=$('advice');el.hidden=!tip;
 if(tip&&adviceKey!==tip[0]){
  const btn=make('button','textlink',tip[1]);btn.onclick=tip[2];el.replaceChildren(tip[0],btn)
 }
 adviceKey=tip?.[0]||''
}
function go(target){
 if(page)dismiss();
 const largest=target==='large';if(largest)target='files';
 view=target;if(loaded)syncGlassSize();
 all('section').forEach(n=>n.hidden=n.id!==view);
 all('nav button').forEach(n=>n.classList.toggle('active',n.dataset.nav===view));
 $('scene').hidden=!['home','files'].includes(view);$('scene').classList.toggle('finding',view==='files');
 $('heading').textContent=label[view];$('back').hidden=view==='home';
 $('date').hidden=view!=='home';$('heading').hidden=view==='home';
 $('scroll').scrollTop=0;
 if(view==='home'||largest){q.value='';$('kind').value='all';$('sort').value=largest?'size':'best';showClear()}
 if(view==='files'){q.focus();query()}
 if(view==='clean'&&!scanning&&cache===null)doScan();
 if(view==='speed')post('apps');
}
function folders(){return data.folders===null?defaults:data.folders}
function index(){
 if(!engine)return;
 idx={count:0,indexing:true,smart:0};
 $('results').replaceChildren();seq++;
 worker({action:'index',folders:folders(),contents:data.contents});describe()
}
function folderSettings(keep=false){
 if(!keep)tabFolders=[...new Set([...defaults,...folders()])].map(path=>({path,on:folders().includes(path)}));
 content.innerHTML=`<div id="flist"></div>
 <div class="line"><button class="textlink" data-do="folder">${ic('plus')} Add folder</button></div>
 <label class="line"><span>Search inside documents</span><input type="checkbox" id="inside"></label>
 <details><summary>How search works</summary>
 <p>Search uses file names in the folders you choose. It also looks for related words in your 5,000 newest files.</p>
 <p>When document search is on, MAGI checks the start of supported documents among your 1,200 newest files. Hidden and online-only files are skipped.</p>
 <p>Search stays on this laptop. Refresh to find new files.</p></details>
 <div class="dialogEnd"><button class="solid" id="applyFolders">Save</button></div>`;
 for(let item of tabFolders){let row=make('label','line folderline'),box=make('input','');box.type='checkbox';box.checked=item.on;box.onchange=()=>item.on=box.checked;row.title=item.path;row.append(box,make('span','',shortPath(item.path)));$('flist').append(row)}
 $('inside').checked=data.contents;
 $('applyFolders').onclick=()=>{data.folders=tabFolders.filter(x=>x.on).map(x=>x.path);data.contents=$('inside').checked;save();dismiss();index();go('files')};
}
function shortPath(path){
 const parts=path.split('\\');
 if(parts[1]?.toLowerCase()==='users'&&parts[2]?.toLowerCase()===meta.user?.toLowerCase()&&parts.length>3)return parts.slice(3).join('  ›  ');
 return path
}
function describe(){
 const count=idx.count.toLocaleString();
 $('info').textContent=offline?'Search unavailable':!engine?'Starting…':idx.indexing?'Updating…':
   count+' '+(idx.count===1?'file':'files')+(idx.ai?'':' · Names only')+(idx.miss?' · '+idx.miss+' skipped':'')+(idx.count>=160000?' · Limit reached':'');
 if(view==='files'&&!engine)$('results').textContent=offline?'Search could not start. Check that Python 3.12 is installed.':'Starting search…';
}
function query(){
 clearTimeout(pending);describe();
 let text=q.value.trim(),sort=$('sort').value;
 $('resultTitle').textContent=text?'Search results':sort==='size'?'Largest files':'Recent files';
 if(!engine)return;
 const n=++seq;
 pending=setTimeout(()=>worker({action:'query',seq:n,q:text,kind:$('kind').value,sort}),110)
}
function showClear(){$('clear').hidden=!q.value;$('searchform').querySelector('kbd').hidden=!!q.value}
q.oninput=()=>{showClear();if(view!=='files')go('files');else query()};
$('clear').onclick=()=>{q.value='';q.oninput();q.focus()};
$('searchform').onsubmit=e=>{e.preventDefault();go('files')};
$('sort').onchange=$('kind').onchange=query;
$('refresh').onclick=index;
function results(m){
 if(m.seq!==seq||view!=='files')return;
 const box=$('results');box.replaceChildren();
 if(!m.total){box.append(make('div','empty',idx.indexing?'Looking through your folders…':!folders().length?'Choose a folder to start searching.':'No matches. Try another phrase or folder.'));return}
 if(q.value.trim())$('resultTitle').textContent=m.total.toLocaleString()+' '+(m.total===1?'match':'matches');
 const frag=document.createDocumentFragment();
 for(let r of m.results){
 let btn=make('button','file');btn.title='Show in File Explorer · '+r.path;
 btn.innerHTML=ic('file')+'<span class="filename"><b></b><small></small></span><small class="why"></small><small>'+bytes(r.size)+'</small><small>'+new Date(r.date*1000).toLocaleDateString('en-NZ')+'</small>'+ic('folder');
 btn.querySelector('b').textContent=r.name;btn.querySelector('small').textContent=shortPath(r.path.slice(0,-r.name.length-1));btn.querySelector('.why').textContent=({Text:'In document',Related:'Related'})[r.why]||'';
 btn.onclick=()=>worker({action:'show',gen:m.gen,id:r.id,path:r.path});frag.append(btn)
 }
 if(m.total>m.results.length)frag.append(make('p','hint','Showing the first 150. Narrow the search for more specific results.'));
 box.append(frag)
}
function doScan(){post($('recent').checked?'scanAll':'scan')}
$('scanBtn').onclick=doScan;$('recent').onchange=doScan;
function cacheList(){
 $('recent').disabled=scanning;
 const host=$('caches');host.replaceChildren();$('scanBtn').disabled=scanning;$('remove').disabled=true;$('sum').textContent='';
 $('cacheTools').hidden=scanning||!cache?.length;
 if(scanning){$('spaceCheck').textContent='Checking app caches…';$('scanText').textContent='You choose what to remove.';return}
 const groups=new Map();
 cache.forEach((a,i)=>{
  if(!groups.has(a.name))groups.set(a.name,{ids:[],bytes:0,count:0,paths:[],app:a.app});
  const g=groups.get(a.name);g.ids.push(i);g.bytes+=a.bytes;g.count+=a.count;g.paths.push(a.path)
 });
 let total=cache.reduce((s,a)=>s+a.bytes,0);
 $('spaceCheck').textContent=total?bytes(total)+' found in total':'Nothing to clean up';
 $('scanText').textContent=$('recent').checked?'Includes recent app cache. Personal files are excluded.':'Only files over 7 days old. Turn on recent cache to see more.';
 for(const [name,g] of [...groups].sort((a,b)=>b[1].bytes-a[1].bytes)){
  let row=make('div','line cacheRow'),label=make('label','cacheLabel'),box=make('input',''),text=make('span','');
  box.type='checkbox';box.value=g.ids.join(',');box.onchange=sum;
  text.append(make('strong','',name),make('small','',(g.app?'App cache · ':'')+g.count.toLocaleString()+(g.count===1?' file':' files')));
  label.append(box,text,make('b','',bytes(g.bytes)));label.title=g.paths.join('\n');
  let clear=make('button','hollow',g.app?'Clear':'Review');clear.title='Review '+name;
  clear.onclick=()=>post('recycle '+box.value);row.append(label,clear);host.append(row)
 }
 filterCache()
}
function filterCache(){
 let text=$('appFilter').value.toLowerCase().trim().replace(/\s+/g,'');
 if(text==='vscode')text='visualstudiocode';
 all('.cacheRow').forEach(row=>row.hidden=!row.querySelector('strong').textContent.toLowerCase().replace(/\s+/g,'').includes(text));
 $('noCache')?.remove();
 if(cache?.length&&!all('.cacheRow:not([hidden])').length)$('caches').append(Object.assign(make('p','hint','No matching cache. Try recent cache or scan again.'),{id:'noCache'}));
 sum()
}
function shownBoxes(){return all('.cacheRow:not([hidden]) input')}
$('appFilter').oninput=filterCache;
$('selectShown').onclick=()=>{const boxes=shownBoxes(),check=boxes.some(b=>!b.checked);boxes.forEach(b=>b.checked=check);sum()};
function selected(){return shownBoxes().filter(n=>n.checked).flatMap(n=>n.value.split(',').map(Number))}
function sum(){
 const ids=selected(),boxes=shownBoxes();
 $('selectShown').disabled=!boxes.length;$('selectShown').textContent=boxes.length&&boxes.every(b=>b.checked)?'Deselect':'Select visible';
 $('sum').textContent=bytes(ids.reduce((s,i)=>s+cache[i].bytes,0))+' selected';$('remove').disabled=!ids.length
}
$('remove').onclick=()=>{if(selected().length)post('recycle '+selected().join(','))};
function processes(list){
 const names={msedge:'Microsoft Edge',chrome:'Google Chrome',firefox:'Firefox',explorer:'File Explorer',msedgewebview2:'Windows web views',winword:'Microsoft Word',excel:'Microsoft Excel',powerpnt:'PowerPoint',dwm:'Desktop windows',searchhost:'Windows Search',applicationframehost:'Windows apps',shellexperiencehost:'Windows desktop',startmenuexperiencehost:'Start menu',textinputhost:'Windows typing'};
$('processes').replaceChildren();for(let p of list){let row=make('div','line');row.append(make('span','',names[p.name.toLowerCase()]||p.name),make('b','',bytes(p.bytes)));$('processes').append(row)}}
$('sound').onclick=toggleAudio;
$('resize').onpointerdown=()=>post('resize');
document.addEventListener('click',e=>{
 let b=e.target.closest('button');if(!b)return;
 if(b.dataset.nav)go(b.dataset.nav);else if(b.dataset.open)openPane(b.dataset.open);else if(b.dataset.do)post(b.dataset.do);
 beep()
});
document.addEventListener('keydown',e=>{
 if(!page&&view==='files'&&(e.key==='ArrowDown'||e.key==='ArrowUp')&&(e.target===q||e.target.closest('.file'))){
 let result=all('.file'),i=result.indexOf(document.activeElement);
 e.preventDefault();if(e.key==='ArrowDown')result[Math.min(i+1,result.length-1)]?.focus();else if(i<=0)q.focus();else result[i-1].focus();
 }
 if(e.key==='F11'){e.preventDefault();post('full')}
 if(e.key==='Escape'&&!page){if(view!=='home')go('home');else if(mode==='full')post('full')}
 if(e.ctrlKey&&e.key.toLowerCase()==='k'){e.preventDefault();go('files');q.select()}
});
window.chrome.webview.addEventListener('message',({data:m})=>{
 if('eligible'in m)window.testEligible=m.eligible;
 if('askAdmin'in m&&!('load'in m)){
  meta.askAdmin=m.askAdmin;
  const button=$('adminPrompt');
  if(button){button.textContent=m.askAdmin?'On':'Off';button.setAttribute('aria-pressed',String(m.askAdmin))}
  toast(m.askAdmin?'Windows will ask for admin access when MAGI opens.':'MAGI will open normally next time.')
 }
 if('load'in m){meta=m;Object.assign(data,JSON.parse(m.load));loaded=true;if(!data.cornerGlass){data.effect='blur';data.cornerGlass=true;save()}post('corner '+(data.corner||'br'));post('zoom '+(data.zoom||100));post('clarity '+(data.clarity||77));$('note').value=data.note;prefs();drawTimers();tick()}
 if(m.links){links=m.links;shortcuts()}
 if(m.mode){mode=m.mode;$('resize').hidden=mode!=='window';$('windows').hidden=mode==='full';q.placeholder=mode==='side'?'Search your files…':'Search your files…'}
 if('cpu'in m)readings(m);
 if(m.saved)$('saved').textContent='Saved';
 if(m.defaults)defaults=m.defaults;
 if('pinned'in m){$('pin').classList.toggle('active',m.pinned);$('pin').title=m.pinned?'Unpin window':'Keep window on top'}
 if(m.engine){engine=true;offline=false;index()}
 if(m.offline){offline=true;engine=false;describe()}
 if(m.folder&&page==='folders'){let inside=$('inside').checked;if(!tabFolders.some(a=>a.path===m.folder))tabFolders.push({path:m.folder,on:true});folderSettings(true);$('inside').checked=inside}
 if('indexing'in m){Object.assign(idx,m);describe();if(view==='files'&&(!m.indexing||!m.smart||q.value.trim())&&!document.activeElement?.classList.contains('file'))query()}
 if(m.results)results(m);
 if('checking'in m){all('.cacheRow button').forEach(b=>b.disabled=m.checking);$('remove').disabled=m.checking||!selected().length;$('scanBtn').disabled=$('recent').disabled=m.checking;$('remove').textContent=m.checking?'Checking files…':'Move to Recycle Bin'}
 if(m.scanning){scanning=true;cacheList()}
 if(m.cache){scanning=false;cache=m.cache;cacheList()}
 if(m.cleaned)toast(m.cleaned);
 if(m.processes)processes(m.processes);
 if((m.error&&!m.rei)||m.workerError){if(m.writeError)$('saved').textContent='Unsaved';toast(m.error||m.workerError)}
});
setInterval(()=>{if(view==='speed'&&!document.hidden)post('apps')},4500);
go('home');tick();setInterval(tick,500);setInterval(prefs,60000);


