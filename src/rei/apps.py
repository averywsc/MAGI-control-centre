"""Resolve spoken names using Windows registrations, trusted shortcut locations and live windows."""
import os
import re
import time
import unicodedata
import winreg
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path

# Friendly names, process stems and common speech recognition variants.
GROUPS=[
 ('apple music','applemusic','apple music windows'),
 ('google chrome','chrome','google crome','chrome browser'),
 ('microsoft edge','msedge','edge'),('mozilla firefox','firefox','fire fox'),
 ('visual studio code','vs code','v s code','vscode','code'),
 ('discord','dis cord','this cord','disk cord'),('spotify','spotify music','spot ify'),
 ('github desktop','git hub desktop'),('steam','steam client'),
 ('epic games launcher','epic games','epicgameslauncher'),
 ('riot client','riotclientservices'),('windows terminal','terminal','windowsterminal','wt'),
 ('microsoft teams','ms teams','teams'),('microsoft word','word','winword'),
 ('microsoft excel','excel'),('microsoft powerpoint','power point','powerpnt','powerpoint'),
 ('microsoft store','windows store'),('xbox','x box'),('notion','notion desktop'),
 ('adobe photoshop','photoshop'),('adobe premiere pro','premiere pro','premiere'),
 ('adobe after effects','after effects','afterfx'),('chatgpt','chat gpt','chat g p t'),
 ('brave','brave browser'),('opera gx','opera g x'),('calculator','calc'),
 ('notepad','note pad'),('file explorer','explorer','windows explorer')
]

def clean(name):
    return ' '.join(re.findall(r'[\w]+',unicodedata.normalize('NFKC',name).casefold().removesuffix('.exe').replace('_',' ')))

def key(name):
    return clean(name).replace(' ','')

families={key(alias):key(group[0]) for group in GROUPS for alias in group}

def canonical(name):
    k=key(name)
    return families.get(k,k)

def friendly(name):
    return {'applemusic':'Apple Music','code':'Visual Studio Code','msedge':'Microsoft Edge','chrome':'Google Chrome',
            'winword':'Word','powerpnt':'PowerPoint','discord':'Discord','steam':'Steam',
            'slack':'Slack','spotify':'Spotify','brave':'Brave','firefox':'Firefox'}.get(name.casefold(),name)

@dataclass
class App:
    name:str
    source:str
    target:object
    alias:str=''

def score(query,app):
    q=clean(query)
    label=clean(app.name)
    a=key(q)
    b=key(label)
    if not a or not b:return 0
    if a==b:return 100
    if canonical(q)==canonical(label):return 99
    if app.alias and canonical(q)==canonical(app.alias):return 96
    # A noisy transcript can suggest a music player, but must never auto-launch it.
    if canonical(label)=='applemusic' and re.fullmatch(r'(?:a|app|appl|ap ple|apple) music(?: week| weak| we| wick)?',q):return 94
    if len(a)<3:return 0
    plain=re.sub(r'\s+(?:20\d\d|x64|x86|64 bit|desktop app)$','',label)
    if canonical(plain)==canonical(q):return 96
    if set(q.split())<=set(label.split()):return 89
    if len(a)>=4 and (b.startswith(a) or b.endswith(a)):return 84
    if len(a)>=4:
        similarity=SequenceMatcher(None,a,b).ratio()
        if similarity>=.72:return int(similarity*85)
    return 0

def matches(query,entries):
    found={}
    for app in entries:
        rank=score(query,app)
        if not rank:continue
        k=key(app.name)
        if k not in found or found[k][0]<rank:found[k]=(rank,app)
    return sorted(found.values(),key=lambda pair:(-pair[0],len(pair[1].name),pair[1].name))[:7]

def catalog():
    import win32com.client
    shell=win32com.client.Dispatch('Shell.Application')
    try:
        folder=shell.NameSpace('shell:AppsFolder')
        for item in folder.Items():
            try:
                title=item.Name.strip()
                if title:yield App(title,'Windows',item)
            except Exception:continue
    except Exception:pass
    for env in ('APPDATA','PROGRAMDATA'):
        folder=Path(os.environ[env])/r'Microsoft\Windows\Start Menu\Programs'
        for base,dirs,files in os.walk(folder):
            dirs[:]=[d for d in dirs if d.casefold()!='startup' and not (Path(base)/d).is_junction()]
            for f in files:
                if f.lower().endswith('.lnk'):
                    path=Path(base)/f
                    yield App(path.stem,'Shortcut',path)
    for hive in (winreg.HKEY_CURRENT_USER,winreg.HKEY_LOCAL_MACHINE):
        try:
            with winreg.OpenKey(hive,r'Software\Microsoft\Windows\CurrentVersion\App Paths') as root:
                for i in range(winreg.QueryInfoKey(root)[0]):
                    try:
                        alias=winreg.EnumKey(root,i)
                        if not alias.casefold().endswith('.exe'):continue
                        exe=Path(os.path.expandvars(winreg.QueryValue(root,alias).strip('" ')))
                        if exe.is_absolute() and not str(exe).startswith('\\\\') and exe.suffix.lower()=='.exe' and exe.is_file():
                            yield App(friendly(exe.stem),'Registered app',exe,alias)
                    except (OSError,TypeError,AttributeError):continue
        except OSError:pass

_cache=[]
_until=0
def installed(refresh=False):
    global _cache,_until
    if refresh or time.monotonic()>=_until:
        _cache=list(catalog())
        _until=time.monotonic()+90
    return _cache

def candidates(query,windows,shortcuts=()):
    live=[App(friendly(row['name']),'Open window',row,row['name']) for row in windows]
    saved=[App(name,'My tools',i) for i,name in enumerate(shortcuts) if name]
    # A running window wins ties. Avoid replacing an existing session with a second launch.
    ranked=matches(query,live+saved+installed())
    if not ranked:
        ranked=matches(query,live+saved+installed(True))
    return ranked

def activate(app):
    if app.source=='Open window':
        import win32gui
        import win32process
        hwnd=int(app.target['id'])
        if not win32gui.IsWindow(hwnd) or win32process.GetWindowThreadProcessId(hwnd)[1]!=app.target['pid']:
            raise ValueError('That window is no longer available.')
        if win32gui.IsIconic(hwnd):win32gui.ShowWindow(hwnd,9)
        try:win32gui.SetForegroundWindow(hwnd)
        except Exception:pass
        if win32gui.GetForegroundWindow()!=hwnd:
            win32gui.FlashWindow(hwnd,True)
            return app.name+' is already open. Select it on the taskbar.'
    elif app.source=='Windows':
        app.target.InvokeVerb()
    elif app.source in ('Shortcut','Registered app'):
        os.startfile(app.target)
    else:raise ValueError('Choose the app again.')
    return 'Opened '+app.name+'.'
