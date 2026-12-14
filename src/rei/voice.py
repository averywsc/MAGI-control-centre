"""On-demand audio only. No audio is stored. See docs/licenses/Handy.txt."""
from collections import deque
from functools import lru_cache
from pathlib import Path
import re
import time

ROOT=Path(__file__).resolve().parent

class SpeechGate:
    """Python adaptation of Handy's SmoothedVad::push_frame (MIT).
    Keep a short lead-in, require consecutive positives, then allow a natural pause.
    """
    def __init__(self, prefill=12, onset=3, tail=17):
        self.history=deque(maxlen=prefill+1)
        self.onset,self.tail=onset,tail
        self.hits=self.quiet=0
        self.audio=[]

    def push(self,frame,voiced):
        if not self.audio:
            self.history.append(frame)
            self.hits=self.hits+1 if voiced else 0
            if self.hits>=self.onset:
                self.audio.extend(self.history)
            return False
        self.audio.append(frame)
        self.quiet=0 if voiced else self.quiet+1
        return self.quiet>=self.tail

@lru_cache(maxsize=1)
def vad():
    from faster_whisper.vad import get_vad_model
    return get_vad_model().session

def detect(frames,level=lambda n:None):
    import numpy as np
    model=vad()
    gate=SpeechGate()
    h,c=[np.zeros((1,1,128),np.float32) for _ in range(2)]
    prev=np.zeros(64,np.float32)
    for n,buf in enumerate(frames):
        block=np.asarray(buf,np.float32).reshape(512)
        signal=np.concatenate((prev,block))[None,:]
        prev=block[-64:]
        score,h,c=model.run(None,{'input':signal,'h':h,'c':c})
        if n%2==0:level(round(min(1,float(np.sqrt(np.mean(block**2)))*13),3))
        if gate.push(block,float(score.flat[0])>.48):break
        if (n>245 and not gate.audio) or n>=930:break
    level(0)
    if gate.audio:return np.concatenate(gate.audio)
    return np.empty(0,np.float32)

def listen(cancel,emit):
    import sounddevice as sd
    vad()
    with sd.InputStream(samplerate=16000,channels=1,dtype='float32',blocksize=512) as stream:
        emit('listening')
        def frames():
            while not cancel.is_set():
                yield stream.read(512)[0][:,0].copy()
        return detect(frames(),lambda n:emit('level',value=n))

@lru_cache(maxsize=1)
def whisper():
    from faster_whisper import WhisperModel
    return WhisperModel(str(ROOT/'whisper'),device='cpu',compute_type='int8',
                        local_files_only=True,cpu_threads=4)

def transcribe(samples):
    if len(samples)<3500:return ''
    segments,_=whisper().transcribe(samples,language='en',beam_size=2,condition_on_previous_text=False,
                                    initial_prompt='Rei, MAGI, Evangelion, NERV Tactical, Tokyo Glass, Liquid Glass, Apple Music, Discord, Spotify, VS Code, GitHub Desktop.')
    return ' '.join(seg.text.strip() for seg in segments).strip()

@lru_cache(maxsize=1)
def speaker():
    # Kokoro's voice loading and chunked synthesis, using the ONNX CPU port.
    from kokoro_onnx import Kokoro
    import onnxruntime as ort
    opt=ort.SessionOptions()
    opt.intra_op_num_threads=3
    opt.inter_op_num_threads=1
    opt.add_session_config_entry('session.intra_op.allow_spinning','0')
    session=ort.InferenceSession(str(ROOT/'kokoro-v1.0.int8.onnx'),sess_options=opt,providers=['CPUExecutionProvider'])
    return Kokoro.from_session(session,str(ROOT/'voices-v1.0.bin'))

def synthesise(text,speed=1.45):
    return speaker().create(text,voice='af_heart',speed=max(.9,min(1.9,float(speed))),lang='en-us')

def speak(text,cancel,speed=1.45,on_play=None):
    import sounddevice as sd
    plain=re.sub(r'[*#_`]','',text)[:550]
    for sentence in re.split(r'(?<=[.?!])\s+',plain):
        if cancel.is_set():return
        if not re.search('[a-zA-Z0-9]',sentence):continue
        audio,rate=synthesise(sentence,speed)
        if cancel.is_set():return
        sd.play(audio,rate)
        if on_play:on_play(sentence)
        while sd.get_stream().active:
            if cancel.wait(.06):
                sd.stop()
                return

def cue(kind,tactical=False):
    import numpy as np
    notes={'tap':[(530,.035)],'wake':[(395,.09),(602,.15)],'confirm':[(620,.1),(830,.14)],'alert':[(470,.15),(360,.17)]}
    parts=[]
    for freq,seconds in notes.get(kind,notes['tap']):
        t=np.arange(int(24000*seconds))/24000
        angle=2*np.pi*freq*(.84 if tactical else 1)*t
        parts.append(.058*np.sin(np.pi*t/seconds)**.54*np.exp(-t*13)*(np.sin(angle)+.17*np.sin(2*angle)))
    return np.concatenate(parts).astype(np.float32)

def play_chime(kind,tactical):
    import sounddevice as sd
    sd.play(cue(kind,tactical),24000,blocking=True)

