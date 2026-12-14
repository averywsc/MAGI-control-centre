// Rei shares the same controls and state in each layout.
Object.assign(paths,{
 eye:'M2 12Q12 -3 22 12Q12 27 2 12ZM16 12a4 4 0 1 1-8 0 4 4 0 1 1 8 0',
 eyeOff:'M3 3l18 18M3 12q2-4 5-5M11 5q6-1 11 7l-3 4M3 12q5 8 12 6',
 shield:'M12 2l8 3v6q0 7-8 11-8-4-8-11V5ZM12 3v18',
 mic:'M9 5a3 3 0 1 1 6 0v7a3 3 0 1 1-6 0ZM5 11a7 7 0 0 0 14 0M12 18v4M9 22h6',
 theme:'M21 12a9 9 0 1 0-18 0 9 9 0 0 0 18 0M12 3v18M12 6h6M12 9h8M12 12h9M12 15h8M12 18h6',
 modes:'M3 7h4m4 0h10M3 17h10m4 0h4M11 7a2 2 0 1 0-4 0 2 2 0 1 0 4 0M17 17a2 2 0 1 0-4 0 2 2 0 1 0 4 0',
 stop:'M6 6h12v12H6z'
});
all('[data-icon]').forEach(b=>b.innerHTML=ic(b.dataset.icon));
all('i[data-i]').forEach(i=>i.innerHTML=icon(i.dataset.i));
const reiSend=o=>post('rei '+JSON.stringify(o)),nerv=()=>data.theme==='nerv';
const input=$('prompt'),themeBtn=$('theme'),pill=$('pill'),answerBox=$('answer');
let running=false,ready=false,setupFailed=false,compact=false,tuck,fade,voiceActive=false;
const looks={glass:'Tokyo Glass',nerv:'NERV Tactical',liquid:'Liquid Glass'};
const cycle={glass:'nerv',nerv:'liquid',liquid:'glass'};
function syncGlassSize(){
 if(data.theme==='liquid')post(page||view!=='home'?'glass detail':'glass home')
}
function applyTheme(){
 const theme=data.theme||'glass';
 document.body.classList.toggle('nerv',nerv());
 document.body.classList.toggle('liquid',theme==='liquid');
 if(loaded)post('glass '+(theme==='liquid'?(data.effect||'blur'):'off'));
 if(loaded)syncGlassSize();
 if(theme!=='liquid')$('frost').style.backgroundImage='';
 themeBtn.lastChild.textContent=looks[theme];
 themeBtn.title=looks[theme]+' · Switch to '+looks[cycle[theme]];
 themeBtn.setAttribute('aria-label',themeBtn.title);
 if(!nerv())hideVote()
}
function switchTheme(theme){data.theme=theme;applyTheme();save()}
themeBtn.onclick=()=>switchTheme(cycle[data.theme||'glass']||'glass');
function zoomBy(delta){
 const next=delta===0?100:Math.min(130,Math.max(70,(data.zoom||100)+delta));
 data.zoom=next;post('zoom '+next);save()
}
document.addEventListener('click',e=>{const btn=e.target.closest('[data-zoom]');if(btn)zoomBy(+btn.dataset.zoom)});
document.addEventListener('keydown',e=>{
 if(!e.ctrlKey||compact)return;
 const d={'-':-10,'_':-10,'+':10,'=':10,'0':0}[e.key];
 if(d!==undefined){e.preventDefault();zoomBy(d)}
});
let wheelLast=0;
window.addEventListener('wheel',e=>{
 if(!e.ctrlKey||compact)return;
 e.preventDefault();
 if(performance.now()-wheelLast>90){wheelLast=performance.now();zoomBy(e.deltaY<0?10:-10)}
},{passive:false});
let glassFallback=false;
function updateGlassOptions(){
 if(!$('alphaLine'))return;
 $('glassNote').hidden=!glassFallback||data.effect==='clear';
 $('alphaLine').hidden=!glassFallback&&data.effect!=='clear'
}
function updateReiControls(){
 let screen=data.screen!==false;
 $('eye').innerHTML=ic(screen?'eye':'eyeOff');
 $('eye').title=screen?'Screen context on · Click to turn off':'Screen context off · Click to turn on';
 $('eye').setAttribute('aria-pressed',screen);
 document.body.classList.toggle('admin',!!meta.admin)
}
function setScreen(enabled){
 if(running)stopping();data.screen=enabled;reiSend({op:'forget'});updateReiControls();save();
 toast(enabled?'Rei can see your screen when you ask questions.':'Screen context off')
}
$('eye').onclick=()=>setScreen(data.screen===false);
function adminTools(){
 $('title').textContent=meta.admin?'Administrator active':'Administrator tools';
 content.innerHTML=`<p>${meta.admin?'MAGI and Rei have administrator access until you quit. Turn off the launch prompt and reopen MAGI to return to standard access.':'Windows will ask before restarting MAGI with administrator access. This also affects Rei and apps it starts.'}</p>
 <div class="line">Ask for admin on launch<button class="hollow" id="adminPrompt" data-do="toggleAdminPrompt" aria-pressed="${!!meta.askAdmin}">${meta.askAdmin?'On':'Off'}</button></div>
 <div class="line">Choose a program<button class="hollow" data-do="chooseProgram">Browse</button></div>
 <div class="line">Device Manager<button class="hollow" data-do="deviceManager">Open</button></div>
 <div class="line">Windows services<button class="hollow" data-do="services">Open</button></div>
 <div class="line">Resource Monitor<button class="hollow" data-do="resourceMonitor">Open</button></div>
 ${meta.admin?'':'<div class="dialogEnd"><button class="solid" data-do="admin">Restart as administrator</button></div>'}`
}
function chooseApp(items){
 hideVote();openPane('choose');$('title').textContent='Which app?';
 items.forEach((item,index)=>{
  let b=make('button','routine');b.append(make('b','',item.name),make('small','',item.source));
  b.onclick=()=>{page='';dismiss();reiSend({op:'choose',index})};content.append(b)
 })
}
for(let b of all('nav button,.low button,#quick button,#sideTools button,.meter')){
 b.title=b.textContent.trim();b.setAttribute('aria-label',b.title);
 if(b.closest('nav,.low,#sideTools')){
  for(let n of [...b.childNodes])if(n.nodeType===3)n.replaceWith(make('span','',n.textContent))
 }
}
const curves={cpu:[],ram:[],disk:[]},pressure={cpu:{},ram:{},battery:{}};
all('.meter').forEach((n,i)=>{
 n.querySelector('.track').outerHTML=`<svg class="trend" viewBox="0 0 200 30" preserveAspectRatio="none">
 <defs><linearGradient id="fade${i}" x2="0%" y2="100%"><stop stop-color="currentColor" stop-opacity=".31"/><stop offset="1" stop-color="currentColor" stop-opacity="0"/></linearGradient></defs>
 <path fill="url(#fade${i})"/><path fill="none" stroke="currentColor" stroke-width="1.45" vector-effect="non-scaling-stroke"/></svg><div class="track" hidden><div></div></div>`;
 n.querySelector('.value').insertAdjacentHTML('beforebegin','<svg class="dial" viewBox="0 0 36 36"><circle cx="18" cy="18" r="15"/><circle cx="18" cy="18" r="15" pathLength="100"/></svg>');
});
function chart(key,pct){
 let history=curves[key];history.push(Math.max(0,Math.min(100,pct)));if(history.length>42)history.shift();
 let y=a=>28-.26*a,span=200/41,x=200-(history.length-1)*span,last=y(history[0]);
 let d='M0 '+last+' L'+x+' '+last;
 for(let v of history.slice(1)){
  let mid=x+span/2;x+=span;d+=` C${mid} ${last} ${mid} ${y(v)} ${x} ${y(v)}`;last=y(v)
 }
 all('.meter.'+key).forEach(n=>{
  let [fill,stroke]=n.querySelectorAll('.trend path');stroke.setAttribute('d',d);fill.setAttribute('d',d+'V30H0Z');
  n.querySelector('.dial circle:last-child').setAttribute('stroke-dasharray',pct+' 100')
 })
}
function updateCharts(m){
 let ram=100*(1-m.free/m.total);
 chart('ram',ram);chart('cpu',m.cpu);chart('disk',100*(1-m.space/m.disk));
 watch('battery',m.power==='Offline'&&m.battery>=0&&m.battery<.15&&!m.charging.includes('NoSystemBattery'),'Battery under 15%','Dim screen',()=>ask('lower brightness by 15'));
 watch('ram',ram>90,'Memory over 90%','Review apps',()=>ask('close heavy apps'));
 watch('cpu',m.cpu>90,'Processor over 90%','Review apps',()=>ask('close heavy apps'))
}
let hideWarning;
function watch(key,high,text,action,run,now=Date.now()){
 const rec=pressure[key];
 if(!high){rec.since=0;rec.active=false;return}
 rec.since=rec.since||now;rec.active=key==='battery'||now-rec.since>=30000;
 const w=$('warning');
 if(!rec.active||now<(rec.next||0)||data.alerts===false||!w.hidden||page||compact||running||document.hidden)return;
 rec.next=now+600000;w.hidden=false;
 const [label,btn,close]=w.children;
 label.textContent=text;btn.textContent=action;close.onclick=()=>w.hidden=true;
 btn.onclick=()=>{w.hidden=true;if(ready)run();else if(key==='battery')post('powersleep');else go('speed')};
 beep(490,.23);beep(380,.26,.12);
 clearTimeout(hideWarning);hideWarning=setTimeout(close.onclick,11500)
}

