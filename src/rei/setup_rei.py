"""Bootstrap only the versioned per-user runtime. Network is never used by the assistant."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

here=Path(__file__).resolve().parent
root=Path(os.environ['LOCALAPPDATA'])/'MAGI Control Centre'/'Rei-v1'
python=root/'venv/Scripts/python.exe'

def progress(message):
    print(json.dumps(dict(rei='setup',message=message)),flush=True)

def fetch(name,url,size,digest):
    path=root/name
    path.parent.mkdir(exist_ok=True,parents=True)
    part=path.with_suffix(path.suffix+'.part')
    def valid(p):
        if not p.exists() or p.stat().st_size!=size:return False
        with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()==digest
    if valid(path):return
    label='Rei vision' if name in ('vision.gguf','projector.gguf') else 'Whisper' if 'whisper' in name else 'Qwen' if 'qwen' in name else 'Kokoro'
    for attempt in range(3):
        progress('Downloading '+label+' · '+str(round(size/1e6))+' MB')
        proc=subprocess.Popen([str(Path(os.environ['SystemRoot'])/'System32/curl.exe'),'-fsSL',
                               '--max-time','1800','--proto','=https',url,'-o',part])
        while proc.poll() is None:
            if part.exists():progress('Downloading '+label+' · '+str(round(100*part.stat().st_size/size))+'%')
            time.sleep(.7)
        if not proc.returncode and valid(part):
            part.replace(path)
            return
    part.unlink(missing_ok=True)
    raise RuntimeError('Could not verify '+name)

def setup():
    root.mkdir(parents=True,exist_ok=True)
    req=here/'requirements.txt'
    models=here/'models.json'
    assets=json.loads(models.read_text(encoding='utf-8-sig'))
    version=hashlib.sha256(req.read_bytes()+models.read_bytes()).hexdigest()
    marker=root/'ready.txt'
    if (marker.exists() and marker.read_text()==version and python.exists()
        and all((root/key).is_file() and (root/key).stat().st_size==value[1] for key,value in assets.items())):return
    if not python.exists():
        progress('Preparing Python for Rei…')
        subprocess.check_call([sys.executable,'-I','-m','venv',root/'venv'],stdout=sys.stderr)
    def pip(*args):
        subprocess.check_call([python,'-I','-m','pip','--disable-pip-version-check',*args],stdout=sys.stderr)
    packages=req.read_text(encoding='utf-8-sig').splitlines()
    for n in [False,True]:
        progress('Installing the local model reader…' if n else 'Installing voice and desktop controls…')
        index=['--index-url','https://abetlen.github.io/llama-cpp-python/whl/cpu'] if n else []
        pip('install','--only-binary=:all:','--no-deps',*index,*[p for p in packages if p and p.startswith('llama_')==n])
    pip('check')
    progress('Checking local models…')
    for k,v in assets.items():fetch(k,*v)
    marker.write_text(version)

if __name__=='__main__':setup()
