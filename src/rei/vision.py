"""SmolVLM through the bundled llama.cpp multimodal library. All frames stay in memory."""
import base64
from functools import lru_cache
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parent

@lru_cache(maxsize=1)
def model():
    from llama_cpp import Llama
    from llama_cpp.llama_chat_format import Llava15ChatHandler
    class ImageChat(Llava15ChatHandler):
        # SmolVLM treats the image marker as part of the first user turn.
        DEFAULT_SYSTEM_MESSAGE=None
        CHAT_FORMAT=("<|im_start|>User:{% for m in messages if m.role=='user' %}"
                     "{% for part in m.content %}{% if part.type=='image_url' %}{{ part.image_url }}"
                     "{% else %}{{ part.text }}{% endif %}{% endfor %}{% endfor %}"
                     "<end_of_utterance>\nAssistant:")
    return Llama(model_path=str(ROOT/'vision.gguf'),n_ctx=2048,n_threads=4,n_batch=256,
                 n_gpu_layers=0,seed=123,verbose=False,
                 chat_handler=ImageChat(str(ROOT/'projector.gguf'),verbose=False))

def describe(width,height,bgra,question,cancel=None):
    from mss.tools import to_png
    arr=np.frombuffer(bgra,dtype=np.uint8).reshape(height,width,4)
    step=max(1,(max(width,height)+899)//900)
    rgb=arr[::step,::step,2::-1]
    png=to_png(rgb.tobytes(),(rgb.shape[1],rgb.shape[0]),level=2)
    image='data:image/png;base64,'+base64.b64encode(png).decode()
    content=[{'type':'image_url','image_url':image},
             {'type':'text','text':' Describe this screenshot briefly. '+question[:220].replace('<','')}]
    stream=model().create_chat_completion(messages=[{'role':'user','content':content}],
        temperature=.1,max_tokens=70,stop=['<end_of_utterance>','<|im_end|>'],stream=True)
    text=''
    for part in stream:
        if cancel is not None and cancel.is_set():break
        text+=part['choices'][0]['delta'].get('content') or ''
    return text.strip()