// A staged display of the current operation. Its final decision follows the actual result.
const vote=$('vote'),cores=[1,2,3].map(i=>$('core'+i));
let voteEpoch=0,voteStart=0,voteTask='';
function hideVote(){voteEpoch++;voteTask='';vote.hidden=true}
vote.querySelector('button').onclick=hideVote;
function voteLater(fn,delay){
 let id=voteEpoch;setTimeout(()=>{if(id===voteEpoch)fn()},Math.max(0,voteStart+delay-performance.now()))
}
function core(i,state){cores[i].setAttribute('class',state)}
function beginVote(task,caption){
 if(!nerv()||compact)return;
 hideVote();voteTask=task;voteStart=performance.now();vote.hidden=false;
 $('voteLabel').textContent=caption;$('verdict').textContent='Checking';vote.querySelector('.votehead b').textContent='審議中';
 cores.forEach((_,i)=>core(i,i===0?'wait':''));
 voteLater(()=>{core(0,'yes');core(1,'wait')},300)
}
function allowVote(){
 if(vote.hidden)return;
 voteLater(()=>{core(1,'yes');core(2,'wait');$('verdict').textContent='Working'},670)
}
function endVote(task,success=true){
 if(voteTask!==task)return;
 voteLater(()=>{
  core(2,success?'yes':'no');$('verdict').textContent=success?'Complete':'Stopped';
  vote.querySelector('.votehead b').textContent=success?'承認':'中止';
  voteLater(hideVote,performance.now()-voteStart+720)
 },1120)
}

