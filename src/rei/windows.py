"""Typed, allowlisted Windows actions. No shell or arbitrary command execution."""
import asyncio
import ctypes as ct
from ctypes import wintypes as wt
import json
import os
from pathlib import Path
import re
import subprocess
import time
import uuid
import winreg

import apps
import psutil
import win32gui
import win32process

root=Path(__file__).resolve().parent
owner=int(os.environ.get('MAGI_PID',os.getppid()))
system=Path(os.environ['SystemRoot'])/'System32'
prefs=r'Software\Microsoft\Windows\CurrentVersion\Themes\Personalize'
last=root.parent/'before-routine.json'

def bounded(target,old):
    if isinstance(target,str) and target.startswith(('+','-')):
        target=round(old)+int(target)
    return max(0,min(100,int(target)))

def sound(arg=None):
    from pycaw.pycaw import AudioUtilities as Audio
    if arg is None:
        ep=Audio.GetSpeakers().EndpointVolume
        return round(ep.GetMasterVolumeLevelScalar()*100)
    value=arg['value']
    app=arg['app'].casefold()
    if not app:
        ep=Audio.GetSpeakers().EndpointVolume
        if value in ('mute','unmute'):
            ep.SetMute(value=='mute',None)
            return 'Sound muted.' if value=='mute' else 'Sound on.'
        percent=bounded(value,ep.GetMasterVolumeLevelScalar()*100)
        ep.SetMasterVolumeLevelScalar(percent/100,None)
        return 'Volume '+str(percent)+'%.'
    name=apps.canonical(app)
    found=[]
    for session in Audio.GetAllSessions():
        try:
            if session.Process and apps.canonical(session.Process.name())==name:
                controller=session.SimpleAudioVolume
                if value in ('mute','unmute'):
                    controller.SetMute(value=='mute',None)
                    found.append('muted' if value=='mute' else 'unmuted')
                else:
                    amount=bounded(value,controller.GetMasterVolume()*100)
                    controller.SetMasterVolume(amount/100,None)
                    found.append(str(amount)+'%')
        except (psutil.Error,OSError):pass
    if not found:raise ValueError('No sound from '+app+' yet. Try playing something in that app first.')
    return app.capitalize()+' volume '+found[-1]+'.'

def brightness(value=None):
    import screen_brightness_control as display
    level=display.get_brightness(display=0)[0]
    if value is None:return level
    percent=max(5,bounded(value,level))
    display.set_brightness(percent,display=0)
    return 'Brightness '+str(percent)+'%.'

async def media(cmd):
    from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as Manager
    session=(await Manager.request_async()).get_current_session()
    if not session:raise ValueError('No music or video is playing.')
    if cmd=='title':
        song=await session.try_get_media_properties_async()
        return ' by '.join(x for x in [song.title,song.artist] if x) or 'No title available.'
    f={'play':'play','resume':'play','skip':'skip_next','next':'skip_next','previous':'skip_previous','pause':'pause','stop':'stop'}[cmd]
    if not await getattr(session,'try_'+f+'_async')():raise ValueError('This player does not support that control.')
    return {'play':'Playing.','pause':'Paused.','stop':'Stopped.','skip_previous':'Previous track.','skip_next':'Next track.'}[f]

def theme(mode=None):
    keys=['AppsUseLightTheme','SystemUsesLightTheme']
    if mode is None:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,prefs) as k:return [winreg.QueryValueEx(k,s)[0] for s in keys]
    if mode=='toggle':mode='dark' if theme()[0] else 'light'
    values=mode if isinstance(mode,list) else [int(mode=='light')]*2
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER,prefs,0,winreg.KEY_SET_VALUE) as k:
        for key,val in zip(keys,values):winreg.SetValueEx(k,key,0,winreg.REG_DWORD,int(val))
    ct.windll.user32.SendMessageTimeoutW(0xffff,0x1a,0,'ImmersiveColorSet',2,1500,None)
    return 'Windows colours updated.'

