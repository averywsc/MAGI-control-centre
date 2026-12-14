"""Offline search worker. Receives commands and returns JSON messages over pipes."""
import os, sys, re, time, json, logging, stat, zipfile, threading, traceback, ctypes
from pathlib import Path
from collections import Counter
from xml.etree import ElementTree
from concurrent.futures import ThreadPoolExecutor
from itertools import islice
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here/'packages'))
os.environ.update(OPENBLAS_NUM_THREADS="1",OMP_NUM_THREADS="1",TOKENIZERS_PARALLELISM="false",HF_HUB_OFFLINE="1")
logging.disable(logging.CRITICAL)
lock=threading.Lock()
def emit(**obj):
    with lock: print(json.dumps(obj,ensure_ascii=True),flush=True)
def localpath(p):
    p=Path(p)
    if not p.is_absolute() or len(p.drive)!=2 or ctypes.windll.kernel32.GetDriveTypeW(p.anchor) not in (2,3):return False
    try:
        for a in [p,*p.parents]:
            if a.lstat().st_file_attributes & (0x400|0x1000|0x40000|0x400000):return False
        return True
    except OSError:return False
def model_init():
    global np, session, tokenizer,available
    try:
        import numpy as np,onnxruntime as ort
        from tokenizers import Tokenizer
        opts=ort.SessionOptions()
        opts.intra_op_num_threads=2
        opts.inter_op_num_threads=1
        opts.add_session_config_entry('session.intra_op.allow_spinning','0')
        session=ort.InferenceSession(str(here/'model.onnx'),sess_options=opts,providers=['CPUExecutionProvider'])
        tokenizer=Tokenizer.from_file(str(here/'tokenizer.json'))
        tokenizer.enable_truncation(max_length=96)
        tokenizer.enable_padding(pad_id=0,pad_token='[PAD]')
        available=True
    except Exception as e:
        available=False
        print(type(e).__name__,str(e),file=sys.stderr)
def encode(strings):
    batch=tokenizer.encode_batch(strings)
    ids=np.array([a.ids for a in batch],np.int64)
    mask=np.array([a.attention_mask for a in batch],np.int64)
    output=session.run(None,{'input_ids':ids,'attention_mask':mask,'token_type_ids':np.zeros_like(ids)})[0]
    vec=(output*mask[:,:,None]).sum(axis=1).astype(np.float32)
    return vec/np.maximum(np.linalg.norm(vec,axis=1,keepdims=True),1e-8)
skip={'.git','node_modules','__pycache__','appdata','windows','program files','program files (x86)','programdata','system volume information','$recycle.bin','venv','site-packages','packages','cache','caches','webview','webview2','temp','local settings','application data'}
def walk(root,cache=False):
    if not localpath(root):return
    stack=[str(root)]
    while stack:
        try:
            with os.scandir(stack.pop()) as scan:
                for ent in scan:
                    try:
                        f=ent.stat(follow_symlinks=False)
                        if f.st_file_attributes & (0x400|0x1000|0x40000|0x400000|0x6):continue
                        if stat.S_ISDIR(f.st_mode):
                            if cache or (ent.name.lower() not in skip and not ent.name.startswith(('.','$'))):stack.append(ent.path)
                        elif stat.S_ISREG(f.st_mode) and not ent.name.startswith(('.','~$')):yield ent,f
                    except OSError:pass
        except OSError:pass
docs=set('docx txt md csv rtf pdf xlsx xls doc pptx ppt odt ods epub'.split())
images=set('jpg jpeg png webp gif svg tif tiff heic avif bmp psd raw'.split())
media=set('mp4 mov webm mkv avi m4v wmv wav flac mp3 aac ogg m4a'.split())
readable=set('txt md csv docx pdf'.split())
def sample(file):
    p,name,ext,size,mtime=file
    if size>8*1024*1024 or ext not in readable:return ''
    try:
        if not localpath(p):return ''
        if ext in ('txt','md','csv'):
            with open(p,'rb') as f:t=f.read(5200).decode('utf-8',errors='ignore')
        elif ext=='docx':
            with zipfile.ZipFile(p) as z:
                if z.getinfo('word/document.xml').file_size>2500000:return ''
                t=' '.join(ElementTree.fromstring(z.read('word/document.xml')).itertext())
        elif ext=='pdf':
            from pypdf import PdfReader
            with open(p,'rb') as f:
                pdf=PdfReader(f,strict=False)
                if pdf.is_encrypted:return ''
                t=pdf.pages[0].extract_text()
        return ' '.join(t[:5000].split())[:1600]
    except Exception:return ''