const modes={
 elevated:['Allow this action?','MAGI is running as administrator. Check this request before continuing.'],
 focus:['Focus','Start a timer, dim the screen and turn on Do not disturb.'],
 gaming:['Gaming','Use performance power settings, release idle models and check temporary files.'],
 night:['Night','Dim the screen, lower the volume and use dark colours in Windows.'],
 restore:['Restore settings','Undo the last routine’s settings. Closed apps stay closed.'],
 close:['Review apps','Choose windows to close. Save your work first.'],
 lock:['Lock this laptop','You’ll need to sign in again.']
};
$('modes').onclick=()=>{
 if(running)return;
 openPane('routines');$('title').textContent='Routines';
 for(let key of ['focus','gaming','night','restore']){
  let b=make('button','routine');b.append(make('b','',modes[key][0]),make('small','',modes[key][1]));b.onclick=()=>{dismiss();ask(key==='restore'?'restore settings':key+' mode')};content.append(b)
 }
};
function confirmRei(m){
 hideVote();openPane('approval');
 let [title,desc]=modes[m.mode];$('title').textContent=title;content.append(make('p','',desc));
 if(m.command)content.append(make('strong','',m.command));
 const options=data.routineOptions||{};
 const fields=m.mode==='focus'?[['minutes','Minutes',25,1,99],['dim','Dim by (%)',10,0,50]]:m.mode==='night'?[['light','Maximum brightness (%)',20,5,100],['sound','Maximum volume (%)',15,0,100]]:[];
 for(let [key,label,initial,min,max] of fields){
  let row=make('label','line',label),field=make('input','cap');
  Object.assign(field,{id:'cap-'+key,type:'number',min,max,required:true,value:options[key]??initial});
  row.append(field);content.append(row)
 }
 if(m.items.length){
  if(m.mode!=='close')content.append(make('p','','Optional · Close selected windows. Save your work first.'));
  let list=make('div','choices');
  for(let item of m.items){
   let row=make('label','line'),box=make('input','');box.type='checkbox';box.value=item.id;
   row.append(box,make('span','',item.name+(item.title?' · '+item.title:'')),make('small','',item.memory+' MB'));list.append(row)
  }
  content.append(list)
 }
 let buttons=make('div','dialogEnd row'),cancel=make('button','hollow','Cancel'),ok=make('button','solid',({elevated:'Allow',lock:'Lock',close:'Close selected',restore:'Restore'})[m.mode]||'Start');
 buttons.append(cancel,ok);content.append(buttons);
 cancel.onclick=dismiss;cancel.focus();
 ok.onclick=()=>{
  for(let [key] of fields){
   const field=$('cap-'+key);if(!field.reportValidity())return;
   options[key]=Number(field.value)
  }
  if(fields.length){data.routineOptions=options;save()}
  const ids=all('.choices input:checked').map(x=>x.value);
  if(m.mode==='close'&&!ids.length){toast('Select a window first.');return}
  page='';dismiss();reiSend({op:'confirm',accepted:true,ids,minutes:options.minutes||25,options})
 }
}
function uiAction(action,value){
 switch(action){
 case 'theme':switchTheme(value);break;
 case 'launch':post('launch '+value);break;
 case 'tool':if(['services','deviceManager','resourceMonitor','chooseProgram'].includes(value))post(value);break;
 case 'page':if(value in label)go(value);else openPane(value);break;
 case 'timer':
  if(typeof value==='number'){setDuration(value);toggleTimer()}
  else if(value==='pause'&&data.end||value==='resume'&&!data.end)toggleTimer();
  else if(value==='reset'||value==='stop')resetTimer();
  break;
 case 'stats':go('speed');break;
 case 'search':$('kind').value='all';$('sort').value='best';q.value=value.slice(0,180);q.oninput();break;
 case 'large':go('large');break;
 case 'scan':$('appFilter').value=value||'';if(value)$('recent').checked=true;cache=null;go('clean');break
 }
}

