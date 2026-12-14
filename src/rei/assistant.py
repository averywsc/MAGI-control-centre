"""Rei's one-request-at-a-time control loop. Uses private stdin/stdout, no server."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import ctypes
import json
import os
import queue
import threading
import time
import re

os.environ.update(HF_HUB_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1')
import numpy  # Load native CPU routines before any WinRT or keyboard threads.
import intent
import brain
import voice
import apps
import vision
import windows as win

out=threading.Lock()
def emit(kind,**data):
    with out:print(json.dumps(dict(rei=kind,**data)),flush=True)

class Cancelled(Exception):pass

class Reply:
    """Synthesize complete sentences as Qwen streams. Reveal each on playback start."""
    def __init__(self,router,spoken,speed):
        self.router=router
        self.spoken=spoken
        self.speed=speed
        self.used=0
        self.visible=''
        self.failed=False
        if spoken:
            self.queue=queue.Queue()
            self.thread=threading.Thread(target=self.play,daemon=True)
            self.thread.start()

    def show(self,text):
        self.visible=(self.visible+' '+text).strip()
        self.router.send('partial',message=self.visible,playing=True)

    def play(self):
        while True:
            text=self.queue.get()
            if text is None:return
            if self.router.stopped.is_set() or self.failed:continue
            try:voice.speak(text,self.router.stopped,self.speed,self.show)
            except Exception:self.failed=True

    def progress(self,text):
        if not self.spoken:
            self.router.send('partial',message=text)
            return
        for m in re.finditer(r'[.!?](?=\s)',text[self.used:550]):
            part=text[self.used:550][:m.end()]  # send at most one new sentence per update
            self.used+=len(part)
            self.queue.put(part.strip())
            break

    def finish(self,text):
        if self.spoken:
            rest=text[self.used:550].strip()
            if rest:self.queue.put(rest)
            self.close()
            if self.failed:text+=' Voice playback unavailable.'
        self.router.check()
        self.router.send('answer',message=text)

    def close(self):
        if self.spoken:
            self.queue.put(None)
            self.thread.join()
            self.spoken=False

class Router:
    """Adapted from OpenJarvis executor tool events. Only parsed user input enters dispatch."""
    def __init__(self,send=emit):
        self.send=send
        self.stopped=threading.Event()
        self.replies=queue.Queue()
        self.target=None
        self.history=[]
        self.context_time=0
        self.reply=None

    def check(self):
        if self.stopped.is_set():raise Cancelled()

    def request(self,kind,timeout,**params):
        self.send(kind,**params)
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            self.check()
            try:msg=self.replies.get(timeout=.12)
            except queue.Empty:continue
            if msg['op']==kind:return msg
        raise ValueError('That took too long. Please try again.')

    def ui(self,action,value=None):
        self.send('ui',action=action,value=value)

    def choose(self,options):
        answer=self.request('choose',60,items=[dict(name=x.name,source=x.source) for x in options])
        index=answer.get('index',-1)
        if not 0<=index<len(options):raise Cancelled()
        return options[index]

    def approve(self,command):
        grant=self.request('confirm',60,mode='elevated',items=[],command=command)
        if not grant.get('accepted'):raise Cancelled()
        self.send('approved')

    def dispatch(self,name,arg):
        if name=='access':
            if os.environ.get('MAGI_ADMIN')=='1':
                return 'MAGI and Rei are running as administrator. I ask before elevated actions. You do not need a separate login.'
            return 'MAGI is running with standard access. For administrator access, open Settings, then Administrator tools and select Restart as administrator. Approve the Windows prompt.'
        if name=='capabilities':
            return 'I can open installed apps. Say “Open Apple Music” or “Open Calculator”. If an app is missing, say “Choose a program” to browse for it.'
        if name=='picker':
            self.ui('tool','chooseProgram')
            return 'Choose the program you want to open.'
        if name in ('ask','screen'):
            text=None
            if name=='screen' and not self.screen:raise ValueError('Turn on screen context with the eye button first.')
            if self.screen:
                self.send('status',message='Looking at the screen…')
                try:text=brain.read_display(lambda:self.request('beginScreen',3),lambda:self.send('endScreen'),arg,self.stopped)
                except Cancelled:raise
                except Exception:
                    if name=='screen':raise ValueError('I couldn’t read this display.')
                if name=='screen' and not (text or '').strip():raise ValueError('I couldn’t read any text. Try enlarging the window.')
                if name=='screen' and re.match(r'^read\b',arg):return text
            self.check()
            self.send('status',message='Thinking…')
            result=brain.answer(arg,text,self.stopped,self.reply.progress,self.history,name=='screen')
            self.check()
            self.history=(self.history+[(arg,result)])[-4:]
            return result
        if name=='running':
            names=list(dict.fromkeys(apps.friendly(row['name']) for row in win.windows()))
            return 'Open apps include '+', '.join(names[:14])+'.' if names else 'I couldn’t find other open windows.'
        elevated=os.environ.get('MAGI_ADMIN')=='1'
        if elevated and name in ('volume','brightness','desktop','snap','windows','media') and arg!='title':
            self.approve(self.last_command)
        if name in ('routine','close','lock','restore'):
            mode=arg if name=='routine' else name
            items=win.windows() if mode in ('close','focus','gaming') else []
            if mode=='close' and arg:
                ranked=apps.matches(arg,[apps.App(apps.friendly(i['name']),'Window',i,i['name']) for i in items])
                keys={apps.canonical(i.target['name']) for score,i in ranked}
                items=[i for i in items if apps.canonical(i['name']) in keys]
            if mode=='close' and not items:raise ValueError('No open apps to review.')
            reply=self.request('confirm',120,mode=mode,items=items)
            if not reply.get('accepted'):raise Cancelled()
            chosen=[row for row in items if row['id'] in reply.get('ids',[])]
            self.check()
            self.send('approved')
            if mode=='close':return win.close_selected(chosen) or 'No windows selected.'
            if mode=='lock':return win.run(name,arg)
            if mode=='gaming':
                # Release our own cached models and their native allocations.
                import gc
                for model in (brain.model,vision.model,voice.speaker,voice.whisper,voice.vad):model.cache_clear()
                gc.collect()
            return win.routine(mode,chosen,max(1,min(int(reply.get('minutes',25)),99)),self.send,reply.get('options'))
        if name=='clipboard':
            import pyperclip
            arg=' '.join(pyperclip.paste().split())[:180]
            if not arg:raise ValueError('Copy some text first.')
            name='search'
        if name=='open':
            panel={'device manager':'deviceManager','services':'services','resource monitor':'resourceMonitor'}.get(arg)
            if panel:
                if elevated:self.approve('Open '+arg)
                self.ui('tool',panel)
                return 'Opening '+arg+'.'
            page={'home':'home','my tools':'tools','tools':'tools','performance':'speed','clean up':'clean',
                  'file search':'files','notes':'notes','tasks':'tasks','focus timer':'timer','magi settings':'settings','admin tools':'admin','administrator tools':'admin'}.get(arg)
            if page:
                self.ui('page',page)
                return 'Opened '+arg+'.'
            approve=(lambda label:self.approve('Open '+label)) if elevated else None
            return win.launch(arg,self.choose,self.shortcuts,lambda index:self.ui('launch',index),approve)
        if name in ['search','large','scan','stats','theme','timer']:
            self.ui(name,arg)
            return {'search':'Showing file matches.','large':'Showing your largest files.',
                    'scan':'Checking temporary files. You choose what to remove.',
                    'stats':self.stats,'theme':{'glass':'Tokyo Glass.','liquid':'Liquid Glass.','nerv':'Evangelion mode.'}.get(arg,'Theme updated.') if name=='theme' else '',
                    'timer':str(arg)+' minute timer started.' if isinstance(arg,int) else 'Timer updated.'}[name]
        return win.run(name,arg,self.target)

    def run(self,msg):
        if time.monotonic()-self.context_time>120:self.history.clear()
        self.stats=msg.get('stats') or 'Showing current usage.'
        self.shortcuts=msg.get('shortcuts',[])
        self.screen=msg.get('screen',False)
        speech=msg['op']=='listen'
        follow=False
        if speech:self.history.clear()
        try:
            self.target=last_target or win.foreground()
            while True:
                self.check()
                text=msg.get('text','')[:1200]
                if speech:
                    voice.vad()
                    self.check()
                    if not follow and msg.get('sound'):
                        try:voice.play_chime('wake',msg.get('tactical'))
                        except Exception:pass
                    if follow and self.stopped.wait(.25):raise Cancelled()
                    def send(kind,**data):
                        if kind=='listening':data['follow']=follow
                        self.send(kind,**data)
                    try:audio=voice.listen(self.stopped,send)
                    except Exception:raise ValueError('Check microphone access and your default input device.')
                    self.check()
                    if len(audio):self.send('status',message='Transcribing…')
                    text=voice.transcribe(audio)
                    self.check()
                    if not text:
                        if follow:break
                        raise ValueError('I didn’t hear you. Try again.')
                    self.send('heard',message=text)
                if intent.clean(text) in ('stop listening','end conversation','goodbye','bye rei','never mind','nevermind','that’s all',"that's all",'thanks rei','cancel'):
                    self.history.clear()
                    self.send('answer',message='Conversation ended.')
                    break
                self.last_command=text
                steps=intent.plan(text)
                if not steps:raise ValueError('What would you like me to do?')
                self.reply=Reply(self,speech and msg.get('speak',True),msg.get('speed',1.45))
                major=len(steps)>1 or steps[0][0] in ('routine','restore','ask','screen','scan','close')
                self.send('plan',count=len(steps),major=major)
                results=[]
                for i,(name,arg) in enumerate(steps):
                    self.check()
                    self.send('start',action=name,step=i+1)
                    try:result=self.dispatch(name,arg)[:4096]
                    except (ValueError,RuntimeError) as exc:
                        if type(exc) is ValueError and len(str(exc))<150 and '<' not in str(exc):raise
                        raise ValueError('I couldn’t complete that step. Check your settings.')
                    self.check()
                    results.append(result)
                    self.send('end',step=i+1,message=result)
                reply=' '.join(results)
                incomplete=any(s in reply for s in ('Couldn’t change','Check Do not disturb','No previous settings'))
                self.send('resolved',incomplete=incomplete)
                self.reply.finish(reply)
                self.context_time=time.monotonic()
                if not speech or not msg.get('conversation') or any(k=='lock' for k,v in steps):break
                follow=True
                self.target=win.foreground() or self.target
            self.send('done')
        except Cancelled:self.send('done',cancelled=True)
        except Exception as e:
            problem=str(e) if type(e) is ValueError else 'I couldn’t finish that. Check the app or device and try again.'
            self.send('done',error=problem)
        finally:
            if self.reply:self.reply.close()
            if speech or self.stopped.is_set():self.history.clear()

class Hotkey:
    """Filter at the hook. Ignore unrelated keys and suppress repeat until keyup."""
    def __init__(self,activate,alt=lambda:bool(ctypes.windll.user32.GetAsyncKeyState(0x12)&0x8000)):
        self.held=False
        self.activate=activate
        self.alt=alt
    def event(self,msg,data):
        if data.vkCode!=32:return False
        if msg in (256,260) and (self.held or getattr(data,'flags',0)&0x20 or self.alt()):
            if not self.held:
                self.held=True
                self.activate()
            self.listener.suppress_event()
        elif msg in (257,261) and self.held:
            self.held=False
            self.listener.suppress_event()
        return False
    def start(self):
        from pynput import keyboard
        self.listener=keyboard.Listener(win32_event_filter=self.event)
        self.listener.start()
        self.listener.wait()

last_target=None
def main():
    global last_target
    import pythoncom
    requests=queue.Queue()
    busy=threading.Event()
    def worker_event(event,**data):
        # A client may submit immediately after reading the completion event.
        if event=='done':busy.clear()
        emit(event,**data)
    router=Router(worker_event)
    def worker():
        pythoncom.CoInitialize()
        try:
            while True:
                msg=requests.get()
                if msg is None:return
                router.run(msg)
        finally:pythoncom.CoUninitialize()
    thread=threading.Thread(target=worker,daemon=True)
    thread.start()
    def wake():
        global last_target
        try:last_target=win.foreground()
        except Exception:last_target=None
        emit('wake')
    shortcut=Hotkey(wake)
    enabled='--test' not in sys.argv
    if enabled:
        try:shortcut.start()
        except Exception:enabled=False
    emit('ready',hotkey=enabled)
    for line in sys.stdin:
        try:
            msg=json.loads(line)
            op=msg['op']
            if op=='cancel':router.stopped.set()
            elif op=='forget':router.history.clear()
            elif op in ('confirm','beginScreen','choose'):router.replies.put(msg)
            elif op in ('listen','ask') and not busy.is_set():
                if op!='listen' or not msg.get('shortcut'):last_target=None
                router.stopped.clear()
                router.replies=queue.Queue()
                busy.set()
                requests.put(msg)
        except (ValueError,KeyError,TypeError):continue
    router.stopped.set()
    requests.put(None)
    if enabled:shortcut.listener.stop()
    thread.join(.7)

if __name__=='__main__':main()
