window.addEventListener('error',e=>window.issue=e.message);window.qa={};window.chrome.webview.addEventListener('message',e=>{if('glassTest' in e.data)qa[e.data.glassKind+'Test']=e.data.glassTest});window.overflow=[];window.check=(key)=>{if($('scroll').scrollWidth>$('scroll').clientWidth+1||document.documentElement.scrollWidth>innerWidth)overflow.push(key);return [key,overflow]};[idx,engine,loaded]
switchTheme('glass');data.screen=true;data.effect='blur';data.zoom=100;zoomBy(0);data.alias='Avery';data.audio=false;data.alerts=true;$('hintKey').hidden=false;prefs();[...document.fonts].map(f=>f.family)
!1800
window.qa.fonts=['800 18px Shippori','500 18px "DM Sans"','490 48px Newsreader','italic 460 48px Newsreader'].every(f=>document.fonts.check(f));check('home')
#home
?ready && engine && !idx.indexing && idx.smart>0
ask('search my files for travel budget')
?!!document.querySelector('.filename b') && !running
window.qa.search=document.querySelector('.filename b')?.textContent==='yellow.txt';check('files')
#matches
stopping();go('clean')
!900
document.querySelector('#caches input')?.click();$('remove').click();check('cleanup')
!1000
window.qa.clean=window.testEligible===1;[cache?.length,window.testEligible]
#clean
$('recent').click()
!820
$('appFilter').value='Example';filterCache();$('selectShown').click();qa.group=selected().length===2;$('remove').click()
!700
qa.recheck=window.testEligible===2;check('app-cache')
#app-cache
$('appFilter').value='';filterCache()
go('speed');check('speed')
go('tools');check('tools')
#tools
openPane('folders');check('folders')
#folders
dismiss();go('home');post('side')
!750
#side
window.qa.side=mode==='side';check('side')
go('speed');check('side-speed')
go('tools');check('side-tools')
go('clean');check('side-clean')
go('files');check('side-search')
go('home');post('side')
!700
@860 580
#small
check('small')
@1350 860
!500
[qa,idx,window.issue,overflow]
#dashboard
ask('switch to evanglaiton miode')
!690
qa.theme=nerv()&&ready&&!running;stopping();check('tactical')
#tactical
go('clean');doScan()
!550
#voting
!1200
go('home');post('full')
!600
qa.full=mode==='full';check('tactical-full')
#tactical-full
$('theme').click();qa.liquid=document.body.classList.contains('liquid');check('liquid')
!600
qa.corner=mode==='corner'&&innerWidth<=410&&innerHeight<=280&&$('scroll').scrollHeight<=$('scroll').clientHeight+1;[innerWidth,innerHeight,$('scroll').scrollHeight,$('scroll').clientHeight,mode]
%glass
data.effect='clear';applyTheme()
%glass
data.effect='blur';applyTheme()
document.dispatchEvent(new KeyboardEvent('keydown',{key:'-',ctrlKey:true}));document.querySelector('[data-zoom=\"-10\"]').click()
!560
qa.zoom=$('zoomLabel').textContent==='80%';check('zoom')
#zoom
zoomBy(0);$('theme').click();qa.toggle=data.theme==='glass';check('glass-full')
#glass-full
post('full')
!450
post('side')
!500
$('theme').click();check('tactical-side')
#tactical-side
$('theme').click();check('liquid-side')
!460
post('corner tl')
!420
$('restore').click()
!520
qa.expand=innerHeight>275&&innerHeight<330&&innerWidth>430&&data.corner==='tl';[mode,innerWidth,innerHeight,qa.expand]
#liquid-side
$('restore').click();post('corner br')
!440
go('clean');check('liquid-clean')
!440
qa.detail=innerHeight>490&&innerWidth<=410;[innerWidth,innerHeight]
#liquid-clean
go('home');switchTheme('nerv');
!480
openPane('settings');qa.preferences=!!$('speechRate')&&!!$('vision')&&!!$('settingsZoom')&&!!$('glassEffect')
#preferences
dismiss();openPane('admin');qa.admin=!!content.querySelector('[data-do="deviceManager"]')&&!!$('adminPrompt')&&!!content.querySelector('[data-do="chooseProgram"]');dismiss()
$('modes').click();qa.routines=content.querySelectorAll('.routine').length===4
#routines
dismiss();confirmRei({mode:'focus',items:[{id:'12',name:'Example',memory:222}]});qa.confirm=content.querySelectorAll('input:checked').length===0
#focus
dismiss();post('side')
!650
window.qa.threshold=false;watch('cpu',false);watch('cpu',true,'High','Test',()=>{},1000);watch('cpu',true,'High','Test',()=>{},30999);qa.early=$('warning').hidden;watch('cpu',true,'High','Test',()=>{},31001);qa.threshold=!$('warning').hidden;$('warning').lastElementChild.click();post('test-wake')
!550
reiEvent({rei:'listening'});wave(.7);qa.wake=running&&compact;[innerWidth,innerHeight,compact,running]
#tactical-pill
uiAction('theme','glass');wave(.83)
#glass-pill
reiEvent({rei:'done',cancelled:true})
!550
[qa,window.issue,overflow]
qa.preferences&&qa.admin&&qa.blurTest&&qa.clearTest&&qa.corner&&qa.detail&&qa.expand&&qa.liquid&&qa.zoom&&qa.group&&qa.recheck&&qa.threshold&&qa.early&&qa.toggle&&qa.wake&&qa.confirm&&qa.routines&&qa.theme&&qa.full&&qa.side&&qa.clean&&qa.search&&qa.fonts&&!window.issue&&!overflow.length?'PASS':'FAIL'