const bars=Array.from({length:17},()=>make('span',''));
$('wave').append(...bars);
function wave(level){
 bars.forEach((bar,i)=>bar.style.height=(4+Math.min(1,level*1.5)*32*(.55+.45*Math.cos(i*1.35+performance.now()/90)))+'px')
}
function say(t){
 $('reply').textContent=$('pillText').textContent=t;answerBox.hidden=false
}
function clearReply(){
 answerBox.hidden=true;$('reply').textContent=$('heard').textContent=$('pillText').textContent=''
}
function stopping(){
 if(running)reiSend({op:'cancel'});
 hideVote();clearTimeout(fade);clearReply();
 if(compact)post('tuck')
}
function ask(text,voice=false,shortcut=false){
 if(running){if(voice)stopping();return}
 if(!ready){if(setupFailed)post('retryRei');else toast(input.placeholder);return}
 if(!voice&&!text.trim())return;
 if(!voice&&/^(?:help|commands|what can you do\??)$/i.test(text.trim())){
  clearTimeout(fade);input.value='';input.oninput();$('heard').textContent='Try a command';
  say('Find my travel budget\nRead my screen\nSet the volume to 40%\nOpen Downloads and then start a 25 minute timer\nSwitch to Evangelion mode\nStart focus mode');
  return
 }
 $('warning').hidden=true;
 if(page)dismiss();
 clearTimeout(tuck);clearTimeout(fade);
 running=true;voiceActive=voice;input.value='';input.oninput();
 $('heard').textContent=text;$('mic').innerHTML=ic('stop');$('mic').title='Stop';$('command').classList.add('live');
 say(voice?'Starting microphone…':'One moment…');
 const m=metrics,stats=m?`Processor ${Math.round(m.cpu)}%. Memory ${Math.round(100-100*m.free/m.total)}%. ${bytes(m.space)} free.${$('battery').textContent?' Battery '+$('battery').textContent+'.':''}`:'';
 reiSend({op:voice?'listen':'ask',text,shortcut,conversation:data.conversation!==false,shortcuts:links,screen:data.screen!==false,speed:data.speed||1.45,tactical:nerv(),sound:data.audio,speak:data.speak!==false,stats})
}
function finished(m){
 $('followStatus').hidden=true;$('eye').classList.remove('seeing');
 running=false;$('command').classList.remove('live');wave(0);
 $('mic').innerHTML=ic('mic');$('mic').title='Talk to Rei (Alt+Space)';
 if(page==='approval'||page==='choose'){page='';dismiss()}
 if(m.error)say(m.error);
 if(m.cancelled)clearReply();
 if(!m.error&&!m.cancelled&&!voiceActive){beep(645,.14);beep(865,.18,.08)}
 endVote('rei',!m.error&&!m.cancelled&&!m.incomplete);
 if(compact)tuck=setTimeout(()=>post('tuck'),m.cancelled?0:m.error?4700:2500);
 if($('reply').textContent.length<90)fade=setTimeout(clearReply,6000)
}
function reiEvent(m){
 if(m.frost&&data.theme==='liquid'){
  $('frost').style.backgroundImage='url(data:image/png;base64,'+m.frost+')';
  if(m.light>165||m.light<135)document.body.classList.toggle('bright',m.light>165)
 }
 if(m.corner&&data.corner!==m.corner){data.corner=m.corner;save()}
 if(m.mode==='corner'){
  $('restore').title=m.expanded?'Compact panel':'Larger panel';
  $('restore').innerHTML=ic(m.expanded?'side':'expand')
 }else if(m.mode){$('restore').title='Expand';$('restore').innerHTML=ic('expand')}
 if('frosted' in m){
  document.body.classList.toggle('frosted',m.frosted);
  if(!m.frosted){$('frost').style.backgroundImage='';document.body.classList.remove('bright')}
  glassFallback=m.glassFallback;updateGlassOptions()
 }
 if(m.zoom){
  $('zoomLabel').textContent=m.zoom+'%';
  if($('settingsZoom'))$('settingsZoom').textContent=m.zoom+'%';
  document.documentElement.style.setProperty('--zoom',m.zoom/100)
 }
 switch(m.rei){
 case 'setup':input.placeholder=m.message;setupFailed=false;break;
 case 'offline':ready=false;setupFailed=true;input.placeholder=m.message;input.title=m.message;
  if(running||compact)finished({error:m.message});break;
 case 'ready':ready=true;setupFailed=false;input.placeholder='Ask Rei…';input.title='Type a command or question';$('hintKey').hidden=!m.hotkey;break;
 case 'pill':compact=m.active;document.body.classList.toggle('hud',compact);if(!compact)clearTimeout(tuck);break;
 case 'wake':if(ready)ask('',true,true);else if(compact)post('tuck');break;
 case 'level':wave(m.value);break;
 case 'listening':
  $('followStatus').hidden=!m.follow;
  if(!m.follow)say('Listening…');else $('pillText').textContent='Listening for a follow-up…';
  break;
 case 'heard':$('followStatus').hidden=true;$('heard').textContent=m.message;say(m.message);break;
 case 'status':case 'partial':case 'answer':
  $('eye').classList.toggle('seeing',m.message==='Looking at the screen…');
  if(m.rei!=='answer')$('followStatus').hidden=true;
  if(m.playing&&voteTask==='rei')hideVote();
  say(m.message);if(m.rei==='partial')$('reply').scrollTop=$('reply').scrollHeight;break;
 case 'choose':chooseApp(m.items);break;
 case 'resolved':endVote('rei',!m.incomplete);break;
 case 'plan':if(m.major)beginVote('rei',m.count>1?m.count+' steps':'Rei');break;
 case 'start':if(voteTask==='rei'&&!['routine','restore','close','lock'].includes(m.action))allowVote();break;
 case 'confirm':confirmRei(m);break;
 case 'approved':beginVote('rei','System settings');allowVote();break;
 case 'ui':uiAction(m.action,m.value);break;
 case 'done':finished(m);break
 }
 if(m.scanning&&voteTask!=='cleanup'){beginVote('scan','Temporary files');allowVote()}
 if(m.cache)endVote('scan',!m.error);
 if(m.checking){beginVote('cleanup','Checking selection');allowVote()}
 if(m.cleaned||'eligible' in m)endVote('cleanup',!m.cleaned?.match(/cancel|skip|changed/i));
 if(m.error)endVote('cleanup',false);
 if(m.rei==='start'&&voteTask==='rei'&&m.step>1)$('voteLabel').textContent='Step '+m.step
}
window.chrome.webview.addEventListener('message',e=>reiEvent(e.data));
$('mic').onclick=()=>ask('',true);
$('silence').onclick=$('pillExit').onclick=stopping;
$('pillText').onclick=()=>post('expandRei');
input.onclick=()=>{if(setupFailed)post('retryRei')};
input.oninput=()=>{$('send').hidden=!input.value.trim();$('command').classList.toggle('typing',!$('send').hidden)};
$('command').onsubmit=e=>{e.preventDefault();ask(input.value)};
document.addEventListener('keydown',e=>{
 if(e.key==='Escape'&&(running||!answerBox.hidden)&&!page){
  e.stopImmediatePropagation();e.preventDefault();stopping()
 }else if(!page&&e.ctrlKey&&e.key.toLowerCase()==='j'){
  e.preventDefault();input.focus();input.select()
 }
},true);
applyTheme()