def scheme(new=None):
    exe=str(system/'powercfg.exe')
    def run(*args):
        return subprocess.check_output([exe,*args],creationflags=0x08000000,stderr=subprocess.DEVNULL).decode('ascii','ignore')
    def guid(text):return re.search(r'[\da-fA-F-]{36}',text)[0]
    lib=ct.windll.powrprof
    if new is None:
        actual=ct.create_string_buffer(16)
        overlay=None
        if hasattr(lib,'PowerGetActualOverlayScheme') and lib.PowerGetActualOverlayScheme(ct.byref(actual))==0:
            overlay=str(uuid.UUID(bytes_le=actual.raw))
        return [guid(run('/getactivescheme')),overlay]
    if isinstance(new,list):
        run('/setactive',str(uuid.UUID(new[0])))
        if new[1] and lib.PowerSetActiveOverlayScheme(uuid.UUID(new[1]).bytes_le)!=0:
            raise ValueError('Windows could not restore the previous power mode.')
        return 'Power settings restored.'
    high='8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c'
    if high in run('/list').lower():
        run('/setactive',high)
        return 'High performance on.'
    if lib.PowerSetActiveOverlayScheme(uuid.UUID('ded574b5-45a0-4f42-8737-46345c09c238').bytes_le)!=0:
        raise ValueError('Best performance is unavailable. Check Windows power settings.')
    return 'Best performance on.'

def chord(*keys):
    from pynput.keyboard import Controller,Key
    ctl=Controller()
    keys=[getattr(Key,key) if len(key)>1 else key for key in keys]
    with ctl.pressed(*keys[:-1]):ctl.tap(keys[-1])

def quiet(on=True):
    # Windows 11 exposes focus state but starting a system Focus session requires
    # a restricted token. Use the named, visible Do not disturb toggle, if present.
    import uiautomation as ui
    chord('cmd','n')
    try:
        time.sleep(.65)
        panel=ui.GetForegroundControl()
        p=psutil.Process(win32process.GetWindowThreadProcessId(panel.NativeWindowHandle)[1])
        if p.name().lower() not in ('shellexperiencehost.exe','explorer.exe','shellhost.exe','startmenuexperiencehost.exe'):
            raise ValueError('Open Notifications and turn on Do not disturb.')
        safe_panel=True
        for control,depth in ui.WalkControl(panel,maxDepth=15):
            if control.ControlTypeName!='ButtonControl':continue
            label=control.Name.lower()
            if 'do not disturb' not in label:continue
            if 'turn off' in label or 'turn on' in label:
                before='turn off' in label
                if before!=on:control.GetInvokePattern().Invoke()
            else:
                toggle=control.GetTogglePattern()
                if not toggle:break
                before=bool(toggle.ToggleState)
                if before!=on:toggle.Toggle()
            time.sleep(.2)
            return before
        raise ValueError('Use Windows Notifications to set Do not disturb.')
    finally:
        if locals().get('safe_panel') and win32gui.GetForegroundWindow()==getattr(locals().get('panel'),'NativeWindowHandle',0):chord('esc')