files=[]
vectors=None
samples={}
available=False
epoch=0
current=0
limit=5000
pool=ThreadPoolExecutor(1)
indexer=ThreadPoolExecutor(1)
def index(g,folders,contents):
    global files,vectors,samples
    seen=set();items=[];miss=0
    for root in folders:
        if not localpath(root):miss+=1;continue
        for ent,f in walk(root):
            if g!=epoch:return
            k=ent.path.casefold()
            if k in seen or ent.name.lower().endswith(('.tmp','.part','.crdownload','.ini','.dll','.pdb','.pyc','.cache','.lock')):continue
            seen.add(k)
            items.append((ent.path,ent.name,ent.name.rpartition('.')[2].lower(),f.st_size,int(f.st_mtime)))
            if len(items)==2000 or len(items)%20000==0:
                if g!=epoch:return
                files=items.copy()
                emit(indexing=True,count=len(items),miss=miss)
            if len(items)>=160000:break
        if len(items)>=160000:break
    items.sort(key=lambda a:-a[4])
    if g!=epoch:return
    files=items
    emit(indexing=True,count=len(items),miss=miss)
    cap=min(limit,len(items)) if available else 0
    vecs=np.empty((cap,384),np.float32) if cap else None
    text={};last=0
    for i in range(0,cap,24):
        if g!=epoch:return
        batch=items[i:i+min(24,cap-i)]
        labels=[]
        for j,x in enumerate(batch,i):
            snippet=sample(x) if contents and j<1200 else ''
            if snippet:text[j]=snippet.casefold()
            labels.append(re.sub(r'[_\-.]+',' ',x[1])+' '+snippet[:500])
        try:vecs[i:i+len(batch)]=encode(labels)
        except Exception:cap=i;break
        if g!=epoch:return
        vectors=vecs[:i+len(batch)]
        if time.time()-last>1.4:
            emit(indexing=True,count=len(items),smart=len(vectors),ai=available,miss=miss)
            last=time.time()
        time.sleep(.035)
    if g==epoch:emit(indexing=False,count=len(items),smart=cap,ai=available,miss=miss)
def search(g,seq,q,kind,sort):
    if g!=epoch or seq!=current:return
    snapshot=files;vs=vectors;excerpts=samples
    q=' '.join(q.casefold().strip().split())
    terms=re.findall(r'\w+',q)[:12]
    terms=[a for a in terms if a not in {'my','show','find','me','the','about','file','files','with','for','of','a','and'}] or terms
    scores=None
    if q and len(q)>=3 and vs is not None and len(vs)>0 and available:
        scores=vs@encode([q])[0]
    out=[]
    for i,(path,name,ext,size,mt) in enumerate(snapshot):
        if i%1000==0 and (seq!=current or g!=epoch):return
        if kind=='docs' and ext not in docs or kind=='images' and ext not in images or kind=='media' and ext not in media:continue
        low=name.casefold()
        sem=float(scores[i]) if scores is not None and i<len(scores) else 0.
        reason=''
        if not q:s=0
        elif q in low:s=4+int(low.startswith(q))+int(low==q);reason='Name'
        elif terms and all(t in low for t in terms):s=3;reason='Name'
        elif q in excerpts.get(i,''):s=2;reason='Text'
        elif terms and all(t in excerpts.get(i,'')+' '+low for t in terms):s=1;reason='Text'
        elif sem>=.30:s=sem;reason='Related'
        else:continue
        out.append((s,mt,size,i,reason))
    order={'size':2,'date':1}.get(sort,0)
    out.sort(key=lambda a:a[order],reverse=True)
    if g!=epoch or seq!=current:return
    rows=[dict(id=i,name=snapshot[i][1],path=snapshot[i][0],size=size,date=mt,why=why) for _,mt,size,i,why in out[:150]]
    emit(results=rows,seq=seq,total=len(out),gen=g)
def guarded(fn,*args):
    try:fn(*args)
    except Exception:
        traceback.print_exc()
        emit(workerError='Could not finish this operation. Try refreshing.')
def serve():
    global epoch,files,vectors,samples,current
    # Initialise native libraries before blocking on the Windows input pipe.
    # The dashboard and Rei run independently while this worker starts up.
    model_init()
    for line in sys.stdin:
        try:
            msg=json.loads(line);act=msg['action']
            if act=='index':
                epoch+=1;files=[];vectors=None;samples={}
                emit(indexing=True,count=0,smart=0,miss=0)
                indexer.submit(guarded,index,epoch,msg['folders'],msg['contents'])
            elif act=='query':
                current=msg['seq'];pool.submit(guarded,search,epoch,current,msg['q'][:200],msg['kind'],msg['sort'])
            elif act=='show' and msg['gen']==epoch:
                p=files[msg['id']][0]
                if p==msg.get('path') and localpath(p):
                    import subprocess
                    subprocess.Popen([str(Path(os.environ['SystemRoot'])/'explorer.exe'),'/select,',p])
                else:emit(workerError='This file has moved. Refresh your search.')
        except Exception:emit(workerError='Unable to read this request.')
if __name__=='__main__':serve()