def windows():
    # Only ordinary, visible windows in the current session. Avoid services and shell windows.
    items=[]
    def visit(h,_):
        try:
            if not win32gui.IsWindowVisible(h) or not win32gui.GetWindowText(h) or win32gui.GetWindow(h,4):return
            pid=win32process.GetWindowThreadProcessId(h)[1]
            p=psutil.Process(pid)
            n=p.name().removesuffix('.exe')
            if n.casefold() in {'system','explorer','shellexperiencehost','applicationframehost','loginui','lockapp','taskmgr','searchhost','dwm','textinputhost','securityhealthsystray','windowssecurity'}:return
            if pid==owner or n.casefold().replace('-',' ')=='magi control centre':return
            items.append({'id':str(h),'pid':pid,'name':n,'title':win32gui.GetWindowText(h)[:80],'memory':p.memory_info().rss//1048576})
        except Exception:pass
    win32gui.EnumWindows(visit,None)
    return sorted(items,key=lambda o:-o['memory'])

def close_selected(selected):
    count=0
    allowed={(row['id'],row['pid']) for row in selected}
    for row in windows():
        if (row['id'],row['pid']) in allowed:
            win32gui.PostMessage(int(row['id']),0x10,0,0)
            count+=1
    return 'Asked '+str(count)+' windows to close.' if count else ''

def foreground():
    h=win32gui.GetForegroundWindow()
    if h and win32process.GetWindowThreadProcessId(h)[1]!=owner:return h
    return None

def snap(side,target):
    if target is None:
        # A typed command puts MAGI in front of the previous window.
        available={int(w['id']) for w in windows()}
        order=[]
        win32gui.EnumWindows(lambda h,_:order.append(h),None)
        target=next((h for h in order if h in available and not win32gui.IsIconic(h)),None)
    if not target or not win32gui.IsWindow(target):raise ValueError('Select a window first, then press Alt+Space.')
    if win32gui.IsIconic(target):win32gui.ShowWindow(target,9)
    win32gui.SetForegroundWindow(target)
    if win32gui.GetForegroundWindow()!=target:raise ValueError('Select the window first, then press Alt+Space.')
    chord('cmd',side)
    return 'Snapped '+side+'.'

def launch(name,choose=None,shortcuts=(),launch_link=None,approve=None):
    # Match Start menu links by name only. No argument strings or paths from speech.
    import win32com.client
    known={'file explorer':os.path.join(os.environ['WINDIR'],'explorer.exe'),
           'explorer':os.path.join(os.environ['WINDIR'],'explorer.exe'),
           'notepad':str(system/'notepad.exe'),'calculator':str(system/'calc.exe'),
           'task manager':str(system/'taskmgr.exe'),'settings':'ms-settings:',
           'power settings':'ms-settings:powersleep','startup apps':'ms-settings:startupapps',
           'storage settings':'ms-settings:storagesense','recycle bin':'shell:RecycleBinFolder'}
    name={'windows explorer':'file explorer','note pad':'notepad'}.get(name,name)
    if name in known:
        if approve:approve(name)
        os.startfile(known[name])
    elif name in ['documents','downloads','pictures','music','videos','desktop']:
        if approve:approve(name)
        shell=win32com.client.Dispatch('Shell.Application')
        shell.Explore('shell:'+('Personal' if name=='documents' else 'My '+name.title() if name in ('pictures','music','videos') else name.title()))
    else:
        choices=apps.candidates(name,windows(),shortcuts)
        if not choices:raise ValueError('No matching app. Say “Choose a program” to browse, or add a shortcut in My tools.')
        rank,app=choices[0]
        if rank<96 or (len(choices)>1 and rank<100 and rank==choices[1][0]):
            if not choose:raise ValueError('Did you mean '+app.name+'?')
            app=choose([a for _,a in choices])
        if approve:approve(app.name)
        if app.source=='My tools':
            launch_link(app.target)
            return 'Opening '+app.name+'.'
        return apps.activate(app)
    return 'Opened '+name+'.'

def run(action,arg,target=None):
    if action=='volume':return sound(arg)
    if action=='brightness':return brightness(arg)
    if action=='media':return asyncio.run(media(arg))
    if action=='windows':return theme(arg)
    if action=='open':return launch(arg)
    if action=='snap':return snap(arg,target)
    if action=='desktop':
        import win32com.client
        win32com.client.Dispatch('Shell.Application').MinimizeAll()
        return 'Windows minimised.'
    if action=='lock':
        if not ct.windll.user32.LockWorkStation():raise ValueError('Windows could not lock.')
        return 'Locked.'
    raise ValueError('That control is unavailable.')

def routine(mode,chosen,minutes,emit,options=None):
    options=options or {}
    controls={'brightness':brightness,'volume':lambda value=None:sound() if value is None else sound({'value':value,'app':''}),
              'colour':theme,'power':scheme}
    results=[]
    restore=mode=='restore'
    if restore:
        if not last.exists():return 'No previous settings to restore.'
        before=json.loads(last.read_text(encoding='utf8'))
        changes=before.copy()
    else:
        before={}
        changes={'focus':{'brightness':'-'+str(min(50,max(0,int(options.get('dim',10))))),'notifications':True},
                 'gaming':{'power':'high'},
                 'night':{'brightness':max(5,bounded(options.get('light',20),20)),'volume':bounded(options.get('sound',15),15),'colour':'dark'}}[mode]
    def persist():
        if before:
            tmp=last.with_suffix('.new')
            tmp.write_text(json.dumps(before),encoding='utf8')
            tmp.replace(last)
        elif restore:last.unlink(missing_ok=True)
    for name,value in changes.items():
        try:
            if name=='notifications':
                old=quiet(value)
                if not restore:before[name]=old
                message='Notifications updated.'
            else:
                control=controls[name]
                if not restore:
                    before[name]=control()
                    persist()
                if mode=="night" and name in ("brightness","volume"):value=min(value,before[name])
                message=control(value)
            if restore:before.pop(name,None)
            persist()
            results.append(message)
        except Exception:
            results.append('Check Do not disturb in Windows.' if name=='notifications' else 'Couldn’t change '+name+'.')
    if chosen:results.append(close_selected(chosen))
    if mode=='focus':
        emit('ui',action='timer',value=minutes)
        results.append(str(minutes)+' minute timer started.')
    if mode=='gaming':
        emit('ui',action='scan',value=None)
        results.append('Review temporary files before removing them.')
    return ' '.join(filter(None,results))

